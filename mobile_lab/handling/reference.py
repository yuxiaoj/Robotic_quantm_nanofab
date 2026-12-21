"""Item-only calibration. A position stage drives the handle and squeezes its leaves.

The samples remain free. Contact, gravity and friction determine their motion.
The stage mass and squeeze torque apply exclusively to this reference.
"""
import numpy as np
import mujoco as mj
from scipy.spatial.transform import Rotation

from . import PADDLE_FRAME, WAFER, layout, shot


def _path(d, tool, key, home):
    start = d.body(tool).xpos.copy()
    rest = Rotation.from_matrix(d.body(tool).xmat.reshape(3,3))
    top = start + [0,0,.175]
    if key == "wafer":
        grip = PADDLE_FRAME
        close = np.array(home) + [0, -WAFER/2+.008, -.00015]
        approach = close - [0,.030,0]
        torque = .55
    else:
        grip = Rotation.identity()
        close = np.array(home) - [0,0,.0015]
        approach = close + [0,0,.009]
        torque = .065
    high = approach + [0,0,.13]
    raised = close + [0,0,.034]
    yield from (
        ("Select tweezers", .50, top, rest, 0.),
        ("Move to the "+key, 1.50, high, grip, 0.),
        ("Approach the "+key, .48, approach, grip, 0.),
        ("Position the jaws", .42, close, grip, 0.),
        ("Close the jaws", .52, close, grip, torque),
        ("Lift the "+key, .56, raised, grip, torque),
        ("Hold the "+key, .42, raised, grip, torque),
        ("Lower the "+key, .58, close, grip, torque),
        ("Release the "+key, .48, close, grip, 0.),
        ("Withdraw the jaws", .38, approach, grip, 0.),
        ("Raise the tool", .42, high, grip, 0.),
        ("Return the tool", 1.50, top, rest, 0.),
        ("Set down the tool", .68, start, rest, 0.),
    )


def _view(stage, title, key, center, sample):
    if stage in (0, 1, 2, 10, 11, 12):
        return shot(title,center,(.49,.37,.37),64)
    if key == "chip":
        return shot(title, sample, (.035,.078,.024), 84)
    if stage in (3, 4, 8, 9):
        return shot(title, sample+[0,-.071,0], (.14,.031,.054), 84)
    return shot(title,sample,(.37,.135,.213),70)


def sequence(m,d,task,seed):
    slots, stations = layout(seed)
    dt = m.opt.timestep
    interval = round(.02/dt)
    for key, kind in (("chip","soft"), ("wafer","paddle")):
        tool = next(k for k,info in slots.items() if info[0]==kind)
        pose = d.joint(tool+"/pose")
        v = int(m.joint(tool+"/pose").dofadr[0])
        sides = "R" if key=="wafer" else "LR"
        jaws = [int(m.joint(tool+"/bend_"+s).dofadr[0]) for s in sides]
        saved = m.dof_armature.copy()
        m.dof_armature[v:v+6] += [15,15,15,.03,.03,.03]
        if key == "wafer":
            m.dof_armature[jaws] += .0002
        try:
            p0 = pose.qpos[:3].copy()
            r0 = Rotation.from_quat(np.roll(pose.qpos[3:],-1))
            torque0 = 0.
            path = _path(d,tool,key,stations[key])
            for stage, (title, duration, p1, r1, torque1) in enumerate(path):
                steps = round(duration/dt)
                turn = (r0.inv()*r1).as_rotvec()
                delta = p1 - p0
                for i in range(steps):
                    t = i/steps
                    fraction = t*t*(3 - 2*t)
                    velocity = 6*t*(1-t)/duration
                    orientation = r0 * Rotation.from_rotvec(turn*fraction)
                    pose.qpos[:3] = p0 + delta*fraction
                    pose.qpos[3:] = np.roll(orientation.as_quat(),1)
                    pose.qvel[:3] = delta*velocity
                    pose.qvel[3:] = turn*velocity
                    d.qfrc_applied[jaws] = torque0 + (torque1-torque0)*fraction
                    mj.mj_step(m,d)
                    if (i+1) % interval == 0:
                        mj.mj_kinematics(m,d)
                        center = pose.qpos[:3] + orientation.apply([0,0,.055])
                        yield _view(stage,title,key,center,d.body(key).xpos.copy())
                p0, r0, torque0 = p1, r1, torque1
        finally:
            m.dof_armature[:] = saved
            d.qfrc_applied[jaws] = 0
