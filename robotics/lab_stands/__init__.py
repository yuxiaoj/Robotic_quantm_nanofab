"""Floor-stand robot workcells for the 007-015 instruments (YAM-7 Duo with Sharpa Wave hands by default).

Builds on robotics/workcells without changing it. See README.md in this folder.
"""
import sys
from pathlib import Path

_BENCH = str(Path(__file__).resolve().parents[2] / 'benchmarks')
if _BENCH not in sys.path:
    sys.path.insert(0, _BENCH)

from .layout import LAB, PROFILES, DEFAULT_PROFILE, FORCE_LIMIT_N   # noqa: E402


def tasks():
    """Task ids of the 007-015 instruments, in catalogue order."""
    from tasks import TASKS
    return [k for k, v in TASKS.items() if v['asset'] in LAB]


def __getattr__(name):
    if name in ('LabCell', 'evaluate'):
        from . import cell
        return getattr(cell, name)
    raise AttributeError(name)
