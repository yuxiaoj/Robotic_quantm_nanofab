"""Lock-in amplifier tasks (014_lockin_bnc), revision 3.

  lockin.bnc_connect     take the BNC plug from the bench and lock it onto the front-panel jack named by the task.
  lockin.bnc_disconnect  the plug starts locked on that jack: unlock it, pull it off and lay it back on the mat.

The bayonet is contact geometry to MIL-STD-348B: two round studs on the jack; in the nut, two axial entry grooves,
each leading into a 15-degree helical slot that ends in a detent pocket. The nut's grooves must be over the studs
or the nut stops on them. Slid on, the studs reach the end of the entry grooves; turning the nut clockwise then
makes the slots ride over the studs, which draws the nut on (the last part against its spring, up to 16 N). After
a quarter turn the studs drop 0.5 mm back into the pockets. Locked, the nut cannot be pulled off; it comes off by
turning it back (pushing it in first makes that easy).

Success is judged from measured MuJoCo poses and contact forces. The baselines drive the bench "hand" fixture
with privileged state; they are not robot demonstrations.
"""
import math

import numpy as np

from wafer_tasks import frame, quat_of, mat_of, _hand, _at

TASKS = {
    'lockin.bnc_connect': dict(asset='lockin', title='Connect the BNC cable to the named front-panel jack', seconds=40, tolerance_m=.00025,
        description='Pick the plug up by its coupling nut, line it up with the jack named in the task, turn the nut until its two entry grooves are over the two studs, '
                    'slide it on until the studs reach the end of the grooves, turn the nut a quarter turn clockwise (the slots draw it on and it snaps into its pockets) and let go.',
        baseline='state-informed bench fixture'),
    'lockin.bnc_disconnect': dict(asset='lockin', title='Unlock the BNC plug and lay the cable back on the mat', seconds=40, tolerance_m=.040,
        description='The plug is locked on the jack named in the task. Push the coupling nut in, turn it a quarter turn anticlockwise so the studs run back along the slots, pull the plug straight off and lay it on the bench mat.',
        baseline='state-informed bench fixture'),
}

# ---- grading
LOCK_DEPTH_M = .00025           # nut face within 0.25 mm of the locked depth (9.85 mm past the jack mouth)
LOCK_ANGLE = math.radians(8.)   # nut within 8 degrees of the quarter-turn position
LOCK_SPRING_M = .0003           # spring still compressed by at least 0.3 mm (the studs sit in the pockets)
STUD_FORCE_LIMIT_N = 60.        # nut pressed or twisted against the studs with more than this ...
PUSH_LIMIT_N = 60.              # ... or the plug pressed on the jack with more than this ...
FORCE_S = .02                   # ... for longer than this
PANEL_LIMIT_N = 20.             # plug against the panel, a key or the knob
KINK_RAD = .80                  # a cable joint bent further than this (bend radius under 38 mm) ...
KINK_S = .05                    # ... for this long
DROP_SPEED_M_S = .30           # a released plug moving faster than this ...
DROP_TRAVEL_M = .005            # ... after travelling more than this from where it was let go was dropped
REST_TOLERANCE_M = .040         # disconnect: nut within 40 mm of where the plug is kept on the mat
# ---- baseline behaviour (changed by the validation's wrong runs)
BASELINE_YAW_ERROR = 0.         # groove angle error when sliding the nut on (rad)
BASELINE_OFFSET_M = 0.          # sideways error in front of the jack (m)
BASELINE_PUSH_N = 3.            # push along the plug while sliding on and turning
BASELINE_TWIST = 1.             # fraction of the quarter turn made before letting go (0: slide on and let go)
BASELINE_DIRECTION = 1.         # -1: turn the nut anticlockwise
BASELINE_JACK = None            # go to this jack instead of the target
BASELINE_DROP = False           # let go in the air
BASELINE_SPEED_M_S = .010       # sliding-on speed
BASELINE_TURN_RAD_S = 2.        # turning speed
BASELINE_PULL_LOCKED = False    # disconnect: pull without unlocking
BASELINE_UNLOCK_PUSH_N = 20.    # disconnect: push on the nut before turning it back (0: just turn it back)

_DEFAULTS = {n: v for n, v in list(globals().items()) if n.startswith('BASELINE_')}


def wrap_pi(a):
    """Wrap to (-pi/2, pi/2]: the bayonet repeats every half turn."""
    return (a + math.pi / 2) % math.pi - math.pi / 2


