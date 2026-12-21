"""Run an agent's own CPython policy on copies of public sensor data.

The policy process starts from exec, not an image of the physics process.
Before reading any input it closes extra descriptors and installs a Linux
syscall allowlist. No interpreter-level restrictions or host callbacks.
"""
import ast
import builtins
import ctypes
import errno
import io
import json
import math
import os
import re
import resource
import subprocess
import sys
import tempfile
import time

CODE_LIMIT = 256 * 1024
VALUE_LIMIT = 512 * 1024
MEMORY_LIMIT = 2 * 1024**2
OUTPUT_LIMIT = VALUE_LIMIT + MEMORY_LIMIT + 16
VIEWS = ("overhead", "left_wrist", "right_wrist")
SIZE = (540, 960)


class ScriptError(ValueError):
    """Public error in a calculation. Infrastructure errors are not public."""


def public_error(message):
    """Accept only fixed diagnostics or an exception class and source line."""
    if message in {
        "No calculation time remaining.", "Maximum code size is 256 KiB.",
        "Expected UTF-8 code and JSON inputs.", "Inputs exceed 8 MiB.",
        "Calculation timed out.", "Calculation failed or exceeded a resource limit.",
        "Expected finite JSON (result up to 512 KiB, memory up to 2 MiB).",
        "Script inputs must be JSON objects.", "Expected finite JSON arguments.",
        "End your script with an expression to return.",
        "Maximum result size is 512 KiB; memory is 2 MiB.",
    }:
        return True
    match = re.fullmatch(r"([A-Z][A-Za-z]{1,31})(?: at line [0-9]{1,6})?\.", message)
    if not match:
        return False
    kind = getattr(builtins, match[1], None)
    return match[1] == "LinAlgError" or (isinstance(kind, type) and issubclass(kind, Exception))


def _json(value, **kw):
    return json.dumps(value, separators=(",", ":"), allow_nan=False, **kw).encode("ascii")


def _camera_bytes(rgb_jpeg, depth_m):
    """Only the displayed RGB and the measured, pixel-query precision Z."""
    import numpy as np
    from PIL import Image

    if set(rgb_jpeg)-{"scope"} != set(VIEWS) or set(depth_m) != set(VIEWS):
        raise RuntimeError("Expected three public sensor frames")
    for view in VIEWS:
        z = depth_m[view]
        if (z.shape != SIZE or z.dtype != np.float32 or
                not np.all((z == 0) | ((z >= .45) & (z <= 10.)))):
            raise RuntimeError("Expected registered D415-limited Z")
        with Image.open(io.BytesIO(rgb_jpeg[view])) as image:
            if image.format != "JPEG" or image.size != SIZE[::-1] or image.mode != "RGB":
                raise RuntimeError("Expected the agent's RGB JPEG")
            yield image.tobytes()
        # Match run.read_pixels: convert to double before multiplying.
        yield np.rint(z.astype(float) * 1000).astype("<u2").tobytes()
    if "scope" in rgb_jpeg:
        with Image.open(io.BytesIO(rgb_jpeg["scope"])) as image:
            if image.format != "JPEG" or image.size != (512, 512) or image.mode != "RGB":
                raise RuntimeError("Expected square microscope RGB JPEG")
            yield image.tobytes()


