"""MJCF of a 007-012 instrument on the lab desk with two floor-mounted robot arms.

The instrument model is the one benchmarks/sim.py loads (same mocap fixture body,
welds and markers, so the graders find every name they expect); the fixture welds
stay inactive. The desk, floor, column, chest, arms, hands and cameras come
unchanged from robotics/workcells.
"""
from copy import deepcopy
import json
import math
from pathlib import Path
from xml.etree import ElementTree as ET

from ..workcells import floor
from ..workcells.dual_scene import SIDES, STANDS, PANDA, assignments
from .layout import CLEANROOM, CLEANROOM_SECONDS, TOOLS, LAB, WRIST_GAP, placement

ROOT = Path(__file__).resolve().parents[2]
REFS = {'name', 'class', 'childclass', 'mesh', 'material', 'joint', 'joint1', 'joint2',
        'body', 'body1', 'body2', 'geom1', 'geom2', 'site', 'tendon', 'texture'}

for _key, _p in LAB.items():          # the desk's front edge, read by floor.presets / floor.layout
    floor.FRONT.setdefault(_key, _p['front'])


def numbers(v):
    return ' '.join(format(float(x), '.10g') for x in v)


def add_mocap_bodies(top, meta):
    """Install the optional hand fixture and movable liquid or beam markers."""
    world = top.find('worldbody')
    fx = meta.get('fixture') or {}
    if fx.get('grip_site'):
        # The hand must be mocap 0. The released constraints also exist in
        # passive models, where a robot interacts through contact alone.
        ET.SubElement(world, 'body', name=fx['mocap'], mocap='true', pos='0 0 .5')
        eq = top.find('equality')
        if eq is None:
            eq = ET.SubElement(top, 'equality')
        for target in fx.get('targets') or [fx]:
            ET.SubElement(eq, 'weld', name=target['weld'], body1=fx['mocap'],
                          body2=target['body'], active='false',
                          solref='.004 1', solimp='.99 .999 .0001')
    markers = set((meta.get('dispense') or {}).get('markers', []))
    spot = (meta.get('beam') or {}).get('spot_marker')
    if spot:
        markers.add(spot)
    if markers:
        for parent in list(top.iter('body')):
            for child in parent.findall('body'):
                if child.get('name') in markers:
                    parent.remove(child)
                    child.set('mocap', 'true')
                    world.append(child)


def instrument(asset, visual=False):
    """The instrument alone, in lab coordinates, with a world geom 'bench' and the lab floor."""
    import sys
    sys.path.insert(0, str(ROOT / 'benchmarks'))
    from sim import ASSETS
    folder, name = ASSETS[asset]
    meta = json.loads((ROOT / folder / 'asset.json').read_text())
    top = ET.parse(ROOT / folder / (name + '.xml')).getroot()
    meshdir = ROOT / folder / top.find('compiler').attrib.pop('meshdir', '')
    world = top.find('worldbody')
    add_mocap_bodies(top, meta)
    gone = set(placement(asset)['remove'])
    for parent in top.iter('body'):
        for g in [g for g in parent.findall('geom') if g.get('name') in gone]:
            parent.remove(g)
    if not visual:
        # Collision model only: drop the display meshes (the robots' portable models have none either).
        for parent in top.iter('body'):
            for g in [g for g in parent.findall('geom') if g.get('class') == 'visual']:
                parent.remove(g)
        used = {g.get('mesh') for g in top.iter('geom') if g.get('mesh')}
        assets = top.find('asset')
        for mesh in [x for x in assets.findall('mesh') if x.get('name') not in used]:
            assets.remove(mesh)
    for mesh in top.findall('asset/mesh[@file]'):
        mesh.set('file', str(meshdir / mesh.get('file')))
    for tex in top.findall('asset/texture[@file]'):
        tex.set('file', str(meshdir / tex.get('file')))
    p = placement(asset)
    if p['dz']:
        for el in world:
            if el.tag in ('body', 'geom', 'site', 'camera', 'light'):
                x, y, z = (float(v) for v in (el.get('pos') or '0 0 0').split())
                el.set('pos', numbers((x, y, z + p['dz'])))
    # The desk slab (floor.arrange replaces its shape and keeps these contact settings) and the lab floor.
    ET.SubElement(world, 'geom', name='bench', type='box', pos=numbers((0, p['front'] + .4, floor.TOP - .05)), size='.6 .4 .05',
                  contype='2', conaffinity='1', condim='4', friction='.8 .002 .0001', solref='.003 1', solimp='.95 .995 .0001',
                  rgba='.39 .41 .42 1')
    ET.SubElement(world, 'geom', name='lab_floor', type='plane', size='3 3 .1', pos=numbers((0, 0, floor.FLOOR)),
                  contype='2', conaffinity='1', rgba='.15 .16 .17 1')
    if not p['desk']:
        # A floor-standing machine has no desk. Robot mounts are still checked against a box named 'bench':
        # here a thin plinth under the machine, so the stand must be outside the machine's footprint.
        lo, hi = p['footprint']
        bench = world.find("geom[@name='bench']")
        bench.attrib.update(pos=numbers(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, floor.FLOOR + .0005)),
                            size=numbers(((hi[0] - lo[0]) / 2, (hi[1] - lo[1]) / 2, .0005)), rgba='.15 .16 .17 1')
    top.set('model', 'lab_' + asset)
    return top


