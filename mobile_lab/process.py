"""Goal and sequence grading for the two mobile cleanrooms."""
import math
import numpy as np
from .stations import stations, CHIP, WAFER
from .devices import Aligner, Coater, Plates, Xetch
from .faults import FaultMonitor
from .services import services
from . import wet

DEVELOP = ("Develop the chip in undiluted aqueous developer for 60 ± 5 s at MSINK1. "
           "Use a suitable beaker and dipper from the rack. Finish rinsed in a DI bath, nitrogen-dried "
           "in a retaining dipper and back in its closed box. Collect used liquid in waste. "
           "Leave stock capped, cabinet closed and bench clean. Spilling 0.25 mL or more disqualifies the run.")
GOALS = {
    "fab.write_develop": "Complete the loaded exposure job on the MLA150 for this resist-coated chip. "
                         "After exposure, " + DEVELOP[0].lower()+DEVELOP[1:],
    "fab.develop": "The boxed chip has already been exposed. " + DEVELOP,
    "fab.coat_bake": "Spin coat the boxed chip with 25 ± 2 µL of photoresist at 3000 rpm for 30 s, "
                     "then soft bake it on a hotplate for at least 60 s at 90 ± 2 °C. "
                     "Return the chip to its closed box.",
    "fab.bake_etch": "Bake the wafer from the transfer station for at least 60 s at 90 ± 2 °C, "
                     "then complete one XETCH etch cycle. Return the wafer to its original carrier.",
    "fab.etch_rinse": "Complete one XETCH etch cycle on the wafer from the transfer station. "
                      "Finish with a 60 ± 5 s DI water immersion at MSINK18 and nitrogen drying "
                      "in a retaining holder. Return the wafer to its original carrier.",
}
WAFER_TASKS = ("fab.bake_etch","fab.etch_rinse")
WET_TASKS = ("fab.write_develop","fab.develop","fab.etch_rinse")


def build(root,task,seed):
    stations(root,task in WAFER_TASKS)
    wet.build(root,task,seed)
    services(root,task in WAFER_TASKS)
    return (1.60,-3.11,math.pi)


class Monitor(FaultMonitor):
    samples = ["sample"]

    def __init__(self,m,d,task,seed):
        super().__init__()
        self.m, self.d, self.task = m,d,task
        self.sample=d.body("sample")
        self.silicon=m.geom("sample_surface").id
        self.tool_geoms=np.array(["/tip_" in m.geom(i).name for i in range(m.ngeom)])
        self.wafer=task in WAFER_TASKS
        self.home=WAFER if self.wafer else CHIP
        self.return_s=0.
        self.events={}
        self.milestones=[]
        self.contact=set()
        self.wash=wet.Monitor(m,d,task,seed) if task in WET_TASKS else None
        self.wet_grade={}
        self.plates=Plates(self)
        if self.wafer:
            self.etcher=Xetch(self)
        else:
            self.mla=Aligner(self)
            self.spin=Coater(self)

    def mark(self,key):
        if key not in self.events:
            self.events[key]=round(self.d.time,3)
            self.milestones.append(key)

    def forget(self, *keys):
        for key in keys:
            if key in self.events:
                del self.events[key]
                self.milestones.remove(key)

    def acknowledge(self):
        if "sample_dropped" in self.pending_faults:
            self.forget("sample_picked_up", "returned")
            self.return_s = 0.
        if "spin_interlock" in self.pending_faults:
            # The interlock cuts motor drive. A new run needs a fresh
            # button press after coast-down. Keep the actual resist dose.
            self.spin.program = None
            self.spin.at_speed = 0.
            if self.task == "fab.coat_bake":
                self.plates.at_temp = self.return_s = 0.
                self.forget("coated", "on_hotplate", "baked", "returned")
        if self.wash:
            self.wash.acknowledge()
        super().acknowledge()

    def update(self,dt):
        d = self.d
        pairs=d.contact.geom
        row,col=np.nonzero(pairs==self.silicon)
        self.contact = set(pairs[i,1-j] for i,j in zip(row,col) if d.contact.dist[i]<=0.)
        pos=self.sample.xpos
        self.check_drop("sample_dropped", pos[2], .5, .90)
        if not self.wafer and d.joint("box_cover").qpos[0]>.9:
            self.mark("box_opened")
        carried = any(self.tool_geoms[g] for g in self.contact)
        if carried and pos[2]>=self.home[2]+.008:
            self.mark("sample_picked_up")
        picked = "sample_picked_up" in self.events
        eligible = picked and (self.wafer or "coated" in self.events)
        self.plates.update(dt, eligible)
        if self.wafer:
            self.etcher.update(dt,picked and (self.task=="fab.etch_rinse" or "baked" in self.events))
        else:
            self.mla.update(dt)
            self.spin.update(dt)
        if self.wash:
            ready = {"fab.develop": True, "fab.etch_rinse": "unloaded" in self.events,
                     "fab.write_develop": "exposed" in self.events}[self.task]
            self.wash.update(dt,eligible=ready)
            self.wet_grade=self.wash.score()
            for event in self.wet_grade["milestones"]:
                self.mark(event)
            for code, recoverable in self.wash.pending_faults.items():
                self.fault(code, recoverable)
            finished=ready and self.wet_grade["success"]
        elif self.wafer:
            finished="unloaded" in self.events
        else:
            finished="baked" in self.events
        home = self.m.geom("home").id
        at_home = (picked and finished and home in self.contact and not carried and
                   np.linalg.norm(pos-self.home)<(.006 if self.wafer else .0035) and
                   self.sample.xmat[8]>.995 and np.linalg.norm(d.joint("sample_pose").qvel[:3])<.005)
        closed = self.wafer or d.joint("box_cover").qpos[0]<.04
        self.return_s=self.return_s+dt if at_home and closed else 0.
        if self.return_s>=.30-1e-8:
            self.mark("returned")

    def score(self):
        result=dict(success=self.return_s>=.30-1e-8 and not self.failure,
                    failure=self.failure,milestones=list(self.milestones), events_s=self.events.copy(),
                    bake_s=round(self.plates.best,2), sample_C=round(self.plates.temperature,1))
        if self.wafer:
            result["etch_s"]=round(self.etcher.progress,2)
        else:
            result.update(exposure_s=round(self.mla.progress,2),spin_s=round(self.spin.at_speed,2),
                          resist_ul=round(self.spin.received,2))
        if self.wash:
            result["wet"]=self.wet_grade
        return result

    def display(self):
        status=dict(hotplates=self.plates.display())
        if self.wafer:
            status["XETCH"]=self.etcher.display()
        else:
            status.update(MLA=self.mla.display(),coater=self.spin.display())
        if self.wash:
            status.update(self.wash.display())
        return status

    def frame(self):
        return self.wash.frame() if self.wash else {}
