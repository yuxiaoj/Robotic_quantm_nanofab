"""Dilution refrigerator tasks (013_dilution_fridge), revision 4.

  fridge.screw_mount   the sample box on the breadboard is held by three of its four M3 screws. Take the fourth
                       screw from its rest on the tool shelf, put it in the empty hole and start it by hand: one to
                       two turns (it cannot be pushed in: it catches within one turn). Then take the 2.5 mm hexagon
                       screwdriver, drive the screw home and tighten it to about 0.5 N m (accepted 0.35-0.80 N m:
                       tight, not too tight), and take the screwdriver away.
  fridge.sma_connect   one coax line hangs from the mixing-chamber flange with its SMA plug free above the ports of
                       the sample holder. Put the plug on the open port named by the task, start its nut (it cannot
                       be pushed on) and run it down hand-tight. Then take the 5/16 in break-over torque wrench, put
                       its jaw on the nut and turn until the wrench gives way (0.45 N m; accepted 0.30-0.60 N m).

What is simulated: the screw shank in its clearance hole, the screw or nut stopping on the first thread (contact),
the thread once caught (0.5 mm or 0.7056 mm per turn; it cannot be pulled out), the hexagon key in the hexagon
socket and the wrench jaw on the hexagon of the nut (contact), seating and the torque that then builds, the wrench
giving way at its set torque (a preloaded joint), and the hanging line bending as its plug is moved.
The catch is a rule (benchmarks/thread.py): turned clockwise at the first thread, on the axis and straight enough,
the part catches where the two thread starts meet.

Torque is taken from the clamp force on the seat with the model's own relation (torque = 0.2 x d x clamp force).

Not modelled: fingers slipping on a 5.5 mm screw head or an 8 mm nut. Stated estimates used instead: bare fingers
put at most 0.10 N m on the screw head and 0.25 N m on the nut; more than that by hand is not accepted.
"""
import math

import numpy as np

from wafer_tasks import frame, quat_of, mat_of, _hand, _at
import sma_wrench

TASKS = {
    'fridge.screw_mount': dict(asset='fridge', title='Start the missing screw of the sample box by hand, then tighten it with the screwdriver', seconds=110, tolerance_m=.00002,
        description='Take the M3 screw from its rest on the tool shelf, put it in the empty hole of the sample box and turn it clockwise by hand: it cannot be pushed in, it catches within one turn. '
                    'Give it one to two turns by hand, so that it holds, and let go (at least one full turn; do not tighten it by hand). Then take the 2.5 mm hexagon screwdriver, seat its tip in the socket of the head, '
                    'drive the screw home (10 turns in all) and tighten it to about 0.5 N m: accepted from 0.35 to 0.80 N m, which is 50 to 115 degrees of turning after the head touches down. '
                    'Tighter than 0.80 N m is over-torqued. Take the screwdriver off the screw.',
        baseline='state-informed bench fixture'),
    'fridge.sma_connect': dict(asset='fridge', title='Connect the hanging coax line to the named port and tighten it with the torque wrench', seconds=110, tolerance_m=.00005,
        description='Take the hanging plug by its coupling nut, hold it straight on the open port named in the task and turn the nut clockwise: it cannot be pushed on, it catches within one turn. '
                    'Run it down about five turns by hand until it seats (hand-tight, no more than 0.25 N m). Turn only the nut: the plug body and the line must not turn. '
                    'Then take the 5/16 in torque wrench from the tool shelf, slide its jaw onto the nut from the front and turn clockwise (seen from above) until the handle gives way: '
                    'that is 0.45 N m. Accepted final torque 0.30 to 0.60 N m; forcing the wrench past the end of its swing over-torques the nut. Take the wrench off the nut.',
        baseline='state-informed bench fixture'),
}

# ---- grading: screw
TORQUE_MIN_N_M = .35            # accepted final tightening torque of the M3 screw: from here ...
TORQUE_MAX_N_M = .80            # ... to here. Above it the screw counts as over-torqued.
CLAMP_KEEP_N = 300.             # the screw must still clamp with at least this force at the end (0.35 N m gives about 580 N)
SCREW_FINGER_LIMIT_N_M = .10    # stated estimate: the most that bare fingers put on a 5.5 mm screw head
SEATED_M = .00003               # head within 0.03 mm of its seat
SUSTAIN_STEPS = 10              # forces and torques are the value held over 10 ms (single-step contact spikes are ignored)
PUSH_LIMIT_N = 40.              # push on a screw along its axis; more than this loads the hanging holder
PUSH_LIMIT_S = .05
WIRING_LIMIT_N = 5.             # a tool or the screw on a coax line or a cabled port
PART_LIMIT_N = 20.              # ... on a mounted part (sample box, flange, breadboard, neck, capped port)
LOOSEN_LIMIT = math.radians(20.)   # a screw that was tight may not be turned back by more than this
DROP_SPEED_M_S = .30            # a released tool or screw moving faster than this was dropped
DROP_TRAVEL_M = .005
CLEAR_M = .015                  # driver tip at least this far from the screw head at the end
TIGHT_ANGLE = math.radians(57.) # the three screws that are in start this far past snug (about 0.40 N m)
HAND_TURNS_MIN = 1.0            # the screw must have at least this many turns by hand before the screwdriver goes into it ("one to two turns"; more is allowed)
# ---- grading: SMA port
SMA_TORQUE_MIN_N_M = .30        # accepted final torque of the coupling nut (brass SMA, 3 to 5 in lb): from here ...
SMA_TORQUE_MAX_N_M = .60        # ... to here. Above: over-torqued. The wrench gives way at 0.45 N m.
SMA_FINGER_LIMIT_N_M = .25      # stated estimate: the most that bare fingers put on an 8 mm nut
# The wrench's own numbers (on the nut within 1.2 mm of the axis, taken off at 15 mm, given way at 3 degrees) are in sma_wrench.py.
SMA_SEATED_M = .00005
BODY_TURN_LIMIT = math.radians(45.)
SMA_PUSH_LIMIT_N = 30.
SMA_PUSH_S = .02
NEIGHBOUR_LIMIT_N = 10.         # plug or nut against a cabled or capped port
KINK_RAD = .80                  # a joint of the line bent this far away from its formed shape ...
KINK_S = .05                    # ... for this long
# ---- baseline behaviour (changed by the validation's wrong runs)
BASELINE_TORQUE_N_M = .55       # screw: stop turning at this torque
BASELINE_FINGER_TURNS = 2.      # screw: turns given by hand before letting go
BASELINE_USE_DRIVER = True      # False: let go after the turns by hand
BASELINE_HAND_ONLY = False      # True: drive the screw home and tighten it by hand, without the screwdriver
BASELINE_PUSH_N = 6.            # push on the screwdriver while driving
BASELINE_START_PUSH_N = 2.      # push on the first thread while starting (screw or nut)
BASELINE_TILT = 0.              # tilt of the screw or plug from the hole / port axis when starting (rad)
BASELINE_OFFSET_M = 0.          # sideways error at the hole / port (m)
BASELINE_TURN = True            # False: push without turning, then let go
BASELINE_DIRECTION = 1.         # -1: turn the screw / nut anticlockwise by hand
BASELINE_DRIVE_DIRECTION = 1.   # -1: turn the screwdriver anticlockwise
BASELINE_SEEK = False           # True: do not line the key up with the socket; rest it on the head and turn until it drops in
BASELINE_SCREW = None           # 'other': put the screwdriver on a screw that is already tight
BASELINE_DROP = False           # let go of the screw / plug in the air
BASELINE_DROP_DRIVER = False
BASELINE_RETURN = True          # put the screwdriver back on the table (False: hold it clear of the screw)
BASELINE_TURN_RAD_S = 6.
BASELINE_TIGHTEN_RAD_S = .5
BASELINE_SMA_TORQUE_N_M = .12   # SMA: hand-tight, before the wrench
BASELINE_SMA_TIGHTEN_RAD_S = .35
BASELINE_USE_WRENCH = True      # False: leave the nut hand-tight
BASELINE_WRENCH_STOP_N_M = None # stop turning the wrench at this torque instead of at its release
BASELINE_WRENCH_FORCE_N_M = None   # keep turning past the release, through the end of the swing, to this torque
BASELINE_WRENCH_DIRECTION = 1.  # -1: turn the wrench anticlockwise
BASELINE_DROP_WRENCH = False
BASELINE_WRENCH_RETURN = True   # put the wrench back on the shelf (False: hold it clear of the nut)
BASELINE_LEAVE_WRENCH = False   # let go of the wrench while it is still on the nut
BASELINE_WRENCH_RAD_S = .30
BASELINE_PORT = None            # SMA: go to this port ('other' = the open port that is not the target)
BASELINE_STOP_TURNS = None      # SMA: let go after this many turns
BASELINE_TURN_BODY = False      # SMA: the body turns with the nut