def stand_spec(task, profile):
    """The instrument's own task and grader, with the floor stand of the chosen profile."""
    import sys
    sys.path.insert(0, str(ROOT / 'benchmarks'))
    from tasks import TASKS
    from ..workcells import mounts
    from ..workcells.dual_scene import HERE
    old = TASKS[task]; asset = old['asset']
    if asset not in LAB:
        raise ValueError('Not a 007-012 instrument task: ' + task)
    if profile not in STANDS:
        raise ValueError('Unknown floor stand: ' + profile)
    from .layout import TIME_FACTOR
    arm, hand = STANDS[profile]
    p = placement(asset, task)
    schemas = json.loads((HERE / 'embodiments/catalog.json').read_text())
    support = floor.presets(asset, arm, 'bridge' if profile.startswith('bridge-') else None)
    spec = dict(id=f'stand.{profile}.{task}', asset=asset, workflow=task, title=old['title'], description=old.get('description', ''),
                seconds=CLEANROOM_SECONDS if asset in CLEANROOM else TIME_FACTOR * old['seconds'],
                jitter=.004, primary='right', score={}, frames=[], initial={},
                profile=profile, bench='compact' if p['desk'] else 'full', robots={side: [arm, hand] for side in SIDES},
                hardware={}, companion={})
    if asset in TOOLS:
        spec['seconds'] = old['seconds']
    for side, part in assignments(spec).items():
        key = arm + '_' + hand
        meta = deepcopy(PANDA) if key == 'panda_panda' else schemas[key if key in schemas else key + '_' + side]
        spec['hardware'][side] = meta
        mount = dict(support[side])
        change = p['mount']
        mount['x'] += change.get('x', 0.); mount['y'] += change.get('y', 0.); mount['height'] += change.get('height', 0.)
        home = list(meta['home'][:len(meta['arm_joints']) + len(meta['hand_joints']) - int(meta['parallel'])])
        for i, v in enumerate(p['home'].get(side, [])):
            home[i] += v
        # A profile can also specify the finger angles for a tool approach.
        rest = p['home_q_profile'].get(profile) or p['home_q']
        if rest:
            home[:len(rest[side])] = rest[side]
        part.update(mount=mount, base=list(mounts.parse_mount(mount)), home=home)
    return spec


