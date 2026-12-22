"""Micromechanical parts of the TEM loading bench. Geometry below is in mm.

Dimensions: folder 024, Gilder G200, PELCO #160. Holder channels, latch
profile, spring rates and friction are estimates. Each exposed diamond is a
real cavity. The rendered 200-mesh grid has individual open cells, but its
contact surface is a solid 20 µm disk: a tool entering the mesh can damage it.
"""
from pathlib import Path
from xml.etree.ElementTree import SubElement
from math import asin, cos, pi, radians, sin, tan

import numpy as np
from scipy.spatial.transform import Rotation

from mobile_lab.native import numbers
from mobile_lab.handling.tools import blade, materials, inertial, mm, HANDLE

MESHES = Path(__file__).parent / "models" / "bench"
ORIGIN = np.array([-1.740, -.728, .900])
TURN = Rotation.from_euler("z", -90, degrees=True)
SEAT = np.array([0., 0., 58.])
PIVOT = np.array([-33.2, 0., 2.2])
SLOT = np.array([0., 70., 5.525])
TRAY = {"spacer": np.array([4., -38., 10.06]),
        "clip": np.array([4., -48., 10.06])}
PARK = {"tweezers": np.array([4., 119., 82.]),
        "pin": np.array([4., -227., 82.])}
PARKED = Rotation.from_euler("x", -90, degrees=True)
GRID_R = 1.525
GRID_T = .020
OPEN = asin(3./95)
STIFFNESS = 1.2
# Contacts at a steel point are much stiffer than the fingertip grips.
FINE = dict(solref=".0002 1", solimp=".9999 .9999 .000005",
            condim="3", priority="3", friction=".25 .000015 .000007")
POINT = dict(FINE, priority="4", condim="6", friction=".30 .000025 .000015")
COLOURS = {
    "white": (".81 .84 .81 1", 0, .36),
    "slate": (".043 .077 .09 1", .14, .38),
    "ceramic": (".92 .89 .80 1", 0, .6),
    "rubber": (".023 .035 .038 1", 0, .65),
    "blue": (".015 .080 .31 1", .05, .32),
    "silver": (".68 .71 .74 1", .96, .28),
    "steel": (".53 .58 .61 1", .9, .26),
    "brass": (".69 .48 .20 1", .91, .28),
    "gold": (".75 .55 .25 1", .92, .26),
    "tgold": (".79 .60 .29 1", .92, .27),
    "bronze": (".56 .36 .16 1", .89, .35),
    "copper": (".70 .32 .11 1", .88, .31),
    "dsteel": (".22 .25 .29 1", .90, .32),
    "black": (".033 .035 .04 1", .17, .41),
    "clear": (".61 .79 .85 .24", .01, .11)
}


def world(p):
    return ORIGIN + TURN.apply(p) * .001


def quat(rotation):
    return numbers(np.roll(rotation.as_quat(), 1))


def prepare(root):
    assets = root.find("asset")
    materials(root)
    for key, (color, metal, rough) in COLOURS.items():
        SubElement(assets, "material", name="prep_"+key, rgba=color, metallic=str(metal),
                   roughness=str(rough), specular=str(.32+.40*metal), shininess=str(1-rough))


def meshes(root, body, group, pos=(0, 0, 0)):
    for file in sorted(MESHES.glob(group+"__*.obj")):
        name = "prep/"+file.stem
        assets = root.find("asset")
        if assets.find(f"mesh[@name='{name}']") is None:
            SubElement(assets, "mesh", name=name, file=str(file), inertia="shell")
        material = file.stem.split("__")[-1]
        SubElement(body, "geom", type="mesh", mesh=name, material="prep_"+material, pos=mm(pos),
                   group="2", density="0", contype="0", conaffinity="0")


def part(parent, name, point, orient=None):
    options = dict(quat=quat(orient)) if orient is not None else {}
    return SubElement(parent, "body", name="prep/"+name, pos=mm(point), **options)


