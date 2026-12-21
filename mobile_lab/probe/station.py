"""Mechanics of the manual DC probe station. Lengths are in metres."""
from math import atan2, cos, hypot, pi, sin, tau
from xml.etree.ElementTree import SubElement

import numpy as np

from furnished_lab.benches.hardware import palette
from furnished_lab.benches.probe import AXIS_X
from furnished_lab.workstations import add_body
from mobile_lab.handling.tools import tweezers
from mobile_lab.native import numbers
from rooms import optical_equipment as gear
from rooms.optical_trim import flutes, scale
from rooms.props import FRONT
from rooms.scene import Room, rotation


DECK = np.array((0., .270, .900))
SURFACE = DECK + (0, 0, .158)
CASE = np.array((-.555, .176, .902))
CHIP_SIZE = .010
THICKNESS = .000525
PAD_OFFSET = .00085
PAD_WIDTH = .00036
BAR_WIDTH = .00010
APERTURE = .0008
TIP_RADIUS = 10e-6
SHAFT_RADIUS = .000254
FREE_LENGTH = .032
NEEDLE_STIFFNESS = 3 * 400e9 * (pi * SHAFT_RADIUS**4 / 4) / FREE_LENGTH**3
NUMBERS = range(1, 5)
RANGES = {
    "chuck/x": (-.038, .038), "chuck/y": (-.095, .034),
    "chuck/z": (-.003, .003), "scope/focus": (-.006, .006),
}
# Each value is linear or angular travel per radian of the linked dial.
# A 100 TPI feed on the 16 mm arm lever sets its coarse lift angle.
GEARING = {
    "chuck/x": .015, "chuck/y": .015, "chuck/z": .001 / tau,
    "scope/focus": .002 / tau,
}
for i in NUMBERS:
    for axis in ("x", "y", "z", "tilt"):
        key = f"probe/{i}/{axis}"
        RANGES[key] = (-.030, .105) if axis == "tilt" else (-.006, .006)
        GEARING[key] = .000254 / tau / (.016 if axis == "tilt" else 1)


def moving(room, name, parent, pos, mass, axis, *, kind="slide", limits=None,
           damping=.05, friction=0., **options):
    joint = dict(type=kind, axis=numbers(axis), range=numbers(limits or RANGES[name]),
                 damping=str(damping), frictionloss=str(friction), solreffriction=".002 1",
                 solimpfriction=".99999 .99999 .00001", solreflimit=".003 1",
                 solimplimit=".9999 .9999 .00004", **options)
    return room.body(name, pos, mass=mass, parent=parent.name, joint=joint)


def knob(room, parent, key, pos, normal, radius, length, legend,
         *, limits=None, drag=.002, finish="brass"):
    """A joint on the centre line of the fluted thimble, positive CCW."""
    hinge = key
    if key in GEARING:
        limits = tuple(p / GEARING[key] for p in RANGES[key])
        hinge = key + "_dial"
    axis = rotation(normal)[:, 2]
    dial = moving(room, hinge, parent, pos, .013, axis, kind="hinge",
                  limits=limits, damping=drag * .09, friction=drag)
    dial.cyl((0,0,0),radius,length,None,rot=normal)
    flutes(dial,(0,0,0),radius,length,finish,normal,teeth=40)
    face = axis * (length/2)
    dial.cyl(face, radius*.86, .0005, finish, .0002, normal, False, n=64)
    ink = "carbon" if finish == "brass" else "label"
    scale(dial, face + axis*.00026, radius*.80, 0, tau, 50, ink, normal)
    dial.text(legend,face + axis*.00028,radius*min(.56, 1.85/len(legend)),
              ink,normal,font="bold")
    dial.box(face + rotation(normal) @ (0,radius*.56,.00029),
             (radius*.059,radius*.27,.00005),ink,rot=normal,collide=False)
    return dial


