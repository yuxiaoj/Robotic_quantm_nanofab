"""150 mm wafer handling tasks (009_wafer_transfer).

  wafer.tweezer_transfer  take a wafer out of cassette A with the wafer tweezers and seat it in a slot of cassette B
  wafer.wand_transfer     the same with the button-operated vacuum wand: the cup must be in contact with the
                          wafer, and the wand button must stay pressed, for the whole time the wafer is carried
  wafer.cassette_load     carry the loaded cassette to the etch-tool station and seat its H-bar in the nest; while
                          it is carried the open side must face upward (any tilt above level), so no wafer can slide out

Success is judged from measured MuJoCo poses and contacts. The baselines drive the
bench "hand" fixture (a mocap weld that grips a tool or a cassette at its grip
site), the tweezer squeeze actuator and the wand button actuator. They use
privileged state and are not robot demonstrations.
"""
import math

import mujoco as mj
import numpy as np

TASKS = {
    'wafer.tweezer_transfer': dict(asset='wafer', title='Move a wafer between cassettes with wafer tweezers', seconds=40, tolerance_m=.0015,
        description='Pick up the wafer tweezers, grip the seeded wafer by its edge, lift it out of cassette A and seat it in the '
                    'seeded slot of cassette B without knocking the cassette or the other wafers, then withdraw the tool.',
        baseline='state-informed bench fixture'),
    'wafer.wand_transfer': dict(asset='wafer', title='Move a wafer between cassettes with the vacuum wand, button held and cup in contact throughout',
        seconds=45, tolerance_m=.0015,
        description='Put the wand cup on the back of the seeded wafer, press and hold the button, carry the wafer to the seeded slot '
                    'of cassette B with the button held and the cup in contact all the way, then release and withdraw.',
        baseline='state-informed bench fixture'),
    'wafer.cassette_load': dict(asset='wafer', title='Carry the loaded cassette tilted back and seat it in the etch-tool station',
        seconds=30, tolerance_m=.0008,
        description='Use the blue lifting tools on the loaded cassette. Keep hands off the cassette and wafers. '
                    'Carry it with the open side facing upward (any tilt above level) so no wafer slides out, bring it level '
                    'just above the station and seat its H-bar in the nest.',
        baseline='state-informed bench fixture'),
}

WAFER_FORCE_LIMIT_N = 3.        # wafer-to-cassette contact force (estimate, not a breakage rating)
RELEASE_GAP_LIMIT_M = .002      # the wafer must be let go within 2 mm of its seat, not dropped into the slot
DISTURB_LIMIT_M = .0015         # other wafers may not move more than this in their cassette
SEAT_TOL_XZ_M = .0015
SEAT_TOL_TILT = math.radians(1.5)
LOAD_TOL_XY_M = .0008
LOAD_TOL_Z_M = .0005
LOAD_TOL_ANGLE = math.radians(1.)
PRESS_LIMIT = 4.                # held cassette pushed on the station with > 4x its weight
EXTRACT_M = .175                # baseline lift that clears the cassette top
INSERT_GAP_M = .0004            # baseline release height above the seat
CARRY_CLEARANCE_M = .200        # baseline cassette carry height above the station stage
CARRY_TILT_MIN = math.radians(2.)       # carried cassette: the open side must face up, at least this far above horizontal.
                                        # Any tilt from here to upright (90 degrees) is accepted; only level or open-side-down carrying fails.
CARRY_TILT_BASELINE = math.radians(15.) # baseline tilt-back while carrying
CARRY_TILT_ZONE_M = .030        # the tilt rule applies while the cassette is more than this above its seat
TILT_GRACE_S = .25              # ... and has broken the rule for longer than this
WAND_SEATED_N = .5              # the cup counts as seated on the wafer once suction presses it on with this force
BUTTON_GRACE_S = .04            # a carried wafer may lose button or cup contact for no longer than this
TOOLS = {'wafer.tweezer_transfer': 'tweezer', 'wafer.wand_transfer': 'wand', 'wafer.cassette_load': 'cassette_a'}


