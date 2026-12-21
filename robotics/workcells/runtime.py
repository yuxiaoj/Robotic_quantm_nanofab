"""Articulated-arm tasks. SI units, 50 Hz actions, 1 kHz contact scoring.

Only reset sets poses. All subsequent policy inputs are robot joint targets.
The controlled wrist is the seventh revolute joint, not a free/mocap body.
"""
import importlib,json,math,sys
from pathlib import Path
import numpy as np
import mujoco as mj

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'benchmarks'))
from sim import Simulation
JOINTS=[f'robot_joint{i}' for i in range(1,8)]+['robot_finger_joint1','robot_finger_joint2']
HOME=[0.,-.6,0.,-2.25,0.,1.65,.78,.035]
STEP=.020
# Simulation settings, in seconds per filter stage. Keep robot-physics.js in
# sync. Servo gains, friction and torque limits come from the robot model.
ARM_RAMP_S=dict(panda=.025,ur5e=.025,rm75=.065,yam=.120,yam7=.160)
HAND_RAMP_S=dict(panda=.012,yam=.012,sharpa=.025,wuji=.060)

def task_spec(task):
    if isinstance(task,dict):return task
    return json.loads((HERE/'specs'/(task+'.json')).read_text())

def tasks():
    return sorted(f.stem for f in (HERE/'specs').glob('*.json'))

def initial_arm(spec,seed,dof=None):
    start=list(spec.get('home',HOME))
    if seed:
        # Reproduce the unsigned 32-bit recurrence in JavaScript.
        state=int(seed)&0xffffffff
        for i in range(len(start)-1 if dof is None else dof):
            state=(1664525*state+1013904223)&0xffffffff
            start[i]+=spec.get('jitter',.004)*(state/2147483648-1)
    return np.array(start,dtype=float)

def waypoints(frames,home,t):
    prev=home;last=0.;phase='Hold position'
    for end,phase,values in frames:
        v=np.asarray(values,dtype=float)
        if t<=end and end>last:
            u=max(0.,(t-last)/(end-last))
            return phase,prev+(v-prev)*(u*u*(3-2*u))
        last,prev=end,v
    return phase,np.array(prev)

def expand_initial(meta,values):
    pose=values.copy()
    # Seed both ends of every coupled screw. Never servo them in the episode.
    for _ in range(len(meta.get('couplings',[]))+1):
        for c in meta.get('couplings',[]):
            i,o,r=c['input'],c['output'],c['ratio']
            if i in pose and o not in pose:pose[o]=pose[i]*r
            if o in pose and i not in pose and r:pose[i]=pose[o]/r
    return pose

class ArmSimulation(Simulation):
    cell=None
    def before_step(self):
        super().before_step()
        if self.cell:self.cell.drive()
    def check_nikon_contacts(self):
        super().check_nikon_contacts()
        if self.cell:
            # Include edges and the underside, even for force-only workflows.
            contacts = self.d.contact
            rows = np.flatnonzero(((contacts.geom1 == self.chip_geom) |
                                   (contacts.geom2 == self.chip_geom)) & (contacts.dist <= 0))
            arms = self.cell.arms.values() if hasattr(self.cell, 'arms') else (self.cell,)
            for i in rows:
                a, b = contacts[i].geom
                other = b if a == self.chip_geom else a
                if any(other in arm.robot_ids for arm in arms):
                    self.cell.failure = 'direct_sample_contact'
                    self.sample_fault = self.nikon_fault = dict(reason=self.cell.failure,
                        time=float(self.d.time), a=self.geom_names[a], b=self.geom_names[b])
                    break
            self.cell.measure()