def loose(root, name, point, orient):
    body = SubElement(root.find("worldbody"), "body", name="prep/"+name,
                      pos=numbers(world(point)), quat=quat(TURN*orient))
    SubElement(body, "freejoint", name="prep/"+name)
    return body


def shape(parent, kind, point, size, finish=None, name=None, contact=None, **attributes):
    options = {} if contact is None else contact.copy()
    if name:
        options["name"] = "prep/"+name
    if finish:
        options.update(group="2", material="prep_"+finish)
        if contact is None:
            options.update(contype="0", conaffinity="0")
    else:
        options.update(group="3")
    options.update(attributes)
    return SubElement(parent, "geom", type=kind, pos=mm(point), size=mm(size), **options)


def box(parent, lo, hi, **kw):
    lo, hi = np.asarray(lo), np.asarray(hi)
    return shape(parent, "box", (lo+hi)/2, (hi-lo)/2, **kw)


def arc(parent, ri, ro, z0, z1, start=0, end=360, n=16, **kw):
    """A hollow annular collision wall tangent at its inner diameter."""
    width = radians((end-start)/n)
    for i in range(n):
        az = radians(start)+(i+.5)*width
        mid = (ri+ro)*.5
        pos = (mid*cos(az), mid*sin(az), (z0+z1)*.5)
        shape(parent,"box",pos,((ro-ri)/2,ro*tan(width/2),(z1-z0)/2),
              euler=numbers((0,0,az)),contact=FINE,**kw)


def ring(parent, ri, ro, half_height, n=16):
    # Inscribe the outside corners to respect the radial assembly clearance.
    outer = ro*cos(pi/n)
    for i in range(n):
        az = 2*pi*i/n
        mid = (outer+ri)/2
        shape(parent,"box",(mid*cos(az),mid*sin(az),0),
              ((outer-ri)/2,ro*sin(pi/n),half_height),
              euler=numbers((0,0,az)),contact=FINE)


def annulus_inertia(body, mass, ri, ro, thickness):
    axial = mass * (ri**2+ro**2)*.5e-6
    radial = .5*axial + mass*thickness**2*1e-6/12
    SubElement(body,"inertial",pos="0 0 0",mass=str(mass),diaginertia=numbers((radial,radial,axial)))


def seat_face(holder, ri, ro, floor, top, start, end):
    # A regular supporting manifold just proud of the metal. It avoids
    # coincident GJK features across neighbouring sections of the ledge.
    arc(holder,ri,ro,floor,top-.003,start,end,n=16)
    for a in np.radians(np.linspace(start+6,end-6,12)):
        shape(holder,"sphere",(1.31*cos(a),1.31*sin(a),top-.08),(.08,),contact=FINE)


def grid_box(root, stand):
    case = part(stand, "box", (0,70,0))
    box(case,(-68,-20.5,0),(9.5,20.5,4),finish="white",contact=FINE,name="slot_floor")
    meshes(root,case,"gridbox",(0,0,4))
    # Front row open under a partly slid-back cover. Every visible slot works.
    box(case,(-68,-20.5,4),(-.5,20.5,6),contact=FINE)
    box(case,(.5,-20.5,4),(9.5,20.5,6),contact=FINE)
    for row in range(-2,3):
        y = row*6.5
        for side in (-1,1):
            for end in (-1,1):
                direction = np.array([side*1.7, end*.5])
                normal = direction/np.linalg.norm(direction)
                center = np.array([.25*side,y+.85*end]) + .5*normal
                shape(case,"box",(*center,5),(.5,.90,1.),contact=FINE,
                      euler=numbers((0,0,np.arctan2(normal[1],normal[0]))))
        top = 20.5 if row==2 else y+4.8
        box(case,(-.5,y+1.7,4),(.5,top,6),contact=FINE)
        shape(case,"cylinder",(2.65,y,6.005),(.3,.005),"blue" if row==0 else "slate")
    box(case,(-.5,-20.5,4),(.5,-14.7,6),contact=FINE)
    box(case,(-80.,-20.,7.7),(-3.,20.,9.),finish="clear",contact=FINE)
    for s in (-1,1):
        shape(case,"box",(-41.,s*20.,6.9),(38.,.35,1.2),"clear",contact=FINE)


