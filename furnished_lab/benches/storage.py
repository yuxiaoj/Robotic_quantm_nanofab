"""A tool chest, parts drawers and portable electrical test equipment."""
from math import cos, pi, sin

import numpy as np

from mobile_lab.process_demo import shot
from rooms import fabrication_props as props
from rooms import fabrication_stock, optical_equipment as equipment
from rooms.cleanroom_equipment import castor
from rooms.optical_trim import flutes, inventory, rounded
from rooms.props import FRONT
from rooms.scene import rotation


def tool_chest(r, color):
    """Parked on the wheel locks. All five drawers have usable interiors."""
    b = r.body("tool_chest", (1.784, .607, 0), -.078)
    for x in (-.375,.375):
        for y in (-.291,.291):
            castor(b, x, y, .057)
            b.box((x,y,.133),(.078,.081,.009),"steel",.002)
    for z,h in ((.155,.037),(.851,.054)):
        b.box((0,0,z),(.894,.730,h),color,.006)
    b.box((0,.350,.498),(.89,.030,.652),color,.003)
    b.box((0,0,.882),(.901,.734,.015),"oxide",.005)
    b.box((0,0,.895),(.889,.718,.010),"rubber",.004)
    for s in (-1,1):
        b.box((s*.43,0,.498),(.034,.727,.650),color,.004)
        b.box((s*.431,-.365,.49),(.020,.009,.633),"oxide",.003)
        for z in (.23,.73):
            equipment.head(b,(s*.43,-.370,z),.004,FRONT)
    b.cyl((0,-.368,.849),.0099,.009,"chrome",.0007,FRONT,False)
    b.box((0,-.3726,.849),(.002,.0006,.0086),"carbon",.00015,collide=False)
    inventory(b,(-.271,-.36511,.847),"ST  219",.079,rot=FRONT)

    low = .173
    for j, (h,label) in enumerate(zip((.221,.134,.124,.091,.078),
                                      ("SPARES","CABLES","FASTENERS","BITS","HAND TOOLS"))):
        ext = .162 if j == 4 else 0.
        d = r.body("tool_drawer_" + str(j+1), (0,-ext,low), mass=2.8, parent=b.name,
                   joint=dict(type="slide",axis=(0,-1,0),range=(-ext,.536-ext),
                              damping=19.,frictionloss=5.5))
        d.box((0,-.012,.010),(.798,.686,.013),"charcoal",.003)
        d.box((0,-.014,.019),(.778,.654,.005),"fb_foam",.001)
        d.box((0,.321,h*.48),(.795,.016,h-.020),color,.002)
        for x in (-.396,.396):
            d.box((x,-.012,h*.48),(.010,.682,h-.020),color,.002)
            d.box((x*1.019,0,.041),(.006,.602,.038),"steel",.0015,collide=False)
        d.box((0,-.357,h/2),(.814,.022,h-.005),color,.003)
        d.box((0,-.385,h-.012),(.805,.039,.010),"aluminum",.002)
        d.box((0,-.404,h-.015),(.804,.007,.015),"silver",.002)
        d.box((-.284,-.3684,h*.39),(.109,.00063,.0188),"ivory",.0003,collide=False)
        d.text(label,(-.284,-.3688,h*.39),.0083,"carbon",FRONT,font="mono")
        low += h
    def at(x, y):
        return b.point(d.point((x,y,.02154)))
    props.hardware_box(r,"bits",at(-.232,-.280),b.rot[2]-.086)
    props.driver(r,"flat_blade",at(-.027,-.264),b.rot[2]+.218,"red")
    props.driver(r,"precision_driver",at(.018,-.308),b.rot[2]+.071,"fb_cobalt")
    props.hex_key(r,"drawer_key",at(.156,-.268),b.rot[2]+.228,.102)
    props.tape_roll(r,"ptfe_tape",at(.288,-.283))
    return b


def parts_bank(r, base, angle):
    """Pull-out bins. Their flat bottoms also support loose components."""
    b = r.body("parts_bank", base, angle, mass=1.85)
    for x in (-.205,.205):
        b.box((x,0,.161),(.012,.192,.310),"plastic",.004)
    for z in (.006,.312):
        b.box((0,0,z),(.422,.192,.012),"plastic",.003)
    b.box((0,.093,.156),(.411,.006,.304),"oxide",.001)
    for i in (-1,1):
        b.box((i*.066,0,.155),(.004,.189,.301),"charcoal",.001)
    groups = (("BNC T","50 Ω","SMA"),("LEMO","SMA / BNC","BNC F–F"),
              ("4-40","8-32","1/4-20"),("O-RINGS","SM1","M4"))
    front = r.material("parts_bin","d3e6e6",rough=.24,transmission=.87)
    for j,row in enumerate(groups):
        height = .016+.073*j
        if j:
            b.box((0,0,height-.004),(.395,.184,.006),"charcoal",.001)
        for i,label in enumerate(row):
            ext = .048 if i==1 and j==2 else 0.
            d = r.body("parts_bin_" + str(1+i+3*j), ((i-1)*.132,-ext,height),
                    mass=.077, parent=b.name,
                    joint=dict(type="slide",axis=(0,-1,0),range=(-ext,.138-ext),
                               damping=.91,frictionloss=.65))
            d.box((0,-.006,.0014),(.124,.177,.0028),front,.0008)
            d.box((0,-.095,.0325),(.125,.003,.065),front,.001)
            d.box((0,.083,.030),(.125,.003,.058),front,.001)
            for s in (-1,1):
                d.box((s*.061,-.005,.030),(.0025,.177,.058),front,.001)
            d.box((0,-.104,.061),(.093,.019,.006),front,.0012)
            d.box((0,-.111,.058),(.093,.006,.008),front,.0012)
            ink = "fb_navy" if (i+j)%4 else "carbon"
            d.box((.001,-.09668,.031),(.071,.00025,.0155),"paper",collide=False)
            d.text(label,(.001,-.09685,.031),.0065,ink,FRONT,font="mono")
    return b


