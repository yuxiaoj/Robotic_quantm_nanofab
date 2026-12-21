"""Run only the authenticated model client in an empty filesystem namespace."""
from contextlib import contextmanager
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
import tomllib

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'evaluations/cypher'),str(ROOT/'evaluations/suite')]
import session
import claude_session


def command(model, *, api_login=False):
    if model == 'eos-alpha':
        executable, cred = 'codex','.codex/auth.json'
        args = ['app-server','--stdio','-c','web_search="disabled"','-c','mcp_servers={}']
        for key in session.DISABLED:
            args += ['--disable',key]
    elif model == 'claude-fable-5-2':
        executable,cred = 'claude','.claude/.credentials.json'
        args = claude_session.arguments('move')
    else:
        raise ValueError(model)
    # Keep only runtime libraries, certificates, the CLI, and its normal login.
    # Network is for inference. Neither the simulator nor the host home is mounted.
    b = ['bwrap','--unshare-all','--share-net','--die-with-parent','--new-session',
         '--cap-drop','ALL','--clearenv','--dev','/dev','--proc','/proc',
         '--tmpfs','/tmp','--dir','/work','--dir','/profile','--chdir','/work',
         '--setenv','PATH','/usr/bin:/bin','--setenv','HOME','/profile',
         '--setenv','LANG','C.UTF-8','--setenv','SSL_CERT_FILE','/etc/ssl/ca-bundle.pem',
         '--setenv','DISABLE_AUTOUPDATER','1']
    for path in ['/usr','/bin','/lib','/lib64','/etc/resolv.conf','/etc/hosts',
                 '/etc/nsswitch.conf','/etc/ssl/ca-bundle.pem','/etc/ssl/certs']:
        b += ['--ro-bind',str(Path(path).resolve()),path]
    b += ['--ro-bind',str(Path(shutil.which(executable)).resolve()),'/client']
    if executable=='codex':
        # Newer clients also dispatch dynamic functions through this helper.
        host = Path(shutil.which('codex')).resolve().with_name('codex-code-mode-host')
        if host.is_file():
            b += ['--ro-bind',str(host),'/codex-code-mode-host']
        config = tomllib.loads((Path.home()/'.codex/config.toml').read_text())
        provider = config['model_provider']
        settings = config['model_providers'][provider]
        auth = settings['auth']
        if Path(auth['command']).name!='cat' or len(auth['args'])!=1:
            raise RuntimeError('Expected the configured file-based provider login')
        b += ['--ro-bind',auth['args'][0],'/profile/login',
              '--ro-bind',config['model_catalog_json'],'/profile/models.json']
        args += ['-c','model_catalog_json="/profile/models.json"',
                 '-c','model_provider='+json.dumps(provider)]
        values = {k:settings[k] for k in ('name','base_url','wire_api')}
        values.update({'auth.command':'cat','auth.args':['/profile/login']})
        for key,value in values.items():
            args += ['-c',f'model_providers.{provider}.{key}={json.dumps(value)}']
    elif not api_login:
        b += ['--ro-bind',str(Path.home()/cred),'/profile/'+cred]
    return b,['/client',*args]


@contextmanager
def client(model, *, api_key=None):
    use_key = model=='claude-fable-5-2' and bool(api_key)
    sandbox, invocation = command(model,api_login=use_key)
    probe = 'test ! -e /global && test ! -e /pscratch && test ! -e /work/AGENTS.md'
    subprocess.run([*sandbox,'/bin/sh','-c',probe],check=True)
    # Keep secrets out of argv, the filesystem and the Slurm worker.
    fds = ()
    if use_key:
        read_fd, write_fd = os.pipe()
        with os.fdopen(write_fd,'wb') as pipe:
            pipe.write(b'--setenv\0ANTHROPIC_API_KEY\0'+api_key.encode()+b'\0')
        sandbox += ['--args',str(read_fd)]
        fds = (read_fd,)
    try:
        proc = subprocess.Popen([*sandbox,*invocation],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                                text=True,encoding='utf-8',pass_fds=fds)
    finally:
        for fd in fds:
            os.close(fd)
    with proc as process:
        try:
            yield process
        finally:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()

