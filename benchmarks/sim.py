"""Shared MuJoCo instrument runtime. Physics in SI units, actions at 50 Hz.
Bench actuators are explicit fixtures and can be disabled for robot interaction.
No task controller overwrites a joint position after reset.
"""
from pathlib import Path
import importlib,importlib.util,json,math,sys,xml.etree.ElementTree as ET
import numpy as np
import mujoco as mj
from fixture_control import build_fixture_tracking,apply_fixture_tracking
ROOT=Path(__file__).resolve().parents[1]
ASSETS={
 'nikon':('000','e1000'), 'transfer':('001_transfer_stage','transfer_station'),
 'probe':('002_probe_station','probe_station'), 'zeiss':('003_zeiss','zeiss_upright'),
 'bonder':('004_wire_bonder','wire_bonder'), 'afm':('005_afm','cypher_s'),
 'tweezers':('006_tweezers','spring_tweezers'), 'beaker':('007_beaker','wet_bench_beaker'),
 'mirror':('008_mirror_mount','kinematic_mirror_mount'),
 'wafer':('009_wafer_transfer','wafer_transfer'),
 'squeeze':('010_squeeze_liquid','squeeze_liquid'),
 'door':('011_lid_open/latch_door','march_door'), 'lid':('011_lid_open/clamshell_lid','march_cs1701'),
 'spin':('012_spin_coater','spin_coater'),
 'fridge':('013_dilution_fridge','dilution_fridge'),
 'lockin':('014_lockin_bnc','lockin_bnc'),
 'sma':('015_sma_panel','sma_panel'),
 'mla':('016_mla','mla'),
 'etcher_2':('017_etcher_2','etcher_2'),
 'sink_1':('018_sink_1','sink_1'),
 'sink_2':('019_sink_2','sink_2'),
 'multi_hotplate':('020_multi_hotplate','multi_hotplate'),
 **{k:('021_tools/'+k,k) for k in ('steel','soft')}}


class EdgePinch:
    """Observe a push to a box tabletop's edge and a vertical tweezer pinch.

    The optional exception to clean-face protection is local to individual
    tip contacts. This monitor applies no forces and creates no constraints.
    Bench boxes are axis aligned; the chip and tool may rotate freely.
    """
    def __init__(self, sim):
        m = sim.m
        bench = m.geom('bench')
        self.bench = bench.id
        self.center = sim.d.geom_xpos[bench.id].copy()
        self.half = bench.size.copy()
        self.top = self.center[2]+self.half[2]
        self.tool = m.body('tool').id
        self.tips = {m.geom('tip_'+side+'_'+end).id:sgn for side,sgn in [('left',-1),('right',1)]
                     for end in ('face','arc')}
        self.force = np.zeros(6)
        self.edge = self.grasp = None
        self.support_at = self.grip_at = -1.
        self.push_from = -1.
        self.state = sim.extra['edge_pinch'] = dict(ready=False, vertical=False, overhang_m=0.)

    def contacts(self, s, R, size):
        m, d, chip = s.m, s.d, s.chip_geom
        center = d.geom_xpos[chip]
        if center[2] < self.top-.001 and s.sample_fault is None:
            s.sample_fault = s.nikon_fault = dict(reason='chip_fell_off_bench',time=float(d.time),
                                                   a='chip_geom',b='bench')
        dx,dy = center[0]-self.center[0],center[1]-self.center[1]
        rx,ry = self.half[0]-abs(dx),self.half[1]-abs(dy)
        near = min(rx,ry)<.010 and abs(center[2]-size[2]-self.top)<.0003 and R[2,2]>.995
        # Allow up to 5 ms contact chatter; only simultaneous *loaded*
        # contacts count as a grip. Losing both clears permission to carry.
        if d.time-self.grip_at>.005:self.grasp=None
        self.state.update(ready=False,vertical=False,overhang_m=0.)
        if not near and self.grasp is None:
            self.edge=None
            return ()
        axis = int(rx>ry)
        side = 1 if (dx,dy)[axis]>=0 else -1
        room = (rx,ry)[axis]
        edge = (axis,side)
        if not near or self.edge!=edge:
            self.edge = edge if near else None
            self.push_from = self.support_at = -1.
        overhang = float(np.abs(R[axis])@size)-room
        if near:self.state['overhang_m']=max(0.,overhang)
        alignment = d.xmat[self.tool].reshape(3,3)[:,0]@R[:,2]
        top=[];bottom=set();pushing=False
        for i in np.flatnonzero((d.contact.geom1==chip)|(d.contact.geom2==chip)):
            c=d.contact[i]
            if c.dist>0 or chip not in (c.geom1,c.geom2):continue
            other = c.geom2 if chip==c.geom1 else c.geom1
            if other!=self.bench and other not in self.tips:continue
            mj.mj_contactForce(m,d,i,self.force)
            loaded = self.force[0]>1e-6
            if other==self.bench:
                if loaded:self.support_at=d.time
                continue
            n = c.frame[:3]*(1 if chip==c.geom1 else -1)
            nz = n@R[:,2]
            if loaded and abs(nz)<.25 and n[axis]*side<-.5:pushing=True
            if abs(alignment)<=.90 or abs(nz)<=.5:continue
            if self.grasp is None and (c.pos[axis]-self.center[axis])*side<self.half[axis]:continue
            local = (c.pos-center)@R
            j = int(abs(local[1])>abs(local[0]))
            if abs(local[j])<size[j]-.0015:continue
            strip = (j+1)*(1 if local[j]>0 else -1)
            jaw = self.tips[other]
            # A nearly tangent cylinder-box manifold can flip the normal.
            # Identify the face by chip-local height and the normal axis.
            if jaw*alignment>0 and local[2]>size[2]-.00012:top.append((i,(strip,jaw),loaded))
            if loaded and jaw*alignment<0 and local[2]<-size[2]+.00012:bottom.add((strip,-jaw))
        supported = near and d.time-self.support_at<.025
        if supported and pushing:self.push_from=max(self.push_from,room)
        ready = (supported and .0005<=overhang<=.004 and room>=.0005
                 and self.push_from-room>=.00025)
        self.state['ready']=bool(ready)
        if not ready and self.grasp is None:return ()
        for _,key,loaded in top:
            if loaded and key in bottom and (self.grasp is None or key==self.grasp):
                self.grasp=key
                self.grip_at=d.time
                self.state['vertical']=True
                break
        return {i for i,key,_ in top if self.grasp is None or key==self.grasp}


