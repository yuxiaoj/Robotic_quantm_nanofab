"""Beaker tasks on the wet bench (007_beaker).

  beaker.place  carry the filled 250 mL beaker to the marked ring and set it down upright.
  beaker.pour   pour ALL the liquid into the 400 mL beaker, slowly and through the spout, with the
                spout held over the receiver mouth, then set the empty beaker back where it was.

Success is judged from measured MuJoCo state, contacts and the quasi-static
liquid state (benchmarks/liquid.py). There is no fluid simulation: liquid leaves
the beaker when its flat surface reaches the rim, and the surface is tilted by
the beaker's own tilt plus an estimate for fast handling (twice the smoothed
acceleration, see liquid.py). `liquid_spilled` therefore means: tilted too far,
accelerated too hard, or a combination of the two. The baselines drive the explicit grip
fixture (a mocap weld engaged at the beaker grip site), not a robot hand.
"""
import math

import numpy as np

TASKS = {
    'beaker.place': dict(asset='beaker', title='Move a filled beaker onto a marked spot', seconds=14, tolerance_m=.003,
                         description='Grip the filled beaker, carry it to the marked ring and set it down upright. Tilting it or jerking it '
                                     '(fast starts and stops) spills the liquid.',
                         baseline='state-informed bench fixture'),
    'beaker.pour': dict(asset='beaker', title='Pour all the liquid into a second beaker, slowly', seconds=60, tolerance_m=.010,
                        description='Hold the spout over the receiver mouth, tip the beaker slowly until it is fully tilted and '
                                    'empty, then set it back upright where it started.',
                        baseline='state-informed bench fixture'),
}
PHASES = dict(approach='Reach the beaker', grip='Grip', lift='Lift', carry='Carry', lower='Lower', release='Release',
              retract='Retract', align='Align spout over receiver', tilt='Pour slowly', hold='Drain fully tilted',
              untilt='Tilt back', carry_back='Carry back')

SPILL_LIMIT_M3 = {'beaker.place': .5e-6, 'beaker.pour': 1e-6}
FILL_RANGE_M3 = (120e-6, 180e-6)   # seeded fill of the 250 mL beaker
RECEIVER_SHIFT_M = .015       # seeded receiver position, +/- per axis
UPRIGHT_TOLERANCE_RAD = math.radians(5.)   # a set-down beaker counts as upright within this tilt
POUR_FRACTION = .99           # of the initial volume must reach the receiver ...
EMPTY_LIMIT_M3 = .5e-6        # ... and no more than this may stay in the beaker
POUR_RATE_LIMIT_M3_S = 15e-6  # slow pour: outflow averaged over RATE_WINDOW_S may not exceed this
RATE_WINDOW_S = .5
BASELINE_POUR_RATE_M3_S = 8e-6
# Alignment of the two beakers, checked whenever liquid is leaving the beaker:
ALIGN_MARGIN_M = .008         # the pour point is inside the receiver mouth, at least this far from its inner wall,
ALIGN_HEIGHT_M = .060         # no more than this above the receiver rim (and not below it),
ALIGN_SPOUT_RAD = math.radians(25.)   # and the liquid leaves through the spout (lowest rim point within this of the spout)
LANDING_SPEED_LIMIT_M_S = .25 # free-fall speed when the released beaker meets the bench (~3 mm drop; estimate, not a glass rating)
PRESS_LIMIT = 2.              # held beaker pushed on the bench with > 2x its weight ...
PRESS_LIMIT_S = .02           # ... for longer than 20 ms counts as pressing it into the bench
RECEIVER_CONTACT_LIMIT_N = .05
PLACE_TOLERANCE_M = .003
RETURN_TOLERANCE_M = .010
MAX_TILT_RAD = math.radians(115)   # baseline pour tilt
RELEASE_GAP_M = .0005              # baseline release height above the deck
POUR_OFFSET_M = .020               # baseline: pour point this far from the receiver axis, on the beaker's side


# ------------------------------------------------------------------ helpers
def qmul(a, b):
    w1, x1, y1, z1 = a; w2, x2, y2, z2 = b
    return np.array([w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2, w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
                     w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2, w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2])


def axis_angle(axis, angle):
    axis = np.asarray(axis, float) / np.linalg.norm(axis)
    return np.array([math.cos(angle / 2), *(axis * math.sin(angle / 2))])


def frame(sim, name):
    b = sim.m.body(name).id
    return sim.d.xpos[b].copy(), sim.d.xmat[b].reshape(3, 3).copy(), b


