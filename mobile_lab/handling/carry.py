"""Check a posed Sharpa grip during lateral travel. Run with -m mobile_lab.handling.carry."""
import json

import mujoco as mj
import numpy as np
from scipy.spatial.transform import Rotation

from ..cell import Cell
from . import layout


# Right-hand grasp orientation and finger flexion measured in the standalone
# 021 soft-tip pickup. Arm IK and finger abduction were refitted for this cart
# and the 10 mm jaw opening or steel wafer paddle, respectively.
TOOL_IN_HAND = Rotation.from_rotvec((-1.47642325, 1.47680652, -1.01449822))
TIP_IN_HAND = (-.02239053, .02057767, .21560490)
ARM = {
    "chip": (-.490334, 3.0073613, .1578401, 1.7858434, 1.6071595, -.6397201, -.231825),
    "wafer": (-1.1222386, 3.5550216, .0679822, 1.5101577, 1.8326, -.4820244, -1.5708),
}


def place(d, body, position, orientation):
    pose = d.joint(body+"/pose")
    pose.qpos[:3] = position
    pose.qpos[3:] = np.roll(orientation.as_quat(), 1)


def initial_grip(cell, sample, weak=False):
    """Set the initial state once. Subsequent motion is through robot drives."""
    m, d = cell.m, cell.d
    arm = cell.arms["right"]
    if sample == "chip":
        index, middle, pressure = -.0235218, .0206633, .04
        offset, angle, kind = (0, 0, .00146), .02452, "soft"
    else:
        index, middle, pressure = .0196853, -.0048951, .21
        offset, angle, kind = (0, 0, -.067), .060002, "paddle"
    name = next(k for k, val in layout(cell.seed)[0].items() if val[0] == kind)
    pose = np.array([*ARM[sample], 0, -.0000146, -.0000035, -.0000023, .000767,
                     .3976731, index, -.0004377, -.0011386,
                     .2193699, middle, .3991897, -.0003713,
                     1.000012, 0, 1.450008, .950001, .0017764,
                     1.000012, 0, 1.450008, .950001])
    d.qpos[arm.arm] = pose
    mj.mj_kinematics(m,d)
    hand = d.body("right_hand")
    basis = Rotation.from_matrix(hand.xmat.reshape(3,3))
    orientation = basis * TOOL_IN_HAND
    tip = hand.xpos + basis.apply(TIP_IN_HAND)
    place(d,name,tip,orientation)
    d.joint(name+"/bend_R").qpos[0] = angle
    axes = orientation.as_matrix()
    if sample == "chip":
        d.joint(name+"/bend_L").qpos[0] = angle
        x = axes[:,0]
        y = np.cross([0,0,1], x)
        y /= np.linalg.norm(y)
        axes = np.column_stack((x, y, np.cross(x,y)))
    else:
        axes = axes[:,[1,2,0]]
    place(d, sample, tip+orientation.apply(offset), Rotation.from_matrix(axes))
    squeeze = pressure*.04 if weak else pressure
    pose[13] += squeeze
    pose[17] -= squeeze
    arm.target[:] = pose
    arm.setpoint[:] = pose
    d.ctrl[arm.drives] = pose[arm.map]
    mj.mj_forward(m,d)
    return name, offset


def carry(sample, weak=False, frames=None):
    """Command 250 mm of rightward travel and record relative motion at 50 Hz."""
    cell = Cell("tweezer.transfer", visual=frames is not None)
    name, offset = initial_grip(cell,sample,weak)
    body = cell.d.body(name)
    item = cell.d.body(sample)
    start = cell.d.body("chassis").xpos.copy()
    max_drift = max_tilt = 0.
    loads = []
    for step in range(150):
        cell.step({"base":[250,0,0]} if step == 3 else {})
        cell.refresh()
        local = body.xmat.reshape(3,3).T @ (item.xpos - body.xpos)
        max_drift = max(max_drift, np.linalg.norm(local-offset)*1000)
        r = cell.score()[sample]
        max_tilt = max(max_tilt, r["tilt_deg"])
        loads.append(r["grip_N"])
        if frames is not None:
            frames.append(cell.frame())
        if cell.done or max_drift > 3:
            break
    travel = 1000*(cell.d.body("chassis").xpos[0]-start[0])
    held = min(loads) > 0 and max_drift < 1 and max_tilt < 15
    return dict(sample=sample, weak=weak, carried=bool(held and travel>=200 and not cell.done),
                time_s=round(cell.d.time,3), travel_mm=round(float(travel),3),
                drift_mm=round(float(max_drift),5), max_tilt_deg=max_tilt,
                grip_N=[min(loads),max(loads)],
                peak_mean_link_N=round(max(cell.load.peak_N.values()),3),
                failure=cell.failure)


if __name__ == "__main__":
    for item in ("chip","wafer"):
        for weak_grip in (False,True):
            outcome = carry(item,weak_grip)
            print(json.dumps(outcome))
            assert outcome["carried"] == (not weak_grip)
            if weak_grip:
                assert outcome["drift_mm"] > 3
