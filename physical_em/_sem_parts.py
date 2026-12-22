"""SEM machining and passive joints. Local construction dimensions are millimetres."""
from dataclasses import dataclass
import json
import math
from pathlib import Path
from xml.etree.ElementTree import SubElement

import numpy as np

from mobile_lab.assembly import parts as part
from mobile_lab.handling import tools
from mobile_lab.native import numbers

mm = part.mm
MODELS = Path(__file__).parent / "models"
HARD = dict(solref=".002 1", solimp=".9995 .9998 .00003",
            friction=".42 .0001 .000001", condim="3")
PITCH = dict(solref=".002 1", solimp=".9999 .9999 .00001")
TURN = math.tau
SCOPE = (.90, .62)
TABLE = (-2.17, -.60, .54, 1.30)
TOP = .90
PREP = (-1.90, -.60)
HOLDER = (0., 100., 92.)
STUB = (-118., 100., 65.)
ADAPTER = (-122., 228., 70.)
GAUGE = (118., 252., 0.)
PIN_LEN = 8.
PIN_R = 1.6
CHIP_TOP = 3.8
HEIGHT_MAX = 55.


@dataclass(frozen=True)
class Carrier:
    name: str
    height: float
    radius: float
    bore: float
    key: float
    shaft: float
    depth: float
    pitch: float
    length: float


# Side set screw: M3 × 0.50 or 6-32 UNC (1/16-inch key).
CROSS = Carrier("cross", 6., 25., 1.70, 1.50, 3., 1.60, .5, 5.)
DISK = Carrier("disk", 10.7, 24., 1.65, 1.5875, 3.5052, 1.50, .79375, 3.175)


def prep(x, y, z):
    """Bench-local millimetres, x along its front edge and y toward the wall."""
    return (1000*PREP[0]-y, 1000*PREP[1]+x, 1000*TOP+z)


def kit(root, name, pos, grams, center, inertia):
    return part.loose(root.find("worldbody"), "prep/"+name, prep(*pos),
                      grams, center, inertia, euler="0 0 1.5707963267948966")


def inertia(body, grams, center, moments):
    SubElement(body, "inertial", pos=mm(center), mass=str(grams*.001),
               diaginertia=numbers(moments))


def pitch_joint(root, name, turning, moving, lead, travel, friction, *, down=False):
    """A revolute and prismatic pair with a physical lead, positive in the axis direction."""
    axis = "0 0 -1" if down else "0 0 1"
    SubElement(moving, "joint", name=name+"/travel", type="slide", axis=axis,
               range=mm(travel), armature=".3", solreflimit=".002 1",
               solimplimit=".999 .999 .00002")
    SubElement(turning, "joint", name=name+"/turn", type="hinge", axis=axis,
               frictionloss=str(friction), damping="1e-5", armature="1e-6",
               solreffriction=".002 1", solimpfriction=".9999 .9999 .00001")
    SubElement(root.find("equality"), "joint", name=name+"/pitch",
               joint1=name+"/turn", joint2=name+"/travel",
               polycoef=numbers((0, 1000*TURN/lead, 0, 0, 0)), **PITCH)


def ring(root, parent, name, inner, outer, bottom, top, n=16, **contact):
    """Identical convex sectors leave an open, circumscribed polygon at the bore."""
    angle = math.pi/n
    points = [(inner, sign*inner*math.tan(angle)) for sign in (-1, 1)]
    points.extend((outer*math.cos(a), outer*math.sin(a)) for a in np.linspace(-angle, angle, 5))
    vertices = [(x,y,z) for z in (bottom, top) for x,y in points]
    for i in range(n):
        geom = part.mesh(root,parent,name,vertices,None,euler=numbers((0,0,i*TURN/n)),
                         **(HARD | contact))
        geom.set("name", name+str(i))