# ------------------------------------------------------------------ helpers
def frame(sim, name):
    b = sim.m.body(name).id
    return sim.d.xpos[b].copy(), sim.d.xmat[b].reshape(3, 3).copy()


def quat_of(R):
    q = np.zeros(4); mj.mju_mat2Quat(q, np.asarray(R, float).reshape(9)); return q


def mat_of(q):
    R = np.zeros(9); mj.mju_quat2Mat(R, np.asarray(q, float)); return R.reshape(3, 3)


def angle_between(Ra, Rb):
    return math.acos(float(np.clip((np.trace(Ra.T @ Rb) - 1) / 2, -1., 1.)))


def slot_local(meta, k):
    c = meta['cassette']
    return np.array([0., c['first_slot_y_m'] + c['pitch_m'] * (k - 1), c['wafer_center_z_m']])


def in_cassette(sim, wafer, cassette):
    """Wafer centre in the cassette frame, nearest slot number and tilt of the wafer normal from the stack axis."""
    pw, Rw = frame(sim, wafer); pc, Rc = frame(sim, cassette); c = sim.meta['cassette']
    local = Rc.T @ (pw - pc)
    slot = int(round((local[1] - c['first_slot_y_m']) / c['pitch_m'])) + 1
    tilt = math.acos(min(1., abs(float(Rw[:, 2] @ Rc[:, 1]))))
    return local, slot, tilt


def seated(sim, wafer, cassette, slot, tol_xz=SEAT_TOL_XZ_M, tol_tilt=SEAT_TOL_TILT):
    local, _, tilt = in_cassette(sim, wafer, cassette)
    d = local - slot_local(sim.meta, slot)
    return bool(abs(d[1]) < sim.meta['cassette']['pitch_m'] / 2 and math.hypot(d[0], d[2]) < tol_xz and tilt < tol_tilt), d, tilt


def pair_force(contacts, a, b):
    return sum(c['normal_N'] for c in contacts if (a in c['a'] and b in c['b']) or (a in c['b'] and b in c['a']))


def touching(contacts, a, b):
    return any((a in c['a'] and b in c['b']) or (a in c['b'] and b in c['a']) for c in contacts)


# ------------------------------------------------------------------ reset
def reset(task, rng):
    s = task.sim; m, d = s.m, s.d; meta = s.meta
    wafers = meta['wafer']['bodies']

    def move(names, pivot, shift, yaw):
        """Rigidly move free bodies about a pivot (reset-time initial condition)."""
        c, sn = math.cos(yaw), math.sin(yaw); Rz = np.array([[c, -sn, 0], [sn, c, 0], [0, 0, 1.]])
        qz = np.array([math.cos(yaw / 2), 0, 0, math.sin(yaw / 2)])
        for n in names:
            q = m.joint(n + '_free').qposadr[0]
            d.qpos[q:q + 3] = pivot + Rz @ (d.qpos[q:q + 3] - pivot) + [shift[0], shift[1], 0.]
            out = np.zeros(4); mj.mju_mulQuat(out, qz, d.qpos[q + 3:q + 7]); d.qpos[q + 3:q + 7] = out

    for cas, extra in (('cassette_a', wafers), ('cassette_b', [])):
        q = m.joint(cas + '_free').qposadr[0]
        centre = d.qpos[q:q + 3] + [0., meta['cassette']['length_m'] / 2, 0.]
        move([cas] + extra, centre, rng.uniform(-.004, .004, 2), float(rng.uniform(-.03, .03)))
    for tool in ('tweezer', 'wand'):
        q = m.joint(tool + '_free').qposadr[0]
        move([tool], d.qpos[q:q + 3].copy(), rng.uniform(-.004, .004, 2), float(rng.uniform(-.05, .05)))
    mj.mj_forward(m, d)
    tool = TOOLS[task.name]
    s.home_fixture(tool + '_grip')
    pick = int(rng.integers(len(wafers))); goal_slot = int(rng.integers(3, 24))
    s.monitors = [lambda: _monitor(task)]
    task._wf = dict(phase='reach', phase_t=0., tool=tool, wafer=wafers[pick], source_slot=meta['wafer']['initial_slots'][pick],
                    goal_slot=goal_slot, start={w: in_cassette(s, w, 'cassette_a')[0] for w in wafers},
                    peak_wafer_N=0., peak_station_N=0., press_steps=0, gripped_by_tool=False,
                    was_held=False, release_gap=None, carried=False, carry_t=0., button_off_t=0., contact_off_t=0.,
                    button_released=False, contact_lost=False, min_cup_N=None, min_button_N=None, min_open_angle=None, low_tilt_t=0., untilted=False)


