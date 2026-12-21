"""Bimanual robot environment. Model and mounts are fixed before reset."""
import numpy as np
import mujoco as mj
from . import mounts as mounting
from .dual_scene import SIDES,assignments,catalog,compose,spec_for
from .runtime import ArmSimulation,Cell,STEP,expand_initial,initial_arm


class Side(Cell):
    """One policy action space and pad monitor sharing the cell's simulation."""
    def __init__(self,sim,side,spec,meta,playback=False):
        self.sim=sim;self.m=m=sim.m;self.d=sim.d
        self.spec=spec;self.score=spec.get('score',{})
        self.meta=meta;self.side=side
        self.standard=(meta['arm'],meta['hand'])==('panda','panda')
        def name(k):return side+'_'+k
        joints=meta['arm_joints']+meta['hand_joints']
        self.names=[name(k) for k in joints]
        ji=[m.joint(k).id for k in self.names]
        self.arm=m.jnt_qposadr[ji];self.v=m.jnt_dofadr[ji]
        self.limits=m.jnt_range[ji].copy()
        self.limits[~m.jnt_limited[ji].astype(bool)]=[-np.inf,np.inf]
        self.drives=np.array([m.actuator(name(k)).id for k in meta['arm_actuators']+meta['hand_actuators']])
        self.map=np.array([ji.index(int(m.actuator_trnid[i,0])) for i in self.drives])
        # Instrument fixtures stay off. Restore only the two robot drive sets.
        m.actuator_gainprm[self.drives]=sim.drive_gains[self.drives]
        m.actuator_biasprm[self.drives]=sim.drive_bias[self.drives]
        self.kp=m.actuator_gainprm[self.drives,0].copy()
        if np.any(self.kp<=0):raise ValueError('Robot drives must be position servos')
        self.parallel=meta['parallel']
        self.n=len(joints)-int(self.parallel)
        self.maxstep=np.array(meta.get('max_rates',[1.]*7+[.06,.06]))*m.opt.timestep
        self.configure_motion(meta['arm'],meta['hand'],len(meta['arm_joints']),playback)
        self.tcp=m.site(name('tcp')).id
        self.control=int(m.joint(self.score['joint']).qposadr[0])+self.score.get('component',0) if self.score else 0
        self.pad_ids={m.geom(name(k)).id:group for group,ls in enumerate(meta['pads'],1) for k in ls}
        root=m.body(name('link0')).id
        bodies={root}
        for i in range(root+1,m.nbody):
            if m.body_parentid[i] in bodies:bodies.add(i)
        self.robot_ids={i for i,b in enumerate(m.geom_bodyid) if b in bodies}
        self.target_geoms={m.geom(k).id for k in self.score.get('allowed',[])}
        self.f=np.zeros(6)

    def expand(self,value):
        value=np.asarray(value,dtype=float)
        if value.shape!=(self.n,) or not np.isfinite(value).all():
            raise ValueError(f'{self.side}: expected {self.n} finite joint targets')
        return np.clip(np.r_[value,value[-1]] if self.parallel else value,*self.limits.T)