def tilt_of(R):
    return math.acos(float(np.clip(R[2, 2], -1., 1.)))


def _container(sim, name):
    return next(c for c in sim.liquid.containers if c.name == name)


def held_at(container, theta):
    """Volume the beaker can hold when tipped by theta toward its spout."""
    a = (container.spec.get('spout') or {}).get('azimuth_rad', 0.)
    return container.retained(np.array([-math.sin(theta) * math.cos(a), -math.sin(theta) * math.sin(a), math.cos(theta)]))[0]


def tilt_for(container, volume, lo=0., hi=math.pi * .75):
    """Smallest tilt toward the spout at which the beaker holds no more than `volume`."""
    for _ in range(40):
        mid = (lo + hi) / 2
        if held_at(container, mid) > volume: lo = mid
        else: hi = mid
    return hi


def alignment(sim):
    """Where the liquid would leave the beaker, relative to the receiver mouth. Returns (ok, reason, details)."""
    c = _container(sim, 'beaker'); r = _container(sim, 'receiver')
    pb, Rb, _ = frame(sim, 'beaker'); pr, Rr, _ = frame(sim, 'receiver')
    lip = c.retained(Rb.T @ np.array([0., 0., 1.]))[1]
    point = pb + Rb @ lip
    local = Rr.T @ (point - (pr + Rr @ np.array([0., 0., r.z1])))
    radial = float(math.hypot(local[0], local[1])); height = float(local[2])
    azimuth = math.atan2(lip[1], lip[0]) - (c.spec.get('spout') or {}).get('azimuth_rad', 0.)
    azimuth = abs((azimuth + math.pi) % math.tau - math.pi)
    reason = None
    if radial > r.R - ALIGN_MARGIN_M: reason = 'pour_point_outside_receiver_mouth'
    elif height < 0.: reason = 'spout_below_receiver_rim'
    elif height > ALIGN_HEIGHT_M: reason = 'spout_too_high_above_receiver'
    elif azimuth > ALIGN_SPOUT_RAD: reason = 'not_pouring_through_spout'
    elif tilt_of(Rr) > math.radians(10): reason = 'receiver_not_upright'
    return reason is None, reason, dict(pour_point_offset_m=radial, pour_point_height_m=height, spout_azimuth_error_deg=math.degrees(azimuth))


# ------------------------------------------------------------------ reset
def reset(task, rng):
    import mujoco as mj
    s = task.sim
    q = s.m.joint('beaker_free').qposadr[0]
    start = s.d.qpos[q:q + 3].copy()
    offset = rng.uniform(-.006, .006, 2)
    yaw = float(rng.uniform(-.14, .14)) if task.name == 'beaker.pour' else float(rng.uniform(-math.pi, math.pi))
    s.d.qpos[q:q + 2] = start[:2] + offset
    s.d.qpos[q + 3:q + 7] = axis_angle([0, 0, 1], yaw)
    # Seeded fill and receiver position (drawn after the pose, so earlier seeds keep their beaker pose).
    fill = float(rng.uniform(*FILL_RANGE_M3))
    qr = s.m.joint('receiver_free').qposadr[0]
    s.d.qpos[qr:qr + 2] += rng.uniform(-RECEIVER_SHIFT_M, RECEIVER_SHIFT_M, 2)
    _container(s, 'beaker').volume = fill; s.liquid.apply_mass()
    mj.mj_forward(s.m, s.d)
    s.home_fixture()
    deck = float(s.meta['deck_height_m'])
    c = _container(s, 'beaker')
    task._bk = dict(phase='approach', label='Manual control', deck=deck, start_xy=s.d.qpos[q:q + 2].copy(), initial_volume=fill,
                    empty_tilt=tilt_for(c, 0.), onset_tilt=tilt_for(c, fill),
                    grip_height=float(s.site('beaker_grip')[2] - deck), lifted=False, released_at=None,
                    peak_bench_N=0., set_down_factor=0., landing_speed=0., press_s=0., press_max_s=0.,
                    touching=True, vz=0., peak_receiver_N=0., theta=0., phase_t=0.,
                    history=[(0., fill)], rate=0., peak_rate=0., flowing=False, misaligned=None, align={}, max_tilt=0.,
                    sloshed=0., peak_accel=0., peak_surface_tilt=0.,
                    full_tilt_aligned=False)
    s.monitors = [lambda: _monitor_set_down(task), lambda: _monitor_pour(task)]