# ------------------------------------------------------------------ per-step rules
def open_side_angle(sim, cassette='cassette_a'):
    """Angle of the cassette's open side (its +z axis) above horizontal: 90 degrees standing on the bench, 0 with the wafers level."""
    return math.asin(float(np.clip(frame(sim, cassette)[1][2, 2], -1., 1.)))


def wafer_off_seat(sim, wafer):
    """True once the wafer is clear of both cassettes' seats (more than 3 mm above its seated height in either)."""
    z = sim.meta['cassette']['wafer_center_z_m']
    return all(in_cassette(sim, wafer, c)[0][2] > z + .003 for c in sim.meta['cassette']['bodies'])


def _monitor(task):
    """Every physics step: wand contact and button while a wafer is carried; cassette tilt while it is carried."""
    s = task.sim; k = task._wf; dt = float(s.m.opt.timestep)
    if task.name == 'wafer.wand_transfer':
        w = k['wafer']; bodies, cup_N = s.vacuum.contacts(); touching_w = w in bodies
        carried = wafer_off_seat(s, w)
        if carried and (touching_w or k['carried']):
            # The wafer is in the air on the wand: the cup must touch it and the button must be held, all the time.
            k['carried'] = True; k['carry_t'] += dt
            button_N = s.vacuum.button_force()
            k['min_cup_N'] = cup_N if k['min_cup_N'] is None else min(k['min_cup_N'], cup_N)
            k['min_button_N'] = button_N if k['min_button_N'] is None else min(k['min_button_N'], button_N)
            k['button_off_t'] = 0. if s.vacuum.pressed else k['button_off_t'] + dt
            k['contact_off_t'] = 0. if touching_w else k['contact_off_t'] + dt
            if k['button_off_t'] > BUTTON_GRACE_S: k['button_released'] = True
            if k['contact_off_t'] > BUTTON_GRACE_S: k['contact_lost'] = True
        elif not carried:
            k['carried'] = False; k['button_off_t'] = 0.; k['contact_off_t'] = 0.
    elif task.name == 'wafer.cassette_load' and s.gripped and s.grip_target == 'cassette_a':
        height = float(frame(s, 'cassette_a')[0][2] - s.meta['station']['seated_origin_m'][2])
        lifted = float(frame(s, 'cassette_a')[0][2]) > s.meta['deck_height_m'] + .02
        if lifted and height > CARRY_TILT_ZONE_M:
            angle = open_side_angle(s)
            k['min_open_angle'] = angle if k['min_open_angle'] is None else min(k['min_open_angle'], angle)
            k['low_tilt_t'] = k['low_tilt_t'] + dt if angle < CARRY_TILT_MIN else 0.
            if k['low_tilt_t'] > TILT_GRACE_S: k['untilted'] = True
        else:
            k['low_tilt_t'] = 0.


