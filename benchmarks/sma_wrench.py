"""The 5/16 in break-over torque wrench on an SMA coupling nut: state, per-step bookkeeping and bench-fixture motions.

Shared by 013_dilution_fridge (fridge.sma_connect) and 015_sma_panel (sma.connect). The wrench itself is
tools/rf_parts.torque_wrench: a handle, and a head with an open 5/16 in jaw that turns on the handle about the nut
axis and is held on its stop by a spring preloaded to the set torque (0.45 N m). Below that torque head and handle
turn as one; above it the handle swings on while the torque hardly rises; at the end of the swing it is solid again.

Each instrument's asset.json describes how the wrench is used there (sma.wrench_use):
  out            unit vector along the nut axis, pointing away from the jack (toward whoever looks at the nut)
  ref            the handle direction that counts as 'straight' (toward the free side); swing angles are measured
                 from it, clockwise as seen from the `out` side, which is the tightening direction
  limit_rad      how far the handle may swing either way before it meets a neighbouring connector
  start_rad      where a stroke starts (negative: on the side the handle swings away from)
  seat_fraction  where along the nut the jaw goes, as a fraction of the nut's length from its front face
  retreat_m      (optional) the wrench comes to the nut, and leaves it, by way of a point this far out along `out`
                 (in front of a panel), so that it turns into and out of its working attitude clear of the panel
"""
import math

import numpy as np

from wafer_tasks import frame, mat_of, _hand, _at

ON_RADIAL_M = .0012             # jaw centre this close to the nut axis, at the height of the nut: the wrench is on the nut
CLEAR_M = .015                  # jaw centre at least this far from the nut: the wrench has been taken off
RELEASED_RAD = math.radians(3.) # the break joint has opened this far: the wrench has given way
DROP_SPEED_M_S = .30            # a released wrench moving faster than this was dropped
DROP_TRAVEL_M = .005


def _q(sim, joint):
    return float(sim.d.qpos[sim.m.joint(joint).qposadr[0]])


def state(sim):
    """Wrench relative to the coupling nut: is its jaw on the nut, how far has its break joint opened, how far away is it."""
    o = sim.meta['sma']; w = o['wrench']; pn, Rn = frame(sim, o['nut']); jaw = sim.site(w['wrench'] + '_jaw'); Rh = frame(sim, w['head'])[1]
    ax = Rn[:, 1]; rel = jaw - pn; along = float(-(rel @ ax)); radial = float(np.linalg.norm(rel + along * ax))        # the nut body lies behind its front face (toward -y of the nut)
    tilt = math.acos(float(np.clip(abs(Rh[:, 2] @ ax), -1., 1.)))
    on = bool(radial < ON_RADIAL_M and 0. < along < o['nut_length_m'] + w['head_thickness_m'] / 2 and tilt < math.radians(8.))
    return dict(on=on, radial=radial, along=along, tilt=tilt, opened=_q(sim, w['break_joint']), distance=float(np.linalg.norm(rel + ax * o['nut_length_m'] / 2)))


def start(k, sim):
    """Keys of the per-episode record k that watch() keeps up to date."""
    w = sim.meta['sma']['wrench']; m = sim.m; wid = m.body(w['wrench']).id
    k.update(wrench_bodies={wid, m.body(w['head']).id}, wrench_id=wid, wrench_rest=sim.d.xpos[wid].copy(), wrench_lifted=False, wrench_released=None, wrench_was_held=False,
             wrench_drop_speed=0., wrench_on=False, wrench_was_on=False, wrench_left_on=False, wrench_opened=0., peak_wrench_opened=0., wrench_gave_way=False, wrench_torque_reached=False)


def watch(k, sim, holding, torque_N_m, torque_min_N_m):
    """Every physics step. holding: the grip target in the hand (or None); torque_N_m: tightening torque on the seat now."""
    o = sim.meta['sma']; w = o['wrench']; m, d = sim.m, sim.d; st = state(sim)
    k['wrench_on'] = st['on']; k['wrench_opened'] = st['opened']
    if st['on']:
        k['wrench_was_on'] = True; k['peak_wrench_opened'] = max(k['peak_wrench_opened'], st['opened'])
        if st['opened'] > RELEASED_RAD: k['wrench_gave_way'] = True
        if torque_N_m >= torque_min_N_m: k['wrench_torque_reached'] = True
    pos = d.xpos[k['wrench_id']]; held = holding == w['grip']
    if held and np.linalg.norm(pos - k['wrench_rest']) > .02: k['wrench_lifted'] = True
    if k['wrench_was_held'] and not held and k['wrench_lifted']: k['wrench_released'] = float(d.time); k['wrench_released_at'] = pos.copy(); k['wrench_left_on'] = bool(st['on'])
    if held and k['wrench_released'] is not None: k['wrench_released'] = None; k['wrench_drop_speed'] = 0.; k['wrench_left_on'] = False
    k['wrench_was_held'] = held
    if k['wrench_released'] is not None and not held and np.linalg.norm(pos - k['wrench_released_at']) > DROP_TRAVEL_M:
        v = d.qvel[m.joint(w['free_joint']).dofadr[0]:][:3]; k['wrench_drop_speed'] = max(k['wrench_drop_speed'], float(np.linalg.norm(v)))
    return st