def afm_guard(sim, name, value, action):
    """Service sequence for both the isolated scanner and its mounted fixtures."""
    q = sim.q
    service = sim.meta.get('cantilever_service')
    if service and name in ('cantilever_lift', 'drawer_travel'):
        drawer_min = float(service['drawer_min_m'])
        lift_max = float(service['max_docked_lift_rad'])

        def target(joint):
            # Mounted controls have qualified names and can release a drive.
            key = getattr(sim, 'prefix', '') + joint
            requested = action.get(key, sim.targets.get(joint))
            return q(joint) if requested is None else float(requested)

        # Check measured, pending and simultaneous commands. Otherwise the
        # holder can rise while the drawer is still moving back under the head.
        if name == 'cantilever_lift' and value > lift_max:
            if min(q('drawer_travel'), target('drawer_travel')) < drawer_min:
                return 'Withdraw scanner drawer before lifting cantilever holder'
        if name == 'drawer_travel' and value < drawer_min:
            if max(q('cantilever_lift'), target('cantilever_lift')) > lift_max:
                return 'Lower cantilever holder before returning scanner drawer'

    if name == 'scanner_latch_angle':
        if value < .65 and q('drawer_travel') > .005:
            return 'Return scanner drawer before engaging latch'
        if value > .10 and (q('door_angle') > -1.1 or q('approach_z') > -.00125):
            return 'Open the door and lower the sample platform first'
    if name == 'door_angle':
        if value > -1.1 and q('drawer_travel') > .005:
            return 'Return scanner drawer before closing door'
        if value < -.04 and q('door_latch_angle') < .5 and q('door_angle') > -.04:
            return 'Release enclosure latch first'
    if name == 'drawer_travel' and value > .004:
        if q('scanner_latch_angle') < .65 or q('door_angle') > -1.1:
            return 'Open door and release scanner latch first'
    if name == 'engage_angle' and value > -2.5:
        if q('scanner_latch_angle') > .10 or q('drawer_travel') > .005:
            return 'Dock and lock the scanner before raising the platform'


