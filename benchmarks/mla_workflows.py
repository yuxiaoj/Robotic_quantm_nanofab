"""MLA150 goals measured from sample placement, chuck state and panel status."""
import mujoco as mj
import numpy as np


CLOSED = dict(sash=.642, stage_x=.15, stage_y=.15)
MILESTONES = {
    'mla.load': ('sample_loaded','writing_ready'),
    'mla.unload': ('sample_returned','machine_idle'),
    'mla.recover': ('seal_restored','writing_ready'),
}


def pad_center(s):
    pad = s.m.geom('base__Loading_pad').id
    return s.d.geom_xpos[pad] + [0, 0, s.m.geom_size[pad, 2] + .00027]


def reset(task, rng):
    s = task.sim
    panel = s.station
    panel.lamp = task.name == 'mla.recover'
    panel.suction = task.name != 'mla.load'
    if panel.suction:
        # Begin in compressive contact before applying the initial vacuum load.
        pos = s.site('chuck_center') + [0, 0, .0002699]
        if task.name == 'mla.recover':
            # Cover the center but leave part of the rim open to air.
            pos[rng.integers(2)] += rng.choice([-1, 1]) * rng.uniform(.0042, .0047)
        s.d.joint('chip_pose').qpos[:3] = pos
        mj.mj_forward(s.m, s.d)
        panel.sealed = panel.suction_body(s.site('chuck_center'))
        panel.pressure = -60. if panel.sealed >= 0 else 0.
    panel.indicators()


def read_vacuum(task):
    if task.sim.asset != 'mla':
        raise ValueError('Vacuum gauge is available only on the MLA150')
    panel = task.sim.station
    reading = dict(vacuum_indicator=bool(panel.suction), gauge_kPa=round(float(panel.pressure), 1))
    return reading


def progress(task):
    s = task.sim
    panel = s.station
    if panel.stop or not panel.tweezer.placed():
        return False
    if task.name == 'mla.unload':
        delta = s.site('sample_grip') - pad_center(s)
        ready = (np.linalg.norm(delta[:2]) <= .015 and abs(delta[2]) < .00015
                 and s.d.body('chip').xmat[8] > .998 and not panel.suction and abs(panel.pressure)<1)
    else:
        ready = panel.suction and panel.sealed >= 0 and panel.pressure < -55
    if not ready:
        return False
    placed, complete = MILESTONES[task.name]
    task.event(placed)
    closed = s.targets['sash'] == .642 and all(abs(s.q(j)-v) <= .001 for j,v in CLOSED.items())
    if closed and not panel.lamp:
        task.event(complete)
        return True
    return False


def transfer(task, t):
    """The bench fixture moves the handle and flexes both leaves. The die is free."""
    s = task.sim
    pickup = task.name == 'multi_hotplate.pickup'
    if t < .025 and not getattr(task, 'transfer_started', False):
        task.transfer_started = True
        task.start_handle = s.site('tool_grip').copy()
        task.source = s.site('sample_grip').copy()
    home = task.start_handle
    offset = np.array([0., 0., .05960])
    source = task.source + offset
    if pickup or task.name == 'mla.unload':
        destination = pad_center(s) + offset
    else:
        destination = s.site('chuck_center') + [0,0,.00027] + offset
    top = max(source[2], destination[2], home[2]) + (.086 if pickup else .065)
    up = np.array([*home[:2],top])
    lift = np.array([*source[:2],top])
    carry = np.array([*destination[:2],top])
    poses = [(0,home),(1.45,up),(3.6,lift),(5.05,source),(5.65,source),
             (7.1,lift),(9.3,carry),(10.75,destination),(11.25,destination),
             (12.7,carry),(14.9,up),(16.35,home)]
    target = home
    for (a,start),(b,end) in zip(poses,poses[1:]):
        if a <= t < b:
            u = (t-a)/(b-a)
            target = start + (end-start)*(u*u*(3-2*u))
            break
    bend = .047 * np.interp(t, [5.12,5.57,10.91,11.21], [0.,1.,1.,0.])
    return dict(tool_position=target.tolist(),grip=t<16.6,bend_L=bend,bend_R=bend)


def baseline(task, t):
    recovering = task.name == 'mla.recover'
    unloading = task.name == 'mla.unload'
    start = .55 if recovering else (6.15 if unloading else 5.35)
    moved = start
    close = moved + 16.9
    def pulse(*times):
        return .004 if any(at <= t < at + .18 for at in times) else 0.

    action = dict(window_btn=pulse(close) if recovering else pulse(0, close),
                  light_btn=pulse(close+5.3) if recovering else pulse(.4, close+5.3))
    if recovering:
        action['vacuum_btn'] = pulse(.1, moved+12.1)
    else:
        action['vacuum_btn'] = pulse(5.3 if unloading else moved+12.1)
    if ((recovering and t < .04) or (unloading and 5.95 <= t < 6.05)
            or (not unloading and moved+12.8 <= t < moved+12.9)):
        action['read_vacuum'] = True
    if start <= t < close:
        action.update(transfer(task,t-start))
    return action
