"""Squeeze-to-dispense tasks (010_squeeze_liquid).

  squeeze.eyedrop_place  With an eye-drop bottle of seeded softness: carry it to the seeded well of the spot plate
                         with a light holding grip, then squeeze it over the well to put exactly one drop in.
  squeeze.pipette_place  The same with the glass dropper lifted out of its bottle.
  squeeze.wash_aim       Bring the wash bottle's nozzle close over the beaker mouth and squeeze 25 mL into it.

In all three the grip force follows the same pattern, measured from the squeeze
pads on the round body of the container (the bulb, for the glass dropper):
  moving       a small force that only holds the tool (well below the dispensing threshold);
  dispensing   a larger force, applied only once the outlet is over the target.
Squeezing above the threshold anywhere else is a failure (squeezed_away_from_*). The carrying grip is judged on its
50 ms average (like the robot's 35 N rule) against a range: below half the threshold it is a light grip; from half to
three quarters it is accepted but reported (event firm_grip_while_moving); above three quarters it fails
(heavy_grip_while_moving). Until 2026-12-03 a single 1 ms reading above half the threshold failed.

The liquid is the particle/drop model in benchmarks/dispense.py. Baselines drive
the bench hand fixture and the squeeze-pad actuators from privileged state.
"""
import math

import numpy as np

from wafer_tasks import frame, quat_of, mat_of, _hand, _at

TASKS = {
    'squeeze.eyedrop_place': dict(asset='squeeze', title='Carry an eye-drop bottle with a light grip and squeeze one drop into a well',
        seconds=30, tolerance_m=.010,
        description='Pick up the seeded eye-drop bottle, carry it to the seeded well with only a light holding grip, squeeze over '
                    'the well until exactly one drop falls, then relax the grip.',
        baseline='state-informed bench fixture'),
    'squeeze.pipette_place': dict(asset='squeeze', title='Carry a glass dropper with a light grip and squeeze one drop into a well',
        seconds=30, tolerance_m=.010,
        description='Lift the glass dropper out of its bottle, carry it to the seeded well with a light grip on the bulb, squeeze '
                    'over the well until exactly one drop falls, then relax the grip.',
        baseline='state-informed bench fixture'),
    'squeeze.wash_aim': dict(asset='squeeze', title='Bring the wash-bottle nozzle to a beaker mouth and squeeze 25 mL in',
        seconds=30, tolerance_m=.035,
        description='Carry the wash bottle with a light grip, bring its nozzle close over the beaker mouth, squeeze 25 mL into the '
                    'beaker without spilling, then relax the grip.',
        baseline='state-informed bench fixture'),
}

HOLD_FRACTION = .2              # baseline holding grip while moving, as a fraction of the dispensing threshold
HOLD_LIMIT_FRACTION = .5        # the carrying grip counts as light below this fraction of the threshold ...
HOLD_FAIL_FRACTION = .75        # ... is accepted but reported up to this one, and fails above it
HOLD_WINDOW_S = .05             # the carrying grip is judged on its mean over this window (like the robot's 35 N rule)
if __import__('os').environ.get('LAB_GRIP_RULE') == 'squeeze2':     # the rule before 2026-12-03 (for reruns of rounds 7 and 8)
    HOLD_FAIL_FRACTION, HOLD_WINDOW_S = .5, 1e-9                     # any single reading above half the threshold fails
RELAXED_FRACTION = .5           # at the end the squeeze must be back below this fraction
OVER_WELL_HEIGHT_M = .030       # drop tools: "over the target" = tip within the well radius and this far above it
NEAR_BEAKER_M = .030            # wash bottle: nozzle within this distance of the beaker axis (inside the mouth) ...
NEAR_BEAKER_HEIGHT_M = .030     # ... and no more than this above the rim, while liquid flows
WASH_TILT = math.radians(50.)   # baseline: the bottle is tipped forward so its nozzle points down into the beaker
WASH_TIP_HEIGHT_M = .018        # baseline nozzle height above the rim
WASH_SPEED_M_S = 1.0            # baseline stream speed
WASH_TARGET_M3 = 25e-6
WASH_SPILL_LIMIT_M3 = 3e-6
TOOLS = {'squeeze.pipette_place': 'dropper', 'squeeze.wash_aim': 'wash'}
SOFTNESS = ['eyedrop_soft', 'eyedrop_medium', 'eyedrop_stiff']


def _tool_spec(sim, name):
    return next(t for t in sim.meta['dispense']['tools'] if t['name'] == name)


