"""Quasi-static liquid in rigid open containers (beakers).

This is not a fluid simulation. The liquid in each container is a volume whose
free surface is assumed flat and normal to the apparent gravity at every update:
gravity minus SLOSH_GAIN times the container's acceleration, the acceleration
being smoothed over the period of the first slosh mode (see Container.slosh_tau).
A container at rest or moving steadily therefore has a level surface. Whatever lies
above the lowest point of the rim leaves through that point, up to a fixed
maximum outflow rate. The outflow falls straight down. If a container's mouth
is under the pour point, the liquid is added to that container; otherwise it
counts as spilled. The liquid mass is added to each container's MuJoCo body
as an upright cylinder.

The acceleration term is an estimate of spilling by fast handling, not slosh
dynamics: a steady acceleration a tilts a real surface by atan(a/g), and a
sudden one makes it overshoot to at most twice that (undamped first mode), so
the acceleration is counted SLOSH_GAIN = 2 times. Waves, ringing after the
motion stops, and rotation-driven slosh are not modelled.

Not modelled: slosh waves, surface tension, wetting and drips, stream
trajectory and splashing, and the liquid's centre-of-mass shift when tilted.
The maximum flow rate is an estimate.

Each container has a geometry-free child body '<container>_liquid' that carries
the liquid mass. Only that body's inertial values change at runtime: changing a
colliding body's centre of mass at runtime would invalidate MuJoCo's precomputed
collision bounding volumes.

Pure math/numpy so that Blender's Python can import liquid_inertial().
"""
import math

import numpy as np


MIN_MASS_KG = 1e-6   # an empty container keeps a negligible liquid body mass
GRAVITY = 9.81
SLOSH_GAIN = 2.      # surface tilt counted per unit of acceleration, relative to the steady value atan(a/g)
MIN_APPARENT_G = .2 * GRAVITY   # floor on the vertical apparent gravity (container accelerating downward)


def apparent_up(accel):
    """Unit normal of the free surface (world frame) for a smoothed container acceleration."""
    up = np.array([SLOSH_GAIN * accel[0], SLOSH_GAIN * accel[1], max(GRAVITY + SLOSH_GAIN * accel[2], MIN_APPARENT_G)])
    return up / np.linalg.norm(up)


def liquid_inertial(volume_m3, inner_radius_m, inner_bottom_z_m, density):
    """Mass, centre of mass and diagonal inertia of an upright liquid cylinder (container frame)."""
    volume = max(float(volume_m3), 0.)
    h = max(volume / (math.pi * inner_radius_m ** 2), 1e-6)
    m = max(density * volume, MIN_MASS_KG)
    ixx = m * (3 * inner_radius_m ** 2 + h ** 2) / 12
    izz = m * inner_radius_m ** 2 / 2
    return m, [0., 0., inner_bottom_z_m + h / 2], [ixx, ixx, izz]


class Container:
    """Geometry of one open cylindrical container, in its body frame (metres)."""

    def __init__(self, spec, rings=24, sectors=64, rim_samples=360):
        self.spec = spec
        self.name = spec['body']
        self.R = float(spec['inner_radius_m'])
        self.z0 = float(spec['inner_bottom_z_m'])
        self.z1 = float(spec['rim_z_m'])
        self.H = self.z1 - self.z0
        # Equal-area columns over the inner cross-section.
        edges = np.sqrt(np.linspace(0., 1., rings + 1)) * self.R
        radius = np.sqrt((edges[:-1] ** 2 + edges[1:] ** 2) / 2)
        angle = (np.arange(sectors) + .5) * 2 * math.pi / sectors
        rr, aa = np.meshgrid(radius, angle)
        self.columns = np.stack([(rr * np.cos(aa)).ravel(), (rr * np.sin(aa)).ravel()], 1)
        self.area = math.pi * self.R ** 2 / self.columns.shape[0]
        # Inner lip of the rim, lowered and extended at the spout.
        spout = spec.get('spout') or {}
        a = np.arange(rim_samples) * 2 * math.pi / rim_samples
        w = np.maximum(np.cos(a - spout.get('azimuth_rad', 0.)), 0.) ** spout.get('width_exponent', 60) if spout else 0. * a
        rim_r = self.R + spout.get('extra_radius_m', 0.) * w
        rim_z = self.z1 - spout.get('drop_m', 0.) * w
        self.rim = np.stack([rim_r * np.cos(a), rim_r * np.sin(a), rim_z], 1)
        self.capacity_m3 = self.retained(np.array([0., 0., 1.]))[0]
        # Smoothing time of the acceleration: 1/omega of the first lateral slosh mode of a deep
        # upright cylinder, omega^2 = 1.841 g / R (43 ms, period 0.27 s, for the 250 mL beaker).
        self.slosh_tau = math.sqrt(self.R / (1.841 * GRAVITY))

    def retained(self, up):
        """Volume held below the lowest rim point for gravity-up vector `up` (body frame)."""
        heights = self.rim @ up
        i = int(np.argmin(heights))
        c = float(heights[i])
        s = self.columns @ up[:2]
        uz = float(up[2])
        if uz > 1e-9:
            length = np.clip((c - s) / uz - self.z0, 0., self.H)
        elif uz < -1e-9:
            length = np.clip(self.z1 - (c - s) / uz, 0., self.H)
        else:
            length = np.where(s <= c, self.H, 0.)
        return float(length.sum() * self.area), self.rim[i]


