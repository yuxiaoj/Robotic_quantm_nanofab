"""Loose task chairs, drafting stool and folding seat around the survey benches."""
from math import cos, sin, pi, tau

import numpy as np

from ..decals import disc
from ..fabrication_props import ring
from ..scene import rotation
from .litho_props import bend


CLOTH = {
    'ash_cloth': ('777578','565558','999695'),
    'indigo_cloth': ('1c2246','171931','4e526e'),
    'plum_cloth': ('363148','211f2c','656475'),
}


def upholstery(b,center,w,d,h,mat,bottom,back):
    """Foam settling at the center, with small angular gathers around the seam."""
    angle = (pi/2+.106,0,0) if back else (0,0,0)
    R = rotation(angle)
    a = np.linspace(0,tau,2049)
    outline = np.array([np.cos(a),np.sin(a)])
    outline = np.sign(outline)*np.abs(outline)**(.73 if back else .58)
    length = np.r_[0,np.linalg.norm(np.diff(outline,axis=1),axis=0).cumsum()]
    n = 168
    s = np.arange(n)/n
    u,v = [np.interp(s*length[-1],length,side) for side in outline]
    phase = tau*s+(6*d if back else h)

    def row(span,height):
        x,y = span*u,span*v
        if back:
            z = .032*x*x - .018*y*y + .012*np.exp(-((y+.36)/.36)**2)
            pinch = 1+.08*y
        else:
            z = .014*x*x+.003*y-.004*np.maximum(-y,0.)**4
            pinch = 1-.049*y
            if b.name=='olympus_seat_seat' and height<-.192:
                # The front of the pan curves up to clear the desk stretcher.
                rise = np.sin(.5*pi*np.clip((-y-.48)/.39,0,1))**2
                z += .009*rise*min(1.,(-.192-height)/.19)
        # Tailored fabric draws tighter across the straight sides.
        puckers = np.sin(23*phase+1.4*np.sin(6*phase)+8*span)**5
        puckers *= .32+.81*np.abs(u*v)
        z += height*h+.0039*puckers*span**5*max(0.,min(1.,height*4+.82))
        z += .0027*x*y-.002*np.cos(11*x+3*y)*(1-span)
        return np.column_stack((.5*w*pinch*x,.5*d*y,z))@R.T+center

    shell = [(.001,-.412),(.149,-.414),(.302,-.415),(.461,-.418),
             (.589,-.425),(.722,-.431),(.803,-.433),(.892,-.427),
             (.937,-.405),(.975,-.303),(.990,-.192)]
    padded = [shell[-1],(.995,-.12),(1.,.095),(.986,.22),(.963,.319),
              (.952,.326),(.940,.348),(.931,.365),(.920,.388),(.882,.438),
              (.772,.479),(.613,.493),(.455,.461),(.306,.412),(.143,.385),(.001,.379)]
    for layers,color in ((shell,bottom),(padded,mat)):
        p = np.arange((len(layers)-1)*n)
        q = np.where((p+1)%n==0,p-n+1,p+1)
        faces = np.column_stack((p,q,q+n,p+n))
        b.mesh(np.vstack([row(*at) for at in layers]),faces,color,True)
    b.sphere(center,(.46*w,.44*d,.52*h),None,angle)
    b.box(center,(.81*w,.70*d,.69*h),None,rot=angle)
    return row(.953,.334),row(.931,.365),row(.920,.388)


def welt(b,mat,seam,outer,inner):
    """Piping set into the narrow channel and a row of raised lockstitches."""
    bend(b,[*seam,seam[0]],.00203,mat+'_binding',sides=8,steps=1)
    along = np.roll(outer,-1,axis=0)-outer
    edge = inner-outer
    normal = np.cross(along,edge)
    normal /= np.linalg.norm(normal,axis=1)[:,None]
    center = outer+.40*edge+.00019*normal
    edge *= .00038/np.linalg.norm(edge,axis=1)[:,None]
    vertices = []
    for start in (.03,.53):
        for t,side in ((start,-1),(start+.38,-1),(start+.38,1),(start,1)):
            at = center+side*edge
            vertices.append((1.-t)*at+t*np.roll(at,-1,axis=0))
    n = len(center)
    q = np.arange(n)[:,None]+n*np.arange(4)
    b.mesh(np.vstack(vertices),np.vstack((q,q+4*n)),mat+'_thread')


