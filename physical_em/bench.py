"""Holder preparation by mobile YAM-7 Duo. One physical world and clock."""
from math import degrees, acos, hypot
from xml.etree.ElementTree import SubElement

import mujoco as mj
import numpy as np

from mobile_lab.faults import FaultMonitor
from mobile_lab.contacts import checked_step
from mobile_lab.room import bench as worktop
from . import _bench_model as g

GRIP_RULE = (
    " The grid must rise more than 3 mm above its starting height with opposed "
    "point loads of at least 20 µN and hand loads of at least 5 mN on both "
    "tweezer leaves for 30 ms. A bilateral pinch above 0.5 N crushes the "
    "grid. The final placement must hold for 100 ms with both tools clear."
)

GOALS = {
    "tem_bench.st_load": "Load the copper grid from its box into the single-tilt holder with the tweezers. Secure it under the closed clamp and leave the tools clear.",
    "tem_bench.st_unload": "Return the grid from the single-tilt holder to a slot in its box with the tweezers. Leave the clamp closed and the tools clear.",
    "tem_bench.dt_load": "Load the copper grid from its box into the double-tilt holder with the tweezers. Secure the grid with the spacer and clip. Leave the tools clear.",
    "tem_bench.dt_unload": "Remove the clip and spacer from the double-tilt holder and return them to the tray. Return the grid to a slot in its box with the tweezers. Leave the tools clear.",
}
GOALS = {key:goal+GRIP_RULE for key,goal in GOALS.items()}


def build(root, task, seed):
    from .tem import enclosure
    enclosure(root)
    table = worktop(root.find("worldbody"), -1.875, -.55, 1.15, .50, .90)
    table.set("name", "prep/table")
    table.find("geom").set("name", "prep/worktop")
    g.prep(root, task)
    root.find("option").set("ccd_tolerance", "1e-11")
    return (-1.62, -1.38, 0.)


def decorate(root, task, seed):
    from .tem import decorate as illuminate
    illuminate(root,task,seed)
    SubElement(root.find("worldbody"),"light",pos="-1.41 -.42 1.77",
               dir="-.30 -.30 -.80",diffuse=".50 .49 .47",cutoff="63",castshadow="false")
    return {}


def macro(title, point, offset, lens):
    return dict(title=title,eye=g.world(np.asarray(point)+offset).tolist(),
                target=g.world(point).tolist(),lens=lens,fstop=0,hide_robot=True)


def shots(m, d, task, seed):
    single = ".st_" in task
    views = {
        "room": macro("TEAM 0.5 and loading bench",(-450,1400,320),(2000,690,550),20),
        "bench": macro("Sample preparation bench",(-65,0,38),(575,390,355),45),
        "holder": macro("Holder in its cradle",(-91,0,54),(188,262,220),49),
        "seat": macro("Specimen seat",g.SEAT,(7.5,2.4,14),76),
        "box": macro("Copper grid storage box",(-24,70,5),(117,69,106),58),
        "slot": macro("Open diamond slots",g.SLOT,(9.,4.,6.),54),
        "tweezers": macro("Fine spring tweezers",g.PARK["tweezers"]+(0,54,0),(172,43,104),56),
        "points": macro("Steel points",g.PARK["tweezers"],(4.,-14.,9.),58),
        "pin": macro("Release pin",g.PARK["pin"]+(0,53,0),(157,-41,89),53),
    }
    if single:
        views["clamp"] = macro("Lever and retaining ring",(-15.,0,59),(40,52,46),67)
        views["socket"] = macro("Opening in the lever",g.SEAT+(-24.6,0,2.2),(11.,-1.,2.),90)
    else:
        views["latch"] = macro("Clip catch and spring leaf",g.SEAT+(1.62,0,.3),(-4.,-6.,7.),98)
        views["tray"] = macro("Spacer and clip wells",(4,-43,10),(24.,-5.,37.),72)
    return views


