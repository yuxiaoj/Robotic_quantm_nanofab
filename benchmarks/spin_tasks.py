"""Spin coater tasks (012_spin_coater).

  spin.lid_open     lift the loose lid off the bowl and set it down on the lid pad.
  spin.chuck_mount  put the 2-inch vacuum chuck on the motor shaft: slide the hub over the shaft, turn the chuck
                    until its keyway is over the shaft key, slide it down over the key and push it onto its seat.

The fit is physical. The hub bore is 0.10 mm larger than the shaft. The shaft key is 3.0 mm wide and the keyway
3.3 mm, so the chuck goes past the top of the key only within about 1.4 degrees of the right angle; otherwise the
hub stops on the key, 8 mm above the seat. The last 5 mm push a friction ring down (6 N of dry friction), so the
chuck does not seat under its own weight (0.65 N): it must be pushed.

Success is judged from measured MuJoCo poses and contacts. The baselines drive the bench "hand" fixture (a mocap
weld at the chuck top or the lid knob). They use privileged state and are not robot demonstrations.
"""
import math

import numpy as np

from wafer_tasks import frame, quat_of, mat_of, _hand, _at, pair_force

TASKS = {
    'spin.lid_open': dict(asset='spin', title='Lift the lid off the spin coater and set it on the lid pad', seconds=20, tolerance_m=.020,
        description='Grip the lid by its knob, lift it clear of the bowl and set it down flat on the lid pad.',
        baseline='state-informed bench fixture'),
    'spin.chuck_mount': dict(asset='spin', title='Mount the vacuum chuck on the keyed motor shaft', seconds=40, tolerance_m=.0003,
        description='Carry the chuck over the motor shaft, turn it until the keyway in its hub is in line with the key on the shaft, '
                    'slide it down over the key and push it onto its seat. If the keyway is not in line, the hub stops on the key.',
        baseline='state-informed bench fixture'),
}

# ---- chuck mounting
SEAT_HEIGHT_M = .0003           # hub bottom within 0.3 mm of the seat
SEAT_RADIAL_M = .0003
SEAT_TILT = math.radians(1.)
KEY_FORCE_LIMIT_N = 10.         # pressing or twisting the hub against the key with more than this ...
KEY_FORCE_S = .05               # ... for longer than this is forcing it
SEAT_FORCE_LIMIT_N = 30.        # peak force of the chuck on its seat
SPINDLE_TURN_LIMIT = math.radians(15.)   # the motor shaft may not be dragged round by more than this
BOWL_FORCE_LIMIT_N = 5.
DROP_SPEED_M_S = .20            # a released chuck or lid moving faster than this was dropped
TIP_LIMIT = math.radians(45.)
# ---- lid
LID_TOLERANCE_M = .020          # lid centre within 20 mm of the pad centre
LID_TILT = math.radians(3.)
LID_PRESS_LIMIT = 3.            # held lid pushed on the pad with more than 3x its weight
# ---- baseline behaviour (changed by the validation's wrong runs)
BASELINE_YAW_ERROR = 0.         # keyway angle error when lowering the chuck (rad)
BASELINE_OFFSET_M = 0.          # sideways error over the shaft (m)
BASELINE_PUSH = True            # push the chuck onto its seat; False: let go when it meets the friction ring
BASELINE_RELEASE_HEIGHT_M = None   # let go this far above the seat instead of mounting
BASELINE_LOWER_SPEED_M_S = .012
BASELINE_LID_RELEASE_GAP_M = .0005
BASELINE_SEEK = False           # True: rest the hub on the key with a light push and turn until it drops in
BASELINE_GENTLE = False         # True: let go as soon as the hub meets the key instead of pushing on
BASELINE_LID_OFFSET_M = 0.      # set the lid down this far from the pad centre


def wrap(a):
    return (a + math.pi) % math.tau - math.pi


