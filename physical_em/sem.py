"""Contact-based specimen preparation and loading of the Helios 5 UX."""
import math
from xml.etree.ElementTree import SubElement

import numpy as np

from benchmarks.thread import Threads
from mobile_lab.assembly import ScrewStep
from mobile_lab.base import box, DARK, SILVER
from mobile_lab.contacts import checked_step
from mobile_lab.faults import FaultMonitor
from mobile_lab.native import install, numbers
from mobile_lab.room import ENAMEL

from . import _sem_parts as parts
from ._sem_parts import CROSS, DISK, PREP, SCOPE, TABLE, TOP

GOALS = {
    "sem.open": "Finish with the Helios 5 UX chamber door open by more than 300 mm.",
    "sem_disk.open": "Finish with the Helios 5 UX chamber door open by more than 300 mm.",
    "sem.clamp": (
        "Finish with the stub seated and secured by the set screw in the four-arm holder on its "
        "preparation stand. Use the hex driver. Leave the driver on the bench and keep the robot "
        "off the stub and specimen."),
    "sem_disk.clamp": (
        "Finish with the stub seated and secured by the set screw in the disk holder on its "
        "preparation stand. Use the hex driver. Leave the driver on the bench and keep the robot "
        "off the stub and specimen."),
    "sem.mount": (
        "Finish with the four-arm holder screwed into the microscope stage, its flange seated "
        "on the height sleeve and its stub still clamped. Keep the robot off the stub and specimen."),
    "sem_disk.mount": (
        "Finish with the base screwed into the microscope stage, the disk screwed onto the rod "
        "and seated on the knurled wheel, and the stub still clamped. Keep the robot off the "
        "stub and specimen."),
    "sem.load": (
        "Finish with the loaded four-arm holder screwed into the Helios 5 UX stage, seated on "
        "its height sleeve, and the chamber door closed. The stub must be secured on the preparation "
        "stand with the hex driver. The MAX gauge must confirm clearance at the final specimen "
        "height. Leave the gauge and driver on the bench and keep the robot off the stub and specimen."),
    "sem_disk.load": (
        "Finish with the base screwed into the Helios 5 UX stage, the loaded disk screwed onto "
        "the rod and seated on the knurled wheel, and the chamber door closed. The stub must be "
        "secured on the preparation stand with the hex driver. The MAX gauge must confirm "
        "clearance at the final specimen height. Leave the gauge and driver on the bench "
        "and keep the robot off the stub and specimen."),
    "sem_room.mount": (
        "Finish with the loaded four-arm holder screwed into the Helios 5 UX stage, its flange "
        "seated on the sleeve, its stub clamped, the MAX gauge back on the bench and the chamber "
        "door closed. The door must have opened fully. The gauge must have stood still on the "
        "stage over the specimen at its final height for at least one second with positive clearance. "
        "Keep the robot off the stub and specimen and all parts off the floor."),
}


def table(root):
    x,y,depth,length = TABLE
    b = SubElement(root.find("worldbody"),"body",name="prep/table",pos=numbers((x,y,0.)))
    box(b,(0,0,TOP-.02),(depth,length,.04),ENAMEL,name="prep/worktop")
    for i in (-1,1):
        for j in (-1,1):
            a,beta = i*(depth/2-.04), j*(length/2-.04)
            box(b,(a,beta,TOP/2-.02),(.042,.042,TOP-.04),SILVER)
            box(b,(a,beta,.025),(.053,.053,.049),DARK)
        box(b,(0,i*(length/2-.04),TOP-.075),(depth-.06,.032,.07),SILVER)
    box(b,(-depth/2+.04,0,TOP-.075),(.032,length-.06,.07),SILVER)


def build(root,task,seed):
    disk = task.startswith("sem_disk.")
    spec = DISK if disk else CROSS
    install(root,"sem_scope",(*SCOPE,0.),prefix="sem/",yaw=math.pi/2)
    parts.part.materials(root)
    parts.stage(root,disk)
    table(root)
    parts.carrier(root,spec,loaded=task.endswith(".mount"))
    if disk:
        parts.disk_base(root)
    else:
        parts.sleeve(root,low=task=="sem_room.mount")
    parts.gauge(root)
    parts.hand_tools(root,spec)
    if task.endswith(".open"):
        return (SCOPE[0], -.42, 0.)
    return (-1.,PREP[1],math.pi/2)