def _monitor_pour(task):
    """Every physics step: outflow rate (moving average) and where the liquid leaves while it flows."""
    s = task.sim; k = task._bk; now = float(s.d.time); v = _container(s, 'beaker').volume
    h = k['history']; flowing = v < h[-1][1] - 1e-12
    h.append((now, v))
    while h[0][0] < now - RATE_WINDOW_S:
        h.pop(0)
    k['rate'] = (h[0][1] - v) / RATE_WINDOW_S
    k['peak_rate'] = max(k['peak_rate'], k['rate'])
    k['flowing'] = flowing
    _, R, _ = frame(s, 'beaker'); tilt = tilt_of(R); k['max_tilt'] = max(k['max_tilt'], tilt)
    c = _container(s, 'beaker')
    k['peak_accel'] = max(k['peak_accel'], float(np.linalg.norm(c.accel)))
    k['peak_surface_tilt'] = max(k['peak_surface_tilt'], c.surface_tilt)
    sloshing = s.liquid.sloshed > k['sloshed']; k['sloshed'] = s.liquid.sloshed   # left because of the motion, not the tilt
    if flowing or tilt >= k['empty_tilt']:
        ok, reason, detail = alignment(s)
        if flowing and not ok and not sloshing and k['misaligned'] is None:
            k['misaligned'] = reason; k['align'] = detail
        if ok and tilt >= k['empty_tilt']:
            k['full_tilt_aligned'] = True


def _monitor_set_down(task):
    """Every physics step after lift-off: bench load, landing speed after release, pressing while held."""
    k = task._bk
    if not k['lifted']:
        return
    s = task.sim; m, d = s.m, s.d
    beaker = m.body('beaker').id; bench = m.body('base').id; force = np.zeros(6); total = 0.
    for i in range(d.ncon):
        c = d.contact[i]; b1 = m.geom_bodyid[c.geom1]; b2 = m.geom_bodyid[c.geom2]
        if {b1, b2} == {beaker, bench}:
            import mujoco as mj
            mj.mj_contactForce(m, d, i, force); total += force[0]
    weight = m.body_subtreemass[beaker] * -m.opt.gravity[2]
    k['peak_bench_N'] = max(k['peak_bench_N'], total)
    k['set_down_factor'] = max(k['set_down_factor'], total / weight)
    touching = total > 0.
    if touching and not k['touching'] and not s.gripped:
        k['landing_speed'] = max(k['landing_speed'], -k['vz'])     # speed on the step before contact
    k['touching'] = touching
    k['vz'] = float(d.qvel[m.joint('beaker_free').dofadr[0] + 2])
    k['press_s'] = k['press_s'] + m.opt.timestep if s.gripped and total > PRESS_LIMIT * weight else 0.
    k['press_max_s'] = max(k['press_max_s'], k['press_s'])