RXD = np.array([[1., 0, 0], [0, 0, 1.], [0, -1., 0]])       # frame of a plug pointing down: its +y is world -z


def _q(sim, joint):
    return float(sim.d.qpos[sim.m.joint(joint).qposadr[0]])


def _ry(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1., 0], [-s, 0, c]])


def _rx(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1., 0, 0], [0, c, -s], [0, s, c]])


def _rz(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.]])


def _roll(R):
    return math.atan2(R[0, 2], R[0, 0])


def screw_state(sim, name):
    """Angle (rad, positive = clockwise = tighter) and travel (m, 0 = just snug) of one of the three fixed screws."""
    return _q(sim, name + '_angle'), _q(sim, name + '_travel')


def key_in(sim, body):
    """Screwdriver tip relative to a screw (the loose one or a fixed one): depth in the socket (m), sideways offset (m), tilt (rad), angle on the hexagon."""
    o = sim.meta['fridge']; ps, Rs = frame(sim, body); tip = sim.site(o['driver']['driver'] + '_tip'); Rd = frame(sim, o['driver']['driver'])[1]
    rel = Rs.T @ (tip - ps); R = Rs.T @ Rd
    depth = float(rel[1] + o['head_height_m']); side = float(math.hypot(rel[0], rel[2])); tilt = math.acos(float(np.clip(R[1, 1], -1., 1.)))
    twist = (_roll(R) + math.pi / 6) % (math.pi / 3) - math.pi / 6
    return dict(depth=depth, side=side, tilt=tilt, twist=twist, inside=bool(depth > .0008 and side < .0005 and tilt < math.radians(6.)), distance=float(np.linalg.norm(tip - (ps - Rs[:, 1] * o['head_height_m']))))


def nut_state(sim, jack):
    o = sim.meta['sma']; p, R = frame(sim, o['nut']); face = sim.site(jack['site']); y = np.array(o['mating_axis'], float)
    rel = p - face; depth = float(rel @ y)
    return dict(depth=depth, radial=float(np.linalg.norm(rel - depth * y)), tilt=math.acos(float(np.clip(R[:, 1] @ y, -1., 1.))))


def body_roll(sim):
    return _roll(RXD.T @ frame(sim, sim.meta['sma']['plug'])[1])


