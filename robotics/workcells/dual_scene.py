"""Assemble interchangeable left and right robots on the original instrument bench."""
from copy import deepcopy
import json
import math
from xml.etree import ElementTree as ET
from .runtime import HERE, task_spec, tasks

SIDES=('left','right')
REFS={'name','class','childclass','mesh','material','joint','joint1','joint2',
      'body','body1','body2','geom1','geom2','site','tendon','texture'}
STANDS={
    'yam7': ('yam7','yam'),
    'yam7-wuji': ('yam7','wuji'),
    'yam7-sharpa': ('yam7','sharpa'),
    'panda': ('panda','panda'),
    'bridge-wuji': ('panda','wuji'),
    'bridge-sharpa': ('panda','sharpa'),
    'bridge-rm75': ('rm75','sharpa'),
    'bridge-panda': ('panda','panda'),
    'bridge-ur5e': ('ur5e','panda'),
    'bridge-yam': ('yam','yam'),
}
PARK=[0,-.65,0,-2.4,0,1.75,.785,.028]
PANDA=dict(arm_joints=['joint'+str(i) for i in range(1,8)],
           hand_joints=['finger_joint1','finger_joint2'],
           arm_actuators=['actuator'+str(i) for i in range(1,8)],
           hand_actuators=['actuator8','actuator9'],parallel=True,home=PARK,
           pads=[[side+'_pad_'+str(i) for i in range(1,6)] for side in SIDES])

def catalog():
    """Prepared robot tasks with reference joint targets for their fixed mounts."""
    specs=[]
    for name in tasks():
        s=task_spec(name)
        side='left' if s['base'][0]<0 else 'right'
        base=[.53 if side=='left' else -.53,-.55,.019,math.pi/2]
        if s['asset']=='probe':
            # Horizontal distance between the two Z screw axes at reset.
            base=[.17985,-.57,.019,math.pi/2]
        specs.append(dict(s,id=name.replace('robot.','dual.',1),primary=side,
                          companion=dict(base=base,home=PARK.copy())))
    probe=deepcopy(next(t for t in specs if t['asset']=='probe'))
    probe.update(id='dual.probe.both',title='Probe station · Land both probes',
        goal='Land both probes and measure 1 kΩ',
        description='Both tips start raised. Grip both Z micrometers at the same time and turn each until its needle lands. Release and withdraw both grippers with a stable 1 kΩ reading.')
    init=probe['initial']
    for key in ('z_angle','z_travel'):init['right_'+key]=init['left_'+key]
    init['right_bend']=0.
    for frame in probe['frames']:
        frame[1]=frame[1].replace('the left Z adjuster','both Z adjusters').replace('the probe onto pad A','both probes onto A and B')
    score=dict(probe['score'],joint='right_z_travel',allowed=['right_z_knob__right_z_grip'])
    probe['companion'].update(home=probe['home'].copy(),score=score,frames=deepcopy(probe['frames']))
    probe['concurrent_s']=.15
    additional=[json.loads(f.read_text()) for f in sorted((HERE/'dual_specs').glob('*.json'))]
    from .embodiments.dex import illuminate
    schemas=json.loads((HERE/'embodiments/catalog.json').read_text())
    alternatives=[]
    for f in sorted((HERE/'embodiments').glob('probe_*.json')):
        profile=json.loads(f.read_text());t=deepcopy(probe)
        arm,hand=profile['robots']['left']
        schema=schemas[arm+'_'+hand]
        t.update(id='dual.probe.'+arm,hardware=schema,robots=profile['robots'],
                 model='dual-probe-'+arm,jitter=profile.get('jitter',t['jitter']))
        t['initial'].update(profile.get('initial',{}))
        for k,p in assignments(t).items():
            p.update(home=profile['home'],base=profile['base'][k],frames=profile['frames'])
        alternatives.append(t)
    for hand in ('wuji','sharpa'):
        t=illuminate(hand)
        t.update(model='dual-nikon-'+hand,
                 hardware=dict(left=schemas['panda_'+hand+'_left'],right=deepcopy(PANDA)))
        alternatives.append(t)
    return [probe,*additional,*alternatives,*specs]

def challenges():
    """Instrument workflows on a robot bench, without fixture policies."""
    from tasks import TASKS
    return {k:v for k,v in TASKS.items() if v['asset']!='tweezers'}

