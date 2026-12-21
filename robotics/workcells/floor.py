"""Floor-supported robot layouts. Shared dimensions for MJCF, GLBs and cameras.

The YAM-7 mounting axes follow the mirrored I2RT arm models. Chest, T-slot
column, base and fasteners are estimates from i2rt.com/products/yam-7.
The crossbar follows the proportions of the LingBot-Touch reference photos,
with angled seats for our existing robot plates. Both stands are fixed.
"""
from itertools import product
import math
import xml.etree.ElementTree as ET
if __package__:
    from . import overhead, d415
    from .overhead import attach as fit_overhead
    from .plates import add_foot, plate
else:
    import overhead, d415
    from overhead import attach as fit_overhead
    from plates import add_foot, plate

TOP, FLOOR = -.001, -.901
FLANGE = .070
SHOULDER = .335              # half distance between tilted flange axes
STAND_OFFSET = .040          # shoulder axes in front of the crossbar centre
TILT = math.pi/4
BEAM_BOTTOM = -.090          # relative to the robot base frames
HEAD_PITCH = math.radians(62)
HEAD_POS = (0,.068,.660)     # centre of the camera's RGB lens, relative to beam
# Fit the controls and worktop inside the D415's fixed vertical field.
DUO_PITCH = math.radians(57.5)
DUO_POS = (0,.059,.407)      # relative to shoulder midpoint
FRONT = {'bench':-.350,'nikon':-.350,'zeiss':-.350,'probe':-.350,'afm':-.350,
         'transfer':-.440,'bonder':-.490}
COLORS = dict(slab='.39 .41 .42 1',frame='.12 .145 .17 1',rubber='.05 .055 .06 1',
              metal='.57 .60 .63 1',bolt='.32 .34 .35 1',shell='.86 .84 .80 1',
              carbon='.072 .075 .082 1',glass='.032 .057 .065 1',lens='.048 .16 .23 1')
# Standard extrusion sections that fit inside each arm's horizontal adapter.
POST_COLUMNS = {'panda':'post-column','ur5e':'bridge-column','rm75':'duo-column','yam':'slim-column'}


def presets(asset,arm,layout=None):
    """Anchor locations, yaw and flange elevations in metres/radians."""
    if layout not in (None,'bridge'):raise ValueError('Unknown floor layout: '+str(layout))
    out={}
    for side,sign in (('left',-1),('right',1)):
        if layout=='bridge':
            if arm not in ('panda','yam','ur5e','rm75'):raise ValueError('The crossbar requires plate-mounted arms.')
            # Lower the shoulders for the chip and tweezers lying on the open
            # bench. The instrument presets reach to controls above the table.
            x,y,h=SHOULDER*sign,FRONT[asset]-.190,1.151 if asset=='bench' else 1.331
        elif arm=='yam7':
            x,y,h=FLANGE*sign,FRONT[asset]-.270,1.300
        elif arm in POST_COLUMNS:
            x,y,h=.33*sign,FRONT[asset]-.160,.92
            # The open Cypher door reaches the left shoulder at x = −0.33.
            if asset=='afm' and side=='left':x=-.49
        else:raise ValueError('Unknown arm: '+arm)
        out[side]=dict(surface='floor',x=x,y=y,yaw=math.pi/2,height=h)
        if layout=='bridge':out[side]['support']='bridge'
    return out


def shoulder_quat(yaw,sign):
    """Local +X forward, local +Z tilted outward: Rz(yaw) Rx(sign * tilt)."""
    c,s=math.cos(yaw/2),math.sin(yaw/2)
    ct,st=math.cos(TILT/2),sign*math.sin(TILT/2)
    return c*ct,c*st,s*st,s*ct