def bearings(parent, name, radius, height, contact_r, direction=1, phase=0.):
    """Three round bearing points on the face distribute support without overlapping contacts."""
    for i in range(3):
        a = (i/3+phase)*TURN
        p = (radius*math.cos(a),radius*math.sin(a),height+direction*contact_r)
        part.shape(parent,"sphere",p,(contact_r,),name=name+str(i),**HARD)


def thread_receiver(root, parent, name, origin, nut, travel, diameter, friction):
    """A captive first-thread lip, with an open center, on a helical follower."""
    b = part.body(parent,name,origin)
    inertia(b, .10, (0,0,0), (1e-9,)*3)
    pitch_joint(root,name,b,b,.75,(-.35,travel+.35),friction,down=True)
    part.body(b,name+"/axis",euler=part.DOWN)
    eq = root.find("equality")
    SubElement(eq,"joint",name=name+"/waiting",joint1=name+"/turn",**PITCH)
    SubElement(eq,"weld",name=name+"/thread",body1=name+"/axis",body2=nut+"/axis",
               active="false",**PITCH)
    # The inner edge on the stage stops the M6 crest. The outer edge on
    # the rod stops the disk. Both faces move down with their followers.
    lo,hi = (2.60,3.06) if diameter==6 else (1.91,2.31)
    ring(root,b,name+"/lip",lo,hi,-.32,0.,n=12,
         friction=".16 .00001 .00001")
    part.annulus(root,b,name+"/lead",hi,lo,-.32,0.,"satin_steel",bevel=.04)


def stage(root, disk):
    door = root.find(".//body[@name='sem/door']")
    for y in (-95.,95.):
        part.shape(door,"cylinder",(-137.5,y,1140),(8.,27.5),zaxis="1 0 0",**HARD)
    b = part.body(door,"sem/plate",(185.,0.,1008.))
    ring(root,b,"sem/plate/wall",3.10,80.,-32.,0.)
    part.lathe(root,b,"sem/plate/top",
               [(-12.,79.7),(-11.7,80.),(-.36,80.),(0.,79.64),(0.,3.36),
                (-.26,3.10),(-12.,3.10)],"satin_steel",n=144)
    part.lathe(root,b,"sem/plate/base",
               [(-32.,83.6),(-31.6,84.),(-29.,84.),(-28.7,83.4),(-28.4,84.),
                (-16.,84.),(-15.7,83.4),(-15.4,84.),(-12.4,84.),(-12.,83.6),
                (-12.,3.10),(-32.,3.10)],"oxide",n=144)
    ring(root,b,"sem/plate/skirt",78.,84.,-32.,-12.,n=24)
    # Standalone M6 stud on the disk adapter. The cross stem is itself threaded.
    nut = "prep/disk_base" if disk else "prep/cross"
    thread_receiver(root,b,"sem/stage",(0,0,-.12),nut,4.5 if disk else 12.,6.,.002)


def stand(root, name, xyz, radius, bore, depth):
    x,y,top = xyz
    b = part.body(root.find("worldbody"),"prep/stand_"+name,prep(x,y,0))
    foot = top-depth
    part.shape(b,"cylinder",(0,0,foot/2),(radius,foot/2),**HARD)
    part.shape(b,"cylinder",(0,0,foot/2),(radius,foot/2),"anodized")
    part.annulus(root,b,"stand/"+name+"/cap",radius,bore,foot,top,"aluminum",bevel=.23)
    ring(root,b,"stand/"+name+"/wall",bore,radius,foot,top-.08,n=12)
    if name=="cross":
        for k in range(4):
            a = k*math.pi/2
            part.shape(b,"sphere",(14*math.cos(a),14*math.sin(a),top-1.5),(1.5,),**HARD)
    else:
        r = 4.8 if name=="stub" else min(radius-2.,8.)
        bearings(b,"stand/"+name+"/pad",r,top,.8,-1)
    return b