def decorate(root,task,seed):
    from furnished_lab.workstations import add_body
    from rooms.props import FRONT
    from rooms.scene import Room

    room = Room("SEM markings")
    room.material("lettering","344a60",.22,.44,"paint")
    room.material("warning","ffd653",.04,.39,"paint")
    plate = room.body("em/sem_badge",rot=-math.pi/2)
    plate.text("Helios 5 UX",(0.,-.11106,1.225),.018,"lettering",FRONT,font="bold")
    plate.text("!",(-.187,-.11148,.873),.016,"warning",FRONT,font="bold")
    door = root.find(".//body[@name='sem/door']")
    add_body(root,plate,room.materials,parent=door,attach=True)
    return {}


def view(title, center, direction, width, lens=74, **kw):
    center = np.asarray(center)
    eye = center + np.asarray(direction)*width*lens/(36*np.linalg.norm(direction))
    return dict(title=title,eye=list(eye),target=list(center),lens=lens,fstop=0,**kw)


def shots(m,d,task,seed):
    disk = task.startswith("sem_disk.")
    spec = DISK if disk else CROSS
    carrier = d.body("prep/"+spec.name)
    center = carrier.xpos
    hole = center + carrier.xmat.reshape(3,3) @ np.array([0,-spec.radius,spec.height])*.001
    adapter = d.body("prep/disk_base" if disk else "prep/sleeve").xpos
    stage = d.site("sem/stage_center").xpos
    return {
        "room":view("Helios 5 UX and preparation bench",(0.,.16,1.06),(-.06,-1,.30),5.2,20),
        "prep":view("Preparation bench",(-2.12,-.60,.94),(1,-.35,.66),1.3,38,hide_robot=True),
        "kit":view("Specimen kit",(-2.05,-.60,.965),(1,-.28,1.15),.79,48,hide_robot=True),
        "carrier":view("Disk holder" if disk else "Four-arm holder",center,(1.,-.34,.83),.099,84),
        "pin":view("Stub seat and radial set screw",hole,(.56,-.33,.83),.035,96),
        "socket":view("Set screw socket",hole,(1,-.11,.27),.028,82),
        "stub":view("Specimen stub",d.body("prep/stub").xpos,(.71,-.44,.51),.034,84),
        "adapter":view("Disk base" if disk else "Height sleeve",adapter+[0,0,.024],(.71,-.34,.68),.120,89),
        "scope":view("Helios 5 UX",(.90,.78,1.18),(-.75,-1,.19),3.21,30,hide_robot=True),
        "door":view("Chamber door and grip bar",(.90,.30,1.09),(.72,-1,.31),1.05,45,hide_robot=True),
        "stage":view("Stage plate",stage+[0,0,.025],(1.,-.16,.77),.40,53),
        "mount":view("Threaded stage connection",stage+[0,0,.024],(.94,-.17,.53),.135,82),
        "bore":view("Stage bore",stage,(.41,-.12,.97),.038,81),
    }


class Connection:
    """Gen2 helical follower. Only an aligned turning thread can capture the mating member."""

    def __init__(self,sim,receiver,member):
        m,d = sim.m,sim.d
        self.thread = Threads(sim,dict(
            nut=member+"/axis",followers=[dict(name=receiver,body=receiver+"/axis",
                                                joint=receiver+"/turn",weld=receiver+"/thread")],
            capture_radial_m=.00012, capture_axial_m=.00010,
            max_tilt_rad=math.radians(1.5), cross_tilt_rad=math.radians(12),
            start_turn_rad=math.radians(30),release_rad=-.14,weld_gap_m=.000025))
        self.waiting = m.equality(receiver+"/waiting").id
        self.mates = np.sort([m.body(receiver).id,m.body(member).id])
        self.bodies = m.geom_bodyid
        self.origin = d.body(receiver).xpos
        self.tip = d.body(member+"/axis").xpos
        self.angle = d.joint(receiver+"/turn").qpos
        self.depth = d.joint(receiver+"/travel").qpos
        self.last_contact = -1.

    @property
    def engaged(self):
        return self.thread.engaged is not None

    def update(self,d):
        if not self.engaged:
            near = np.max(np.abs(self.tip-self.origin))<.00020
            if near:
                bodies = self.bodies[d.contact.geom[d.contact.dist<=0]]
                near = np.any(np.all(np.sort(bodies,axis=1)==self.mates,axis=1))
                if near:
                    self.last_contact = d.time
                # Bridge millisecond contact chatter at a loaded lip without
                # activating the thread until the surfaces touch again.
                elif d.time-self.last_contact<.020 and abs(self.tip[2]-self.origin[2])<.00004:
                    return
            if not near:
                if self.thread.at:
                    self.thread.reset()
                return
        self.thread.update()
        d.eq_active[self.waiting] = not self.engaged