def specimen(root, single, load):
    center = SLOT if load else SEAT+(0,0,.06 if single else -.02)
    grid = loose(root,"grid",center,Rotation.from_euler("y",90 if load else 0,degrees=True))
    density = 8.96e-6  # kg/mm³ of copper
    mass = density*pi*GRID_T*(GRID_R**2-.52*1.3**2)
    # Integrate the denser rim and the open 200-mesh center separately.
    polar = density*pi*GRID_T*(GRID_R**4-.52*1.3**4)*.5e-6
    radial = polar/2 + mass*GRID_T**2*1e-6/12
    SubElement(grid,"inertial",pos="0 0 0",mass=str(mass),diaginertia=numbers((radial,radial,polar)))
    shape(grid,"cylinder",(0,0,0),(GRID_R,GRID_T/2),name="grid_face",contact=FINE)
    meshes(root,grid,"g200")
    if single:
        return
    for name,ri,ro,rho,z in (("spacer",1.,1.50,8.5e-6,.05),("clip",1.12,1.45,7.9e-6,.17)):
        item = loose(root,name,TRAY[name] if load else SEAT+(0,0,z),Rotation.identity())
        area = pi*(ro**2-ri**2)
        if name=="clip":
            area += 3*.25*.56
            for deg in (0,130,-130):
                az = radians(deg)
                shape(item,"box",(1.5*cos(az),1.5*sin(az),0),(.20,.28,.06),
                      euler=numbers((0,0,az)),name="claw"+str(deg),contact=FINE)
            meshes(root,item,"dt_clip_tilt",(-1.03,0,0))
        else:
            meshes(root,item,"dt_spacer",(0,0,-.05))
        annulus_inertia(item,area*.12*rho,ri,ro,.12)
        ring(item,ri,ro,.056)
        # Flush points give an annulus a stable three-dimensional
        # support manifold without coincident overlapping box faces.
        for i in range(8):
            a=pi*i/4
            shape(item,"sphere",(1.32*cos(a),1.32*sin(a),0),(.06,),contact=FINE)


