"""State and measurements for the four active fabrication instruments."""
import math

import mujoco as mj
import numpy as np
from scipy.spatial.transform import Rotation

from .stations import SPIN, point
from .contacts import checked_step


class Device:
    def __init__(self,env):
        self.env = env
        self.m,self.d = env.m,env.d
        self.sample = env.sample
        self.down=set()

    def press(self,key):
        depth=self.q(key)
        if depth < .0008:
            self.down.discard(key)
        if depth < .002 or key in self.down:
            return False
        self.down.add(key)
        return True

    def q(self,joint):
        return float(self.d.joint(joint).qpos[0])

    def lock(self,name,active,at=0.):
        i=self.m.equality(name).id
        self.m.eq_data[i,0]=at
        self.d.eq_active[i]=active

    def on_seat(self,name,tolerance):
        i=self.m.geom(name).id
        return (i in self.env.contact and self.sample.xmat[8]>.997 and
                np.linalg.norm(self.sample.xpos[:2]-self.d.geom_xpos[i,:2]) < tolerance)


class Plates(Device):
    def __init__(self,env):
        super().__init__(env)
        self.angles = [self.d.joint(f"plate/dial{i+1}").qpos for i in range(4)]
        self.surface=np.full(4,24.)
        self.setpoint=self.surface.copy()
        self.capacity=np.array([1050,1050,1650,1050])
        self.watts=np.array([1400,1400,1800,1400])
        self.loss=np.array([2.8,2.8,3.7,2.8])
        self.temperature=24.
        self.at_temp=0.
        self.best=0.

    def update(self,dt,eligible):
        self.setpoint = 24+80*np.clip(np.asarray(self.angles).ravel(),0,4.7)
        passive = self.loss*(self.surface-24)
        demand = self.capacity*(self.setpoint-self.surface)/3 + passive
        heat = np.maximum(0,np.minimum(demand,self.watts))
        self.surface += (heat-passive)*dt/self.capacity
        seated=next((i for i in range(4) if self.on_seat(f"bake{i}",.018 if self.env.wafer else .005)),None)
        target = 24. if seated is None else self.surface[seated]
        tau = 12 if seated is None else (3. if self.env.wafer else .8)
        self.temperature += (target-self.temperature)*(-math.expm1(-dt/tau))
        if seated is not None and eligible:
            self.env.mark("on_hotplate")
        good=(eligible and seated is not None and abs(self.temperature-90)<=2 and abs(target-90)<=2)
        self.at_temp=self.at_temp+dt if good else 0.
        self.best=max(self.best,self.at_temp)
        if self.at_temp>=60-1e-8:
            self.env.mark("baked")

    def display(self):
        return dict(surface_C=self.surface.round(1).tolist(), set_C=self.setpoint.round(1).tolist())


class WaferStep:
    def __init__(self, model):
        self.wafer = model.geom("sample_surface").id
        assert model.geom_type[self.wafer] == mj.mjtGeom.mjGEOM_CYLINDER
        self.retries = 0

    def depth_bound(self, m, d, other):
        # A translation separating the projections of the two solids also
        # separates the solids. Try the three fixture axes and the wafer normal.
        axes = d.geom_xmat[other].reshape(3, 3).T
        center, half_size = m.geom_aabb[other].reshape(2, 3)
        offset = axes @ (d.geom_xpos[self.wafer] - d.geom_xpos[other]) - center
        normal = axes @ d.geom_xmat[self.wafer, 2::3]
        radius, half_height = m.geom_size[self.wafer, :2]
        span = half_height * abs(normal) + radius * np.sqrt(np.maximum(0., 1. - normal**2))
        fixture_bound = np.min(span + half_size - abs(offset))

        # Along the wafer normal, use exact axial support for another cylinder.
        if m.geom_type[other] == mj.mjtGeom.mjGEOM_CYLINDER:
            radius, length = m.geom_size[other, :2]
            extent = radius * np.hypot(normal[0], normal[1]) + length * abs(normal[2])
        else:
            extent = half_size @ abs(normal)
        return min(fixture_bound, half_height + extent - abs(offset @ normal))

    def impossible_contact(self, model, data):
        margin = .0001
        for i in np.flatnonzero(data.contact.dist < -margin):
            a, b = data.contact.geom[i]
            if self.wafer != a and self.wafer != b:
                continue
            other = b if a == self.wafer else a
            if model.geom_type[other] == mj.mjtGeom.mjGEOM_PLANE:
                continue
            if -data.contact.dist[i] > self.depth_bound(model, data, other) + margin:
                return True
        return False

    def __call__(self, model, data):
        return checked_step(model, data, self, "invalid_wafer_contact")


