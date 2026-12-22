"""TEAM 0.5 enclosure, loose loaded holders and two-station TEM workflow.

Dimensions, appearances and travel come from stations 023, 027 and 029.
The port liner, bayonet, handling rests, door pull and cable dynamics are
engineering approximations. All of them are in the same MuJoCo world as the
hands. There is no actuation on the door, plug, or either holder.
"""
import math
from xml.etree.ElementTree import SubElement

import numpy as np

from mobile_lab.faults import FaultMonitor
from mobile_lab.native import install, numbers
from mobile_lab.room import bench

from . import _tem_hardware as parts

GOALS = {
    "tem.open": "Open the single-tilt TEM enclosure door by at least 80°.",
    "tem.insert": "Finish with the single-tilt holder fully seated in the TEM column, the airlock pumped and the enclosure door closed.",
    "tem.remove": "Take the single-tilt holder out of the TEM column. Keep it in hand or put it on a support.",
    "tem_dt.open": "Open the double-tilt TEM enclosure door by at least 80°.",
    "tem_dt.insert": "Finish with the double-tilt holder fully seated in the TEM column, its cable connected, the airlock pumped and the enclosure door closed.",
    "tem_dt.remove": "Disconnect the cable and take the double-tilt holder out of the TEM column. Keep the holder in hand or put it on a support.",
    "tem_room.insert": "Take the single-tilt holder from the preparation bench. Finish with it fully seated in the TEM column, the airlock pumped and the enclosure door closed. Leave the other holder on the bench.",
}
GOALS = {key:goal+" Maintain the final condition for 0.10 s." for key,goal in GOALS.items()}
SCOPE = np.array([1., .60, 0.])
BENCH = (-1.875, -.55, 1.15, .50)
LOAD = np.array([-1.605, -.55, .90])
STROKE = .2142
STOP = .1652
TURN = math.radians(-120.)
PUMP_SECONDS = 3.
PORT = np.array([-.024, 0., 1.50])
PARKED = np.array([-.024, -.140, 1.50])


def enclosure(root,task=None):
    """Install the passive cabinet; the preparation bench also uses this background."""
    install(root, "tem_scope", SCOPE, prefix="tem/")
    cabinet = root.find("worldbody/body[@name='tem/base']")
    leaf = cabinet.find("body[@name='tem/door']")
    parts.door(root, cabinet, leaf)
    parts.port(root, cabinet, loaded=task=="tem_dt.remove", interlock=task is not None)
    return cabinet


def build(root, task, seed):
    cabinet = enclosure(root,task)
    world = root.find("worldbody")
    table = bench(world, *BENCH, LOAD[2])
    table.set("name","prep/table")
    table.find("geom").set("name","prep/worktop")
    install(root, "tem_stand", LOAD, prefix="bench/", yaw=math.pi)
    parts.stand(root, world.find("body[@name='bench/base']"))
    workflow = task == "tem_room.insert"
    double = task.startswith("tem_dt.")
    inserted = task.endswith(".remove")
    if workflow:
        for kind, y in (("st", .07), ("dt", -.07)):
            # Clear the 12 mm collar at the neck of the knob from the
            # polished storage tube. Both rods start pointing toward -X.
            parts.holder(root, kind, LOAD+[.0012, y, .058], yaw=math.pi)
        return (-.55, -.55, math.pi / 2.)

    parts.rest(root, cabinet, PARKED)
    position = PORT+[STROKE, 0, 0] if inserted else PARKED
    roll = TURN if inserted else 0.
    holder = parts.holder(root, "dt" if double else "st", SCOPE+position, roll=roll)
    if double:
        parts.cable(root, cabinet, holder, position, roll, inserted)
    # Approach the latch from the south, outside the entire outward sweep.
    return (-.09, -.268, math.radians(-31))


def decorate(root, task, seed):
    for x, y, z in ((-.43, -.24, 2.18), (-.40, .29, 2.19)):
        SubElement(root.find("worldbody"), "light", pos=numbers(SCOPE+[x,y,z]),
                   dir=numbers([-x, -y, 1.5-z]), diffuse=".59 .56 .51",
                   cutoff="76", attenuation="1.2 .5 .8", castshadow="false")


def view(title, eye, target, lens, **options):
    return dict(title=title, eye=list(eye), target=list(target), lens=lens, **options)


def shots(m, d, task, seed):
    views = {
        "room": view("TEAM 0.5 and preparation bench", (-.51,-2.93,1.76), (.0,.21,1.15), 19),
        "plan": view("TEM room", (-7.21,-10.89,10.37), (-.02,-.81,1.04), 48, cut=["south","west","roof"]),
        "column": view("Enclosure", (-1.33,-.41,1.82), (.85,.61,1.36), 29, hide_robot=True),
        "portal": view("CompuStage", (.545,.294,1.68), (1.,.60,1.507), 47, hide_robot=True),
        "port": view("Holder port and guide channel", (.669,.418,1.616), (.993,.606,1.500), 70, hide_robot=True),
        "bench": view("Holder storage tubes", (-1.16,-.99,1.20), (-1.56,-.55,.95), 56, hide_robot=True),
        "robot": view("Mobile robot", (-1.12,-2.1,1.78), (.23,.35,1.23), 32),
    }
    if task.startswith("tem_dt."):
        views["plug"] = view("Double-tilt connector", (.701,.808,1.56), (.991,.645,1.423), 75, hide_robot=True)
    if task == "tem_room.insert":
        views["robot"] = view("Mobile robot at the bench", (.45,-2.05,1.57), (-1.00,-.55,1.02), 29)
    return views


