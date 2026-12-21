"""SMA patch-panel task (015_sma_panel), revision 4.

  sma.connect   take the loose cable's SMA plug from the mat, start its coupling nut on the open jack named by the
                task, run it down by hand (5 turns) until it seats hand-tight, then take the 5/16 in break-over
                torque wrench, put its jaw on the nut's hexagon from above and turn until the wrench gives way
                (0.45 N m; accepted 0.30-0.60 N m), and take the wrench off.

What is simulated: carrying the plug on its cable; the nut stopping on the first thread when it is pushed without
turning (contact); the thread once caught (0.7056 mm per turn, cannot be pulled off); seating and the torque that
then builds; the wrench's open jaw on the nut's hexagon (contact, 2.6 degrees of play) and the wrench giving way at
its set torque (a preloaded joint, benchmarks/sma_wrench.py). The catch itself is a rule (benchmarks/thread.py):
turned clockwise at the first thread, within 0.3 mm of the axis and 3.2 degrees of straight, the nut catches where
the two thread starts meet, at most one turn after it is put on. A start between 3.2 and 9 degrees of tilt counts
as cross-threaded: an estimate.

The tightening torque is not measured at the tool. It is taken from the clamp force on the seat with the model's
own relation, torque = 0.2 x 6.35 mm x clamp force.

Not modelled: fingers slipping on the nut. The stated estimate used instead: bare fingers reach at most 0.25 N m
on an 8 mm hexagon, so a higher torque put on by the hand without the wrench is not accepted (forced_by_hand).
"""
import math

import numpy as np

from wafer_tasks import frame, quat_of, mat_of, _hand, _at
import sma_wrench

TASKS = {
    'sma.connect': dict(asset='sma', title='Connect the SMA cable to the named jack and tighten it with the torque wrench', seconds=90, tolerance_m=.00005,
        description='Pick the plug up by its coupling nut, hold it straight against the open jack named in the task and turn the nut clockwise: it cannot be pushed on, it catches within one turn. '
                    'Run it down about five turns by hand until it seats (hand-tight, no more than 0.25 N m). Turn only the nut: the plug body and cable must not turn. '
                    'Then take the 5/16 in torque wrench from the mat, slide its open jaw onto the hexagon of the nut from above (handle up) and turn clockwise, seen from the front, until the handle gives way: '
                    'that is 0.45 N m. Accepted final torque 0.30 to 0.60 N m; forcing the wrench past the end of its swing over-torques the nut. Take the wrench off the nut.',
        baseline='state-informed bench fixture'),
}

# ---- grading
TORQUE_MIN_N_M = .30            # accepted tightening torque for brass SMA: 3 in lb ...
TORQUE_MAX_N_M = .60            # ... to 5 in lb (published range 0.3-0.6 N m). Above it: over-torqued.
FINGER_LIMIT_N_M = .25          # stated estimate: the most that bare fingers put on an 8 mm hexagon. More than this by hand, without the wrench, is not accepted.
SEATED_M = .00005               # nut within 0.05 mm of its seated travel
BODY_TURN_LIMIT = math.radians(45.)   # the plug body may not be turned by more than this while the pin is in the jack
PUSH_LIMIT_N = 30.              # plug pressed on a jack with more than this ...
PUSH_S = .02                    # ... for longer than this
NEIGHBOUR_LIMIT_N = 10.         # plug, nut or wrench against a cabled connector or its cable
KINK_RAD = .80
KINK_S = .05
DROP_SPEED_M_S = .30
DROP_TRAVEL_M = .005
SUSTAIN_STEPS = 10              # clamp force (and so torque) is the value held over 10 ms: single-step contact spikes are ignored
# The wrench's own numbers (on the nut within 1.2 mm of the axis, taken off at 15 mm, given way at 3 degrees) are in sma_wrench.py.
# ---- baseline behaviour (changed by the validation's wrong runs)
BASELINE_FINGER_N_M = .08       # hand-tight: stop turning by hand at this torque
BASELINE_USE_WRENCH = True      # False: stop after the hand stage
BASELINE_PUSH_N = 3.            # push on the first thread while starting
BASELINE_TILT = 0.              # tilt of the plug from the jack axis when starting (rad)
BASELINE_OFFSET_M = 0.          # sideways error at the jack (m)
BASELINE_DIRECTION = 1.         # -1: turn the nut anticlockwise by hand
BASELINE_STOP_TURNS = None      # let go after this many turns
BASELINE_TURN = True            # False: push on without turning, then let go
BASELINE_JACK = None            # go to this jack (e.g. 'J2', or 'other') instead of the target
BASELINE_DROP = False           # let go of the plug in the air
BASELINE_TURN_BODY = False      # True: grip so that the body turns with the nut (modelled by locking the nut on the body)
BASELINE_TURN_RAD_S = 6.
BASELINE_TIGHTEN_RAD_S = .35
BASELINE_WRENCH_STOP_N_M = None # stop turning the wrench at this torque instead of at its release
BASELINE_WRENCH_FORCE_N_M = None   # keep turning past the release, through the end of the swing, to this torque
BASELINE_WRENCH_DIRECTION = 1.  # -1: turn the wrench anticlockwise
BASELINE_DROP_WRENCH = False    # let go of the wrench in the air
BASELINE_LEAVE_WRENCH = False   # let go of the wrench while it is still on the nut
BASELINE_WRENCH_RETURN = True   # put the wrench back on the mat (False: hold it clear of the nut)
BASELINE_WRENCH_RAD_S = .30