def cushion(b,center,w,d,h,mat,*,back=False,bottom='charcoal'):
    """Rounded seat with a piped welt and a pressed-in lumbar or seat area."""
    if mat in CLOTH:
        return upholstery(b,center,w,d,h,mat,bottom,back)
    angle = (pi/2+.106,0,0) if back else (0,0,0)
    R = rotation(angle)
    a = np.arange(60)*tau/60
    uv = np.column_stack((np.cos(a),np.sin(a)))
    contour = np.sign(uv)*np.abs(uv)**(.76 if back else .60)
    edges = [(0.001,-.412),(.851,-.439),(.954,-.389),(.988,-.232),
             (.991,-.13),(1.,-.117),(.991,-.103),(.997,.093),
             (.966,.294),(.894,.402),(.845,.461),(.616,.506),(.304,.423),(.001,.409)]
    vertices, faces = [],[]
    for j,(span,z) in enumerate(edges):
        for i,(x,y) in enumerate(contour*span):
            pinch = 1+.09*y if back else 1-.049*y
            curve = .032*x*x - .022*y*y if back else .015*x*x+.004*y
            crease = .0015*sin(a[i]*36 + y*26)**7 * (span**8)
            vertices.append(center+R@[.5*w*pinch*x,.5*d*y,z*h+curve+crease])
            if j:
                p,q = 60*j+i,60*j+(i+1)%60
                faces.append((p-60,q-60,q,p))
    b.mesh(vertices,faces[:4*60],bottom,True)
    b.mesh(vertices,faces[4*60:],mat,True)
    b.sphere(center,(.46*w,.44*d,.52*h),None,angle)
    b.box(center,(.81*w,.70*d,.69*h),None,rot=angle)


def office_caster(room, base, index, x, y, radius, cap):
    """A trailing axle steers when the chair moves. Twin tires roll independently."""
    heading = pi/2 + .24*sin(2.11*index + base.rot[2])
    axle = (pi/2, 0, 0)
    hub = room.body(f"{base.name}_caster_{index}", (x, y, radius), heading,
                    parent=base.name, mass=.106,
                    joint=dict(type="hinge", axis=(0, 0, 1), limited="false",
                               damping=.00041, frictionloss=.006))
    hub.cyl((0, 0, .035), .007, .046, "steel", .001, collide=False)
    hub.box((-.007, 0, .007), (.040, .016, .038), "plastic", .006)
    hub.cyl((-.015, 0, 0), .005, .044, "steel", .0007, axle, False)
    hub.cyl((0, 0, .039), .016, .009, "plastic", .002, collide=False)
    base.mass -= hub.mass
    for side, key in ((-1, "inner"), (1, "outer")):
        tire = room.body(f"{hub.name}_{key}", (-.015, side*.017, 0),
                         parent=hub.name, mass=.057,
                         joint=dict(type="hinge", axis=(0, 1, 0), limited="false",
                                    damping=.00031, frictionloss=.008))
        base.mass -= tire.mass
        # A crowned tread contacts the floor at one point and grips laterally.
        tire.sphere((0, 0, 0), (radius, .008, radius), None)
        tire.cyl((0, 0, 0), radius, .016, "rubber", .0026, axle, False)
        tire.cyl((0, 0, 0), .79*radius, .017, cap, .0019, axle, False)
        tire.cyl((0, side*.0086, 0), .35*radius, .001, "plastic", .0004, axle, False)


def chair(r,name,pos,yaw,mat,*,high=False,arms=True,back_height=None,back_mid=.282):
    b = r.body(name,pos,yaw,mass=5.39)
    h = .589 if high else .468
    for i in range(5):
        a = tau*i/5
        ux = np.array([cos(a),sin(a)])
        b.box((*.153*ux,.109),(.304,.045,.039),'desk_frame',.011,rot=(0,.123,a))
        x,y = .284*ux
        office_caster(r,b,i,x,y,.029,"desk_frame")
    b.cyl((0,0,.174),.034,.22,'charcoal',.0027)
    b.cyl((0,0,h*.5+.102),.020,h-.32,'chrome',.0012)
    if high:
        for i in range(4):
            end = (.214*cos(pi*i/2),.214*sin(pi*i/2),.226)
            b.rod((0,0,.22),end,.013,'desk_frame')
        ring(b,(0,0,.226),.232,.211,.021,'steel',segments=72)
    seat = r.body(name+'_seat',(0,0,h),parent=b.name,mass=6.31,
                  joint=dict(type='hinge',axis=(0,0,1),limited="false",frictionloss=.13,damping=.08))
    seat.box((0,.021,-.061),(.181,.224,.044),'plastic',.014)
    seat.rod((.043,0,-.062),(.242,.019,-.072),.0052,'silver',False)
    seat.box((.225,.019,-.072),(.061,.022,.019),'black',.005)
    bend(seat,[(0,.10,-.065),(0,.216,-.059),(0,.259,.028),(0,.259,.206)],
         .027,'charcoal',collide=True)
    pad = cushion(seat,(0,0,0),.456,.419,.091,mat)
    if back_height is None:
        back_height = .416 if high else .393
    cover = mat if high or mat=='indigo_cloth' else 'charcoal'
    back = cushion(seat,(0,.209,.292 if high else back_mid),.436,back_height,.085,mat,
                   back=True,bottom=cover)
    if arms:
        for s in (-1,1):
            x = .266*s
            points = [(s*.146,.040,-.036),(x,.040,.026),(x,.013,.121),(x,-.026,.211)]
            bend(seat,points,.016,'desk_frame' if high else 'chrome',steps=2,collide=True)
            seat.box((x,-.021,.213),(.069,.239,.034),mat,.015)
    if mat in CLOTH:
        welt(seat,mat,*pad)
        welt(seat,mat,*back)
        seat.box((0,.247,.201),(.087,.044,.118),'charcoal',.011,collide=False)
        seat.cyl((0,.284,.183),.029,.022,'black',.003,(pi/2,0,0),False,n=12)
        seat.cyl((0,.295,.183),.010,.002,'desk_frame',.00078,(pi/2,0,0),False)
        if arms:
            for x in (-.266,.266):
                seat.box((x,-.021,.196),(.068,.237,.016),'charcoal',.0078,collide=False)
                seat.box((x,-.021,.203),(.069,.238,.005),mat+'_binding',.0024,collide=False)
                for y in (-.074,.041):
                    seat.cyl((x,y,.188),.0042,.002,'dull_steel',.00052,collide=False)


