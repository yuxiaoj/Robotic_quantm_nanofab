"""One fresh, tool-only Claude Code session. Same contract as cypher/session.Codex.

The CLI runs headless with stream-json on stdio and no built-in tools. Its one
tool is served from this process over the CLI's SDK control channel (an
in-process MCP server), the Claude Code counterpart of a Codex dynamic tool, so
nothing but JSON over stdio links the agent container to the broker.
"""
import json
import signal

MODEL, EFFORT = "claude-fable-5-2", "xhigh"
SERVER = "lab"
EFFORTS = {k: k for k in ("low", "medium", "high", "xhigh", "max")}


def arguments(tool, model=None, effort=None, extra=()):
    """CLI flags: no built-in tools, settings, MCP servers, skills or saved state."""
    servers = {"mcpServers": {SERVER: {"type": "sdk", "name": SERVER}}}
    return ["--print", "--verbose", "--output-format", "stream-json", "--input-format", "stream-json",
            "--model", model or MODEL, "--effort", effort or EFFORT,
            "--tools", "", "--mcp-config", json.dumps(servers), "--strict-mcp-config",
            "--setting-sources=", "--disable-slash-commands", "--no-session-persistence",
            "--allowedTools", f"mcp__{SERVER}__{tool}",
            "--permission-mode", "dontAsk", "--permission-prompts", "none", *extra]


def content(items, anthropic=False):
    """Broker items (Codex inputText/inputImage) as MCP or Messages API blocks."""
    blocks = []
    for item in items:
        if "imageUrl" in item:
            head, data = item["imageUrl"].split(",", 1)
            kind = head[len("data:"):].split(";")[0]
            blocks.append(dict(type="image", source=dict(type="base64", media_type=kind, data=data))
                          if anthropic else dict(type="image", data=data, mimeType=kind))
        else:
            blocks.append(dict(type="text", text=item["text"]))
    return blocks