def _q(sim, joint):
    return float(sim.d.qpos[sim.m.joint(joint).qposadr[0]])


def _ry(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1., 0], [-s, 0, c]])


def _rx(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1., 0, 0], [0, c, -s], [0, s, c]])


def nut_state(sim, jack):
    o = sim.meta['sma']; p, R = frame(sim, o['nut']); face = sim.site(jack['site']); y = np.array(o['mating_axis'], float)
    rel = p - face; depth = float(rel @ y)
    return dict(depth=depth, radial=float(np.linalg.norm(rel - depth * y)), tilt=math.acos(float(np.clip(R[:, 1] @ y, -1., 1.))))


def body_roll(sim):
    R = frame(sim, sim.meta['sma']['plug'])[1]
    return math.atan2(R[0, 2], R[0, 0])


# ------------------------------------------------------------------ reset
def reset(task, rng):
    import mujoco as mj
    s = task.sim; m, d = s.m, s.d; o = s.meta['sma']; jacks = o['jacks']
    target = jacks[int(rng.integers(len(jacks)))]
    d.qpos[m.joint(o['nut_joint']).qposadr[0]] = float(rng.uniform(-math.pi, math.pi))
    q = m.joint(o['wrench']['free_joint']).qposadr[0]
    d.qpos[q] += float(rng.uniform(-.006, .006))                     # the wrench lies a little differently on the mat each time
    mj.mj_forward(m, d)
    s.home_fixture(o['grip'])
    plug_bodies = {m.body(n).id for n in (o['plug'], o['nut'])}
    names = s.geom_names
    task._sm = dict(phase='reach', phase_t=0., target=target, by_name={j['name']: j for j in jacks}, plug_id=m.body(o['plug']).id, plug_bodies=plug_bodies,
                    seat={m.geom(j['seat']).id: j['name'] for j in jacks},
                    jack_geoms={i for i in range(m.ngeom) if '__Stop' in names[i] or (names[i].startswith('base__Jack_') and names[i].endswith(('_core', '_flange')))},
                    cabled={i for i in range(m.ngeom) if names[i].startswith(tuple(o['cabled_geoms']))},
                    cable=[m.joint(n).qposadr[0] for n in o['cable_joints']], hist=[], clamp=0., peak_clamp=0., peak_hand_clamp=0., push_N=0., peak_push_N=0., push_t=0., pushed=False,
                    neighbour_N=0., bend=0., peak_bend=0., kink_t=0., kinked=False, lifted=False, released=None, was_gripped=False, drop_speed=0.,
                    engaged=None, roll0=None, body_turn=0., peak_body_turn=0., wrong=None)
    sma_wrench.start(task._sm, s)
    s.monitors = [lambda: _monitor(task)]