class Step(ScrewStep):
    """Resolve contacts at every millisecond with Gen2's depth bounds and CCD retries."""

    def __init__(self,m,d,monitor):
        self.connections = monitor.connections
        names = ["stub/pin","stub/head","prep/stem","prep/set/floor"]
        if monitor.disk:
            names.extend(("prep/rod/stem","prep/rod/thread"))
        self.cylinders = {m.geom(k).id for k in names}
        self.retries = 0

    def __call__(self,m,d,before_solve=None):
        for connection in self.connections:
            connection.update(d)
        return checked_step(m,d,self,"invalid_sem_contact",before_solve)


def local(frame,other):
    basis = frame.xmat.reshape(3,3).T
    return basis @ (other.xpos-frame.xpos)*1000, basis @ other.xmat.reshape(3,3)


class Monitor(FaultMonitor):
    samples = ("prep/stub",)

    def __init__(self,m,d,task,seed):
        super().__init__()
        self.m,self.d,self.task = m,d,task
        self.mode = task.partition(".")[2]
        self.disk = task.startswith("sem_disk.")
        self.long = task=="sem_room.mount"
        self.loaded = self.mode=="mount"
        self.spec = DISK if self.disk else CROSS
        self.name = "prep/"+self.spec.name
        self.adapter_name = "prep/disk_base" if self.disk else "prep/sleeve"
        self.carrier = d.body(self.name)
        self.adapter = d.body(self.adapter_name)
        self.support = d.body("prep/wheel" if self.disk else "prep/tube")
        self.stub = d.body("prep/stub")
        self.screw = d.body("prep/set")
        self.driver = d.body("driver/sem")
        self.gauge = d.body("prep/gauge")
        self.plate = d.body("sem/plate")
        self.ball = m.geom("prep/set/ball").id
        self.pin = {m.geom("stub/pin").id,*(m.geom("stub/land"+str(i)).id for i in range(3))}
        self.worktop = m.geom("prep/worktop").id
        self.socket = m.body("prep/set").id
        self.rests = {m.body("prep/rest/"+k).id for k in ("bit","cap")}
        self.start = self.carrier.xpos.copy()
        self.connections = [Connection(self,"sem/stage",self.adapter_name if self.disk else self.name)]
        if self.disk:
            self.connections.append(Connection(self,"sem/rod",self.name))
        self.door = d.joint("sem/door").qpos
        self.angle = d.joint("prep/set/turn").qpos
        self.travel = d.joint("prep/set/travel").qpos
        self.last_angle = self.driven = 0.
        self.tightened = self.loaded
        self.seat_loaded = False
        self.still = 0.
        self.checked_at = self.clearance = None
        self.milestones = []
        self.update(0.)

    def mark(self,key):
        if key not in self.milestones:
            self.milestones.append(key)

    def contacts(self):
        """Positive normal load between parts, from this step's elliptic-cone solve."""
        c = self.d.contact
        active = (c.efc_address>=0) & (c.dist<=.00001)
        geoms = c.geom[active]
        loads = self.d.efc_force[c.efc_address[active]]
        bodies = self.m.geom_bodyid[geoms]
        self.force = {}
        self.pressure = self.pin_bearing = 0.
        for (g,h),(a,b),f in zip(geoms,bodies,loads):
            if f<=0:
                continue
            key = (min(a,b),max(a,b))
            self.force[key] = self.force.get(key,0.)+f
            if g in self.pin or h in self.pin:
                if self.ball in (g,h):
                    self.pressure += f
                if self.carrier.id in (a,b):
                    self.pin_bearing += f

    def load(self,a,b):
        return self.force.get((min(a,b),max(a,b)),0.)

    def clamp(self):
        s = self.spec
        xyz,axes = local(self.carrier,self.stub)
        delta = xyz-(0,-s.radius,s.height)
        self.pin_offset = math.hypot(*delta[:2])
        self.pin_depth = 0.
        if self.pin_offset<.4 and axes[2,2]>.993:
            self.pin_depth = np.clip(parts.PIN_LEN*axes[2,2]-delta[2],0.,parts.PIN_LEN)
        seated = (abs(delta[2])<.25 and self.pin_offset<.23 and axes[2,2]>.9986)
        at_stand = (np.linalg.norm(self.carrier.xpos-self.start)<.003
                    and self.carrier.xmat[8]>.995)
        pos,rot = local(self.screw,self.driver)
        depth = s.length-pos[2]
        phase = math.atan2(rot[1,0],rot[0,0])
        self.keyed = (.40*s.depth<depth<s.depth+.15 and math.hypot(*pos[:2])<.13
                      and rot[2,2]>.9945 and abs(math.remainder(phase,math.pi/3))<.18)
        angle = float(self.angle[0])
        if self.keyed and self.load(self.socket,self.driver.id)>.01:
            self.mark("driver_engaged")
            if seated and at_stand:
                self.driven = max(0., self.driven+angle-self.last_angle)
        self.last_angle = angle
        self.screw_mm = (.80 if self.loaded else 0.) + self.travel[0]*1000
        if not seated or self.screw_mm < .60:
            self.tightened = False
        pinched = min(self.pressure,self.pin_bearing) >= .25
        if (self.keyed and at_stand and seated and pinched and self.screw_mm>=.745
                and self.driven*s.pitch/math.tau>.35):
            self.tightened = True
        if seated and not self.loaded:
            self.mark("stub_seated")
        tight = self.tightened and seated and pinched and self.screw_mm>=.73
        if tight and not self.loaded:
            self.mark("stub_clamped")
        table = self.m.geom_bodyid[self.worktop]
        resting = any(self.load(self.driver.id,b)>.01 for b in (*self.rests,table))
        driver_back = resting and np.linalg.norm(self.screw.xpos-self.driver.xpos)>.02
        return dict(stub_seated=seated,screw_tight=tight,driver_removed=driver_back,holder_in_stand=at_stand)

    def mounted(self):
        support = self.load(self.plate.id,self.adapter.id)
        delta = (self.adapter.xpos-self.plate.xpos)*1000
        stand = (support>.03 and math.hypot(*delta[:2])<.62
                 and abs(delta[2])<.25 and self.adapter.xmat[8]>.9995)
        first,thread = self.connections[0],self.connections[-1]
        if self.disk:
            stand = stand and first.engaged and first.depth[0]>.004
        fixture = "base_screwed_down" if self.disk else "sleeve_on_stage"
        if stand:
            self.mark(fixture)
        if thread.engaged:
            self.mark("thread_caught")
        xyz,_ = local(self.support,self.carrier)
        gap = xyz[2] - (31. if self.disk else 41.)
        self.bearing = self.load(self.carrier.id,self.support.id)
        # The thread takes part of the axial load after torque is removed.
        # Require measured contact to seat, and re-arm at 5 microns of lift.
        if not (stand and thread.engaged and thread.depth[0]>.0025 and abs(gap)<.16):
            self.seat_loaded = False
        elif self.bearing>.025:
            self.seat_loaded = True
        elif gap>.005:
            self.seat_loaded = False
        seated = self.seat_loaded
        if seated:
            self.mark("holder_seated")
        return {fixture:stand, "holder_mounted":seated}

    def check_height(self,dt,seated):
        g,s = self.gauge,self.stub
        rot = s.xmat.reshape(3,3)
        center = s.xpos+rot[:,2]*.001*parts.CHIP_TOP
        over_stage = math.hypot(*(center-self.plate.xpos)[:2]) < .080
        self.surface = None
        if over_stage:
            self.surface = (center[2]-self.plate.xpos[2])*1000 + 2.5*sum(abs(rot[2,:2]))
        projected = g.xmat.reshape(3,3).T @ (center-g.xpos)*1000
        gap = parts.HEIGHT_MAX-projected[2]
        on_stage = self.load(g.id,self.plate.id)>.05 and g.xmat[8]>.9995
        covered = abs(projected[0]-14.)<3. and 1.<projected[1]<29.
        stable = np.linalg.norm(g.cvel[3:])<.005 and np.linalg.norm(g.cvel[:3])<.1
        touching = self.load(g.id,self.carrier.id)+self.load(g.id,s.id)
        valid = seated and on_stage and covered and gap>0 and stable and touching<.001
        self.still = self.still+dt if valid else 0.
        relative = center-self.plate.xpos
        if self.still>=1.:
            self.mark("height_checked")
            self.checked_at = relative.copy()
            self.clearance = round(float(gap),3)
        if self.checked_at is not None and (
                not seated or np.linalg.norm(relative-self.checked_at)>.0002):
            self.clearance = self.checked_at = None
        back = self.load(g.id,self.m.geom_bodyid[self.worktop])>.05
        if self.checked_at is not None and back:
            self.mark("gauge_removed")
        closed = self.door[0]>-.004
        if ("door_open" in self.milestones and self.door[0]>-.10
                and (self.long or self.mode=="load")):
            if on_stage or np.linalg.norm(g.xpos-self.plate.xpos)<.095:
                self.fault("gauge_left_on_stage")
            if seated and self.surface>parts.HEIGHT_MAX+.01:
                self.fault("specimen_over_max")
        if self.checked_at is not None and back and closed:
            self.mark("door_closed")
        return dict(height_checked=self.checked_at is not None,below_max=seated and self.surface<=parts.HEIGHT_MAX,
                    gauge_removed=back,door_closed=closed)

    def update(self,dt):
        self.contacts()
        for joint in self.connections:
            if joint.thread.crossed:
                self.fault("cross_threaded",recoverable=True)
                joint.thread.crossed = None
        opened = self.door[0]<-.30
        if opened:
            self.mark("door_open")
        clamped = self.clamp()
        mounted = self.mounted()
        height = self.check_height(dt,mounted["holder_mounted"] and clamped["screw_tight"])
        for b in (self.stub,self.carrier,self.adapter,self.gauge,self.driver,self.d.body("prep/tweezers")):
            if self.long and b.xpos[2]<.40:
                self.fault("part_dropped")
            else:
                self.check_drop(b.name.rsplit("/",1)[-1]+"_dropped",b.xpos[2],.40,TOP-.02)
        if self.mode=="open":
            criteria = dict(door_open=opened)
        elif self.mode=="clamp":
            criteria = clamped
        elif self.mode=="mount" and not self.long:
            criteria = dict(holder_mounted=mounted["holder_mounted"],stub_seated=clamped["screw_tight"])
        else:
            criteria = dict(**mounted,**height,stub_seated=clamped["stub_seated"],
                            screw_tight=clamped["screw_tight"],driver_removed=clamped["driver_removed"],
                            no_collision=not self.failure)
            if self.long:
                criteria["door_opened"] = "door_open" in self.milestones
        self.checks = {k:bool(v) for k,v in criteria.items()}

    def score(self):
        t = self.connections[-1]
        return dict(success=bool(all(self.checks.values()) and not self.failure),
                    failure=self.failure,milestones=list(self.milestones),checks=self.checks.copy(),
                    door_mm=round(float(1000*self.door[0]),2),
                    thread_engaged=bool(t.engaged),turns=round(float(t.angle[0]/math.tau),3),
                    depth_mm=round(float(1000*t.depth[0]),3),
                    bearing_N=round(float(self.bearing),3),pin_depth_mm=round(float(self.pin_depth),3),
                    pin_offset_mm=round(float(self.pin_offset),3),pin_clamp_N=round(float(self.pressure),3),
                    set_screw_mm=round(float(self.screw_mm),3),driver_keyed=bool(self.keyed),
                    driven_turns=round(float(self.driven/math.tau),3),
                    specimen_height_mm=round(float(self.surface),3) if self.surface is not None else None,
                    gauge_clear_mm=self.clearance)

    def display(self):
        return {}