def mount_robot(link,base,arm,side=None):
    """Fit an adapter to the housing; on the tabletop it extends down to the bench."""
    outside=getattr(base,'surface',None)=='floor'
    if getattr(base,'support',None)=='bridge':
        if arm=='yam7' or side not in ('left','right'):
            raise ValueError('The crossbar requires a left and a right plate-mounted arm.')
        link.set('quat',numbers(shoulder_quat(base[3],1 if side=='right' else -1)))
    # A packaged Panda may already have a table-mounted pad. Replace it
    # instead of copying that housing's outline and fasteners to other arms.
    for g in link.findall('geom'):
        if g.get('name','').startswith(('anchor','riser')):link.remove(g)
    if arm=='yam7':
        if not outside:raise ValueError('YAM-7 requires a floor-supported chest.')
        return  # Its two cylindrical adapters are part of the chest.
    h=.010 if outside else (base[2]-TOP)/2
    pad=plate(arm)
    ET.SubElement(link,'geom',name='riser',type='box',pos=numbers((*pad.xy,-h)),
                  size=numbers((*pad.size,h)),rgba='.21 .23 .26 1',contype='2',conaffinity='1')
    for i,(x,y,z) in enumerate(pad.anchors):
        ET.SubElement(link,'geom',name=f'anchor{i}',type='cylinder',pos=numbers((x,y,z+pad.height/2)),
                      size=numbers((pad.radius,pad.height/2)),rgba='.42 .44 .46 1',
                      contype='2',conaffinity='1')
    add_foot(link,arm)


def head_view(pose,duo=False):
    x,y,z,a=pose
    pitch,pos=(DUO_PITCH,DUO_POS) if duo else (HEAD_PITCH,HEAD_POS)
    co,si=math.cos(pitch),math.sin(pitch)
    dx,dy=-math.sin(a),math.cos(a)
    return dict(pos=[x+dx*pos[1],y+dy*pos[1],z+pos[2]],
                forward=[dx*co,dy*co,-si],up=[dx*si,dy*si,co],fov=d415.FOV)