def _q(sim, joint):
    return float(sim.d.qpos[sim.m.joint(joint).qposadr[0]])


def _ry(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1., 0], [-s, 0, c]])


def nut_state(sim, jack):
    """Nut relative to a jack: how far the nut face is past the jack mouth (m), distance from the jack axis, tilt, and the
    nut's angle about the axis (0 = grooves over the studs, +90 degrees = locked position)."""
    o = sim.meta['bnc']; p, R = frame(sim, o['nut']); mouth = sim.site(jack['site']); y = np.array([0., 1., 0.])
    rel = p - mouth; depth = float(rel @ y)
    return dict(depth=depth, radial=float(np.linalg.norm(rel - depth * y)), tilt=math.acos(float(np.clip(R[:, 1] @ y, -1., 1.))),
                angle=math.atan2(R[0, 2], R[0, 0]))


def is_locked(sim, jack):
    o = sim.meta['bnc']; c = nut_state(sim, jack)
    return bool(abs(c['depth'] - o['locked_depth_m']) < LOCK_DEPTH_M and abs(wrap_pi(c['angle'] - o['turn_rad'])) < LOCK_ANGLE
                and c['radial'] < .0003 and _q(sim, o['push_joint']) > LOCK_SPRING_M)


_LOCKED = {}     # joint positions with the plug locked on each jack, found once per process by running the connect baseline


# ------------------------------------------------------------------ reset
_FORCE_TARGET = None      # set while _copy_locked prepares a start state on a chosen jack
_LOCKED_JOINTS = {}       # jack name -> (joint positions by name, position of the jack) of a fixture run's locked start


def _copy_locked(s, target):
    """The locked start state with the bench fixtures off (robot workcell): the same state as the bench-fixture task's,
    found once by a fixture run on this jack and copied joint by joint. The instrument may stand elsewhere in the
    robot lab, so the plug is moved by the same shift as the jack."""
    import mujoco as mj
    global _FORCE_TARGET
    key = target['name']
    if key not in _LOCKED_JOINTS:
        from tasks import InstrumentTask
        saved = _FORCE_TARGET; _FORCE_TARGET = key
        try:
            env = InstrumentTask('lockin.bnc_disconnect', 0)
        finally:
            _FORCE_TARGET = saved
        m, d = env.sim.m, env.sim.d; q = {}
        for j in range(m.njnt):
            a = int(m.jnt_qposadr[j]); width = {int(mj.mjtJoint.mjJNT_FREE): 7, int(mj.mjtJoint.mjJNT_BALL): 4}.get(int(m.jnt_type[j]), 1)
            q[m.joint(j).name] = d.qpos[a:a + width].copy()
        _LOCKED_JOINTS[key] = (q, env.sim.site(target['site']).copy())
    q, jack_at = _LOCKED_JOINTS[key]; m, d = s.m, s.d
    shift = s.site(target['site']) - jack_at
    for name, value in q.items():
        j = mj.mj_name2id(m, mj.mjtObj.mjOBJ_JOINT, name)
        if j < 0: continue
        a = int(m.jnt_qposadr[j]); d.qpos[a:a + len(value)] = value
        if len(value) == 7: d.qpos[a:a + 3] += shift
    mj.mj_forward(m, d)


def _state(task, target, rest, mode):
    s = task.sim; m = s.m; o = s.meta['bnc']
    stud = {i for i in range(m.ngeom) if '_stud_' in s.geom_names[i]}; shell = {i for i in range(m.ngeom) if s.geom_names[i].endswith('_shell')}
    plug_bodies = {m.body(n).id for n in ('bnc_plug', 'bnc_nut')}
    panel = {i for i in range(m.ngeom) if s.geom_names[i] in ('base__Chassis', 'base__Knob')}
    return dict(phase='reach', phase_t=0., mode=mode, target=target, plug_id=m.body('bnc_plug').id, rest=rest, stud=stud, shell=shell, panel=panel, plug_bodies=plug_bodies,
                seat=m.geom('bnc_plug__Seat').id, cable=[m.joint(n).qposadr[0] for n in o['cable_joints']],
                stud_N=0., push_N=0., panel_N=0., peak_stud_N=0., peak_push_N=0., peak_panel_N=0., stud_t=0., push_t=0., forced=False, pushed=False,
                bend=0., peak_bend=0., kink_t=0., kinked=False, lifted=False, released=None, was_gripped=False, drop_speed=0.,
                was_locked=mode == 'disconnect', unlocked=False)


