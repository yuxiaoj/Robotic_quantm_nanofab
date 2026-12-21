"""Cypher task goals and private grading snapshots for the YAM-7 Duo."""
from copy import copy, deepcopy
from math import dist, isfinite


_OPEN = ("Scanner access requires the enclosure door open, the sample platform "
         "lowered, the scanner release open and the drawer withdrawn more than 92 mm.")
_SECURE = ("Secure means the drawer is docked, the scanner locked, the cantilever "
           "holder seated, the door closed and the handle stowed.")
_CHIP = ("Handle the chip only by its edges with the tweezers. Protect its sample "
         "face. Leave it flat and face up, with both tips more than 12 mm clear "
         "of its center after placement.")
_PUCK = "On the puck, center the chip to within 0.65 mm."
_CONTACT = ("Only fingertip pads may touch the instrument controls, door trim, "
            "handles, holder or tweezer handle. Avoid all other robot contacts. "
            "Do not exceed 35 N or 1 mm of penetration. Maintain the final "
            "condition for at least 0.30 simulated seconds.")

TASKS = {
    "afm.access": f"Open the Cypher AFM for scanner access. {_OPEN} {_CONTACT}",
    "afm.cycle": f"Open the Cypher AFM for scanner access and secure it again. {_OPEN} {_SECURE} {_CONTACT}",
    "afm.place": f"Place the chip on the exposed Cypher AFM scanner puck. {_CHIP} {_PUCK} {_CONTACT}",
    "afm.load": f"Load the chip on the Cypher AFM scanner puck and secure the enclosure. {_OPEN} {_CHIP} {_PUCK} {_SECURE} {_CONTACT}",
    "afm.unload": f"Retrieve the chip from the Cypher AFM scanner, return it to the table and secure the enclosure. {_OPEN} {_CHIP} {_SECURE} {_CONTACT}",
    "afm.full": f"Load the chip on the Cypher AFM scanner puck and secure the enclosure for more than 0.20 s. Then recover the chip to the table and secure the enclosure again. {_OPEN} {_CHIP} {_PUCK} {_SECURE} {_CONTACT}",
}


def make_cell(task, seed=0):
    from robotics.workcells.dual import DualCell

    if task not in TASKS:
        raise ValueError("Unknown Cypher task")
    return DualCell(task, seed, profile="yam7-sharpa", visual=True)


def score(cell):
    """Researcher only. Never return this snapshot to a policy session."""
    sim, t = cell.sim, cell.workflow
    initial = t.steps == 0
    if initial:
        # Reset doesn't run the grader. Inspect initial conditions using its
        # real predicates, without changing dwell timers or event history.
        t = copy(t)
        t.events, t.visited = [], set()
        t.chip_task = copy(t.chip_task)
        t.chip_task.task = t
        t.result = t.metrics()
    events = deepcopy(t.events)
    milestones = [e["event"] for e in events if e["event"] != t.result.get("failure")]
    if initial and t.name == "afm.unload" and t.result.get("loaded") and t.result.get("closed"):
        # The chip is already loaded. The grader emits this gate after a short
        # dwell; exclude it from earned progress without faking an event.
        milestones.append("loaded_and_closed")
    instrument = deepcopy(t.result)
    instrument.pop("phase", None)  # Fixture controller phase is not a robot measurement.
    instrument["joints"] = {
        key: float(sim.q(key)) for key in (
            "door_latch_angle", "door_angle", "engage_angle", "approach_z",
            "scanner_latch_angle", "drawer_travel", "cantilever_lift",
        )
    }
    chip = sim.site("device_chip_center")
    puck = sim.site("sample_puck_center")
    instrument["chip_puck_xy_error_m"] = dist(chip[:2], puck[:2])
    instrument["chip_center_m"] = list(map(float, chip))
    instrument["hold_s"] = t.hold * .020
    report = {
        "task": t.name, "seed": cell.seed, "success": bool(cell.success),
        "failure": cell.failure, "done": bool(cell.done),
        "time_s": float(cell.d.time), "limit_s": cell.spec["seconds"],
        "milestones": milestones, "events": events,
        "contacts": {k: deepcopy(a.audit) for k, a in cell.arms.items()},
        "instrument": instrument,
    }
    return _finite(report)


def _finite(value):
    """Keep solver-failure diagnostics valid JSON even for nonfinite poses."""
    if isinstance(value, dict):
        return {k: _finite(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_finite(v) for v in value]
    if isinstance(value, float) and not isfinite(value):
        return None
    return value
