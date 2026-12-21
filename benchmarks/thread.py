"""Threads that a loose nut can be started on and taken off again (asset.json 'threads').

A thread that is always engaged (a screw in its hole) needs none of this: it is a hinge and a slide tied together
by the pitch. A coupling nut that is brought to a threaded jack is different, because it starts free. Each such
jack carries a "follower": a body that turns on a hinge and travels on a slide along the jack axis, the two tied
together by the thread pitch in the model. The follower stands at the first thread. Its front ring is contact
geometry: a nut pushed against it without turning simply stops there.

This file decides when the nut has caught the thread and when it has come off:

  catch    the nut's front is at the first thread (within capture_axial_m and capture_radial_m), the nut is within
           max_tilt_rad of the jack axis, and it has been turned in the tightening direction by start_turn_rad while
           there. From then on the nut is welded to the follower, so it can only move along the helix: turning it
           advances it by the pitch, and it cannot be pulled off. Seating and the torque that then builds up are
           contact in the model, as for a screw.
  crossed  the same, but with the nut tilted between max_tilt_rad and cross_tilt_rad: a crooked start. Nothing is
           welded; the event is reported and the task decides what it means.
  release  the nut has been turned back to the first thread (follower angle below release_rad): the weld is opened.

No force is applied by this file. It only switches the weld between the nut and one follower.

Revision 3 (2026-12-03). Two additions, both optional in the spec:
  thread start   a single-start thread catches only where the start of the nut's thread meets the start of the jack's.
                 With 'start_phase_rad' on a follower, the catch happens when the nut, turned in the tightening
                 direction at the first thread, passes that angle: between nothing and one full turn after it is put
                 on. Without it the older rule applies (catch after start_turn_rad of turning).
  body hold      a coupling nut turns on a plug body. Once the nut has caught, the body's pin is in the jack, and once it
                 is seated the body's nose is clamped on the jack: both resist turning of the body in the jack. With
                 'body_hold_N_m': [engaged, seated] and a 'hold_tendon' on each follower (a fixed tendon whose length is
                 the body's angle in the jack) that friction torque is switched on; it is zero while the nut is free.
  several sets   asset.json 'threads' may be a list of specs, one per loose threaded part (each with a 'name'), e.g.
                 a screw and a coupling nut in the same instrument. Use make(); a single spec still gives one Threads.
"""
import math

import numpy as np
import mujoco as mj


class Threads:
    def __init__(self, sim, spec):
        self.sim = sim; self.spec = spec; m = sim.m
        self.nut = m.body(spec['nut']).id
        self.followers = []
        for f in spec['followers']:
            j = m.joint(f['joint'])
            self.followers.append(dict(name=f['name'], body=m.body(f['body']).id, weld=m.equality(f['weld']).id, qadr=int(j.qposadr[0]),
                                       phase=f.get('start_phase_rad'), hold=m.tendon(f['hold_tendon']).id if f.get('hold_tendon') else None))
        self.name = spec.get('name', spec['nut'])
        self.cap_axial = float(spec['capture_axial_m']); self.cap_radial = float(spec['capture_radial_m'])
        self.max_tilt = float(spec['max_tilt_rad']); self.cross_tilt = float(spec['cross_tilt_rad'])
        self.start_turn = float(spec['start_turn_rad']); self.release = float(spec['release_rad'])
        self.hold = spec.get('body_hold_N_m'); self.seat_angle = float(spec.get('seat_angle_rad', 0.))
        self.gap = float(spec.get('weld_gap_m', 2e-5))     # the caught nut is held this far off the follower's front ring, so the two do not grind
        self.reset()

    def reset(self):
        self.engaged = None; self.crossed = None; self.turned = 0.; self.at = None; self.last_twist = None; self.tilt = 0.
        for f in self.followers:
            self.sim.d.eq_active[f['weld']] = 0
            if f['hold'] is not None: self.sim.m.tendon_frictionloss[f['hold']] = 0.

    def relative(self, f):
        """Nut relative to a follower: axial and radial offset of the nut's front (m), tilt (rad), twist about the axis (rad)."""
        d = self.sim.d; Rf = d.xmat[f['body']].reshape(3, 3); Rn = d.xmat[self.nut].reshape(3, 3)
        rel = Rf.T @ (d.xpos[self.nut] - d.xpos[f['body']]); R = Rf.T @ Rn
        return float(rel[1]), float(math.hypot(rel[0], rel[2])), math.acos(float(np.clip(R[1, 1], -1., 1.))), math.atan2(R[0, 2], R[0, 0])

    def update(self):
        """Call before every physics step."""
        d = self.sim.d; m = self.sim.m
        if self.engaged is not None:
            f = self.engaged
            if float(d.qpos[f['qadr']]) < self.release:
                d.eq_active[f['weld']] = 0; self.engaged = None; self.at = None; self.turned = 0.; self.last_twist = None
                if f['hold'] is not None: m.tendon_frictionloss[f['hold']] = 0.
            elif f['hold'] is not None and self.hold:
                m.tendon_frictionloss[f['hold']] = self.hold[1] if float(d.qpos[f['qadr']]) >= self.seat_angle - .02 else self.hold[0]
            return
        near = None
        for f in self.followers:
            axial, radial, tilt, twist = self.relative(f)
            if abs(axial) <= self.cap_axial and radial <= self.cap_radial and tilt <= self.cross_tilt:
                near = (f, tilt, twist); break
        if near is None:
            self.at = None; self.turned = 0.; self.last_twist = None; return
        f, tilt, twist = near; self.tilt = tilt
        if self.at is not f: self.at = f; self.turned = 0.; self.last_twist = twist
        step = (twist - self.last_twist + math.pi) % math.tau - math.pi; before = self.last_twist; self.last_twist = twist
        self.turned = max(0., self.turned + step)           # turning back cancels turning forward
        if f['phase'] is None:
            if self.turned < self.start_turn: return
        else:
            # The thread starts meet where the nut's angle passes the follower's start angle, going forward.
            gap = (f['phase'] - before) % math.tau          # how far forward of the previous angle the start lies
            if not (0. < step and gap <= step and self.turned >= self.start_turn): return
            twist = before + gap                            # weld at the start angle itself, not at wherever this step ended
        if tilt > self.max_tilt:
            self.crossed = f['name']; self.turned = 0.; return
        # Caught: weld the nut to the follower, coaxial, at its present angle about the axis.
        i = f['weld']; q = np.array([math.cos(twist / 2), 0., math.sin(twist / 2), 0.])
        m.eq_data[i, :3] = 0; m.eq_data[i, 3:6] = [0., -self.gap, 0.]; m.eq_data[i, 6:10] = q; m.eq_data[i, 10] = 1
        d.eq_active[i] = 1; self.engaged = f; self.turned = 0.

    def state(self):
        f = self.engaged
        return dict(engaged=f['name'] if f else None, at_thread_start=self.at['name'] if self.at else None, crossed=self.crossed,
                    turns=float(self.sim.d.qpos[f['qadr']]) / math.tau if f else 0., start_tilt_deg=math.degrees(self.tilt))


class ThreadSets:
    """Several independent Threads (one per loose threaded part). sets[name] gives one of them."""
    def __init__(self, sim, specs):
        self.sets = {}
        for spec in specs:
            t = Threads(sim, spec); self.sets[t.name] = t

    def reset(self):
        for t in self.sets.values(): t.reset()

    def update(self):
        for t in self.sets.values(): t.update()

    def state(self):
        return {n: t.state() for n, t in self.sets.items()}


def make(sim, spec):
    return ThreadSets(sim, spec) if isinstance(spec, list) else Threads(sim, spec)