def chip_stub(root, spec, loaded):
    if loaded:
        pos = (HOLDER[0], HOLDER[1]-spec.radius + spec.bore-PIN_R, HOLDER[2]+spec.height)
    else:
        pos = STUB
    b = kit(root,"stub",pos,1.248,(0,0,.96),(1.71e-8,1.71e-8,2.14e-8))
    profile = [(-8.,.012),(-8.,1.48),(-7.88,1.6),(0.,1.6),(0.,6.20),
               (.15,6.35),(1.02,6.35),(1.20,6.1),(1.96,6.1),(2.14,6.35),
               (3.,6.35),(3.15,6.20),(3.15,.012)]
    part.lathe(root,b,"stub/head_and_pin",profile,"aluminum",n=64)
    # The cylinder matches the pin envelope to 20 microns. Rounded
    # bearing lands at full diameter stabilize contacts on the bore wall.
    part.shape(b,"cylinder",(0,0,-PIN_LEN/2),(PIN_R-.02,PIN_LEN/2),name="stub/pin",**HARD)
    for i,z in enumerate((PIN_R,spec.height/2,PIN_LEN-PIN_R)):
        # Resolving a few microns of compliance at the loaded contacts
        # keeps the grip stable as the holder spins or changes direction.
        # The middle land is cylindrical so screw pressure cannot wedge the
        # pin upward as contact migrates axially during repeated turns.
        kind,size = ("capsule",(PIN_R,.62)) if i==1 else ("sphere",(PIN_R,))
        part.shape(b,kind,(0,0,-z),size,name="stub/land"+str(i),priority="2",
                   margin=".000010",solref=".002 1",solimp=".994 .994 .00003",
                   condim="4",friction=".42 .0001 .000001")
    part.shape(b,"cylinder",(0,0,1.625),(6.35,1.525),name="stub/head",**HARD)
    bearings(b,"stub/support",2.52,0.,.48)
    part.shape(b,"cylinder",(0,0,3.225),(5.,.075),"oxide")
    part.shape(b,"box",(0,0,3.55),(2.5,2.5,.25),"silicon",contype="1",conaffinity="1",
               name="stub/sample",**HARD)


def side_screw(root, carrier, spec, loaded):
    # Socket axis +Z points out of the tapped side channel. A sprung ball
    # point represents the compliance of the pin, set screw and arm under load.
    name = "prep/set"
    start = .80 if loaded else 0.
    origin = (0.,-spec.radius-2.2+start,spec.height/2)
    b = part.body(carrier,name,origin,euler="1.5707963267948966 0 0")
    inertia(b,.20,(0,0,spec.length/2),(1e-9,)*3)
    pitch_joint(root,name,b,b,spec.pitch,(-.35-start,1.12-start),.00055,down=True)
    r = spec.shaft/2
    h, floor = spec.length, spec.length-spec.depth
    flats = spec.key+.05
    socket = part.hexagon(flats)
    part.lathe(root,b,"prep/set/surface",
               [(.32,.57),(.32,r-.18),(.48,r),(h-.10,r),(h,r-.10),
                (h,socket+.04),(h-.04,socket),(floor,socket),(floor,.025),
                (1.50,.025),(1.50,.57)],"oxide")
    part.shape(b,"cylinder",(0,0,(.32+floor)/2),(r,(floor-.32)/2),
               name="prep/set/floor",**part.HEX_CONTACT)
    ring(root,b,name+"/flat",.5*flats,r,floor,h,n=6,**part.HEX_CONTACT)
    preload = .80-.60-(spec.bore-PIN_R) if loaded else 0.
    tip = part.body(b,name+"/tip",(0.,0.,preload))
    inertia(tip,.02,(0,0,.55),(1e-11,)*3)
    SubElement(tip,"joint",type="slide",name=name+"/compression",axis="0 0 1",
               springref=str(-.001*preload),armature=".02",stiffness="12000",damping="22",
               range=mm((-.015-preload,.28-preload)),solreflimit=".002 1")
    part.shape(tip,"sphere",(0,0,.55),(.55,),"steel",name="prep/set/ball",
               contype="1",conaffinity="1",**HARD)