def reset(task, rng):
    import mujoco as mj
    s = task.sim; m, d = s.m, s.d; o = s.meta['bnc']; jacks = o['jacks']
    target = jacks[int(rng.integers(len(jacks)))]
    if _FORCE_TARGET is not None: target = next(j for j in jacks if j['name'] == _FORCE_TARGET)
    d.qpos[m.joint(o['turn_joint']).qposadr[0]] = float(rng.uniform(-math.pi, math.pi))
    mj.mj_forward(m, d)
    rest = s.site('nut_face').copy()
    s.home_fixture('plug_grip'); s.monitors = []
    if task.name == 'lockin.bnc_disconnect' and not s.fixtures:
        _copy_locked(s, target)       # robot workcell: no bench fixture to make the connection with
    elif task.name == 'lockin.bnc_disconnect':
        # Start state: the plug locked on the target jack. It is put there by the connect baseline itself (the same physics),
        # so the nut sits in its pockets under spring load and the cable lies the way it would after a real connection.
        if target['name'] not in _LOCKED:
            k = task._ln = _state(task, target, rest, 'connect'); patched = {n: globals()[n] for n in _DEFAULTS}
            globals().update(_DEFAULTS)                   # a validation run may have changed the baseline's settings
            try:
                for _ in range(2000):
                    s.step(baseline(task))
                    if k['phase'] == 'retract' and k['phase_t'] > .5: break
            finally:
                globals().update(patched)
            s.step(seconds=1.)
            if not is_locked(s, target): raise RuntimeError('Could not prepare the locked start state on ' + target['label'])
            _LOCKED[target['name']] = d.qpos.copy()
        mj.mj_resetData(m, d); d.qpos[:] = _LOCKED[target['name']]; d.eq_active[s.grip_weld] = 0; s.gripped = False; s.grip_target = None
        s.guard_events = []; mj.mj_forward(m, d); s.home_fixture('plug_grip')
    task._ln = _state(task, target, rest, 'disconnect' if task.name == 'lockin.bnc_disconnect' else 'connect')
    s.monitors = [lambda: _monitor(task)]


def _monitor(task):
    """Every physics step: force of the nut on the studs, of the plug on the jack and the panel, cable bend, speed after release."""
    import mujoco as mj
    s = task.sim; k = task._ln; m, d = s.m, s.d; dt = float(m.opt.timestep); f = np.zeros(6); stud = push = panel = 0.
    for i in range(d.ncon):
        c = d.contact[i]; g1, g2 = int(c.geom1), int(c.geom2)
        if g1 in k['stud'] or g2 in k['stud']:
            mj.mj_contactForce(m, d, i, f); stud += float(np.linalg.norm(f[:3]))
        elif g1 == k['seat'] or g2 == k['seat'] or ((g1 in k['shell'] or g2 in k['shell']) and abs(c.frame[1]) > .7):
            mj.mj_contactForce(m, d, i, f); push += float(f[0])
        elif (g1 in k['panel'] and int(m.geom_bodyid[g2]) in k['plug_bodies']) or (g2 in k['panel'] and int(m.geom_bodyid[g1]) in k['plug_bodies']):
            mj.mj_contactForce(m, d, i, f); panel = max(panel, float(f[0]))
    k['stud_N'] = stud; k['push_N'] = push; k['panel_N'] = panel
    h = k.setdefault('hist', []); h.append((stud, push))
    if len(h) > 10: h.pop(0)
    held = (min(x[0] for x in h), min(x[1] for x in h)) if len(h) == 10 else (0., 0.)     # peaks are of the force held over 10 ms: the click of the studs into their pockets is not a load
    k['peak_stud_N'] = max(k['peak_stud_N'], held[0]); k['peak_push_N'] = max(k['peak_push_N'], held[1]); k['peak_panel_N'] = max(k['peak_panel_N'], panel)
    k['stud_t'] = k['stud_t'] + dt if stud > STUD_FORCE_LIMIT_N else 0.
    k['push_t'] = k['push_t'] + dt if push > PUSH_LIMIT_N else 0.
    if k['stud_t'] > FORCE_S: k['forced'] = True
    if k['push_t'] > FORCE_S: k['pushed'] = True
    bend = max(2 * math.acos(min(1., abs(float(d.qpos[a])))) for a in k['cable'])
    k['bend'] = bend; k['peak_bend'] = max(k['peak_bend'], bend); k['kink_t'] = k['kink_t'] + dt if bend > KINK_RAD else 0.
    if k['kink_t'] > KINK_S: k['kinked'] = True
    pos = d.xpos[k['plug_id']]
    if k['was_gripped'] and not s.gripped and k['released'] is None and (k['lifted'] or k['was_locked']): k['released'] = float(d.time); k['released_at'] = pos.copy()
    if s.gripped and k['released'] is not None: k['released'] = None; k['drop_speed'] = 0.
    k['was_gripped'] = bool(s.gripped)
    if k['released'] is not None and not s.gripped and np.linalg.norm(pos - k['released_at']) > DROP_TRAVEL_M:
        # A dropped plug travels; the snap of the nut into its pockets (a fraction of a millimetre) is not a drop.
        v = d.qvel[m.joint('bnc_plug_free').dofadr[0]:][:3]; k['drop_speed'] = max(k['drop_speed'], float(np.linalg.norm(v)))