class DualCell:
    """Two articulated arms. Supply mounts, hardware and posture before an episode.

    Policies send a dict of left/right position targets. A missing side holds
    its target. Workflow agents may also request a camera capture.

    Cypher workflows can opt into force_only=True. observe() and step()[0]
    include obs[side]['tactile']. Peaks span all steps since reset() or
    tactile.begin_move(); the latter never clears the graded episode peak.
    """
    def __init__(self,task='dual.probe.both',seed=0,*,profile=None,robots=None,mounts=None,
                 home=None,visual=False,disable_contact=(),force_only=False,room=None):
        if profile:
            if task=='dual.probe.both' and profile in ('ur5e','yam'):
                task='dual.probe.'+profile
            else:task=f'stand.{profile}.{task}'
        self.spec=s=spec_for(task);self.asset=s['asset']
        self.force_only=force_only
        if force_only:
            if self.asset!='afm' or not s.get('workflow') or any(
                    a.get('score') for a in assignments(s).values()):
                raise ValueError('Force-only scoring requires an AFM instrument workflow')
            s['seconds']=None
        if robots and s.get('robots'):raise ValueError('This profile defines both robots')
        self.user_home=home or {}
        if (set(self.user_home)|set(disable_contact))-set(SIDES):raise ValueError('Unknown side')
        locations={k:mounting.parse_mount(v) for k,v in (mounts or {}).items()}
        xml,self.hardware=compose(s,locations,robots,visual)
        self.room = room
        if room is not None:
            from rooms.dynamics import make_xml
            if room.name != self.asset:
                raise ValueError('Room and workcell must use the same instrument')
            self.xml = xml = make_xml(room, xml, visual=visual)
        self.m=mj.MjModel.from_xml_string(xml)
        from .bench_pick import META,Pickup
        self.sim=ArmSimulation(self.asset,fixtures=False,model=self.m,meta=META if self.asset=='bench' else None)
        self.d=self.sim.d
        playback=bool(s.get('frames')) and not robots
        self.arms={k:Side(self.sim,k,v,self.hardware[k],playback) for k,v in assignments(s).items()}
        self.tcp_ids={k:a.tcp for k,a in self.arms.items()}
        self.tcp=self.tcp_ids[s['primary']]
        self.workflow=None
        if force_only:
            from .afm_force import ForceAFM
            from .tactile import ForceMonitor
            self.tactile=ForceMonitor(self)
            self.workflow=ForceAFM(s['workflow'],fixtures=False,sim=self.sim)
            # Legacy pad readings are diagnostic only; never filter them
            # by the identity of the touched object in this mode.
            for a in self.arms.values():a.target_geoms=set(range(self.m.ngeom))
        elif s.get('workflow'):
            from tasks import InstrumentTask
            from .workflows import targets
            self.workflow=(Pickup(self.sim) if self.asset=='bench' else
                           InstrumentTask(s['workflow'],fixtures=False,record_images=True,sim=self.sim))
            allowed=targets(self.sim)
            for a in self.arms.values():a.target_geoms=allowed
        self.sim.cell=self
        self.reset(seed)
        for k in disable_contact:
            ids=list(self.arms[k].robot_ids)
            self.m.geom_contype[ids]=self.m.geom_conaffinity[ids]=0

    def reset(self,seed=0):
        self.seed=seed;m,d=self.m,self.d
        self._cameras={}
        if self.workflow:self.workflow.reset(seed)
        else:
            self.sim.reset(seed)
            for k,v in expand_initial(self.sim.meta,self.spec['initial']).items():
                i=m.joint(k).qposadr[0];value=np.atleast_1d(v)
                d.qpos[i:i+len(value)]=value
        self.done=self.success=False;self.failure=None;self.concurrent=0
        self.was_sealed=False
        for k,a in self.arms.items():
            if k in self.user_home:
                q=self.user_home[k]
                if np.any(a.expand(q)[:a.n]!=q):raise ValueError('Home pose outside joint limits')
            elif a.standard or self.spec.get('robots'):
                offset=91 if seed and k!=self.spec['primary'] else 0
                q=initial_arm(dict(a.spec,jitter=self.spec['jitter']),seed+offset,len(a.meta['arm_joints']))
            else:q=a.meta['home'][:a.n]
            a.target=a.expand(q);a.home=a.target[:a.n].copy()
            d.qpos[a.arm]=a.target;a.setpoint=a.target.copy()
            a.reset_audit()
        self.sim.sync_sample_reset()
        if self.room is not None and self.workflow:
            from rooms.drape import fit_task_leads
            fit_task_leads(self.room, m, d)
        self.mounts=mounting.validate(m,d,hardware=self.hardware)
        self.sim.step(seconds=.5)
        if self.force_only:self.tactile.reset()
        d.time=0.
        for a in self.arms.values():
            a.start=a.previous=float(d.qpos[a.control])
            a.settling=False
        self.update()
        return self.observe()

    def drive(self):
        for a in self.arms.values():a.drive()

    def measure(self):
        if self.force_only:
            self.workflow.measure(self)
            return
        for a in self.arms.values():
            a.measure()
            if a.audit['unexpected']:self.failure=self.failure or 'unexpected_contact'
            if a.audit['peak_force_N']>a.score.get('max_force',35):self.failure=self.failure or 'excess_force'
            if a.audit['peak_penetration_m']>a.score.get('max_penetration',.001):self.failure=self.failure or 'excess_penetration'
        if all(a.mask==3 for a in self.arms.values()):self.concurrent+=1
        if self.asset=='transfer':
            if self.sim.q('vacuum_angle')<=1.3:self.was_sealed=False
            elif self.sim.extra['vacuum_sealed']:self.was_sealed=True
            elif self.was_sealed:self.failure=self.failure or 'unvented_seal_loss'

    def update(self):
        if self.force_only:
            self.workflow.update_cell(self)
            return
        for a in self.arms.values():
            a.update()
            self.failure=self.failure or a.failure
        overlap=self.concurrent*self.m.opt.timestep
        if self.workflow:
            self.failure=self.failure or self.workflow.failure
            achieved=self.workflow.success and any(a.engaged for a in self.arms.values())
        else:
            achieved=(all(a.success for a in self.arms.values() if a.score)
                      and overlap>=self.spec.get('concurrent_s',0))
        self.success=bool(achieved and not self.failure)
        self.done=bool(self.success or self.failure or self.d.time>=self.spec['seconds']-1e-8)
        self.metrics=dict(time_s=float(self.d.time),success=self.success,failure=self.failure,
                          concurrent_s=overlap,**{k:a.metrics.copy() for k,a in self.arms.items()})
        if self.workflow:self.metrics['instrument']=self.workflow.result

    def observe(self):
        obs={'time_s':float(self.d.time)}
        if self.spec.get('workflow')=='nikon.objective':
            obs['requested_station']=self.workflow.objective+1
        for k,a in self.arms.items():
            # Do not leak privileged position errors to the policy.
            arm=a.observe();arm.pop('control_delta')
            if self.force_only:arm['tactile']=self.tactile.observe(k)
            obs[k]=arm
        return obs

    def camera(self,channel='camera',size=256):
        if self.asset=='bench':raise ValueError('No microscope on the open bench. Use RGBD for robot cameras.')
        w=self.workflow
        if w and w.chip_task is None:
            # These exercises image a virtual calibration target, not the
            # silicon chip. Return pixels without its hidden pose or defocus.
            from imaging import MicroscopeCamera
            if size not in self._cameras:
                self._cameras[size]=MicroscopeCamera(self.asset,size=size,seed=self.seed)
            return self._cameras[size].capture(self.sim,channel=channel,
                focal_plane_m=w.focus_goal if 'focus' in w.name else 0.,
                target_stage_xy=w.goal if 'center' in w.name else (0.,0.))['rgb']
        return Cell.camera(self,channel,size)

    def baseline(self):
        if self.workflow or not (self.spec.get('robots') or all(a.standard for a in self.arms.values())):
            raise ValueError('No reference joint sequence for this task with this hardware.')
        return {k:a.baseline() for k,a in self.arms.items()}

    def step(self,action):
        if self.done:raise RuntimeError('Episode ended; reset before stepping again')
        if not isinstance(action,dict) or set(action)-{'left','right','capture','finish'}:
            raise ValueError('Expected arm targets by side, with optional capture or finish')
        event={}
        if 'capture' in action:
            if not self.workflow or not self.workflow.spec.get('exposures') or not isinstance(action['capture'],bool):
                raise ValueError('Capture requires an imaging workflow and a boolean trigger')
            event['capture']=action['capture']
        if 'finish' in action:
            if not self.workflow or not self.workflow.spec.get('requires_finish') or not isinstance(action['finish'],bool):
                raise ValueError('Finish requires a manual-focus workflow and a boolean')
            event['finish']=action['finish']
        targets={k:a.expand(action[k]) for k,a in self.arms.items() if k in action}
        for k,q in targets.items():self.arms[k].target=q
        if self.force_only:self.workflow.step(event,observe=False)
        elif self.workflow:self.workflow.step(event)
        else:self.sim.step(seconds=STEP)
        self.update()
        end=bool(self.success or self.failure)
        return self.observe(),float(self.success),end,self.done and not end,self.metrics.copy()