def still(sim):
    w = sim.meta['sma']['wrench']; v = sim.d.qvel[sim.m.joint(w['free_joint']).dofadr[0]:][:6]
    return bool(np.linalg.norm(v[:3]) < .005 and np.linalg.norm(v[3:]) < .1)


def report(k, sim, st):
    w = sim.meta['sma']['wrench']
    return dict(wrench_on_nut=bool(st['on']), wrench_jaw_off_axis_mm=st['radial'] * 1000, wrench_opened_deg=math.degrees(st['opened']), peak_wrench_opened_deg=math.degrees(k['peak_wrench_opened']),
                wrench_gave_way=bool(k['wrench_gave_way']), wrench_set_torque_N_m=w['set_torque_N_m'], wrench_clear=bool(st['distance'] > CLEAR_M), wrench_release_speed_m_s=k['wrench_drop_speed'])


# ---------------------------------------------------------------------------------------------- bench-fixture motions
DEFAULTS = dict(direction=1., rad_s=.30, stop_N_m=None, force_N_m=None, drop=False, put_back=True, leave_on=False)


def baseline(k, sim, go, dt, torque_N_m, **opts):
    """Phases 'w_reach' ... 'w_release': from its place onto the nut, clockwise until it gives way, off, and back.
    opts (see DEFAULTS): direction -1 turns anticlockwise; stop_N_m stops at that torque instead of at the release;
    force_N_m keeps turning through the end of the swing to that torque; drop lets go in the air; put_back False keeps
    the wrench in the hand, clear of the nut; leave_on lets go with the wrench still on the nut."""
    s = sim; o = s.meta['sma']; wr = o['wrench']; use = o['wrench_use']; phase = k['phase']; K = o['give_N_per_m']
    c = dict(DEFAULTS); c.update(opts)
    out = np.array(use['out'], float); ref = np.array(use['ref'], float); up = np.array([0., 0., 1.]); grip_at = wr['grip_at_m']; retreat = use.get('retreat_m', 0.)
    if phase == 'w_reach':
        target = s.site(wr['grip']); here = s.d.mocap_pos[0]
        if np.linalg.norm(here - target) < .0004: go('w_grab')
        return dict(tool_position=target.tolist())
    pg, Rg = frame(s, wr['grip'])
    if phase == 'w_grab':
        if s.gripped:
            k['rel_p'] = Rg.T @ (s.d.mocap_pos[0] - pg); k['rel_R'] = Rg.T @ mat_of(s.d.mocap_quat[0]); k['w_rest'] = (pg.copy(), Rg.copy()); go('w_lift')
        return dict(grip=True)
    if phase == 'w_release':
        if k['phase_t'] > .3: go('w_retract')
        return dict(grip=False)
    if phase == 'w_retract':
        return dict(tool_position=(s.site(wr['grip']) + up * .08).tolist()) if k['phase_t'] <= dt else {}
    p0, R0 = k['w_rest']
    pn, Rn = frame(s, o['nut']); centre = pn - Rn[:, 1] * o['nut_length_m'] * use['seat_fraction']      # point on the nut axis where the jaw goes

    def swing(u):
        """Angle of the handle (it points along -u) from `ref`, clockwise as seen from the `out` side."""
        h = -u; return math.atan2(float(np.cross(ref, h) @ -out), float(ref @ h))

    def turn(u, angle):
        """u turned clockwise (seen from `out`) by angle."""
        a = -angle; return u * math.cos(a) + np.cross(out, u) * math.sin(a) + out * (out @ u) * (1 - math.cos(a))

    def wpose(u, back_m, off_m=0.):
        """Hand command that puts the jaw centre back_m short of the nut axis (and off_m out along the axis), with the jaw pointing along u (unit vector across the nut axis)."""
        R = np.column_stack([np.cross(u, out), u, out])
        return _hand(k, centre - u * (back_m + grip_at) + out * off_m, R)

    def pick():
        """The jaw goes on along a corner of the nut. Of the six, take the one nearest the starting angle of a stroke."""
        cs = [Rn @ np.array([math.cos(i * math.pi / 3), 0., math.sin(i * math.pi / 3)]) for i in range(6)]
        cs = [v - out * (out @ v) for v in cs]; cs = [v / np.linalg.norm(v) for v in cs]
        want = c['direction'] * use['start_rad']
        return min(cs, key=lambda v: abs((swing(v) - want + math.pi) % math.tau - math.pi))

    if phase == 'w_lift':
        act = _hand(k, p0 + up * .04, R0)
        if _at(s, act, .001, .02): k['u'] = pick(); k['turned'] = 0.; k['w_high'] = False; k['w_over'] = False; k['w_staged'] = False; go('w_carry')
        return act
    u0 = k['u']; u = turn(u0, k['turned'])
    if phase == 'w_carry':                                    # at its place up to the height it will work at, then across to 40 mm short of the nut
        if c['drop'] and k['phase_t'] > 1.5:
            go('done'); return dict(grip=False)
        act = wpose(u0, .040)
        if not k['w_high']:
            rise = _hand(k, np.array([p0[0], p0[1], max(act['tool_position'][2] - (R0 @ k['rel_p'])[2], p0[2] + .04)]), R0)
            if _at(s, rise, .001, .02): k['w_high'] = True
            return rise
        if retreat and not k['w_staged']:
            stage = wpose(u0, .040, retreat)
            if _at(s, stage, .001, .02): k['w_staged'] = True
            return stage
        if _at(s, act, .001, .02) and k['phase_t'] > .3: k['back'] = .040; go('w_on')
        return act
    if phase == 'w_on':                                       # slide the jaw onto the nut
        k['back'] = max(0., k['back'] - .03 * dt)
        if k['back'] <= 0. and k['phase_t'] > .5: go('w_turn')
        return wpose(u0, k['back'])
    st = state(s)
    if phase == 'w_turn':
        k['turned'] += c['direction'] * c['rad_s'] * dt; u = turn(u0, k['turned'])
        if c['force_N_m'] is not None: stop = torque_N_m >= c['force_N_m']
        elif c['stop_N_m'] is not None: stop = torque_N_m >= c['stop_N_m']
        else: stop = st['opened'] > math.radians(6.)
        if stop: k['w_done'] = True; go('w_unload')
        elif c['direction'] * swing(u) > use['limit_rad'] or k['phase_t'] > 12.: k['w_done'] = c['direction'] < 0 or k['phase_t'] > 12.; go('w_unload')      # out of swing: take another bite
        return wpose(u, 0.)
    if phase == 'w_unload':                                   # turn back until the joint has closed and the jaw is free on the nut
        if (st['opened'] > math.radians(.3) or k['phase_t'] < .25) and k['phase_t'] < 4.: k['turned'] -= c['direction'] * .4 * dt; u = turn(u0, k['turned'])
        elif c['leave_on'] and k.get('w_done'): go('w_release')
        else: k['back'] = 0.; go('w_off')
        return wpose(u, 0.)
    if phase == 'w_off':
        k['back'] = min(.040, k['back'] + .03 * dt)
        if k['back'] >= .040 and k['phase_t'] > .3:
            if k.get('w_done'): go('w_away' if retreat else 'w_return' if c['put_back'] else 'done')
            else: k['u_next'] = pick(); go('w_again')
        return wpose(u, k['back'])
    if phase == 'w_away':                                     # straight out from the panel before turning the wrench back to how it lies
        act = wpose(u, .040, retreat)
        if _at(s, act, .001, .02): go('w_return' if c['put_back'] else 'done')
        return act
    if phase == 'w_again':                                    # swing back round the nut, 40 mm clear of it, to where the next stroke starts
        left = (swing(k['u_next']) - swing(u) + math.pi) % math.tau - math.pi
        step = max(-1.2 * dt, min(1.2 * dt, left)); k['turned'] += step; u = turn(u0, k['turned'])
        act = wpose(u, .040)
        if abs(left) < 2e-3 and _at(s, act, .001, .02):
            k['u'] = k['u_next']; k['turned'] = 0.; k['back'] = .040; go('w_on')
        return act
    if phase == 'w_return':                                   # back over its place at the height it is at, then down
        if not k['w_over']:
            if 'w_z' not in k or k['phase_t'] <= dt: k['w_z'] = float(s.d.mocap_pos[0][2])
            act = _hand(k, np.array([p0[0], p0[1], k['w_z'] - (R0 @ k['rel_p'])[2]]), R0)
            if _at(s, act, .001, .02): k['w_over'] = True
            return act
        act = _hand(k, p0 + up * .04, R0)
        if _at(s, act, .001, .02): go('w_set_down')
        return act
    if phase == 'w_set_down':
        act = _hand(k, p0 + up * .0006, R0)
        v = s.d.qvel[s.m.joint(wr['free_joint']).dofadr[0]:][:3]
        if _at(s, act, .0004, .01) and np.linalg.norm(v) < .003 and k['phase_t'] > .3: go('w_release')
        return act
    raise RuntimeError('Unknown wrench phase ' + phase)
