"""Public policy contract. No imports from the private instrument adapters."""
from math import isfinite
from pathlib import Path
from types import SimpleNamespace
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RSS = HERE.parent / "rss"
sys.path.insert(0, str(ROOT))
from evaluations.rss import protocol

HARNESSES = ("raw", "ik", "trace", "search", "brake")
BRAKING = ("trace", "brake")
OPTICS = {"mt":"montana", "af":"atto-free", "ab":"atto-fiber"}


def meters(task):
    asset = task.partition(".")[0]
    if asset in OPTICS:
        return {"sample_meter": ["Q", "U", "V", "uW"]}
    if asset == "probe":
        return {"display": ["Ohm"]}
    if asset == "zeiss":
        return {"display": ["V"]}
    return {}


def has_scope(task):
    return task.partition(".")[0] in ("probe", "bonder", "nikon", "zeiss", "transfer")


def basic(obs, task, harness):
    """Validate and strip approved additions before the standard robot checks."""
    core = dict(obs)
    if harness in BRAKING:
        from reflex import validate
        validate(core.pop("trace"))
    for meter, names in meters(task).items():
        reading = core.pop(meter)
        if type(reading) is not dict or set(reading) != set(names) or not all(
                (x is None and (k == "Ohm" or (k in ("Q","U","V") and reading.get("uW") == 0)))
                or (type(x) in (float, int) and isfinite(x))
                for k, x in reading.items()):
            raise ValueError("Unexpected meter output")
    protocol.exact(("time_s", "cameras", "left", "right"), core)
    return core


def components(harness):
    if harness not in HARNESSES:
        raise ValueError("Unknown harness")
    files = []
    if harness != "raw":
        files.append(RSS / "harness")
    if harness in ("trace", "search"):
        files.append(HERE / "tracekit")
    if harness in BRAKING:
        files.append(HERE / "reflex")
    return files


def policy(cfg, intro):
    if cfg.space != "joint":
        raise ValueError("Only robot joint targets are supported")
    spec, prompt = protocol.policy(SimpleNamespace(**dict(vars(cfg), harness="raw")), intro)
    prefix = ""
    if has_scope(cfg.task):
        prompt += ("\nThe scope RGB image is the instrument's optical view, with no depth. "
                   "Inspect it directly or use rgb['scope'] in Python.")
        prefix = ("import base64, zlib\n"
                  "_shape, _pixels = args.pop('_scope_rgb')\n"
                  "rgb['scope'] = np.frombuffer(zlib.decompress(base64.b64decode(_pixels)), "
                  "np.uint8).reshape(_shape).copy()\n")
    if cfg.task.startswith("zeiss."):
        prompt += "\nobs['display']['V'] is the lamp supply voltage."
    if cfg.task.startswith("probe."):
        prompt += "\nobs['display']['Ohm'] is resistance; null means no reading."
    for path in components(cfg.harness):
        prompt += "\n" + path.with_suffix(".txt").read_text()
        if path.name != "reflex":
            prefix += path.with_suffix(".py").read_text() + "\n"
    return spec, prompt, prefix