# ------------------------------------------------------------------ reset
def reset(task, rng):
    import mujoco as mj
    s = task.sim; m, d = s.m, s.d; o = s.meta['fridge']; sm = s.meta['sma']
    for n in o['fixed_screws']:                                     # the three screws that are in are tight
        d.qpos[m.joint(n + '_angle').qposadr[0]] = TIGHT_ANGLE; d.qpos[m.joint(n + '_travel').qposadr[0]] = TIGHT_ANGLE * o['travel_per_rad_m']
    target = sm['jacks'][int(rng.integers(len(sm['jacks'])))]
    q = m.joint(o['screw_joint']).qposadr[0]                        # the loose screw stands in its stand turned about its own axis at random
    _ = float(rng.uniform(-.0003, .0003)); roll = float(rng.uniform(-math.pi, math.pi)); turned = np.zeros(4)
    mj.mju_mulQuat(turned, d.qpos[q + 3:q + 7].copy(), np.array([math.cos(roll / 2), 0, math.sin(roll / 2), 0])); d.qpos[q + 3:q + 7] = turned
    q = m.joint(o['driver']['free_joint']).qposadr[0]; d.qpos[q] += float(rng.uniform(-.004, .004))
    q = m.joint(sm['wrench']['free_joint']).qposadr[0]; d.qpos[q] += float(rng.uniform(-.004, .004))
    d.qpos[m.joint(sm['nut_joint']).qposadr[0]] = float(rng.uniform(-math.pi, math.pi))
    mj.mj_forward(m, d)
    screw_task = task.name == 'fridge.screw_mount'
    s.home_fixture(o['screw_grip'] if screw_task else sm['grip'])
    names = s.geom_names; ids = {n: m.body(n).id for n in o['fixed_screws']}
    loose = {m.body(n).id for n in (o['screw'],)}; driver_id = m.body(o['driver']['driver']).id; plug_bodies = {m.body(n).id for n in (sm['plug'], sm['nut'])}
    task._fr = dict(phase='reach', phase_t=0., mode='screw' if screw_task else 'sma', target=target, by_name={j['name']: j for j in sm['jacks']},
                    axis=np.array(o['screw_axis'], float), driver_id=driver_id, screw_id=m.body(o['screw']).id, plug_id=m.body(sm['plug']).id, plug_bodies=plug_bodies,
                    fixed_body={i: n for n, i in ids.items()}, fixed_seat={m.geom(n + '__Seat').id: n for n in o['fixed_screws']}, hole_seat=m.geom(o['hole']['seat']).id,
                    port_seat={m.geom(j['seat']).id: j['name'] for j in sm['jacks']},
                    wiring=tuple(o['wiring_geoms']), parts=tuple(o['part_geoms']),
                    hole_stop={i for i in range(m.ngeom) if names[i] in ('hole__Stop',) or names[i].startswith('hole_guide__')},
                    port_geoms={i for i in range(m.ngeom) if '__Stop' in names[i] and names[i].startswith('p_') or (names[i].startswith('base__Jack_') and names[i].endswith(('_core', '_flange')))},
                    cabled={i for i in range(m.ngeom) if names[i].startswith(tuple(sm['cabled_geoms']))},
                    start={n: screw_state(s, n) for n in o['fixed_screws']}, turned_back={n: 0. for n in o['fixed_screws']},
                    hist=[], clamp=0., peak_clamp=0., peak_hand_clamp=0., push_hist=[], push=0., peak_push=0., push_t=0., pushed=False,
                    peak_wiring=0., peak_part=0., fixed_clamp={n: 0. for n in o['fixed_screws']},
                    lifted=False, released=None, was_held=False, drop_speed=0., engaged=None,
                    driver_lifted=False, driver_released=None, driver_was_held=False, driver_drop_speed=0., driver_rest=d.xpos[driver_id].copy(), key_torque_reached=False,
                    cable=[m.joint(n).qposadr[0] for n in sm['cable_joints']], bend=0., peak_bend=0., kink_t=0., kinked=False, neighbour=0.,
                    roll0=None, body_turn=0., peak_body_turn=0., wrong=None, sma_push=0., peak_sma_push=0., sma_push_t=0., sma_pushed=False,
                    hand_turns=0., key_before_start=False, screw_rest_z=float(d.xpos[m.body(o['screw']).id][2]))
    sma_wrench.start(task._fr, s)
    s.monitors = [lambda: _monitor(task)]