# ------------------------------------------------------------------ metrics
def metrics(task, result, contacts):
    s = task.sim; n = task.name; k = task._wf; meta = s.meta
    deck = meta['deck_height_m']; wafers = meta['wafer']['bodies']
    if n == 'wafer.cassette_load':
        return _load_metrics(task, result, contacts)
    w = k['wafer']; tool = k['tool']; pw, Rw = frame(s, w)
    if tool == 'tweezer':
        grip = touching(contacts, 'tweezer__Paddle_pad', w + '__') and touching(contacts, 'tweezer_jaw__Finger_pad', w + '__')
        tool_contact = touching(contacts, 'tweezer', w + '__')
        tip = s.site('tweezer_paddle')
    else:
        grip = s.vacuum.on and w in s.vacuum.contacts()[0]      # suction on and the cup pads pressing on this wafer
        tool_contact = touching(contacts, 'wand', w + '__')
        tip = s.site('wand_tip_end')
    if grip and s.gripped and s.grip_target == tool:
        task.event('wafer_gripped'); k['gripped_by_tool'] = True
    local_a, _, _ = in_cassette(s, w, 'cassette_a')
    if grip and k['gripped_by_tool'] and local_a[2] > meta['cassette']['wafer_center_z_m'] + .150:
        task.event('wafer_extracted')
    force = pair_force(contacts, w + '__', 'cassette_')
    if 'wafer_gripped' in task.visited:
        k['peak_wafer_N'] = max(k['peak_wafer_N'], force)
    ok, err, tilt = seated(s, w, 'cassette_b', k['goal_slot'])
    # Height above the goal seat at the moment the tool lets go (only meaningful over the goal slot).
    if k['was_held'] and not grip and 'wafer_extracted' in task.visited and k['release_gap'] is None:
        over = abs(err[1]) < meta['cassette']['pitch_m'] / 2 and abs(err[0]) < .003
        k['release_gap'] = float(err[2]) if over else float('inf')
        task.event('wafer_released')
    k['was_held'] = bool(grip)
    vel = s.d.qvel[s.m.joint(w + '_free').dofadr[0]:][:6]
    still = np.linalg.norm(vel[:3]) < .002 and np.linalg.norm(vel[3:]) < .05
    resting = 'wafer_extracted' in task.visited and ok and still and not tool_contact
    retracted = float((tip - pw) @ frame(s, 'cassette_b')[1][:, 2]) > .075 + .020
    if resting:
        task.event('wafer_seated')
    if resting and retracted:
        task.event('tool_retracted')
    disturbed = 0.
    for other in wafers:
        if other != w:
            disturbed = max(disturbed, float(np.linalg.norm(in_cassette(s, other, 'cassette_a')[0] - k['start'][other])))
    _, in_slot, _ = in_cassette(s, w, 'cassette_b')
    result.update(success=resting and retracted, error_m=float(np.linalg.norm(err)), wafer=w, goal_slot=k['goal_slot'], source_slot=k['source_slot'],
                  nearest_slot=in_slot, wafer_tilt_deg=math.degrees(tilt), wafer_held=bool(grip), tool_in_hand=s.grip_target,
                  peak_wafer_cassette_N=k['peak_wafer_N'], other_wafer_shift_m=disturbed, release_gap_m=k['release_gap'], tool_retracted=bool(retracted),
                  **({'suction_on': bool(s.vacuum.on), 'button_force_N': s.vacuum.button_force(), 'button_pressed': bool(s.vacuum.pressed),
                      'cup_contact_N': s.vacuum.contacts()[1], 'cup_touching_wafer': w in s.vacuum.contacts()[0],
                      'carry_time_s': k['carry_t'], 'min_cup_contact_while_carried_N': k['min_cup_N'],
                      'min_button_force_while_carried_N': k['min_button_N'],
                      'button_held_throughout': k['carry_t'] > 0 and not k['button_released'],
                      'cup_contact_throughout': k['carry_t'] > 0 and not k['contact_lost']} if tool == 'wand' else
                     {'jaw_angle_rad': s.q('tweezer_jaw_angle')}))
    if tool == 'wand':
        if k['carried'] and s.vacuum.pressed and w in s.vacuum.contacts()[0]:
            task.event('carried_with_button_held')
        result['success'] = bool(result['success'] and not k['button_released'] and not k['contact_lost'])
    if pw[2] < deck + .040 and not grip:
        result['failure'] = 'wafer_dropped'
    elif tool == 'wand' and k['button_released']:
        result['failure'] = 'button_released_while_carrying'
    elif tool == 'wand' and k['contact_lost']:
        result['failure'] = 'cup_lost_contact_while_carrying'
    elif k['release_gap'] is not None and k['release_gap'] > RELEASE_GAP_LIMIT_M:
        result['failure'] = 'wafer_released_above_seat'
    elif k['peak_wafer_N'] > WAFER_FORCE_LIMIT_N:
        result['failure'] = 'wafer_struck_cassette'
    elif disturbed > DISTURB_LIMIT_M:
        result['failure'] = 'other_wafer_disturbed'