def _monitor(task):
    """Every physics step: clamp force on the seat, push on a jack, force on the cabled connectors, body rotation, cable bend, drops."""
    import mujoco as mj
    s = task.sim; k = task._sm; o = s.meta['sma']; m, d = s.m, s.d; dt = float(m.opt.timestep); f = np.zeros(6); clamp = push = neighbour = 0.
    for i in range(d.ncon):
        c = d.contact[i]; g1, g2 = int(c.geom1), int(c.geom2)
        if g1 in k['seat'] or g2 in k['seat']:
            mj.mj_contactForce(m, d, i, f); clamp += float(f[0]); continue
        b1, b2 = int(m.geom_bodyid[g1]), int(m.geom_bodyid[g2])
        mine = k['plug_bodies'] | k['wrench_bodies']
        if b1 not in mine and b2 not in mine: continue
        other = g2 if b1 in mine else g1; tool = b1 if b1 in mine else b2
        if other in k['jack_geoms'] and tool not in k['wrench_bodies']:
            mj.mj_contactForce(m, d, i, f); push += float(f[0])
        elif other in k['cabled']:
            mj.mj_contactForce(m, d, i, f); neighbour = max(neighbour, float(f[0]))
    h = k['hist']; h.append(clamp)
    if len(h) > SUSTAIN_STEPS: h.pop(0)
    clamp = min(h) if len(h) == SUSTAIN_STEPS else 0.
    k['clamp'] = clamp; k['peak_clamp'] = max(k['peak_clamp'], clamp)
    holding = s.grip_target if s.gripped else None
    w = sma_wrench.watch(k, s, holding, clamp * o['torque_per_clamp_m'], TORQUE_MIN_N_M)        # wrench: on the nut, given way, torque put on through it, let go
    if holding == o['grip'] and not w['on']: k['peak_hand_clamp'] = max(k['peak_hand_clamp'], clamp)       # torque put on by the hand alone
    k['push_N'] = push; k['peak_push_N'] = max(k['peak_push_N'], push); k['neighbour_N'] = max(k['neighbour_N'], neighbour)
    k['push_t'] = k['push_t'] + dt if push > PUSH_LIMIT_N else 0.
    if k['push_t'] > PUSH_S: k['pushed'] = True
    eng = s.threads.engaged['name'] if s.threads.engaged else None
    if eng != k['engaged']:
        k['engaged'] = eng; k['roll0'] = body_roll(s) if eng else None
    if eng:
        turn = abs((body_roll(s) - k['roll0'] + math.pi) % math.tau - math.pi); k['body_turn'] = turn; k['peak_body_turn'] = max(k['peak_body_turn'], turn)
        if eng != k['target']['name'] and float(d.qpos[m.joint(k['by_name'][eng]['angle_joint']).qposadr[0]]) > math.tau: k['wrong'] = eng
    bend = max(2 * math.acos(min(1., abs(float(d.qpos[a])))) for a in k['cable'])
    k['bend'] = bend; k['peak_bend'] = max(k['peak_bend'], bend); k['kink_t'] = k['kink_t'] + dt if bend > KINK_RAD else 0.
    if k['kink_t'] > KINK_S: k['kinked'] = True
    # plug let go
    pos = d.xpos[k['plug_id']]; held = holding == o['grip']
    if k['was_gripped'] and not held and k['released'] is None and k['lifted']: k['released'] = float(d.time); k['released_at'] = pos.copy()
    if held and k['released'] is not None: k['released'] = None; k['drop_speed'] = 0.
    k['was_gripped'] = held
    if k['released'] is not None and not held and np.linalg.norm(pos - k['released_at']) > DROP_TRAVEL_M:
        v = d.qvel[m.joint(o['plug_joint']).dofadr[0]:][:3]; k['drop_speed'] = max(k['drop_speed'], float(np.linalg.norm(v)))


