"""Measure opposing tip loads and support contact independently of commands."""
import math
import mujoco as mj
import numpy as np

from . import SMALL, THICKNESS, WAFER, layout
from .tools import TOOLS
from ..faults import FaultMonitor


class Monitor(FaultMonitor):
    samples = ["chip", "wafer"]

    def __init__(self, m, d, task, seed):
        super().__init__()
        self.m, self.d = m, d
        slots, self.stations = layout(seed)
        self.kinds = [kind for kind, _, _ in slots.values()]
        self.roots = [m.body(name).id for name in slots]
        self.sample_geoms = [m.geom(key+"/sample").id for key in self.samples]
        root = m.body_rootid[m.geom_bodyid]
        tool_indices = {body: i for i, body in enumerate(self.roots)}
        self.tool = np.array([tool_indices.get(i,-1) for i in root])
        names = [m.geom(g).name or "" for g in range(m.ngeom)]
        self.jaws = np.array([0 if "/tip_L" in n else 1 if "/tip_R" in n else -1 for n in names])
        self.seat = np.array(["/seat" in n for n in names])
        self.loads = np.zeros((2,len(slots),2))
        self.support = np.zeros(2)
        self.touching = np.zeros(2,dtype=bool)
        self.holds = np.zeros(2)
        self.returns = np.zeros(2)
        self.peak_height = np.zeros(2)
        self.peak_grip = np.zeros(2)
        self.milestones = []
        self.readings = {}
        self.wrench = np.zeros(6)
        self.update(0.)

    def record(self, key):
        if key not in self.milestones:
            self.milestones.append(key)

    def acknowledge(self):
        for i, key in enumerate(self.samples):
            if key+"_fell_off_bench" in self.pending_faults:
                self.holds[i] = self.returns[i] = 0.
                self.readings[key].update(picked_with=None, hold_s=0.)
                self.milestones[:] = [event for event in self.milestones
                                      if not event.startswith(key+"_")]
        super().acknowledge()

    def _contacts(self):
        self.loads.fill(0.)
        self.support.fill(0.)
        self.touching.fill(False)
        geoms = self.d.contact.geom
        for sample, part in enumerate(self.sample_geoms):
            indices, sides = np.nonzero(geoms == part)
            for idx, side in zip(indices, sides):
                other = geoms[idx,1-side]
                index = self.tool[other]
                mj.mj_contactForce(self.m,self.d,idx,self.wrench)
                load = max(self.wrench[0],0.)
                if index >= 0:
                    self.touching[sample] |= load > 1e-6
                    jaw = self.jaws[other]
                    if jaw >= 0:
                        self.loads[sample,index,jaw] += load
                elif self.seat[other] and self.m.geom_bodyid[other] == self.m.body(self.samples[sample]+"/support").id:
                    self.support[sample] += load

    def update(self,dt):
        self._contacts()
        for i,key in enumerate(self.samples):
            body = self.d.body(key)
            home = self.stations[key]
            s = body.xmat[6:9]
            angle = math.degrees(math.acos(min(1.,max(-1.,s[2]))))
            edge = WAFER*math.hypot(*s[:2])/2 if key=="wafer" else SMALL*sum(abs(s[:2]))/2
            clearance = body.xpos[2] - home[2] - edge + THICKNESS[key]/2*(1-abs(s[2]))
            self.peak_height[i] = max(self.peak_height[i],clearance)
            self.check_drop(key+"_fell_off_bench", body.xpos[2], .88, .90)

            weaker = self.loads[i].min(axis=1)
            winner = int(weaker.argmax())
            grip = float(weaker[winner])
            self.peak_grip[i] = max(self.peak_grip[i],grip)
            held = grip >= .00005
            if held:
                self.record(key+"_gripped")
            lifted = held and clearance >= .010 and angle <= 15
            self.holds[i] = self.holds[i]+dt if lifted else 0.
            reading = self.readings.setdefault(key, {"picked_with": None})
            if self.holds[i] >= .20:
                self.record(key+"_lifted")
                kind = self.kinds[winner]
                reading["picked_with"] = "PELCO 6WF" if kind=="paddle" else TOOLS[kind].model
            rest = self.support[i] > 0 and not self.touching[i] and angle <= 15
            if rest and key+"_lifted" in self.milestones:
                self.returns[i] += dt
                if self.returns[i] >= .10:
                    self.record(key+"_released")
            else:
                self.returns[i] = 0.
            reading.update(clearance_mm=round(1000*clearance,3),
                           peak_clearance_mm=round(1000*self.peak_height[i],3),
                           tilt_deg=round(angle,3), grip_N=round(grip,6),
                           peak_grip_N=round(self.peak_grip[i],6),
                           support_N=round(self.support[i],6), hold_s=round(self.holds[i],3))

    def score(self):
        return dict(success=bool(np.all(self.returns >= .10) and not self.failure),
                    failure=self.failure,milestones=self.milestones.copy(),
                    **{k:v.copy() for k,v in self.readings.items()})

    def display(self):
        return {}