class Step:
    """Preserve the 1 ms control interval, refining close work to 10–100 µs.

    The narrow phase needs millimeter tools localized to much less than
    the thickness of a copper grid. Substeps include the entire robot.
    """
    adaptive = True
    impact = True

    def __init__(self, m, d, monitor):
        m.opt.ccd_tolerance = 1e-11
        self.monitor = monitor
        self.fine = [m.body(name).id for name in monitor.samples]
        self.points = [m.body("prep/"+key).id for key in ("jaw_L","jaw_R","pin")]
        self.speed = [m.joint(name).dofadr[0]+2 for name in monitor.samples]
        self.lever = d.joint("prep/clamp") if monitor.single else None
        self.seat = g.world(g.SEAT)
        self.socket = g.world(g.SEAT+(-25.,0.,2.2))
        self.fixed = np.array([self.seat,self.socket])
        self.catch = g.world(g.SEAT+(1.60,-.14,.32))
        self.limits = np.full(m.ngeom,np.inf)
        self.limits[np.isin(monitor.gids,(SPACER,CLIP))] = .00012
        self.set_grid_limit(5.)
        self.retries = 0
        self.probe = mj.MjData(m)
        self.state_kind = mj.mjtState.mjSTATE_INTEGRATION
        self.start = np.empty(mj.mj_stateSize(m,self.state_kind))
        self.micro = np.flatnonzero((m.geom_priority>=3) & (m.geom_solref[:,0]==.0002))

    def set_grid_limit(self, microns):
        """Earlier recordings allow compression up to the full grid thickness."""
        if microns is None:
            microns = g.GRID_T * 1000.
        if not 0. < microns <= g.GRID_T * 1000.:
            raise ValueError("Grid overlap limit exceeds the physical thickness or is nonpositive")
        self.grid_limit_um = microns
        self.grid_limit = microns / 1_000_000.
        self.limits[self.monitor.gids == GRID] = self.grid_limit

    def impossible_contact(self,m,d):
        deep = d.contact.dist < -self.grid_limit
        if not deep.any():
            return False
        limits = self.limits[d.contact.geom[deep]]
        return np.any(-d.contact.dist[deep,None]>limits)

    def __call__(self,m,d):
        dt = m.opt.timestep
        points = d.xpos[self.points]
        targets = np.concatenate((d.xpos[self.fine],self.fixed))
        near = np.max(abs(points[:,None]-targets[None,:]),axis=2).min()<.006
        moving = abs(d.qvel[self.speed]).max()>.002
        count = 10 if near or moving or d.time<.020 else 1
        # Keep the ring's loaded contact resolved even with both tools away.
        if count==1 and self.lever is not None and np.max(abs(targets[0]-self.seat))<.003:
            count = 2
        if self.lever is not None and self.lever.qpos[0]<.015 and self.lever.qvel[0]<-.15:
            count = 40
        if near and not self.monitor.single and np.max(abs(points-self.catch),axis=1).min()<.00085:
            count = 100
        if not self.adaptive:
            return self.interval(m,d,dt,count)
        mj.mj_getState(m,d,self.start,self.state_kind)
        reason = self.interval(m,d,dt,count)
        if not reason:
            return None
        # Re-solve the entire uncommitted millisecond, including the robot
        # and tools. Try refining time alone before refining the response
        # of the fine contacts. Geometry, force limits and friction persist.
        original = m.geom_solref[self.micro].copy()
        finer = max(40,count*2)
        tries = ((finer,None),(finer,2*dt/finer),(200,2*dt/200),(1000,2*dt/1000))
        if self.impact:
            tries = (tries[0],(max(100,2*finer),None),*tries[1:])
        try:
            for steps,response in tries:
                mj.mj_setState(m,d,self.start,self.state_kind)
                d.warning.number[:] = 0
                if response is not None:
                    tau = np.minimum(original[:,0],response)
                    m.geom_solref[self.micro,0] = tau
                    if self.impact:
                        # MuJoCo uses k proportional to 1/(tau*zeta)^2 and
                        # b proportional to 1/tau. Hold k/b constant to
                        # keep the separation speed for a given compression
                        # bounded as we resolve a shorter impact.
                        ratio = np.sqrt(original[:,0]/tau)
                        m.geom_solref[self.micro,1] = original[:,1]*ratio
                self.retries += 1
                reason = self.interval(m,d,dt,steps)
                if not reason:
                    return None
            return reason
        finally:
            m.geom_solref[self.micro] = original

    def interval(self,m,d,dt,count):
        mon = self.monitor
        # Discard events, peaks and grasp dwell from every rejected solve.
        prior = vars(mon).copy()
        prior.update(history=mon.history.copy(),pending_faults=mon.pending_faults.copy(),
                     _permanent=mon._permanent.copy())
        m.opt.timestep = dt/count
        try:
            for _ in range(count):
                reason = checked_step(m,d,self,"invalid_specimen_contact")
                if reason or d.warning.number.any():
                    vars(mon).update(prior)
                    return reason or "numerical_interruption"
                mon.contacts()
            if self.adaptive:
                # step2 advances qpos, but d.contact describes the preceding
                # force solve. Check the commit boundary on a separate data
                # object, leaving those force readings and warm starts intact.
                self.probe.qpos[:] = d.qpos
                mj.mj_kinematics(m,self.probe)
                mj.mj_collision(m,self.probe)
                if self.impossible_contact(m,self.probe):
                    vars(mon).update(prior)
                    return "invalid_specimen_contact"
        finally:
            m.opt.timestep = dt


