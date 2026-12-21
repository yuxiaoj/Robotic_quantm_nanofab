"""Fit a wrist camera to the end effector and share its mesh with the viewers."""
from xml.etree import ElementTree as ET
if __package__:
    from . import d415, dex_wrist, panda_wrist, wrist_housing
else:  # Blender preview scripts
    import d415, dex_wrist, panda_wrist, wrist_housing


def sensor(arm, hand, side, asset, bridge=False):
    if hand == 'yam':
        # The Linear 4310 opens across X. Fasten the bracket to the
        # back of its housing on +Y, in place of the stock D405.
        pose = dict(pos=[.017,.069,.061],forward=[-.18,-.62,1.],up=[0.,1.,.62],
                    normal=[0.,1.,0.],sleeve_radius=.0285,points=[[0.,.0315,.031]])
    elif hand == 'panda':
        pose = panda_wrist.sensor(asset, bridge, side)
    else:
        pose = dex_wrist.sensor(arm, hand, side, asset, bridge)
    return dict(pose,fov=d415.FOV,size=list(d415.SIZE))


def fit(robot, arm, hand, side, asset, bridge=False, visual=False):
    """Called before prefixing MJCF names with 'robot_', 'left_' or 'right_'."""
    pose = sensor(arm, hand, side, asset, bridge)
    frame = robot.find(".//body[@name='hand']")
    # A dual Panda starts as a copy of the single-arm assembly. Other
    # source hands can contain a virtual camera directly on the palm.
    for el in list(frame):
        if el.get('name') in ('wrist_cam','wrist_camera'):
            frame.remove(el)
    if hand == 'yam':
        assets = robot.find("asset")
        for mesh in assets.findall("mesh[@name='yam_d405_wrist_linear_4310']"):
            assets.remove(mesh)
    body = wrist_housing.attach(frame, pose, visual=visual)
    ET.SubElement(body, 'camera', name='wrist_cam', pos='0 0 0',
                  quat='1 0 0 0', fovy=str(pose['fov']))


def catalog():
    """Map MJCF model and side to mesh. Variants can share a camera-local mesh."""
    from . import dual_scene, floor
    from .runtime import tasks, task_spec
    single = {'robot':('panda','panda')}
    dual = {s:single['robot'] for s in dual_scene.SIDES}
    files, variants = {}, {}

    def add(model, asset, pairs, bridge=False):
        if model in files:
            return
        files[model] = {}
        for side,(arm,hand) in pairs.items():
            pose = sensor(arm,hand,side,asset,bridge)
            key = wrist_housing.key(pose)
            files[model][side] = key
            variants[key] = pose

    for t in map(task_spec,tasks()):
        add(t['asset'],t['asset'],single)
    for t in dual_scene.catalog():
        add(t.get('model','dual-'+t['asset']),t['asset'],t.get('robots',dual))
    for profile,pair in dual_scene.STANDS.items():
        for asset in floor.FRONT:
            add(f'stand-{profile}-{asset}',asset,dict.fromkeys(dual_scene.SIDES,pair),
                bridge=profile.startswith('bridge-'))
    return files,variants


def specs():
    return catalog()[1]
