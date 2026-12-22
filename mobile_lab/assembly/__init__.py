"""Size selection, grasping and threaded installation on a mobile assembly bench."""
import math

import mujoco as mj
import numpy as np

from benchmarks.thread import Threads
from ..contacts import checked_step
from ..faults import FaultMonitor
from .beamline import beamline
from .bench import JAW_KINDS, TOP, holder, layout, rack, table
from .parts import SCREWS, materials
from .post import POST_Y, fork, pedestal
from .reference import replay, shots, trajectory


GOALS = {
    "screw."+k: (
        f"Secure the loose retaining tab on the {size} sample holder. Select the fitting screw, "
        "carry it with tweezers to the empty hole, and tighten it with the matching driver. "
        "Withdraw both tools. Keep your fingers off the sample."
    ) for k,size in (("small","smaller"),("large","larger"))
}
GOALS["screw.post"] = (
    "Secure the upright optical post to the optical table. Select the screw that fits through the "
    "washer in the loose clamping fork and into the tapped table. Tighten it with the matching "
    "driver and withdraw the tool. You may hold the screw with your fingers or with tweezers."
)


def build(root, task, seed):
    pos = layout(seed)
    materials(root)
    table(root,pos["post"])
    beamline(root)
    rack(root,pos["rack"],seed)
    for name in ("small","large"):
        holder(root,SCREWS[name],pos[name])
    pedestal(root,pos["post"])
    fork(root,pos["post"])
    return pos["rack"][0]*.001,-.37,0.


def thread_spec(s):
    name = "thread/"+s.name
    return dict(nut="screw/"+s.name+"/axis",
                followers=[dict(name=s.name,body=name+"/axis",joint=name+"/angle",
                                weld=name+"/weld",start_phase_rad=0.)],
                capture_radial_m=s.diameter*.00009, capture_axial_m=s.pitch*.00052,
                max_tilt_rad=math.radians(4), cross_tilt_rad=math.radians(14),
                start_turn_rad=.035, release_rad=-.12, weld_gap_m=1.e-5)


def socket_fit(s, screw, driver):
    basis = screw.xmat.reshape(3,3).T
    offset = basis @ (driver.xpos-screw.xpos)*1000
    orientation = basis @ driver.xmat.reshape(3,3)
    depth = s.height - offset[2]
    phase = math.atan2(orientation[1,0],orientation[0,0])
    inside = (.40*s.depth < depth < s.depth+.25 and
              np.linalg.norm(offset[:2]) < .06+.035*s.key and
              orientation[2,2] > math.cos(math.radians(6)) and
              abs(math.remainder(phase,math.pi/3)) < math.radians(11))
    return bool(inside), float(depth)


class ScrewStep:
    """Check screw contacts at the tap before the implicitfast solve."""

    def __init__(self, m, d, key):
        self.cylinders = {m.geom("screw/"+key+"/"+part).id for part in ("shaft", "head")}
        self.screw = d.joint("screw/"+key+"/pose").qpos
        mount = "table_thread" if key == "post" else "holder/"+key+"/front"
        self.hole = d.body(mount).xpos.copy()
        self.retries = 0

    def impossible_contact(self, m, d):
        # Separate the screw cylinder from the other geom's bounding box.
        # The shortest such translation bounds the depth. Allow 0.1 mm
        # for collision tolerances and the extra samples from multiccd.
        margin = .0001
        for i in np.flatnonzero(d.contact.dist < -margin):
            a, b = d.contact.geom[i]
            if a not in self.cylinders and b not in self.cylinders:
                continue
            screw, other = (a, b) if a in self.cylinders else (b, a)
            axes = d.geom_xmat[other].reshape(3, 3).T
            center, half_size = m.geom_aabb[other].reshape(2, 3)
            offset = axes @ (d.geom_xpos[screw] - d.geom_xpos[other]) - center
            direction = axes @ d.geom_xmat[screw].reshape(3, 3)[:, 2]
            radius, half_length = m.geom_size[screw, :2]
            extent = half_length*abs(direction) + radius*np.sqrt(np.maximum(0., 1.-direction**2))
            bound = np.min(extent + half_size - abs(offset))
            if -d.contact.dist[i] > bound + margin:
                return True
        return False

    def __call__(self, m, d):
        if abs(self.screw[0]-self.hole[0]) > .035 or abs(self.screw[1]-self.hole[1]) > .035:
            mj.mj_step(m, d)
            return
        return checked_step(m, d, self, "invalid_screw_contact")