def _monitor(task):
    """Every physics step: clamp force on the seat of the hole and of the ports, push on the screw, forces on wiring and parts, drops."""
    import mujoco as mj
    s = task.sim; k = task._fr; o = s.meta['fridge']; sm = s.meta['sma']; m, d = s.m, s.d; dt = float(m.opt.timestep); f = np.zeros(6)
    clamp = push = wiring = part = neighbour = sma_clamp = sma_push = 0.; fixed = {n: 0. for n in k['fixed_clamp']}
    tools = {k['driver_id'], k['screw_id']}
    for i in range(d.ncon):
        c = d.contact[i]; g1, g2 = int(c.geom1), int(c.geom2); b1, b2 = int(m.geom_bodyid[g1]), int(m.geom_bodyid[g2])
        if g1 == k['hole_seat'] or g2 == k['hole_seat']:
            mj.mj_contactForce(m, d, i, f); clamp += float(f[0]); continue
        if g1 in k['fixed_seat'] or g2 in k['fixed_seat']:
            mj.mj_contactForce(m, d, i, f); fixed[k['fixed_seat'][g1 if g1 in k['fixed_seat'] else g2]] += float(f[0]); continue
        if g1 in k['port_seat'] or g2 in k['port_seat']:
            mj.mj_contactForce(m, d, i, f); sma_clamp += float(f[0]); continue
        if b1 in tools or b2 in tools:
            a_tool = b1 in tools; other_g = g2 if a_tool else g1; other_b = b2 if a_tool else b1; tool = b1 if a_tool else b2
            if other_b in tools and other_b != tool:                 # screwdriver on the loose screw: push along the screw axis
                mj.mj_contactForce(m, d, i, f); push += abs(float((c.frame.reshape(3, 3).T @ f[:3]) @ k['axis'])); continue
            if other_b in k['fixed_body']:                          # screwdriver on a screw that is already in
                mj.mj_contactForce(m, d, i, f); push += abs(float((c.frame.reshape(3, 3).T @ f[:3]) @ k['axis'])); continue
            if other_g in k['hole_stop']:                           # screw on the first thread or in its clearance hole
                mj.mj_contactForce(m, d, i, f); push += abs(float((c.frame.reshape(3, 3).T @ f[:3]) @ k['axis'])); continue
            name = s.geom_names[other_g]
            if name.startswith(k['wiring']): mj.mj_contactForce(m, d, i, f); wiring = max(wiring, float(np.linalg.norm(f[:3])))
            elif name.startswith(k['parts']): mj.mj_contactForce(m, d, i, f); part = max(part, float(np.linalg.norm(f[:3])))
        elif b1 in k['plug_bodies'] or b2 in k['plug_bodies']:
            other_g = g2 if b1 in k['plug_bodies'] else g1
            if other_g in k['port_geoms']: mj.mj_contactForce(m, d, i, f); sma_push += float(f[0])
            elif other_g in k['cabled']: mj.mj_contactForce(m, d, i, f); neighbour = max(neighbour, float(f[0]))
        elif b1 in k['wrench_bodies'] or b2 in k['wrench_bodies']:           # the wrench on a neighbouring port or on a coax line
            other_g = g2 if b1 in k['wrench_bodies'] else g1
            if other_g in k['cabled']: mj.mj_contactForce(m, d, i, f); neighbour = max(neighbour, float(f[0]))
            elif s.geom_names[other_g].startswith(k['wiring']): mj.mj_contactForce(m, d, i, f); wiring = max(wiring, float(np.linalg.norm(f[:3])))
    sma = k['mode'] == 'sma'; raw = sma_clamp if sma else clamp
    h = k['hist']; h.append(raw)
    if len(h) > SUSTAIN_STEPS: h.pop(0)
    held = min(h) if len(h) == SUSTAIN_STEPS else 0.
    k['clamp'] = held; k['peak_clamp'] = max(k['peak_clamp'], held); k['fixed_clamp'] = fixed
    holding = s.grip_target if s.gripped else None
    k['peak_wiring'] = max(k['peak_wiring'], wiring); k['peak_part'] = max(k['peak_part'], part)
    if sma:
        th = s.threads.sets['sma']; eng = th.engaged['name'] if th.engaged else None; wr = sm['wrench']; tpc = sm['torque_per_clamp_m']
        if eng != k['engaged']: k['engaged'] = eng; k['roll0'] = body_roll(s) if eng else None
        if eng:
            turn = abs((body_roll(s) - k['roll0'] + math.pi) % math.tau - math.pi); k['body_turn'] = turn; k['peak_body_turn'] = max(k['peak_body_turn'], turn)
            if eng != k['target']['name'] and float(d.qpos[m.joint(k['by_name'][eng]['angle_joint']).qposadr[0]]) > math.tau: k['wrong'] = eng
        k['sma_push'] = sma_push; k['peak_sma_push'] = max(k['peak_sma_push'], sma_push); k['neighbour'] = max(k['neighbour'], neighbour)
        k['sma_push_t'] = k['sma_push_t'] + dt if sma_push > SMA_PUSH_LIMIT_N else 0.
        if k['sma_push_t'] > SMA_PUSH_S: k['sma_pushed'] = True
        bend = max(2 * math.acos(min(1., abs(float(d.qpos[a])))) for a in k['cable'])
        k['bend'] = bend; k['peak_bend'] = max(k['peak_bend'], bend); k['kink_t'] = k['kink_t'] + dt if bend > KINK_RAD else 0.
        if k['kink_t'] > KINK_S: k['kinked'] = True
        w = sma_wrench.watch(k, s, holding, held * tpc, SMA_TORQUE_MIN_N_M)          # wrench: on the nut, given way, torque put on through it, let go
        held_now = holding == sm['grip']
        if held_now and not w['on']: k['peak_hand_clamp'] = max(k['peak_hand_clamp'], held)          # torque put on by the hand alone
        if k['was_held'] and not held_now and k['released'] is None: k['released'] = float(d.time)
        if held_now: k['released'] = None
        k['was_held'] = held_now
        return
    th = s.threads.sets['screw']; k['engaged'] = th.engaged['name'] if th.engaged else None
    ph = k['push_hist']; ph.append(push)
    if len(ph) > SUSTAIN_STEPS: ph.pop(0)
    k['push'] = min(ph) if len(ph) == SUSTAIN_STEPS else 0.; k['peak_push'] = max(k['peak_push'], k['push'])
    k['push_t'] = k['push_t'] + dt if k['push'] > PUSH_LIMIT_N else 0.
    if k['push_t'] > PUSH_LIMIT_S: k['pushed'] = True
    key = key_in(s, o['screw'])['inside']
    if holding == o['screw_grip'] and not key:
        k['peak_hand_clamp'] = max(k['peak_hand_clamp'], held)     # torque put on by the hand alone
        if k['engaged'] is not None: k['hand_turns'] = max(k['hand_turns'], _q(s, o['hole']['angle_joint']) / math.tau)       # turns put in by hand
    if key and k['engaged'] is not None and k['hand_turns'] < HAND_TURNS_MIN: k['key_before_start'] = True      # the screwdriver went in before the screw had a full turn by hand
    if key and held * o['torque_per_clamp_m'] >= TORQUE_MIN_N_M: k['key_torque_reached'] = True
    for n in k['turned_back']:
        a, _ = screw_state(s, n); k['turned_back'][n] = max(k['turned_back'][n], k['start'][n][0] - a)
    # loose screw let go
    pos = d.xpos[k['screw_id']]; held_now = holding == o['screw_grip']
    if held_now and pos[2] > k['screw_rest_z'] + .010: k['lifted'] = True       # 10 mm above where it stood (measured from the scene itself: in a robot lab the instrument stands at another height)
    if k['was_held'] and not held_now and k['released'] is None and k['lifted']: k['released'] = float(d.time); k['released_at'] = pos.copy()
    if held_now and k['released'] is not None: k['released'] = None; k['drop_speed'] = 0.
    k['was_held'] = held_now
    if k['released'] is not None and not held_now and k['engaged'] is None and np.linalg.norm(pos - k['released_at']) > DROP_TRAVEL_M:
        v = d.qvel[m.joint(o['screw_joint']).dofadr[0]:][:3]; k['drop_speed'] = max(k['drop_speed'], float(np.linalg.norm(v)))
    # screwdriver let go
    dpos = d.xpos[k['driver_id']]; dheld = holding == o['driver']['grip']
    if dheld and dpos[2] > k['driver_rest'][2] + .02: k['driver_lifted'] = True
    if k['driver_was_held'] and not dheld and k['driver_lifted']: k['driver_released'] = float(d.time); k['driver_released_at'] = dpos.copy()
    if dheld and k['driver_released'] is not None: k['driver_released'] = None; k['driver_drop_speed'] = 0.
    k['driver_was_held'] = dheld
    if k['driver_released'] is not None and not dheld and np.linalg.norm(dpos - k['driver_released_at']) > DROP_TRAVEL_M:
        v = d.qvel[m.joint(o['driver']['free_joint']).dofadr[0]:][:3]; k['driver_drop_speed'] = max(k['driver_drop_speed'], float(np.linalg.norm(v)))