def carrier(root, spec, loaded):
    disk = spec==DISK
    stand(root,spec.name,HOLDER,19.,3.65,57. if not disk else 22.)
    stand(root,"stub",STUB,11.,1.85,12.)
    name = "prep/"+spec.name
    moments = (2.26e-5,2.25e-5,4.34e-5) if disk else (1.61e-5,1.61e-5,1.06e-5)
    b = kit(root,spec.name,HOLDER,90. if disk else 45.,(0,0,5.35 if disk else -4.84),moments)
    model = MODELS/"sem_carrier"/spec.name
    SubElement(root.find("asset"),"mesh",name=name,file=str(model.with_suffix(".obj")))
    SubElement(b,"geom",type="mesh",mesh=name,material="aluminum" if disk else "steel",
               **part.DISPLAY)
    walls = json.loads(model.with_suffix(".json").read_text())
    for i,wall in enumerate(walls):
        g = part.mesh(root,b,name+"/wall"+str(i),wall,None,**HARD)
        g.set("name",name+"/wall"+str(i))
    if not disk:
        part.thread(root,b,"prep/stem/thread",6.,.75,-53.,-22.,"brass")
        part.shape(b,"cylinder",(0,0,-11),(3.,11.),"brass")
        part.shape(b,"cylinder",(0,0,-26.5),(3.,26.5),name="prep/stem",**HARD)
    part.body(b,name+"/axis",(0,0,0 if disk else -53.),euler=part.DOWN)
    side_screw(root,b,spec,loaded)
    chip_stub(root,spec,loaded)


def sleeve(root, low):
    place = stand(root,"sleeve",ADAPTER,15.5,3.8,10.)
    # Contact under the outer cylinder, beyond its 24 mm bore.
    bearings(place,"stand/sleeve/outer",13.4,ADAPTER[2],.8,-1)
    b = kit(root,"sleeve",ADAPTER,53.,(0,0,15.),(8.7e-6,8.7e-6,9.8e-6))
    part.annulus(root,b,"sleeve/outer",15.,12.06,0.,30.,"steel",bevel=.18,n=64)
    ring(root,b,"prep/sleeve/wall",12.06,15.,.05,30.)
    bearings(b,"prep/sleeve/pad",13.5,0.,.8)
    extension = 0. if low else 6.
    tube = part.body(b,"prep/tube",(0,0,extension))
    inertia(tube,47.,(0,0,25.),(6.6e-6,6.6e-6,3.9e-6))
    pitch_joint(root,"prep/height",tube,tube,1.5,(-extension,9.-extension),.003)
    part.annulus(root,tube,"sleeve/tube",11.13,3.6,8.,38.,"steel",n=72)
    part.thread(root,tube,"sleeve/helix",24.,1.5,8.,38.,"steel")
    # The standard V-thread includes a solid core. This threaded tube is hollow.
    tube.remove(tube.findall("geom")[-1])
    part.annulus(root,tube,"sleeve/flange",15.,3.6,38.,41.,"satin_steel",n=72)
    ring(root,tube,"prep/tube/wall",3.6,12.,8.,38.)
    ring(root,tube,"prep/tube/flange",3.6,15.,38.,40.96)
    bearings(tube,"prep/tube/pad",5.9,41.,.62,-1)


