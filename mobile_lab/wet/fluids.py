"""Conservative parcel model for stock, DI, drag-out, drains and waste."""
import math
from dataclasses import dataclass

import mujoco as mj
import numpy as np

from benchmarks.liquid import Container, liquid_inertial, apparent_up
from .scene import DROP_COUNT, station
from .vessels import BOTTLE, BOTTLES, CUPS, NECK_RADIUS, STOCK_ML


# The last two entries distinguish unused water from rinse water for disposal.
DEV, IPA, ACETONE, DI, USED = range(5)
DENSITY = np.array([1010., 786., 791., 998., 998.])  # kg/m^3
UP = np.array([0., 0., 1.])
COLLISION = np.array([1, 1, 0, 1, 0, 0], dtype=np.uint8)
BEAD_OFFSETS = np.array([[.51,.14],[-.48,.61],[-.36,-.22],[.24,-.73]])


def withdraw(ml, amount):
    """Remove a proportional aliquot from a well-mixed vessel, in mL."""
    result = ml * min(1., max(0., amount) / max(1e-12, ml.sum()))
    ml -= result
    return result


@dataclass
class Parcel:
    source: int
    start: np.ndarray
    velocity: np.ndarray
    ml: np.ndarray
    radius: float


class Vessel:
    def __init__(self, m, d, name, spec):
        self.name, self.spec = name, spec
        self.stock = name in BOTTLES
        self.id = m.body(name).id
        self.p = d.xpos[self.id]
        self.rot = d.xmat[self.id].reshape(3, 3)
        self.payload = m.body(name+'/liquid').id
        self.fill = m.geom('wet/fluid/'+name[4:]).id
        self.velocity = d.joint(name+'/pose').qvel
        self.previous = self.velocity[:3].copy()
        self.acceleration = np.zeros(3)
        self.up = UP.copy()
        self.ml = np.zeros(len(DENSITY))
        self.blocked = self.capped = self.stock
        self.last_mass = -1.
        if self.stock:
            self.ml[BOTTLES[name]] = STOCK_ML
            # Disc quadrature through a cylindrical barrel, tapered shoulder and neck.
            self.dz = (spec.height-spec.floor)/128
            self.z = spec.floor+self.dz*(np.arange(128)+.5)
            self.r = np.interp(self.z, [.083,.102], [spec.radius,NECK_RADIUS])
        else:
            self.shape = Container(dict(body=name, inner_radius_m=spec.radius,
                inner_bottom_z_m=spec.floor, rim_z_m=spec.height,
                spout=dict(drop_m=.001, extra_radius_m=spec.spout, width_exponent=48)))

    def stopper(self, positions, axes):
        local = (positions-self.p) @ self.rot
        close = np.linalg.norm(local[:, :2], axis=1) < .013
        clearance = local[:, 2] - self.spec.height
        self.blocked = bool(np.any(close & (clearance < .026) & (clearance > -.005)))
        self.capped = bool(np.any((np.linalg.norm(local[:, :2], axis=1) < .0015) &
                                  (abs(clearance) < .003) & (axes @ self.rot[:, 2] > .98)))

    def retained(self):
        if not self.stock:
            return self.shape.retained(self.up)
        slope = max(1e-10, math.hypot(*self.up[:2]))
        lip = np.r_[-NECK_RADIUS*self.up[:2]/slope, self.spec.height]
        # Inverted bottles can trap a small pool behind the shoulder.
        saddle = self.spec.height if self.up[2] >= 0 else .102
        below = (self.z < saddle)
        u = np.clip(((saddle-self.z)*self.up[2]/slope - NECK_RADIUS)/self.r, -1., 1.)
        area = (np.arccos(-u) + u*np.sqrt(1.-u*u))*self.r**2
        return float(area[below].sum()*self.dz), lip

    def pour(self, dt):
        ml = self.ml.sum()
        speed = self.velocity[:3]
        if self.blocked or ml < 1e-9:
            self.previous[:] = speed
            self.acceleration[:] = 0.
            return
        tau = math.sqrt(self.spec.radius/(1.841*9.81))
        a = (speed-self.previous)/dt
        self.acceleration += (a-self.acceleration)*(-math.expm1(-dt/tau))
        self.previous[:] = speed
        self.up = self.rot.T @ apparent_up(self.acceleration)
        if self.up[2] > .999 and ml < self.spec.nominal_ml:
            return
        retained, lip = self.retained()
        flow = min(ml-retained*1e6, (32. if self.stock else 105.)*dt)
        if flow <= 1e-8:
            return
        motion = speed + self.rot @ np.cross(self.velocity[3:], lip)
        return Parcel(self.id, self.p+self.rot@lip, motion, withdraw(self.ml, flow), .002)

    def sync(self, m):
        volume = self.ml.sum()
        half = min(self.spec.height-self.spec.floor, volume*1e-6/self.spec.area)/2
        m.geom_size[self.fill, 1] = max(.00001, half)
        m.geom_pos[self.fill, 2] = self.spec.floor+half
        m.geom_rgba[self.fill, 3] = .38 if volume > .001 else 0.
        grams = self.ml @ DENSITY * .001
        # Recompute the solver constants after 1 g of change or when emptied.
        if abs(grams-self.last_mass) < 1. and (volume or self.last_mass == 0.):
            return False
        self.last_mass = grams
        density = 1000*grams/max(1e-12, volume)
        mass, center, inertia = liquid_inertial(volume*1e-6, self.spec.radius, self.spec.floor, density)
        m.body_mass[self.payload] = mass
        m.body_ipos[self.payload] = center
        m.body_inertia[self.payload] = inertia
        return True


