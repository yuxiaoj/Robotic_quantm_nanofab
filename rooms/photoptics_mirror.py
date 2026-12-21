"""The small HeNe alignment rig on an assembly bench.

Dimensions and axes of the source, KM100 bridge, two screw drives and
target come from Instrument 008. Fittings on those parts are in their
native link frames. All distances are in metres.
"""
from math import cos, pi, sin

import numpy as np

from . import architecture, optical_auxiliary as spare
from . import optical_equipment as equipment, optical_interior as interior
from .fabrication_props import driver, hex_key, marker, reminder, ring, shipping_box, tape_roll
from .optical_bench import lens_case
from .optical_trim import flutes, inventory, triangle
from .photoptics import connector, wire
from .photoptics_screen import overlay
from .props import BACK, FRONT, keyboard, monitor, mouse, tower

DESK = -.06
HEIGHT = .1016
ROW = -.0628003265


def _mount(r):
    r.hide.append("Adjuster lead")
    for axis in ("yaw","pitch"):
        r.hide_geoms.add(f"visual_{axis}_knob__marking")
        dial = r.body(axis+"_legend",parent="@"+axis+"_knob")
        # The dial index and each letter rotate and advance with the screw.
        dial.cyl((0,-.004815,.00446),.00068,.000025,"brightprint",
                 rot=FRONT,collide=False)
        for i,char in enumerate("THORLABS"):
            a = (i-3.5)*.365
            dial.text(char,(.0041*sin(a),-.00481,-.0041*cos(a)),.00192,
                      "brightprint",(pi/2,-a,0),font="bold" if i<4 else "sans")
    body = r.body("mount_legend",parent="@km100")
    body.text("THORLABS",(-.0076,0,.04449),.00324,"brightprint",font="bold")
    body.text("KM100",(.0127,0,.04449),.00258,"brightprint",font="bold")
    body.text("1/4-20",(-.02227,0,.012),.00231,"brightprint",(0,-pi/2,0))
    plate = r.body("optic_retainer",parent="@mirror_plate")
    # Recessed slotted retaining ring inside the clear bore, 23 mm ID.
    center = np.array((.0174625,.01105,-.0174625))
    ring(plate,center,.01261,.0115,.00115,"black_al",BACK,segments=112)
    for sign in (-1,1):
        plate.box(center+(sign*.01205,.00058,0),(.00107,.00008,.00084),
                  "gasket",.00002,collide=False)

    parts = r.body("post_markings",parent="@base")
    for x,y,code in ((.0134,-.0762,"PH2"),(-.1524,ROW,"PH2"),
                     (-.3302,ROW,"PH2"),(0,.2413,"PH1")):
        for a,text,style in ((.53,code,"sans"),(1.03,"THORLABS","bold")):
            parts.text(text,(x+.009985*sin(a),y-.009985*cos(a),.0242),
                       .00253,"brightprint",(pi/2,-pi/2,a),font=style)
    label = r.body("card_legend",parent="@base")
    label.text("ALIGNMENT",(-.0185,.229435,HEIGHT+.0263),.00257,"laser_red",FRONT,font="bold")
    label.text("1 mm / div",(.0213,.22944,HEIGHT+.0262),.00189,"black",FRONT)
    # The original numerals overprinted the 10 and 20 mm rings. Keep the
    # engraved circles and rule divisions and print on their outside.
    r.hide.append("Target scale numeral")
    r.trim_mesh["base__ink.obj"] = [
        ((-.024,.2293,.0959),(.024,.2295,.0997)),
        ((.002,.2293,.078),(.008,.2295,.125))]
    for n in (-20,-10,10,20):
        outer = (n+np.sign(n)*1.46)*.001
        label.text(str(abs(n)),(outer,.22944,HEIGHT-.0023),.00172,"black",FRONT)
        label.text(str(abs(n)),(.0032,.22944,HEIGHT+outer),.00172,"black",FRONT)
    for x in (-.0323,.0323):
        for z in (-.0323,.0323):
            equipment.head(label,(x,.2307,HEIGHT+z),.00134,FRONT)
    # The turned cord bushing remains on the source. Replace the old short,
    # decorative pigtail by the actual cable to the loose HV supply.
    r.hide.append("Supply cable")
    r.hide_geoms.add("visual_base__wire")
    sleeve = r.body("tube_legend",parent="@base")
    radius = .02233
    for a,text,sz in ((-.45,"He-Ne     MODEL  05",.00265),
                      (-.62,"0.8 mW   ·   CW     632.8 nm",.00187),
                      (-.78,"SER. NO.      0519–0334",.00187)):
        sleeve.text(text,(-.279,ROW+radius*sin(a),HEIGHT+radius*cos(a)),
                    sz,"carbon",(-a,0,0),font="mono")
    ring(sleeve,(-.119,ROW,HEIGHT),.02229,.02213,.00074,"maroon",(0,pi/2,0),96)
    triangle(sleeve,(-.13,ROW-.01576,HEIGHT+.01576),.0102,(pi/4,0,0))
    sleeve.cyl((-.10151,ROW,HEIGHT),.00062,.000021,
               "emission_lamp",rot=(0,pi/2,0),collide=False)
    r.hide.append("Laser spot")
    r.hide_geoms.add("visual_beam_spot__laser")
    spot = r.body("spot",parent="@beam_spot")
    spot.cyl((0,0,0),.0014,.00002,"beam_red",rot=FRONT,collide=False,n=72)