def platform(room):
    base = room.body("probe/base",DECK)
    base.box((0,.018,.041),(.642,.446,.033),"black_al",.005)
    for s in (-1,1):
        for t in (-1,1):
            base.cyl((s*.260,.018+t*.166,.01225),.035,.0245,"rubber",.002)
        base.box((s*.221,.018,.100),(.176,.430,.085),"oxide",.004)
        base.box((s*.221,.018,.14675),(.176,.430,.0085),"post_chrome",.001)
        for x in (.150,.293):
            for y in (-.181,.021,.216):
                gear.head(base,(s*x,y,.151),.0038)
        for y in (-.156,.012,.170):
            gear.head(base,(s*.310,y,.105),.0036,(0,s*pi/2,0))
    base.box((0,.266,.367),(.664,.014,.620),"anodized",.004)
    for side in (-1,1):
        base.box((side*.315,.246,.155),(.024,.049,.220),"black_al",.002)
        for z in (.094,.169,.227):
            gear.head(base,(side*.316,.221,z),.0039,FRONT)
    base.text("EVERBEING",(-.220,-.2051,.043),.0084,"ivory",FRONT,font="bold")
    base.text("MANUAL PROBER",(.221,-.2051,.043),.005,"ivory",FRONT)
    return base


def chuck(room, base):
    # The two rack-driven stages can be backdriven when the brake is open.
    y = moving(room,"chuck/y",base,(0,0,.075),.32,(0,1,0),friction=.0008)
    x = moving(room,"chuck/x",y,(0,0,.027),.27,(1,0,0),friction=.0008)
    z = moving(room,"chuck/z",x,(0,0,.056),1.12,(0,0,1))
    for side in (-1,1):
        base.rod((side*.069,-.18,.061),(side*.069,.103,.061),.004,"chrome",False)
        y.rod((-.109,side*.053,.014),(.109,side*.053,.014),.004,"chrome",False)
        for v in (-1,1):
            gear.head(y,(side*.107,.064*v,.0115),.0037)
            gear.head(x,(side*.071,.042*v,.0115),.0032)
    y.box((0,0,0),(.226,.144,.023),"anodized",.002)
    x.box((0,0,0),(.158,.122,.023),"black_al",.0018)
    z.cyl((0,0,-.031),.052,.025,"oxide",.001)
    # Box/box support gives four contacts beneath a small, flat die.
    z.cyl((0,0,-.00959),.087,.01882,None)
    z.box((0,0,-.00010),(.120,.120,.0002),None)
    profile = [(0,-.019),(.0858,-.019),(.087,-.0178),(.087,-.0009),(.0861,0)]
    for radius in (.058,.037,.019):
        profile += [(radius+.0003,0),(radius+.0003,-.0013),
                    (radius-.0003,-.0013),(radius-.0003,0)]
    profile += [(APERTURE+.00008,0),(APERTURE,-.00008),(APERTURE,-.006),(0,-.006)]
    z.lathe((0,0,0),profile,"aluminum",n=192)
    for i, axis in enumerate("xyz"):
        p = ((i-1)*.055,-.234,.074)
        base.cyl((p[0],-.218,p[2]),.0113,.020,"steel",.001,FRONT,False)
        knob(room,base,"chuck/"+axis,p,FRONT,.018,.022,axis.upper(),
             drag=.0028 if axis=="z" else 0.,finish="charcoal")
    base.box((0,-.202,.080),(.302,.032,.078),"black_al",.002)
    for s in (-1,1):
        gear.head(base,(s*.142,-.2182,.054),.0033,FRONT)
    base.text("CHUCK   TRAVEL",(0,-.2181,.108),.0053,"label",FRONT,font="bold")
    knob(room,base,"chuck/lock",(-.110,-.231,.074),FRONT,.018,.025,"LOCK",
         limits=(0,pi/2))
    base.text("XY   BRAKE",(-.11,-.2181,.108),.005,"label",FRONT,font="bold")
    button = moving(room,"chuck/vacuum",base,(.110,-.226,.074),.010,(0,1,0),
                    limits=(0,.004),damping=1.8,stiffness="430")
    button.cyl((0,0,0),.012,.010,"blue",.001,FRONT)
    base.cyl((.110,-.218,.074),.014,.010,"post_chrome",.0009,FRONT,False)
    base.text("DIE   VAC",(.110,-.2181,.108),.005,"label",FRONT,font="bold")
    button.text("VAC",(0,-.0051,0),.0046,"label",FRONT,font="bold")


