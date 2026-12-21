"""Folded 532 nm optical bench, polarization splitter and translating camera."""
from math import pi
import xml.etree.ElementTree as ET

from .fabrication_props import ring
from .optical_equipment import head
from .optical_trim import flutes, rounded
from .photoptics_board import PITCH, slab
from .photoptics_mounts import cube, holder, mirror, waveplate
from .props import BACK, FRONT
from .scene import rotation


HEIGHT = .140
ROW = -3*PITCH
LAUNCH = 13*PITCH
SAMPLE_ROW = 8*PITCH
WINDOW = .251
MIRRORS = ("M1","M2")
BRANCH_MARKERS = ("M1","M2","meter","camera","sample","flag")
MARKERS = ("source","vis","vis_return","vis_filter","jds_return",
           *BRANCH_MARKERS,*("vis_"+name for name in BRANCH_MARKERS))


def shutter(r):
    base = r.body("shutter_mount",(42*PITCH,LAUNCH,0))
    holder(base,HEIGHT-.036)
    base.box((0,.022,HEIGHT-.029),(.028,.101,.014),"black_al",.00085)
    for x in (-.009,.009):
        base.rod((x,-.024,HEIGHT-.020),(x,.067,HEIGHT-.020),.002,"chrome",False)
    slide = r.body("shutter",(0,.043,HEIGHT),mass=.064,parent=base.name,
                   joint=dict(type="slide",axis=(0,-1,0),range=(0,.043),damping=1.4,frictionloss=.56))
    slide.box((0,0,-.0169),(.026,.028,.0079),"post_chrome",.00074)
    slide.box((0,0,.003),(.004,.034,.033),"black_al",.00076)
    slide.cyl((0,0,.025),.0037,.013,"chrome",.00028)
    slide.cyl((0,0,.033),.0083,.0128,"laser_red",.00167)
    slide.cyl((0,0,.0396),.003,.0004,"black",collide=False,n=6)
    slide.text("CLOSE",(0,-.0141,-.017),.0025,"black",FRONT)


def power_head(r):
    b = r.body("power_head",(PITCH,11*PITCH,0))
    holder(b,HEIGHT-.023)
    b.box((0,.003,HEIGHT),(.046,.014,.046),"black_al",.0046)
    ring(b,(0,-.012,HEIGHT),.015,.0105,.021,"black_al",FRONT,segments=64)
    b.cyl((0,-.006,HEIGHT),.0099,.003,"meter_window",.00046,FRONT,False,n=64)
    b.text("THORLABS",(0,-.0041,HEIGHT+.0183),.00309,"brightprint",FRONT,font="bold")
    b.text("Si      400 – 1100 nm",(0,-.0041,HEIGHT-.0183),.00244,"brightprint",FRONT)
    for x in (-.018,.018):
        for h in (-.016,.016):
            head(b,(x,-.0041,HEIGHT+h),.00152,FRONT)
    b.cyl((.025,0,HEIGHT),.00493,.006,"gasket",.00048,(0,pi/2,0),False,n=24)

    meter = r.body("power_meter",(.559,-.146,.0254),.163,mass=.293)
    meter.box((0,0,.018),(.103,.174,.036),None)
    rounded(meter,(0,0,.017),(.103,.174,.034),.013,"red",bevel=.003)
    rounded(meter,(0,0,.034),(.095,.161,.006),.012,"panel",bevel=.0012)
    rounded(meter,(0,.025,.037),(.085,.076,.003),.005,"gasket",bevel=.00067)
    meter.box((0,.025,.03848),(.074,.061,.00028),"meter_lcd",.00009,collide=False)
    meter.text("THORLABS",(-.021,.070,.0371),.0041,"black",font="bold")
    meter.text("PM100D",(.029,.070,.0371),.00386,"black")
    meter.text("Si nm",(-.022,.048,.0387),.00332,"black",font="mono",live=True)
    meter.text("AUTO",(.027,.048,.0387),.00305,"black",font="mono")
    meter.box((0,.043,.03873),(.070,.00027,.00008),"black",collide=False)
    meter.text("Si power",(0,.026,.03872),.00791,"black",font="mono",live=True)
    meter.text("Si range",(0,.004,.03872),.00404,"black",font="mono",live=True)
    for y,keys in ((-.027,("ZERO","λ","RNG","HOLD")),(-.048,("◀","▼","▲","▶"))):
        for j,key in enumerate(keys):
            x = .022*(j-1.5)
            rounded(meter,(x,y,.038),(.016,.012,.004),.0035,"meter_key",bevel=.0012)
            meter.text(key,(x,y,.0401),.00303,"black",font="bold")
    meter.cyl((-.03,-.067,.037),.0058,.0038,"red",.00083,collide=False)
    meter.text("POWER   /   ENERGY",(.012,-.068,.0371),.00329,"brightprint")
    meter.box((0,.087,.019),(.034,.003,.015),"silver",.001,collide=False)
    meter.box((.038,.087,.022),(.016,.003,.008),"plastic",.00075,collide=False)


