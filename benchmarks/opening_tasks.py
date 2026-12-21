"""Opening tasks (011_lid_open).

  door.open  Latched front chamber door: swing the latch lever open (a small torque about its own axis), then
             swing the door open about its side hinge.
  lid.open   Clamshell chamber lid with a fixed handle: break the O-ring seal (the largest force of the task),
             then lift the lid smoothly about its rear hinge until it stays open.

Success is judged from measured joint angles, velocities and contacts. The baselines
drive bench actuators on the two hinges; with fixtures off a robot must pull the
latch lever or the lid handle through contact.
"""
import math

import numpy as np

TASKS = {
    'door.open': dict(asset='door', title='Release the latch lever and swing the chamber door open', seconds=12,
        description='Swing the latch lever out until its hook clears the keeper, then swing the door open about its side hinge '
                    'and leave it standing open. Do not force the door against the latch or let it swing back shut.',
        baseline='bench actuators on the latch and door hinges'),
    'lid.open': dict(asset='lid', title='Break the seal and lift the clamshell chamber lid open', seconds=10,
        description='Pull the lid handle hard enough to break the O-ring seal, then lift the lid smoothly past vertical until it '
                    'rests open against its stop. Do not let it fall back shut.',
        baseline='bench actuator on the lid hinge'),
}

LIFTING_FROM_RAD = math.radians(5.)   # 'lifting' torque is measured once the lid is this far open, after the seal's pop has settled
KEEPER_FORCE_LIMIT_N = 30.      # pulling the door against its latch harder than this is a failure
SLAM_SPEED_RAD_S = 1.0          # a lid or door that comes back shut faster than this has been dropped
STOP_SPEED_RAD_S = 1.0          # ... and one that reaches its open end stop faster than this has been thrown open
STOP_ZONE_RAD = .02
STILL_RAD_S = .05


def reset(task, rng):
    s = task.sim; m = s.m; o = s.meta['opening']
    k = dict(nominal=getattr(task, '_op_nominal', None))
    if k['nominal'] is None:
        k['nominal'] = m.dof_frictionloss.copy(); task._op_nominal = k['nominal']
    # Seeded hinge friction (+/-25 %): the torque needed differs a little from episode to episode.
    scale = rng.uniform(.75, 1.25, m.nv); m.dof_frictionloss[:] = k['nominal'] * scale
    main = m.joint(o['main_joint'])
    k.update(main_dof=int(main.dofadr[0]), friction_scale=float(scale[int(main.dofadr[0])]), peak={}, max_angle=0., slammed=False, peak_keeper_N=0., breakaway=0., cruise=0.,
             stop=float(m.jnt_range[main.id][1]), stop_speed=0., peak_speed=0., label='')
    task._op = k
    s.monitors = [lambda: _monitor(task)]


def _monitor(task):
    """Every physics step: peak drive torques, and whether the lid or door fell back shut."""
    s = task.sim; k = task._op; o = s.meta['opening']
    for name, i in s.drives.items():
        k['peak'][name] = max(k['peak'].get(name, 0.), abs(float(s.d.actuator_force[i])))
    q = s.q(o['main_joint']); v = float(s.d.qvel[k['main_dof']])
    k['max_angle'] = max(k['max_angle'], q)
    if getattr(s, 'seal', None) is not None and o['main_joint'] in s.drives:
        # Drive torque needed while the seal still holds, and after it has let go.
        torque = abs(float(s.d.actuator_force[s.drives[o['main_joint']]]))
        if s.seal.stuck:
            k['breakaway'] = max(k['breakaway'], torque)
        elif q >= LIFTING_FROM_RAD:
            k['cruise'] = max(k['cruise'], torque)
    if k['max_angle'] > .3 and q < .03 and v < -SLAM_SPEED_RAD_S:
        k['slammed'] = True
    k['peak_speed'] = max(k['peak_speed'], abs(v))
    if q >= k['stop'] - STOP_ZONE_RAD:
        k['stop_speed'] = max(k['stop_speed'], v)


def metrics(task, result, contacts):
    s = task.sim; k = task._op; o = s.meta['opening']
    q = s.q(o['main_joint']); v = float(s.d.qvel[k['main_dof']])
    if q > .05:
        task.event('opening_started')
    opened = q >= o['open_rad'] and abs(v) < STILL_RAD_S
    if q >= o['open_rad']:
        task.event('fully_open')
    result.update(angle_rad=q, angle_deg=math.degrees(q), speed_rad_s=v, error_m=max(0., o['open_rad'] - q), hinge_friction_scale=k['friction_scale'],
                  peak_speed_rad_s=k['peak_speed'], end_stop_speed_rad_s=k['stop_speed'],
                  peak_drive_torque_N_m={name: value for name, value in k['peak'].items()})
    if getattr(s, 'seal', None) is not None:
        if not s.seal.stuck:
            task.event('seal_broken')
        result.update(seal_stuck=bool(s.seal.stuck), seal_torque_N_m=float(s.seal.torque), breakaway_drive_torque_N_m=k['breakaway'],
                      lifting_drive_torque_N_m=k['cruise'])
        opened = opened and 'seal_broken' in task.visited
    if o['kind'] == 'latched_door':
        latch = s.q(o['latch_joint'])
        if latch >= o['latch_release_rad']:
            task.event('latch_released')
        keeper = sum(c['normal_N'] for c in contacts if o['hook_geom'] in c['a'] + c['b'] and o['keeper_geom'] in c['a'] + c['b'])
        k['peak_keeper_N'] = max(k['peak_keeper_N'], keeper)
        result.update(latch_rad=latch, latch_deg=math.degrees(latch), keeper_force_N=keeper, peak_keeper_force_N=k['peak_keeper_N'])
        opened = opened and 'latch_released' in task.visited
        if k['peak_keeper_N'] > KEEPER_FORCE_LIMIT_N:
            result['failure'] = 'door_forced_against_latch'
    result['success'] = opened
    if k['slammed']:
        result['failure'] = 'dropped_shut'
    elif k['stop_speed'] > STOP_SPEED_RAD_S:
        result['failure'] = 'thrown_open'


def baseline(task):
    s = task.sim; o = s.meta['opening']
    k = task._op
    if o['kind'] == 'hinged_lid':
        k['label'] = 'Break the seal' if s.seal.stuck else 'Lift the lid' if s.q(o['main_joint']) < o['open_rad'] else 'Lid open'
        return {o['main_joint']: o['full_swing_rad']}
    # Latched door: hold the lever open until the hook is clear of the keeper, then swing the door.
    latch = s.q(o['latch_joint']); door = s.q(o['main_joint'])
    act = {o['latch_joint']: o['latch_travel_rad'] if door < .35 else 0.}
    if latch >= o['latch_release_rad'] + .12 or door > .05:
        act[o['main_joint']] = o['full_swing_rad'] - .03
    k['label'] = 'Swing the door open' if o['main_joint'] in act and door < o['open_rad'] else 'Door open' if door >= o['open_rad'] else 'Release the latch'
    return act