class Monitor(FaultMonitor):
    samples = ("sample/small", "sample/large")

    def __init__(self, m, d, task, seed):
        super().__init__()
        self.m, self.d = m,d
        self.key = task.split(".")[1]
        self.spec = SCREWS[self.key]
        self.threads = {k:Threads(self,thread_spec(s)) for k,s in SCREWS.items()}
        self.thread = self.threads[self.key]
        self.screw = d.body("screw/"+self.key)
        self.driver = d.body("driver/"+self.key)
        self.seat = m.geom(f"thread/{self.key}/seat").id
        self.receiver = m.body(f"thread/{self.key}").pos.copy()
        self.fork = d.body("fork")
        self.post = d.body("pedestal")
        self.jaws = {m.geom(f"tweezer/{kind}/{part}_{side}").id: (kind, side, part)
                     for kind in JAW_KINDS for side in ("L", "R") for part in ("tip", "taper")}
        self.tools = {}
        self.selected = {}
        self.touched = {}
        for group, candidates in (("screw",SCREWS),("driver",SCREWS),("tweezer",JAW_KINDS)):
            self.selected[group] = []
            self.touched[group] = []
            for item in candidates:
                b = d.body(group+"/"+item)
                self.tools[(group,item)] = (b,b.xipos[2])
        tool_roots = {b.id:key for key,(b,_) in self.tools.items()}
        self.candidates = {g:tool_roots[b] for g,b in enumerate(m.body_rootid[m.geom_bodyid])
                           if b in tool_roots}
        digits = ("thumb","index","middle","ring","pinky")
        fingers = [i for i in range(m.nbody) if any("_"+j+"_" in m.body(i).name for j in digits)]
        self.selector = np.isin(m.geom_bodyid,fingers)
        self.selector[list(self.jaws)] = True
        self.force = np.zeros(6)
        self.milestones = []
        self.grip = None
        self.lifted_by = set()
        self.in_socket = False
        self.turns = self.driven = self.last_yaw = self.depth_mm = 0.
        self.clamp = self.torque = self.peak = self.fork_force = self.dwell = 0.
        self.tightened = False
        self.success = False

    def mark(self, milestone):
        if milestone not in self.milestones:
            self.milestones.append(milestone)

    def acknowledge(self):
        if "cross_threaded" in self.pending_faults:
            # A crooked start never engages the weld. The next start must
            # still pass the angular and alignment checks in Threads.update().
            self.thread.crossed = None
        if "screw_off_bench" in self.pending_faults:
            self.lifted_by.clear()
            self.grip = None
            if self.key in self.selected["screw"]:
                self.selected["screw"].remove(self.key)
            self.tightened = self.success = False
            self.driven = self.dwell = 0.
            self.milestones[:] = [event for event in self.milestones
                                  if event in ("driver_lifted", "tweezer_lifted")]
        super().acknowledge()

    def contacts(self):
        """Both jaws must exert opposing positive normal forces on the target screw."""
        m,d = self.m,self.d
        self.clamp = self.fork_force = 0.
        normals = {}
        ids = d.contact.geom
        contacts, sides = np.nonzero(self.selector[ids])
        for i,j in zip(contacts,sides):
            candidate = self.candidates.get(ids[i,1-j])
            if candidate and d.contact[i].dist<=0:
                group,key = candidate
                if (group=="screw" or ids[i,j] not in self.jaws) and key not in self.touched[group]:
                    self.touched[group].append(key)
        body = m.geom_bodyid[ids]
        interesting = np.any((ids==self.seat)|(body==self.screw.id),axis=1)
        if self.key=="post":
            interesting |= np.any(body==self.fork.id,axis=1) & np.any(body==self.post.id,axis=1)
        for i in np.flatnonzero(interesting):
            mj.mj_contactForce(m,d,i,self.force)
            normal = float(self.force[0])
            if self.seat in ids[i]:
                self.clamp += normal
            elif self.screw.id in body[i]:
                j = int(body[i,0]==self.screw.id)
                jaw = self.jaws.get(ids[i,j])
                if jaw and normal>.0005:
                    kind, side, part = jaw
                    direction = d.contact[i].frame[:3]*(1-2*j)
                    normals.setdefault((kind, side), []).append((part, direction))
            else:
                self.fork_force += normal
        # Several contacts can share a jaw. Check all opposing pairs, keeping
        # the tip milestone when both tips support the screw.
        for kind in JAW_KINDS:
            left = normals.get((kind, "L"), ())
            right = normals.get((kind, "R"), ())
            opposed = False
            for part_l, axis_l in left:
                for part_r, axis_r in right:
                    if axis_l @ axis_r < -.4:
                        if part_l == part_r == "tip":
                            self.mark("opposed_tip_contact")
                            return kind
                        opposed = True
            if opposed:
                self.mark("opposed_jaw_contact")
                return kind
        return None

    def update(self, dt):
        for th in self.threads.values():
            th.update()
        if self.thread.crossed:
            self.fault("cross_threaded", recoverable=True)
        self.check_drop("screw_off_bench", self.screw.xpos[2], TOP*.001-.045, TOP*.001)

        for (group,key),(b,z0) in self.tools.items():
            if b.xipos[2]>z0+.012 and key not in self.selected[group]:
                self.selected[group].append(key)
                if group=="tweezer" or key==self.key:
                    self.mark(group+"_lifted")

        grip = self.contacts()
        delta = self.screw.xpos-self.receiver
        at_target = np.linalg.norm(delta[:2])<.002 and abs(delta[2])<.008
        if grip:
            self.grip = grip
            if self.screw.xipos[2] > self.tools["screw",self.key][1]+.012:
                self.lifted_by.add(grip)
            if grip in self.lifted_by and at_target:
                self.mark("delivered_with_tweezers")

        engaged = self.thread.engaged is not None
        turns = float(self.d.joint("thread/"+self.key+"/angle").qpos[0])/math.tau if engaged else 0.
        keyed, self.depth_mm = socket_fit(self.spec,self.screw,self.driver)
        yaw = math.atan2(self.driver.xmat[3],self.driver.xmat[0])
        clockwise = math.remainder(self.last_yaw-yaw,math.tau)/math.tau
        if keyed:
            self.mark("matching_driver_inserted")
        if engaged:
            self.mark("thread_engaged")
            if keyed and self.in_socket:
                self.driven += min(turns-self.turns,clockwise)
            self.driven = max(0.,min(self.driven,turns))
        else:
            self.driven = 0.
            self.tightened = False
        self.last_yaw, self.in_socket, self.turns = yaw, keyed, turns

        self.torque = self.clamp*.00020*self.spec.diameter
        self.peak = max(self.peak,self.torque)
        seated = engaged and turns*self.spec.pitch >= self.spec.travel-.06
        if seated and keyed and self.driven>=1. and self.torque>=self.spec.torque:
            self.tightened = True
            self.mark("tightened_with_driver")

        if self.key=="post":
            installed = (self.key in self.selected["screw"] and self.post.xmat[8]>.999 and
                         np.linalg.norm(self.post.xpos-self.fork.xpos-
                                        self.fork.xmat.reshape(3,3)[:,1]*POST_Y*.001)<.0015 and
                         self.fork_force>2.)
        else:
            installed = "delivered_with_tweezers" in self.milestones
        clear = (np.linalg.norm(self.driver.xpos-self.screw.xpos)>.015 and
                 all(np.linalg.norm(self.tools["tweezer",k][0].xpos-self.screw.xpos)>.012
                     for k in JAW_KINDS))
        stable = (installed and seated and self.tightened and clear and not self.failure and
                  self.torque>=self.spec.torque*.70)
        self.dwell = self.dwell+dt if stable else 0.
        self.success = self.dwell>=.20
        if self.success:
            self.mark("preload_held_after_withdrawal")

    def score(self):
        return dict(success=bool(self.success),failure=self.failure,milestones=self.milestones.copy(),
                    touched={k:list(v) for k,v in self.touched.items()},
                    lifted={k:list(v) for k,v in self.selected.items()},tweezer_grip=self.grip,
                    thread=self.spec.thread,tool_flats_mm=self.spec.key,
                    thread_engaged=self.thread.engaged is not None,
                    turns=round(self.turns,3),turns_to_seat=round(self.spec.travel/self.spec.pitch,3),
                    driven_turns=round(self.driven,3),keyed=self.in_socket,
                    clamp_N=round(self.clamp,2),post_bearing_N=round(self.fork_force,2),
                    torque_Nm=round(self.torque,4),peak_torque_Nm=round(self.peak,4),
                    required_torque_Nm=self.spec.torque)

    def display(self):
        return {}