class Xetch(Device):
    def __init__(self,env):
        super().__init__(env)
        self.pressure = 101.3
        self.pump = self.running = False
        self.progress = 0.

    def update(self,dt,eligible):
        hood,lid,boom=(self.q("x/"+j) for j in ("hood","viewport","boom"))
        if self.press("x/pump_btn") and not self.running and (self.pump or lid<.005):
            self.pump=not self.pump
        self.pressure += ((.8 if self.pump else 101.3)-self.pressure)*(-math.expm1(-dt/.7))
        inspecting=boom>.002
        self.lock("x/lock_hood",self.running or inspecting or lid>.012,0 if self.running else .39)
        self.lock("x/lock_viewport",inspecting or hood<.387 or self.pump or self.pressure<101.,
                  1.66 if inspecting else 0.)
        self.lock("x/lock_boom",hood<.387 or lid<1.65)
        seated=self.on_seat("etch_seat",.003)
        if lid>1.15:
            self.env.mark("chamber_open")
        if seated and eligible:
            self.env.mark("wafer_in_chamber")
        ready = eligible and seated and self.pump and self.pressure<2 and lid<.008 and hood<.004
        if self.press("etch_key") and ready and not self.running:
            self.running=True
            self.progress=0.
        if self.running:
            if not ready:
                self.progress=0.
                self.running=False
            else:
                self.progress+=dt
                if self.progress>=30-1e-8:
                    self.env.mark("etched")
                    self.running=False
        if "etched" in self.env.milestones and not seated and self.sample.xpos[2]>1.12:
            supported = any(self.env.tool_geoms[i] for i in self.env.contact)
            if lid>1.15 and supported:
                self.env.mark("unloaded")

    def display(self):
        return dict(pump=self.pump,kPa=round(self.pressure,1),cycle_s=round(self.progress,1),
                    etching=self.running)


class Aligner(Device):
    def __init__(self,env):
        super().__init__(env)
        self.closing = self.hold = self.running = self.stopped = False
        self.progress = self.pressure = self.force = 0.
        self.platen=self.m.body("mla/stage_y").id

    def update(self,dt):
        if self.press("mla/stop_btn"):
            self.stopped=True
        if self.q("mla/release_stop")>.52:
            self.stopped=False
        self.lock("mla/lock_stop_btn",self.stopped,.0045)
        if self.press("mla/window_btn") and not self.running and not self.stopped:
            self.closing=not self.closing
        if self.press("mla/vacuum_btn") and not self.running and not self.stopped:
            self.hold=not self.hold
        closed=self.q("mla/sash")>=.641
        parked=max(abs(self.q("mla/stage_"+j)) for j in "xy")<.0003
        writing=min(self.q("mla/stage_"+j) for j in "xy")>.1495
        self.lock("mla/lock_sash",not parked,.642)
        for j in ("stage_x","stage_y","sash"):
            if j=="sash":
                target=.642 if self.closing or not parked else 0.
                speed=.14
            else:
                self.lock("mla/lock_"+j,not closed and parked)
                target=.15 if self.closing and closed else 0.
                speed=.054
            drive = self.d.actuator("mla/"+j+"_drive").ctrl
            if not self.stopped:
                drive[0] += min(max(-speed*dt,target-drive[0]),speed*dt)
        seat=self.d.site("mla/chuck_center").xpos
        relative=self.sample.xmat.reshape(3,3).T@(seat-self.sample.xpos)
        touching=any(self.m.geom_bodyid[g]==self.platen for g in self.env.contact)
        covered=(touching and self.sample.xmat[8]>.9999 and
                 abs(relative[2]+.00027)<.00010 and max(abs(relative[:2]))+.0015<=.005)
        if covered:
            self.env.mark("chip_on_MLA")
        target=-60. if covered and self.hold else 0.
        self.pressure+=(target-self.pressure)*(-math.expm1(-dt/.12))
        force=self.pressure*1e3*math.pi*.0015**2 if covered else 0.
        self.d.xfrc_applied[self.sample.id,2] += force-self.force
        self.force=force
        ready=covered and self.pressure< -48 and closed and writing and not self.stopped
        if self.press("write_key") and ready:
            self.running=True
            self.progress=0.
        if self.running:
            if not ready:
                self.running=False
                self.progress=0.
            else:
                self.progress+=dt
                if self.progress>=10-1e-8:
                    self.running=False
                    self.env.mark("exposed")

    def display(self):
        return dict(vacuum=self.hold,kPa=round(self.pressure,1),exposing=self.running,
                    exposure_s=round(self.progress,1),stop=self.stopped)


class CoaterStep:
    def __init__(self, model):
        self.lid = model.geom("spin/lid__Lid_disc").id
        self.walls = {i for i in range(model.ngeom)
                      if model.geom(i).name.startswith("spin/base__Bowl_wall")}
        self.retries = 0

    def impossible_contact(self, model, data):
        margin = .0001
        for i in np.flatnonzero(data.contact.dist < -margin):
            a, b = data.contact.geom[i]
            if self.lid != a and self.lid != b:
                continue
            wall = b if a == self.lid else a
            if wall not in self.walls:
                continue
            # Moving the disc along the wall normal until the two axial
            # intervals clear is sufficient to separate the two solids.
            normal = data.geom_xmat[wall, 2::3]
            axis = data.geom_xmat[self.lid, 2::3]
            cosine = abs(normal @ axis)
            radius, half_length = model.geom_size[self.lid, :2]
            extent = half_length * cosine + radius * np.sqrt(max(0., 1. - cosine**2))
            offset = normal @ (data.geom_xpos[self.lid] - data.geom_xpos[wall])
            bound = extent + model.geom_size[wall, 2] - abs(offset)
            if -data.contact.dist[i] > bound + margin:
                return True
        return False

    def __call__(self, model, data):
        return checked_step(model, data, self, "invalid_coater_contact")