def _load_metrics(task, result, contacts):
    s = task.sim; k = task._wf; meta = s.meta; st = meta['station']
    pc, Rc = frame(s, 'cassette_a')
    goal_p = np.array(st['seated_origin_m']); goal_R = mat_of(st['seated_quaternion_wxyz'])
    d = pc - goal_p; angle = angle_between(Rc, goal_R)
    if s.gripped and s.grip_target == 'cassette_a':
        task.event('cassette_gripped')
        if pc[2] > meta['deck_height_m'] + .02:
            task.event('cassette_lifted')
    on_station = pair_force(contacts, 'cassette_a__', 'base__')
    k['peak_station_N'] = max(k['peak_station_N'], on_station if 'cassette_lifted' in task.visited else 0.)
    weight = float(s.m.body_subtreemass[s.m.body('cassette_a').id] + len(meta['wafer']['bodies']) * meta['wafer']['mass_kg']) * 9.81
    k['press_steps'] = k['press_steps'] + 1 if s.gripped and 'cassette_lifted' in task.visited and on_station > PRESS_LIMIT * weight else 0
    kept = True; worst = 0.; lost = False
    for w, slot in zip(meta['wafer']['bodies'], meta['wafer']['initial_slots']):
        local = in_cassette(s, w, 'cassette_a')[0] - slot_local(meta, slot)
        radial = math.hypot(local[0], local[2]); worst = max(worst, radial, abs(local[1]))
        kept = kept and abs(local[1]) < meta['cassette']['pitch_m'] / 2 and radial < .003
        lost = lost or radial > .030 or abs(local[1]) > .004
    vel = s.d.qvel[s.m.joint('cassette_a_free').dofadr[0]:][:6]
    placed = math.hypot(d[0], d[1]) < LOAD_TOL_XY_M and abs(d[2]) < LOAD_TOL_Z_M and angle < LOAD_TOL_ANGLE
    resting = ('cassette_lifted' in task.visited and placed and not s.gripped and on_station > 0
               and np.linalg.norm(vel[:3]) < .002 and np.linalg.norm(vel[3:]) < .05)
    clear = float(np.linalg.norm(s.d.mocap_pos[0] - s.site('cassette_a_grip'))) > .05
    if placed:
        task.event('hbar_in_nest')
    if resting:
        task.event('cassette_released_in_nest')
    if resting and clear:
        task.event('fixture_retracted')
    if k['min_open_angle'] is not None and not k['untilted'] and placed:
        task.event('carried_tilted_back')
    result.update(success=resting and clear and kept and not k['untilted'], open_side_angle_deg=math.degrees(open_side_angle(s)),
                  min_carry_tilt_deg=None if k['min_open_angle'] is None else math.degrees(k['min_open_angle']),
                  required_carry_tilt_deg=math.degrees(CARRY_TILT_MIN), error_m=float(np.linalg.norm(d)), xy_error_m=float(math.hypot(d[0], d[1])), height_error_m=float(d[2]),
                  angle_error_deg=math.degrees(angle), wafers_in_slots=bool(kept), worst_wafer_shift_m=worst,
                  peak_station_N=k['peak_station_N'], gripped=bool(s.gripped), fixture_clear=bool(clear))
    if lost:
        result['failure'] = 'wafer_left_cassette'
    elif k['untilted']:
        result['failure'] = 'carried_without_tilt'
    elif k['press_steps'] > 5:
        result['failure'] = 'pressed_into_station'
    elif pc[2] < meta['deck_height_m'] - .01:
        result['failure'] = 'cassette_dropped'


