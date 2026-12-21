"""Find the pinch force that limits a free, tips-down tool to 1 mm of drop."""
from copy import copy
import json

import mujoco as mj
import numpy as np

from .squeeze import SPANS, fixture
from .tools import TOOLS


GRIP_MM = 59
GRAVITY = 9.81
PRELOAD_N = .4
PRELOAD_S = .18
RAMP_S = .10
HOLD_S = .20
DROP_MM = 1.
STEP_N = .0001


def hang(kind):
    m,d = fixture(kind,GRIP_MM,False)
    # Deactivate the squeeze test's heel weld before stepping. The only
    # support comes from the two horizontal pad sliders.
    m.eq_active0[:] = False
    d.eq_active[:] = False
    m.opt.gravity[2] = -GRAVITY
    m.opt.cone = mj.mjtCone.mjCONE_ELLIPTIC
    m.opt.impratio = 20
    handles = [m.geom("tool/grip_"+side).id for side in "LR"]
    drives = []
    pads = []
    for sign,handle in zip((-1,1),handles):
        slide = m.joint("pad"+str(sign))
        pad = m.body_geomadr[slide.bodyid[0]]
        # The priority-one handle defines friction and contact softness.
        m.geom_priority[pad] = 0
        m.geom_condim[pad] = 3
        # Start both spheres tangent to the faces, including the inclined
        # upper blade of the wafer paddle.
        normal = d.geom_xmat[handle].reshape(3,3)[:,0]
        distance = sign * normal @ (d.geom_xpos[pad] - d.geom_xpos[handle])
        gap = distance - m.geom_size[handle,0] - m.geom_size[pad,0]
        d.qpos[slide.qposadr[0]] += gap / normal[0]
        drives.append(slide.dofadr[0])
        pads.append(pad)
    d.qfrc_applied[drives] = PRELOAD_N
    mj.mj_step(m,d,nstep=round(PRELOAD_S/m.opt.timestep))
    mj.mj_forward(m,d)
    if d.warning.number.any() or d.eq_active.any():
        raise ArithmeticError("Invalid free tool state")
    return m,d,drives,pads,handles


def height(q):
    # Track the 59 mm point on the free tool axis in the world frame.
    # The free joint stores XYZ followed by a unit WXYZ quaternion.
    return 1000*q[2] + GRIP_MM*(1-2*(q[4]**2+q[5]**2))


def test(kind):
    m,start,drives,pads,handles = hang(kind)
    contact_pairs = {frozenset(pair):side for side,pair in enumerate(zip(pads,handles))}
    dt = m.opt.timestep
    ramp = round(RAMP_S/dt)
    ticks = ramp + round(HOLD_S/dt)

    def release(load, measure=False):
        # Reset each load test to the same settled pinch, including velocities.
        d = copy(start)
        q = d.joint("tool/pose").qpos
        origin = height(q)
        drop = 0.
        normal = np.zeros(2)
        wrench = np.empty(6)
        for step in range(1,ticks+1):
            if step <= ramp:
                u = step/ramp
                d.qfrc_applied[drives] = PRELOAD_N+(load-PRELOAD_N)*u*u*(3-2*u)
            mj.mj_step(m,d)
            if measure and step>ramp:
                for i,c in enumerate(d.contact):
                    side = contact_pairs.get(frozenset(c.geom))
                    if side is not None:
                        mj.mj_contactForce(m,d,i,wrench)
                        normal[side] += wrench[0]
            drop = max(drop,origin-height(q))
            if drop >= DROP_MM:
                break
        if d.warning.number.any():
            raise ArithmeticError("Unstable release")
        slipped = bool(drop >= DROP_MM)
        if not measure:
            return slipped
        # Time starts at the beginning of the ramp. Average normal contact
        # loads over the subsequent hold, including frames without contact.
        loads = (normal/(step-ramp)).round(6).tolist() if step>ramp else None
        return dict(applied_N=round(load,6),normal_N=loads,
                    drop_mm=round(float(drop),4),time_s=round(step*dt,4),slips=slipped)

    low,high = 0,round(PRELOAD_N/STEP_N)
    if not release(0.) or release(PRELOAD_N):
        raise ValueError(f"Could not bracket slip for {kind}")
    while high-low > 1:
        mid = (low+high)//2
        if release(mid*STEP_N):
            low = mid
        else:
            high = mid
    mass = float(m.body_subtreemass[m.body("tool").id])
    mu = float(m.geom_friction[handles[0],0])
    # The parallel-face estimate is independent of the simulated bracket.
    expected = mass * GRAVITY / (2*mu)
    slip,hold = low*STEP_N,high*STEP_N
    forces = sorted([.9*expected,expected,1.1*expected,slip,hold])
    return dict(mass_g=round(1000*mass,3),mu=mu,expected_N=round(expected,6),
                slip_N=round(slip,4),hold_N=round(hold,4),
                checks=[release(force,measure=True) for force in forces])


def run():
    samples = {kind:test(kind) for kind in [*TOOLS,*SPANS]}
    return dict(mujoco=mj.__version__,grip_mm=GRIP_MM,gravity_m_s2=GRAVITY,
                preload_N=PRELOAD_N,preload_s=PRELOAD_S,ramp_s=RAMP_S,hold_s=HOLD_S,
                drop_limit_mm=DROP_MM,step_N=STEP_N,samples=samples)


if __name__ == "__main__":
    print(json.dumps(run(),allow_nan=False,separators=(",",":")))