def chuck_state(sim):
    """Chuck pose relative to the shaft: height of the hub bottom above the seat, distance from the shaft axis,
    tilt, and the angle of the keyway from the key (0 = in line)."""
    o = sim.meta['spin']; pc, Rc = frame(sim, o['chuck']); ps, Rs = frame(sim, o['spindle'])
    rel = Rs.T @ (pc - ps); x = Rs.T @ Rc[:, 0]
    return dict(height=float(rel[2]), radial=float(math.hypot(rel[0], rel[1])), tilt=math.acos(float(np.clip(Rs[:, 2] @ Rc[:, 2], -1., 1.))),
                key_angle=math.atan2(x[1], x[0]))


def _q(sim, joint):
    return float(sim.d.qpos[sim.m.joint(joint).qposadr[0]])


def _pair_force(sim, body, geom_prefix):
    """Total contact force (N) between a body and the geoms whose name starts with geom_prefix. Every physics step."""
    import mujoco as mj
    m, d = sim.m, sim.d; b = m.body(body).id; total = 0.; f = np.zeros(6)
    for i in range(d.ncon):
        c = d.contact[i]; g1, g2 = int(c.geom1), int(c.geom2)
        for mine, other in ((g1, g2), (g2, g1)):
            if int(m.geom_bodyid[mine]) == b and sim.geom_names[other].startswith(geom_prefix):
                mj.mj_contactForce(m, d, i, f); total += float(np.linalg.norm(f[:3]))
    return total


# ------------------------------------------------------------------ reset
def reset(task, rng):
    import mujoco as mj
    s = task.sim; m, d = s.m, s.d; o = s.meta['spin']
    d.qpos[m.joint(o['spindle_joint']).qposadr[0]] = float(rng.uniform(-math.pi, math.pi))
    q = m.joint('chuck_free').qposadr[0]
    d.qpos[q:q + 2] += rng.uniform(-.010, .010, 2); yaw = float(rng.uniform(-math.pi, math.pi))
    d.qpos[q + 3:q + 7] = [math.cos(yaw / 2), 0, 0, math.sin(yaw / 2)]
    ql = m.joint('lid_free').qposadr[0]; yaw = float(rng.uniform(-math.pi, math.pi))
    d.qpos[ql + 3:ql + 7] = [math.cos(yaw / 2), 0, 0, math.sin(yaw / 2)]
    if task.name == 'spin.chuck_mount':       # the lid has already been taken off and lies on its pad
        mj.mj_forward(m, d); pad = s.site('lid_rest')
        d.qpos[ql:ql + 3] = [pad[0] + rng.uniform(-.008, .008), pad[1] + rng.uniform(-.008, .008), pad[2] + .0060]
    mj.mj_forward(m, d)
    s.home_fixture('chuck_grip' if task.name == 'spin.chuck_mount' else 'lid_grip')
    task._sp = dict(phase='reach', phase_t=0., spindle0=_q(s, o['spindle_joint']), lifted=False, released=None, was_gripped=False,
                    key_force=0., key_force_t=0., key_forced=False, peak_key_N=0., peak_seat_N=0., peak_ring_N=0., peak_bowl_N=0.,
                    drop_speed=0., peak_pad_N=0., press_t=0., pressed=False)
    s.monitors = [lambda: _monitor(task)]


def _monitor(task):
    """Every physics step: forces on the key, the seat, the ring and the bowl; speed of a released part."""
    s = task.sim; k = task._sp; dt = float(s.m.opt.timestep)
    body = 'chuck' if task.name == 'spin.chuck_mount' else 'lid'
    if k['was_gripped'] and not s.gripped and k['released'] is None and k['lifted']:
        k['released'] = float(s.d.time)
    k['was_gripped'] = bool(s.gripped)
    if k['released'] is not None and not s.gripped:
        v = s.d.qvel[s.m.joint(body + '_free').dofadr[0]:][:3]
        k['drop_speed'] = max(k['drop_speed'], float(np.linalg.norm(v)))
    if body == 'chuck':
        f = _pair_force(s, 'chuck', 'spindle__Key'); k['key_force'] = f; k['peak_key_N'] = max(k['peak_key_N'], f)
        k['key_force_t'] = k['key_force_t'] + dt if f > KEY_FORCE_LIMIT_N else 0.
        if k['key_force_t'] > KEY_FORCE_S: k['key_forced'] = True
        k['peak_seat_N'] = max(k['peak_seat_N'], _pair_force(s, 'chuck', 'base__Chuck_seat'))
        k['peak_ring_N'] = max(k['peak_ring_N'], _pair_force(s, 'chuck', 'seal_ring__'))
        k['peak_bowl_N'] = max(k['peak_bowl_N'], _pair_force(s, 'chuck', 'base__Bowl_wall'))
    else:
        f = _pair_force(s, 'lid', 'base__Lid_pad'); k['peak_pad_N'] = max(k['peak_pad_N'], f)
        weight = s.meta['spin']['lid_mass_kg'] * 9.81
        k['press_t'] = k['press_t'] + dt if s.gripped and f > LID_PRESS_LIMIT * weight else 0.
        if k['press_t'] > .02: k['pressed'] = True