def layout(asset,schemas,bench=None):
    """Return fixed display poses and the overhead viewing footprint.

    'bench' may be compact or full. Two outside bases default to compact;
    mixed tabletop/floor configurations keep the full bench.
    """
    outside={s:r for s,r in schemas.items() if r.get('surface')=='floor'}
    if bench is None:bench='compact' if len(outside)==2 else 'full'
    if bench not in ('compact','full'):raise ValueError('Choose compact or full bench.')
    cy,w,d=(FRONT[asset]+.4,.6,.4) if bench=='compact' else (-.22,.90,.71)
    table=dict(center=[0,cy,TOP],size=[w,d])
    items=[]
    def item(name,body,pose,prefix='',scale=1.):
        items.append(dict(file='stands/'+name,body=body,pose=list(pose),prefix=prefix,scale=scale))
    if bench=='compact':item('bench','worktable',[0,cy,0,0])
    bridge=any(r.get('support')=='bridge' for r in outside.values())
    xlo,xhi,ylo,yhi=-w,w,cy-d,cy+d
    for r in outside.values():
        x,y,z,_=r['base']
        margin=.57 if bridge else .32 # extra lateral room for tilted shoulders
        xlo,xhi=min(xlo,x-margin),max(xhi,x+margin)
        ylo,yhi=min(ylo,y-.32),max(yhi,y+.32)
    duo=any(r['arm']=='yam7' for r in outside.values())
    if bridge or duo:
        if bridge:
            if len(outside)!=2 or any(r.get('support')!='bridge' or r['arm']=='yam7' for r in outside.values()):
                raise ValueError('A crossbar requires both plate-mounted arms on the same support.')
        elif len(outside)!=2 or any(r['arm']!='yam7' for r in outside.values()):
            raise ValueError('A YAM-7 chest requires mirrored left and right arms.')
        lx,ly,z,a=outside['left']['base'];rx,ry,rz,b=outside['right']['base']
        yaw=a-math.pi/2
        span=2*(SHOULDER if bridge else FLANGE)
        if max(abs(math.remainder(a-b,2*math.pi)),abs(rz-z),
               abs(rx-lx-span*math.cos(yaw)),abs(ry-ly-span*math.sin(yaw)))>1e-8:
            raise ValueError(f'Both bases must align with the support, {span*1000:g} mm apart.')
        x,y=(rx+lx)/2,(ry+ly)/2
        if bridge:
            x-=STAND_OFFSET*math.cos(a);y-=STAND_OFFSET*math.sin(a)
            item('post-base','bridge_base',[x,y,FLOOR,yaw])
            item('bridge-column','bridge_column',[x,y,FLOOR+.040,yaw],scale=z+BEAM_BOTTOM-FLOOR-.040)
            for side,r in outside.items():
                item(f"bridge-{r['arm']}-{side}",'bridge_'+side,[x,y,z,yaw])
            item('bridge-head','bridge_head',[x,y,z,yaw])
        else:
            item('duo-base','duo_base',[x,y,FLOOR,yaw])
            item('duo-column','duo_column',[x,y,FLOOR+.040,yaw],scale=z-FLOOR-.040-.078)
            item('duo-head','duo_head',[x,y,z,yaw])
    else:
        for side,r in outside.items():
            x,y,z,a=r['base']
            ox,oy=plate(r['arm']).xy
            x+=ox*math.cos(a)-oy*math.sin(a)
            y+=ox*math.sin(a)+oy*math.cos(a)
            p=side+'_'
            # Centred pads bring the column 40 mm closer to the bench.
            # Turn the rectangular foot to clear the table's levelling feet.
            foot_yaw=a if ox else a-math.pi/2
            item('post-base',p+'baseplate',[x,y,FLOOR,foot_yaw],p)
            item(POST_COLUMNS[r['arm']],p+'column',[x,y,FLOOR+.040,a],p,scale=z-FLOOR-.040-.020)
    overhead=dict(center=[(xlo+xhi)/2,(ylo+yhi)/2,TOP],size=[(xhi-xlo)/2,(yhi-ylo)/2])
    result=dict(bench=table,overhead=overhead,items=items)
    if bridge:result['head']=head_view(items[-1]['pose'])
    if duo:overhead.update(head_view(items[-1]['pose'],duo=True))
    return result


def box(name,pos,size,mat):
    return dict(name=name,type='box',pos=pos,size=size,material=mat)

def cylinder(name,pos,size,mat,quat=(1,0,0,0)):
    return dict(name=name,type='cylinder',pos=pos,size=size,quat=quat,material=mat)


def bench_parts():
    yield box('bench',(0,0,TOP-.050),(.60,.4,.05),'slab')
    for i,(x,y) in enumerate(product((-.506,.506),(-.306,.306))):
        yield box('bench_leg'+str(i),(x,y,-.4635),(.045,.045,.3625),'frame')
        yield cylinder('bench_level'+str(i),(x,y,-.853),(.020,.027),'metal')
        yield cylinder('bench_foot'+str(i),(x,y,-.8905),(.061,.0105),'rubber')
    for j,z in enumerate((-.146,-.646)):
        for i,x in enumerate((-.506,.506)):
            yield box(f'bench_end{j}_{i}',(x,0,z),(.042,.261,.045),'frame')
        for i,y in enumerate((-.306,.306) if j==0 else (.306,)):
            yield box(f'bench_rail{j}_{i}',(0,y,z),(.461,.042,.045),'frame')


def chest():
    # Tapered cover with a broad, flat seat at each lateral attachment.
    rings=((-78,60,68),(-60,62,73),(28,62,70),(61,62,59),(74,55,54))
    return [(sx*w*.001,sy*d*.001,z*.001) for z,w,d in rings
            for sx,sy in [(-1,-1),(1,-1),(1,1),(-1,1)]]