class Simulation:
    def __init__(self,asset,fixtures=True,model=None,*,meta=None):
        self.asset=asset
        if meta is not None and model is not None:
            self.root=ROOT;self.meta=meta
        else:
            folder,name=ASSETS[asset];self.root=ROOT/folder
            self.meta=json.loads((self.root/'asset.json').read_text())
        self.fixtures=fixtures;self.guard_events=[];self.controller=None
        self.monitors=[]  # optional callables run after every physics step (task measurements)
        if model is not None:
            self.m=model
        elif fixtures and self.meta.get('tool_spec',{}).get('guide') == 'None':
            self.m=mj.MjModel.from_xml_path(str(self.root/'fixture.xml'))
        elif (self.meta.get('fixture') or {}).get('grip_site'):
            fx=self.meta['fixture'];tree=ET.parse(self.root/(name+'.xml'));top=tree.getroot()
            top.find('compiler').set('meshdir',str(self.root/'assets/meshes'))
            ET.SubElement(top.find('worldbody'),'body',name=fx['mocap'],mocap='true',pos='0 0 .5')
            eq=top.find('equality')
            if eq is None:eq=ET.SubElement(top,'equality')
            # One hand fixture may grip any of several declared bodies (fx['targets']); the beaker has one.
            for target in fx.get('targets') or [fx]:
                ET.SubElement(eq,'weld',name=target['weld'],body1=fx['mocap'],body2=target['body'],active='false',solref='.004 1',solimp='.99 .999 .0001')
            # Liquid display markers become mocap bodies after the hand fixture, which stays mocap 0.
            markers=set((self.meta.get('dispense') or {}).get('markers',[]))
            if markers:
                world=top.find('worldbody')
                for parent in list(top.iter('body')):
                    for child in [c for c in parent.findall('body') if c.get('name') in markers]:
                        parent.remove(child);child.set('mocap','true');world.append(child)
            self.m=mj.MjModel.from_xml_string(ET.tostring(top,encoding='unicode'))
        elif (self.meta.get('beam') or {}).get('spot_marker'):
            # The beam spot marker becomes a mocap body; beam.py moves it to where the ray meets the target card.
            tree=ET.parse(self.root/(name+'.xml'));top=tree.getroot()
            top.find('compiler').set('meshdir',str(self.root/'assets/meshes'))
            world=top.find('worldbody');marker=self.meta['beam']['spot_marker']
            for parent in list(top.iter('body')):
                for child in [c for c in parent.findall('body') if c.get('name')==marker]:
                    parent.remove(child);child.set('mocap','true');world.append(child)
            self.m=mj.MjModel.from_xml_string(ET.tostring(top,encoding='unicode'))
        else:
            path = self.root/(name+'.xml')
            shells = ROOT/'publish/github-sim/robotics/workcells/surfaces'/(asset+'.xml')
            if shells.is_file():
                # Keep the signed instrument source and archive valid. Local
                # scenes supplement its proxies with the same CAD shells as
                # the browser. The original standalone archive has no shells.
                if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
                from robotics.workcells.scene import add_surfaces
                top=ET.parse(path).getroot()
                compiler=top.find('compiler')
                compiler.set('meshdir',str(self.root/compiler.get('meshdir','')))
                add_surfaces(top,shells)
                self.m=mj.MjModel.from_xml_string(ET.tostring(top,encoding='unicode'))
            else:self.m=mj.MjModel.from_xml_path(str(path))
        self.m.opt.enableflags|=mj.mjtEnableBit.mjENBL_MULTICCD
        if fixtures and self.meta.get('tweezers') and asset in ('mla','multi_hotplate'):
            # Reflected inertia of the two bench servo drives (kg m²).
            # The free tool in robot trials has no motors or added inertia.
            for joint in ('bend_L', 'bend_R'):
                self.m.dof_armature[self.m.joint(joint).dofadr[0]] = 1e-5
        self.sample=asset=='nikon' or 'sample_support' in self.meta
        if self.sample or asset=='tweezers':self.m.opt.impratio=10;self.m.opt.noslip_iterations=5
        self.d=mj.MjData(self.m)
        # Optional grip fixture (beaker) and quasi-static liquid, declared in asset.json.
        fx=self.meta.get('fixture') or {}
        self.grip_fixture=fx if fx.get('grip_site') else None;self.gripped=False
        if self.grip_fixture:
            self.grip_targets=[dict(site=t['grip_site'],body=t['body'],weld=self.m.equality(t['weld']).id) for t in fx.get('targets') or [fx]]
            self.grip_weld=self.grip_targets[0]['weld'];self.grip_target=None
        self.liquid=None
        if self.meta.get('liquid'):
            from liquid import Liquid
            self.liquid=Liquid(self,self.meta['liquid'])
        self.beam=None
        if self.meta.get('beam'):
            from beam import Beam
            self.beam=Beam(self,self.meta['beam'])
        self.joints={self.m.joint(i).name:i for i in range(self.m.njnt)
                     if (self.m.jnt_type[i]>=int(mj.mjtJoint.mjJNT_SLIDE) if self.sample or asset=='tweezers' else self.m.jnt_type[i]!=mj.mjtJoint.mjJNT_FREE)}
        self.drives={self.m.joint(int(self.m.actuator_trnid[i,0])).name:i for i in range(self.m.nu)
                     if self.sample or asset=='tweezers' or self.m.actuator_trntype[i]==mj.mjtTrn.mjTRN_JOINT}
        self.fixture_control_rates={}
        for name,rate in self.meta.get('fixture_control_rates',{}).items():
            rate=float(rate)
            if name not in self.drives or not math.isfinite(rate) or rate<=0:
                raise ValueError('Invalid fixture control rate for '+name)
            self.fixture_control_rates[name]=rate
        self.targets={name:0.0 for name in self.drives};self.mocap_target=np.array([0.,0.,.012])
        self.drive_gains=self.m.actuator_gainprm.copy();self.drive_bias=self.m.actuator_biasprm.copy()
        if asset=='nikon':
            sys.path.insert(0,str(ROOT/'000/src'));from microscope import Microscope,TorqueFixture
            self.controller=Microscope(self.m,self.d);self.fixture=TorqueFixture(self.controller)
        self.geom_names=[self.m.geom(i).name or '' for i in range(self.m.ngeom)]
        self.extra={};self.sample_fault=None;self.jaw_drives={}
        if self.sample:
            self.chip_geom=self.m.geom('chip_geom').id
            self.jaw_drives={name:self.drives[name] for name in ('jaw_left_angle','jaw_right_angle')}
            self.forbidden=tuple(self.meta.get('forbidden_contacts',['objective_']))
            self.allowed=set(self.meta.get('allowed_chip_contacts',[]))
            self.forbidden_geom=np.array([name.startswith(self.forbidden) for name in self.geom_names])
        self.detents={}
        self.detent_drag={}
        for spec in self.meta.get('detents',[]):
            joint=self.m.joint(spec['joint'])
            self.detents[joint.name]=(int(joint.qposadr[0]),int(joint.dofadr[0]),math.tau/spec['pitch'],
                                      spec.get('origin',0.),spec['peak'])
            if asset in ('transfer','probe'):
                # Authored dry friction includes the attached fixture. The
                # estimated free bearing drag is capped at 1% of peak load.
                # The detent potential and viscous damping are unchanged.
                v=int(joint.dofadr[0]);held=float(self.m.dof_frictionloss[v])
                self.detent_drag[joint.name]=(v,held,min(held,.01*spec['peak']))
        self.detent_forces=np.zeros(self.m.nv)
        module=asset+'_mechanics'
        self.mechanism=(importlib.import_module(module).Mechanism(self)
                        if self.sample and importlib.util.find_spec(module) else None)
        if not fixtures and asset!='nikon':
            for name,i in self.drives.items():
                if not self.m.actuator(i).name.startswith('robot_'):
                    self.m.actuator_gainprm[i]=0;self.m.actuator_biasprm[i]=0
        if not fixtures and asset=='nikon':
            for i in self.jaw_drives.values():
                self.m.actuator_gainprm[i]=0;self.m.actuator_biasprm[i]=0
        if not fixtures and not self.sample and asset!='tweezers':
            self.m.actuator_gainprm[:]=0;self.m.actuator_biasprm[:]=0
        self.window_switch = asset=='mla' and not fixtures
        if self.window_switch:
            for name in ('stage_x','stage_y','sash'):
                i=self.drives[name]
                self.m.actuator_gainprm[i]=self.drive_gains[i]
                self.m.actuator_biasprm[i]=self.drive_bias[i]
        # Button-operated vacuum wand (asset.json 'vacuum'): suction is physics, not a fixture, so it stays live in passive mode.
        self.vacuum=None
        if self.meta.get('vacuum'):
            from vacuum import Vacuum
            self.vacuum=Vacuum(self,self.meta['vacuum'])
        self.dispense=None
        if self.meta.get('dispense'):
            from dispense import Dispenser
            self.dispense=Dispenser(self,self.meta['dispense'])
        # Lid seal (asset.json 'seal'): breakaway torque of a closed chamber lid. Physics, so it stays live in passive mode.
        self.seal=None
        if self.meta.get('seal'):
            from seal import Seal
            self.seal=Seal(self,self.meta['seal'])
        # Threads a loose nut can be started on (asset.json 'threads'): a weld between the nut and a helical follower. Physics, so it stays live in passive mode.
        self.threads=None
        if self.meta.get('threads'):
            from thread import make
            self.threads=make(self,self.meta['threads'])
        self.fixture_tracking=build_fixture_tracking(self) if fixtures else {}
        self.reset()
    def reset(self,seed=0):
        self.rng=np.random.default_rng(seed);mj.mj_resetData(self.m,self.d);self.guard_events=[]
        self.released=set()
        self.detent_forces[:]=0
        for v,held,free in self.detent_drag.values():
            self.m.dof_frictionloss[v]=held if self.fixtures else free
        if self.fixtures:
            self.m.actuator_gainprm[:]=self.drive_gains
            self.m.actuator_biasprm[:]=self.drive_bias
        self._lock_prev={}
        self.station=None
        if 'switches' in self.meta:
            from station_mechanics import StationPhysics
            self.station=StationPhysics(self)
            for lock in self.meta.get('locks',[]):
                self.m.eq_data[self.m.equality(lock['name']).id,0]=0.
        if self.meta.get('plates'):
            self.temperatures=np.full(len(self.meta['plates']),24.)
        self.targets={name:0. for name in self.drives};self.mocap_target=np.array([0.,0.,.012])
        self.mocap_quat_target=np.array([1.,0.,0.,0.])
        if self.controller:self.controller.sync();self.fixture.targets.clear()
        if 'light_path_travel' in self.joints and self.asset!='nikon':
            self.d.qpos[self.m.joint('light_path_travel').qposadr[0]]=.012
            self.targets['light_path_travel']=.012
            self.d.ctrl[self.drives['light_path_travel']]=.012
        for name,value in self.meta.get('initial_joint_positions',{}).items():
            self.d.qpos[self.m.joint(name).qposadr[0]]=float(value)
            if name in self.drives:
                self.targets[name]=float(value);self.d.ctrl[self.drives[name]]=float(value)
        if self.asset=='tweezers':
            self._hold_tweezers(False)
        if self.asset=='nikon':
            for nd in ('nd4_travel','nd8_travel','nd16_travel'):
                self.d.qpos[self.m.joint(nd).qposadr[0]]=self.targets[nd]=self.d.ctrl[self.drives[nd]]=.006
        if self.sample:self.sync_sample_reset()
        if self.liquid:self.liquid.reset()
        if self.vacuum:self.vacuum.reset()
        if self.dispense:self.dispense.reset()
        if self.seal:self.seal.reset()
        if self.threads:self.threads.reset()
        mj.mj_forward(self.m,self.d)
        if self.beam:self.beam.show();mj.mj_forward(self.m,self.d)
        if self.grip_fixture:
            self.gripped=False;self.grip_target=None
            for target in self.grip_targets:self.d.eq_active[target['weld']]=0
            self.home_fixture()
        return self.observe()
    def home_fixture(self,site=None):
        """Park the grip fixture above the grip site (call after changing the initial pose)."""
        fx=self.grip_fixture
        self.mocap_target=self.site(site or fx['grip_site'])+np.array(fx['home_offset_m'])
        self.fixture_reference=self.mocap_target.copy()
        self.d.mocap_pos[0]=self.mocap_target;self.mocap_quat_target=np.array([1.,0.,0.,0.]);self.d.mocap_quat[0]=self.mocap_quat_target
        mj.mj_forward(self.m,self.d)
    def _grip(self,close):
        """Engage the fixture weld at the current relative pose, or release it."""
        fx=self.grip_fixture
        if not close:
            for target in self.grip_targets:self.d.eq_active[target['weld']]=0
            self.gripped=False;self.grip_target=None;return None
        if self.gripped:return None
        # Nearest declared grip site; it must be within the capture radius.
        gap,target=min(((float(np.linalg.norm(self.d.mocap_pos[0]-self.site(t['site']))),t) for t in self.grip_targets),key=lambda x:x[0])
        if gap>fx['capture_radius_m']:return fx.get('refusal','Move the fixture to the beaker grip site before gripping')
        i=target['weld'];self.grip_target=self.m.body(target['body']).name
        b=self.m.body(target['body']).id;q1=self.d.mocap_quat[0];inv=np.zeros(4);mj.mju_negQuat(inv,q1)
        rel=np.zeros(3);mj.mju_rotVecQuat(rel,self.d.xpos[b]-self.d.mocap_pos[0],inv)
        relq=np.zeros(4);mj.mju_mulQuat(relq,inv,self.d.xquat[b])
        self.m.eq_data[i,:3]=0;self.m.eq_data[i,3:6]=rel;self.m.eq_data[i,6:10]=relq;self.m.eq_data[i,10]=1
        self.d.eq_active[i]=1
        self.gripped=True
        if self.station:self.station.grip_line(self.grip_target)
        return None
    def q(self,name):return float(self.d.qpos[self.m.joint(name).qposadr[0]])
    def site(self,name):return self.d.site(name).xpos.copy()
    def _hold_tweezers(self,hold):
        """Pick up at the measured pose; releasing leaves only the passive springs."""
        eq=self.m.equality('tool_fixture_weld').id
        if hold and self.d.eq_active[eq]:return
        q=int(self.m.joint('tool_free').qposadr[0])
        self.mocap_target=self.d.qpos[q:q+3].copy()
        self.mocap_quat_target=self.d.qpos[q+3:q+7].copy()
        self.d.mocap_pos[0]=self.mocap_target
        self.d.mocap_quat[0]=self.mocap_quat_target
        self.d.eq_active[eq]=hold
        if not hold:
            for name in ('jaw_left_angle','jaw_right_angle'):
                self.release(name)
                self.targets[name]=self.d.ctrl[self.drives[name]]=0.
    def sync_sample_reset(self):
        """Initialize fixture from the actual tool pose, never the chip."""
        self.nikon_fault=self.sample_fault=None
        self.extra={}
        self.tool_speed=.10
        if self.controller:self.controller.sync()
        q=self.m.joint('tool_free').qposadr[0]
        self.mocap_target=self.d.qpos[q:q+3].copy()
        self.mocap_quat_target=self.d.qpos[q+3:q+7].copy()
        self.d.mocap_pos[0]=self.mocap_target
        self.d.mocap_quat[0]=self.mocap_quat_target
        self.d.eq_active[self.m.equality('tool_fixture_weld').id]=self.fixtures
        mj.mj_forward(self.m,self.d)
        self.edge_pinch=EdgePinch(self) if self.m.geom('bench').type[0]==mj.mjtGeom.mjGEOM_BOX else None
        if self.fixtures:
            for name in self.meta.get('springs',[]):
                self.release(name)
        if self.mechanism:self.mechanism.reset()
    sync_nikon_reset=sync_sample_reset
    def release(self,name):
        if self.controller and name in self.controller.slides:
            self.targets.pop(name,None)
        elif self.controller and name=='turret_angle':
            self.controller.target=None
        elif name in self.detents or name in self.meta.get('springs',[]):
            self.released.add(name)
            i=self.drives[name]
            self.m.actuator_gainprm[i]=0;self.m.actuator_biasprm[i]=0
            if name in self.detent_drag:
                v,_,free=self.detent_drag[name]
                self.m.dof_frictionloss[v]=free
    def command(self,action):
        if not self.fixtures:raise ValueError('Bench fixture actions are disabled; drive a robot or use contacts/wrenches.')
        accepted={}
        for name,value in action.items():
            if name=='press' and self.station:
                self.station.press(value)
                accepted[name]=value
                continue
            if name=='release':
                self.release(value)
                accepted[name]=value
                continue
            if name.startswith('aux_') and self.mechanism:
                accepted[name]=value
                continue
            if name=='tool_position':
                value=np.asarray(value,dtype=float)
                if value.shape!=(3,) or not np.all(np.isfinite(value)):raise ValueError('tool_position must be a finite 3D vector')
                if self.asset=='tweezers':self._hold_tweezers(True)
                if not self.sample and self.asset!='tweezers' and not self.grip_fixture:raise ValueError('No tool fixture')
                bounds=([-.8,-.8,-.001],[.8,.8,.65]) if self.sample else self.grip_fixture['workspace_m'] if self.grip_fixture else ([-.14,-.14,.005],[.14,.14,.08])
                self.mocap_target=np.clip(value,*bounds);accepted[name]=self.mocap_target.tolist();continue
            if name=='tool_quaternion':
                value=np.asarray(value,dtype=float)
                if value.shape!=(4,) or not np.all(np.isfinite(value)):
                    raise ValueError('tool_quaternion must be a finite wxyz quaternion')
                if not self.sample and self.asset!='tweezers' and not self.grip_fixture:raise ValueError('No tool fixture')
                scale=float(np.max(np.abs(value)))
                if scale==0:raise ValueError('tool_quaternion must be nonzero')
                if self.asset=='tweezers':self._hold_tweezers(True)
                value=value/scale;value=value/np.linalg.norm(value)
                if np.dot(value,self.d.mocap_quat[0])<0:value=-value
                self.mocap_quat_target=value
                accepted[name]=value.tolist();continue
            if name=='grip':
                if not isinstance(value,(bool,np.bool_)):raise ValueError('grip must be a boolean')
                if self.asset=='tweezers':
                    self._hold_tweezers(bool(value));accepted[name]=bool(value);continue
                if not self.grip_fixture:raise ValueError('No grip fixture')
                reason=self._grip(bool(value))
                if reason:self.guard_events.append(dict(time=float(self.d.time),control=name,reason=reason))
                else:accepted[name]=bool(value)
                continue
            value=float(value)
            if not math.isfinite(value):raise ValueError('Actions must be finite')
            if self.sample and name=='tool_speed':
                self.tool_speed=max(.0001,min(.10,value));accepted[name]=self.tool_speed;continue
            if self.asset=='nikon':
                if name=='release_splitter':
                    self.targets.pop('light_path_travel',None);accepted[name]=True;continue
                if name in ('kx','ky','coarse','fine'):
                    self.fixture.targets[name]=value;accepted[name]=value;continue
                if name=='turret':
                    if int(value)!=value:raise ValueError('Select a whole objective station')
                    self.controller.select(int(value));accepted[name]=int(value);continue
                if name not in self.controller.slides and name not in self.jaw_drives:
                    raise ValueError('Unknown Nikon control '+name)
            if name not in self.drives:raise KeyError('No fixture actuator for '+name)
            reason=None
            if self.asset=='transfer' and self.meta.get('rotation_mechanism'):
                locked=self.q('rotation_lock_angle')>=self.meta['rotation_mechanism']['lock_threshold_rad']
                if name=='sample_theta_angle' and locked:reason='Release the rotation clamp before coarse rotation'
                if name=='rotation_fine_knob_angle' and not locked:reason='Lock the coarse rotation before fine adjustment'
                envelope=self.meta.get('service_envelope')
                if envelope and name==envelope['coarse_joint'] and not envelope['coarse_range_rad'][0]<=value<=envelope['coarse_range_rad'][1]:
                    reason=envelope['reason']
            if self.asset=='afm':
                reason = afm_guard(self, name, value, action)
            if reason:self.guard_events.append(dict(time=float(self.d.time),control=name,reason=reason));continue
            i=self.drives[name]
            if name in self.released:
                self.released.discard(name)
                self.m.actuator_gainprm[i]=self.drive_gains[i]
                self.m.actuator_biasprm[i]=self.drive_bias[i]
                if name in self.detent_drag:
                    v,held,_=self.detent_drag[name]
                    self.m.dof_frictionloss[v]=held
            if self.m.actuator_ctrllimited[i]:value=float(np.clip(value,*self.m.actuator_ctrlrange[i]))
            if self.station:self.station.pulses.pop(name,None)
            self.targets[name]=value;accepted[name]=value
        if self.mechanism:self.mechanism.command(accepted)
        return accepted
    def _lock(self,name,active):
        i=self.m.equality(name).id
        if active and not self._lock_prev.get(name,False):
            j=int(self.m.eq_obj1id[i]);self.m.eq_data[i,0]=self.d.qpos[self.m.jnt_qposadr[j]]
        self.d.eq_active[i]=active;self._lock_prev[name]=active
    def update_interlocks(self):
        if self.asset=='transfer' and self.meta.get('rotation_mechanism'):
            locked=self.q('rotation_lock_angle')>=self.meta['rotation_mechanism']['lock_threshold_rad']
            self._lock('rotation_coarse_lock',locked)
            self._lock('rotation_fine_lock',not locked)
        if self.asset=='afm':
            door=self.q('door_angle');out=self.q('drawer_travel')>.005
            # On the wired bench the approach motor holds position on power loss.
            offline = hasattr(self, 'arc_status') and not self.arc_status()[1]
            self._lock('scanner_lock',door>-1.1 or self.q('approach_z')>-.00125 or out)
            self._lock('approach_lock',offline or self.q('scanner_latch_angle')>.10 or out)
            self._lock('door_lock',(self.q('door_latch_angle')<.5 and door>-.04) or (out and door>-1.15))
            self._lock('drawer_lock',self.q('scanner_latch_angle')<.65 or door>-1.1)

    def before_step(self):
        previous_controls={name:float(self.d.ctrl[self.drives[name]])
                           for name in self.fixture_control_rates} if self.fixtures or self.window_switch else {}
        if self.window_switch:
            for name in previous_controls:
                self.d.ctrl[self.drives[name]]=self.targets[name]
        self.update_interlocks()
        if self.controller:
            if self.fixtures:self.fixture.apply()
            self.controller.before_step(self.targets if self.fixtures else None)
            if self.fixtures:
                delta=.12*self.m.opt.timestep
                for name,i in self.jaw_drives.items():
                    self.d.ctrl[i]+=max(-delta,min(delta,self.targets[name]-self.d.ctrl[i]))
        elif self.fixtures:
            for name,i in self.drives.items():
                if name in self.jaw_drives:
                    delta=.12*self.m.opt.timestep
                    self.d.ctrl[i]+=max(-delta,min(delta,self.targets[name]-self.d.ctrl[i]))
                elif self.asset=='afm':
                    rate=.05 if name=='drawer_travel' else .8 if name=='door_angle' else 2.
                    delta=rate*self.m.opt.timestep
                    self.d.ctrl[i]+=max(-delta,min(delta,self.targets[name]-self.d.ctrl[i]))
                elif self.asset=='tweezers':self.d.ctrl[i]+=np.clip(self.targets[name]-self.d.ctrl[i],-.04*self.m.opt.timestep,.04*self.m.opt.timestep)
                else:self.d.ctrl[i]=self.targets[name]
        if self.fixtures:apply_fixture_tracking(self,self.fixture_tracking)
        # Bound the explicit fixture's actuator target, not the physical joint.
        # Large focus target jumps can cross a thin slide before contact is
        # detected. Contact forces and the original actuator force limits still
        # determine the actual motion; external robot motion is not clamped.
        for name,previous in previous_controls.items():
            delta=self.fixture_control_rates[name]*self.m.opt.timestep
            i=self.drives[name]
            self.d.ctrl[i]=np.clip(self.d.ctrl[i],previous-delta,previous+delta)
        if (self.sample or self.asset=='tweezers' or self.grip_fixture) and self.fixtures:
            linear,angular=(self.tool_speed,1.) if self.sample else (self.grip_fixture['linear_speed_m_s'],self.grip_fixture['angular_speed_rad_s']) if self.grip_fixture else (.025,.8)
            # Slow fixture motion prevents impulses; the sample is only moved by contact.
            delta=self.mocap_target-self.d.mocap_pos[0];step=linear*self.m.opt.timestep
            if self.station and self.station.tweezer:
                # Smooth the bench's 50 Hz handle targets at the 1 kHz physics rate.
                # Abruptly stopping the handle every 20 ms shakes loose a thin die.
                factor = self.m.opt.timestep / .022
                self.fixture_reference += factor * (self.mocap_target-self.fixture_reference)
                delta = factor * (self.fixture_reference-self.d.mocap_pos[0])
            self.d.mocap_pos[0]+=delta*min(1.,step/max(float(np.linalg.norm(delta)),1e-12))
            # SLERP follows the shortest rotation.
            # The weld moves the physical tool; the free chip is never posed.
            current=self.d.mocap_quat[0];target=self.mocap_quat_target.copy()
            dot=float(np.dot(current,target))
            if dot<0:target=-target;dot=-dot
            half_angle=math.acos(float(np.clip(dot,-1.,1.)))
            fraction=min(1.,angular*self.m.opt.timestep/max(2*half_angle,1e-12))
            if half_angle<1e-6:q=(1-fraction)*current+fraction*target
            else:q=(math.sin((1-fraction)*half_angle)*current+math.sin(fraction*half_angle)*target)/math.sin(half_angle)
            self.d.mocap_quat[0]=q/np.linalg.norm(q)
        for q,v,w,origin,peak in self.detents.values():
            self.detent_forces[v]=-peak*math.sin(w*(self.d.qpos[q]-origin))
        if self.station:self.station.before_step()
        if self.mechanism:self.mechanism.before_step()
        if self.liquid:self.liquid.update(self.m.opt.timestep)
        if self.vacuum:self.vacuum.update()
        if self.seal:self.seal.update()
        if self.threads:self.threads.update()
    def step(self,action=None,seconds=.02,*,observe=True):
        if action:self.command(action)
        solve=getattr(self,'solver_step',mj.mj_step)
        for _ in range(max(1,round(seconds/self.m.opt.timestep))):
            self.before_step()
            if self.detents:self.d.qfrc_applied[:]+=self.detent_forces
            advanced=solve(self.m,self.d)
            if self.detents:self.d.qfrc_applied[:]-=self.detent_forces
            if advanced is False:break
            if self.dispense:self.dispense.update()
            if self.beam:self.beam.show()
            for monitor in self.monitors:monitor()
            if self.station:self.station.after_step()
            if self.sample and self.sample_fault is None:
                if self.mechanism:self.mechanism.after_step()
                self.check_nikon_contacts()
                if self.sample_fault:break
        if observe:return self.observe()
    def check_nikon_contacts(self):
        """Latch the first forbidden contact, including between policy ticks."""
        chip=self.chip_geom;d=self.d
        R=d.geom_xmat[chip].reshape(3,3);size=self.m.geom_size[chip]
        permitted=self.edge_pinch.contacts(self,R,size) if self.edge_pinch else ()
        contacts=d.contact
        # Skip unrelated contacts without materializing a Python object for
        # every bench support. Both face tests below require the contact to
        # be within 120 µm of the top or above it. Keep a generous margin.
        g1,g2=contacts.geom1,contacts.geom2
        near_face=((contacts.pos-d.geom_xpos[chip])@R[:,2])>size[2]-.0002
        candidates=(self.forbidden_geom[g1]|self.forbidden_geom[g2]|
                    (((g1==chip)|(g2==chip)) & near_face))
        for i in np.flatnonzero(candidates):
            c=contacts[i]
            if c.dist>0:continue
            a=self.geom_names[c.geom1];b=self.geom_names[c.geom2]
            reason=None
            if a.startswith(self.forbidden) or b.startswith(self.forbidden):
                reason=('slide_collision' if 'stamp_tilt__Glass_stamp_slide' in (a,b)
                        and 'Objective' not in a+b else 'objective_collision')
            elif i not in permitted and chip in (c.geom1,c.geom2) and a not in self.allowed and b not in self.allowed:
                local=(c.pos-d.geom_xpos[chip])@R
                normal=(c.frame[:3]@R[:,2])*(1 if c.geom1==chip else -1)
                inboard=abs(local[0])<size[0]-4e-5 and abs(local[1])<size[1]-4e-5
                if (normal>.25 and local[2]>size[2]-.00012) or (inboard and local[2]>size[2]-5e-5):
                    reason='chip_face_touched'
            if reason:
                self.sample_fault=self.nikon_fault=dict(reason=reason,time=float(d.time),a=a,b=b)
                break
    def contact_info(self,geom=None):
        out=[];force=np.zeros(6)
        contacts=self.d.contact
        if geom is not None:
            indices = np.flatnonzero((contacts.geom1 == geom) | (contacts.geom2 == geom))
        elif hasattr(self, "contact_scope"):
            indices = np.flatnonzero(self.contact_scope[contacts.geom].any(axis=1))
        else:
            indices = range(len(contacts))
        for i in indices:
            c=contacts[i]
            mj.mj_contactForce(self.m,self.d,i,force)
            out.append(dict(a=self.m.geom(c.geom1).name,b=self.m.geom(c.geom2).name,normal_N=float(force[0]),penetration_m=max(0.,-float(c.dist))))
        return out
    def observe(self):
        return dict(asset=self.asset,time=float(self.d.time),q={name:self.q(name) for name in self.joints},
            sites={self.m.site(i).name:self.d.site(i).xpos.tolist() for i in range(self.m.nsite)},
            objective=self.controller.objective() if self.controller else None,
            contacts=self.contact_info(),warnings=self.d.warning.number.tolist(),guard_events=self.guard_events[-5:],
            **({'extra':self.station.state()} if self.station else {}),
            **({'sample_fault':self.sample_fault,'extra':self.extra.copy(),'tool_speed':self.tool_speed} if self.sample else {}),
            **({'nikon_fault':self.nikon_fault} if self.controller else {}),
            **({'liquid':self.liquid.state()} if self.liquid else {}),
            **({'beam':self.beam.state()} if self.beam else {}),
            **({'vacuum':self.vacuum.state()} if self.vacuum else {}),
            **({'dispense':self.dispense.state()} if self.dispense else {}),
            **({'seal':self.seal.state()} if self.seal else {}),
            **({'threads':self.threads.state()} if self.threads else {}),
            **({'fixture':dict(gripped=self.gripped,**({'holding':self.grip_target} if len(self.grip_targets)>1 else {}),position=self.d.mocap_pos[0].tolist(),quaternion=self.d.mocap_quat[0].tolist())} if self.grip_fixture else {}))
    def poses(self):
        return {self.m.body(i).name:dict(p=self.d.xpos[i].tolist(),q=self.d.xquat[i].tolist()) for i in range(1,self.m.nbody)}
