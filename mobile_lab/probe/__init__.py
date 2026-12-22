"""Two-terminal resistivity measurement in a manually positioned probe station."""
import mujoco as mj

from mobile_lab.process_demo import shot
from mobile_lab.room import bench
from ..faults import FaultMonitor
from . import microscope, station
from .contact import Chuck


GOALS = {"probe.measure": (
    "Measure the corrected resistivity of the NiCr strip between pads A and B "
    "on the boxed chip using two terminals. A valid reading lasts 0.2 s with "
    "the chip face up, vacuum-held within 0.35 mm of the chuck centre, the XY "
    "stage locked and both pads in focus in the lit microscope. Keep your "
    "hands off the chip."
)}


def build(root, task, seed):
    from . import meter
    bench(root.find("worldbody"),0,.45,2.40,.90,.90)
    station.install(root)
    meter.build(root,seed)
    return (0.,-.62,0.)


def setup(m,d):
    """Start with the chuck forward so the open tweezers clear the optical head."""
    for name,value in (("chuck/y",-.078),("scope/focus",.00032)):
        d.joint(name).qpos[0] = value
        d.joint(name+"_dial").qpos[0] = value/station.GEARING[name]
    d.joint("scope/light").qpos[0] = .42
    mj.mj_forward(m,d)


def shots(m,d,task,seed):
    from . import meter
    feeds = {}
    for i in station.NUMBERS:
        side = -1 if i<=2 else 1
        y = .177 if i%2 else .363
        eye_y = y-.170 if i%2 else .437
        feeds[f"dials_{i}"] = shot(f"Positioner {i} · XYZ feeds",
            (side*.46,eye_y,1.346), (side*.216,y,1.102), 43)
    feeds["carrier"] = shot("Arm pivot and lift screw",(-.035,.143,1.208),
                            (-.147,.185,1.126),49)
    return {
        "probe_bench": shot("Probe station and source meter",(-.78,-1.06,1.64),(0,.25,1.18),38),
        "microscope": shot("5× stereo head and camera",(.39,-.49,1.52),(0,.28,1.31),42),
        "probes": shot("Four tungsten probes",(.04,-.23,1.245),(0,.26,1.09),32),
        **feeds,
        "chuck": shot("Stage brake and die vacuum",(.027,-.365,1.084),(0,.085,1.00),47),
        "specimen": shot("Chip box and tweezers",(-.595,-.111,1.32),(-.489,.18,.927),68),
        **meter.shots(m,d),
    }


class Monitor(FaultMonitor):
    samples = ("probe/chip",)

    def __init__(self,m,d,task,seed):
        from . import meter
        super().__init__()
        self.m, self.d = m,d
        setup(m,d)
        self.chuck = Chuck(m,d)
        self.smu = meter.Meter(m,d,seed)
        self.hold = 0.
        self.events = {}
        self.lamps = [m.geom(f"indicator/19/{i}").id for i in (0,1)]
        self.ring = [m.geom(f"indicator/20/{i}").id for i in range(20)]
        self.update(0.)

    def acknowledge(self):
        if "chip_fell_off_bench" in self.pending_faults:
            self.hold = 0.
            for event in ("load", "vacuum", "microscope", "contact"):
                self.events.pop(event, None)
        super().acknowledge()

    def update(self,dt):
        self.check_drop("chip_fell_off_bench", self.d.body("probe/chip").xpos[2], .88, .90)
        c = self.chuck
        c.update(dt)
        self.smu.update(dt,c.contacts)
        self.optics = microscope.optical_state(self.d)
        self.m.camera("scope/sensor").fovy[0] = self.optics["field_width_m"]
        self.loaded = bool(c.seated and c.center_error<=.000350)
        self.sharp = bool(self.optics["light"]>=.10 and abs(self.optics["defocus_m"])<=65e-6)
        center = self.optics["axis_xy_m"]
        field = self.optics["field_width_m"]
        self.in_view = all(max(abs(self.d.site("probe/"+p).xpos[:2]-center))<field/2 for p in "AB")
        self.locked = c.clamp>=.65
        self.holding = c.valve and c.sealed and c.pressure_pa< -25000
        self.reading = self.smu.score()
        eligible = (self.loaded and self.holding and self.sharp and self.in_view and
                    self.locked and self.reading["success"])
        self.hold = self.hold+dt if eligible else 0.
        events = dict(box=self.d.joint("probe/lid").qpos[0]>.95,load=self.loaded,
                      vacuum=self.holding,lock=self.locked,
                      microscope=self.sharp and self.in_view and self.loaded,
                      connection=bool(self.reading["hi"] and self.reading["lo"]),
                      contact="A" in c.on and "B" in c.on)
        for name,passed in events.items():
            if passed and name not in self.events:
                self.events[name] = round(self.d.time,3)

    def score(self):
        c, opt = self.chuck,self.optics
        return dict(self.reading,success=self.hold>=.2-1e-9 and not self.failure,
                    stable_s=round(self.hold,3),
                    loaded=self.loaded,chip_offset_mm=round(c.center_error*1e3,4),
                    vacuum=self.holding,locked=self.locked,in_focus=self.sharp,in_view=self.in_view,
                    defocus_um=round(opt["defocus_m"]*1e6,2),
                    contact=c.on.copy(),force_mN=(c.force*1e3).round(4).tolist(),
                    failure=self.failure,milestones=list(self.events),events_s=self.events.copy())

    def display(self):
        """Only the optical settings, indicator lights and front-panel readout."""
        opt = self.optics
        return dict(locked=self.locked,vacuum=self.holding,
                    magnification=5,zoom=round(opt["crop"],3),
                    field_width_mm=round(1e3*opt["field_width_m"],4),
                    light_percent=round(100*opt["light"]),meter=self.smu.display())

    def panels(self):
        self.m.geom_rgba[self.lamps,3] = [self.locked,self.holding]
        on = self.optics["light"]>.002
        self.m.geom_rgba[self.ring,3] = on
        return [*self.smu.panels(),int(self.locked)+2*int(self.holding),(1<<20)-1 if on else 0]

    def frame(self):
        return dict(valve=self.chuck.valve,down=self.chuck.down,
                    pressure_pa=self.chuck.pressure_pa,hold=self.hold,
                    meter=self.smu.frame(),events=self.events.copy(),display=self.display(),
                    optics=microscope.optical_frame(self.d,self.optics),
                    contact=self.chuck.on.copy(),force_mN=(self.chuck.force*1e3).round(4).tolist())


def replay(m,d,task,seed,*,monitor=None):
    from .reference import sequence
    yield from sequence(monitor or Monitor(m,d,task,seed))