def tools(root, stand):
    """Passive steel leaves. Heel and needle both have six unsupported DOF.

    A short offset behind the points clears the specimen seats. The 110 mm
    length and 100 by 60 µm points follow high-precision No. 5 dimensions.
    The paired bends have a 6 mm free gap. No actuator, tendon or equality
    connects either tool to the robot or to the specimen.
    """
    key = "prep/tweezers"
    tool = loose(root,"tweezers",PARK["tweezers"],PARKED)
    inertial(tool,2.2,(-2,0,102),(2.1,9,15))
    heel = [(95,-2,2.2,9),(105,-2,2.2,9),(109.5,-2,2,5),(110,-2,1.85,2)]
    blade(root,tool,key+"/heel",heel,"alloy")
    for sign,side in ((-1,"L"),(1,"R")):
        pivot = np.array([-2+sign*.55,0.,95.])
        rest = Rotation.from_euler("y",-sign*OPEN)
        jaw = part(tool,"jaw_"+side,pivot-rest.apply(pivot),rest)
        inertial(jaw,5.4,(-2+sign*2.,0,60),(.9,8.5,78))
        SubElement(jaw,"joint",name=key+"/bend_"+side,type="hinge",axis=f"0 {sign} 0",
                   pos=mm(pivot),range=numbers((-.018,OPEN+.007)),stiffness=str(STIFFNESS),
                   damping=".005",armature="1e-5",solreflimit=".002 1")
        x = -2+sign*2.15
        blade(root,jaw,key+"/spring_"+side,[(69,x,1.,9.),(95,pivot[0],1.,9.)],"alloy")
        shape(jaw,"box",(x,0.,57.),(.5,4.5,12.),contact=HANDLE,name="grip_"+side)
        blade(root,jaw,key+"/surface_"+side,[(45,x,1,9),(69,x,1,9)],"alloy",collide=False)
        for z in np.arange(47.,66.,1.4):
            shape(jaw,"box",(x+sign*.501,0,z),(.002,3.65,.068),"dsteel")
        sections=[(2.40,-2+sign*.13,.14,.32),(12,-2+sign*.44,.34,.78),
                  (26,-2+sign*1.,.60,3.2),(45,x,1.,9.)]
        blade(root,jaw,key+"/neck_"+side,sections,"alloy")
        # Separate collision hulls preserve the offset and the open air
        # between the blades, even when they clamp the 20 µm rim.
        point=(.38,sign*.03,.06,.10)
        blade(root,jaw,key+"/offset_"+side,[point,sections[0]],"alloy",radius=.012)
        shape(jaw,"box",(sign*.034,0,.19),(.026,.05,.19),contact=POINT,name="tip_"+side)
        for i,height in enumerate((.03,.10,.20,.33)):
            for j,across in enumerate((-.022,.022)):
                shape(jaw,"sphere",(sign*.027,across,height),(.027,),contact=POINT,
                      name=f"tip_{side}_{i}_{j}")
        blade(root,jaw,key+"/point_"+side,[(0,sign*.03,.06,.10),point],
              "chrome",radius=.008,collide=False)
    pin = loose(root,"pin",PARK["pin"],PARKED)
    inertial(pin,14.,(0,0,67.),(7.,7.,92.))
    for z0,z1,r,color in [(0,12,.10,"steel"),(12,32,.52,"steel"),
                           (32,36,2.25,"dsteel"),(36,102,3.9,"steel"),(102,110,3.9,"blue")]:
        shape(pin,"cylinder",(0,0,(z0+z1)/2),(r,(z1-z0)/2),color,
              name="pin_point" if z0==0 else None,contact=POINT if z0==0 else HANDLE)
    for z in range(42,73,2):
        shape(pin,"cylinder",(0,0,z),(3.94,.075),"dsteel")
    for name,supports in {"tweezers":((14.,1.545),(101.,4.5)),"pin":((16.,.52),(99.,3.9))}.items():
        x,y,z = PARK[name]
        x -= 2. if name=="tweezers" else 0.
        shape(stand,"box",(x,y+55,3.),(18,55,3),"slate",contact=HANDLE)
        for dy,drop in supports:
            height = z-drop
            shape(stand,"box",(x,y+dy,(6+height)/2),(9.,2.,(height-6)/2),"dsteel",contact=HANDLE)
            for s in (-1,1):
                shape(stand,"box",(x+s*7.6,y+dy,height+2),(1.4,2.,2.),"slate",contact=HANDLE)


def holder_body(root, stand, single, selected):
    key = "st" if single else "dt"
    origin = SEAT if selected else SEAT+(-112.,-85.,0)
    holder = part(stand,"holder" if selected else "spare",origin)
    meshes(root,holder,key+"_holder")
    for x0,x1,r in [(-225,-209,20),(-209,-199,6),(-199,-135,8.2),
                    (-135,-62,5.6),(-62,-44,7.2),(-44,-35 if single else -21,3.6)]:
        shape(holder,"cylinder",((x0+x1)/2,0,0),(r,(x1-x0)/2),
              zaxis="1 0 0",contact=HANDLE)
    # Docked barrels rest in two polymer-lined saddles.
    shape(holder,"box",(-137,0,-52),(63.,36.,6),"slate",contact=HANDLE)
    shape(holder,"box",(-137,0,-43.5),(58.,32.,2.5),"silver",contact=HANDLE)
    for x,r in ((-178.,8.2),(-96.,5.6)):
        shape(holder,"box",(x,0,(-41-r)/2),(7.5,16,(41-r)/2),"slate",contact=HANDLE)
        for s in (-1,1):
            shape(holder,"box",(x,s*(r+2.5),1-r*.5),(7.5,2.5,1+r*.5),
                  "rubber",contact=HANDLE)
            shape(holder,"cylinder",(x,s*24.,-40.25),(2.8,.75),"dsteel")
            shape(holder,"box",(x,s*24.,-39.49),(.3,1.7,.02),"black")
    if not selected:
        shape(holder,"cylinder",(-28,0,0),(9,38),"clear",zaxis="1 0 0",contact=HANDLE)
        if single:
            meshes(root,holder,"st_clamp",PIVOT)
        else:
            meshes(root,holder,"dt_cradle")
    return holder


