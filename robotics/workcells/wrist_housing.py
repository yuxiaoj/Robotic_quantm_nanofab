"""Weld a RealSense D415 to the wrist with a short polymer mounting plate."""
import hashlib
import xml.etree.ElementTree as ET
import numpy as np

if __package__:
    from . import d415
else:
    import d415

IDENTITY = np.eye(3)
PALETTE = dict(d415.PALETTE,
               saddle=((.065,.071,.079),.18,.38),
               saddle_cap=((.31,.34,.36),.78,.25))


def unit(v):
    return v / np.linalg.norm(v)


def axes(sensor):
    """Columns are the camera right, up and backward axes in the hand frame."""
    forward = unit(np.asarray(sensor['forward'], float))
    right = unit(np.cross(forward, sensor['up']))
    return np.column_stack((right, np.cross(right, forward), -forward))


def bracket(sensor):
    """Centres of the foot, any bends and the rear plate, camera-relative."""
    rotation = axes(sensor)
    points = (np.asarray(sensor['points']) - sensor['pos']) @ rotation
    rear = (d415.CENTER[0],0,d415.BACK+.002)
    if points[-1,2] < d415.BACK+.002:
        # Fold around the edge rather than run a straight strut through
        # the tilting camera. The two rear screws clear the central web.
        bend = (rear[0],np.copysign(.017,points[-1,1]),rear[2])
        points = np.vstack((points,bend))
    return np.vstack((points,rear)), unit(np.asarray(sensor['normal']) @ rotation)


def frame(z, width):
    """Rectangular section: +Z along the span, +X across the plate."""
    y = np.cross(z,width)
    if np.linalg.norm(y)<1.e-9:
        y = np.cross(z,IDENTITY[np.argmin(np.abs(z))])
    y = unit(y)
    return np.column_stack((np.cross(y,z),y,z))


def part(name, kind, pos, size, finish, rotation=IDENTITY):
    return dict(name='sensor_'+name,type=kind,pos=pos,size=size,finish=finish,rotation=rotation)


def saddle(sensor):
    path,normal = bracket(sensor)
    # Clamp tangent to the wrist, with its narrow edge along the wrist axis.
    tangent = np.cross(axes(sensor)[2],normal)
    if np.linalg.norm(tangent)<1.e-9:tangent=axes(sensor)[0]
    if tangent[0]<0:tangent=-tangent
    foot = frame(normal,tangent)
    yield part('foot','box',path[0],(.010,.0045,.003),'saddle',foot)
    yield part('back','box',path[-1],(.026,.005,.002),'saddle')
    for i,(a,b) in enumerate(zip(path,path[1:])):
        # Start the oblique strut near the outer face of the flat Panda
        # mounting strip, keeping its inner corner clear of the gripper.
        if i==0 and not sensor.get('sleeve_radius'):a=a+.0029*normal
        length = np.linalg.norm(b-a)
        # At the case, keep the strut parallel to the rear plate.
        width = foot[:,0] if i < len(path)-2 else np.cross(IDENTITY[2],b-a)
        rotation = frame((b-a)/length,width)
        yield part('bracket'+str(i),'box',(a+b)/2,(.008,.002,length/2),'saddle',rotation)


def key(sensor):
    """Share camera-local meshes across equivalent wrist poses."""
    data = [*sensor['size'],sensor.get('sleeve_radius',0.)]
    for g in saddle(sensor):
        data.extend((*g['pos'],*g['size'],*g['rotation'].ravel()))
    raw = np.rint(np.asarray(data)*1.e9).astype('<i8').tobytes()
    return 'sensors/d415-' + hashlib.sha256(raw).hexdigest()[:12]


def collisions(sensor):
    yield from d415.collisions()
    yield from saddle(sensor)


def inertia(sensor):
    """72 g housing, box inertia, and printed mount at 1,180 kg/m³."""
    elements = [(d415.MASS,np.array(d415.CENTER),np.array(d415.SIZE)/2,IDENTITY)]
    for g in saddle(sensor):
        size = np.asarray(g['size'])
        elements.append((1180*8*np.prod(size),g['pos'],size,g['rotation']))
    total = sum(m for m,_,_,_ in elements)
    center = sum(m*p for m,p,_,_ in elements)/total
    tensor = np.zeros((3,3))
    for mass,p,half,rotation in elements:
        local = np.diag((half@half-half**2)/3)
        offset = p-center
        tensor += mass*(rotation@local@rotation.T+(offset@offset)*IDENTITY-np.outer(offset,offset))
    return total, center, tensor


def fittings(sensor):
    """M3 socket caps on the rear mounting plate."""
    for i,x in enumerate(d415.REAR_HOLES):
        yield part('cap'+str(i),'cylinder',(x,0,d415.BACK+.005),
                   (.00275,.001),'saddle_cap')


def details(sensor):
    yield from d415.details()
    yield from saddle(sensor)
    yield from fittings(sensor)


def numbers(values):
    return ' '.join(format(v,'.12g') for v in values)


def attach(hand, sensor, visual=False):
    """Create a welded camera body. The caller adds a camera at its origin."""
    body = ET.SubElement(hand, 'body', name='wrist_camera', pos=numbers(sensor['pos']),
                         xyaxes=numbers(axes(sensor)[:,:2].T.ravel()))
    mass,center,tensor = inertia(sensor)
    ET.SubElement(body,'inertial',mass=numbers([mass]),pos=numbers(center),
                  fullinertia=numbers(tensor[[0,1,2,0,0,1],[0,1,2,1,2,2]]))
    def install(shapes, display):
        for g in shapes:
            geom = ET.SubElement(body,'geom',name=g['name']+('_visual' if display else ''),
                                 type=g['type'],pos=numbers(g['pos']),size=numbers(g['size']),
                                 rgba=numbers((*PALETTE[g['finish']][0],1.)),
                                 group='2' if display else '3',contype='0' if display else '1',
                                 conaffinity='0' if display else '127')
            if g['rotation'] is not IDENTITY:
                geom.set('xyaxes',numbers(g['rotation'][:,:2].T.ravel()))
            if not display:geom.attrib.update(condim='4',friction='.70 .002 .0001',
                                              solref='.003 1',solimp='.95 .995 .0001')
    install(collisions(sensor),False)
    if visual:install(details(sensor),True)
    return body