# ------------------------------------------------------------------ metrics
def metrics(task, result, contacts):
    if task._fr['mode'] == 'sma': return _metrics_sma(task, result)
    s = task.sim; k = task._fr; o = s.meta['fridge']; th = s.threads.sets['screw']; hole = o['hole']
    holding = s.grip_target if s.gripped else None; eng = k['engaged'] is not None
    turns = _q(s, hole['angle_joint']) / math.tau; travel = _q(s, hole['travel_joint']); tpc = o['torque_per_clamp_m']
    torque = k['clamp'] * tpc; peak = k['peak_clamp'] * tpc; hand_peak = k['peak_hand_clamp'] * tpc
    ps, Rs = frame(s, o['screw']); mouth = s.site('hole_mouth'); axis = k['axis']; tip = s.site('screw_tip'); table = float(s.site('tool_mat')[2])
    rel = tip - mouth; in_hole = float(rel @ axis) > .0005 and float(np.linalg.norm(rel - (rel @ axis) * axis)) < .0005
    key = key_in(s, o['screw']); dtip = s.site(o['driver']['driver'] + '_tip')
    if holding == o['screw_grip']:
        task.event('screw_gripped')
        if k['lifted']: task.event('screw_lifted')
    if in_hole: task.event('screw_in_hole')
    if th.at is not None and th.tilt < th.max_tilt: task.event('at_first_thread')
    if eng: task.event('thread_caught')
    started = eng and k['hand_turns'] >= HAND_TURNS_MIN
    if started: task.event('one_turn_by_hand')
    if started and k['released'] is not None and holding != o['screw_grip']: task.event('started_by_hand')
    if k['released'] is not None and eng: task.event('screw_released')
    if holding == o['driver']['grip']: task.event('driver_gripped')
    if key['inside'] and eng: task.event('key_in_socket')
    seated = eng and travel > o['engagement_m'] - SEATED_M and k['clamp'] > 5.
    if seated: task.event('head_seated')
    if seated and k['key_torque_reached']: task.event('torque_reached')
    clear = key['distance'] > CLEAR_M
    if 'torque_reached' in task.visited and clear: task.event('driver_withdrawn')
    if k['driver_released'] is not None and 'torque_reached' in task.visited: task.event('driver_put_down')
    fixed_seated = {n: screw_state(s, n)[1] > -SEATED_M for n in o['fixed_screws']}
    vel = s.d.qvel[s.m.joint(o['driver']['free_joint']).dofadr[0]:][:6]
    still = np.linalg.norm(vel[:3]) < .005 and np.linalg.norm(vel[3:]) < .1
    tight = seated and TORQUE_MIN_N_M <= torque and peak <= TORQUE_MAX_N_M and k['clamp'] >= CLAMP_KEEP_N and k['key_torque_reached'] and 'started_by_hand' in task.visited
    result.update(success=bool(tight and all(fixed_seated.values()) and clear and still),
                  error_m=max(o['engagement_m'] - travel, 0.) if eng else float(np.linalg.norm(s.site('screw_seat') - mouth)),
                  thread_caught=bool(eng), turns_in=turns, turns_to_seat=o['turns_to_seat'], screw_travel_mm=travel * 1000, clamp_force_N=k['clamp'], tightening_torque_N_m=torque,
                  peak_tightening_torque_N_m=peak, peak_torque_by_hand_N_m=hand_peak, turns_by_hand=k['hand_turns'], torque_min_N_m=TORQUE_MIN_N_M, torque_max_N_m=TORQUE_MAX_N_M, push_N=k['push'], peak_push_N=k['peak_push'], screw_tilt_deg=math.degrees(math.acos(float(np.clip(Rs[:, 1] @ axis, -1., 1.)))),
                  screw_in_hole=bool(in_hole), at_first_thread=th.at['name'] if th.at else None, key_in_socket=bool(key['inside']), key_depth_mm=key['depth'] * 1000, key_side_error_mm=key['side'] * 1000,
                  key_angle_on_hexagon_deg=math.degrees(key['twist']), driver_tilt_deg=math.degrees(key['tilt']), head_seated=bool(seated), other_screws_seated=bool(all(fixed_seated.values())),
                  peak_wiring_force_N=k['peak_wiring'], peak_part_force_N=k['peak_part'], screw_release_speed_m_s=k['drop_speed'], driver_release_speed_m_s=k['driver_drop_speed'],
                  holding=holding, gripped=bool(s.gripped), tip_clear=bool(clear),
                  phase=k['phase'].replace('_', ' ').capitalize() if getattr(task, '_baseline_used', False) else 'Manual control')
    if peak > TORQUE_MAX_N_M: result['failure'] = 'over_torqued'
    elif th.crossed is not None: result['failure'] = 'cross_threaded'
    elif hand_peak > SCREW_FINGER_LIMIT_N_M: result['failure'] = 'forced_by_hand'
    elif k['key_before_start']: result['failure'] = 'not_started_by_hand'
    elif k['pushed']: result['failure'] = 'pushed_too_hard'
    elif max(k['turned_back'].values()) > LOOSEN_LIMIT: result['failure'] = 'loosened_tight_screw'
    elif k['peak_wiring'] > WIRING_LIMIT_N: result['failure'] = 'struck_wiring'
    elif k['peak_part'] > PART_LIMIT_N: result['failure'] = 'struck_part'
    elif k['drop_speed'] > DROP_SPEED_M_S or (holding != o['screw_grip'] and not eng and ps[2] < table - .05): result['failure'] = 'screw_dropped'
    elif k['driver_drop_speed'] > DROP_SPEED_M_S or dtip[2] < table - .05: result['failure'] = 'driver_dropped'


