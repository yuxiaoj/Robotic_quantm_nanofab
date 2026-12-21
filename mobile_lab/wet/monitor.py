"""Wet-bench measurements and process endpoint checks."""
import math
from itertools import product

import numpy as np

from .dippers import CHIP, SLOT, SLOTS, WAFER, NAMES
from .fluids import DENSITY, DEV, DI, USED, Fluid, withdraw
from .scene import DECK, HOOD_X, RACK_X
from .spray import Nozzle
from .vessels import STOCK_ML, CHEMICALS


class Monitor:
    samples = ['sample']

    def __init__(self, m, d, task, seed):
        self.m, self.d = m, d
        self.wafer = task == 'fab.etch_rinse'
        self.fluid = Fluid(m,d,task)
        self.sample = d.body('sample')
        self.surface = m.geom('sample_surface').id
        self.r = self.sample.xmat.reshape(3,3)
        self.size = m.geom_size[self.surface]
        self.area = math.pi*self.size[0]**2 if self.wafer else 4*self.size[0]*self.size[1]
        self.volume = self.area*2*self.size[1 if self.wafer else 2]
        self.film_ml = .30 if self.wafer else .03
        self.corners = np.array(list(product((-1,1),repeat=3)))*self.size
        self.holders = [d.body(k) for k in ([WAFER] if self.wafer else [CHIP,SLOT])]
        self.water, self.gas = Nozzle(m,d,'water'), Nozzle(m,d,'gas')
        self.failure = None
        self.milestones = []
        self.beakers, self.dippers, self.chemicals = {}, {}, {}
        self.tools = {}
        self.rack = {name:d.body(name).xpos for name in NAMES}
        self.previous = self.holder = None
        self.best = self.elapsed = self.dose = self.partial = 0.
        self.bath_time = self.bath_support = self.longest_bath = 0.
        self.rinse = self.dry = self.unsupported = self.peak_jet = 0.
        self.developer_fraction = self.contact_gap = 0.
        self.treated = self.rinsed = self.dried = False
        self.success = False

    def mark(self, event):
        if event not in self.milestones:
            self.milestones.append(event)

    def selections(self):
        """Record lift or removal from the rack without exposing object IDs to the actor."""
        if self.d.joint('wet/sash').qpos[0] > .15:
            self.mark('cabinet_opened')
        for i,v in enumerate(self.fluid.bottles):
            if v.p[2]>DECK+.015 or abs(v.p[0]-HOOD_X)>.54:
                self.chemicals[v.name] = CHEMICALS[i]
                if i == DEV:
                    self.mark('developer_selected')
            if i == DEV and not v.blocked:
                self.mark('cap_removed')
        for v in self.fluid.cups:
            if v.p[2]>DECK+.015 or abs(v.p[0]-RACK_X)>.65:
                self.beakers[v.name] = v.spec.nominal_ml
                self.mark('beaker_selected')
            if v.ml[DEV]>1.:
                self.mark('developer_poured')
        for name,p in self.rack.items():
            if p[2]>DECK+.095 or abs(p[0]-RACK_X)>.65:
                self.dippers[name] = NAMES[name]
                self.mark('dipper_selected')

    def fits(self, seat):
        rotation = seat.xmat.reshape(3,3)
        pos = (self.sample.xpos-seat.xpos) @ rotation
        normal = self.r[:,2] @ rotation
        if seat.name == SLOT:
            return (abs(normal[1]) > .995 and .0061 < pos[2] < .0075 and
                    any(abs(pos[0]-x)<.0005 and abs(pos[1]-y)<.00025 for x,y in SLOTS))
        if abs(normal[2]) < .99:
            return False
        if self.wafer:
            return math.hypot(*pos[:2]) < .0036 and .0070 < pos[2] < .0080
        corners = pos+self.corners@self.r.T@rotation
        return (.0017 < corners[:,2].min() and corners[:,2].max() < .0072 and
                np.max(np.linalg.norm(corners[:,:2],axis=1)) < .0168)

    def seating(self, dt):
        """Fit and physical support. Permit a brief contact gap during motion."""
        d = self.d
        for seat in self.holders:
            if np.max(abs(seat.xpos-self.sample.xpos)) > .024 or not self.fits(seat):
                continue
            rows,sides = np.nonzero(d.contact.geom == self.surface)
            others = d.contact.geom[rows,1-sides]
            if np.any((self.m.geom_bodyid[others] == seat.id) & (d.contact.dist[rows] <= 0)):
                self.contact_gap = 0.
                return seat.name
            self.contact_gap += dt
            if self.holder == seat.name and self.contact_gap <= .03:
                return self.holder
        return None

    def extent(self, direction):
        """Half-thickness of the rotated substrate along a world-space axis."""
        axis = direction @ self.r
        if self.wafer:
            return self.size[0]*math.hypot(*axis[:2])+self.size[1]*abs(axis[2])
        return abs(axis) @ self.size

    def bath(self):
        """Find the occupied well and the fraction below its free surface."""
        for cup in self.fluid.cups:
            spec = cup.spec
            rel = self.sample.xpos-cup.p
            if abs(rel[0]) > spec.height or cup.rot[2,2] < .85 or cup.ml.sum() < .01:
                continue
            local = rel @ cup.rot
            if not spec.floor-1e-5 <= local[2] < spec.height:
                continue
            if self.wafer:
                radius = math.hypot(*local[:2])+self.size[0]
            else:
                xy = (local+self.corners@self.r.T@cup.rot)[:,:2]
                radius = np.linalg.norm(xy,axis=1).max()
            if radius > spec.radius:
                continue
            up = cup.rot@cup.up
            half = self.extent(up)
            depth = spec.level(cup.ml.sum())*cup.up[2]-rel@up
            immersed = min(1., max(0., .5+.5*depth/half))
            if immersed > 0:
                return cup, immersed
        return None, 0.

    def immersion(self, dt, cup, immersed, eligible):
        bath = None
        supported = rinsing = False
        if cup is not None:
            total = cup.ml.sum()
            di = cup.ml[DI:].sum()/total >= .999
            dev = cup.ml[DEV]/total >= .9999
            self.dry = 0.
            self.dried = False
            density = cup.ml @ DENSITY / total
            buoyancy = -density*self.volume*immersed*self.m.opt.gravity
            self.fluid.force(self.sample.id, buoyancy, self.sample.xpos)
            self.fluid.force(cup.id, -buoyancy, self.sample.xpos)
            self.fluid.coat(cup,self.film_ml*immersed,dt,not self.wafer)
            if (self.wafer and not di) or (not self.wafer and not di and not dev):
                self.failure = self.failure or 'off_spec_bath'
            if not self.wafer and dev:
                self.developer_fraction = cup.ml[DEV]/cup.ml.sum()
                if not eligible:
                    self.failure = self.failure or 'development_before_exposure'
                if immersed < 1:
                    self.partial += dt
                else:
                    self.dose += dt
                    if self.dose > 65.+1e-7:
                        self.failure = self.failure or 'overdeveloped'
            seated = bool(self.holder)
            at_bench = abs(cup.p[0]) < 1.21 and -.47 < cup.p[1] < .46 and cup.p[2] > .86
            correct_liquid = di if self.wafer else dev
            if immersed == 1 and correct_liquid and eligible:
                bath = cup.name
            if immersed == 1 and seated and at_bench and eligible:
                supported = correct_liquid
                rinsing = di
                stage = 'rinse' if di else 'develop'
                self.tools[stage] = dict(beaker_ml=cup.spec.nominal_ml,dipper=NAMES[self.holder])
        self.time_bath(dt, bath, supported)
        if rinsing and (self.wafer or self.treated):
            self.rinse += dt
        if self.treated and self.rinse and self.fluid.film[:DI].sum() <= .00010:
            self.rinsed = True
            self.mark('rinsed')

    def time_bath(self, dt, bath, supported):
        """Finish on bath exit. A support gap breaks only the seated interval."""
        if self.previous != bath:
            if self.previous is not None:
                self.treated = self.bath_support >= 55.-1e-7 and self.bath_time <= 65.+1e-7
                if self.treated:
                    self.mark('water_immersion' if self.wafer else 'developed')
            self.previous = bath
            self.elapsed = self.bath_support = self.bath_time = 0.
            if bath is not None:
                self.treated = self.rinsed = False
                self.rinse = 0.
        if bath is None:
            return
        self.bath_time += dt
        self.longest_bath = max(self.longest_bath, self.bath_time)
        self.elapsed = self.elapsed + dt if supported else 0.
        self.bath_support = max(self.bath_support, self.elapsed)
        self.best = max(self.best, self.elapsed)
        if supported:
            self.mark('immersed')

    def nitrogen(self, dt, exposure):
        f = self.fluid
        if not exposure or f.film.sum() <= 0:
            return
        if self.holder != (WAFER if self.wafer else SLOT):
            self.unsupported += dt
            self.failure = self.failure or 'unrestrained_nitrogen_drying'
        else:
            self.tools['dry'] = dict(dipper=NAMES[self.holder])
        if not self.rinsed or f.film[:DI].sum() > .00010:
            self.failure = self.failure or 'drying_before_rinse'
        f.mist += withdraw(f.film, f.film.sum()*(-math.expm1(-dt*exposure/.60)))
        self.dry += dt
        if f.film.sum() <= self.film_ml/150 and not self.failure:
            self.dried = True
            self.mark('nitrogen_dried')

    def cleanup(self):
        f = self.fluid
        if self.wafer:
            return True
        if f.spill.sum() >= .25:
            self.failure = self.failure or 'spill_limit'
            return False
        collected = (f.waste[DEV] > 0 and f.waste[USED] > 0 and
                     STOCK_ML-f.bottles[0].ml[DEV]-f.waste[DEV] < .002 and
                     f.used_ml-f.waste[USED]-f.mist[USED] < .25)
        if collected:
            self.mark('waste_collected')
        parked = self.d.joint('wet/sash').qpos[0] < .008 and all(
            v.capped and abs(v.p[0]-HOOD_X)<.54 and -.32<v.p[1]<.29 and
            abs(v.p[2]-DECK)<.01 and v.rot[2,2]>.98 for v in f.bottles)
        clean = (not f.flight and f.drain[:DI].sum()<.002 and
                 all(c.ml.sum()<.30 for c in f.cups))
        return bool(collected and parked and clean)

    def update(self, dt=.01, eligible=True):
        if dt <= 0:
            return
        f = self.fluid
        f.begin(dt)
        self.water.water(f,dt)
        f.transport(dt)
        self.selections()
        self.holder = self.seating(dt)
        if self.holder:
            self.mark('dipper_loaded')
        cup, immersed = self.bath()
        self.immersion(dt,cup,immersed,eligible)
        exposure, force = self.gas.gas(f,self.sample,self.area)
        self.peak_jet = max(self.peak_jet,force)
        if not immersed:
            self.nitrogen(dt,exposure)
        f.bead(self.sample,self.size[0],self.size[1 if self.wafer else 2],
               not immersed and f.film.sum() > self.film_ml/150)
        f.finish()
        clean = self.cleanup()
        self.success = bool(self.treated and self.rinsed and self.dried and clean and not self.failure)

    def score(self):
        f = self.fluid
        return dict(success=self.success, failure=self.failure, milestones=self.milestones.copy(),
                    selected=dict(beakers_ml=list(self.beakers.values()),dippers=list(self.dippers.values()),
                                  stock=list(self.chemicals.values())),tools=self.tools.copy(),
                    immersion_s=round(self.best,3), full_bath_s=round(self.longest_bath,3),
                    developer_s=round(self.dose,3), partial_s=round(self.partial,3),
                    developer_fraction=round(float(self.developer_fraction),6),
                    rinse_s=round(self.rinse,3), nitrogen_s=round(self.dry,3),
                    unsecured_jet_s=round(self.unsupported,3), peak_jet_N=round(self.peak_jet,5),
                    film_ul=round(float(f.film.sum())*1000,5), di_ml=round(float(f.water_ml),3),
                    waste_ml=round(float(f.waste.sum()),3), spill_ml=round(float(f.spill.sum()),3),
                    balance_error_ml=round(f.balance_error(),9))

    def display(self):
        return {}

    def frame(self):
        return self.fluid.frame()