def _supply(r):
    box = r.body("hene_supply",(-.541,.173,DESK),.035,mass=1.27)
    box.box((0,0,.052),(.164,.21,.104),None)
    box.box((0,0,.057),(.164,.201,.094),"panel",.0045,collide=False)
    for x in (-.063,.063):
        for y in (-.081,.081):
            box.cyl((x,y,.006),.0097,.012,"rubber",.002,collide=False)
        for y in np.arange(-.055,.07,.0065):
            box.box((x,y,.104),(.026,.0024,.00031),"black",.00015,collide=False)
    for s in (-1,1):
        box.box((0,.10275*s,.057),(.162,.0045,.092),"anodized",.001,collide=False)
        for x in (-.074,.074):
            for z in (.017,.098):
                equipment.head(box,(x,.105*s,z),.0025,FRONT)
    box.box((0,-.10506,.086),(.142,.0002,.017),"laser_red",collide=False)
    box.text("HeNe  LASER POWER SUPPLY",(0,-.10519,.086),.006,
             "brightprint",FRONT,font="bold")
    box.cyl((.046,-.109,.048),.014,.0076,"steel",.00046,FRONT,False,n=6)
    ring(box,(.046,-.113,.048),.012,.009,.009,"gasket",FRONT)
    box.cyl((.046,-.1129,.048),.0088,.001,"black",rot=FRONT,collide=False)
    box.text("OUTPUT",(.046,-.10517,.024),.0045,"brightprint",FRONT)
    box.cyl((-.046,-.109,.048),.010,.008,"silver",.00053,FRONT,False,n=6)
    flutes(box,(-.046,-.114,.048),.009,.004,"steel",FRONT)
    box.box((-.046,-.120,.048),(.003,.012,.015),"silver",.00085,rot=(0,.53,0))
    box.box((-.046,-.130,.048),(.006,.013,.02),"rubber",.0022,rot=(0,.53,0))
    ring(box,(-.046,-.139,.039),.0092,.0081,.0014,"steel",(.2,1.28,.07))
    box.text("OFF    ON",(-.046,-.10517,.067),.00365,"brightprint",FRONT)
    box.text("KEY",(-.046,-.10517,.024),.0045,"brightprint",FRONT)
    r.material("emission_lamp","d7310c",rough=.17,emission=6.,style="flat")
    box.cyl((0,-.107,.049),.0046,.004,"chrome",.0005,FRONT,False)
    box.sphere((0,-.109,.049),.00321,"emission_lamp",collide=False)
    box.text("EMISSION",(0,-.10517,.032),.0042,"label",FRONT)
    inventory(box,(0,-.068,.10413),"HN   05",.047)
    box.box((-.026,.105,.04),(.035,.003,.023),"black",.001,collide=False)
    output = connector(r,"laser_hv","end",box,(.046,-.1176,.048),FRONT,"HV")
    # Permanently crimped at the tube, keyed Alden connector at the supply.
    path = [(-.3647,ROW,HEIGHT),(-.406,ROW,HEIGHT),(-.467,-.101,.045),
            (-.558,-.186,-.049),(-.654,-.146,-.054),(-.598,-.046,-.049),
            (-.522,-.043,-.014),box.point((.046,-.201,.048)),output]
    r.cable("laser_hv",path,.00257,start="@base",end=box.name,step=.035,stiffness=.66,
            lock_start=True,lock_end=True,boot_step=.012)
    wire(r,"laser_input",(box,(-.026,.107,.040),BACK,"IEC"),
         (r.bodies["outlet_1"],(0,-.010,.021),FRONT,"AC"),
         [(-.616,.389,-.025),(-.581,.457,-.126),(-.512,.47,-.26),
          (-.45,.46,-.102),(-.43,.45,.08)],.0032)