class Claude:
    def __init__(self, proc, model=None, effort=None):
        self.proc = proc
        self.model, self.effort = model or MODEL, effort or EFFORT
        self.thread = self.version = self.cost = self.totals = None
        self.sent = {}       # input side of every API request, from its first frame
        self.thinking = 0    # CLI estimate while a turn runs
        self.requests = 0
        self.calls = set()
        self.limits = {}
        self.retries = []
        self.compactions = 0
        self.frames = {}
        self.active = False
        self.last = None
        self.note = None     # optional callback for a compact frame timeline

    def send(self, obj):
        self.proc.stdin.write(json.dumps(obj, separators=(",", ":"), allow_nan=False) + "\n")
        self.proc.stdin.flush()

    def read(self):
        line = self.proc.stdout.readline()
        if not line:
            raise RuntimeError("Claude Code disconnected")
        return self.check(json.loads(line))

    def check(self, msg):
        kind = msg.get("type")
        # Tool access is enforced on init (tool list), on every assistant
        # tool_use and on every control request. Other frames are status
        # reports of the CLI; count them by kind without acting on them.
        label = kind if kind != "system" else "system/" + str(msg.get("subtype"))
        self.frames[label] = self.frames.get(label, 0) + 1
        if self.note:
            self.note(self.digest(label, msg))
        if kind == "system":
            sub = msg.get("subtype")
            if sub == "init":
                self.init(msg)
            elif sub == "compact_boundary":
                self.compactions += 1
            elif sub == "thinking_tokens":
                self.thinking += int(msg.get("estimated_tokens_delta") or 0)
            elif sub == "api_retry":
                self.retries.append({k: msg.get(k) for k in ("attempt", "error_status", "error")})
        elif kind == "rate_limit_event":
            info = msg.get("rate_limit_info", {})
            self.limits = info
            if info.get("status") == "rejected":
                raise RuntimeError("Usage limit reached: " + str(info.get("rateLimitType")))
        elif kind == "assistant":
            m = msg["message"]
            if m.get("model") not in (None, "<synthetic>") and m["model"] != self.model:
                raise RuntimeError("Model changed to " + str(m["model"]))
            for block in m.get("content", []):
                if block["type"] == "tool_use" and block["name"] != self.name:
                    raise RuntimeError("Disallowed Claude Code tool: " + block["name"])
            if m.get("usage") and m.get("id") != self.last:
                self.last = m.get("id")
                self.requests += 1
                for k, v in m["usage"].items():
                    if type(v) is int and k != "output_tokens":
                        self.sent[k] = self.sent.get(k, 0) + v
        elif kind == "result":
            self.active = False
            self.cost = msg.get("total_cost_usd")
            self.totals = (msg.get("modelUsage") or {}).get(self.model) or self.totals
        elif kind == "control_request":
            sub = msg["request"].get("subtype")
            if sub != "mcp_message" or msg["request"].get("server_name") != SERVER:
                raise RuntimeError("Unexpected Claude Code request: " + str(sub))
        return msg

    @staticmethod
    def digest(label, msg):
        """Timing-relevant fields of one CLI frame. No prompt, image or thinking content."""
        row = dict(frame=label)
        if label == "assistant":
            m = msg["message"]
            row.update(id=m.get("id"), blocks=[b["type"] for b in m.get("content", [])],
                       usage={k: v for k, v in (m.get("usage") or {}).items() if type(v) is int})
        elif label == "system/thinking_tokens":
            row.update(tokens=msg.get("estimated_tokens"))
        elif label == "system/api_retry":
            row.update({k: msg.get(k) for k in ("attempt", "error_status", "error", "retry_delay_ms")})
        elif label == "system/compact_boundary":
            row.update(compact=msg.get("compact_metadata"))
        elif label == "rate_limit_event":
            row.update(limits=msg.get("rate_limit_info"))
        elif label == "result":
            row.update({k: msg.get(k) for k in ("subtype", "is_error", "stop_reason", "num_turns",
                                                "duration_api_ms", "total_cost_usd", "modelUsage")})
        elif label == "control_request":
            rpc = msg["request"].get("message") or {}
            row.update(method=rpc.get("method"))
        return row

    def init(self, msg):
        """The session must expose the robot tool alone, on the requested model."""
        servers = {s["name"]: s["status"] for s in msg.get("mcp_servers", [])}
        # Built-in agent and plugin definitions are listed but unreachable: the
        # tool list is the robot tool alone (no Agent, Skill or shell tool).
        extra = {k: msg.get(k) for k in ("skills", "slash_commands") if msg.get(k)}
        if (msg.get("model") != self.model or msg.get("tools") != [self.name]
                or servers != {SERVER: "connected"} or extra):
            raise RuntimeError("Unexpected model, tool or extension in Claude Code session: " +
                               json.dumps(dict(model=msg.get("model"), tools=msg.get("tools"),
                                               servers=servers, **extra))[:400])
        self.thread = msg["session_id"]
        self.version = msg.get("claude_code_version")

    @property
    def usage(self):
        """Token totals under the names of the Codex records."""
        t = self.totals
        if t:  # exact session totals from the last finished or interrupted turn
            fresh, cached, written = t["inputTokens"], t["cacheReadInputTokens"], t["cacheCreationInputTokens"]
            out, thought = t["outputTokens"], t.get("thinkingTokens", 0)
        else:
            fresh, cached, written = (self.sent.get(k, 0) for k in (
                "input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
            out = thought = self.thinking
        return dict(totalTokens=fresh+cached+written+out, inputTokens=fresh+cached+written,
                    cachedInputTokens=cached, cacheWriteInputTokens=written,
                    outputTokens=out, reasoningOutputTokens=thought, exact=bool(t))

    def report(self):
        return dict(cli=self.version, requests=self.requests, compactions=self.compactions,
                    retries=len(self.retries), last_retries=self.retries[-3:], limits=self.limits,
                    list_cost_usd=self.cost, frames=self.frames)

    def reply(self, msg, response):
        self.send(dict(type="control_response", response=dict(
            subtype="success", request_id=msg["request_id"], response=dict(mcp_response=response))))

    def serve(self, msg, handler=None):
        """Answer one MCP message from the CLI. Returns False if the referee stopped."""
        rpc = msg["request"]["message"]
        method, rid = rpc.get("method"), rpc.get("id")
        if rid is None or method is None:  # notification, or a response to us
            self.reply(msg, {"jsonrpc": "2.0", "result": {}})
        elif method == "initialize":
            self.reply(msg, {"jsonrpc": "2.0", "id": rid, "result": {
                "protocolVersion": rpc["params"].get("protocolVersion", "2024-11-05"),
                "capabilities": {"tools": {}}, "serverInfo": {"name": SERVER, "version": "1.0"}}})
        elif method == "ping":
            self.reply(msg, {"jsonrpc": "2.0", "id": rid, "result": {}})
        elif method == "tools/list":
            self.reply(msg, {"jsonrpc": "2.0", "id": rid, "result": {"tools": [self.spec]}})
        elif method == "tools/call":
            p = rpc["params"]
            if handler is None or p.get("name") != self.spec["name"] or rid in self.calls:
                raise RuntimeError("Unknown or duplicate robot tool call")
            self.calls.add(rid)
            result = handler(p.get("arguments") or {})
            if result is None:  # The referee stopped the episode. Do not send a score.
                return False
            self.reply(msg, {"jsonrpc": "2.0", "id": rid, "result": {
                "content": content(result["contentItems"]), "isError": not result["success"]}})
        else:
            self.reply(msg, {"jsonrpc": "2.0", "id": rid,
                             "error": {"code": -32601, "message": "Method not found"}})
        return True

    def start(self, spec):
        self.spec = dict(name=spec["name"], description=spec["description"],
                         inputSchema=spec["inputSchema"])
        self.name = f"mcp__{SERVER}__{spec['name']}"
        self.send(dict(type="control_request", request_id="initialize",
                       request=dict(subtype="initialize", hooks=None)))
        while True:
            msg = self.read()
            if msg["type"] == "control_request":
                self.serve(msg)
            elif msg["type"] == "control_response":
                r = msg["response"]
                if r.get("request_id") != "initialize" or r.get("subtype") != "success":
                    raise RuntimeError("Claude Code initialize failed: " + str(r.get("error"))[:200])
                break
        return {"model": self.model, "effort": self.effort}

    def run(self, initial, handler, message):
        self.active = True
        self.send(dict(type="user", session_id=self.thread or "", parent_tool_use_id=None,
                       message=dict(role="user", content=initial)))
        while True:
            msg = self.read()
            kind = msg["type"]
            if kind == "control_request":
                if not self.serve(msg, handler):
                    return
            elif kind == "assistant":
                for block in msg["message"].get("content", []):
                    if block["type"] == "text" and block["text"].strip():
                        message(block["text"])
            elif kind == "result":
                if msg.get("subtype") != "success" or msg.get("is_error"):
                    raise RuntimeError("Claude Code turn " + str(msg.get("subtype")) + ": " +
                                       str(msg.get("result") or msg.get("errors"))[:300])
                return

    def finish(self, timeout=20.):
        """Stop an unfinished turn and read the session totals. Never raises."""
        if not self.active:
            return

        def late(*_):
            raise TimeoutError()
        previous = signal.signal(signal.SIGALRM, late)
        try:
            signal.setitimer(signal.ITIMER_REAL, timeout)
            self.send(dict(type="control_request", request_id="interrupt",
                           request=dict(subtype="interrupt")))
            while self.active:
                line = self.proc.stdout.readline()
                if not line:
                    break
                try:
                    self.check(json.loads(line))
                except RuntimeError:
                    pass
        except Exception:
            pass
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
            signal.signal(signal.SIGALRM, previous)