# ------------------------------------------------------------------ baselines
def _hand(k, p_tool, R_tool):
    """Hand-fixture command that puts the gripped tool at the given pose (rigid offset captured at the grip)."""
    return dict(tool_position=(p_tool + R_tool @ k['rel_p']).tolist(), tool_quaternion=quat_of(R_tool @ k['rel_R']).tolist())


def _at(s, action, tol=.0006, tol_ang=.01):
    """True when the hand fixture has reached the commanded pose."""
    p = np.array(action['tool_position']); ok = np.linalg.norm(s.d.mocap_pos[0] - p) < tol
    if 'tool_quaternion' in action:
        q = np.array(action['tool_quaternion']); q = q / np.linalg.norm(q)
        ok = ok and 2 * math.acos(min(1., abs(float(q @ s.d.mocap_quat[0])))) < tol_ang
    return bool(ok)


def _eased(s, k, action, ramp_s=.4, gain=.2):
    """The same hand command, approached gently: the hand speeds up over ramp_s at the start of a phase and slows
    down over the last centimetre, instead of starting and stopping at full speed. A loaded cassette is carried
    this way so that no wafer is jolted in its slot."""
    goal = np.array(action['tool_position']); cur = s.d.mocap_pos[0].copy(); d = goal - cur; dist = float(np.linalg.norm(d))
    if dist < 1e-6: return action
    full = s.meta['fixture']['linear_speed_m_s'] * .02          # farthest the hand moves in one 20 ms command
    step = min(dist, max(full * min(1., k['phase_t'] / ramp_s), .0001), max(gain * dist, .0001))
    return dict(action, tool_position=(cur + d / dist * step).tolist())


