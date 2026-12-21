"""Exercise XETCH wafer contacts and the post-etch unload criterion."""
import numpy as np

from mobile_lab.cell import Cell
from mobile_lab.process_demo import Stages


# Bake-etch attempt 2 at 588.376 s. Both poses are in metres and wxyz.
RECORDED = (
    -.000538054276030528, -3.834662756924964, 1.1046981454563378,
    .9976505505423451, .005601093122389936, .0015586471130658991,
    -.06826109710198826,
)

# Small perturbation of an adjacent pose above the same locating pins.
NEAR_PIN = (
    -.0005057028703795883, -3.834630642351648, 1.104692431936929,
    .9976772415843964, .0056547928103690736, .0018608862001616537,
    -.06785780754910821,
)


def check_pose(task, pose):
    cell = Cell(task, 0, robot=False)
    m, d = cell.m, cell.d
    d.joint("x/hood").qpos[:] = .39
    d.joint("x/viewport").qpos[:] = 1.66
    wafer = d.joint("sample_pose")
    wafer.qpos[:] = pose
    tolerance = m.opt.ccd_tolerance
    assert cell.score()["ccd_retries"] == 0
    cell.step({})
    moved = np.linalg.norm(wafer.qpos[:3] - pose[:3])
    assert abs(d.time - .020) < 1e-12 and m.opt.ccd_tolerance == tolerance
    assert cell.failure is None and not d.warning.number.any()
    assert moved < .001 and np.linalg.norm(wafer.qvel[:3]) < .1
    retries = cell.score()["ccd_retries"]
    print(f"{task} · retries {retries} · {moved*1e6:.1f} µm displacement")


def check_unloaded(task):
    cell = Cell(task, 0, robot=False)
    stages = Stages(cell.m, cell.d, task, 0)
    stages.monitor.mark("etched")
    stages.set("x/hood", .39)
    stages.set("x/viewport", 1.66)
    lifted = cell.d.geom("etch_seat").xpos + [0, 0, .070]
    stages.put("sample_pose", lifted)
    stages.snap()
    assert "unloaded" not in stages.monitor.milestones
    stages.stage_wafer_grip(lifted)
    stages.snap()
    assert "unloaded" in stages.monitor.milestones


if __name__ == "__main__":
    for task in ("fab.bake_etch", "fab.etch_rinse"):
        check_pose(task, RECORDED)
        check_pose(task, NEAR_PIN)
        check_unloaded(task)