def adapters(r, chest):
    """Two loose BNC adapters in front of the parts bank."""
    tee = r.body("bnc_tee",chest.point((.144,.019,.90004)),.15,mass=.023)
    load = r.body("termination",chest.point((.200,.010,.90004)),1.09,mass=.015)
    z = .0078
    tee.box((0,0,z),(.017,.013,.0156),"steel",.0012)
    for side in (-1,1):
        axis = (0,side*pi/2,0)
        tee.cyl((side*.0145,0,z),.0051,.014,None,rot=axis)
        props.ring(tee,(side*.0145,0,z),.00495,.0038,.014,"chrome",axis,24)
        tee.cyl((side*.015,0,z),.0032,.0077,"ivory",.0001,axis,False,n=24)
        tee.cyl((side*.019,0,z),.0011,.00065,"brass",.0001,axis,False,n=12)
        tee.cyl((side*.017,0,z),.00095,.0117,"steel",collide=False,n=12)
    load.box((0,0,z),(.0154,.0197,.0156),None)
    load.cyl((0,0,z),.0077,.019,"anodized",.0013,FRONT,False,n=48)
    load.text("50 Ω",(0,0,2*z),.00254,"label",rot=pi/2,font="bold")
    for b in (tee,load):
        b.cyl((0,-.013,z),.0078,.014,None,rot=FRONT)
        props.ring(b,(0,-.013,z),.00705,.0051,.014,"silver",FRONT,32)
        flutes(b,(0,-.011,z),.0078,.006,"post_chrome",FRONT,teeth=28)
        b.cyl((0,-.015,z),.0038,.002,"ivory",rot=FRONT,collide=False)
        b.cyl((0,-.018,z),.00069,.0043,"brass",.00023,FRONT,False,n=12)
    # A removable screw organizer fits the open drawer. Its foam insert
    # holds fasteners captive, as on a stored driver-bit strip.
    bank = r.bodies["parts_bank"]
    drawer = r.bodies["parts_bin_8"]
    origin = bank.point(drawer.point((0,-.008,.00289)))
    insert = r.body("fastener_strip",origin,bank.rot[2],mass=.081)
    insert.box((0,0,.010),(.098,.153,.020),"fb_foam",.002)
    for x in (-.032,-.011,.011,.032):
        for y in (-.065,-.044,-.023,0,.021,.045,.065):
            if y==-.065 and x>0:
                insert.cyl((x,y,.02006),.0027,.00016,"black",collide=False,n=16)
            else:
                equipment.head(insert,(x,y,.02142),.0039)


