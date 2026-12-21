"""Item verification. Transfers are posed, then the contacts and clocks run."""
import math

import mujoco as mj
import numpy as np
from scipy.spatial.transform import Rotation

from .dippers import CHIP, SLOT, WAFER
from .monitor import Monitor
from .scene import DECK, HOOD_X, RACK_X, TRAY_FLOOR, tray_center
from .vessels import BOTTLE, CUPS, NECK_RADIUS


def shot(title, target, offset, lens):
    return dict(title=title,target=list(target),eye=list(np.asarray(target)+offset),lens=lens)


def shots(m,d,task,seed):
    return dict(
        rack=shot('Glassware and PTFE dippers',(RACK_X,-.20,1.015),(.15,-.88,1.14),34),
        slots=shot('Edge grooves',d.body(SLOT).xpos+[0,0,.004],(-.036,-.068,.128),69),
        cabinet=shot('Chemical storage',(HOOD_X,-.267,1.012),(-.38,-.98,.23),52))


class Stages:
    def __init__(self,m,d,task,advance,monitor):
        self.m, self.d = m, d
        self.monitor = monitor
        self.advance = advance or self.physics
        self.start = {}
        self.tray = np.array([*tray_center(task),DECK+TRAY_FLOOR])
        self.wafer = monitor.wafer
        self.rinse = 'wet/cup5' if self.wafer else 'wet/cup3'
        self.dev = 'wet/cup2'
        self.stock = 'wet/bottle0'
        self.load = self.tray+([.089,0,.0001] if self.wafer else [0,-.045,.0004])

    def physics(self,seconds):
        mj.mj_forward(self.m,self.d)
        for _ in range(round(seconds/.01)):
            mj.mj_step(self.m,self.d,nstep=round(.01/self.m.opt.timestep))
            self.monitor.update()
            if self.d.warning.number.any() or self.monitor.failure:
                raise ValueError((self.d.warning.number,self.monitor.score()))

    def set(self,joint,pos):
        state = self.d.joint(joint)
        if joint not in self.start:
            self.start[joint] = state.qpos.copy()
        state.qpos[:] = pos
        state.qvel[:] = 0.

    def place(self,joint,pos,rotation=None):
        quat = [1.,0.,0.,0.] if rotation is None else np.roll(rotation.as_quat(),1)
        self.set(joint,[*pos,*quat])

    def hold(self,joint,pos,rotation,seconds):
        self.place(joint,pos,rotation)
        target = self.d.joint(joint).qpos.copy()
        for _ in range(round(seconds/.01)):
            self.set(joint,target)
            self.advance(.01)

    def load_holder(self,name,pos):
        self.place(name+'/pose',pos)
        z = {WAFER:.00728, CHIP:.00229, SLOT:.00652}[name]
        rotation = Rotation.from_euler('x',math.pi/2) if name==SLOT else None
        self.place('sample_pose',pos+[0,0,z],rotation)

    def base(self,cup):
        return self.d.body(cup).xpos.copy()

    def rim(self,cup):
        return self.base(cup)+[0,0,CUPS[cup].height]

    def stream(self,source):
        """Draw the stream between measured airborne parcels for a still image."""
        fluid = self.monitor.fluid
        if not fluid.flight:
            return
        path = np.array([source]+[drop.start for drop in reversed(fluid.flight)])
        knots = np.r_[0.,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]
        points = np.linspace(0.,knots[-1],len(fluid.drops))
        positions = np.stack([np.interp(points,knots,axis) for axis in path.T],axis=1)
        self.m.geom_pos[fluid.drops] = self.d.geom_xpos[fluid.drops] = positions
        self.m.geom_size[fluid.drops,0] = max(fluid.flight[0].radius,.62*points[1])
        self.m.geom_rgba[fluid.drops,3] = .57

    def developer(self):
        name = self.stock
        self.set('wet/sash',.40)
        self.advance(.12)
        yield shot('Aqueous developer',self.base(name)+[0,0,.072],(.16,-.47,.104),62)
        self.place(name+'/cap/pose',self.base(name)+[.082,0,.016],Rotation.from_euler('x',math.pi))
        self.advance(.10)
        yield shot('Removable stopper',self.base(name)+[.029,0,.064],(.09,-.24,.23),53)
        rotation = Rotation.from_euler('y',1.96)
        outlet = self.rim(self.dev)+[0.,0.,.04]
        position = outlet-rotation.apply([NECK_RADIUS,0.,BOTTLE.height])
        self.hold(name+'/pose',position,rotation,3.)
        self.stream(outlet)
        yield shot('Developer pour',outlet+[-.025,0,-.016],(.12,-.44,.19),42)
        self.set(name+'/pose',self.start[name+'/pose'])
        self.set(name+'/cap/pose',self.start[name+'/cap/pose'])
        self.set('wet/sash',0.)
        self.advance(.25)

    def spray(self,key,position,sine,duration,title,offset,lens):
        nozzle = getattr(self.monitor,key)
        pitch = math.asin(sine)-math.asin(.24 if key=='water' else .44)
        orientation = Rotation.from_euler('x',pitch)
        handle = position-orientation.apply(self.m.site_pos[nozzle.exit.id])
        joint = 'wet/'+key+'_pose'
        self.d.qfrc_applied[nozzle.dof] = 6.4
        try:
            self.hold(joint,handle,orientation,duration)
        finally:
            self.d.qfrc_applied[nozzle.dof] = 0.
        if key=='water':
            self.stream(nozzle.exit.xpos)
        focal_height = -.11 if key=='water' and self.wafer else -.06
        yield shot(title,position+[0,0,focal_height],offset,lens)
        self.set(joint,self.start[joint])
        self.advance(.22)

    def wet(self):
        primary = WAFER if self.wafer else CHIP
        self.load_holder(primary,self.load)
        self.place(self.rinse+'/pose',self.tray+([-.082,0,0] if self.wafer else [.083,.029,0]))
        if not self.wafer:
            self.place(self.dev+'/pose',self.tray+[-.086,.029,0])
        self.advance(.24)
        yield shot('Wafer dipper' if self.wafer else 'Chip dipper',self.load,
                   (.158,-.19,.24),52 if self.wafer else 92)
        if not self.wafer:
            yield from self.developer()
        yield from self.spray('water',self.rim(self.rinse)+[0,0,.104],0.,
                              15. if self.wafer else 3.2,'DI water',
                              (.48,-.21,.16),28 if self.wafer else 40)
        bath = self.rinse if self.wafer else self.dev
        self.load_holder(primary,self.base(bath)+[0,0,CUPS[bath].floor+.00005])
        self.advance(60.)
        offset = (-.119,-.308,.385) if self.wafer else (.196,-.32,.21)
        yield shot('60 s DI immersion' if self.wafer else '60 s development',
                   self.base(bath)+[0,0,CUPS[bath].height*.45],offset,41 if self.wafer else 64)
        if not self.wafer:
            self.load_holder(primary,self.base(self.rinse)+[0,0,CUPS[self.rinse].floor+.00005])
            self.advance(5.)
            yield shot('DI rinse',self.base(self.rinse)+[0,0,.052],(.07,-.212,.31),57)
            self.set(CHIP+'/pose',self.start[CHIP+'/pose'])
        self.load_holder(WAFER if self.wafer else SLOT,self.load)
        self.advance(.36)
        yield shot('Retained for drying',self.d.body('sample').xpos,
                   (.11,-.19,.15),46 if self.wafer else 115)
        direction = np.array([0,.28,-.96]) if not self.wafer else np.array([0,0,-1.])
        exit_pos = self.d.body('sample').xpos-direction*.125
        yield from self.spray('gas',exit_pos,direction[1],4.3,'Nitrogen drying',(.32,-.24,.17),40)

    def waste(self):
        self.set('wet/cap_right',1.75)
        outlet = np.array([.864,.05,1.115])
        for cup in (self.dev,self.rinse):
            spec = CUPS[cup]
            rotation = Rotation.from_euler('y',1.75)
            pos = outlet-rotation.apply([spec.radius+spec.spout,0,spec.height-.001])
            self.hold(cup+'/pose',pos,rotation,.60)
            if cup==self.dev:
                self.stream(outlet)
                yield shot('Waste collection',outlet,(.12,-.54,.21),41)
            self.hold(cup+'/pose',pos,rotation,1.10)
            self.set(cup+'/pose',self.start[cup+'/pose'])
            self.advance(.17)
        self.set('wet/cap_right',0.)
        self.advance(.16)


def replay(m,d,task,seed,advance=None,monitor=None):
    check = Stages(m,d,task,advance,monitor or Monitor(m,d,task,seed))
    yield from check.wet()
    if not check.wafer:
        yield from check.waste()
    if not check.monitor.success:
        raise ValueError(check.monitor.score())