def camera_stage(r):
    stage = r.body("camera_mount",(14*PITCH,ROW,0),-pi/2)
    stage.box((0,0,.007),(.115,.093,.014),"black_al",.0023)
    stage.box((0,0,.023),(.069,.071,.018),"post_chrome",.0011)
    for x in (-.0508,.0508):
        for y in (-.0254,.0254):
            head(stage,(x,y,.0146),.0047)
    drive = dict(type="slide",range=(-.006,.006),damping=2.8)
    lateral = r.body("camera_u",(0,0,.033),parent=stage.name,mass=.378,
                     joint=dict(drive,axis=(1,0,0),frictionloss=2.34))
    lateral.box((0,0,.008),(.067,.073,.016),"black_al",.00145)
    lateral.box((0,.022,.05),(.061,.028,.066),"silver",.00135)
    # Fine-feed micrometers parallel to the two measured carriage axes.
    for frame,axis,at in ((stage,(0,pi/2,0),(.028,-.004,.030)),
                          (lateral,(0,0,0),(-.021,.025,.079))):
        direction = rotation(axis)[:,2]
        def point(v):
            return at+direction*v
        frame.cyl(point(.014),.0062,.036,"steel",.00027,axis,False)
        frame.cyl(point(.027),.0073,.021,"post_chrome",.00059,axis,False)
        flutes(frame,point(.043),.008,.018,"black_al",axis,teeth=48)
        for j in range(23):
            frame.cyl(point(.004+j*.0005),.006202,.000055,
                      "black",rot=axis,collide=False,n=32)
    sensor = r.body("camera_v",(0,0,HEIGHT-.033),parent=lateral.name,mass=.333,
                    joint=dict(drive,axis=(0,0,1),frictionloss=5.1))
    sensor.box((0,-.007,-.046),(.049,.024,.047),"black_al",.0016)
    sensor.box((0,.008,0),(.042,.05,.045),"charcoal",.00128)
    sensor.box((0,-.0156,0),(.043,.005,.0455),"black_al",.0009,collide=False)
    ring(sensor,(0,-.032,0),.0155,.0124,.03,"black_al",FRONT,segments=64)
    ring(sensor,(0,-.041,0),.01635,.015,.006,"oxide",FRONT,segments=64)
    sensor.cyl((0,-.043,0),.01251,.0022,"nd_glass",.00031,FRONT,False,n=64)
    sensor.text("CMOS   •   USB 3",(0,.005,.02255),.00375,"brightprint",rot=pi/2,font="bold")
    sensor.text("ND3",(0,-.031,.01556),.00271,"brightprint",rot=-pi/2)
    for x in (-.016,.016):
        for z in (-.017,.017):
            head(sensor,(x,-.0182,z),.00198,FRONT)
    sensor.box((.002,.0335,0),(.022,.0019,.01),"black",.0005,collide=False)
    sensor.cyl((.016,.0339,.013),.0016,.002,"sensor_led",rot=BACK,collide=False)


