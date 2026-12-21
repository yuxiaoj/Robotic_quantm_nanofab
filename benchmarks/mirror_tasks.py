"""Kinematic-mirror tasks: steer the reflected HeNe beam with the mount's two adjuster knobs.

  mirror.center  the beam spot starts at a seeded random position on the target card;
                 turn the two knobs to bring it to the centre of the crosshair.
  mirror.steer   the same start, but the goal is a seeded point on the target's mm scale.

Each knob turns an adjuster screw (equality constraint). The screw's ball tip pushes the
spring-loaded front plate through a unilateral contact, and the spot is ray-traced from
the plate's simulated pose. Only the spot is visible (a red dot on the card); the beam
path is not drawn. Success is judged from the measured spot, never from commands.
"""
import math

import mujoco as mj
import numpy as np

TASKS = {
    'mirror.center': dict(asset='mirror', title='Bring a laser spot to the centre of a target with two mirror knobs', seconds=12, tolerance_m=.0003,
                          description='The red spot starts somewhere on the target card. Turn the horizontal and vertical adjuster '
                                      'knobs until the spot rests on the centre of the crosshair, without losing it off the card.',
                          baseline='spot feedback through the nominal knob sensitivity'),
    'mirror.steer': dict(asset='mirror', title='Steer a laser spot to a marked target point', seconds=12, tolerance_m=.0003,
                         description='The red spot starts somewhere on the target card. Turn the two adjuster knobs until it rests '
                                     'on the seeded goal point of the mm scale, without losing it off the card.',
                         baseline='spot feedback through the nominal knob sensitivity'),
}

SEAT_FORCE_N = .5            # a ball tip carrying less than this has left its pad
SEAT_GRACE_S = .05           # ignore the first contact solve after reset
SETTLED_KNOB_RAD_S = .05     # knobs must be at rest when the spot is scored
GOAL_RANGE_M = .012          # mirror.steer goal, per axis, on the target's mm scale
START_RANGE_M = .024         # the spot starts anywhere within this of the card centre, per axis (card half-size 30 mm) ...
START_MIN_DISTANCE_M = .006  # ... but at least this far from the goal
GAIN = .8                    # baseline correction gain per 50 Hz decision


def plate_angle(adj, travel):
    """Exact seat geometry: front-plate angle at which the ball tip touches the pad."""
    b = adj['ball_center_offset_m'] + travel; lever = adj['lever_m']
    c = adj['pad_offset_m'] - adj['ball_radius_m']
    return math.acos(c / math.hypot(lever, b)) - math.atan2(lever, b)


def sensitivity(sim):
    """Nominal spot motion (m on the target) per knob radian: (yaw -> u, pitch -> v).

    A yaw tilt a of a 45-degree mirror turns the beam by 2a horizontally; a pitch tilt
    about the in-plane horizontal axis turns it by sqrt(2) a vertically.
    """
    adj = sim.meta['adjusters']['yaw']; k = adj['thread_pitch_m'] / math.tau / adj['lever_m']
    distance = float(np.linalg.norm(sim.site(sim.meta['beam']['target_site']) - sim.site(sim.meta['beam']['mirror_site'])))
    return np.array([-2 * distance * k, math.sqrt(2) * distance * k])


def seat_forces(sim):
    m, d = sim.m, sim.d; forces = {}; f = np.zeros(6)
    for name, adj in sim.meta['adjusters'].items():
        pair = {m.geom(adj['tip_geom']).id, m.geom(adj['pad_geom']).id}; total = 0.
        for i in range(d.ncon):
            c = d.contact[i]
            if {c.geom1, c.geom2} == pair:
                mj.mj_contactForce(m, d, i, f); total += float(f[0])
        forces[name] = total
    return forces


def set_knobs(sim, angles):
    """Reset-time initial condition only: a consistent knob / screw / plate pose for the given knob angles."""
    s = sim
    for (name, adj), q in zip(s.meta['adjusters'].items(), angles):
        lo, hi = s.m.jnt_range[s.m.joint(adj['knob']).id]; q = float(np.clip(q, lo, hi))
        travel = q * adj['thread_pitch_m'] / math.tau
        for joint, value in ((adj['knob'], q), (adj['spindle'], travel), (adj['plate_joint'], plate_angle(adj, travel))):
            s.d.qpos[s.m.joint(joint).qposadr[0]] = value
        s.targets[adj['knob']] = q; s.d.ctrl[s.drives[adj['knob']]] = q
    mj.mj_forward(s.m, s.d)