def _metrics_sma(task, result):
    s = task.sim; k = task._fr; o = s.meta['sma']; t = k['target']; c = nut_state(s, t); th = s.threads.sets['sma']; wr = o['wrench']
    eng = k['engaged']; on_target = eng == t['name']; holding = s.grip_target if s.gripped else None
    turns = _q(s, t['angle_joint']) / math.tau; travel = _q(s, t['travel_joint']); tpc = o['torque_per_clamp_m']; torque = k['clamp'] * tpc; peak = k['peak_clamp'] * tpc
    hand_peak = k['peak_hand_clamp'] * tpc; face = s.site(o['nut_face_site']); w = sma_wrench.state(s); table = float(s.site('tool_mat')[2])
    if holding == o['grip']: task.event('plug_gripped')
    if th.at is not None and th.at['name'] == t['name'] and c['tilt'] < th.max_tilt: task.event('at_first_thread')
    if on_target: task.event('thread_caught')
    if on_target and turns > 2.: task.event('two_turns_on')
    seated = on_target and travel > o['seat_travel_m'] - SMA_SEATED_M and k['clamp'] > 5.
    if seated: task.event('seated')
    if seated and k['released'] is not None and holding != o['grip']: task.event('hand_tight')
    if holding == wr['grip']: task.event('wrench_gripped')
    if seated and w['on']: task.event('wrench_on_nut')
    if seated and k['wrench_gave_way']: task.event('wrench_gave_way')
    if seated and k['wrench_torque_reached']: task.event('torque_reached')
    if k['released'] is not None and eng: task.event('plug_released')
    hand_clear = holding != o['grip'] and float(np.linalg.norm(s.d.mocap_pos[0] - s.site(o['grip']))) > .03
    wrench_clear = w['distance'] > sma_wrench.CLEAR_M
    vel = s.d.qvel[s.m.joint(o['plug_joint']).dofadr[0]:][:6]; still = np.linalg.norm(vel[:3]) < .003 and np.linalg.norm(vel[3:]) < .1
    wrench_still = sma_wrench.still(s)
    tight = seated and SMA_TORQUE_MIN_N_M <= torque and peak <= SMA_TORQUE_MAX_N_M and k['wrench_torque_reached']
    if tight and wrench_clear: task.event('wrench_withdrawn')
    if tight and k['wrench_released'] is not None: task.event('wrench_put_down')
    result.update(success=bool(tight and k['released'] is not None and still and hand_clear and wrench_clear and wrench_still),
                  error_m=max(o['seat_travel_m'] - travel, 0.) if on_target else float(np.linalg.norm(face - s.site(t['site']))),
                  target_port=t['label'], target_port_name=t['name'], engaged_port=eng, turns_on=turns, turns_to_seat=o['turns_to_seat'], nut_travel_mm=travel * 1000,
                  clamp_force_N=k['clamp'], tightening_torque_N_m=torque, peak_tightening_torque_N_m=peak, peak_torque_by_hand_N_m=hand_peak, torque_min_N_m=SMA_TORQUE_MIN_N_M, torque_max_N_m=SMA_TORQUE_MAX_N_M,
                  radial_error_mm=c['radial'] * 1000, plug_tilt_deg=math.degrees(c['tilt']),
                  nut_face_to_first_thread_mm=c['depth'] * 1000, at_first_thread=th.at['name'] if th.at else None, push_force_N=k['sma_push'], peak_push_force_N=k['peak_sma_push'],
                  body_turn_deg=math.degrees(k['body_turn']), peak_body_turn_deg=math.degrees(k['peak_body_turn']), peak_neighbour_force_N=k['neighbour'], peak_wiring_force_N=k['peak_wiring'],
                  line_bend_rad=k['bend'], peak_line_bend_rad=k['peak_bend'], gripped=bool(s.gripped), holding=holding, hand_clear=bool(hand_clear), seated=bool(seated),
                  **sma_wrench.report(k, s, w),
                  phase=k['phase'].replace('_', ' ').capitalize() if getattr(task, '_baseline_used', False) else 'Manual control')
    if peak > SMA_TORQUE_MAX_N_M: result['failure'] = 'over_torqued'
    elif th.crossed is not None: result['failure'] = 'cross_threaded'
    elif hand_peak > SMA_FINGER_LIMIT_N_M: result['failure'] = 'forced_by_hand'
    elif k['peak_body_turn'] > BODY_TURN_LIMIT: result['failure'] = 'body_rotated'
    elif k['wrong'] is not None: result['failure'] = 'wrong_port'
    elif k['sma_pushed']: result['failure'] = 'pushed_too_hard'
    elif k['neighbour'] > NEIGHBOUR_LIMIT_N: result['failure'] = 'struck_neighbour'
    elif k['peak_wiring'] > WIRING_LIMIT_N: result['failure'] = 'struck_wiring'
    elif k['kinked']: result['failure'] = 'line_kinked'
    elif k['wrench_drop_speed'] > sma_wrench.DROP_SPEED_M_S or float(s.site(wr['wrench'] + '_jaw')[2]) < table - .05: result['failure'] = 'wrench_dropped'
    elif k['wrench_left_on'] and holding != wr['grip']: result['failure'] = 'wrench_left_on_connector'


# ------------------------------------------------------------------ baselines
def baseline(task):
    return _baseline_sma(task) if task._fr['mode'] == 'sma' else _baseline_screw(task)