def multimeter(r, chest):
    """Fold-out stand and two separate probes on flexible test leads."""
    base = chest.point((-.269,-.043,.9001))
    m = r.body("multimeter", base, chest.rot[2]-.136, mass=.512)
    tilt = (1.04,0,0)
    orient = rotation(tilt)
    origin = np.array((0,0,.092))
    def face(x,y,z):
        return origin+orient@(x,y,z)
    m.box((0,0,.006),(.073,.129,.012),None)
    m.box(origin,(.091,.186,.041),None,rot=tilt)
    m.box((0,.052,.052),(.063,.008,.104),"rubber",.003,rot=(.19,0,0))
    rounded(m,origin,(.094,.189,.042),.015,"yellow",tilt,.004)
    rounded(m,face(0,0,.021),(.085,.174,.007),.010,"charcoal",tilt,.002)
    lcd = r.material("hand_lcd","97aaa0",rough=.146)
    rounded(m,face(0,.050,.0248),(.075,.046,.002),.003,"plastic",tilt)
    m.box(face(0,.050,.026),(.067,.035,.0004),lcd,rot=tilt,collide=False)
    m.text("OL",face(.012,.050,.0263),.020,"carbon",tilt,font="mono")
    m.text("AUTO",face(-.023,.062,.0263),.003,"carbon",tilt)
    m.text("kΩ",face(.027,.062,.0263),.0035,"carbon",tilt,font="bold")
    m.text("87V      TRUE RMS MULTIMETER",face(0,.080,.0246),.00365,"label",tilt,font="bold")
    for i,label in enumerate(("HOLD","MIN","REL","Hz")):
        x = (i-1.5)*.0182
        key = ("fb_cobalt","panel","panel","yellow")[i]
        rounded(m,face(x,.017,.026),(.014,.008,.0038),.003,key,tilt,.00065)
        m.text(label,face(x,.017,.028),.0026,"carbon",tilt)
    y0 = -.021
    m.cyl(face(0,y0,.0265),.025,.007,"rubber",.001,tilt,False,n=56)
    flutes(m,face(0,y0,.029),.021,.005,"plastic",tilt,teeth=48)
    rounded(m,face(0,y0,.034),(.010,.036,.007),.004,"oxide",tilt,.0016)
    m.cyl(face(0,y0+.014,.0377),.0017,.00036,"white",rot=tilt,collide=False)
    for j,mark in enumerate(("OFF","V","mV","Ω","Hz","mA","μA")):
        t = (j-3)*.624
        m.text(mark,face(.031*sin(t),y0+.028*cos(t),.02465),.0036,"label",tilt,font="bold")
    for i,label in enumerate(("A","mA","COM","V Ω")):
        mat = "rubber" if i==2 else "red"
        x = (i-1.5)*.0205
        m.text(label,face(x,-.058,.02462),.0038,"label",tilt,font="bold")
        m.cyl(face(x,-.070,.025),.0077,.002,mat,.0006,tilt,False)
        m.cyl(face(x,-.070,.0261),.0045,.0009,"black",.0002,tilt,False)
        if i<2:
            continue
        wire = "test_lead_"+str(i)
        boot = face(x,-.070,.062)
        plug = r.body(wire+"_start_plug", boot, tilt, parent=m.name,
                      mass=.007, terminal=(wire,"start"))
        plug.cyl((0,0,-.023),.006,.028,mat,.0014)
        plug.cyl((0,0,-.006),.0038,.012,mat,.001)
        plug.cyl((0,0,-.043),.00198,.019,"silver",.00045)
        a = m.point(boot)
        side = i-2
        p = r.body(label.split()[0]+"_test_probe",
                   chest.point((-.029-.072*side,-.062+.019*side,.90004)),
                   chest.rot[2]+.018+side*.22, mass=.025)
        p.box((0,0,.0085),(.013,.123,.017),None)
        p.cyl((0,.001,.0085),.0054,.116,mat,.0011,FRONT,False)
        p.cyl((0,-.014,.0085),.0066,.072,"rubber",.0012,FRONT,False)
        for y in (.026,-.047):
            p.cyl((0,y,.0085),.0085,.003,mat,.00066,FRONT,False)
        p.cyl((0,.068,.0085),.00156,.021,"steel",.0004,FRONT)
        p.cyl((0,-.065,.0085),.00391,.021,mat,.00081,FRONT,False)
        via = [(-.281+.045*side,-.212,.912),
               (-.257+.051*side,-.280+.042*side,.903),
               (-.191+.030*side,-.307+.055*side,.903),
               (-.116,-.299+.057*side,.903),
               (-.033-.036*side,-.242+.044*side,.903)]
        points = [a, m.point(boot+.010*orient[:,2]), *[chest.point(pt) for pt in via],
                  p.point((0,-.095,.0085)),p.point((0,-.075,.0085))]
        r.cable(wire,points,.00205,mat,start=m.name,end=p.name,
                lock_start=True,lock_end=True)


def storage(r, optics):
    chest = tool_chest(r, "case_red" if optics else "case_blue")
    def at(x, y):
        return chest.point((x,y,.90004))
    yaw = chest.rot[2]
    bank = parts_bank(r,at(.198,.217),yaw-.016)
    props.shipping_box(r,"adapters",bank.point((-.078,.001,.31812)),(.187,.132,.072),
                       "ADAPTERS",bank.rot[2]+.087)
    props.hardware_box(r,"stock_probes",bank.point((.109,0,.31812)),yaw+1.44,.147)
    fabrication_stock.tissues(r,at(-.103,.232),yaw-.135)
    props.vial(r,"wax",at(-.110,.088),yaw-.157)
    props.tape_roll(r,"tape",at(.32,-.052),amber=True)
    props.spool(r,"wire",at(.376,.010))
    props.marker(r,"marking_pen",at(.278,-.219),yaw-.90)
    equipment._lab_book(r,at(.129,-.162),yaw+.245)
    props.shipping_box(r,"lens_supplies",at(-.307,.218),(.213,.137,.097),"WIPES",yaw+.068)
    adapters(r,chest)
    multimeter(r,chest)


def shots():
    return {"storage": shot("Test leads and tool drawers", (1.122,-.709,1.84), (1.80,.49,.941),40)}