def baseline(task):
    s = task.sim; k = task._wf; n = task.name; meta = s.meta
    k['phase_t'] += s.m.opt.timestep * 20
    phase = k['phase']; tool = k['tool']

    def go(name):
        k['phase'] = name; k['phase_t'] = 0.

    # ---- pick up the tool (or the cassette) with the hand fixture
    if phase == 'reach':
        target = s.site(tool + '_grip')
        if np.linalg.norm(s.d.mocap_pos[0] - target) < .0005: go('grab')
        return dict(tool_position=target.tolist())
    if phase == 'grab':
        if s.gripped:
            p, R = frame(s, tool); hand_R = mat_of(s.d.mocap_quat[0])
            k['rel_p'] = R.T @ (s.d.mocap_pos[0] - p); k['rel_R'] = R.T @ hand_R
            k['lift_from'] = (p.copy(), R.copy()); go('raise')
        return dict(grip=True)
    p_tool, R_tool = frame(s, tool)
    if n == 'wafer.cassette_load':
        return _load_baseline(task, go, p_tool, R_tool)
    if phase == 'raise':
        p0, R0 = k['lift_from']; act = _hand(k, p0 + [0, 0, .15], R0)
        if _at(s, act): go('orient')
        return act
    w = k['wafer']; pw, Rw = frame(s, w); t = meta['wafer']['thickness_m']
    half = meta['wafer']['diameter_m'] / 2

    def tool_pose(cassette, wafer_centre, lift, gap, normal=None):
        """Tool pose that presents its gripping face to the back of a wafer centred at wafer_centre.

        The wafer leans up to about 0.7 degrees in its slot, so the tool is squared to the
        measured wafer plane (normal) when picking, and to the cassette when placing.
        """
        _, Rc = frame(s, cassette); yc = Rc[:, 1] if normal is None else normal
        zc = Rc[:, 2] - yc * float(Rc[:, 2] @ yc); zc = zc / np.linalg.norm(zc); xc = np.cross(yc, zc)
        if tool == 'tweezer':
            R = np.column_stack([-zc, -xc, yc])
            # Paddle face 1.2 mm below the tool axis; wafer edge stops 1 mm short of the back wall.
            p = wafer_centre + zc * (half + .112 + lift) + yc * (-t / 2 - gap + .0012)
        else:
            R = np.column_stack([-zc, xc, -yc])
            cup = wafer_centre + zc * (.040 + lift) + yc * (-t / 2 - gap)
            p = cup - R @ k['cup_local']
        return p, R

    if tool == 'wand' and 'cup_local' not in k:
        k['cup_local'] = R_tool.T @ (s.site('wand_cup_face') - p_tool)
    gap = .00015 if tool == 'tweezer' else .002
    held = {'tweezer_jaw_angle': meta['tweezer']['parallel_rad'] + .02} if tool == 'tweezer' else {'wand_button_travel': meta['vacuum'].get('button_travel_m', .002)}
    if 'pick_centre' not in k:
        yc = frame(s, 'cassette_a')[1][:, 1]
        k['pick_centre'] = pw.copy(); k['pick_normal'] = Rw[:, 2] * (1. if Rw[:, 2] @ yc > 0 else -1.)
    hover = tool_pose('cassette_a', k['pick_centre'], .050 if tool == 'tweezer' else .120, gap, k['pick_normal'])
    if phase == 'orient':       # turn the tool tip-down above the mat, at the travel height
        p0, _ = k['lift_from']; act = _hand(k, np.array([p0[0], p0[1], hover[0][2]]), hover[1])
        if _at(s, act): go('hover')
        return act
    if phase == 'hover':
        act = _hand(k, *hover)
        if _at(s, act): go('descend')
        return act
    if phase == 'descend':
        act = _hand(k, *tool_pose('cassette_a', k['pick_centre'], 0., gap, k['pick_normal']))
        if _at(s, act, .0003) and k['phase_t'] > .3: go('close' if tool == 'tweezer' else 'touch')
        return act
    if phase == 'touch':        # wand: advance the cup until its pads meet the wafer back (measured contact)
        k.setdefault('touch_gap', gap)
        if w in s.vacuum.contacts()[0] or k['touch_gap'] < -.0015:
            go('close')
        else:
            k['touch_gap'] -= .00004        # 2 mm/s
        return _hand(k, *tool_pose('cassette_a', k['pick_centre'], 0., k['touch_gap'], k['pick_normal']))
    if phase == 'close':        # squeeze the tweezers / hold the wand button
        gripped = task.result.get('wafer_held') and (tool != 'wand' or s.vacuum.contacts()[1] >= WAND_SEATED_N)
        if gripped and k['phase_t'] > .8:
            k['wafer_local'] = R_tool.T @ (pw - p_tool); k['hold_pose'] = (p_tool.copy(), R_tool.copy()); go('extract')
        if tool == 'wand':      # keep the cup where it met the wafer while the button is pressed
            return {**_hand(k, *tool_pose('cassette_a', k['pick_centre'], 0., k['touch_gap'], k['pick_normal'])), **held}
        return dict(held)
    if phase == 'extract':
        p0, R0 = k['hold_pose']; zc = frame(s, 'cassette_a')[1][:, 2]
        act = _hand(k, p0 + zc * EXTRACT_M, R0)
        if _at(s, act): k['wafer_local'] = R_tool.T @ (pw - p_tool); go('carry')
        return {**act, **held}

    def place_pose(lift):
        """Tool pose that puts the held wafer (measured in the tool frame) over the goal slot."""
        pc, Rc = frame(s, 'cassette_b')
        centre = pc + Rc @ slot_local(meta, k['goal_slot']) + Rc[:, 2] * lift
        _, R = tool_pose('cassette_b', centre, 0., 0.)
        return centre - R @ k['wafer_local'], R

    if phase == 'carry':
        act = _hand(k, *place_pose(EXTRACT_M))
        if _at(s, act) and k['phase_t'] > .5: k['wafer_local'] = R_tool.T @ (pw - p_tool); go('insert')
        return {**act, **held}
    if phase == 'insert':
        act = _hand(k, *place_pose(INSERT_GAP_M))
        if _at(s, act, .0003) and k['phase_t'] > .5: go('open')
        return {**act, **held}
    if phase == 'open':
        if k['phase_t'] > .7:
            k['hold_pose'] = (p_tool.copy(), R_tool.copy()); go('back_off' if tool == 'wand' else 'withdraw')
        return {'tweezer_jaw_angle': 0.} if tool == 'tweezer' else {'wand_button_travel': 0.}
    if phase == 'back_off':     # wand: move the cup 2 mm off the wafer back before lifting out
        p0, R0 = k['hold_pose']; yc = frame(s, 'cassette_b')[1][:, 1]
        act = _hand(k, p0 - yc * .002, R0)
        if _at(s, act, .0003): k['hold_pose'] = (p0 - yc * .002, R0); go('withdraw')
        return act
    if phase == 'withdraw':
        p0, R0 = k['hold_pose']; zc = frame(s, 'cassette_b')[1][:, 2]
        return _hand(k, p0 + zc * (.140 if tool == 'wand' else .060), R0)
    raise RuntimeError('Unknown wafer baseline phase ' + phase)