def _baseline_screw(task):
    s = task.sim; k = task._fr; o = s.meta['fridge']; dt = s.m.opt.timestep * 20; K = o['give_N_per_m']; dv = o['driver']; hole = o['hole']
    k['phase_t'] += dt; phase = k['phase']; y = k['axis']; tpc = o['torque_per_clamp_m']; up = np.array([0., 0., 1.])

    def go(name):
        k['phase'] = name; k['phase_t'] = 0.

    if phase == 'reach':
        target = s.site(o['screw_grip'])
        if np.linalg.norm(s.d.mocap_pos[0] - target) < .0004: go('grab')
        return dict(tool_position=target.tolist())
    if phase == 'done': return {}
    mouth = s.site('hole_mouth'); first = s.site('hole_thread_start'); L = o['screw_length_m']; eng = k['engaged'] is not None
    turns = _q(s, hole['angle_joint']) / math.tau; ps, Rs = frame(s, o['screw'])
    if not phase.startswith('d_'):
        pg, Rg = frame(s, o['screw_grip'])
        if phase == 'grab':
            if s.gripped:
                k['rel_p'] = Rg.T @ (s.d.mocap_pos[0] - pg); k['rel_R'] = Rg.T @ mat_of(s.d.mocap_quat[0]); k['start_pose'] = (pg.copy(), Rg.copy())
                k['roll'] = _roll(Rg); k['half'] = float(-s.m.body(o['screw_grip']).pos[1]); go('lift')
            return dict(grip=True)
        if phase == 'release':
            if k['phase_t'] > .3: go('back_off')
            return dict(grip=False)
        if phase == 'back_off':                                # hand straight back from the screw
            if k['phase_t'] <= dt: k['away'] = (s.d.mocap_pos[0] - y * .05).tolist()
            if k['phase_t'] > .8: go('d_reach' if BASELINE_USE_DRIVER and k.get('started') else 'done')
            return dict(tool_position=k['away'])
        p0, R0 = k['start_pose']; tilt = _rx(BASELINE_TILT); axis = tilt @ y; side = np.array([BASELINE_OFFSET_M, 0, 0])

        def pose(seat_at, push_N, roll):
            """Hand command that puts the screw's seat plane (underside of the head) at seat_at, pushing along the screw with push_N."""
            return _hand(k, seat_at + side + axis * (-k['half'] + push_N / K), tilt @ _ry(roll))

        if phase == 'lift':                                   # straight up out of the stand first, then turned level
            if not k.get('out'):
                act = _hand(k, p0 + [0, 0, .016], R0)
                if _at(s, act, .001, .02): k['out'] = True
                return act
            act = _hand(k, p0 + [0, 0, .035], _ry(k['roll']))
            if _at(s, act, .001, .02): go('carry')
            return act
        if phase == 'carry':                                  # in front of the hole, 30 mm back, first at the lifted height
            if BASELINE_DROP and k['phase_t'] > 1.2:
                go('done'); return dict(grip=False)
            act = pose(first - axis * (L + .030), 0., k['roll']); high = p0[2] + .035 - act['tool_position'][2]
            if k.get('descend'):
                if _at(s, act, .001, .02) and k['phase_t'] > .3: go('insert')
                return act
            act['tool_position'][2] += max(high, 0.)
            if _at(s, act, .001, .02): k['descend'] = True
            return act
        if phase == 'insert':                                 # through the clearance hole until the tip is on the first thread
            k['d'] = min(0., k.get('d', -.030) + .02 * dt)
            if k['d'] >= 0. and k['phase_t'] > .4: go('start')
            return pose(first - axis * (L - k['d']), 0., k['roll'])
        if phase == 'start':                                  # light push, turning clockwise until the thread starts meet (at most one turn)
            if BASELINE_TURN: k['roll'] += BASELINE_DIRECTION * 3. * dt
            if eng: k['turn0'] = turns; go('run')
            if k['phase_t'] > (5. if BASELINE_TURN else 1.5): go('release')
            return pose(first - axis * L, BASELINE_START_PUSH_N, k['roll'])
        if phase == 'run':                                    # a couple of turns by hand, following the screw in
            k['roll'] += BASELINE_TURN_RAD_S * dt
            if not BASELINE_HAND_ONLY and turns - k['turn0'] >= BASELINE_FINGER_TURNS: k['started'] = True; go('settle')
            if BASELINE_HAND_ONLY and k['clamp'] > 2.: go('hand_tighten')
            return pose(ps, 1., k['roll'])
        if phase == 'hand_tighten':
            k['roll'] += BASELINE_TIGHTEN_RAD_S * dt
            if k['clamp'] * tpc >= BASELINE_TORQUE_N_M or k['phase_t'] > 20.: go('settle')
            return pose(ps, 1., k['roll'])
        if phase == 'settle':
            if k['phase_t'] > .3: go('release')
            return pose(ps, 0., k['roll'])
        raise RuntimeError('Unknown baseline phase ' + phase)
    # ---------------------------------------------------------------- hand on the screwdriver
    grip_at = dv['grip_at_m']
    if phase == 'd_reach':
        target = s.site(dv['grip'])
        if np.linalg.norm(s.d.mocap_pos[0] - target) < .0004: go('d_grab')
        return dict(tool_position=target.tolist())
    pg, Rg = frame(s, dv['grip'])
    if phase == 'd_grab':
        if s.gripped:
            k['rel_p'] = Rg.T @ (s.d.mocap_pos[0] - pg); k['rel_R'] = Rg.T @ mat_of(s.d.mocap_quat[0]); k['d_rest'] = (pg.copy(), Rg.copy()); k['d_roll'] = 0.; k.pop('descend', None); go('d_lift')
        return dict(grip=True)
    if phase == 'd_release':
        if k['phase_t'] > .3: go('d_retract')
        return dict(grip=False)
    if phase == 'd_retract':
        return dict(tool_position=(s.site(dv['grip']) + [0, 0, .08]).tolist()) if k['phase_t'] <= dt else {}
    p0, R0 = k['d_rest']
    if BASELINE_SCREW == 'other':
        name = o['fixed_screws'][0]; body = name; head = s.site(name + '_head'); Rh = frame(s, name)[1]
    else:
        body = o['screw']; head = s.site('screw_head'); Rh = Rs
    key = key_in(s, body)

    def dpose(tip_along, push_N, roll):
        """Hand command that puts the screwdriver tip at head + tip_along (m, along the screw axis; 0 = on top of the head)."""
        return _hand(k, head + y * (tip_along - grip_at + push_N / K), _ry(roll))

    if phase == 'd_lift':
        act = _hand(k, p0 + [0, 0, .05], R0)
        if _at(s, act, .001, .02): go('d_carry')
        return act
    if phase == 'd_carry':                                    # in front of the screw, blade along its axis, 120 mm back, first at the lifted height
        if BASELINE_DROP_DRIVER and k['phase_t'] > 1.5:
            go('done'); return dict(grip=False)
        act = dpose(-.120, 0., 0.); high = p0[2] + .05 - act['tool_position'][2]
        if k.get('descend'):
            if _at(s, act, .001, .02) and k['phase_t'] > .3: go('d_approach')
            return act
        act['tool_position'][2] += max(high, 0.)
        if _at(s, act, .001, .02): k['descend'] = True
        return act
    if phase == 'd_approach':
        if not BASELINE_SEEK: k['d_roll'] = (_roll(Rh) + math.pi / 6) % (math.pi / 3) - math.pi / 6       # the key's flats onto the socket's
        act = dpose(-.0015, 0., k['d_roll'])
        if _at(s, act, .0004, .01) and k['phase_t'] > .3: go('d_touch')
        return act
    floor = o['socket_depth_m']
    if phase == 'd_touch':                                    # 3 N on the head: an aligned key drops into the socket
        if BASELINE_SEEK:
            if key['depth'] < .0005: k['d_roll'] += 1.5 * dt                       # turning on the head until the hexagon drops in
            elif key['twist'] > math.radians(.5): k['d_roll'] -= .5 * dt           # it has: take the turning load off so that the key slides to the bottom
        if key['depth'] > .0011 and k['phase_t'] > .2: go('d_drive')
        if k['phase_t'] > 12.: go('d_retract_tip')
        return dpose(0., 3., k['d_roll'])
    if phase == 'd_drive':                                    # push and turn until the head is down
        k['d_roll'] += BASELINE_DRIVE_DIRECTION * BASELINE_TURN_RAD_S * dt
        if BASELINE_SCREW == 'other':
            if k['phase_t'] > 1.5: go('d_retract_tip')
        elif k['clamp'] > 2. and BASELINE_DRIVE_DIRECTION > 0: go('d_tighten')
        if k['phase_t'] > 25.: go('d_retract_tip')
        return dpose(floor, BASELINE_PUSH_N, k['d_roll'])
    if phase == 'd_tighten':
        k['d_roll'] += BASELINE_TIGHTEN_RAD_S * dt
        if k['clamp'] * tpc >= BASELINE_TORQUE_N_M or k['phase_t'] > 20.: go('d_unwind')
        return dpose(floor, BASELINE_PUSH_N, k['d_roll'])
    if phase == 'd_unwind':                                   # take the load off the key before pulling it out
        if key['twist'] > math.radians(1.) and k['phase_t'] < 3.: k['d_roll'] -= .8 * dt; k['unwound'] = k['phase_t']
        elif k['phase_t'] > k.get('unwound', 0.) + .3: go('d_retract_tip')
        return dpose(floor, 2., k['d_roll'])
    if phase == 'd_retract_tip':
        act = dpose(-.120, 0., k['d_roll'])
        if _at(s, act, .001, .02): go('d_rise' if BASELINE_RETURN else 'done')
        return act
    if phase == 'd_rise':
        act = dpose(-.120, 0., k['d_roll']); act['tool_position'][2] += max(p0[2] + .05 - act['tool_position'][2], 0.)
        if _at(s, act, .001, .02): go('d_return')
        return act
    if phase == 'd_return':
        act = _hand(k, p0 + [0, 0, .05], R0)
        if _at(s, act, .001, .02): go('d_set_down')
        return act
    if phase == 'd_set_down':
        act = _hand(k, p0 + [0, 0, .0006], R0)
        v = s.d.qvel[s.m.joint(dv['free_joint']).dofadr[0]:][:3]
        if _at(s, act, .0004, .01) and np.linalg.norm(v) < .003 and k['phase_t'] > .3: go('d_release')
        return act
    raise RuntimeError('Unknown baseline phase ' + phase)