class Monitor(FaultMonitor):
    """Control the instrument's keeper and grade attained holder configurations."""
    def __init__(self, m, d, task, seed):
        super().__init__()
        self.task = task
        self.m, self.d = m, d
        self.operation = task.split(".")[1]
        self.workflow = task == "tem_room.insert"
        self.double = task.startswith("tem_dt.")
        self.kind = "dt" if self.double else "st"
        self.samples = (self.kind+"/tip",)
        if self.workflow:
            self.samples += ("dt/tip",)
        self.holder = d.body(self.kind+"/holder")
        self.leaf = d.joint("tem/door")
        self.plug = d.body("connector/plug") if self.double else None
        self.keeper = m.actuator("tem/keeper").id
        self.pumped = PUMP_SECONDS if self.operation=="remove" else 0.
        self.events = {}
        self.states = {}
        self.dwell = 0.
        self.support = 0.
        self.update(0.)

    def supported_load(self):
        """Vertical contact load on the rod or knob, excluding its own cable."""
        c = self.d.contact
        bodies = self.m.geom_bodyid[c.geom]
        mine = bodies==self.holder.id
        own_pair = (self.m.body_rootid[bodies]==self.holder.id).all(axis=1)
        active = mine.any(axis=1) & ~own_pair & (c.efc_address>=0)
        load = 0.
        for i in np.flatnonzero(active):
            # The native model uses an elliptic cone. Its first three
            # constraint forces point along the contact frame on geom 2.
            addr = c.efc_address[i]
            force = self.d.efc_force[addr:addr+3]
            vertical = c.frame[i].reshape(3,3)[:,2] @ force
            load += vertical if mine[i,1] else -vertical
        return load

    def update(self, dt):
        p = self.holder.xpos-SCOPE
        axes = self.holder.xmat.reshape(3,3)
        self.depth, y, z = p - PORT
        self.radius = math.hypot(y,z)
        self.tilt = math.acos(min(1.,max(-1.,axes[0,0])))
        self.roll = math.atan2(axes[2,1],axes[1,1])
        self.axis = self.radius<.007 and self.tilt<math.radians(5.)
        self.door = float(self.leaf.qpos[0])
        # A shortened pressure cycle retracts the internal keeper, clearing
        # the transverse slot. The guide pin still has to turn by contact.
        if self.axis and self.depth >= STOP-.003:
            self.pumped = min(PUMP_SECONDS, self.pumped+dt)
        elif self.depth<STOP-.009 or not self.axis:
            self.pumped = 0.
        ready = self.pumped >= PUMP_SECONDS
        self.d.ctrl[self.keeper] = parts.LIFT if ready else 0.
        self.check_drop("holder_dropped",self.holder.xipos[2],.50,.90)
        if self.double:
            offset = self.plug.xpos - SCOPE - parts.SOCKET
            orient = self.plug.xmat.reshape(3,3)
            self.plugged = bool(abs(offset[0])<=.0018 and math.hypot(*offset[1:])<.0017
                                and orient[0,0]>.981 and abs(orient[1,1])>.98)
            self.unplugged = bool(offset[0]<-.0065 or math.hypot(*offset[1:])>.026)

        states = {"door_open": self.door <= math.radians(-80)}
        if self.operation == "open":
            checks = states.copy()
        elif self.operation == "remove":
            # The origin is the grid. The front end of the single-tilt
            # tongue projects 6 mm beyond it.
            self.support = self.supported_load()
            states.update(at_stop=self.axis and abs(self.depth-STOP)<.004,
                          unlocked=self.axis and self.depth<STOP+.003 and abs(self.roll)<math.radians(15))
            checks = {"holder_removed": p[0]<-.013 and self.holder.xipos[2]>.50 and self.support>.50}
            if self.double:
                checks["cable_disconnected"] = self.unplugged
        else:
            states.update(at_port=self.axis and self.depth>0.,
                          pin_in_slot=self.axis and self.depth>.124,
                          at_stop=self.axis and abs(self.depth-STOP)<.004)
            checks = {
                "airlock_ready": ready,
                "holder_seated": self.axis and abs(self.depth-STROKE)<.003 and abs(self.roll-TURN)<math.radians(14),
                "door_closed": self.door>math.radians(-2.),
            }
            if self.double:
                checks["cable_connected"] = self.plugged
            if self.workflow:
                spare = self.d.body("dt/holder").xipos
                self.check_drop("spare_dropped",spare[2],.50,.90)
                checks["spare_on_bench"] = (abs(spare[0]-BENCH[0])<BENCH[2]/2
                                            and abs(spare[1]-BENCH[1])<BENCH[3]/2
                                            and .90 < spare[2] < 1.025)
        self.checks = {k:bool(v) for k,v in checks.items()}
        states.update(self.checks)
        for name,attained in states.items():
            if attained and self.states.get(name) is False:
                self.events.setdefault(name,round(self.d.time,3))
        self.states = {name:bool(value) for name,value in states.items()}
        self.dwell = self.dwell+dt if all(self.checks.values()) and not self.failure else 0.

    def score(self):
        return dict(success=self.dwell>=.10, failure=self.failure,
                    checks=self.checks.copy(), milestones=list(self.events), events_s=self.events.copy(),
                    door_deg=round(math.degrees(self.door),2), depth_mm=round(float(self.depth)*1e3,2),
                    roll_deg=round(math.degrees(self.roll),2), axis_offset_mm=round(self.radius*1e3,2))

    def display(self):
        status = "Vented"
        if self.pumped >= PUMP_SECONDS:
            status = "Ready"
        elif self.pumped>0:
            status = "Pumping"
        readings = {"Airlock": status}
        if self.double:
            readings["Beta tilt"] = "Connected" if self.plugged else "Disconnected"
        return {"TEAM 0.5": readings}