def _computer(r):
    screen = monitor(r,"monitor",(.699,.238,DESK),.535,-.157,height=.284,display="mirror")
    overlay(r,screen)
    pc = tower(r,"computer",(1.091,.131,DESK),rot=-.021)
    keyboard(r,"keyboard",(.68,-.13,DESK),-.079)
    mouse(r,"mouse",(.975,-.156,DESK),-.136)
    reminder(screen,(-.156,-.02364,.128),["HE NE","0.8 mW","P. 18"],.053,.0048)
    wire(r,"display_port",(screen,(.093,.0354,.239),BACK,"DP"),
         (pc,(-.035,.1885,.111),BACK,"DP"),
         [(.836,.384,.081),(.863,.407,-.048),(.988,.397,-.043)],.0032)
    wire(r,"screen_power",(screen,(.07,.0354,.239),BACK,"DC"),
         (r.bodies["outlet_3"],(0,-.010,.021),FRONT,"AC"),
         [(.721,.388,.089),(.643,.412,-.047),(.603,.451,-.079),(.664,.451,.061)],
         .00236)
    pc.box((.037,.1867,.326),(.031,.002,.024),"black",.0004,collide=False)
    wire(r,"pc_power",(pc,(.037,.1885,.326),BACK,"IEC"),
         (r.bodies["outlet_4"],(0,-.010,-.021),FRONT,"AC"),
         [(1.156,.462,.108),(1.167,.488,-.159),(1.113,.478,-.301),
          (1.025,.451,-.088)],.00319,step=.075)
    equipment._chair(r,(1.23,-1.06,r.floor),pi-.43)


def _glasses(r,pos,angle):
    """Folded laser eyewear with a compound-curved polycarbonate pair."""
    b = r.body("safety_glasses",pos,angle,mass=.049)
    green = r.name=="table"
    material = r.material("amber_filter" if green else "blue_filter",
                          "ac4520" if green else "34888d",rough=.06,style="glass",transmission=.935)
    t = np.arange(72)*(2*pi/72)
    outline = np.column_stack((np.cos(t),np.sin(t)))
    outline = np.sign(outline)*abs(outline)**.59
    n = len(t)
    for side in (-1,1):
        # Collision flats lie on the two lower rims and the folded arms.
        b.box((side*.036,-.015,.021),(.059,.011,.042),None,rot=side*.33)
        b.box((side*.043,.026,.016),(.03,.012,.032),None)
        def surface(scale,lift):
            u,v = (scale*outline).T
            x = .036+.0297*u+.0038*v*(u-.62)
            z = .022+.0183*v+.0019*u
            y = -.025+4.95*x*x+3.5*(z-.021)**2+lift
            return np.column_stack((side*x,y,z))

        def loft(profile,mat):
            vertices = np.vstack([surface(*row) for row in profile])
            faces = []
            for i in range(len(profile)):
                a = i*n
                p = n*((i+1)%len(profile))
                for j in range(n):
                    k = (j+1)%n
                    f = (a+j,a+k,p+k,p+j)
                    faces.append(f if side<0 else f[::-1])
            b.mesh(vertices,faces,mat,smooth=True)

        rings = np.linspace(.004,1,10)
        loft([(s,0.) for s in rings]+[(s,.002) for s in rings[::-1]],material)
        loft([(.968,-.0008),(.99,-.002),(1.129,-.002),(1.152,-.0009),
              (1.146,.0042),(1.108,.005),(.979,.005),(.97,.0032)],"plastic")
        x = side*.067
        b.box((x,.007,.031),(.0082,.024,.012),"black",.0028)
        b.cyl((x,.015,.037),.00176,.00065,"steel",.0003,collide=False)
        y = .027+.0046*side
        points = [(x,.015,.031),(.055*side,y,.032),(.014*side,y,.032),
                  (-.031*side,y,.03),(-.041*side,y,.024),(-.055*side,y,.0046)]
        for a,c in zip(points,points[1:]):
            b.rod(a,c,.0035,"rubber",False)
            b.sphere(c,.0035,"rubber",collide=False)
    b.box((0,-.0226,.032),(.016,.0068,.0097),"plastic",.0022)
    b.text("532 nm" if green else "632.8 nm",(.032,-.01991,.0323),.00202,
           "brightprint",(pi/2-.07,-.043,.313),font="mono")