# Contact role indices let the solver's normal forces be reduced at every
# physical tick without iterating the individual manifolds in Python.
OTHER, GRID, SPACER, CLIP, LEFT, RIGHT, LGRIP, RGRIP, HAND, PIN, LOCK, SEAT, BOX = range(13)
ROLES = 13


def contact_roles(m):
    by_body = {"grid":GRID,"spacer":SPACER,"clip":CLIP,"jaw_L":LGRIP,"jaw_R":RGRIP,
               "holder":SEAT,"clamp":LOCK,"latch":LOCK,"box":BOX}
    by_geom = {"prep/tip_L":LEFT,"prep/tip_R":RIGHT,"prep/pin_point":PIN}
    ids = np.zeros(m.ngeom,dtype=int)
    for idx in range(m.ngeom):
        body = m.body(m.geom_bodyid[idx]).name
        if body.startswith("prep/"):
            name = m.geom(idx).name
            if name.startswith("prep/tip_"):
                name = name[:10]
            ids[idx] = by_geom.get(name,by_body.get(body[5:],OTHER))
        elif body.startswith(("left_","right_")) and body.split("_")[1] in (
                "hand","thumb","index","middle","ring","pinky"):
            ids[idx] = HAND
    return ids


class Monitor(FaultMonitor):
    """Qualify the transfer from opposed point loads and final geometry."""
    def __init__(self,m,d,task,seed):
        super().__init__()
        self.m, self.d = m,d
        self.single = ".st_" in task
        self.loading = task.endswith("_load")
        self.parts = ["grid"] if self.single else ["grid","spacer","clip"]
        self.samples = ["prep/"+key for key in self.parts]
        self.gids = contact_roles(m)
        self.robot = HAND in self.gids
        self.grid = d.body("prep/grid")
        self.home_height = float(self.grid.xpos[2])
        self.normals = np.zeros((ROLES,ROLES))
        self.held_time = 0.
        self.opposed = False
        self.grip_peak = 0.
        self.press_peak = 0.
        self.max_depth = 0.
        self.hold_peak = 0.
        self.high = 0.
        self.clamp_peak = 0.
        self.latch_peak = 0.
        self.dwell = 0.
        self.lifted = False
        self.lock_touched = False
        self.latch = None if self.single else d.joint("prep/latch")
        self.history = []
        self.checks = {}
        self.readings = {}
        self.update(0.)

    def mark(self,event):
        if event not in self.history:
            self.history.append(event)

    def contacts(self):
        d = self.d
        roles = self.gids[d.contact.geom]
        # For an elliptic cone the first constraint row is the normal.
        address = d.contact.efc_address
        active = address>=0
        a,b = roles[active].T
        ids = a*ROLES+b
        force = d.efc_force[address[active]]
        totals = np.bincount(ids,weights=force,minlength=ROLES**2).reshape(ROLES,ROLES)
        self.normals = totals+totals.T
        n = self.normals
        grip = min(n[GRID,LEFT],n[GRID,RIGHT])
        self.grip_peak = max(self.grip_peak,grip)
        self.opposed = False
        if grip>=2e-5:
            axis = d.body("prep/tweezers").xmat[::3]
            toward = (d.contact.frame[active,:3] @ axis) * np.where(a==GRID,-1,1)
            on_grid = ((a==GRID)|(b==GRID)) & (force>1e-6)
            point = np.where(a==GRID,b,a)
            self.opposed = (np.any(on_grid & (point==LEFT) & (toward>.65))
                            and np.any(on_grid & (point==RIGHT) & (toward<-.65)))
        if grip>.50:
            self.fault("grid_crushed")
        sample = (roles==GRID).any(axis=1)
        depth = -d.contact.dist[sample].min(initial=0.)
        self.max_depth = max(self.max_depth,depth)
        if depth>g.GRID_T*.001:
            self.fault("grid_interpenetration")
        self.lock_touched |= n[LOCK,PIN]+n[LOCK,LEFT]+n[LOCK,RIGHT]>1e-5
        self.press_peak = max(self.press_peak,n[CLIP,LOCK])
        if self.latch is not None:
            self.latch_peak = max(self.latch_peak,float(self.latch.qpos[0])*1000)
        hand = min(n[HAND,LGRIP],n[HAND,RGRIP])
        pinched = self.opposed and (not self.robot or hand>=.005)
        rise = 1000*(float(self.grid.xpos[2])-self.home_height)
        self.high = max(self.high,rise)
        if pinched:
            self.mark("grid_gripped")
        self.held_time = self.held_time+self.m.opt.timestep if pinched and rise>3. else 0.
        self.hold_peak = max(self.hold_peak,self.held_time)
        if self.held_time>=.03:
            self.lifted = True
            self.mark("grid_lifted")

    def position(self, key):
        body = self.d.body("prep/"+key)
        p = (body.xpos-g.ORIGIN)*1000
        return np.array([-p[1],p[0],p[2]])

    def angle(self,key):
        normal = self.d.body("prep/"+key).xmat[8]
        return degrees(acos(min(1.,abs(normal))))

    def update(self,dt):
        p = self.position("grid")
        u,v,z = p-g.SEAT
        tilt = self.angle("grid")
        n = self.normals
        hand = min(n[HAND,LGRIP],n[HAND,RGRIP])
        grip = min(n[GRID,LEFT],n[GRID,RIGHT])
        pinched = self.opposed and (not self.robot or hand>=.005)
        in_box = (abs(p[0])<.5 and abs(p[1]-70)<13.2 and
                  abs((p[1]-70+3.25)%6.5-3.25)<.24 and abs(p[2]-5.525)<.16 and tilt>70)
        seated = (hypot(u,v)<(.265 if self.single else .14) and tilt<1.5 and
                  abs(z-(.06 if self.single else -.02))<.015)
        destination = seated if self.loading else in_box
        nearby = np.linalg.norm(p-g.SEAT)<3. or (abs(p[0])<1. and abs(p[1]-70)<14. and p[2]<8.5)
        if self.lifted and not pinched and not nearby and n[GRID,OTHER]>1e-6:
            self.fault("grid_dropped",recoverable=True)
            self.lifted = False
        for key in self.parts:
            self.check_drop(key+"_fell_off_bench",self.position(key)[2],-15.,0.)
        self.readings = dict(grid_height_mm=round(float(p[2]),4),grid_offset_mm=round(hypot(u,v),4),
                             grid_tilt_deg=round(tilt,3),pinch_N=round(float(grip),7),
                             hand_grip_N=round(float(hand),5),peak_pinch_N=round(float(self.grip_peak),6),
                             peak_lift_mm=round(float(self.high),3),peak_hold_s=round(self.hold_peak,3),
                             max_grid_overlap_um=round(float(self.max_depth)*1e6,2))
        self.checks = {"grid_lifted":self.lifted,
                       "grid_seated" if self.loading else "grid_in_box":bool(destination)}
        if self.single:
            angle = degrees(self.d.joint("prep/clamp").qpos[0])
            self.clamp_peak = max(angle,self.clamp_peak)
            self.readings.update(clamp_deg=round(angle,3),peak_clamp_deg=round(self.clamp_peak,2),
                                 clamp_force_N=round(float(n[LOCK,GRID]),7))
            self.checks.update(clamp_opened=self.clamp_peak>=12. and self.lock_touched,
                               clamp_closed=abs(angle)<.06 and (not self.loading or n[LOCK,GRID]>1e-5))
        else:
            self.clip_checks()
        clear = True
        for key in ("jaw_L","jaw_R","pin"):
            point = self.position(key)
            clear &= np.linalg.norm(point-g.SEAT)>8 and np.linalg.norm(point-p)>5
        self.checks["tools_clear"] = bool(clear)
        for key,value in self.checks.items():
            if value and key!="tools_clear" and (key!="clamp_closed" or self.checks["clamp_opened"]):
                self.mark(key)
        self.checks = {key:bool(value) for key,value in self.checks.items()}
        self.dwell = self.dwell+dt if all(self.checks.values()) and not self.failure else 0.

    def clip_checks(self):
        travel = float(self.latch.qpos[0])*1000
        self.readings.update(latch_mm=round(travel,4),peak_latch_mm=round(self.latch_peak,4),
                             peak_clip_load_N=round(float(self.press_peak),6))
        if self.loading:
            u,v,z = self.position("spacer")-g.SEAT
            self.checks["spacer_seated"] = hypot(u,v)<.16 and abs(z-.05)<.02 and self.angle("spacer")<2.
            u,v,z = self.position("clip")-g.SEAT
            # Leading tab faces the release catch. Rear tabs face the
            # two undercuts. A loose clip lying on the cup fails.
            self.checks["clip_latched"] = (hypot(u,v)<.115 and abs(z-.17)<.040
                                           and self.angle("clip")<3. and travel<.07
                                           and self.latch_peak>.065 and self.press_peak>.01
                                           and self.claws_captured(travel))
        else:
            for key in ("clip","spacer"):
                p = self.position(key)
                self.checks[key+"_in_tray"] = any(hypot(*(p-home)[:2])<2.5 and abs(p[2]-home[2])<.25
                                                   for home in g.TRAY.values())
            self.checks["clip_released"] = self.latch_peak>.065 and self.lock_touched

    def claws_captured(self,travel):
        for angle in (0,130,-130):
            claw = self.d.geom("prep/claw"+str(angle))
            end = claw.xpos+claw.xmat[::3]*.0002
            x,y,z = g.TURN.inv().apply(end-g.ORIGIN)*1000-g.SEAT
            if angle==0:
                if x<1.58+travel or y<-.57 or y>.29 or z>.185:
                    return False
            elif hypot(x,y)<1.635 or z>.30 or not 104<abs(degrees(np.arctan2(y,x)))<144:
                return False
        return True

    def score(self):
        return dict(success=bool(self.dwell>=.10 and not self.failure),failure=self.failure,
                    checks=self.checks.copy(),milestones=self.history.copy(),**self.readings)

    def display(self):
        return {}