def _baseline_sma(task):
    s = task.sim; k = task._fr; o = s.meta['sma']; dt = s.m.opt.timestep * 20; K = o['give_N_per_m']
    k['phase_t'] += dt; phase = k['phase']; y = np.array(o['mating_axis'], float); tpc = o['torque_per_clamp_m']

    def go(name):
        k['phase'] = name; k['phase_t'] = 0.

    if phase == 'reach':
        target = s.site(o['grip'])
        if np.linalg.norm(s.d.mocap_pos[0] - target) < .0004: go('grab')
        return dict(tool_position=target.tolist())
    if phase == 'done': return {}
    if phase.startswith('w_'):
        return sma_wrench.baseline(k, s, go, dt, k['clamp'] * tpc, direction=BASELINE_WRENCH_DIRECTION, rad_s=BASELINE_WRENCH_RAD_S, stop_N_m=BASELINE_WRENCH_STOP_N_M,
                                   force_N_m=BASELINE_WRENCH_FORCE_N_M, drop=BASELINE_DROP_WRENCH, put_back=BASELINE_WRENCH_RETURN, leave_on=BASELINE_LEAVE_WRENCH)
    pg, Rg = frame(s, o['grip'])
    if phase == 'grab':
        if s.gripped:
            k['rel_p'] = Rg.T @ (s.d.mocap_pos[0] - pg); k['rel_R'] = Rg.T @ mat_of(s.d.mocap_quat[0]); k['start_pose'] = (pg.copy(), Rg.copy())
            k['roll'] = _roll(RXD.T @ Rg); k['half'] = float(-s.m.body(o['grip']).pos[1])
            if BASELINE_TURN_BODY: s.m.dof_frictionloss[s.m.joint(o['nut_joint']).dofadr[0]] = 5.
            go('carry')
        return dict(grip=True)
    if phase == 'release':
        if k['phase_t'] > .3: go('retract')
        return dict(grip=False)
    if phase == 'retract':                                    # hand up and toward the front, clear of the plug
        if k['phase_t'] <= dt: k['away'] = (s.site(o['grip']) + [0, -.05, .01]).tolist()
        if k['phase_t'] > 1.0: go('w_reach' if BASELINE_USE_WRENCH and k.get('hand_tight') else 'done')
        return dict(tool_position=k['away'])
    if BASELINE_PORT is None: jack = k['target']
    elif BASELINE_PORT == 'other': jack = next(j for j in o['jacks'] if j is not k['target'])
    else: jack = k['by_name'][BASELINE_PORT]
    face = s.site(jack['site']); nut_p, nut_R = frame(s, o['nut']); eng = k['engaged']; turns = _q(s, jack['angle_joint']) / math.tau
    tilt = _rx(BASELINE_TILT); axis = tilt @ y; side = np.array([BASELINE_OFFSET_M, 0, 0])

    def pose(nut_face, push_N, roll):
        return _hand(k, nut_face + side + axis * (-k['half'] + push_N / K), tilt @ RXD @ _ry(roll))

    if phase == 'carry':                                      # over the port, 10 mm above its face
        if BASELINE_DROP and k['phase_t'] > .6:
            go('done'); return dict(grip=False)
        act = pose(face - axis * .010, 0., k['roll'])
        if _at(s, act, .001, .02) and k['phase_t'] > .4: go('approach')
        return act
    if phase == 'approach':
        act = pose(face - axis * .002, 0., k['roll'])
        if _at(s, act, .0004, .01) and k['phase_t'] > .3: go('start')
        return act
    if phase == 'start':
        if BASELINE_TURN: k['roll'] += BASELINE_DIRECTION * 3. * dt
        if eng is not None: go('run')
        if k['phase_t'] > (6. if BASELINE_TURN else 2.5): go('release')
        c = nut_state(s, jack)                                # the bent line pushes back: lean on it until the nut is down on the first thread
        k['lean'] = min(12., k.get('lean', 0.) + 6. * dt) if c['depth'] < -.0006 else max(0., k.get('lean', 0.) - 6. * dt)
        return pose(face, BASELINE_START_PUSH_N + 1. + k.get('lean', 0.), k['roll'])
    if phase == 'run':
        k['roll'] += (BASELINE_TURN_RAD_S if turns < o['turns_to_seat'] - .3 else 1.) * dt
        if BASELINE_STOP_TURNS is not None and turns >= BASELINE_STOP_TURNS: go('release')
        elif k['clamp'] > 2.: go('tighten')
        return pose(nut_p, 1., k['roll'])
    if phase == 'tighten':                                    # hand-tight
        k['roll'] += BASELINE_SMA_TIGHTEN_RAD_S * dt
        if k['clamp'] * tpc >= BASELINE_SMA_TORQUE_N_M or k['phase_t'] > 20.: k['hand_tight'] = True; go('settle')
        return pose(nut_p, 1., k['roll'])
    if phase == 'settle':
        if k['phase_t'] > .3: go('release')
        return pose(nut_p, 0., k['roll'])
    raise RuntimeError('Unknown baseline phase ' + phase)