def st_holder(root, holder):
    # Aligned holes through the seat and clamp, wire channel on the
    # pivot side and retrieval notch on the specimen end.
    arc(holder,1.15,1.79,-2.2,-.27,n=12)
    seat_face(holder,1.15,1.79,-.27,.05,14,346)
    for start,end in ((12,163),(197,348)):
        arc(holder,1.75,2.43,.05,.35,start,end,n=8)
    for s in (-1,1):
        shape(holder,"box",(0,s*3.025,-.925),(2.4,.675,1.275),contact=FINE)
        shape(holder,"box",(-13.8,s*2.10,-.925),(11.4,1.6,1.275),contact=FINE)
        shape(holder,"box",(4.,s*1.335,-.925),(1.65,1.015,1.275),contact=FINE)
        shape(holder,"box",(-29.6,s*2.3,.8),(4.6,1.2,2.),contact=FINE)
    box(holder,(1.76,-2.4,-2.2),(5.68,2.4,-.27),contact=FINE)
    box(holder,(-25.3,-.5,-2.2),(-1.73,.5,.05),contact=FINE)
    box(holder,(-35,-4,-4.25),(-25,4,1.2),contact=FINE)
    lever = part(holder,"clamp",PIVOT)
    SubElement(lever,"joint",name="prep/clamp",axis="0 -1 0",range="-.00065 1.0472",
               frictionloss=".000012",damping=".00006",solreflimit=".0004 1",
               solimplimit=".9999 .9999 .00001")
    SubElement(lever,"inertial",mass=".00040",pos=".008 0 0",diaginertia="2e-9 6e-8 6e-8")
    meshes(root,lever,"st_clamp")
    box(lever,(-.60,-.9,-.7),(5.6,.9,.7),contact=FINE)
    for sign in (-1,1):
        shape(lever,"box",(7.1,0,sign*.575),(1.5,.90,.125),contact=FINE,name=f"socket_{sign}")
        shape(lever,"box",(7.1,sign*.675,0),(1.5,.225,.45),contact=FINE)
    # Match the 32-sided drilled profile in the lever mesh.
    for i in range(32):
        a = (i+.5)*pi/16
        ri = .45*cos(pi/32)
        mid = (ri+.65)/2
        shape(lever,"box",(7.1,mid*cos(a),mid*sin(a)),(1.5,mid-ri,.065),
              euler=numbers((a,0,0)),contact=FINE,name=f"bore_{i}")
    shape(lever,"capsule",(0,0,0),(.169,),contact=FINE,
          fromto=mm((8.,0,-.52,31.78,0,-1.96)))
    shape(lever,"box",(27.3,0,-1.55),(1.30,.90,.23),contact=FINE)
    for i in range(12):
        a,b = (2*pi*i/12,2*pi*(i+1)/12)
        line = [33.2+1.40*cos(a),1.40*sin(a),-1.96,33.2+1.40*cos(b),1.40*sin(b),-1.96]
        shape(lever,"capsule",(0,0,0),(.17,),name=f"retainer_{i}",contact=FINE,fromto=mm(line))
    # Compressed spring crosses dead center as the lever rises. Both ends
    # of its travel are stable; only a real applied torque can open it.
    for body,name,point in [(holder,"base",PIVOT+(2.55,0,1.58)),(lever,"lever",(5,0,0))]:
        SubElement(body,"site",name="prep/"+name,pos=mm(point),size=".00005",rgba="0 0 0 0")
    spring=SubElement(root.find("tendon"),"spatial",name="prep/over_center",
                      springlength=".0046",stiffness="39",width=".00004",rgba="0 0 0 0")
    SubElement(spring,"site",site="prep/base")
    SubElement(spring,"site",site="prep/lever")