# ------------------------------------------------------------------ metrics
def metrics(task, result, contacts):
    s = task.sim; k = task._sm; o = s.meta['sma']; t = k['target']; c = nut_state(s, t); th = s.threads
    eng = k['engaged']; on_target = eng == t['name']; holding = s.grip_target if s.gripped else None
    turns = _q(s, t['angle_joint']) / math.tau; travel = _q(s, t['travel_joint'])
    tpc = o['torque_per_clamp_m']; torque = k['clamp'] * tpc; peak = k['peak_clamp'] * tpc; hand_peak = k['peak_hand_clamp'] * tpc
    face = s.site(o['nut_face_site']); deck = float(s.site('bench_surface')[2])      # bench height from the instrument itself: it may stand elsewhere in a robot lab
    wr = o['wrench']; w = sma_wrench.state(s); jaw = s.site(wr['wrench'] + '_jaw')
    if holding == o['grip']:
        task.event('plug_gripped')
        if face[2] > deck + .032: task.event('plug_lifted'); k['lifted'] = True
    if th.at is not None and th.at['name'] == t['name'] and c['tilt'] < th.max_tilt: task.event('at_first_thread')
    if on_target: task.event('thread_caught')
    if on_target and turns > 2.: task.event('two_turns_on')
    seated = on_target and travel > o['seat_travel_m'] - SEATED_M and k['clamp'] > 5.
    if seated: task.event('seated')
    if k['released'] is not None: task.event('plug_released')
    if seated and k['released'] is not None and holding != o['grip']: task.event('hand_tight')
    if holding == wr['grip']: task.event('wrench_gripped')
    if seated and w['on']: task.event('wrench_on_nut')
    if seated and k['wrench_gave_way']: task.event('wrench_gave_way')
    if seated and k['wrench_torque_reached']: task.event('torque_reached')
    off = w['distance'] > sma_wrench.CLEAR_M
    clear = holding != o['grip'] and float(np.linalg.norm(s.d.mocap_pos[0] - s.site(o['grip']))) > .04
    vel = s.d.qvel[s.m.joint(o['plug_joint']).dofadr[0]:][:6]
    still = np.linalg.norm(vel[:3]) < .003 and np.linalg.norm(vel[3:]) < .1 and sma_wrench.still(s)
    tight = seated and TORQUE_MIN_N_M <= torque and peak <= TORQUE_MAX_N_M and k['wrench_torque_reached']
    if tight and off: task.event('wrench_taken_off')
    if tight and k['wrench_released'] is not None and off: task.event('wrench_put_down')
    result.update(success=bool(tight and k['released'] is not None and still and clear and off),
                  error_m=max(o['seat_travel_m'] - travel, 0.) if on_target else float(np.linalg.norm(face - s.site(t['site']))),
                  target_jack=t['label'], target_jack_name=t['name'], engaged_jack=eng, turns_on=turns, turns_to_seat=o['turns_to_seat'], nut_travel_mm=travel * 1000,
                  clamp_force_N=k['clamp'], tightening_torque_N_m=torque, peak_tightening_torque_N_m=peak, peak_torque_by_hand_N_m=hand_peak, radial_error_mm=c['radial'] * 1000,
                  plug_tilt_deg=math.degrees(c['tilt']), nut_face_to_first_thread_mm=c['depth'] * 1000, at_first_thread=th.at['name'] if th.at else None,
                  push_force_N=k['push_N'], peak_push_force_N=k['peak_push_N'], body_turn_deg=math.degrees(k['body_turn']), peak_body_turn_deg=math.degrees(k['peak_body_turn']),
                  peak_neighbour_force_N=k['neighbour_N'], cable_bend_rad=k['bend'], peak_cable_bend_rad=k['peak_bend'], release_speed_m_s=k['drop_speed'],
                  torque_min_N_m=TORQUE_MIN_N_M, torque_max_N_m=TORQUE_MAX_N_M, **sma_wrench.report(k, s, w), holding=holding, gripped=bool(s.gripped), fixture_clear=bool(clear), seated=bool(seated),
                  phase=k['phase'].replace('_', ' ').capitalize() if getattr(task, '_baseline_used', False) else 'Manual control')
    if peak > TORQUE_MAX_N_M: result['failure'] = 'over_torqued'
    elif th.crossed is not None: result['failure'] = 'cross_threaded'
    elif hand_peak > FINGER_LIMIT_N_M: result['failure'] = 'forced_by_hand'
    elif k['peak_body_turn'] > BODY_TURN_LIMIT: result['failure'] = 'body_rotated'
    elif k['wrong'] is not None: result['failure'] = 'wrong_jack'
    elif k['pushed']: result['failure'] = 'pushed_too_hard'
    elif k['neighbour_N'] > NEIGHBOUR_LIMIT_N: result['failure'] = 'struck_neighbour'
    elif k['kinked']: result['failure'] = 'cable_kinked'
    elif k['drop_speed'] > DROP_SPEED_M_S or (holding != o['grip'] and face[2] < deck - .02): result['failure'] = 'plug_dropped'
    elif k['wrench_drop_speed'] > sma_wrench.DROP_SPEED_M_S or jaw[2] < deck - .02: result['failure'] = 'wrench_dropped'
    elif k['wrench_left_on'] and holding != wr['grip']: result['failure'] = 'wrench_left_on_connector'