class Coater(Device):
    """Measured seal transform, overload release and a single-use dispensing stroke."""
    def __init__(self,env):
        super().__init__(env)
        self.pressure=self.received=self.dispensed=self.at_speed=0.
        self.hold=self.locked=False
        self.chuck=self.d.body("spin/chuck")
        self.port=self.m.geom("vac_port").id
        self.seal=self.m.equality("vac_seal").id
        self.program=None
        self.drops=[]
        self.rpm=0.

    def clamp(self,on):
        if on:
            inv=self.chuck.xmat.reshape(3,3).T
            self.m.eq_data[self.seal,3:6]=inv@(self.sample.xpos-self.chuck.xpos)
            rel=Rotation.from_matrix(inv@self.sample.xmat.reshape(3,3))
            self.m.eq_data[self.seal,6:10]=np.roll(rel.as_quat(),1)
        self.d.eq_active[self.seal]=on
        self.m.geom_contype[self.port]=int(not on)
        self.m.geom_conaffinity[self.port]=int(not on)
        self.locked=on

    def update(self,dt):
        lid=self.d.body("spin/lid")
        closed=np.linalg.norm(lid.xpos-point(SPIN,.07,.03,.19002))<.002 and lid.xmat[8]>.999
        spindle=self.d.joint("spin/spindle_angle")
        omega=float(spindle.qvel[0])
        self.rpm=omega*60/math.tau
        idle=self.program is None and abs(self.rpm)<5
        if self.press("vac_key") and idle:
            self.hold=not self.hold
        seat=self.chuck.xpos+[0,0,.03027]
        offset=self.sample.xmat.reshape(3,3).T@(seat-self.sample.xpos)
        covered=(abs(offset[2])<.000045 and self.sample.xmat[8]>.99995 and
                 max(abs(offset[:2]))<=.0021 and (self.locked or self.port in self.env.contact))
        target=-60 if self.hold and covered else 0.
        self.pressure+=(target-self.pressure)*(-math.expm1(-dt/.19))
        if self.locked:
            alpha=abs(spindle.qacc[0])
            load=self.m.body_mass[self.sample.id]*np.linalg.norm(offset[:2])*math.hypot(omega**2,alpha)
            load+=self.m.body_inertia[self.sample.id,2]*alpha/.00193
            capacity=.60*(-self.pressure)*1000*math.pi*.0029**2
            if not covered or self.pressure> -4 or load>capacity:
                self.clamp(False)
                if self.received and "coated" not in self.env.milestones:
                    self.env.fault("lost_resist_seal")
        elif covered and self.pressure< -48 and idle:
            self.clamp(True)
            self.env.mark("vacuum_sealed")
        amount=min(25,max(0,self.q("stroke")*1e4))
        if amount>self.dispensed+.0001:
            tip=self.d.body("resist")
            if tip.xmat[8]>.65 and self.locked and not closed and idle:
                self.drops.append((self.d.time,tip.xpos.copy(),amount-self.dispensed))
            self.dispensed=amount
        keep=[]
        for start,pos,volume in self.drops:
            height=pos[2]-self.sample.xpos[2]
            if 4.905*(self.d.time-start)**2<height and height>0:
                keep.append((start,pos,volume))
            elif 0<height<.15 and np.linalg.norm(pos[:2]-self.sample.xpos[:2])<.0045 and self.locked and not closed:
                self.received+=volume
        self.drops=keep
        if self.received>=23:
            self.env.mark("resist_dosed")
        if self.press("run_key") and idle and closed and self.locked and self.pressure< -48:
            self.program=float(self.d.time)
            self.at_speed=0.
        if self.program is None:
            return
        if not closed or not self.locked:
            self.env.fault("spin_interlock", recoverable=True)
            self.d.actuator("rpm").ctrl[0]=0
            return
        t=self.d.time-self.program
        ramp=min(1.,max(0.,min(t,34.8-t)/2.4))
        speed=(math.pi*100*(1+.00002/.008)+.25)*ramp*ramp*(3-2*ramp)
        self.d.actuator("rpm").ctrl[0]=speed
        measured=abs(float(self.d.joint("sample_pose").qvel[5]))*60/math.tau
        if self.pressure < -48 and 2940<=measured<=3060 and self.received>=23:
            self.at_speed += dt
        if t>=35.5:
            self.program=None
            if self.at_speed>=29.5:
                self.env.mark("coated")

    def display(self):
        return dict(rpm=round(self.rpm),vacuum=self.hold,kPa=round(self.pressure,1),
                    spinning=self.program is not None)