def dt_holder(root, holder):
    for side in (-1,1):
        shape(holder,"box",(-9.,side*3.,0),(12.,.5,.9),contact=FINE)
    shape(holder,"box",(3.6,0,0),(.6,3.3,.9),contact=FINE)
    shape(holder,"box",(-12,0,0),(9,.55,.3),contact=FINE)
    # The beta tilt axis is locked at zero in the preparation stand.
    meshes(root,holder,"dt_cradle")
    arc(holder,1.1,2.19,-.9,-.30,n=12)
    seat_face(holder,1.1,2.19,-.30,-.03,66,394)
    for start,end in [(14,37),(63,104),(144,216),(256,336)]:
        arc(holder,1.62,2.17,-.03,.60,start,end,n=max(2,round((end-start)/18)))
    for start,end in [(104,144),(216,256)]:
        arc(holder,1.80,2.16,-.03,.60,start,end,n=3)
        arc(holder,1.62,1.84,.36,.60,start,end,n=3)
    # A small retractable wedge catches the leading claw. Its inclined
    # face retracts when the claw is pressed down. A pin can release it
    # through the side opening. Contact with both rear lips and this
    # ledge retains the clip, with no switchable weld or positioning rule.
    latch=part(holder,"latch",(0,0,0))
    SubElement(latch,"joint",name="prep/latch",type="slide",axis="1 0 0",range="0 .00025",
               stiffness="250",damping=".06",solreflimit=".0002 1",solimplimit=".9999 .9999 .000005")
    inertial(latch,.004,(1.78,-.14,.34),(.4,.87,.28))
    shape(latch,"box",(1.715,-.14,.26),(.15,.44,.02),"steel",contact=FINE,name="lip")
    shape(latch,"box",(1.715,-.14,.41),(.195,.44,.024),"steel",contact=FINE,
          name="ramp",euler="0 -.785398163 0")
    shape(latch,"box",(1.87,-.14,.38),(.03,.44,.14),"steel",contact=FINE)
    # Spring leaf below the leading claw raises it after release.
    ejector=part(holder,"ejector",(1.62,0,0))
    SubElement(ejector,"joint",name="prep/ejector",type="slide",axis="0 0 1",
               range="0 .00024",stiffness="1",springref=".00024",damping=".001",
               solreflimit=".0002 1",solimplimit=".9999 .9999 .000005")
    inertial(ejector,.002,(0,0,.08),(.07,.35,.06))
    shape(ejector,"box",(0,0,.08),(.035,.175,.03),"brass",contact=FINE)
    for key in ("ejector","latch"):
        SubElement(root.find("contact"),"exclude",body1="prep/holder",body2="prep/"+key)
    SubElement(root.find("contact"),"exclude",body1="prep/latch",body2="prep/ejector")


def wells(stand):
    # Anodized block with separate shallow ceramic cups. The clip and
    # spacer can each be picked vertically across an annular band.
    shape(stand,"box",(4.,-43.,4.),(7.2,12.,4.),"slate",contact=FINE)
    for name,point in TRAY.items():
        cup = part(stand,name+"_well",point-(0,0,.06))
        shape(cup,"cylinder",(0,0,-1),(4.,1.),"ceramic",name=name+"_floor",contact=FINE)
        arc(cup,3.6,4.,0,.32,n=20,finish="silver")
        shape(cup,"cylinder",(5,0,-2.0),(.4,.04),"gold" if name=="spacer" else "silver")


def prep(root, task):
    prepare(root)
    stand = SubElement(root.find("worldbody"),"body",name="prep/base",pos=numbers(ORIGIN),quat=quat(TURN))
    single = ".st_" in task
    load = task.endswith("_load")
    grid_box(root,stand)
    holder = holder_body(root,stand,single,True)
    holder_body(root,stand,not single,False)
    if single:
        st_holder(root,holder)
    else:
        wells(stand)
        dt_holder(root,holder)
    specimen(root,single,load)
    tools(root,stand)