def attach_arms(root, spec, mounts=None, robots=None, visual=False, wrist_camera=None, *, browser=False):
    """Fit the instrument-task arms and the calibrated wrist cameras to an MJCF."""
    from ..workcells import mounts as mounting
    from ..workcells.embodiments import compose as robot
    assigned = assignments(spec)
    schemas = {}
    for side, task in assigned.items():
        arm, hand = (robots or {}).get(side, spec['robots'][side])
        base = (mounts or {}).get(side)
        if base is None:
            base = mounting.parse_mount(task['mount'])
        xml, meta = robot(arm, hand, side, visual=visual)
        template = ET.fromstring(xml)
        schemas[side] = dict(meta, arm=arm, hand=hand, base=list(base), surface=getattr(base, 'surface', 'table'))
        bridge = getattr(base, 'support', None) == 'bridge'
        if bridge:
            schemas[side]['support'] = 'bridge'
        fit_wrist_camera(template, arm, hand, side, spec['asset'], bridge, visual, wrist_camera)
        if spec['asset'] in CLEANROOM:
            # 3.3 detects at margin and solves at margin - gap. The browser's
            # 4.0 detects at margin + gap and solves at margin.
            import mujoco
            modern = browser or int(mujoco.__version__.split('.')[0]) >= 4
            for g in template.findall(".//body[@name='wrist_camera']/geom[@group='3']"):
                g.set('margin', '0' if modern else str(WRIST_GAP))
                g.set('gap', str(WRIST_GAP))
        link = template.find('worldbody/body')
        x, y, z, yaw = base
        link.set('pos', f'{x} {y} {z}')
        link.set('quat', f'{math.cos(yaw / 2)} 0 0 {math.sin(yaw / 2)}')
        floor.mount_robot(link, base, arm, side)
        for group in template:
            if group.tag not in ('worldbody', 'asset', 'actuator', 'default', 'contact', 'equality', 'tendon', 'sensor'):
                continue
            section = root.find(group.tag)
            if section is None:
                section = ET.SubElement(root, group.tag)
            for node in group:
                for n in node.iter():
                    for k in REFS.intersection(n.attrib):
                        n.set(k, side + '_' + n.get(k))
                section.append(node)
    return schemas


def compose(spec, mounts=None, robots=None, visual=False, servo_tuning=True, wrist_camera=None, *, browser=False):
    """Return the native instrument and calibrated robot stand in lab coordinates."""
    root = instrument(spec['asset'], visual)
    schemas = attach_arms(root, spec, mounts, robots, visual, wrist_camera, browser=browser)
    floor.arrange(root, spec, schemas, visual=visual)
    from .task_camera import install
    if spec['profile'] != 'yam7-sharpa' or not install(root, spec['asset'], visual):
        widen_mast_view(root, visual, spec['asset'], spec.get('workflow'))
    if servo_tuning:
        damp_arm_servos(root, spec)
    return '\n'.join(s.rstrip() for s in ET.tostring(root, encoding='unicode').splitlines()) + '\n', schemas


def wrist_camera_choice(hand, wrist_camera=None):
    """{x, z, pitch} for this hand or None (workcells' pose). wrist_camera: None = layout.WRIST_CAMERA, False = workcells'
    pose, or a dict by hand."""
    import os
    from .layout import WRIST_CAMERA
    choice = None if wrist_camera is False else (WRIST_CAMERA if wrist_camera is None else wrist_camera).get(hand)
    if os.environ.get('LAB_WRIST') and wrist_camera is None:
        choice = dict(zip(('x', 'z', 'pitch'), map(float, os.environ['LAB_WRIST'].split(','))))
    return choice if hand not in ('yam', 'panda') else None


def wrist_camera_pose(arm, hand, side, asset, bridge=False, wrist_camera=None):
    """The wrist camera's pose and case in the hand frame: workcells' own, or the closer one of layout.WRIST_CAMERA."""
    from ..workcells import wrist
    pose = wrist.sensor(arm, hand, side, asset, bridge)
    choice = wrist_camera_choice(hand, wrist_camera)
    if choice:
        # Same bracket foot on the wrist sleeve and the same sideways position; only how far out, how far along the
        # hand and how much the view tilts change.
        pose = dict(pose, pos=[choice['x'], pose['pos'][1], choice['z']], forward=[choice['pitch'], pose['forward'][1], 1.],
                    up=[-1., 0., choice['pitch']])
    return pose


def fit_wrist_camera(template, arm, hand, side, asset, bridge=False, visual=False, wrist_camera=None):
    """workcells.wrist.fit with the pose of wrist_camera_pose (called before the MJCF names get their side prefix)."""
    from ..workcells import wrist, wrist_housing
    pose = wrist_camera_pose(arm, hand, side, asset, bridge, wrist_camera)
    if pose == wrist.sensor(arm, hand, side, asset, bridge):
        return wrist.fit(template, arm, hand, side, asset, bridge, visual)
    frame = template.find(".//body[@name='hand']")
    for el in list(frame):
        if el.get('name') in ('wrist_cam', 'wrist_camera'):
            frame.remove(el)
    body = wrist_housing.attach(frame, pose, visual=visual)
    ET.SubElement(body, 'camera', name='wrist_cam', pos='0 0 0', quat='1 0 0 0', fovy=str(pose['fov']))