def spec_for(name):
    if isinstance(name,dict):return deepcopy(name)
    if name.startswith('stand.'):
        _,profile,workflow=name.split('.',2)
        return stand_spec(workflow,profile)
    for t in catalog():
        if name in (t['id'], t['id'].replace('dual.','robot.')):return t
    old=challenges()[name]
    t=next(t for t in catalog() if t['asset']==old['asset'])
    # Screws that the fixtures move continuously need repeated grasps by a
    # robot. Change the episode budget, never the instrument's dwell times.
    return dict(id=name,asset=old['asset'],workflow=name,title=old['title'],
                seconds=20*old['seconds'],jitter=t['jitter'],camera=t['camera'],
                primary='right',base=[.53,-.55,.019,math.pi/2],home=PARK.copy(),
                score={},frames=[],initial={},
                companion=dict(base=[-.53,-.55,.019,math.pi/2],home=PARK.copy()))

def assignments(spec):
    return {side:spec if spec['primary']==side else spec['companion'] for side in SIDES}


def bridge_home(arm,hand,side,asset):
    """Joint angles for the low bench, raised instruments and full AFM door arc."""
    from .embodiments.dex import digits
    if arm=='panda' and hand=='panda':
        bench=[-.41899,.85295,.45198,-2.70583,.61423,3.49335,1.68005]
        raised=[-.55589,1.10341,.27916,-2.49191,.43790,3.49683,1.53806]
        afm=[-.45055,.83785,-.44951,-2.50172,-1.28979,3.67848,2.84730]
    elif arm=='panda':
        bench=[-.82165,1.09310,.94780,-2.76228,-2.22015,1.43183,.38659]
        raised=[-.81730,1.13965,.56973,-2.62635,-2.56407,1.59226,.41940]
        afm=[-1.37158,.60711,.77750,-2.82447,-2.65207,2.00437,.21067]
    elif arm=='rm75':
        bench=[-.24706,1.80519,1.30440,2.11093,.80019,-2.16400,-.62826]
        raised=[-.65576,1.93565,.85278,2.03131,.34930,-1.79563,-.70895]
        afm=[-.61479,1.03129,.31270,2.29600,.44735,-1.05039,-.25737]
    elif arm=='yam':
        bench=[.00380,1.97059,.70106,-.20395,-.13190,-1.55735]
        raised=[-.31387,2.36085,.79671,.04563,-.14954,-1.87315]
        afm=[-.61636,2.09961,1.14918,-.61550,-.08093,-2.04440]
    elif arm=='ur5e':
        # The lateral shoulder offsets do not mirror, so each arm has its own IK.
        if side=='left':
            bench=[-.41885,-.78991,2.77658,2.59796,-1.73405,2.71491]
            raised=[-.05514,-.44044,2.59691,2.49961,-1.75850,3.07916]
            afm=[.33934,-.92678,2.04263,.43339,1.73723,.33231]
        else:
            bench=[-.53143,-.92105,2.30891,.18419,1.43540,2.61254]
            raised=[-.80465,-.64998,2.20606,.05000,1.44720,2.34082]
            afm=[-1.08384,-.91329,2.05170,.50975,1.45884,2.05898]
    else:raise ValueError('Unknown crossbar arm: '+arm)
    q={'bench':bench,'afm':afm}.get(asset,raised)
    if arm=='yam':
        # Roll the wrist camera below the gripper at rest. The mast
        # covers the more distant tabletop targets.
        q[5]+=3*math.pi/4
    if side=='left':
        mirror={'panda':(0,2,4,6),'rm75':(0,2,4,6),'yam':(0,4,5),'ur5e':()}
        for i in mirror[arm]:q[i]=-q[i]
        if arm=='panda':q[6]+=math.pi/2
    return q+([.6*a for a in digits(hand,False)] if hand in ('wuji','sharpa') else [.024])