def _load_baseline(task, go, pc, Rc):
    s = task.sim; k = task._wf; st = s.meta['station']; phase = k['phase']
    goal_p = np.array(st['seated_origin_m']); goal_R = mat_of(st['seated_quaternion_wxyz'])
    if phase == 'raise':
        p0, R0 = k['lift_from']; act = _hand(k, p0 + [0, 0, st['seated_origin_m'][2] + CARRY_CLEARANCE_M - p0[2]], R0)
        if _at(s, act): go('carry')
        return act
    # Carry pose: the seated pose turned back about the station x axis, so the open side (which faces +y when
    # seated) points 15 degrees above horizontal and the wafers lean on the closed H-bar end instead of sliding out.
    # Ease the final rotation so loose wafers stay seated when the lifters
    # decelerate. The bar stays inside the station approach zone throughout.
    fraction = min(1., k['phase_t'] / 1.6) if phase == 'level' else 0.
    blend = fraction * fraction * (3 - 2 * fraction)
    angle = (1 - blend) * CARRY_TILT_BASELINE
    c, sn = math.cos(angle), math.sin(angle)
    tilt_R = np.array([[1., 0, 0], [0, c, -sn], [0, sn, c]]) @ goal_R
    if phase == 'carry':        # turn the cassette onto its H-bar end, tilted back, while moving above the other cassette
        act = _hand(k, goal_p + [0, 0, CARRY_CLEARANCE_M], tilt_R)
        if _at(s, act) and k['phase_t'] > 1.: go('approach')
        return _eased(s, k, act)
    if phase == 'approach':     # come down over the nest, still tilted back
        act = _hand(k, goal_p + [0, 0, .028], tilt_R)
        if _at(s, act) and k['phase_t'] > .5: go('level')
        return _eased(s, k, act)
    if phase == 'level':        # only now, just above the stage, bring the cassette level
        act = _hand(k, goal_p + [0, 0, .028 - .008 * blend], tilt_R)
        if _at(s, act) and fraction == 1: go('lower')
        return act
    v = s.d.qvel[s.m.joint('cassette_a_free').dofadr[0]:][:3]
    if phase == 'lower':        # stop 1 mm above the stage and let the cassette come to rest
        act = _hand(k, goal_p + [0, 0, .001], goal_R)
        if _at(s, act, .0002) and np.linalg.norm(v) < .0005 and k['phase_t'] > .5:
            # One static correction from the measured cassette pose (the weld sags slightly under load).
            k['set_down'] = s.d.mocap_pos[0] + (goal_p + [0, 0, .0003] - pc); go('set_down')
        return act
    if phase == 'set_down':
        if np.linalg.norm(s.d.mocap_pos[0] - k['set_down']) < .00005 and np.linalg.norm(v) < .0005 and k['phase_t'] > .4: go('release')
        return dict(tool_position=k['set_down'].tolist())
    if phase == 'release':
        if k['phase_t'] > .5: go('retract')
        return dict(grip=False)
    if phase == 'retract':
        return dict(tool_position=(s.site('cassette_a_grip') + [0, 0, .10]).tolist()) if k['phase_t'] <= .02 else {}
    raise RuntimeError('Unknown cassette baseline phase ' + phase)