def bridge_parts():
    """120 mm horizontal extrusion, cheek plates and fixed camera mast."""
    yield box('beam',(0,0,-.030),(.213,.060,.060),'shell')
    q=math.sqrt(.5)
    # Bolted ties straddle the post and the beam on their front/back faces.
    for tag,sign in [('front',1),('back',-1)]:
        yield box('tie_'+tag,(0,sign*.065,-.083),(.060,.005,.091),'shell')
        for k,(x,z) in enumerate(product((-.040,.040),(-.030,-.070,-.150))):
            yield cylinder('tie_'+tag+str(k),(x,sign*.075,z),(.009,.005),'bolt',(q,-sign*q,0,0))
    for side,sign in (('left',-1),('right',1)):
        yield box(side+'_cheek',(.219*sign,0,-.030),(.006,.074,.060),'shell')
        for k,(y,z) in enumerate(product((-.040,.040),(-.070,.010))):
            yield cylinder(side+'_cap'+str(k),(.230*sign,y,z),(.009,.005),'bolt',(q,0,sign*q,0))
    yield from camera_parts()


def shoulder_parts(arm,side):
    """Seat and two welded webs between the arm-specific pad and cheek."""
    adapter=plate(arm)
    sign=1 if side=='right' else -1
    dx,dz=math.sin(TILT),math.cos(TILT)
    px,py=adapter.xy
    cy=STAND_OFFSET+px
    # Leave a 1 mm reveal around the pad. The seat faces are parallel
    # to the mounting plane and 20 mm / 32 mm below the arm respectively.
    w,d=(r-.001 for r in adapter.size)
    pos=(sign*(SHOULDER-.026*dx)-py*dz,cy,-.026*dz+sign*py*dx)
    seat=box(side+'_seat',pos,(w,d,.006),'shell')
    seat['quat']=shoulder_quat(math.pi/2,sign)
    yield seat
    # Limit the webs to the overlap between the two mating faces. These
    # spacings leave the four cheek bolts at y=±40 mm clear on both sides.
    spread=min(w-.010,.059,.064-abs(cy))
    zmid=-.032*dz+sign*py*dx
    lo=max(-.088,zmid-(d-.002)*dx)
    hi=min(.028,zmid+(d-.002)*dx)
    for k,y in enumerate((cy-spread,cy+spread)):
        vertices=[]
        for z in (lo,hi):
            # At the inner face of the seat: dx*(x-shoulder) + dz*z = -32 mm.
            a,b=sorted((sign*.225,sign*(SHOULDER-(.032+dz*z)/dx)))
            vertices.extend([(a,y-.007,z),(b,y-.007,z),(b,y+.007,z),(a,y+.007,z)])
        yield dict(name=f'{side}_brace{k}',type='mesh',vertices=vertices,material='shell',pos=(0,0,0))


def lens_frame(x,y,z,duo=False):
    """Camera-relative right, up and backward axes."""
    pitch,pos=(DUO_PITCH,DUO_POS) if duo else (HEAD_PITCH,HEAD_POS)
    co,si=math.cos(pitch),math.sin(pitch)
    return x,pos[1]+si*y-co*z,pos[2]+co*y+si*z


def head_cable(duo=False):
    x,y,z=d415.USB
    x,y,z=lens_frame(x+.022,y,z,duo)
    loop=[(x,y,z),(.101,y,z),(.110,y-.002,z-.003),(.116,y-.005,z-.009),
          (.118,y-.009,z-.018),(.116,y-.013,z-.026),(.110,y-.018,z-.034),
          (.100,y-.022,z-.041),(.031,.001,z-.090),(.020,0,z-.105)]
    if duo:
        # Loop behind the pivot, clip to the short post and enter the
        # chest through a grommet between the two right mounting screws.
        return [*loop,(.016,0,z-.119),(.016,0,.126),(.019,0,.117),
                (.027,0,.106),(.030,0,.099),(.030,0,.088)]
    # Strain relief loop behind the lens, routed around the locking sleeve.
    return [*loop,
            (.014,0,.536),(.014,0,.425),(.022,0,.374),(.022,0,.318),
            (.017,0,.274),(.017,0,.120),(.019,0,.098),(.029,0,.077),
            (.054,0,.059),(.063,0,.050),(.064,0,.041)]