class Liquid:
    """Liquid state for every container listed in an asset's metadata['liquid']."""

    def __init__(self, sim, spec):
        self.sim = sim
        self.spec = spec
        self.density = float(spec['density_kg_m3'])
        self.max_flow = float(spec['max_flow_m3_s'])
        self.margin = float(spec.get('stream_margin_m', .002))
        self.interval = float(spec.get('update_interval_s', .005))
        self.containers = [Container(c) for c in spec['containers']]
        for c in self.containers:
            c.body = sim.m.body(c.name).id
            c.liquid_body = sim.m.body(c.name + '_liquid').id
        self.reset()

    def reset(self):
        for c in self.containers:
            c.volume = float(c.spec.get('initial_volume_m3', 0.))
            c.track = []; c.accel = np.zeros(3); c.surface_tilt = 0.
        self.spilled = 0.
        self.sloshed = 0.
        self.transferred = {}
        self._elapsed = 0.
        self.apply_mass()

    def apply_mass(self):
        m = self.sim.m
        for c in self.containers:
            mass, com, inertia = liquid_inertial(c.volume, c.R, c.z0, self.density)
            m.body_mass[c.liquid_body] = mass
            m.body_ipos[c.liquid_body] = com
            m.body_inertia[c.liquid_body] = inertia
        # MuJoCo derives constraint-solver scaling (invweight0) from the masses at
        # load time; recompute it so contacts behave as declared for the new mass.
        # A scratch MjData keeps the running simulation state untouched.
        import mujoco
        if not hasattr(self, '_scratch'):
            self._scratch = mujoco.MjData(m)
        mujoco.mj_setConst(m, self._scratch)

    def _frame(self, c):
        d = self.sim.d
        return d.xpos[c.body].copy(), d.xmat[c.body].reshape(3, 3).copy()

    def _destination(self, source, point):
        for other in self.containers:
            if other is source:
                continue
            p, R = self._frame(other)
            if R[2, 2] < .7:
                continue
            local = R.T @ (point - (p + R @ np.array([0., 0., other.z1])))
            if local[2] > 0 and math.hypot(local[0], local[1]) < other.R - self.margin:
                return other
        return None

    def pour_point(self, name):
        """World position of the lowest rim point of container `name`."""
        c = next(c for c in self.containers if c.name == name)
        p, R = self._frame(c)
        return p + R @ c.retained(R.T @ np.array([0., 0., 1.]))[1]

    def _surface(self, c, p, R, dt):
        """Free-surface normal in the container frame, from gravity and the smoothed acceleration of the liquid centre."""
        h = min(max(c.volume, 0.) / (math.pi * c.R ** 2), c.H)
        c.track.append(p + R @ np.array([0., 0., c.z0 + h / 2]))
        if len(c.track) > 3:
            c.track.pop(0)
        raw = (c.track[2] - 2 * c.track[1] + c.track[0]) / dt ** 2 if len(c.track) == 3 else np.zeros(3)
        c.accel = c.accel + (raw - c.accel) * (1. - math.exp(-dt / c.slosh_tau))
        up = R.T @ apparent_up(c.accel)
        c.surface_tilt = math.acos(float(np.clip(up[2], -1., 1.)))
        return up

    def update(self, dt):
        self._elapsed += dt
        if self._elapsed < self.interval - 1e-12:
            return
        dt, self._elapsed = self._elapsed, 0.
        changed = False
        for c in self.containers:
            p, R = self._frame(c)
            up = self._surface(c, p, R, dt)
            if c.volume <= 1e-12:
                continue
            held, lip = c.retained(up)
            excess = c.volume - held
            if excess <= 1e-12:
                continue
            flow = min(excess, self.max_flow * dt)
            if c.retained(R.T @ np.array([0., 0., 1.]))[0] >= c.volume - 1e-12:
                self.sloshed += flow      # a level surface would have kept it in: it left because of the motion
            c.volume -= flow
            changed = True
            target = self._destination(c, p + R @ lip)
            if target is None:
                self.spilled += flow
            else:
                target.volume += flow
                key = c.name + '->' + target.name
                self.transferred[key] = self.transferred.get(key, 0.) + flow
        if changed:
            self.apply_mass()

    def volume(self, name):
        return next(c.volume for c in self.containers if c.name == name)

    def state(self):
        return dict(model='quasi-static flat surface normal to gravity minus %g x smoothed container acceleration' % SLOSH_GAIN,
                    volumes_m3={c.name: c.volume for c in self.containers},
                    spilled_m3=self.spilled, sloshed_m3=self.sloshed, transferred_m3=dict(self.transferred),
                    acceleration_m_s2={c.name: float(np.linalg.norm(c.accel)) for c in self.containers},
                    surface_tilt_rad={c.name: c.surface_tilt for c in self.containers})