# ------------------------------------------------------------------ metrics
def metrics(task, result, contacts):
    s = task.sim; n = task.name; k = task._bk
    pos, R, b = frame(s, 'beaker')
    rpos, rR, _ = frame(s, 'receiver')
    tilt = tilt_of(R)
    liquid = s.liquid.state()
    bench = [c['normal_N'] for c in contacts if 'beaker__' in c['a'] + c['b'] and 'base__' in c['a'] + c['b']]
    glass = [c['normal_N'] for c in contacts if 'beaker__' in c['a'] + c['b'] and 'receiver__' in c['a'] + c['b']]
    if s.gripped:
        task.event('beaker_gripped')
        if pos[2] - k['deck'] > .01:
            task.event('beaker_lifted'); k['lifted'] = True
    k['peak_receiver_N'] = max(k['peak_receiver_N'], max(glass, default=0.))
    if k['lifted'] and not s.gripped and k['released_at'] is None:
        k['released_at'] = float(s.d.time); task.event('beaker_released')
    vel = s.d.qvel[s.m.joint('beaker_free').dofadr[0]:][:6]
    fixture_clear = s.d.mocap_pos[0][2] - s.site('beaker_grip')[2] > .03
    resting = (k['released_at'] is not None and not s.gripped and tilt < UPRIGHT_TOLERANCE_RAD and bool(bench)
               and np.linalg.norm(vel[:3]) < .002 and np.linalg.norm(vel[3:]) < .05)
    if resting:
        task.event('beaker_resting')
    if resting and fixture_clear:
        task.event('fixture_retracted')
    received = liquid['volumes_m3']['receiver']
    initial = k['initial_volume']; remaining = liquid['volumes_m3']['beaker']
    aligned, why, detail = alignment(s)
    if n == 'beaker.pour':
        if s.gripped and aligned and not liquid['transferred_m3'] and not liquid['spilled_m3']:
            task.event('beakers_aligned')
        if liquid['transferred_m3']:
            task.event('pour_started')
        if k['full_tilt_aligned']:
            task.event('beaker_fully_tilted')
        if received >= POUR_FRACTION * initial and remaining <= EMPTY_LIMIT_M3:
            task.event('pour_complete')
    if n == 'beaker.place':
        target = s.site('place_target'); err = float(np.linalg.norm(pos[:2] - target[:2]))
        success = resting and fixture_clear and err < PLACE_TOLERANCE_M
    else:
        err = float(np.linalg.norm(pos[:2] - k['start_xy']))
        success = (resting and fixture_clear and err < RETURN_TOLERANCE_M
                   and all(e in task.visited for e in ('beakers_aligned', 'beaker_fully_tilted', 'pour_complete')))
    result.update(success=success, phase=k['label'], error_m=err, beaker_tilt_deg=math.degrees(tilt), gripped=bool(s.gripped),
                  initial_volume_mL=initial * 1e6, beaker_volume_mL=remaining * 1e6, receiver_volume_mL=received * 1e6,
                  spilled_mL=liquid['spilled_m3'] * 1e6, sloshed_mL=liquid['sloshed_m3'] * 1e6,
                  liquid_accel_m_s2=liquid['acceleration_m_s2']['beaker'], peak_liquid_accel_m_s2=k['peak_accel'],
                  surface_tilt_deg=math.degrees(liquid['surface_tilt_rad']['beaker']), peak_surface_tilt_deg=math.degrees(k['peak_surface_tilt']),
                  spill_tilt_deg=math.degrees(tilt_for(_container(s, 'beaker'), remaining)) if remaining > 1e-9 else None, peak_set_down_N=k['peak_bench_N'], set_down_load_factor=k['set_down_factor'], landing_speed_m_s=k['landing_speed'],
                  peak_beaker_receiver_N=k['peak_receiver_N'], fixture_clear=bool(fixture_clear),
                  pour_rate_mL_s=k['rate'] * 1e6, peak_pour_rate_mL_s=k['peak_rate'] * 1e6, max_tilt_deg=math.degrees(k['max_tilt']),
                  beakers_aligned=bool(aligned), alignment_reason=why, **detail)
    if n == 'beaker.pour' and k['misaligned']:
        result.update(failure='beakers_not_aligned', misalignment=k['misaligned'], misalignment_detail=k['align'])
    elif liquid['spilled_m3'] > SPILL_LIMIT_M3[n]:
        result['failure'] = 'liquid_spilled'
    elif n == 'beaker.pour' and k['peak_rate'] > POUR_RATE_LIMIT_M3_S:
        result['failure'] = 'poured_too_fast'
    elif k['peak_receiver_N'] > RECEIVER_CONTACT_LIMIT_N:
        result['failure'] = 'beaker_struck_receiver'
    elif k['landing_speed'] > LANDING_SPEED_LIMIT_M_S:
        result['failure'] = 'hard_set_down'
    elif k['press_max_s'] > PRESS_LIMIT_S:
        result['failure'] = 'pressed_into_bench'
    elif tilt > math.radians(25) and not s.gripped:
        result['failure'] = 'beaker_tipped'
    elif tilt_of(rR) > math.radians(10):
        result['failure'] = 'receiver_tipped'


# ------------------------------------------------------------------ baseline
def _clearance_height(theta, receiver_rim_z):
    """Spout height that keeps the spout-side wall above the receiver rim at tilt theta."""
    lift = .095 * math.cos(theta) + .005 if theta < math.radians(1) else min(.095 * math.cos(theta) + .005, .035 / math.tan(theta))
    return receiver_rim_z + .015 + max(0., lift)