def camera_parts(duo=False):
    """Rear M3 plate and rail connecting the D415 to a clamped mast pivot."""
    pitch,pos=(DUO_PITCH,DUO_POS) if duo else (HEAD_PITCH,HEAD_POS)
    rail_z=d415.BACK+.003
    rail_y=(rail_z*math.cos(pitch)-pos[1])/math.sin(pitch)
    pivot=lens_frame(0,rail_y,rail_z,duo)[2]
    if duo:
        yield box('head_foot',(0,0,.078),(.040,.040,.004),'metal')
        for k,(x,y) in enumerate(product((-.030,.030),repeat=2)):
            yield cylinder('head_cap'+str(k),(x,y,.085),(.0055,.003),'bolt')
        sections=[('socket',.019,.082,.102),('mast',.013,.102,pivot-.025)]
    else:
        yield box('head_foot',(0,0,.036),(.048,.051,.006),'metal')
        for k,(x,y) in enumerate(product((-.034,.034),(-.040,.040))):
            yield cylinder('head_cap'+str(k),(x,y,.046),(.007,.004),'bolt')
        sections=[('socket',.020,.042,.064),('mast',.014,.064,.325),
                  ('collar',.018,.325,.369),('extension',.011,.369,pivot-.025)]
    sections.append(('neck',.014,pivot-.025,pivot-.010))
    for name,r,lo,hi in sections:
        yield cylinder('head_'+name,(0,0,(lo+hi)/2),(r,(hi-lo)/2),'carbon')
    q=math.sqrt(.5)
    yield cylinder('head_pivot',(0,0,pivot),(.017,.014),'carbon',(q,0,q,0))
    for sign in (-1,1):
        yield cylinder('pivot_cap'+str(sign),(.017*sign,0,pivot),(.007,.003),'bolt',(q,0,sign*q,0))
    angle=(math.pi/2-pitch)/2
    tilt=(math.cos(angle),math.sin(angle),0,0)
    a,b=rail_y+.012,-.009
    yield dict(box('head_rail',lens_frame(0,(a+b)/2,rail_z,duo),(.009,(b-a)/2,.003),'carbon'),quat=tilt)
    for name,kind,point,size,mat in overhead.backplate():
        yield dict(name='head_'+name,type=kind,pos=lens_frame(*point,duo=duo),size=size,
                   material={'alloy':'bolt','barrel':'carbon','rubber':'rubber'}[mat],quat=tilt)
    for z,r in ([(.158,.017),(.264,.017)] if duo else [(.185,.018),(.490,.015)]):
        yield cylinder('clip'+str(int(z*1000)),(.003,0,z),(r,.005),'rubber')
    if duo:yield cylinder('head_grommet',(.030,0,.085),(.006,.003),'rubber')
    else:yield cylinder('head_grommet',(.064,0,.0355),(.009,.0055),'rubber')
    path=head_cable(duo)
    for i,(a,b) in enumerate(zip(path,path[1:])):
        yield dict(name=f'head_usb{i}',type='capsule',fromto=(*a,*b),size=(.003,),material='rubber')