def over_target(task):
    """True when the tool's outlet is over its target: the goal well (drop tools) or the beaker mouth (wash bottle)."""
    s = task.sim; k = task._sq; tip, _ = s.dispense.tip(k['tool'])
    if task.name == 'squeeze.wash_aim':
        c = s.site('beaker_mouth')
        return bool(np.linalg.norm(tip[:2] - c[:2]) <= NEAR_BEAKER_M and -.005 <= tip[2] - c[2] <= NEAR_BEAKER_HEIGHT_M)
    c = s.site(k['well']); radius = next(t['radius_m'] for t in s.meta['dispense']['targets'] if t['name'] == k['well'])
    return bool(np.linalg.norm(tip[:2] - c[:2]) <= radius and 0. <= tip[2] - c[2] <= OVER_WELL_HEIGHT_M)


# ------------------------------------------------------------------ reset
def reset(task, rng):
    import mujoco as mj
    s = task.sim; m, d = s.m, s.d
    for body in ['wash', 'dropper_bottle', 'beaker'] + SOFTNESS:
        q = m.joint(body + '_free').qposadr[0]
        shift = rng.uniform(-.005, .005, 2) if body != 'beaker' else rng.uniform([-.03, -.04], [.03, .04])
        d.qpos[q:q + 2] += shift
        if body == 'dropper_bottle':        # the dropper sits in its bottle
            qd = m.joint('dropper_free').qposadr[0]; d.qpos[qd:qd + 2] += shift
    yaw = float(rng.uniform(-math.pi, math.pi)); q = m.joint('wash_free').qposadr[0]
    d.qpos[q + 3:q + 7] = [math.cos(yaw / 2), 0, 0, math.sin(yaw / 2)]
    mj.mj_forward(m, d)
    tool = TOOLS.get(task.name) or SOFTNESS[int(rng.integers(3))]
    well = int(rng.integers(3)) + 1
    s.home_fixture(tool + '_grip')
    task._sq = dict(phase='reach', phase_t=0., tool=tool, well=f'well_{well}', spec=_tool_spec(s, tool),
                    moving_peak_N=0., moving_window=[], dispensing_peak_N=0., squeezed_away=False, flowed_away=False, max_flow_distance=0.)
    s.monitors = [lambda: _monitor(task)]


def _monitor(task):
    """Every physics step: the squeeze force while moving and while dispensing, and where liquid was let out."""
    s = task.sim; k = task._sq; dp = s.dispense; tool = k['tool']
    if not (s.gripped and s.grip_target == tool):
        k['moving_window'] = []
        return
    F = dp.force(tool); F0 = k['spec']['threshold_force_N']; st = dp.state_of[tool]
    if over_target(task):
        k['moving_window'] = []
        k['dispensing_peak_N'] = max(k['dispensing_peak_N'], F)
    else:
        w = k['moving_window']; w.append(F)
        n = max(1, round(HOLD_WINDOW_S / s.m.opt.timestep))
        del w[:-n]
        if len(w) == n:                      # a full window of carrying: its mean is the judged grip
            k['moving_peak_N'] = max(k['moving_peak_N'], sum(w) / n)
        if F >= F0:
            k['squeezed_away'] = True
        if st['flowing']:
            k['flowed_away'] = True