class Cell:
    """reset(seed) returns an observation. step(action) returns the usual five
    entries: observation, sparse reward, terminated, truncated, grading info."""
    def __init__(self,spec,seed=0,*,model=None,visual=False,contacts=True):
        self.spec=spec=task_spec(spec)
        self.asset=spec['asset']
        self.score=spec.get('score',{})
        if model is None:
            package=HERE/'models'/(spec['asset']+'.xml')
            if package.is_file() and not visual:
                model=mj.MjModel.from_xml_path(str(package))
            else:
                if __package__:
                    from .scene import compose
                else:
                    from scene import compose
                model=mj.MjModel.from_xml_string(compose(self.asset,spec.get('base',(0,-.66,.019,math.pi/2)),visual=visual))
        self.sim=ArmSimulation(self.asset,fixtures=False,model=model)
        self.m,self.d=model,self.sim.d
        self.arm=np.array([int(model.joint(k).qposadr[0])for k in JOINTS])
        self.v=np.array([int(model.joint(k).dofadr[0])for k in JOINTS])
        self.drives=np.array([model.actuator('robot_actuator'+str(k)).id for k in range(1,10)])
        self.kp=model.actuator_gainprm[self.drives,0].copy()
        if np.any(self.kp<=0):raise ValueError('Robot drives are inactive')
        self.limits=model.jnt_range[[model.joint(k).id for k in JOINTS]]
        self.maxstep=np.array([1.]*7+[.06,.06])*model.opt.timestep
        self.map=np.arange(len(self.arm))
        self.configure_motion('panda','panda',7,playback=bool(spec.get('frames')))
        self.tcp=model.site('robot_tcp').id
        self.control=int(model.joint(self.score['joint']).qposadr[0])+self.score.get('component',0) if self.score else 0
        self.pad_ids={i:(1 if 'left' in g else 2) for i,g in enumerate(self.sim.geom_names)
                      if g.startswith(('robot_left_pad','robot_right_pad'))}
        self.robot_ids=set(i for i,j in enumerate(model.geom_bodyid)
                       if model.body(j).name.startswith('robot_'))
        self.target_geoms={model.geom(k).id for k in self.score.get('allowed',[])}
        if not contacts:
            # Paired causal control: remove robot contacts, keep its inertias,
            # gravity, target sequence and all instrument physics unchanged.
            for i in self.robot_ids:model.geom_contype[i]=model.geom_conaffinity[i]=0
        self.f=np.zeros(6)
        self.sim.cell=self
        self.reset(seed)

    def configure_motion(self,arm,hand,dof,playback):
        # Preserve the original response for the recorded joint sequences.
        self.smooth_dof=0 if playback else dof
        self.follower=len(self.drives)<len(self.arm)
        if not self.smooth_dof:return
        tau=np.full(len(self.arm),HAND_RAMP_S[hand])
        tau[:dof]=ARM_RAMP_S[arm]
        self.alpha=-np.expm1(-self.m.opt.timestep/tau)
        friction=self.m.dof_frictionloss[self.v].copy()
        if self.follower:friction[-2:]=friction[-2:].sum()
        self.friction=friction[self.map] if friction.any() else None
        self.motor_q=self.arm[self.map]
        self.trim_gain=19*self.kp

    def drive(self):
        n=self.smooth_dof
        if n:
            # Arm joints reach a waypoint together. Fingers can move
            # independently. Two filters soften starts, stops and reversals.
            dq=self.target-self.ramp
            dq[:n]/=max(1.,(np.abs(dq[:n])/self.maxstep[:n]).max())
            self.ramp+=np.minimum(self.maxstep,np.maximum(-self.maxstep,dq))
            self.stage+=self.alpha*(self.ramp-self.stage)
            step=self.alpha*(self.stage-self.setpoint)
        else:
            step=self.target-self.setpoint
        self.setpoint+=np.minimum(self.maxstep,np.maximum(-self.maxstep,step))
        bias=self.d.qfrc_bias[self.v]-self.d.qfrc_gravcomp[self.v]
        if self.follower:bias[-2:]=bias[-2:].sum()
        ref=self.setpoint[self.map];bias=bias[self.map]
        if not n:
            self.d.ctrl[self.drives]=ref+bias/self.kp
            return
        # In free space, narrow the static-friction deadband to 1/20.
        # No integral, no more torque than the modeled dry friction. Suspend
        # on robot contact; blend back in after 50 ms clear of contact.
        if self.friction is not None:
            free=self.d.time-self.contact_time
            if free>.050:
                trim=self.trim_gain*(ref-self.d.qpos[self.motor_q])
                trim=np.minimum(self.friction,np.maximum(-self.friction,trim))
                bias+=trim*min(1.,(free-.050)/.050)
        # Keep torque compensation separate from the bounded position input.
        # Otherwise ctrlrange clips it near e.g. a fully straight finger.
        # MuJoCo limits the TOTAL actuator effort, including this affine term.
        self.d.ctrl[self.drives]=ref
        self.m.actuator_biasprm[self.drives,0]=bias

    def reset(self,seed=0):
        self.sim.reset(seed);self.seed=seed
        m,d=self.m,self.d
        for k,v in expand_initial(self.sim.meta,self.spec.get('initial',{})).items():
            i=m.joint(k).qposadr[0]
            val=np.asarray(v,dtype=float).reshape(-1)
            d.qpos[i:i+len(val)]=val
        self.home=initial_arm(self.spec,seed)
        self.target=np.clip(np.r_[self.home,self.home[-1]],*self.limits.T)
        self.home=self.target[:8].copy()
        d.qpos[self.arm]=self.target;self.setpoint=self.target.copy()
        self.sim.sync_sample_reset()
        self.reset_audit()
        self.sim.step(seconds=.5)
        d.time=0.
        self.settling=False
        self.start=self.previous=float(self.d.qpos[self.control])
        self.update()
        return self.observe()

    def reset_audit(self):
        self.done=self.success=False;self.failure=None
        self.phase='Ready';self.hold=0;self.engaged=False;self.last_contact=None
        self.contact_travel=0.
        self.contact_time=-math.inf
        if self.smooth_dof:
            self.ramp=self.setpoint.copy()
            self.stage=self.setpoint.copy()
            self.m.actuator_biasprm[self.drives,0]=0.
        self.metrics={};self.mask=0;self.audit=dict(peak_force_N=0.,peak_penetration_m=0.,
              contact_steps=0,bilateral_steps=0,pairs={},unexpected={},steps=0)
        self.settling=True
        self.loads=[0.,0.]
        self.start=self.previous=float(self.d.qpos[self.control])

    def measure(self,contacts=None):
        d=self.d;s=self.score;mask=0;loads=[0.,0.]
        self.audit['steps']+=1
        for i,c in (enumerate(d.contact) if contacts is None else contacts):
            a,b=c.geom1,c.geom2
            if c.dist>0 or (a not in self.robot_ids and b not in self.robot_ids):continue
            if b in self.robot_ids:a,b=b,a
            mj.mj_contactForce(self.m,d,i,self.f)
            n=max(0.,float(self.f[0]));depth=-float(c.dist)
            if n>1e-5:self.contact_time=float(d.time)
            self.audit['peak_penetration_m']=max(self.audit['peak_penetration_m'],depth)
            if n<1e-5 and depth<1e-5:continue
            key=self.sim.geom_names[a]+' / '+self.sim.geom_names[b]
            self.audit['pairs'][key]=max(self.audit['pairs'].get(key,0.),n)
            finger=self.pad_ids.get(a,0)
            if not finger or b not in self.target_geoms or self.settling:
                self.audit['unexpected'].setdefault(key,float(d.time))
                if s:self.failure=self.failure or 'unexpected_contact'
            else:
                loads[finger-1]+=n
                if n>1e-5:mask|=finger
            self.audit['peak_force_N']=max(self.audit['peak_force_N'],n)
        self.audit['peak_force_N']=max(self.audit['peak_force_N'],*loads)
        if mask:
            self.last_contact=d.site_xpos[self.tcp].copy()
            self.audit['contact_steps']+=1
            if mask==3:self.audit['bilateral_steps']+=1
            if mask==3 or not s.get('bilateral'):
                self.engaged=True
                self.contact_travel+=float(d.qpos[self.control])-self.previous
        self.previous=float(d.qpos[self.control])
        self.mask=mask;self.loads=loads
        if s and self.audit['peak_force_N']>s.get('max_force',20):self.failure=self.failure or 'excess_force'
        if s and self.audit['peak_penetration_m']>s.get('max_penetration',.001):self.failure=self.failure or 'excess_penetration'

    def outcome(self):
        s=self.score;sim=self.sim
        kind=s.get('condition')
        if kind=='measure':
            ohms=sim.extra.get('resistance_ohm')
            return ohms==1000.,dict(resistance_ohm=ohms,left_force_N=sim.extra['left_force_N'],
                                    right_force_N=sim.extra['right_force_N'])
        if kind=='align':
            e=sim.site('bond_tip')-sim.site('bond_pad_1')
            error=math.hypot(*e[:2]);gap=float(e[2])
            return error<45e-6 and 40e-6<gap<450e-6,dict(wedge_error_m=error,gap_m=gap)
        if kind=='register':
            error=math.dist(sim.site('arrow_marker')[:2],sim.site('stamp_contact')[:2])
            sealed=sim.extra.get('vacuum_sealed',False)
            return sealed and error<10e-6,dict(registration_error_m=error,vacuum_sealed=sealed)
        if kind=='image':
            image=importlib.import_module(sim.asset+'_optics').describe(sim)
            return (image['accepted'] and image['magnification']==s['optical_mag'],
                    {k:image[k] for k in ('star_error_m','defocus_m','magnification','camera_fraction','optical_status')})
        if kind=='lift':
            height=float(min(sim.site('jaw_left_tip')[2],sim.site('jaw_right_tip')[2]))
            return self.mask==3 and height>.050,dict(tip_height_m=height)
        if kind:raise ValueError('Unknown score condition: '+kind)
        return True,{}

    def update(self):
        s=self.score;sim=self.sim
        delta=float(self.d.qpos[self.control])-self.start if s else 0.
        retreat=math.dist(self.last_contact,self.d.site_xpos[self.tcp]) if self.last_contact is not None and not self.mask else 0.
        condition,outcome=self.outcome()
        if sim.sample_fault:self.failure=self.failure or sim.sample_fault['reason']
        if self.d.warning.number.any() or not np.all(np.isfinite(self.d.qpos)):self.failure='simulation_warning'
        ok=bool(s and self.engaged and self.contact_travel/s['delta']>=.50
                and abs(delta-s['delta'])<=s['tolerance']
                and retreat>=s.get('withdraw',.012) and condition and not self.failure)
        self.hold=self.hold+1 if ok else 0
        self.success=self.hold*STEP>=s.get('hold_s',.30)
        self.done=self.success or bool(self.failure) or self.d.time>=self.spec.get('seconds',20)-1e-8
        self.metrics=dict(time_s=float(self.d.time),phase=self.phase,delta=delta,engaged=self.engaged,
                          contact=self.mask,contact_travel=self.contact_travel,withdraw_m=retreat,
                          hold_s=self.hold*STEP,condition=condition,**outcome,
                          peak_force_N=self.audit['peak_force_N'],success=self.success,failure=self.failure)

    def observe(self):
        return dict(time_s=float(self.d.time),q=self.d.qpos[self.arm].copy(),v=self.d.qvel[self.v].copy(),
                    tcp=self.d.site_xpos[self.tcp].copy(),tcp_matrix=self.d.site_xmat[self.tcp].reshape(3,3).copy(),
                    finger_normal_N=np.array(self.loads),
                    control_delta=self.metrics.get('delta',0.))

    def camera(self,channel='camera',size=256):
        """Synthetic optical sensor; returns RGB only, without grading metadata."""
        if self.asset=='afm':
            raise ValueError('This scanner task has no microscope camera')
        prefix='pads' if self.asset in ('probe','bonder') else self.asset
        return importlib.import_module(prefix+'_optics').capture(self.sim,channel,size)['rgb']

    def baseline(self):
        self.phase,goal=waypoints(self.spec.get('frames',[]),self.home,self.d.time+STEP)
        return goal

    def step(self,action=None):
        if self.done:raise RuntimeError('Episode ended; reset before stepping again')
        if action is not None:
            a=np.asarray(action,dtype=float)
            if a.shape!=(8,) or not np.isfinite(a).all():
                raise ValueError('Expected seven arm angles (rad) and one jaw half-opening (m).')
            self.target=np.clip(np.r_[a,a[7]],*self.limits.T)
        self.sim.step(seconds=STEP)
        self.update()
        end=bool(self.success or self.failure)
        return self.observe(),float(self.success),end,self.done and not end,self.metrics.copy()