def _invoke(code, data, frames, timeout_s):
    from joint_fk import PRELUDE

    end = time.monotonic() + timeout_s
    if not math.isfinite(timeout_s) or timeout_s <= 0:
        raise ScriptError("No calculation time remaining.")
    try:
        if not isinstance(code, str) or len(code.encode("utf-8")) > CODE_LIMIT:
            raise ScriptError("Maximum code size is 256 KiB.")
        header = _json([PRELUDE, code, data, frames is not None])
    except (UnicodeError, TypeError, RecursionError):
        raise ScriptError("Expected UTF-8 code and JSON inputs.") from None
    if len(header) > 8 * 1024**2:
        raise ScriptError("Inputs exceed 8 MiB.")
    payload = b"\n".join((header, b"".join(frames or ())))
    env = {"OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1", "MKL_NUM_THREADS": "1"}
    cmd = [sys.executable, "-I", "-B", os.path.abspath(__file__)]
    # An anonymous output file plus RLIMIT_FSIZE bounds even direct writes
    # to stdout; never buffer an untrusted stream without a size limit.
    with tempfile.TemporaryFile() as output:
        try:
            p = subprocess.run(cmd, env=env, cwd="/", input=payload, stdout=output,
                               stderr=subprocess.DEVNULL, start_new_session=True,
                               timeout=max(0., end - time.monotonic()))
        except subprocess.TimeoutExpired:
            raise ScriptError("Calculation timed out.") from None
        output.seek(0)
        result = output.read(OUTPUT_LIMIT + 1)
    if p.returncode or len(result) > OUTPUT_LIMIT:
        raise ScriptError("Calculation failed or exceeded a resource limit.")
    # Even the serializer runs on the untrusted side of the boundary.
    # Decode data only, and recheck finite numbers and nested sizes here.
    try:
        reply = json.loads(result)
        if type(reply) is str and len(reply) <= 256:
            raise ScriptError(reply if public_error(reply) else "Exception.")
        value, memory = reply
        if (type(reply) is not list or type(memory) is not dict or
                len(_json(value)) > VALUE_LIMIT or len(_json(memory)) > MEMORY_LIMIT):
            raise ValueError()
    except ScriptError:
        raise
    except (ValueError, TypeError, OverflowError, RecursionError):
        raise ScriptError("Expected finite JSON (result up to 512 KiB, memory up to 2 MiB).") from None
    return value, memory


def evaluate(code, obs, model, args, rgb_jpeg, depth_m, *, timeout_s, memory):
    if any(type(x) is not dict for x in (obs, model, args, memory)):
        raise ScriptError("Script inputs must be JSON objects.")
    try:
        _json(args)
    except (ValueError, TypeError, OverflowError, RecursionError):
        raise ScriptError("Expected finite JSON arguments.") from None
    return _invoke(code, dict(obs=obs, model=model, args=args, memory=memory,
                              has_scope="scope" in rgb_jpeg),
                   _camera_bytes(rgb_jpeg, depth_m), timeout_s)


def preflight():
    """Fail before starting a trial if this host cannot run a confined policy."""
    code = """
import os, sys, socket, PIL
assert set(os.environ) <= {'OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','LC_CTYPE'}
assert not {'mujoco','robotics','robot','retry'} & set(sys.modules)
for fn in (lambda: open('/proc/self/status'), lambda: os.listdir('/'), socket.socket):
    try:
        fn()
    except PermissionError:
        pass
    else:
        raise AssertionError()
fit = scipy.optimize.least_squares(lambda x: x*x - 4, [1])
assert np.allclose(fit.x, 2)
dict(python=sys.version.split()[0], numpy=np.__version__, scipy=scipy.__version__, pillow=PIL.__version__)
"""
    versions, _ = _invoke(code, {"memory": {}}, None, 60)
    return versions