def disk_base(root):
    stand(root,"base",ADAPTER,13.,3.6,12.)
    b = kit(root,"disk_base",ADAPTER,12.,(0,0,1.),(3.5e-7,3.5e-7,5.8e-7))
    part.body(b,"prep/disk_base/axis",(0,0,-4.5),euler=part.DOWN)
    part.thread(root,b,"base/stud",6.,.75,-4.5,0.,"brass")
    part.shape(b,"cylinder",(0,0,-2.25),(3.,2.25),name="prep/stem",**HARD)
    part.shape(b,"cylinder",(0,0,1.5),(10.,1.5),"steel")
    part.shape(b,"cylinder",(0,0,1.53),(10.,1.47),**HARD)
    bearings(b,"prep/disk_base/pad",7.4,0.,.8)
    cone = part.body(b,"prep/cone")
    rod = part.body(b,"prep/rod",(0,0,6.))
    inertia(cone,32.,(0,0,11.),(1.76e-6,1.76e-6,1.35e-6))
    inertia(rod,16.,(0,0,22.),(1.85e-6,1.85e-6,6.7e-8))
    pitch_joint(root,"prep/height",cone,rod,.75,(-6.,0.),.003)
    part.lathe(root,cone,"base/cone",[(3.04,9.90),(3.16,10.),(21.90,6.55),
                                     (22.,6.45),(22.,3.04),(3.04,3.04)],"steel")
    for i in range(5):
        ring(root,cone,"prep/cone/"+str(i)+"/",3.07,10.-i*.69,3.06+i*3.78,
             3.06+(i+1)*3.78,n=12)
    part.thread(root,rod,"base/thread",6.,.75,3.1,31.,"brass")
    part.thread(root,rod,"base/upper",4.,.75,31.,41.,"steel")
    part.shape(rod,"cylinder",(0,0,17.05),(3.,13.95),name="prep/rod/stem",**HARD)
    part.shape(rod,"cylinder",(0,0,36.),(2.,5.),name="prep/rod/thread",**HARD)
    wheel = part.body(rod,"prep/wheel",(0,0,6.))
    inertia(wheel,16.,(0,0,25.),(4.e-7,4.e-7,5.e-7))
    pitch_joint(root,"prep/wheel",wheel,wheel,.75,(-6.,0.),.003)
    edge = 9.10 + .15*np.cos(48*part.angles(192))
    part.lathe(root,wheel,"base/wheel",[(22.5,8.9),(22.7,edge),(26.3,edge),(26.5,8.9),
                                       (26.5,4.4),(30.9,4.4),(31.,4.30),(31.,3.04),(22.5,3.04)],
               "steel",n=192)
    ring(root,wheel,"prep/wheel/grip",3.07,9.25,22.5,26.5)
    ring(root,wheel,"prep/wheel/seat",3.07,4.4,26.5,30.95)
    bearings(wheel,"prep/wheel/pad",3.78,31.,.45,-1)
    thread_receiver(root,rod,"sem/rod",(0,0,40.88),"prep/disk",10.,4.,.0015)


def rack(root, key, u, v, top, half_width, channel):
    """Raised rests leave the center of each handheld tool free for a pinch grasp."""
    b = part.body(root.find("worldbody"),"prep/rest/"+key,prep(u,v,0.))
    part.shape(b,"box",(0,0,top/2),(half_width,5.,top/2),"anodized",
               contype="1",conaffinity="1",**HARD)
    for s in [-1,1]:
        part.shape(b,"box",(s*(channel+half_width)/2,0,top+1.5),
                   ((half_width-channel)/2,5.,1.5),"rubber",contype="1",conaffinity="1")


def hand_tools(root, spec):
    # Both tools lie parallel to the bench edge, on raised rests.
    s = part.Screw("sem", "", spec.shaft, spec.length, spec.pitch,
                   spec.shaft,spec.length,spec.key,spec.depth,0.,.2,0.)
    u,v,z = 160.,116.,65.
    part.driver(root,s,prep(u,v,z))
    rack(root,"bit",u+35.,v,z-(spec.key-.02)*.54,9.,2.)
    rack(root,"cap",u+145.,v,z-5.70,9.,6.5)
    root.find("asset/material[@name='overmold']").set("rgba",".97 .285 .027 1")
    u,v,z = -355.,116.,61.
    tweezers(root, prep(u,v,z))
    rack(root,"front",u+39.,v,z-4.5,15.,12.)
    rack(root,"heel",u+111.,v,z-4.5,5.,2.)


