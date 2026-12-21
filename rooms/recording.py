"""Write a complete state or trajectory before replacing a previous recording."""
from contextlib import contextmanager
import gzip
import json
from pathlib import Path
from tempfile import TemporaryDirectory


@contextmanager
def output_file(path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as folder:
        temporary = Path(folder) / path.name
        yield temporary
        temporary.replace(path)


@contextmanager
def trajectory(path):
    """Stream simulation states as compressed JSONL for Blender playback."""
    with output_file(path) as target, gzip.open(target, "wt", compresslevel=5) as stream:
        def write(state):
            stream.write(json.dumps(state, separators=(",", ":"), allow_nan=False) + "\n")
        yield write


def contact_run(env, path, demonstration, camera):
    """Use the demonstration's capture clock, preserving its contact report."""
    with trajectory(path/"motion.jsonl.gz") as save:
        def record(env):
            state = env.snapshot()
            state["view"] = camera(round(state["time"], 4))
            save(state)
        result = demonstration(env, record)
    with output_file(path/"contact.json") as target:
        target.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    return result