# ------------------------------------------------------------------ baseline
def baseline(task):
    s = task.sim; k = task._sm; o = s.meta['sma']; dt = s.m.opt.timestep * 20
    k['phase_t'] += dt; phase = k['phase']; K = o['give_N_per_m']; y = np.array(o['mating_axis'], float); up = np.array([0., 0., 1.])

    def go(name):
        k['phase'] = name; k['phase_t'] = 0.

    if phase == 'reach':
        target = s.site(o['grip'])
        if np.linalg.norm(s.d.mocap_pos[0] - target) < .0004: go('grab')
        return dict(tool_position=target.tolist())
    if phase == 'done':
        return {}
    if BASELINE_JACK is None: jack = k['target']
    elif BASELINE_JACK == 'other': jack = o['jacks'][(o['jacks'].index(k['target']) + 1) % len(o['jacks'])]
    else: jack = k['by_name'][BASELINE_JACK]
    face = s.site(jack['site']); nut_p, nut_R = frame(s, o['nut']); eng = k['engaged']; tpc = o['torque_per_clamp_m']
    # ---------------------------------------------------------------- hand on the plug
    if phase.startswith('w_'):
        return sma_wrench.baseline(k, s, go, dt, k['clamp'] * tpc, direction=BASELINE_WRENCH_DIRECTION, rad_s=BASELINE_WRENCH_RAD_S, stop_N_m=BASELINE_WRENCH_STOP_N_M,
                                   force_N_m=BASELINE_WRENCH_FORCE_N_M, drop=BASELINE_DROP_WRENCH, put_back=BASELINE_WRENCH_RETURN, leave_on=BASELINE_LEAVE_WRENCH)
    if True:
        pg, Rg = frame(s, o['grip'])
        if phase == 'grab':
            if s.gripped:
                k['rel_p'] = Rg.T @ (s.d.mocap_pos[0] - pg); k['rel_R'] = Rg.T @ mat_of(s.d.mocap_quat[0]); k['start'] = (pg.copy(), Rg.copy())
                k['roll'] = math.atan2(Rg[0, 2], Rg[0, 0]); k['half'] = float(-s.m.body(o['grip']).pos[1])
                if BASELINE_TURN_BODY:                        # the body turns with the nut: lock the nut's bearing with heavy friction
                    s.m.dof_frictionloss[s.m.joint(o['nut_joint']).dofadr[0]] = 5.
                go('lift')
            return dict(grip=True)
        if phase == 'release':
            if k['phase_t'] > .3: go('retract')
            return dict(grip=False)
        if phase == 'retract':                                # hand straight back from the panel, clear of the plug
            if k['phase_t'] <= dt: k['away'] = (s.site(o['grip']) + [0, -.06, .02]).tolist()
            if k['phase_t'] > 1.0 and BASELINE_USE_WRENCH and k.get('ran_down'): go('w_reach')
            return dict(tool_position=k['away'])
        p0, R0 = k['start']; tilt = _rx(BASELINE_TILT); axis = tilt @ y; side = np.array([BASELINE_OFFSET_M, 0, 0])

        def pose(nut_face, push_N, roll):
            """Hand command that puts the nut's front face at nut_face (world) pushing along the plug axis with push_N."""
            return _hand(k, nut_face + side + axis * (-k['half'] + push_N / K), tilt @ _ry(roll))

        if phase == 'lift':
            act = _hand(k, p0 + [0, 0, .045], _ry(k['roll']))
            if _at(s, act, .001, .02): go('carry')
            return act
        if phase == 'carry':                                  # in front of the panel, below the jack
            if BASELINE_DROP and k['phase_t'] > .8:
                go('done'); return dict(grip=False)
            act = pose(np.array([face[0], face[1] - .045, p0[2] + .045]), 0., k['roll'])
            if _at(s, act, .001, .02): go('raise')
            return act
        if phase == 'raise':
            act = pose(face - axis * .045, 0., k['roll'])
            if _at(s, act, .001, .02): go('approach')
            return act
        if phase == 'approach':
            act = pose(face - axis * .002, 0., k['roll'])
            if _at(s, act, .0004, .01) and k['phase_t'] > .3: go('start')
            return act
        turns = _q(s, jack['angle_joint']) / math.tau
        if phase == 'start':                                  # light push on the first thread, turning clockwise until the thread starts meet (at most one turn)
            if BASELINE_TURN: k['roll'] += BASELINE_DIRECTION * 3. * dt
            if eng is not None: go('run')
            if k['phase_t'] > (5. if BASELINE_TURN else 1.5): go('release')
            return pose(face, BASELINE_PUSH_N, k['roll'])
        if phase == 'run':                                    # run the nut down, following it in
            k['roll'] += (BASELINE_TURN_RAD_S if turns < o['turns_to_seat'] - .3 else 1.) * dt        # slower for the last third of a turn
            if BASELINE_STOP_TURNS is not None and turns >= BASELINE_STOP_TURNS: go('release')
            elif k['clamp'] > 2.: go('finger_tighten')
            return pose(nut_p, 1., k['roll'])
        if phase == 'finger_tighten':
            goal = BASELINE_FINGER_N_M
            k['roll'] += BASELINE_TIGHTEN_RAD_S * dt
            if k['clamp'] * tpc >= goal or k['phase_t'] > 20.: k['ran_down'] = True; go('settle')
            return pose(nut_p, 1., k['roll'])
        if phase == 'settle':
            if k['phase_t'] > .3: go('release')
            return pose(nut_p, 0., k['roll'])
        raise RuntimeError('Unknown baseline phase ' + phase)