def round_stool(r,name,pos,yaw,high=False):
    b = r.body(name,pos,yaw,mass=3.906)
    h = .627 if high else .472
    b.cyl((0,0,h),.168,.037,None)
    # Rolled steel pan with a shallow recess for the laminated wood disc.
    b.lathe((0,0,h),[(0,-.018),(.163,-.018),(.168,-.015),(.169,-.012),
                     (.169,.006),(.168,.010),(.165,.013),(.154,.015),
                     (.151,.014),(.150,.010),(.150,-.014),(0,-.014)],'stool_rim',n=96)
    b.lathe((0,0,.219),[(.180+.005*cos(t),.005*sin(t))
                        for t in np.arange(12)*tau/12],'stool_rim',n=72)
    for s in (-1,1):
        for x in (-1,1):
            end = (.142*x,.142*s,.008)
            b.cyl(end,.012,.016,'rubber',.001)
            b.rod(end,(.10*x,.10*s,h-.013),.0091,'stool_rim')
    b.cyl((0,0,h+.002),.1496,.0326,'stool_edge',.002,collide=False,n=96)
    disc(r,b,'sample_'+name,lambda x,y:(.295*x,.295*y,h+.01837),rough=.34)
    for angle in np.arange(4)*pi/2+pi/4:
        axis = np.array([cos(angle),sin(angle),0])
        b.cyl(.1693*axis+(0,0,h-.005),.0041,.0027,'dull_steel',.0011,
              (0,pi/2,angle),False,n=20)


def green_seat(r,pos):
    green = r.material('green_vinyl','174433',rough=.269,style='rubber')
    b = r.body('folding_seat',pos,-1.507,mass=4.328)
    for s in (-1,1):
        x = .214*s
        for y in (-.213,.214):
            b.cyl((x,y,.016),.0145,.032,'rubber',.002)
        b.rod((x,-.213,.016),(x,.215,.796),.0115,'steel')
        b.rod((x,.214,.016),(x,.058,.518),.0115,'steel')
        b.cyl((x,.051,.507),.0148,.025,'silver',.001,(0,pi/2,0),False)
    for y,z in ((.173,.145),(-.095,.205),(-.024,.362),(.197,.769)):
        b.rod((-.211,y,z),(.211,y,z),.009,'steel')
    cushion(b,(0,-.025,.420),.406,.402,.043,green)
    cushion(b,(0,.178,.703),.420,.226,.035,green,back=True)


def seating(r):
    for name,(loop,binding,thread) in CLOTH.items():
        r.material(name,loop,rough=.733,style='cloth')
        r.material(name+'_binding',binding,rough=.612,style='cloth')
        r.material(name+'_thread',thread,rough=.679,style='cloth')
    gray,navy,violet = 'ash_cloth','indigo_cloth','plum_cloth'
    r.material('stool_rim','ada59a',metal=.83,rough=.28,style='steel')
    r.material('stool_edge','734120',rough=.377,style='wood')
    dock = r.selected_dock
    drafting = (1.828,1.694,0) if dock=='zeiss' else (1.198,2.190,0)
    chair(r,'drafting_seat',drafting,-.24,gray,high=True)
    if dock in ('nikon','transfer'):
        nikon = (2.510,5.156,0) if dock=='nikon' else (2.242,5.720,0)
        chair(r,'nikon_seat',nikon,2.921,navy,back_height=.496)
    else:
        chair(r,'nikon_seat',(2.492,5.214,0),-2.143,navy,back_height=.496)
    chair(r,'side_seat',(2.105 if dock=='bonder' else 1.81,4.781,0),2.82,violet,
          arms=False,back_height=.328)
    olympus = (2.489,1.786,0) if dock=='olympus' else (3.313,1.720,0)
    chair(r,'olympus_seat',olympus,1.667,gray,back_height=.512,back_mid=.354)
    round_stool(r,'transfer_seat',(2.733 if dock=='transfer' else 3.080,5.093,0),.538)
    bond = {'bonder':(1.387,4.548,0),'hood':(1.391,5.428,0)}.get(dock,(1.283,4.858,0))
    round_stool(r,'bond_stool',bond,-.218,True)
    spare = (1.941,1.097,0) if dock in ('bonder','hood') else (1.399,5.389,0)
    round_stool(r,'spare_seat',spare,-.326,True)
    green_seat(r,(1.63 if dock=='prep' else 1.238,3.227,0))