def parts(name,scale=1.):
    """Furniture solids in their body's local axes. Only columns scale in Z."""
    duo=name.startswith('duo')
    if name=='bench':
        yield from bench_parts()
    elif name.endswith('-base'):
        w,d=(.230,.190) if duo else (.195,.170)
        yield box('anchor_plate',(0,0,.013),(w,d,.013),'frame')
        a=.093 if duo else .126
        yield box('post_flange',(0,0,.033),(a,a,.007),'metal')
        for k,(sx,sy) in enumerate(product((-1,1),repeat=2)):
            yield cylinder('floor_bolt'+str(k),((w-.026)*sx,(d-.026)*sy,.036),(.018,.010),'bolt')
            yield cylinder('flange_bolt'+str(k),((a-.017)*sx,(a-.017)*sy,.047),(.0126,.007),'bolt')
    elif name=='bridge-column':
        yield box('post',(0,0,scale/2),(.060,.060,scale/2),'shell')
    elif name=='bridge-head':
        yield from bridge_parts()
    elif name.startswith('bridge-'):
        _,arm,side=name.split('-')
        yield from shoulder_parts(arm,side)
    elif name=='slim-column':
        yield box('post',(0,0,scale/2),(.030,.060,scale/2),'metal')
    elif name.endswith('-column'):
        r=.040 if duo else .080
        yield box('post',(0,0,scale/2),(r,r,scale/2),'metal')
    elif name=='duo-head':
        yield dict(name='chest',type='mesh',vertices=chest(),material='shell',pos=(0,0,0))
        for side,sign in [('left',-1),('right',1)]:
            yield cylinder(side+'_riser',(.066*sign,0,0),(.057,.004),'shell',
                           (math.sqrt(.5),0,sign*math.sqrt(.5),0))
        yield from camera_parts(duo=True)
    else:raise ValueError(name)


def numbers(v):return ' '.join(format(x,'.12g') for x in v)


def install(root,item,bench=None,visual=False):
    x,y,z,a=item['pose']
    body=ET.SubElement(root.find('worldbody'),'body',name=item['body'],pos=numbers((x,y,z)),
                       quat=numbers((math.cos(a/2),0,0,math.sin(a/2))))
    for solid in parts(item['file'].split('/')[-1],item.get('scale',1)):
        name=item.get('prefix','')+solid['name']
        if name=='bench' and bench is not None:
            g=bench;body.append(g) # preserve each instrument's friction/contact law
        else:g=ET.SubElement(body,'geom',name=name,contype='2',conaffinity='1')
        g.set('type',solid['type'])
        if 'fromto' in solid:g.set('fromto',numbers(solid['fromto']))
        else:g.set('pos',numbers(solid['pos']))
        g.set('rgba',COLORS[solid['material']])
        if solid.get('visual'):g.attrib.update(contype='0',conaffinity='0')
        if 'vertices' in solid:
            ET.SubElement(root.find('asset'),'mesh',name=name+'_mesh',
                          vertex=numbers(n for v in solid['vertices'] for n in v))
            g.set('mesh',name+'_mesh')
        else:g.set('size',numbers(solid['size']))
        if 'quat' in solid:g.set('quat',numbers(solid['quat']))
    support=item['file'].split('/')[-1]
    if support in ('bridge-head','duo-head'):
        # MuJoCo looks along camera-local -Z; +Y points up in the image.
        duo=support=='duo-head'
        view=head_view([0,0,0,0],duo)
        overhead.attach_module(body,'head',view['pos'],math.pi/2-(DUO_PITCH if duo else HEAD_PITCH),visual)
        ET.SubElement(body,'camera',name='overhead' if duo else 'head',pos=numbers(view['pos']),
                      xyaxes=numbers([1,0,0]+view['up']),fovy=numbers([view['fov']]))


def arrange(root,spec,schemas,visual=False):
    """Replace the original bench when requested. Leave the lab floor in place."""
    furniture=layout(spec['asset'],schemas,spec.get('bench'))
    world=root.find('worldbody')
    bench=None
    for item in furniture['items']:
        if item['body']=='worktable':
            bench=world.find("geom[@name='bench']")
            for g in world.findall('geom'):
                if g.get('name','').startswith('bench'):world.remove(g)
        install(root,item,bench,visual)
    if 'pos' in furniture['overhead']:
        old=world.find("body[@name='overhead_mount']")
        if old is not None:world.remove(old)
    else:fit_overhead(world,furniture['overhead'],visual)
    return furniture