# ------------------------------------------------------------------ metrics
def metrics(task, result, contacts):
    s = task.sim; k = task._sq; tool = k['tool']; dp = s.dispense; st = dp.state_of[tool]
    F = dp.force(tool); F0 = k['spec']['threshold_force_N']
    tip, axis = dp.tip(tool); held = bool(s.gripped and s.grip_target == tool); over = over_target(task)
    if held:
        task.event('tool_gripped')
    if held and k['moving_peak_N'] >= HOLD_LIMIT_FRACTION * F0:
        task.event('firm_grip_while_moving')
    if held and over and k['moving_peak_N'] < HOLD_FAIL_FRACTION * F0:
        task.event('carried_with_light_grip')
    if held and over and F >= F0:
        task.event('squeezed_over_target')
    result.update(tool=tool, squeeze_force_N=F, threshold_force_N=F0, pendant_uL=st['pendant'] * 1e9, tool_in_hand=s.grip_target,
                  over_target=over, moving_grip_force_N=k['moving_peak_N'], dispensing_force_N=k['dispensing_peak_N'],
                  holding_force_limit_N=HOLD_LIMIT_FRACTION * F0, holding_force_fail_N=HOLD_FAIL_FRACTION * F0,
                  grip_pattern_ok=bool(k['moving_peak_N'] < HOLD_FAIL_FRACTION * F0 <= F0 <= k['dispensing_peak_N']))
    pattern = 'carried_with_light_grip' in task.visited and 'squeezed_over_target' in task.visited and not k['squeezed_away']
    if task.name == 'squeeze.wash_aim':
        c = s.site('beaker_mouth'); dist = float(np.linalg.norm(tip[:2] - c[:2]))
        if st['flowing']:
            task.event('stream_started'); k['max_flow_distance'] = max(k['max_flow_distance'], dist)
        received = dp.received['beaker']
        if received >= WASH_TARGET_M3:
            task.event('target_volume_reached')
        done = received >= WASH_TARGET_M3 and not st['flowing'] and F < RELAXED_FRACTION * F0 and not dp.particles
        result.update(success=done and dp.spilled <= WASH_SPILL_LIMIT_M3 and pattern and not k['flowed_away'], error_m=dist,
                      received_mL=received * 1e6, spilled_mL=dp.spilled * 1e6, exit_speed_m_s=st['speed'], nozzle_distance_m=dist,
                      nozzle_height_above_rim_m=float(tip[2] - c[2]), max_flow_distance_m=k['max_flow_distance'], reservoir_mL=st['reservoir'] * 1e6)
        if dp.spilled > WASH_SPILL_LIMIT_M3:
            result['failure'] = 'liquid_spilled'
        elif k['flowed_away'] or k['squeezed_away']:
            result['failure'] = 'squeezed_away_from_beaker'
        elif any('wash' in c_['a'] + c_['b'] and 'beaker__' in c_['a'] + c_['b'] and c_['normal_N'] > .5 for c_ in contacts):
            result['failure'] = 'bottle_struck_beaker'
        elif k['moving_peak_N'] >= HOLD_FAIL_FRACTION * F0:
            result['failure'] = 'heavy_grip_while_moving'
        return
    # ---- drop tasks
    if st['pendant'] > 0 or st['drops'] > 0:
        task.event('drop_formed')
    drops = dp.drops(tool); goal = [x for x in drops if x['target'] == k['well']]; missed = [x for x in drops if x['target'] != k['well']]
    if goal:
        task.event('drop_in_well')
    c = s.site(k['well'])
    relaxed = F < RELAXED_FRACTION * F0 and st['pendant'] < 5e-9 and not st['flowing']
    result.update(success=pattern and len(goal) == 1 and not missed and relaxed,
                  error_m=float(goal[0]['offset_m']) if goal else float(np.linalg.norm(tip[:2] - c[:2])), goal_well=k['well'],
                  softness=k['spec'].get('softness'), drops_in_well=len(goal), drops_elsewhere=len(missed),
                  drop_volume_uL=goal[0]['volume_m3'] * 1e9 if goal else None, tip_speed_m_s=st['tip_speed'])
    if missed:
        result['failure'] = 'drop_missed_well'
    elif len(goal) > 1:
        result['failure'] = 'extra_drop'
    elif k['squeezed_away']:
        result['failure'] = 'squeezed_away_from_well'
    elif k['moving_peak_N'] >= HOLD_FAIL_FRACTION * F0:
        result['failure'] = 'heavy_grip_while_moving'


# ------------------------------------------------------------------ baselines
def _pads(k, force):
    """Pad travel command (both pads) that produces the given squeeze force."""
    x = force / k['spec']['pad_stiffness_N_m']
    return {p: x for p in k['spec']['pads']}