def tip_home(index):
    """A near-contact setup with each point initially clear of the die."""
    return SURFACE + ((-1 if index<=2 else 1)*.00116,
                      (-1 if index%2 else 1)*.00068, THICKNESS+.0010)


def positioner(room, base, index):
    side = -1 if index<=2 else 1
    row = -1 if index%2 else 1
    prefix = f"probe/{index}/"
    start = np.array((side*.216,row*.093,.151))
    foot = room.body(prefix+"magnet",start,parent=base.name)
    foot.box((0,0,.006),(.087,.090,.012),"black_al",.001)
    foot.text("www.probestation.tw",(0,-.0451,.006),.0035,"label",FRONT)
    a = moving(room,prefix+"x",foot,(0,0,.023),.190,(1,0,0))
    b = moving(room,prefix+"y",a,(0,0,.021),.190,(0,1,0))
    terminal = np.array((-side*.042,0,.103))
    z = moving(room,prefix+"z",b,terminal-(0,0,.044),.216,(0,0,1))
    for part, axis in ((a,"x"),(b,"y")):
        part.box((0,0,0),(.081,.073,.019),"black_al",.0012)
        for s in (-1,1):
            u = np.array([[-.034,s*.036,-.005],[.034,s*.036,-.005]])
            if axis=="y":
                u = u[:,[1,0,2]]
            part.rod(*u,.0021,"post_chrome",False)
            gear.head(part,(s*.033,-.0366,.002),.0024,FRONT)
    b.box((.008*side,0,.025),(.057,.060,.032),"anodized",.002)
    for s in (-1,1):
        b.rod((-.021*side,s*.018,.015),(-.021*side,s*.018,.041),.003,"post_chrome",False)
    b.box((.018*side,0,.0411),(.026,.038,.00042),"brass",.00018,collide=False)
    for label,p,size in (("EVERBEING",.011,.00275),("EB-005",.0065,.00245),
                         (str(index),-.006,.012)):
        b.text(label,(.018*side,p,.04136),size,"black",font="bold")
    z.box((.008*side,0,-.029),(.021,.056,.025),"black_al",.0016)
    z.box((0,0,-.012),(.028,.028,.010),"oxide",.001)
    z.cyl((0,0,-.004),.006,.008,"silver",.0004,n=6)
    outward = (0, side*pi/2,0)
    for axis, holder, pos in (
        ("x",foot,(side*.069,-.017,.022)),
        ("y",a,(side*.069,.017,.021)),
        ("z",b,(-side*.010,0,.058)),
    ):
        normal = 0 if axis=="z" else outward
        delta = rotation(normal)[:,2]
        holder.cyl(pos-.016*delta,.0043,.024,"silver",.0004,normal,False)
        holder.cyl(pos-.007*delta,.0059,.005,"brass",.0005,normal,False,n=6)
        knob(room,holder,prefix+axis,pos,normal,.011,.011,axis.upper())
    pivot = np.array((-side*.025,-row*.012,-.034))
    vector = tip_home(index) - (DECK + start + terminal + pivot)
    direct = vector / np.linalg.norm(vector)
    up = np.array((direct[1],-direct[0],0))
    up /= np.linalg.norm(up)
    z.rod((0,0,-.032),pivot,.009,"oxide")
    z.rod(pivot-up*.014,pivot+up*.014,.007,"silver",False)
    arm = moving(room,prefix+"tilt",z,pivot,.048,up,kind="hinge",damping=.001)
    knob(room,z,prefix+"tilt",pivot+direct*.016+(0,0,.018),
         0,.009,.009,"UP")
    arm.cyl(direct*.016+(0,0,.008),.0026,.018,"silver",collide=False)
    arm.rod((0,0,0),direct*.070,.0063,"black_al")
    for k in (.031,.067):
        arm.rod(direct*(k-.004),direct*(k+.004),.0074,"post_chrome",False)
    collet = vector - direct*FREE_LENGTH
    arm.rod(direct*.070,collet,.00235,"brass")
    arm.rod(collet-.006*direct,collet,.00305,"ivory",False)
    # A flexural pivot one third along the shank reproduces the small-load
    # deflection and end slope of a round cantilever loaded at its free end.
    length = FREE_LENGTH * 2/3
    shoulder = vector - direct*length
    arm.rod(collet,shoulder,SHAFT_RADIUS,"steel")
    spring = NEEDLE_STIFFNESS * length**2
    needle = moving(room,prefix+"needle",arm,shoulder,.000081,up,kind="hinge",
                    limits=(-.14,.14),damping=.00002,stiffness=str(spring),
                    armature="8e-8")
    needle.rod((0,0,0),direct*(length-.0025),SHAFT_RADIUS,"steel",n=40)
    cone = (0,atan2(hypot(*direct[:2]),direct[2]),atan2(direct[1],direct[0]))
    needle.lathe((0,0,0),[(SHAFT_RADIUS,length-.0025),(TIP_RADIUS,length)],
                 "post_chrome",cone,n=40)
    return needle.name, np.cross(direct,up), direct*length