def knobs_for_spot(sim, uv):
    """Knob angles that put the spot at uv on the card (a few Newton steps on the ray-traced spot)."""
    gain = sensitivity(sim); q = np.asarray(uv, float) / gain
    for _ in range(8):
        set_knobs(sim, q)
        spot = sim.beam.state()['spot_uv_m']
        if spot is None:
            break
        q = q - (np.array(spot) - uv) / gain
    set_knobs(sim, q)
    return q


def reset(task, rng):
    s = task.sim
    task.goal = np.zeros(2) if task.name == 'mirror.center' else rng.uniform(-GOAL_RANGE_M, GOAL_RANGE_M, 2)
    while True:      # seeded random start anywhere on the card, not on top of the goal
        start = rng.uniform(-START_RANGE_M, START_RANGE_M, 2)
        if np.linalg.norm(start - task.goal) >= START_MIN_DISTANCE_M:
            break
    knobs_for_spot(s, start)
    s.beam.show(); mj.mj_forward(s.m, s.d)
    task._mm = dict(start_spot=s.beam.state()['spot_uv_m'], start_goal_m=start.tolist(), left_target=False, label='Manual control')
    s.monitors = [lambda: _monitor(task)]


def _monitor(task):
    """Every physics step: the spot must stay on the target card."""
    s = task.sim
    if s.d.time > SEAT_GRACE_S and not s.beam.trace()['on_target']:
        task._mm['left_target'] = True


def metrics(task, result, contacts):
    s = task.sim; meta = s.meta; beam = s.beam.state()
    forces = seat_forces(s)
    seated = min(forces.values()) >= SEAT_FORCE_N
    if s.d.time > SEAT_GRACE_S and not seated:
        result['failure'] = 'mirror_unseated'
    elif task._mm['left_target']:
        result['failure'] = 'beam_left_target'
    uv = beam['spot_uv_m']
    error = float(np.linalg.norm(np.array(uv) - task.goal)) if uv is not None else float('inf')
    knob_speed = max(abs(float(s.d.qvel[s.m.joint(adj['knob']).dofadr[0]])) for adj in meta['adjusters'].values())
    settled = knob_speed < SETTLED_KNOB_RAD_S
    start_error = float(np.linalg.norm(np.array(task._mm['start_spot']) - task.goal))
    if beam['on_target'] and error < .5 * start_error:
        task.event('spot_moved_toward_goal')
    if beam['on_target'] and error < 3 * task.spec['tolerance_m']:
        task.event('spot_near_goal')
    if beam['on_target'] and error < task.spec['tolerance_m'] and settled and seated:
        task.event('spot_on_goal')
    result.update(success=bool(beam['on_target'] and error < task.spec['tolerance_m'] and settled and seated),
                  phase=task._mm['label'], error_m=error if math.isfinite(error) else .05, beam_on_target=beam['on_target'],
                  start_u_mm=task._mm['start_spot'][0] * 1000, start_v_mm=task._mm['start_spot'][1] * 1000, start_error_mm=start_error * 1000,
                  spot_u_mm=None if uv is None else uv[0] * 1000, spot_v_mm=None if uv is None else uv[1] * 1000,
                  goal_u_mm=float(task.goal[0] * 1000), goal_v_mm=float(task.goal[1] * 1000),
                  yaw_knob_rev=s.q('yaw_knob_angle') / math.tau, pitch_knob_rev=s.q('pitch_knob_angle') / math.tau,
                  mirror_yaw_mrad=s.q('mirror_yaw_angle') * 1000, mirror_pitch_mrad=s.q('mirror_pitch_angle') * 1000,
                  yaw_seat_N=forces['yaw'], pitch_seat_N=forces['pitch'], knob_speed_rad_s=knob_speed)


def baseline(task):
    """Spot feedback through the nominal knob-to-spot sensitivity (privileged geometry)."""
    s = task.sim; beam = s.beam.state()
    if not beam['on_target']:
        return {}
    done = task.result.get('success')
    task._mm['label'] = 'Hold on goal' if done else 'Turn knobs toward goal'
    error = np.array(beam['spot_uv_m']) - task.goal; gain = sensitivity(s)
    return {adj['knob']: s.q(adj['knob']) - GAIN * float(error[axis] / gain[axis])
            for axis, adj in enumerate(s.meta['adjusters'].values())}
