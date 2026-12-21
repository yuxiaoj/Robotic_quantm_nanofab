"""Check opposing tweezer contacts and replay the six assembly reference fixtures."""
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

from mobile_lab.assembly.bench import JAW_KINDS
from mobile_lab.assembly.reference import demonstration, fixture_cell


def replay_contacts(monitor, events):
    # MuJoCo can put either the jaw or the screw first in the contact pair.
    records = np.recarray(len(events), dtype=[("geom", int, 2), ("frame", float, 3), ("dist", float)])
    records.dist[:] = -.00001
    for i, (jaw, screw, axis, _) in enumerate(events):
        records.geom[i] = (jaw, screw) if i % 2 else (screw, jaw)
        records.frame[i] = axis if i % 2 else -axis

    def read_force(model, data, index, output):
        output[0] = events[index][3]

    monitor.milestones.clear()
    with patch.object(monitor, "d", SimpleNamespace(contact=records)):
        with patch("mobile_lab.assembly.mj.mj_contactForce", side_effect=read_force):
            return monitor.contacts()


def check_contacts():
    cell = fixture_cell("screw.large", 0)
    monitor = cell.monitor
    m = cell.m
    x = np.array([1., 0., 0.])
    y = np.array([0., 1., 0.])
    count = 0
    for kind in JAW_KINDS:
        def contact(part, normal, force=1., tool=kind, screw="large"):
            return (m.geom(f"tweezer/{tool}/{part}").id,
                    m.geom(f"screw/{screw}/head").id, normal, force)
        left = contact("taper_L", x)
        right = contact("taper_R", -x)
        left_tip = contact("tip_L", x)
        right_tip = contact("tip_R", -x)
        other = next(k for k in JAW_KINDS if k != kind)
        checks = [
            ("opposed_tip_contact", [left_tip, right_tip]),
            ("opposed_jaw_contact", [left, right]),
            ("opposed_jaw_contact", [left_tip, right]),
            ("opposed_jaw_contact", [left, right_tip]),
            ("opposed_jaw_contact", [left, right, contact("taper_L", y), contact("tip_R", y)]),
            ("opposed_tip_contact", [left, right, left_tip, right_tip]),
            (None, [left, contact("tip_L", -x)]),
            (None, [left, contact("taper_R", -x, tool=other)]),
            (None, [left, contact("taper_R", -x, screw="small")]),
            (None, [left, contact("grip_R", -x)]),
            (None, [left, contact("spring_R", -x)]),
            (None, [left, contact("taper_R", -x, force=.0005)]),
            (None, [left, contact("taper_R", y)]),
            (None, [left, contact("taper_R", x)]),
        ]
        for marker, events in checks:
            for ordered in (events, events[::-1]):
                grip = replay_contacts(monitor, ordered)
                assert grip == (kind if marker else None), (kind, ordered, grip)
                assert monitor.milestones == ([marker] if marker else []), monitor.milestones
                count += 1
    print("Grip cases passed", count)


if __name__ == "__main__":
    check_contacts()
    for size in ("small", "large", "post"):
        for seed in (0, 1):
            *_, grade = demonstration("screw."+size, seed)
            assert grade["success"]
            print(size, seed, grade["tweezer_grip"], grade["clamp_N"], grade["milestones"])