def sample(room, root):
    mat = room.body("probe/mat",CASE-(0,0,.001))
    mat.box((.032,0,0),(.298,.248,.002),"esdblue",.0004)
    case = room.body("probe/case",CASE,mass=.064)
    case.box((0,0,.003),(.076,.068,.006),"charcoal",.0015)
    for side in (-1,1):
        case.box((side*.036,0,.011),(.004,.068,.012),"plastic",.0009)
        case.box((0,side*.032,.011),(.068,.004,.012),"plastic",.0009)
    case.box((0,0,.007),(.068,.060,.002),"rubber",.0004)
    case.box((0,0,.011),(.006,.018,.006),"ivory",.00045)
    case.text("NiCr    100 nm",(0,-.0341,.011),.0033,"label",FRONT,font="bold")
    lid = moving(room,"probe/lid",case,(0,.034,.0171),.022,(-1,0,0),
                 kind="hinge",limits=(0,2.04),friction=.004,damping=.001)
    lid.cyl((0,0,0),.0032,.066,"steel",.00038,AXIS_X,False)
    lid.box((0,-.034,.002),(.076,.068,.004),"plastic",.0013)
    lid.box((0,-.070,.002),(.029,.008,.004),"black_al",.0008)
    lid.box((0,-.035,.0041),(.057,.035,.00018),"paper",.00007,collide=False)
    for label,y,size in (("NiCr / SiO₂",-.026,.0054),("L 1.340 mm  ·  W 100 µm",-.035,.0029),
                         ("100 nm       A — B",-.042,.0033)):
        lid.text(label,(0,y,.00423),size,"black",font="bold")
    chip = room.body("probe/chip",CASE+(0,0,.014+THICKNESS/2),
                     mass=2330*CHIP_SIZE**2*THICKNESS,friction=.16)
    room.material("thermal_oxide","483671",.58,.17)
    room.material("pad_gold","ebc56f",.89,.26)
    room.material("resistor","959fa4",.73,.36)
    chip.box((0,0,0),(CHIP_SIZE,CHIP_SIZE,THICKNESS),"thermal_oxide",.000009)
    for side,label in ((-1,"A"),(1,"B")):
        x = side * PAD_OFFSET
        chip.box((x,0,THICKNESS/2+1.5e-7),(PAD_WIDTH,PAD_WIDTH,3e-7),
                 "pad_gold",collide=False)
        chip.text(label,(x,-.00031,THICKNESS/2+5e-7),.00012,"pad_gold",font="bold")
    chip.box((0,0,THICKNESS/2+5e-8),(2*PAD_OFFSET,BAR_WIDTH,1e-7),
             "resistor",collide=False)
    for sx in (-1,1):
        for sy in (-1,1):
            for w,h in ((.000095,.000009),(.000009,.000095)):
                chip.box((sx*.00123,sy*.00055,THICKNESS/2+1.5e-7),
                         (w,h,3e-7),"pad_gold",collide=False)
    for y in (.146,.209):
        pos = (-.422-CASE[0],y-CASE[1])
        mat.box((*pos,.031),(.020,.009,.060),"oxide",.001)
        mat.box((*pos,.062),(.024,.010,.002),"ivory",.00035)
    tweezers(root,"probe/pick","soft",(-.422,.258,.969),
             (.70710678,.70710678,0,0),span=CHIP_SIZE)