def widen_mast_view(root, visual=False, asset=None, task=None):
    """Raise the mast camera by layout.MAST_RAISE_M on a longer mast and tilt it layout.MAST_TILT_DEG further down.
    An instrument's placement may give its own values (layout.LAB[...]['mast'] = dict(raise_m, tilt_deg)): the work at
    the dilution refrigerator hangs under a flange, where a camera looking steeply down sees only the flange.

    The D415's field of view is fixed (the evaluation tool checks it), so a wider picture needs a longer distance.
    Everything above the mast's socket (mast, neck, pivot, camera mount, camera case, lens) moves straight up together
    and a plain tube fills the gap, so nothing of the camera's own mount enters the picture; the extra tilt keeps
    the picture centred on the same part of the bench (raising alone moves it away from the robot).
    (Moving only the lens back along its line of sight put the old mount in the middle of the picture.)
    """
    from .layout import MAST_RAISE_M, MAST_TILT_DEG
    own = (placement(asset, task).get('mast') or {}) if asset else {}
    rise = own.get('raise_m', MAST_RAISE_M); tilt = own.get('tilt_deg', MAST_TILT_DEG)
    if not rise and not tilt:
        return
    for body in root.iter('body'):
        cam = next((c for c in body.findall('camera') if c.get('name') == 'overhead'), None)
        if cam is None:
            continue
        socket = next(g for g in body.findall('geom') if g.get('name') == 'head_socket')
        base = float(socket.get('pos').split()[2]); mast = next(g for g in body.findall('geom') if g.get('name') == 'head_mast')
        for el in [cam] + body.findall('geom'):
            if el is socket:
                continue
            if el.get('fromto'):                                   # cable segments: lift the ends that are above the socket
                v = [float(x) for x in el.get('fromto').split()]
                for k in (2, 5):
                    if v[k] > base + .01:
                        v[k] += rise
                el.set('fromto', ' '.join(f'{x:.6g}' for x in v))
            elif el.get('pos') and float(el.get('pos').split()[2]) > base + 1e-6:
                x, y, z = (float(q) for q in el.get('pos').split())
                el.set('pos', f'{x:.6g} {y:.6g} {z + rise:.6g}')
        # Tilt the lens and its case further down about the lens centre, so the picture stays centred on the bench.
        from ..workcells import d415
        import numpy as np
        t = -math.radians(tilt); R = np.array([[1, 0, 0], [0, math.cos(t), -math.sin(t)], [0, math.sin(t), math.cos(t)]])
        lens = np.array([float(q) for q in cam.get('pos').split()])
        case = {'head_' + g['name'] for g in (*d415.collisions(), *d415.details())}
        for el in [cam] + [g for g in body.findall('geom') if g.get('name') in case]:
            q = np.array([float(v) for v in el.get('pos').split()]); axes = np.array([float(v) for v in el.get('xyaxes').split()]).reshape(2, 3)
            el.set('pos', ' '.join(f'{v:.6g}' for v in lens + R @ (q - lens)))
            el.set('xyaxes', ' '.join(f'{v:.6g}' for v in (axes @ R.T).flat))
        if rise <= 0:
            return
        radius = mast.get('size').split()[0]
        ET.SubElement(body, 'geom', name='head_extension', type='cylinder', size=radius, rgba=mast.get('rgba', '.2 .2 .2 1'),
                      fromto=f'0 0 {base:.6g} 0 0 {base + rise + .01:.6g}', **{k: mast.get(k) for k in ('group', 'contype', 'conaffinity', 'material') if mast.get(k)})
        return
    raise ValueError('No mast camera in this workcell')


def damp_arm_servos(root, spec):
    """Raise the arm servos' derivative gains to layout.ARM_KV (never lower them): see tune_servos.py."""
    from .layout import ARM_KV
    for side in SIDES:
        arm = spec['robots'][side][0] if spec.get('robots') else None
        gains = ARM_KV.get(arm)
        if not gains:
            continue
        for k, kv in enumerate(gains, 1):
            act = next((a for a in root.find('actuator') if a.get('name') == f'{side}_actuator{k}'), None)
            if act is None:
                raise ValueError(f'No servo {side}_actuator{k}')
            act.set('kv', str(max(float(act.get('kv', 0.)), kv)))