def _bench(r):
    r.bounds = (-2.23,1.98,-3.29,.588)
    r.robot_station = (0.,-.2945,0.)
    r.floor_mat = r.material("lab_floor_tile","b0ae9f",rough=.31,style="vinyl")
    equipment._bench(r,"assembly_desk",(-.059,.061,DESK),0,2.53)
    trunk = r.body("raceway",(0,.552,.126))
    trunk.box((0,.018,0),(2.88,.036,.136),"panel",.002)
    for z in (-.063,.062):
        trunk.box((0,0,z),(2.878,.004,.005),"ivory",.001,collide=False)
    for i,x in enumerate((-1.214,-.443,.105,.661,1.047)):
        architecture.socket(r,f"outlet_{i}",(x,.552,.126))
    reminder(trunk,(-.166,-.0003,.051),["MM / TURN","H   -22.2","V    15.0"],.068,.006)
    light = r.body("task_light",(-.035,.317,1.226))
    light.box((0,0,.032),(1.43,.11,.058),"white",.008)
    for x in (-.54,.54):
        light.rod((x,0,.055),(x,0,r.ceiling-1.226),.0035,"steel")
    light.box((0,0,.005),(1.362,.066,.01),"diffuser",.004,collide=False)
    r.lights.append(((-.035,.317,1.225),(1.36,.064),(.77,.878,1.),7.8))
    interior._documents(r,(-.197,.588,.641),0)
    interior._supply_shelf(r,(-1.177,.588,.76),0)
    interior._rack(r,(-1.868,-.04,r.floor),.049)
    interior._curtain(r,(-2.094,-1.21,0),pi/2)
    architecture.stockroom(r)
    shipping_box(r,"underbench_carton",(-.92,.074,r.floor),(.445,.386,.328),"HARDWARE",.069)
    shipping_box(r,"underbench_tray",(-.953,.103,r.floor+.328),(.391,.339,.163),"CLAMPS",-.138)
    _supply(r)
    _computer(r)
    r.powered["emission_lamp"] = ("laser_hv","laser_input")
    r.powered["display_mirror"] = ("display_port","pc_power","screen_power")
    equipment.unit(r,"multimeter","dmm",(-1.075,.185,DESK),.02)
    equipment.unit(r,"scope","scope",(-1.08,.146,DESK+.091),.06)
    spare._parts(r,"lens_adapter_box",(-.781,.179,DESK),-.093)
    spare._parts(r,"filter_box",(-.766,.185,DESK+.054),.064)
    tape_roll(r,"kapton",(-.725,-.059,DESK),amber=True)
    marker(r,"marker",(-.858,-.095,DESK),-1.91)
    driver(r,"bench_driver",(-1.06,-.12,DESK),.284)
    spare._capped_lens(r,"objective_20x",(-.922,-.067,DESK),.17,.092)
    # Group the small parts next to the beam path, clear of the hand approaches.
    xy = ((.217,.235,-.096),(.291,.234,.121),(.296,.226,-.177))
    for i,(x,y,rot) in enumerate(xy):
        lens_case(r,"optic_box_"+str(i),(x,y,.021 if i==2 else 0.),rot)
    spare._extension(r,"tube_sm1",.164,.116,.21,.0548)
    spare._fork(r,"clamping_fork",.239,-.008,-.59)
    spare._pin(r,"post",.245,.078,.184)
    hex_key(r,"allen_key",(.282,-.085,0),-.361,length=.078)
    driver(r,"slot_driver",(.265,-.16,0),.117)
    _glasses(r,(-.224,.221,0),.21)
    # A freestanding beam stop with a white alignment patch, tall enough
    # to intercept either arm of the 4-inch optical axis.
    stop = r.body("beam_stop",(-.329,.163,0),-.27,mass=.194)
    stop.box((0,0,.004),(.055,.062,.008),"black_al",.0016)
    stop.box((0,0,.067),(.052,.004,.118),"black_al",.0014)
    stop.box((0,-.002,.105),(.043,.00026,.031),"paper",.0001,collide=False)
    stop.text("THORLABS",(0,-.00205,.024),.0047,"label",FRONT,font="bold")
    for x in (-.017,.017):
        equipment.head(stop,(x,-.009,.0084),.00245)


def build(r):
    r.assign.update(optics_black="black_al",polished="post_chrome",steel="post_chrome",
                    brushed="tapped_surface",bronze="brass",marking="brightprint",
                    paper="paper",white="white",oxide="anodized")
    _mount(r)
    _bench(r)
    r.camera("overview",(.435,-.914,.692),(-.079,.083,.037),46,fstop=8.5)
    r.camera("adjusters",(.12,-.282,.155),(.034,-.088,.107),56,fstop=24)
    r.camera("optic_face",(.001,.114,.101),(.01,-.078,.103),55,fstop=31)
    r.camera("target",(.027,-.002,.136),(0,.23,.098),63,fstop=15)
    r.camera("laser",(.051,-.365,.244),(-.189,-.061,.075),47,fstop=18)
    r.camera("room",(-.803,-2.593,.791),(-.16,.001,.02),26,fstop=6.3)
    r.camera("connections",(-.174,-.434,.294),(-.513,.051,.003),59,fstop=11)
    r.camera("alignment",(-.471,-.531,.372),(.334,.083,.106),25,fstop=9.)
    r.camera("monitor",(.406,-.579,.284),(.698,.194,.177),43,fstop=9.)
    if r.profile=="panda":
        r.camera("robot",(.192,-1.614,1.29),(-.036,-.246,.248),28,fstop=9.)
        r.camera("beam_hold",(.126,-.212,.175),(-.014,.083,.103),38,fstop=18)
