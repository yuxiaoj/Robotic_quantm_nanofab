"""One fresh, tool-only Codex thread. No local or cloud environments."""
import contextlib
import json
import os
import subprocess
import tempfile

MODEL, EFFORT = 'eos-alpha', 'xhigh'
DISABLED = ('apps', 'plugins', 'remote_plugin', 'hooks', 'memories', 'browser_use',
            'computer_use', 'image_generation', 'multi_agent', 'multi_agent_v2',
            'view_image', 'shell_tool', 'unified_exec', 'tool_suggest', 'sleep_tool',
            'goals', 'code_mode', 'code_mode_only')


class Codex:
    def __init__(self, proc, effort=EFFORT):
        self.proc = proc
        self.effort = effort
        self.thread = None
        self.usage = {}
        self.calls = set()

    def send(self, obj):
        self.proc.stdin.write(json.dumps(obj, separators=(',', ':'), allow_nan=False) + '\n')
        self.proc.stdin.flush()

    def read(self):
        line = self.proc.stdout.readline()
        if not line:
            raise RuntimeError('Codex app-server disconnected')
        msg = json.loads(line)
        p, mode = msg.get('params', {}), msg.get('method')
        if 'error' in msg:
            raise RuntimeError(msg['error']['message'])
        if mode == 'model/rerouted':
            raise RuntimeError('Model changed to ' + p['toModel'])
        if mode == 'error' and not p.get('willRetry'):
            raise RuntimeError(p['error']['message'])
        if mode == 'thread/tokenUsage/updated':
            self.usage = p['tokenUsage']['total']
        if mode in ('item/started', 'item/completed'):
            kind = p['item']['type']
            if kind == 'subAgentActivity' and self.effort == 'ultra' and 'id' not in msg:
                # Ultra may report internal activity. It grants no new tool.
                return msg
            if kind not in ('userMessage', 'reasoning', 'plan', 'agentMessage', 'dynamicToolCall',
                            'functionCallOutput', 'contextCompaction'):
                raise RuntimeError('Disallowed Codex item: ' + kind)
        if 'id' in msg and mode and mode != 'item/tool/call':
            raise RuntimeError('Unexpected Codex request: ' + mode)
        return msg

    def request(self, method, params):
        print(method, flush=True)
        self.send(dict(id=method, method=method, params=params))
        while True:
            msg = self.read()
            if msg.get('id') == method:
                return msg['result']
            if 'id' in msg:
                raise RuntimeError('Unexpected response at ' + method)

    def start(self, spec):
        self.request('initialize', {'clientInfo': {'name': 'cypher_eval', 'version': '1.0'},
                                    'capabilities': {'experimentalApi': True}})
        self.send(dict(method='initialized'))
        info = self.request('thread/start', dict(
            model=MODEL, allowProviderModelFallback=False, approvalPolicy='never',
            ephemeral=True, environments=[], selectedCapabilityRoots=[], sandbox='read-only',
            dynamicTools=[dict(type='function', **spec)], config={'model_reasoning_effort': self.effort}))
        self.thread = info['thread']['id']
        if (info['instructionSources'] or info['reasoningEffort'] != self.effort or info['model'] != MODEL):
            raise RuntimeError('Unexpected model, effort or instruction source')
        self.tool = spec['name']
        return {'thread': self.thread, 'model': info['model'], 'effort': info['reasoningEffort']}

    def run(self, initial, handler, message):
        response = self.request('turn/start', dict(threadId=self.thread,
            environments=[], model=MODEL, effort=self.effort, input=initial))
        turn = response['turn']['id']
        while True:
            msg = self.read()
            mode, p = msg.get('method'), msg.get('params', {})
            if mode == 'item/tool/call':
                if (p['threadId'] != self.thread or p['turnId'] != turn or
                    p['tool'] != self.tool or p['namespace'] or p['callId'] in self.calls):
                    raise RuntimeError('Unknown or duplicate robot tool call')
                self.calls.add(p['callId'])
                reply = handler(p['arguments'])
                if reply is None:  # The referee stopped the episode. Do not send a score.
                    self.send(dict(id='stop', method='turn/interrupt',
                                   params=dict(turnId=turn, threadId=self.thread)))
                    return
                self.send(dict(id=msg['id'], result=reply))
            if mode == 'item/completed' and p['item']['type'] == 'agentMessage':
                message(p['item']['text'])
            if mode == 'turn/completed':
                if p['turn']['status'] != 'completed':
                    raise RuntimeError('Codex turn ' + p['turn']['status'])
                return


@contextlib.contextmanager
def session():
    with tempfile.TemporaryDirectory(prefix='cypher-') as folder:
        cli = os.environ.get('CYPHER_CODEX', 'codex')
        # Never let independent cluster nodes share a WAL-mode state database.
        # Auth is still managed by the normal Codex CLI login.
        cmd = [cli, 'app-server', '--stdio', '-c', 'web_search="disabled"',
               '-c', 'mcp_servers={}', '-c', 'sqlite_home=' + json.dumps(folder)]
        for key in DISABLED:
            cmd.extend(['--disable', key])
        with subprocess.Popen(cmd, cwd=folder, text=True, encoding='utf8',
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
            try:
                yield Codex(proc)
            finally:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()