def _confine():
    # Use libseccomp's native ABI and synchronize filters across threads.
    # No paths, network, process creation, signaling or reading other
    # processes. The only I/O handles are our three standard descriptors.
    lib = ctypes.CDLL("libseccomp.so.2")
    ptr, uint = ctypes.c_void_p, ctypes.c_uint
    lib.seccomp_init.argtypes = [uint]
    lib.seccomp_init.restype = ptr
    lib.seccomp_attr_set.argtypes = [ptr, uint, uint]
    lib.seccomp_syscall_resolve_name.argtypes = [ctypes.c_char_p]
    lib.seccomp_rule_add.argtypes = [ptr, uint, ctypes.c_int, uint]
    lib.seccomp_load.argtypes = [ptr]
    allow = 0x7fff0000  # SCMP_ACT_ALLOW
    ctx = lib.seccomp_init(0x50000 | errno.EPERM)  # SCMP_ACT_ERRNO
    if not ctx or lib.seccomp_attr_set(ctx, 4, 1):  # SCMP_FLTATR_CTL_TSYNC
        raise RuntimeError("Cannot initialize policy confinement")
    for name in ("exit exit_group read write close fstat lseek brk mmap mremap mprotect "
                 "munmap madvise futex sched_yield clock_gettime clock_getres gettimeofday "
                 "getrusage getrandom getpid gettid rt_sigaction rt_sigprocmask rt_sigreturn "
                 "restart_syscall nanosleep clock_nanosleep").split():
        number = lib.seccomp_syscall_resolve_name(name.encode())
        if number < 0 or lib.seccomp_rule_add(ctx, allow, number, 0):
            raise RuntimeError("Cannot install policy syscall rule")
    if len(os.listdir("/proc/self/task")) != 1:
        raise RuntimeError("Expected a single-threaded policy process")
    for name in os.listdir("/proc/self/fd"):
        if int(name) > 2:
            try:
                os.close(int(name))
            except OSError as error:
                if error.errno != errno.EBADF:  # fd used by listdir itself
                    raise
    for kind, ceiling in [(resource.RLIMIT_CORE, 0), (resource.RLIMIT_NOFILE, 3),
                          (resource.RLIMIT_FSIZE, OUTPUT_LIMIT), (resource.RLIMIT_AS, 2 * 1024**3)]:
        resource.setrlimit(kind, (ceiling, ceiling))
    if lib.seccomp_load(ctx):
        raise RuntimeError("Cannot enable policy confinement")


def _guest():
    # Load trusted libraries before locking all paths. No caller-controlled
    # code, package name, path or data is consulted during this phase.
    import base64, bisect, collections, heapq, itertools, random, socket, statistics
    import numpy as np
    import scipy.integrate, scipy.interpolate, scipy.linalg, scipy.ndimage
    import scipy.optimize, scipy.signal, scipy.sparse.linalg, scipy.spatial, scipy.stats
    from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps

    random.seed(0)
    np.random.seed(0)
    _confine()
    src = sys.stdin.buffer
    prelude, code, scope, has_frames = json.loads(src.readline())
    scope.update(np=np, scipy=scipy, rgb={}, depth_mm={}, __name__="__main__")
    if has_frames:
        n = math.prod(SIZE)
        for view in VIEWS:
            scope["rgb"][view] = np.frombuffer(src.read(3*n), np.uint8).reshape(*SIZE, 3).copy()
            scope["depth_mm"][view] = np.frombuffer(src.read(2*n), "<u2").reshape(SIZE).astype(float)
        if scope.pop("has_scope", False):
            data = np.frombuffer(src.read(3*512**2), np.uint8)
            scope["rgb"]["scope"] = data.reshape(512, 512, 3).copy()
    exec(compile(prelude, "<fk>", "exec"), scope)
    try:
        tree = ast.parse(code, "<plan>")
        if not tree.body or not isinstance(tree.body[-1], ast.Expr):
            return _json("End your script with an expression to return.")
        last = tree.body[-1]
        expr = ast.Assign(targets=[ast.Name(id="_result", ctx=ast.Store())], value=last.value)
        tree.body[-1] = ast.copy_location(expr, last)
        sys.stdout = sys.stderr
        exec(compile(ast.fix_missing_locations(tree), "<plan>", "exec"), scope)
        value = _json(scope["_result"], default=lambda a: a.tolist())
        memory = _json(scope["memory"], default=lambda a: a.tolist())
        if len(value) > VALUE_LIMIT or len(memory) > MEMORY_LIMIT:
            return _json("Maximum result size is 512 KiB; memory is 2 MiB.")
        return b"[" + value + b"," + memory + b"]"
    except Exception as exc:
        line = exc.lineno if isinstance(exc, SyntaxError) else None
        tb = exc.__traceback__
        while tb:
            if tb.tb_frame.f_code.co_filename == "<plan>":
                line = tb.tb_lineno
            tb = tb.tb_next
        return _json(type(exc).__name__ + (f" at line {line}." if line else "."))


if __name__ == "__main__":
    os.write(1, _guest())
    os._exit(0)
