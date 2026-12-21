"""Run a robot-only calculation in a fresh, bounded Monty subprocess.

The evaluator sends JSON, never object handles. The bridge itself runs in
a separate process so even parsing and conversion of results are bounded.
"""
import ast
import json
import os
from pathlib import Path
import signal
import subprocess
import sys

MAX_CODE = 32 * 1024
MAX_INPUT = 2 * 1024**2
MAX_OUTPUT = 64 * 1024
CPU_SECONDS = 2
WALL_SECONDS = 6


class ScriptError(ValueError):
    """Safe to return to the policy. Never include host errors in the text."""


def _json(value):
    return json.dumps(value, separators=(",", ":"), allow_nan=False).encode("ascii")


def evaluate(code: str, obs: dict, model: dict, args: dict):
    """Return the last expression as JSON-compatible data, with no persistent state."""
    from joint_fk import PRELUDE

    if type(code) is not str or not code.strip():
        raise ScriptError("Provide a script ending in an expression.")
    if any(type(x) is not dict for x in (obs, model, args)):
        raise ScriptError("Script inputs must be JSON objects.")
    try:
        size = len(code.encode("utf-8"))
        inputs = _json(dict(obs=obs, model=model, args=args))
    except (ValueError, TypeError, OverflowError, RecursionError):
        raise ScriptError("Expected UTF-8 code and finite JSON inputs.") from None
    if size > MAX_CODE or len(inputs) > MAX_INPUT:
        raise ScriptError("Maximum code size is 32 KiB and input size is 2 MiB.")
    payload = _json([PRELUDE, code]) + b"\n" + inputs
    cmd = [sys.executable, "-I", "-B", str(Path(__file__).resolve())]
    env = {"TOKIO_WORKER_THREADS": "1", "RAYON_NUM_THREADS": "1", "MALLOC_ARENA_MAX": "1"}
    try:
        with subprocess.Popen(cmd, env=env, cwd="/", start_new_session=True, stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as proc:
            try:
                out, _ = proc.communicate(payload, timeout=WALL_SECONDS)
            finally:
                if proc.returncode != 0:
                    # Also stop the child Monty runtime if the bridge was interrupted.
                    try:
                        os.killpg(proc.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
    except subprocess.TimeoutExpired:
        raise ScriptError("Script exceeded the six-second wall limit.") from None
    except OSError:
        raise ScriptError("Script runner unavailable.") from None
    if proc.returncode or len(out) > MAX_OUTPUT + 1 or out[:1] not in (b"+", b"-"):
        raise ScriptError("Script failed or exceeded a resource limit.")
    if out.startswith(b"-"):
        raise ScriptError(out[1:].decode("ascii"))
    try:
        return json.loads(out[1:])
    except (ValueError, RecursionError):
        raise ScriptError("Return a finite JSON value.") from None


def _check(code):
    # The host only parses the syntax. The sole execution engine is Monty.
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        raise ScriptError(f"SyntaxError at line {exc.lineno or 1}.") from None
    if not tree.body or not isinstance(tree.body[-1], ast.Expr):
        raise ScriptError("End the script with an expression to return.")
    blocked = {"open","print","input","eval","exec","compile","globals","locals","vars","dir",
               "getattr","setattr","delattr","id","hash"}
    for node in ast.walk(tree):
        if (isinstance(node, ast.Import) and any(a.name != "math" for a in node.names)
            or isinstance(node, ast.ImportFrom) and (node.level or node.module != "math")):
            raise ScriptError(f"Only math can be imported (line {node.lineno}).")
        if (isinstance(node, ast.Name) and (node.id in blocked or node.id.startswith("__"))
            or isinstance(node, ast.Attribute) and node.attr.startswith("__")):
            raise ScriptError(f"Operation unavailable at line {node.lineno}.")


def _run():
    import resource
    for kind, ceiling in [(resource.RLIMIT_CORE, 0), (resource.RLIMIT_FSIZE, 0),
                          (resource.RLIMIT_CPU, 4), (resource.RLIMIT_AS, 512 * 1024**2)]:
        resource.setrlimit(kind, (ceiling, ceiling))

    from pydantic_monty import (CollectString, Monty, MontyComplete, MontyRuntimeError,
                                MontySyntaxError)

    prelude, code = json.loads(sys.stdin.buffer.readline())
    inputs = json.load(sys.stdin.buffer)
    _check(code)
    limits = dict(max_feed_duration_secs=CPU_SECONDS, max_memory=64 * 1024**2,
                  max_recursion_depth=128, max_suspensions=0, max_total_sleep_secs=0)
    policy = dict(datetime="call_host", process_time="zero", sleep="call_host",
                  random_start={"seed": 0})
    with Monty(min_processes=0, max_processes=1, execution_clock="cpu",
               request_timeout=4) as pool, pool.checkout(limits=limits, os_policy=policy) as worker:
        try:
            # No OS handler, mounts, external modules or lazy name resolution.
            # Never resume a suspended request. The zero-byte print sink also
            # covers output from indirect calls and the sandbox stderr stream.
            done = worker.feed_start(prelude + "\n" + code, inputs=inputs,
                                     print_callback=CollectString(max_bytes=0))
        except (MontyRuntimeError, MontySyntaxError) as exc:
            safe = {"SyntaxError", "AttributeError", "ValueError", "TypeError", "ZeroDivisionError",
                    "KeyError", "IndexError", "MemoryError", "RecursionError", "TimeoutError",
                    "OverflowError", "NameError", "UnboundLocalError", "NotImplementedError"}
            kind = type(exc.exception()).__name__
            offset = prelude.count("\n") + 1
            line = next((f.line-offset for f in reversed(exc.traceback()) if f.line>offset), None)
            reason = kind if kind in safe else "Script error"
            raise ScriptError(reason + (f" at line {line}." if line else ".")) from None
        if not isinstance(done, MontyComplete):
            raise ScriptError("External calls and name lookup are unavailable.")
        try:
            value = _json(done.output)
        except (TypeError, OverflowError, RecursionError, ValueError):
            raise ScriptError("Return a finite JSON value.") from None
        if len(value) > MAX_OUTPUT:
            raise ScriptError("Result exceeds 64 KiB.")
        return value


if __name__ == "__main__":
    try:
        reply = b"+" + _run()
    except ScriptError as exc:
        reply = b"-" + str(exc).encode("ascii")
    sys.stdout.buffer.write(reply)
