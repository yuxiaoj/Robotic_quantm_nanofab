"""Item-only fixture. The chip moves solely through contacts and pressure."""
import mujoco as mj
import numpy as np
from scipy.spatial.transform import Rotation

from mobile_lab.process_demo import shot
from . import microscope, station


class Fixture:
    def __init__(self,monitor):
        self.monitor = monitor
        self.m, self.d = monitor.m,monitor.d
        self.dt = self.m.opt.timestep
        self.tick = round(.010/self.dt)

    def advance(self,seconds):
        for _ in range(round(seconds/.01)):
            mj.mj_step(self.m,self.d,nstep=self.tick)
            self.monitor.update(.01)
        if self.d.warning.number.any():
            raise ArithmeticError(self.d.warning.number)

    def turn(self,goals,seconds):
        """Apply limited torque to dials. The screw constraints drive the slides."""
        m,d = self.m,self.d
        names = [k+"_dial" if k in station.GEARING else k for k in goals]
        q = np.array([m.joint(k).qposadr[0] for k in names])
        v = np.array([m.joint(k).dofadr[0] for k in names])
        target = np.array([val/station.GEARING.get(k,1.) for k,val in goals.items()])
        start = d.qpos[q].copy()
        change = target-start
        inertia = m.dof_M0[v].copy()
        for i,k in enumerate(goals):
            if k in station.GEARING:
                inertia[i] += station.GEARING[k]**2*m.dof_M0[m.joint(k).dofadr[0]]
        stiffness = np.maximum(.085,6400*inertia)
        damping = np.minimum(2*np.sqrt(stiffness*inertia),800*inertia)
        for j in range(round((seconds+.12)/self.dt)):
            t = min(1.,j*self.dt/seconds)
            speed = 6*t*(1-t)*change/seconds
            error = start + t*t*(3-2*t)*change - d.qpos[q]
            force = stiffness*error + damping*(speed-d.qvel[v])
            force += m.dof_frictionloss[v]*np.tanh(1000*error) + m.dof_damping[v]*speed
            d.qfrc_applied[v] = np.clip(force,-.038,.038)
            mj.mj_step(m,d)
            if (j+1)%self.tick==0:
                self.monitor.update(.01)
        d.qfrc_applied[v] = 0.

    def vacuum(self):
        v = self.m.joint("chuck/vacuum").dofadr[0]
        self.d.qfrc_applied[v] = 1.4
        self.advance(.14)
        self.d.qfrc_applied[v] = 0
        self.advance(.32)

    def transport(self):
        """Drive just the tweezer heel on a handling stage and squeeze the leaves."""
        m,d = self.m,self.d
        tool = d.joint("probe/pick/pose")
        a = m.joint("probe/pick/pose").dofadr[0]
        jaws = [m.joint("probe/pick/bend_"+s).dofadr[0] for s in "LR"]
        inertia = m.dof_armature[a:a+6].copy()
        rest = Rotation.from_quat(np.roll(tool.qpos[3:],-1))
        grip = Rotation.identity()
        support = tool.qpos[:3].copy()
        home = d.body("probe/chip").xpos-(0,0,.00016)
        stage = d.body("chuck/z").xpos.copy()
        via = np.array((home[0],-.108,stage[2]+.084))
        front = np.array((stage[0],via[1],via[2]))
        target = stage+(0,0,.00022)
        torque = .075
        path = (
            ("",.45,support+(0,0,.18),rest,0.),
            ("",.80,home+(0,0,.065),grip,0.),
            ("",.52,home,grip,0.),
            ("Grip the die at its edges",.40,home,grip,torque),
            ("Lift the chip out of the box",.72,home+(0,0,.16),grip,torque),
            ("",.84,via,grip,torque),
            ("",1.6,front,grip,torque),
            ("",1.13,target+(0,0,.046),grip,torque),
            ("Lower the die onto the centre port",.66,target,grip,torque),
            ("Release the chip",.48,target,grip,0.),
            ("",.60,target+(0,0,.046),grip,0.),
            ("",1.,front,grip,0.),
            ("",1.2,via,grip,0.),
            ("",.74,support+(0,0,.17),rest,0.),
            ("",.51,support,rest,0.),
        )
        p0,r0,f0 = support,rest,0.
        try:
            m.dof_armature[a:a+6] += [15,15,15,.03,.03,.03]
            for title,duration,p1,r1,f1 in path:
                turn = (r0.inv()*r1).as_rotvec()
                delta = p1-p0
                for j in range(round(duration/self.dt)):
                    t = j*self.dt/duration
                    fraction = t*t*(3-2*t)
                    speed = 6*t*(1-t)/duration
                    attitude = r0 * Rotation.from_rotvec(turn*fraction)
                    tool.qpos[:3] = p0+delta*fraction
                    tool.qpos[3:] = np.roll(attitude.as_quat(),1)
                    tool.qvel[:3] = delta*speed
                    tool.qvel[3:] = turn*speed
                    d.qfrc_applied[jaws] = f0+(f1-f0)*fraction
                    mj.mj_step(m,d)
                    if (j+1)%self.tick==0:
                        self.monitor.update(.01)
                p0,r0,f0 = p1,r1,f1
                if title:
                    center = d.body("probe/chip").xpos
                    yield shot(title,center+[.020,-.067,.051],center,101)
        finally:
            d.qfrc_applied[jaws] = 0.
            m.dof_armature[a:a+6] = inertia

    def load(self):
        d = self.d
        self.turn({"probe/lid":1.92},1.)
        yield shot("Open the chip box",(-.567,-.006,1.132),(-.555,.187,.937),72)
        yield from self.transport()
        self.vacuum()
        yield shot("Apply vacuum",(.024,-.271,1.096),(.014,.086,1.019),36)
        die = d.body("probe/chip").xpos
        displacement = station.SURFACE-die
        self.turn({"chuck/"+k:d.joint("chuck/"+k).qpos[0]+displacement[i]
                   for i,k in enumerate("xy")},2.1)
        self.turn({"chuck/lock":1.45},.50)
        yield shot("Lock the XY stage",(-.110,-.128,1.025),(-.109,.038,.995),66)

    def align(self,indices=(1,3)):
        d = self.d
        field = microscope.optical_state(d)
        delta = field["defocus_m"]
        self.turn({"scope/focus":d.joint("scope/focus").qpos[0]+delta,
                   "scope/light":1.28,"scope/zoom":.52},.54)
        yield shot("Focus the 5× microscope",(.36,-.288,1.458),(0,.277,1.313),42)
        moves = {}
        for i,pad in zip(indices,"AB"):
            p = f"probe/{i}/"
            vector = d.site("probe/"+pad).xpos-d.geom(p+"point").xpos
            for k,dx in zip("xyz",vector+[0,0,.00018]):
                moves[p+k] = d.joint(p+k).qpos[0]+dx
        self.turn(moves,1.6)
        center = (d.site("probe/A").xpos+d.site("probe/B").xpos)/2
        offset = [.0014,-.0052,.0123]
        yield shot("Align the two points",center+offset,center,102)
        for i,pad in zip(indices,"AB"):
            p = f"probe/{i}/"
            t = d.site("probe/"+pad).xpos.copy()
            distance = t[2]-d.geom(p+"point").xpos[2]
            self.turn({p+"z":d.joint(p+"z").qpos[0]+distance-.000018},.62)
            yield shot(f"Land probe {i} on pad {pad}",t+[.0021,-.0041,.0054],t,116)
        self.advance(.5)
        yield shot("Measure the NiCr film",center+offset,center,112)


def sequence(monitor):
    from . import meter

    rig = Fixture(monitor)
    rig.advance(.25)
    yield from meter.reference(monitor.smu,rig.advance)
    yield from rig.load()
    yield from rig.align()
    yield meter.shots(monitor.m,monitor.d)["reading"]