def actuators(r,root):
    """Bilateral 100 TPI screw lead and 34 mm lever. Passive axes retain dry friction."""
    from .dynamics import section
    actuators = section(root,"actuator")
    equality = section(root,"equality")
    contact = section(root,"contact")
    def drive(name,kp,kv,limit):
        joint = "room/"+name
        # Tight static friction on the fine feeds prevents lens drift under
        # the lead's own weight when the fixture drives are disabled.
        axis = root.find(f".//joint[@name='{joint}']")
        axis.set("solreffriction",".002 1")
        axis.set("solimpfriction",".9999 .99995 .00001")
        lower,upper = r.bodies[name].joint["range"]
        ET.SubElement(actuators,"position",name="servo/"+name,joint=joint,
                      kp=str(kp),kv=str(kv),ctrllimited="true",ctrlrange=f"{lower} {upper}",
                      forcelimited="true",forcerange=f"{-limit} {limit}")

    radians_per_metre = 2*pi/.000254
    for name in MIRRORS:
        for axis,link,sign in (("horizontal","yaw",-1),("vertical","plate",1)):
            knob = name+"_"+axis
            drive(knob,1.,.004,.055)
            for output,gain in ((knob+"_slide",radians_per_metre),
                                (name+"_"+link,sign*.034*radians_per_metre)):
                ET.SubElement(equality,"joint",name="drive/"+output,joint1="room/"+knob,
                              joint2="room/"+output,polycoef=f"0 {gain} 0 0 0",
                              solref=".002 1",solimp=".99999 .999999 .00001")
            # The thread carries the load through the fixed nut to the
            # moving seat. Both solids enclose part of the screw.
            for seat in (name,name+"_plate"):
                ET.SubElement(contact,"exclude",body1="room/"+knob+"_slide",body2="room/"+seat)
    drive("half_wave",.173,.0063,.061)
    drive("nd_wheel",2.,.035,.29)
    drive("vis_wheel",2.,.035,.29)
    drive("source_select",19000.,153.,12.)
    drive("shutter",8600.,47.,7.)
    drive("camera_u",56000.,285.,16.)
    drive("camera_v",56000.,236.,16.)
    root.find(".//body[@name='room/camera_v']").set("gravcomp","1")
    world = root.find("worldbody")
    for name in MARKERS:
        world.find(f"body[@name='room/glint_{name}']").set("mocap","true")


def build(r):
    from .photoptics_sources import sources
    from .photoptics_sample import sample
    from .photoptics_lab import interior,hardware,leads,views
    r.floor = -.914
    r.ceiling = 2.164
    r.bounds = (-2.781,4.207,-3.12,2.965)
    r.robot_station = (0.,-11*PITCH,0.)
    r.material("tapped_surface","8d8981",.97,.323,"brushed")
    r.material("abs_screen","232123",.15,.495,"powder")
    r.material("protected_silver","d9e2eb",1.,.022,"flat")
    r.material("waveplate_glass","c8e2f8",.03,.036,"glass",transmission=.967)
    r.material("pbs_coating","c4c9ed",.26,.042,"glass",transmission=.658)
    r.material("nd_glass","24212b",.52,.084,"flat")
    r.material("meter_window","39434f",.61,.17,"flat")
    r.material("sensor_led","63d859",rough=.15,emission=5.,style="flat")
    r.material("beam_green","53ea56",rough=.24,emission=2.5,style="flat")
    r.powered["sensor_led"] = ("camera_usb","pc_power")
    slab(r,"isolation_table",(-9*PITCH,13*PITCH,0),59,47,.3048)
    slab(r,"laser_table",(70*PITCH,13*PITCH,0),95,47,.3048)
    interior(r)
    sources(r)
    shutter(r)
    mirror(r,"M1",(-13*PITCH,LAUNCH,0),pi/4,HEIGHT)
    mirror(r,"M2",(-13*PITCH,ROW,0),3*pi/4,HEIGHT)
    waveplate(r,(-6*PITCH,ROW,0),-pi/2,HEIGHT)
    cube(r,(PITCH,ROW,0),HEIGHT)
    sample(r)
    camera_stage(r)
    power_head(r)
    hardware(r)
    leads(r)
    for name in MARKERS:
        spot = r.body("glint_"+name,(0,0,-2.))
        mat = "beam_red" if name.startswith("vis") else "beam_green"
        spot.cyl((0,0,0),.00146,.000012,mat,rot=FRONT,collide=False,n=52)
    views(r)
