"""Fixed D415 and rear mounting plate. Local axes: right, up, backward."""
import math
import xml.etree.ElementTree as ET

import numpy as np
if __package__:
    from . import d415
else:
    import d415

HEIGHT = 2.1
PALETTE = {
    'alloy': ((.44,.47,.51),.83,.29),
    'barrel': ((.041,.044,.051),.64,.26),
    'rubber': ((.018,.019,.021),.03,.42),
}


def attach_module(body,name,origin=(0,0,0),angle=0.,visual=False):
    """Place the collidable case and optional details at the optical centre."""
    c,s = math.cos(angle),math.sin(angle)
    r = np.array([[1,0,0],[0,c,-s],[0,s,c]])
    for visible,shapes in [(False,d415.collisions()),(True,d415.details() if visual else ())]:
        for g in shapes:
            ET.SubElement(body,'geom',name=name+'_'+g['name'],type=g['type'],
                          pos=numbers(origin+r@g['pos']),size=numbers(g['size']),
                          xyaxes=numbers((r@g['rotation']).T[:2].flat),
                          rgba=numbers((*d415.PALETTE[g['finish']][0],1)),
                          group='2' if visible else '3',
                          contype='0' if visible else '2',conaffinity='0' if visible else '1')


def backplate():
    yield 'shoe','box',(.028,0,d415.BACK+.003),(.037,.009,.003),'barrel'
    for i,x in enumerate(d415.REAR_HOLES):
        yield 'm3_'+str(i),'cylinder',(x,0,d415.BACK+.0075),(.003,.0015),'alloy'
    x,y,z = d415.USB
    yield 'plug','box',(x+.011,y,z),(.011,.0055,.00295),'rubber'


def cable():
    x,y,z = d415.USB
    return [(x+.022,y,z),(.100,0,.017),(.107,0,.022),(.110,0,.030),
            (.109,0,.039),(.104,0,.047),(.056,0,.088),(.051,0,.096),
            (.049,0,.103),(.049,0,.178),(.052,0,.186),(.056,0,.191),
            (.058,0,.198),(.058,0,.206)]


def parts():
    yield from backplate()
    for name,lo,hi,r,finish in [
        ('socket',d415.BACK+.006,.043,.014,'alloy'),
        ('stem',.043,.192,.011,'barrel'),
        ('clamp',.122,.129,.0175,'rubber'),
        ('collar',.192,.206,.017,'alloy'),
        ('flange',.206,.212,.051,'alloy'),
    ]:
        yield name,'cylinder',(.035,0,(lo+hi)/2),(r,(hi-lo)/2),finish
    for k in range(3):
        angle = math.tau*k/3
        pos = (.035+.039*math.cos(angle),.039*math.sin(angle),.202)
        yield 'bolt'+str(k),'cylinder',pos,(.006,.004),'barrel'


def numbers(v):
    return ' '.join(format(x,'.12g') for x in v)


def attach(world, footprint, visual=False):
    # Dual configurations start from the single-arm XML. Refit the mount
    # after changing the table or moving the robot bases onto floor stands.
    old = world.find("body[@name='overhead_mount']")
    if old is not None:
        world.remove(old)
    x,y,z = footprint['center']
    body = ET.SubElement(world,'body',name='overhead_mount',pos=numbers((x,y,z+HEIGHT)))
    ET.SubElement(body,'camera',name='overhead',pos='0 0 0',quat='1 0 0 0',
                  fovy=str(d415.FOV))
    attach_module(body,'overhead',visual=visual)
    for name,kind,pos,size,finish in parts():
        ET.SubElement(body,'geom',name='overhead_'+name,type=kind,pos=numbers(pos),
                      size=numbers(size),rgba=numbers((*PALETTE[finish][0],1)),
                      contype='2',conaffinity='1')
    path = cable()
    for i,(a,b) in enumerate(zip(path,path[1:])):
        ET.SubElement(body,'geom',name=f'overhead_usb{i}',type='capsule',fromto=numbers((*a,*b)),
                      size='.003',rgba=numbers((*PALETTE['rubber'][0],1)),contype='2',conaffinity='1')