def baseline(task):
    s = task.sim; k = task._bk; n = task.name; dt = s.m.opt.timestep * 20
    fix = s.d.mocap_pos[0].copy()
    grip = s.site('beaker_grip')
    pos, R, _ = frame(s, 'beaker')
    k['phase_t'] += dt
    def go(phase):
        k['phase'] = phase; k['phase_t'] = 0.; k['label'] = PHASES[phase]
    if k['label'] == 'Manual control':
        k['label'] = PHASES[k['phase']]
    def reached(target, tol=.0005):
        return np.linalg.norm(fix - target) < tol
    phase = k['phase']
    receiver_rim = s.site('receiver_mouth')
    carry_z = k['deck'] + k['grip_height'] + (.04 if n == 'beaker.place' else receiver_rim[2] - k['deck'] + .025)
    if phase == 'approach':
        if reached(grip): go('grip')
        return dict(tool_position=grip.tolist())
    if phase == 'grip':
        if s.gripped: go('lift')
        return dict(grip=True)
    if phase == 'lift':
        target = np.array([fix[0], fix[1], carry_z])
        if reached(target): go('carry' if n == 'beaker.place' else 'align')
        return dict(tool_position=target.tolist())
    if phase == 'carry':
        goal = s.site('place_target') if n == 'beaker.place' else np.array([*k['start_xy'], 0.])
        target = np.array([goal[0], goal[1], carry_z])
        if reached(target): go('lower')
        return dict(tool_position=target.tolist())
    if phase == 'lower':
        # Stop RELEASE_GAP_M above the deck using the measured beaker pose, then release.
        target = fix + np.array([0., 0., k['deck'] + RELEASE_GAP_M - pos[2]])
        v = s.d.qvel[s.m.joint('beaker_free').dofadr[0]:][:3]
        if abs(pos[2] - (k['deck'] + RELEASE_GAP_M)) < .0001 and np.linalg.norm(v) < .001: go('release')
        return dict(tool_position=target.tolist())
    if phase == 'release':
        if k['phase_t'] > .3: go('retract')
        return dict(grip=False)
    if phase == 'retract':
        return dict(tool_position=(grip + [0., 0., .08]).tolist()) if k['phase_t'] <= dt else {}
    # ---- pour-only phases
    d = receiver_rim[:2] - pos[:2]; d = d / np.linalg.norm(d)
    if phase == 'align':
        # Yaw the spout (+x of the beaker) toward the receiver and stand off beside it.
        spout_dir = R[:2, 0] / np.linalg.norm(R[:2, 0])
        yaw = math.atan2(spout_dir[0] * d[1] - spout_dir[1] * d[0], float(spout_dir @ d))
        k.setdefault('q_base', axis_angle([0, 0, 1], yaw))
        k.setdefault('pour_dir', d.copy())
        axis_xy = receiver_rim[:2] - k['pour_dir'] * (POUR_OFFSET_M + .0407)
        target = np.array([axis_xy[0], axis_xy[1], carry_z])
        if reached(target) and k['phase_t'] > 1.: go('tilt')
        return dict(tool_position=target.tolist(), tool_quaternion=k['q_base'].tolist())
    if phase in ('tilt', 'hold', 'untilt'):
        d = k['pour_dir']
        if phase == 'tilt':
            # Fast up to just short of the pouring angle, then follow a schedule of the volume the tipped beaker
            # can still hold, so the liquid leaves at BASELINE_POUR_RATE_M3_S. Finish fully tilted.
            c = _container(s, 'beaker'); onset = k['onset_tilt'] - math.radians(2.)
            if k['theta'] < onset:
                k['theta'] = min(onset, k['theta'] + .5 * dt); k['schedule'] = c.volume
            else:
                k['schedule'] = max(0., k['schedule'] - BASELINE_POUR_RATE_M3_S * dt)
                wanted = tilt_for(c, k['schedule'], lo=k['theta']) if k['schedule'] > 0. else MAX_TILT_RAD
                k['theta'] = min(MAX_TILT_RAD, max(k['theta'], min(wanted, k['theta'] + .25 * dt)))
            if k['theta'] >= MAX_TILT_RAD and (s.liquid.volume('beaker') < .2e-6 or k['phase_t'] > 40): go('hold')
        elif phase == 'hold':
            if k['phase_t'] > .8: go('untilt')
        else:
            k['theta'] = max(0., k['theta'] - .5 * dt)
            if k['theta'] == 0. and tilt_of(R) < math.radians(.5): go('carry_back')
        theta = tilt_of(R)
        spout = s.site('beaker_spout')
        goal = np.array([*(receiver_rim[:2] - d * POUR_OFFSET_M), _clearance_height(theta, receiver_rim[2])])
        quat = qmul(axis_angle([-d[1], d[0], 0.], k['theta']), k['q_base'])
        return dict(tool_position=(fix + goal - spout).tolist(), tool_quaternion=quat.tolist())
    if phase == 'carry_back':
        target = np.array([k['start_xy'][0], k['start_xy'][1], carry_z])
        if reached(target): go('lower')
        return dict(tool_position=target.tolist())
    raise RuntimeError('Unknown beaker baseline phase ' + phase)