def install(root):
    from . import microscope

    # The vacuum preload is ~100 times the die weight. Resolve its nearly
    # balanced reaction and mN point contacts alongside N-scale cable loads.
    root.find("option").set("tolerance","1e-14")
    room = Room("wafer")
    palette(room)
    base = platform(room)
    chuck(room, base)
    needles = [positioner(room,base,index) for index in NUMBERS]
    sample(room, root)
    microscope.build(room, base)
    nodes = {}
    for part in room.bodies.values():
        node = add_body(root,part,room.materials,parent=nodes.get(part.parent))
        node.set("name",part.name)
        for joint in node.findall("joint") + node.findall("freejoint"):
            joint.set("name",part.name)
        nodes[part.name] = node
    for name in ("chuck/z","scope/focus"):
        nodes[name].set("gravcomp","1")
    # The focus carriage runs on the two vertical columns. Scale the
    # constraint residuals in radians so the screw feeds stay stiff.
    SubElement(root.find("contact"),"exclude",body1="probe/base",body2="scope/focus")
    for name, gain in GEARING.items():
        SubElement(root.find("equality"),"joint",name=name+"/link",joint1=name+"_dial",
                   joint2=name,polycoef=numbers((0,1/gain,0,0,0)),
                   solref=".002 1",solimp=".99999 .99999 .00002")
    for name,axis,tip in needles:
        node = nodes[name]
        prefix = name.removesuffix("needle")
        cross = dict(node.find("joint").attrib,axis=numbers(axis),name=prefix+"lateral")
        SubElement(node,"joint",**cross)
        SubElement(node,"geom",name=prefix+"point",type="sphere",pos=numbers(tip),
                   size=str(TIP_RADIUS),mass="0",rgba=".71 .72 .76 1",priority="4",
                   friction=".46 .00002 .000001",solref=".002 1",
                   solimp=".99999 .99999 .000006")
    chip = nodes["probe/chip"].find("geom")
    chip.attrib.update(name="probe/silicon",priority="1",solref=".002 1",
                       solimp=".99999 .99999 .00001")
    for key,x in (("A",-PAD_OFFSET),("B",PAD_OFFSET)):
        SubElement(nodes["probe/chip"],"site",name="probe/"+key,group="5",
                   pos=numbers((x,0,THICKNESS/2)),size=".00001",rgba="0 0 0 0")
    SubElement(nodes["scope/focus"],"camera",name="scope/sensor",pos="0 0 .235",
               mode="fixed",projection="orthographic",fovy=str(microscope.FIELD))
    for name,joint,gear_ratio in (("probe/pressure","probe/chip","0 0 -1 0 0 0"),
                                  ("chuck/pressure","chuck/z","1")):
        SubElement(root.find("actuator"),"motor",name=name,joint=joint,gear=gear_ratio,
                   ctrlrange="0 .15")
    for color,rgba in (("ready",".21 .85 .49 1"),("lamp","1 .93 .76 1")):
        SubElement(root.find("asset"),"material",name="probe/"+color,rgba=rgba,emission="1")
    for bit,x in enumerate((-.135,.135)):
        SubElement(nodes["probe/base"],"geom",name=f"indicator/19/{bit}",type="sphere",
                   group="2",mass="0",contype="0",conaffinity="0",material="probe/ready",
                   size=".002",pos=numbers((x,-.218,.108)))
    for bit in range(20):
        angle = tau*bit/20
        SubElement(nodes["scope/focus"],"geom",name=f"indicator/20/{bit}",type="cylinder",
                   group="2",mass="0",contype="0",conaffinity="0",material="probe/lamp",
                   size=".006 .0004",pos=numbers((.042*cos(angle),.042*sin(angle),.231)))
    return nodes
