"""Move loose objects of an instrument task at reset (robot workcell layouts)."""
import math

import mujoco as mj
import numpy as np


def relocate(env, moves):
    """env: benchmarks.tasks.InstrumentTask right after its reset. moves: (bodies, dx, dy, turn_deg) rigid moves in the
    horizontal plane; a group turns about the origin of its first body. Poses are written to the free joints, as the
    task's own reset does; nothing is moved after the episode has started."""
    if not moves:
        return
    s = env.sim; m, d = s.m, s.d
    for bodies, dx, dy, turn in moves:
        yaw = math.radians(turn); c, sn = math.cos(yaw), math.sin(yaw)
        Rz = np.array([[c, -sn, 0], [sn, c, 0], [0, 0, 1.]]); qz = np.array([math.cos(yaw / 2), 0, 0, math.sin(yaw / 2)])
        first = m.joint(bodies[0] + '_free').qposadr[0]; pivot = d.qpos[first:first + 3].copy()
        for name in bodies:
            q = m.joint(name + '_free').qposadr[0]
            d.qpos[q:q + 3] = pivot + Rz @ (d.qpos[q:q + 3] - pivot) + [dx, dy, 0.]
            out = np.zeros(4); mj.mju_mulQuat(out, qz, d.qpos[q + 3:q + 7]); d.qpos[q + 3:q + 7] = out
    mj.mj_forward(m, d)
    if s.grip_fixture and s.fixtures:
        # Bench-fixture runs: park the hand fixture above the tool again.
        tool = getattr(env, '_wf', {}).get('tool') if hasattr(env, '_wf') else None
        if tool:
            s.home_fixture(tool + '_grip')