# ------------------------------------------------------------------ metrics
def metrics(task, result, contacts):
    s = task.sim; k = task._ln; o = s.meta['bnc']; t = k['target']; c = nut_state(s, t); spring = _q(s, o['push_joint'])
    connect = task.name == 'lockin.bnc_connect'
    locked = is_locked(s, t); other = next((j['label'] for j in o['jacks'] if j is not t and is_locked(s, j)), None)
    face = s.site('nut_face'); deck = float(s.site('bench_surface')[2]); mat = deck + .002     # heights from the instrument itself: it may stand elsewhere in a robot lab
    on_axis = c['radial'] < .0005 and c['tilt'] < math.radians(3.)
    vel = s.d.qvel[s.m.joint('bnc_plug_free').dofadr[0]:][:6]
    still = np.linalg.norm(vel[:3]) < .003 and np.linalg.norm(vel[3:]) < .1
    clear = float(np.linalg.norm(s.d.mocap_pos[0] - s.site('plug_grip'))) > .04
    if s.gripped:
        task.event('plug_gripped')
        if connect and face[2] > mat + .030: task.event('plug_lifted'); k['lifted'] = True
    if connect:
        if k['lifted'] and on_axis and -.030 < c['depth'] < 0: task.event('in_front_of_jack')
        if on_axis and c['depth'] > o['stud_centre_from_mouth_m'] + .001: task.event('grooves_over_studs')
        if on_axis and c['depth'] > o['entry_bottom_depth_m'] - .0003 and abs(wrap_pi(c['angle'])) < math.radians(12.): task.event('studs_at_groove_end')
        if on_axis and spring > .0001 and c['depth'] > o['seat_depth_m'] - .0002: task.event('plug_seated')
        if on_axis and c['depth'] > o['locked_depth_m'] + .0003 and wrap_pi(c['angle']) > math.radians(45.): task.event('drawn_on_by_the_slots')
        if 'drawn_on_by_the_slots' in task.visited and abs(wrap_pi(c['angle'] - o['turn_rad'])) < LOCK_ANGLE: task.event('quarter_turn')
        if locked: task.event('locked')
        if k['released'] is not None: task.event('plug_released')
        if locked and not s.gripped and clear: task.event('fixture_retracted')
        success = locked and k['released'] is not None and not s.gripped and still and clear
        err = abs(c['depth'] - o['locked_depth_m']) if on_axis else float(np.linalg.norm(face - s.site(t['site'])))
    else:
        if not locked and (c['depth'] < o['locked_depth_m'] - .001 or abs(wrap_pi(c['angle'] - o['turn_rad'])) > math.radians(20.)): k['unlocked'] = True
        if spring > o['locked_spring_m'] + .0003 and s.gripped: task.event('nut_pushed_in')
        if k['unlocked']: task.event('studs_out_of_pockets')
        if k['unlocked'] and abs(wrap_pi(c['angle'])) < math.radians(15.) and c['depth'] > 0: task.event('turned_back')
        if k['unlocked'] and c['depth'] < -.002: task.event('plug_pulled_off'); k['lifted'] = True
        rest_err = float(np.linalg.norm(face[:2] - k['rest'][:2])); lying = face[2] < mat + .012
        if 'plug_pulled_off' in task.visited and lying and rest_err < REST_TOLERANCE_M: task.event('plug_on_mat')
        if k['released'] is not None and 'plug_pulled_off' in task.visited: task.event('plug_released')
        if 'plug_on_mat' in task.visited and not s.gripped and clear: task.event('fixture_retracted')
        success = ('plug_pulled_off' in task.visited and lying and rest_err < REST_TOLERANCE_M and k['released'] is not None and not s.gripped and still and clear)
        err = rest_err
    result.update(success=bool(success), error_m=err, target_jack=t['label'], nut_depth_past_mouth_mm=c['depth'] * 1000, locked_depth_mm=o['locked_depth_m'] * 1000,
                  radial_error_mm=c['radial'] * 1000, plug_tilt_deg=math.degrees(c['tilt']), nut_angle_deg=math.degrees(wrap_pi(c['angle'])),
                  spring_travel_mm=spring * 1000, locked=bool(locked), locked_on_other_jack=other, stud_force_N=k['stud_N'], peak_stud_force_N=k['peak_stud_N'],
                  push_force_N=k['push_N'], peak_push_force_N=k['peak_push_N'], peak_panel_force_N=k['peak_panel_N'], cable_bend_rad=k['bend'],
                  peak_cable_bend_rad=k['peak_bend'], release_speed_m_s=k['drop_speed'], gripped=bool(s.gripped), fixture_clear=bool(clear),
                  phase=k['phase'].replace('_', ' ').capitalize() if getattr(task, '_baseline_used', False) else 'Manual control')
    if k['forced']: result['failure'] = 'forced_bayonet'
    elif k['pushed']: result['failure'] = 'pushed_too_hard'
    elif other is not None and not s.gripped: result['failure'] = 'wrong_jack'
    elif k['peak_panel_N'] > PANEL_LIMIT_N: result['failure'] = 'struck_panel'
    elif k['kinked']: result['failure'] = 'cable_kinked'
    elif (k['drop_speed'] > DROP_SPEED_M_S) or (not s.gripped and face[2] < deck - .02): result['failure'] = 'plug_dropped'