# ------------------------------------------------------------------ metrics
def metrics(task, result, contacts):
    s = task.sim; k = task._sp; o = s.meta['spin']; n = task.name
    if n == 'spin.chuck_mount':
        c = chuck_state(s); h = c['height']; on_axis = c['radial'] < .0005 and c['tilt'] < math.radians(3.)
        ring = -_q(s, o['ring_joint']); turn = abs(wrap(_q(s, o['spindle_joint']) - k['spindle0']))
        if s.gripped and s.grip_target == 'chuck':
            task.event('chuck_gripped')
            if s.site('chuck_bore')[2] > s.meta['deck_height_m'] + .020:
                task.event('chuck_lifted'); k['lifted'] = True
        if k['lifted'] and on_axis and h < o['shaft_length_m'] - .002:
            task.event('hub_on_shaft')
        if 'hub_on_shaft' in task.visited and on_axis and abs(c['key_angle']) < o['key_angle_clearance_rad'] and h < o['shaft_length_m'] - .002:
            task.event('keyway_aligned')
        if on_axis and h < o['key_height_m'] - .0015:
            task.event('key_in_keyway')
        if ring > .001 and 'key_in_keyway' in task.visited:
            task.event('pushing_against_ring')
        seated = h < SEAT_HEIGHT_M and c['radial'] < SEAT_RADIAL_M and c['tilt'] < SEAT_TILT
        if seated:
            task.event('chuck_seated')
        if k['released'] is not None:
            task.event('chuck_released')
        vel = s.d.qvel[s.m.joint('chuck_free').dofadr[0]:][:6]
        still = np.linalg.norm(vel[:3]) < .002 and np.linalg.norm(vel[3:]) < .05
        clear = float(np.linalg.norm(s.d.mocap_pos[0] - s.site('chuck_grip'))) > .04
        if seated and not s.gripped and clear:
            task.event('fixture_retracted')
        result.update(success=bool(seated and k['released'] is not None and not s.gripped and still and clear),
                      error_m=max(h, 0.), height_above_seat_mm=h * 1000, radial_error_mm=c['radial'] * 1000, key_angle_error_deg=math.degrees(c['key_angle']),
                      key_angle_clearance_deg=math.degrees(o['key_angle_clearance_rad']), chuck_tilt_deg=math.degrees(c['tilt']),
                      ring_travel_mm=ring * 1000, key_force_N=k['key_force'], peak_key_force_N=k['peak_key_N'], peak_seat_force_N=k['peak_seat_N'],
                      peak_ring_force_N=k['peak_ring_N'], peak_bowl_force_N=k['peak_bowl_N'], spindle_turn_deg=math.degrees(turn),
                      release_speed_m_s=k['drop_speed'], gripped=bool(s.gripped), fixture_clear=bool(clear), seated=bool(seated))
        if k['key_forced']:
            result['failure'] = 'forced_against_key'
        elif turn > SPINDLE_TURN_LIMIT:
            result['failure'] = 'spindle_turned'
        elif k['peak_seat_N'] > SEAT_FORCE_LIMIT_N:
            result['failure'] = 'pushed_too_hard'
        elif k['peak_bowl_N'] > BOWL_FORCE_LIMIT_N:
            result['failure'] = 'struck_bowl'
        elif k['drop_speed'] > DROP_SPEED_M_S:
            result['failure'] = 'chuck_dropped'
        elif not s.gripped and (c['tilt'] > TIP_LIMIT or s.site('chuck_bore')[2] < s.meta['deck_height_m'] - .01):
            result['failure'] = 'chuck_tipped'
        return
    # ---- lid
    pl, Rl = frame(s, 'lid'); pad = s.site('lid_rest'); rim = o['rim_height_m']
    tilt = math.acos(float(np.clip(Rl[2, 2], -1., 1.))); d = pl[:2] - pad[:2]; err = float(np.linalg.norm(d))
    if s.gripped and s.grip_target == 'lid':
        task.event('lid_gripped')
        if pl[2] > rim + .012:
            task.event('lid_lifted'); k['lifted'] = True
    axis = s.site('seat')
    if k['lifted'] and float(np.linalg.norm(pl[:2] - axis[:2])) > o['lid_radius_m'] + .105:
        task.event('lid_clear_of_bowl')
    on_pad = pair_force(contacts, 'lid__', 'base__Lid_pad') > 0
    vel = s.d.qvel[s.m.joint('lid_free').dofadr[0]:][:6]
    still = np.linalg.norm(vel[:3]) < .002 and np.linalg.norm(vel[3:]) < .05
    placed = on_pad and err < LID_TOLERANCE_M and tilt < LID_TILT
    if placed:
        task.event('lid_on_pad')
    if k['released'] is not None:
        task.event('lid_released')
    clear = float(np.linalg.norm(s.d.mocap_pos[0] - s.site('lid_grip'))) > .04
    if placed and not s.gripped and clear:
        task.event('fixture_retracted')
    result.update(success=bool(placed and k['released'] is not None and not s.gripped and still and clear), error_m=err, lid_tilt_deg=math.degrees(tilt),
                  lid_height_above_rim_mm=float(pl[2] - rim) * 1000, on_pad=bool(on_pad), peak_pad_force_N=k['peak_pad_N'], release_speed_m_s=k['drop_speed'],
                  gripped=bool(s.gripped), fixture_clear=bool(clear))
    if k['drop_speed'] > DROP_SPEED_M_S:
        result['failure'] = 'lid_dropped'
    elif k['pressed']:
        result['failure'] = 'pressed_into_pad'
    elif not s.gripped and (tilt > TIP_LIMIT or pl[2] < s.meta['deck_height_m'] - .01):
        result['failure'] = 'lid_tipped'