def baseline(task):
    s = task.sim; k = task._sq; tool = k['tool']; dp = s.dispense
    k['phase_t'] += s.m.opt.timestep * 20
    phase = k['phase']; F0 = k['spec']['threshold_force_N']

    def go(name):
        k['phase'] = name; k['phase_t'] = 0.

    if phase == 'reach':
        target = s.site(tool + '_grip')
        if np.linalg.norm(s.d.mocap_pos[0] - target) < .0005: go('grab')
        return dict(tool_position=target.tolist())
    p, R = frame(s, tool)
    if phase == 'grab':
        if s.gripped:
            k['rel_p'] = R.T @ (s.d.mocap_pos[0] - p); k['rel_R'] = R.T @ mat_of(s.d.mocap_quat[0])
            k['start'] = (p.copy(), R.copy()); tip, _ = dp.tip(tool); k['tip_local'] = R.T @ (tip - p); go('raise')
        return dict(grip=True)
    p0, R0 = k['start']
    hold = _pads(k, HOLD_FRACTION * F0)      # light grip on the round body: enough to hold the tool, far below the threshold
    if phase == 'raise':
        act = _hand(k, p0 + [0, 0, .10 if tool == 'wash' else .12], R0)
        if _at(s, act): go('over' if tool == 'wash' else 'move')
        return {**act, **hold}
    if tool == 'wash':
        return _wash(task, go, p, R, hold)
    # Droppers: tip pointing straight down. The eye-drop bottle is turned over; the pipette already points down.
    R_des = R0 @ np.diag([1., -1., -1.]) if tool != 'dropper' else R0
    well = s.site(k['well'])

    def pose(tip_target):
        return tip_target - R_des @ k['tip_local'], R_des

    over = well + [0., 0., .015]
    st = dp.state_of[tool]
    if phase == 'move':         # carry the tool to the well with the light grip only
        act = _hand(k, *pose(over))
        if _at(s, act, .0003) and k['phase_t'] > .3: go('settle')
        return {**act, **hold}
    if phase == 'settle':
        if k['phase_t'] > .3: go('squeeze')
        return {**_hand(k, *pose(over)), **hold}
    if phase == 'squeeze':      # over the well: squeeze 30 % above the threshold until one drop has fallen
        if st['drops'] >= 1: go('relax')
        return {**_hand(k, *pose(over)), **_pads(k, 1.3 * F0)}
    if phase == 'relax':        # back to the light grip
        if k['phase_t'] > 1.2: go('retreat')
        return {**_hand(k, *pose(over)), **hold}
    if phase == 'retreat':
        return {**_hand(k, *pose(over + [0., 0., .04])), **hold}
    raise RuntimeError('Unknown squeeze baseline phase ' + phase)


def _wash(task, go, p, R, hold):
    s = task.sim; k = task._sq; dp = s.dispense; spec = k['spec']; phase = k['phase']
    c = s.site('beaker_mouth')
    if 'aim' not in k:
        # Tip the bottle forward so the nozzle points down into the beaker, with the nozzle tip just above the rim
        # and close to the beaker axis. The stream then only has a short fall into the mouth.
        tip, axis = dp.tip('wash'); local_axis = R.T @ axis
        to_beaker = c[:2] - p[:2]; to_beaker = to_beaker / np.linalg.norm(to_beaker)
        yaw = math.atan2(to_beaker[1], to_beaker[0]) - math.atan2(local_axis[1], local_axis[0])
        Rz = np.array([[math.cos(yaw), -math.sin(yaw), 0], [math.sin(yaw), math.cos(yaw), 0], [0, 0, 1.]])
        # Lean about the horizontal axis square to the aiming direction.
        n = np.array([-to_beaker[1], to_beaker[0], 0.]); K = np.array([[0, -n[2], n[1]], [n[2], 0, -n[0]], [-n[1], n[0], 0]])
        lean = np.eye(3) + math.sin(WASH_TILT) * K + (1 - math.cos(WASH_TILT)) * K @ K
        Rt = lean @ Rz; a_w = Rt @ local_axis
        v = WASH_SPEED_M_S; h = WASH_TIP_HEIGHT_M
        t = (a_w[2] * v + math.sqrt((a_w[2] * v) ** 2 + 2 * 9.81 * h)) / 9.81          # fall time to the rim plane
        reach = v * float(np.linalg.norm(a_w[:2])) * t                                  # horizontal travel of the stream
        tip_des = np.array([*(c[:2] - to_beaker * reach), c[2] + h])
        force = spec['threshold_force_N'] + spec['pad_area_m2'] * dp.rho * v * v / (2 * spec['discharge_coefficient'] ** 2)
        k['aim'] = dict(pose=(tip_des - Rt @ k['tip_local'], Rt), force=force, speed=v)
    aim = k['aim']; above = (aim['pose'][0] + [0, 0, .06], aim['pose'][1])
    if phase == 'over':         # tip the bottle while it is still above the beaker
        act = _hand(k, *above)
        if _at(s, act, .0006, .01) and k['phase_t'] > .5: go('aim')
        return {**act, **hold}
    if phase == 'aim':          # lower the nozzle to the beaker mouth
        act = _hand(k, *aim['pose'])
        if _at(s, act, .0004, .004) and k['phase_t'] > .5: go('squeeze')
        return {**act, **hold}
    if phase == 'squeeze':      # nozzle at the mouth: squeeze
        if dp.received['beaker'] >= WASH_TARGET_M3 + 3e-6: go('relax')
        return {**_hand(k, *aim['pose']), **_pads(k, aim['force'])}
    if phase == 'relax':        # back to the light grip, let the last of the stream land
        if k['phase_t'] > 1.0: go('retreat')
        return {**_hand(k, *aim['pose']), **hold}
    if phase == 'retreat':
        return {**_hand(k, *above), **hold}
    raise RuntimeError('Unknown wash baseline phase ' + phase)