# ------------------------------------------------------------------ baseline
def baseline(task):
    s = task.sim; k = task._ln; o = s.meta['bnc']; dt = s.m.opt.timestep * 20
    k['phase_t'] += dt; phase = k['phase']; connect = k['mode'] == 'connect'; K = o['give_N_per_m']

    def go(name):
        k['phase'] = name; k['phase_t'] = 0.

    if phase == 'reach':
        target = s.site('plug_grip')
        if np.linalg.norm(s.d.mocap_pos[0] - target) < .0004: go('grab')
        return dict(tool_position=target.tolist())
    pg, Rg = frame(s, o['grip'])
    if phase == 'grab':
        if s.gripped:
            k['rel_p'] = Rg.T @ (s.d.mocap_pos[0] - pg); k['rel_R'] = Rg.T @ mat_of(s.d.mocap_quat[0]); k['start'] = (pg.copy(), Rg.copy())
            k['yaw'] = math.atan2(Rg[0, 2], Rg[0, 0]); k['half'] = float(-s.m.body(o['grip']).pos[1]); go('lift' if connect else 'push_in')
        return dict(grip=True)
    if phase == 'release':
        if k['phase_t'] > .3: go('retract')
        return dict(grip=False)
    if phase == 'retract':
        return dict(tool_position=(s.site('plug_grip') + [0, -.03, .06]).tolist()) if k['phase_t'] <= dt else {}
    if phase == 'done':
        return {}
    if BASELINE_JACK is None: jack = k['target']
    elif BASELINE_JACK == 'other': jack = o['jacks'][(o['jacks'].index(k['target']) + 2) % len(o['jacks'])]
    else: jack = next(j for j in o['jacks'] if j['name'] == BASELINE_JACK)
    mouth = s.site(jack['site']); c = nut_state(s, jack); p0, R0 = k['start']; y = np.array([0., 1., 0.])
    side = np.array([BASELINE_OFFSET_M, 0, 0])

    def pose(depth, push_N, yaw):
        """Hand command that puts the nut face `depth` past the jack mouth (m), pushing along the plug with push_N, at nut angle yaw."""
        return _hand(k, mouth + side + y * (depth - k['half'] + push_N / K), _ry(yaw))

    if connect:
        if phase == 'lift':
            act = _hand(k, p0 + [0, 0, .045], _ry(k['yaw']))
            if _at(s, act, .001, .02): go('carry')
            return act
        if phase == 'carry':                               # above and in front of the jack
            if BASELINE_DROP and k['phase_t'] > .8:
                go('done'); return dict(grip=False)
            act = pose(-.030, 0., k['yaw']); act['tool_position'][2] += .030
            if _at(s, act, .001, .02): go('align')
            return act
        if phase == 'align':                               # down to the jack axis; turn the entry grooves onto the studs
            k['yaw_cmd'] = k['yaw'] + wrap_pi(-k['yaw']) + BASELINE_YAW_ERROR
            act = pose(-.020, 0., k['yaw_cmd'])
            if _at(s, act, .0004, .005) and k['phase_t'] > .3: k['d_cmd'] = -.020; go('slide_on')
            return act
        if phase == 'slide_on':                            # straight on until the studs reach the end of the entry grooves
            goal = o['entry_bottom_depth_m']
            k['d_cmd'] = min(goal, k['d_cmd'] + (.04 if k['d_cmd'] < -.002 else BASELINE_SPEED_M_S) * dt)
            if k['d_cmd'] >= goal and k['phase_t'] > .3:
                k['hold'] = k.get('hold', 0.) + dt
                if k['hold'] > .2: k['t_cmd'] = k['yaw_cmd']; go('twist' if BASELINE_TWIST > 0 else 'release')
            return pose(k['d_cmd'], BASELINE_PUSH_N if k['d_cmd'] >= goal else 0., k['yaw_cmd'])
        if phase == 'twist':                               # a quarter turn clockwise; the hand follows the nut as the slots draw it on
            goal = k['yaw_cmd'] + BASELINE_DIRECTION * BASELINE_TWIST * o['turn_rad']; step = BASELINE_TURN_RAD_S * dt
            k['t_cmd'] = goal if abs(goal - k['t_cmd']) <= step else k['t_cmd'] + math.copysign(step, goal - k['t_cmd'])
            if k['t_cmd'] == goal and k['phase_t'] > .4: go('ease')
            return pose(c['depth'], BASELINE_PUSH_N, k['t_cmd'])
        if phase == 'ease':                                # stop pushing: the spring holds the studs in the pockets
            if k['phase_t'] > .4: go('release')
            return pose(c['depth'], 0., k['t_cmd'])
        raise RuntimeError('Unknown connect phase ' + phase)
    # ---- disconnect
    if phase == 'push_in':                                 # push the nut in against its spring: the studs lift out of the pockets
        if BASELINE_PULL_LOCKED: k['t_cmd'] = k['yaw']; k['d_cmd'] = c['depth']; go('pull'); return {}
        k['push'] = min(BASELINE_UNLOCK_PUSH_N, k.get('push', 0.) + 30. * dt)
        if k['push'] >= BASELINE_UNLOCK_PUSH_N and k['phase_t'] > .5: k['t_cmd'] = k['yaw']; go('untwist')
        return pose(c['depth'], k['push'], k['yaw'])
    if phase == 'untwist':                                 # a quarter turn anticlockwise, easing the push off on the way
        goal = k['yaw'] - o['turn_rad']; k['t_cmd'] = max(goal, k['t_cmd'] - BASELINE_TURN_RAD_S * dt)
        frac = (k['yaw'] - k['t_cmd']) / o['turn_rad']
        if k['t_cmd'] <= goal and k['phase_t'] > .4: k['d_cmd'] = c['depth']; go('pull')
        return pose(c['depth'], max(1., BASELINE_UNLOCK_PUSH_N * (1. - 3. * frac)), k['t_cmd'])
    if phase == 'pull':
        k['d_cmd'] = max(-.030, k['d_cmd'] - .02 * dt)
        if k['d_cmd'] <= -.030: go('carry_back')
        return pose(k['d_cmd'], 0., k['t_cmd'])
    if phase == 'carry_back':
        rest = np.array([k['rest'][0], k['rest'][1] - k['half'], float(s.site('bench_surface')[2]) + .047])
        act = _hand(k, rest, _ry(k['t_cmd']))
        if _at(s, act, .001, .02): go('lower')
        return act
    if phase == 'lower':
        rest = np.array([k['rest'][0], k['rest'][1] - k['half'], k['rest'][2] + .0008])
        act = _hand(k, rest, _ry(k['t_cmd']))
        v = s.d.qvel[s.m.joint('bnc_plug_free').dofadr[0]:][:3]
        if _at(s, act, .0005, .01) and np.linalg.norm(v) < .003 and k['phase_t'] > .3: go('release')
        return act
    raise RuntimeError('Unknown disconnect phase ' + phase)