def stand_spec(workflow,profile):
    """Keep the instrument task and grader; replace the supports and robots."""
    from . import floor, mounts
    if workflow=='bench.pick':
        from .bench_pick import SPEC
        spec=dict(spec_for('nikon.pick'),asset='bench',workflow=workflow,
                  title=SPEC['title'],seconds=20*SPEC['seconds'])
    else:
        if workflow not in challenges():raise ValueError('Select an instrument challenge for a floor stand')
        spec=spec_for(workflow)
    arm,hand=STANDS[profile]
    schemas=json.loads((HERE/'embodiments/catalog.json').read_text())
    bridge=profile.startswith('bridge-')
    support=floor.presets(spec['asset'],arm,'bridge' if bridge else None)
    spec.update(id=f'stand.{profile}.{workflow}',profile=profile,bench='compact',
                robots={side:[arm,hand] for side in SIDES},hardware={})
    for side,part in assignments(spec).items():
        key=arm+'_'+hand
        meta=deepcopy(PANDA) if key=='panda_panda' else schemas[key if key in schemas else key+'_'+side]
        spec['hardware'][side]=meta
        part.update(mount=support[side],base=list(mounts.parse_mount(support[side])),
                    home=meta['home'][:len(meta['arm_joints'])+len(meta['hand_joints'])-int(meta['parallel'])])
        if bridge:part['home']=bridge_home(arm,hand,side,spec['asset'])
        if arm=='yam7' and spec['asset']=='afm':
            # Leave the left-hinged door and the deployed handle clear.
            if side=='left':part['home'][1]+=.24
            elif hand!='yam':part['home'][1]+=.14
        if profile=='yam7-wuji' and spec['asset']=='probe':
            # Keep both sets of fingertips above the raised side platens.
            part['home'][0]+=.08
    return spec


def compose(spec, mounts=None, robots=None, visual=False):
    """Return (MJCF, metadata by side). Portable XML has inline collision meshes."""
    from . import floor
    source='nikon' if spec['asset']=='bench' else spec['asset']
    package=HERE/'models'/(source+'.xml')
    if package.is_file() and not visual:
        root=ET.parse(package).getroot()
    else:
        from .scene import compose as single
        root=ET.fromstring(single(source,(0,-.66,.019,math.pi/2),visual=visual))
    if spec['asset']=='bench':
        from .bench_pick import remove_microscope
        remove_microscope(root)
    root.set('model','dual_'+spec['asset'])
    panda=ET.Element('mujoco')
    for section in root:
        for node in list(section):
            if not any(v.startswith('robot_') for k,v in node.attrib.items() if k in REFS):continue
            section.remove(node)
            target=panda.find(section.tag)
            if target is None:target=ET.SubElement(panda,section.tag)
            for n in node.iter():
                for k in REFS.intersection(n.attrib):n.set(k,n.get(k).removeprefix('robot_'))
            target.append(node)
    schemas=attach_robots(root,spec,mounts,robots,visual,panda)
    floor.arrange(root,spec,schemas,visual=visual)
    if spec.get('workflow'):
        from .workflows import relieve
        relieve(root)
    return '\n'.join(s.rstrip() for s in ET.tostring(root,encoding='unicode').splitlines())+'\n',schemas


def attach_robots(root, spec, mounts=None, robots=None, visual=False, panda=None):
    """Fit the same joint drives, grippers and wrist cameras to any lab MJCF."""
    from . import floor, mounts as mounting, wrist
    for props in (mounts,robots):
        if props and set(props)-set(SIDES):raise ValueError('Specify left and/or right')
    schemas={}
    for side,task in assignments(spec).items():
        arm,hand=(robots or {}).get(side,spec.get('robots',{}).get(side,('panda','panda')))
        base=(mounts or {}).get(side)
        if base is None:base=mounting.parse_mount(task.get('mount',task['base']))
        if (arm,hand)==('panda','panda'):
            if panda is None:
                from .scene import panda_template
                panda=panda_template(visual)
            template=deepcopy(panda);meta=deepcopy(PANDA)
        else:
            from .embodiments import compose as robot
            xml,meta=robot(arm,hand,side,visual=visual)
            template=ET.fromstring(xml)
        schemas[side]=dict(meta,arm=arm,hand=hand,base=list(base),
                           surface=getattr(base,'surface','table'))
        bridge=getattr(base,'support',None)=='bridge'
        if bridge:schemas[side]['support']='bridge'
        wrist.fit(template,arm,hand,side,spec['asset'],bridge,visual)
        link=template.find('worldbody/body')
        x,y,z,yaw=base
        link.set('pos',f'{x} {y} {z}')
        link.set('quat',f'{math.cos(yaw/2)} 0 0 {math.sin(yaw/2)}')
        floor.mount_robot(link,base,arm,side)
        for group in template:
            if group.tag not in ('worldbody','asset','actuator','default','contact','equality','tendon','sensor'):continue
            section=root.find(group.tag)
            if section is None:section=ET.SubElement(root,group.tag)
            for node in group:
                for n in node.iter():
                    for k in REFS.intersection(n.attrib):n.set(k,side+'_'+n.get(k))
                section.append(node)
    return schemas