# ------------------------------------------------------------------ baseline
def _rz(a):
    c, sn = math.cos(a), math.sin(a)
    return np.array([[c, -sn, 0], [sn, c, 0], [0, 0, 1.]])


def baseline(task):
    s = task.sim; k = task._sp; o = s.meta['spin']; dt = s.m.opt.timestep * 20
    k['phase_t'] += dt; phase = k['phase']; chuck = task.name == 'spin.chuck_mount'
    body = 'chuck' if chuck else 'lid'; grip = body + '_grip'

    def go(name):
        k['phase'] = name; k['phase_t'] = 0.

    if phase == 'reach':
        target = s.site(grip)
        if np.linalg.norm(s.d.mocap_pos[0] - target) < .0004: go('grab')
        return dict(tool_position=target.tolist())
    p, R = frame(s, body)
    if phase == 'grab':
        if s.gripped:
            k['rel_p'] = R.T @ (s.d.mocap_pos[0] - p); k['rel_R'] = R.T @ mat_of(s.d.mocap_quat[0]); k['start'] = (p.copy(), R.copy()); go('raise')
        return dict(grip=True)
    if phase == 'release':
        if k['phase_t'] > .3: go('retract')
        return dict(grip=False)
    if phase == 'retract':
        return dict(tool_position=(s.site(grip) + [0, 0, .07]).tolist()) if k['phase_t'] <= dt else {}
    rim = o['rim_height_m']
    if not chuck:
        pad = s.site('lid_rest') + [BASELINE_LID_OFFSET_M, 0, 0]; p0, R0 = k['start']; high = rim + .045
        if phase == 'raise':
            act = _hand(k, np.array([p0[0], p0[1], high]), R0)
            if _at(s, act): go('carry')
            return act
        if phase == 'carry':
            act = _hand(k, np.array([pad[0], pad[1], high]), R0)
            if _at(s, act): go('lower')
            return act
        if phase == 'lower':
            act = _hand(k, np.array([pad[0], pad[1], pad[2] + .006 + BASELINE_LID_RELEASE_GAP_M]), R0)
            v = s.d.qvel[s.m.joint('lid_free').dofadr[0]:][:3]
            if _at(s, act, .0003) and np.linalg.norm(v) < .002 and k['phase_t'] > .3: go('release')
            return act
        raise RuntimeError('Unknown lid baseline phase ' + phase)
    # ---- chuck
    ps, Rs = frame(s, o['spindle']); c = chuck_state(s); p0, R0 = k['start']
    side = Rs[:, 1] * BASELINE_OFFSET_M
    Rg = Rs @ _rz(BASELINE_YAW_ERROR)                  # keyway (+x of the chuck) over the key (+x of the spindle)
    over = lambda h: ps + Rs[:, 2] * h + side
    if phase == 'raise':
        act = _hand(k, np.array([p0[0], p0[1], rim + .020]), R0)
        if _at(s, act): go('carry')
        return act
    if phase == 'carry':                               # above the shaft, still at the yaw it was picked up with
        act = _hand(k, np.array([*(over(0)[:2]), rim + .020]), R0)
        if _at(s, act): go('turn')
        return act
    if phase == 'turn':                                # turn the keyway onto the key (or, when seeking, leave it as it is)
        Rt = R0 if BASELINE_SEEK else Rg
        act = _hand(k, np.array([*(over(0)[:2]), rim + .020]), Rt)
        if _at(s, act, .0006, .004) and k['phase_t'] > .3:
            k['h_cmd'] = c['height']; k['R_cmd'] = Rt.copy(); go('lower')
        return act
    if phase == 'lower':                               # straight down at a steady, slow speed
        stop_at = BASELINE_RELEASE_HEIGHT_M
        k['h_cmd'] -= (.05 if k['h_cmd'] > o['shaft_length_m'] + .004 else BASELINE_LOWER_SPEED_M_S if c['height'] > .0012 else .002) * dt
        ring = -_q(s, o['ring_joint'])
        if stop_at is not None and c['height'] <= stop_at:
            go('release'); return {}
        if BASELINE_SEEK and c['height'] < o['key_height_m'] + .0006 and c['height'] > o['key_height_m'] - .001:
            k['h_cmd'] = c['height'] - .0002; k['seek'] = 0.; go('seek'); return {}
        if BASELINE_GENTLE and k['key_force'] > 1.:
            go('release'); return {}
        if not BASELINE_PUSH and c['height'] < o['ring_top_m'] + .0004:
            go('release'); return {}
        if c['height'] < .00015 or k['h_cmd'] < -.0004:
            k['h_cmd'] = max(c['height'], 0.); go('settle')
        return _hand(k, over(k['h_cmd']), k['R_cmd'])
    if phase == 'seek':                                # resting lightly on the key: turn slowly until the keyway drops over it
        rate = min(.5, 2.5 * abs(c['key_angle'])); k['seek'] += dt
        k['R_cmd'] = k['R_cmd'] @ _rz(-rate * dt * (1 if c['key_angle'] > 0 else -1))
        if c['height'] < o['key_height_m'] - .0012 or k['seek'] > 15.:
            k['h_cmd'] = c['height']; go('lower_keyed')
        return _hand(k, over(k['h_cmd']), k['R_cmd'])
    if phase == 'lower_keyed':
        k['h_cmd'] -= (BASELINE_LOWER_SPEED_M_S if c['height'] > .0012 else .002) * dt
        if c['height'] < .00015 or k['h_cmd'] < -.0004:
            k['h_cmd'] = max(c['height'], 0.); go('settle')
        pc, Rc = frame(s, 'chuck')
        return _hand(k, over(k['h_cmd']), Rc if 'R_keyed' not in k else k['R_keyed'])
    if phase == 'settle':                              # stop pushing, then let go
        if k['phase_t'] > .3: go('release')
        return _hand(k, over(k['h_cmd']), frame(s, 'chuck')[1])
    raise RuntimeError('Unknown chuck baseline phase ' + phase)