def tweezers(root, pos):
    """18 mm pin-stub tweezers. Passive spring leaves pressed by contact on either handle."""
    name = "prep/tweezers"
    b = part.body(root.find("worldbody"),name,pos,euler=part.DOWN)
    SubElement(b,"freejoint",name=name+"/pose")
    tools.materials(root)
    tools.inertial(b,4.,(0,0,112.5),(2.,9.,15.))
    tools.blade(root,b,name+"/heel",[(105,0,2.,9.),(117,0,2.,9.),(120,0,2.,5.)],"alloy")
    for label,sign in (("L",-1),("R",1)):
        leaf = part.body(b,name+"/"+label)
        tools.inertial(leaf,7.01,(sign*7.2,0,57.),(1.,9.,92.))
        SubElement(leaf,"joint",type="hinge",name=name+"/bend_"+label,
                   axis=f"0 {sign} 0",pos=mm((sign*.5,0,105.)),range="-.02 .09",
                   stiffness="3.1",damping=".012",armature="2e-5",solreflimit=".002 1")
        x = sign*9.
        tools.blade(root,leaf,name+"/spring_"+label,[(70,x,1.,9.),(105,sign*.5,1.,9.)],"alloy")
        tools.solid(leaf,name+"/grip_"+label,(x,0,51.),(.5,4.5,19.),**tools.HANDLE)
        tools.blade(root,leaf,name+"/surface_"+label,[(32,x,1.,9.),(70,x,1.,9.)],
                    "alloy",collide=False)
        tip = 9.6*sign
        slope = sign*(9.-6.35)/105.
        end = (5.,tip-5*slope,1.2,4.)
        tools.blade(root,leaf,name+"/blade_"+label,[end,(19.,x,1.,5.),(32.,x,1.,9.)],"alloy")
        tools.blade(root,leaf,name+"/pad_"+label,[(0.,tip,1.2,4.),end],"alloy",collide=False)
        tools.solid(leaf,name+"/tip_"+label,(tip-2.5*slope,0,2.5),(.6,2.,2.5),
                    euler=numbers((0,-slope,0)),priority="2",condim="4",
                    friction=".45 .00035 .00002",solref=".003 1",solimp=".997 .999 .00004")


def gauge(root):
    b = kit(root,"gauge",GAUGE,33.,(13.44,-25.75,29.59),(2.09e-5,1.03e-5,1.18e-5))
    for center,size in [((11.5,-24.,29.),(1.5,24.,29.)),((14.,15.,56.5),(4.,15.,1.5)),
                        ((20.5,-46.5,24.5),(7.5,1.5,24.5))]:
        part.shape(b,"box",center,size,"aluminum",contype="1",conaffinity="1",**HARD)
    # Marks on both sides of the plate include the 55 mm arm level.
    for x in (9.99,13.01):
        for z in range(50,56):
            length = 15 if z%5==0 else 4.
            part.shape(b,"box",(x,-.75-length/2,z),(.014,length/2,.1),"oxide")
        strokes = [[(0,0),(0,3),(1.2,1.45),(2.4,3),(2.4,0)],
                   [(3.2,0),(4.3,3),(5.4,0)],[(3.65,1.15),(4.97,1.15)],
                   [(6.,0),(8.1,3)],[(6.,3),(8.1,0)]]
        for stroke in strokes:
            for (y0,z0),(y1,z1) in zip(stroke,stroke[1:]):
                sign = 1 if x>12 else -1
                center = (x,-22+sign*((y0+y1)/2-4),53.5+(z0+z1)/2)
                angle = math.atan2(z1-z0,sign*(y1-y0))
                part.shape(b,"box",center,(.014,math.hypot(y1-y0,z1-z0)/2,.12),"oxide",
                           euler=numbers((angle,0,0)))