class Fluid:
    def __init__(self, m, d, task):
        self.m, self.d = m, d
        self.cups = [Vessel(m,d,name,spec) for name,spec in CUPS.items()]
        self.bottles = [Vessel(m,d,name,BOTTLE) for name in BOTTLES]
        self.caps = [m.body(name+'/cap').id for name in BOTTLES]
        self.vessels = self.cups+self.bottles
        draw = [m.geom(f'wet/fluid/drop{i}').id for i in range(DROP_COUNT)]
        self.drops, self.beads = draw[:-len(BEAD_OFFSETS)], draw[-len(BEAD_OFFSETS):]
        self.m.geom_rgba[draw,3] = 0.
        self.levels = [v.fill for v in self.vessels]
        self.scratch = mj.MjData(m)
        for v in self.vessels:
            v.sync(m)
        mj.mj_setConst(m, self.scratch)
        self.funnels = [.864] if station(task)=='sink_1' else [-.323,.323]
        self.rinse = d.site('wet/rinse_center').xpos
        self.base = m.body('wet/base').id
        self.waste, self.spill, self.drain, self.film, self.mist = np.zeros((5,len(DENSITY)))
        self.flight = []
        self.water_ml = self.used_ml = 0.
        self.loads = {}
        self.hit = np.empty(1, dtype=np.int32)

    def ray(self, start, direction, source):
        distance = mj.mj_ray(self.m,self.d,start,direction,COLLISION,1,source,self.hit)
        body = int(self.m.geom_bodyid[self.hit[0]]) if distance >= 0 else -1
        return distance, body

    def force(self, body, force, position):
        if body <= 0:
            return
        if body not in self.loads:
            self.loads[body] = np.zeros(6)
        wrench = self.loads[body]
        wrench[:3] += force
        wrench[3:] += np.cross(position-self.d.xipos[body],force)

    def begin(self, dt):
        for body, wrench in self.loads.items():
            self.d.xfrc_applied[body] -= wrench
        self.loads.clear()
        cap_pos = self.d.xpos[self.caps]
        cap_axes = self.d.xmat[self.caps,2::3]
        for v in self.bottles:
            v.stopper(cap_pos,cap_axes)
        for v in self.vessels:
            drop = v.pour(dt)
            if drop is not None:
                self.flight.append(drop)

    def water(self, body, start, velocity, ml, radius):
        parts = np.zeros(len(DENSITY))
        parts[DI] = ml
        self.water_ml += ml
        self.flight.append(Parcel(body,start.copy(),velocity,parts,radius))

    def enter(self, drop, end, hit):
        """Intercept a swept segment at an open vessel's liquid or interior."""
        for v in self.cups:
            if drop.source == v.id or v.rot[2,2] < .7 or abs(end[0]-v.p[0]) > v.spec.height:
                continue
            a = (drop.start-v.p) @ v.rot
            b = (end-v.p) @ v.rot
            radius = v.spec.radius
            if b[2] > v.spec.height or a[2] < v.spec.floor-1e-6 or b[2] >= a[2]:
                continue
            if a[2] >= v.spec.height:
                cross = a+(b-a)*((a[2]-v.spec.height)/(a[2]-b[2]))
                clearance = drop.radius*np.linalg.norm(b-a)/(a[2]-b[2])
                if math.hypot(*cross[:2])+clearance >= radius:
                    continue
            elif math.hypot(*a[:2]) >= radius:
                continue
            level = v.spec.level(v.ml.sum())
            top, bottom = a@v.up, b@v.up
            if top >= level*v.up[2] >= bottom and top > bottom:
                t = (top-level*v.up[2])/(top-bottom)
                point = a+t*(b-a)
                if math.hypot(*point[:2]) < radius:
                    return v, v.p+v.rot@point, v.id
            if hit >= 0 and b[2] >= v.spec.floor-1e-6 and math.hypot(*b[:2]) <= 1.025*radius:
                return v, end, hit
        return None, end, hit

    def sweep(self, drop, dt):
        start = drop.start
        delta = (drop.velocity+.5*dt*self.m.opt.gravity)*dt
        drop.velocity += dt*self.m.opt.gravity
        length = float(np.linalg.norm(delta))
        if length < 1e-10:
            return True
        gap, hit = self.ray(start,delta/length,drop.source)
        if gap < 0 or gap > length:
            hit = -1
        else:
            delta *= gap/length
        cup, end, hit = self.enter(drop,start+delta,hit)
        if start[2] >= 1.074 > end[2]:
            # The hinged covers occlude the ray when shut.
            cross = start+(end-start)*((start[2]-1.074)/(start[2]-end[2]))
            if any(math.hypot(cross[0]-x,cross[1]-.05)+drop.radius < .097 for x in self.funnels):
                self.waste += drop.ml
                return False
        if hit < 0 and end[2] >= 0:
            drop.start = end
            return True
        impulse = 1e-6*(drop.ml@DENSITY)*drop.velocity
        self.force(hit, impulse/dt, end)
        if cup is not None:
            cup.ml += drop.ml
        elif (hit == self.base and abs(end[0]-self.rinse[0]) < .166 and
              abs(end[1]-self.rinse[1]) < .192 and end[2] < self.rinse[2]-.015):
            self.drain += drop.ml
        else:
            self.spill += drop.ml
        return False

    def transport(self, dt):
        if self.flight:
            self.flight = [drop for drop in self.flight if self.sweep(drop,dt)]
            self.m.geom_rgba[self.drops,3] = 0.
            for gid,drop in zip(self.drops,self.flight):
                self.m.geom_pos[gid] = self.d.geom_xpos[gid] = drop.start
                self.m.geom_size[gid,0] = drop.radius
                self.m.geom_rgba[gid,3] = .65

    def coat(self, cup, capacity, dt, used):
        # Film continuously exchanges material with the bath.
        cup.ml += withdraw(self.film,self.film.sum()*(-math.expm1(-dt/.65)))
        if used:
            self.used_ml += cup.ml[DI]
            cup.ml[USED] += cup.ml[DI]
            cup.ml[DI] = 0.
        self.film += withdraw(cup.ml,capacity-self.film.sum())

    def bead(self, sample, span, thickness, visible):
        self.m.geom_rgba[self.beads,3] = .63 if visible else 0.
        if visible:
            rotation = sample.xmat.reshape(3,3)
            center = sample.xpos+thickness*rotation[:,2]
            points = center+(span*BEAD_OFFSETS)@rotation[:,:2].T
            self.m.geom_pos[self.beads] = self.d.geom_xpos[self.beads] = points
            radius = .00040*(self.film.sum()/.03)**(1/3)
            self.m.geom_size[self.beads,0] = radius*np.array([1.,.72,.86,.63])

    def finish(self):
        for body, wrench in self.loads.items():
            self.d.xfrc_applied[body] += wrench
        changed = False
        for v in self.vessels:
            changed |= v.sync(self.m)
        if changed:
            mj.mj_setConst(self.m,self.scratch)

    def balance_error(self):
        total = self.waste+self.spill+self.drain+self.film+self.mist
        for v in self.vessels:
            total += v.ml
        for drop in self.flight:
            total += drop.ml
        expected = [STOCK_ML]*3+[self.water_ml-self.used_ml,self.used_ml]
        return float(np.max(abs(total-expected)))

    def frame(self):
        m = self.m
        return {m.geom(i).name: np.r_[m.geom_pos[i],m.geom_size[i],m.geom_rgba[i]].round(7).tolist()
                for i in self.levels+self.drops+self.beads if m.geom_rgba[i,3] > 0.}
