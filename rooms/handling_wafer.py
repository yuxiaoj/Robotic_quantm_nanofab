"""150 mm handling station. The closed port and nest remain in their task frame."""
from math import cos, pi, sin, tau

import numpy as np

from .fabrication_props import bolt, ring
from .handling_lab import cabinet, plug
from .microscopy_details import plugged_lead
from .optical_trim import rounded, sticker
from .props import FRONT, screw


def charger(r,bulkhead):
    """Open charging cradle sized around the wand's rectangular heel."""
    r.hide += ["Charging dock","Charging collar","Charge terminal","Dock pilot"]
    r.hide_geoms.update(("base__Charging_base","visual_base__gold"))
    bounds = ((.095,.196,.029),(.185,.288,.075))
    for name in ("magnesium","led","steel"):
        r.trim_mesh["base__"+name+".obj"] = [bounds]
    b = r.body("wand_cradle",(.14,.239,.03),mass=.43)
    b.box((0,0,.004),(.082,.087,.008),"rubber",.003)
    b.box((0,0,.013),(.082,.087,.012),"anodized",.0027)
    for s in (-1,1):
        b.box((s*.026,0,.045),(.014,.051,.052),"charcoal",.0021)
        b.box((0,s*.019,.045),(.038,.012,.052),"plastic",.0016)
        b.cyl((0,s*.003,.0191),.00122,.0022,"brass",.0004,collide=False)
    b.text("V6  /  DOCK",(0,-.02514,.041),.0042,"label",FRONT,font="bold")
    led = r.material("dock_led","65e4ae",rough=.14,style="flat",emission=1.7)
    b.cyl((0,-.033,.0191),.0025,.00082,led,.00026,collide=False)
    r.powered[led] = ("cradle_mains",)
    b.box((0,.026,.041),(.016,.003,.006),"silver",.0008,collide=False)
    a = plug(r,"cradle_mains","start",b,(0,.0276,.041),rear=True)
    bulkhead.box((.13,.617,.156),(.025,.004,.014),"black",.001)
    e = plug(r,"cradle_mains","end",bulkhead,(.13,.614,.156))
    plugged_lead(r,"cradle_mains",[a,(.121,.331,.051),(.078,.363,.041),
                 (.086,.461,.047),(.112,.533,.112),e],.00188,b.name,bulkhead.name,step=.039)


def pump(r,case):
    """An open alignment bowl with a grooved rotating puck and a pivoting probe."""
    x,y,z = -.239,.419,.030
    b = r.body("alignment_bowl",(x,y,z))
    profile = [(0,0),(.148,0),(.152,.006),(.152,.062),(.149,.069),
               (.142,.069),(.133,.057),(.132,.023),(.128,.013),(0,.012)]
    b.lathe((0,0,0),profile,"anodized",n=100)
    ring(b,(0,0,.0675),.151,.147,.004,"steel",segments=80)
    b.cyl((0,0,.006),.147,.012,None)
    for j in range(24):
        a = j*tau/24
        b.box((.144*cos(a),.144*sin(a),.04),(.018,.038,.056),None,rot=a)
        if j%3==0:
            bolt(b,(.147*cos(a),.147*sin(a),.0694),.0032)
    puck = r.body("alignment_chuck",(x,y,z+.014),mass=.45,
                  joint=dict(type="hinge",axis=(0,0,1),range=(-tau,tau),damping=.0005))
    puck.cyl((0,0,.019),.023,.035,"steel",.0018)
    puck.cyl((0,0,.043),.056,.014,"silver",.001,n=96)
    for k in np.arange(.012,.054,.008):
        ring(puck,(0,0,.05004),k,k-.00042,.00008,"charcoal",segments=80)
    for a in (0,tau/3,tau*2/3):
        puck.cyl((.035*sin(a),.035*cos(a),.05003),.0017,.00011,
                 "plastic",collide=False)
    puck.cyl((0,0,.05002),.0021,.00018,"plastic",collide=False)
    b.cyl((-.177,-.016,.049),.013,.095,"steel",.0017)
    part = r.body("probe_arm",(x-.177,y-.016,z+.099),.088,mass=.093,
                  joint=dict(type="hinge",axis=(0,0,1),range=(-1.21,.97),
                             frictionloss=.022,damping=.013))
    part.cyl((0,0,.021),.011,.043,"anodized",.0011)
    part.cyl((0,0,.042),.010,.006,"steel",.001)
    bolt(part,(0,0,.045),.006)
    for a,c in (((0,0,.031),(.058,0,.038)),
                ((.058,0,.038),(.173,0,.023)),((.173,0,.023),(.173,0,.005))):
        part.rod(a,c,.0033,"chrome")
        part.sphere(c,.00327,"chrome",collide=False)
    part.cyl((.173,0,.006),.005,.010,"anodized",.0009)
    part.cyl((.173,0,0),.0037,.004,"brass",rot=0,n=6)
    case.box((-.012,.520,.290),(.050,.198,.390),"steel",.0019)
    case.box((-.012,.409,.250),(.064,.023,.142),"aluminum",.0014)
    for xx in (-.032,.009):
        for zz in (.197,.222,.297,.358,.443):
            bolt(case,(xx,.3959 if zz<.32 else .4199,zz),.0039,front=True)
    for zz in (.344,.392):
        case.rod((-.439,.577,zz),(-.014,.577,zz),.010,"chrome")
        for xx in (-.427,-.072):
            case.box((xx,.586,zz),(.027,.057,.032),"silver",.002)
            bolt(case,(xx,.557,zz),.0044,front=True)
    # Cross slide, linear bearings and flexible probe feed. The slide has
    # its own travel and cannot escape the two machined end stops.
    slide = r.body("probe_slide",(-.324,.521,.368),mass=1.45,
                   joint=dict(type="slide",axis=(1,0,0),range=(-.05,.201),
                              frictionloss=2.1,damping=2.6))
    slide.box((0,.012,0),(.069,.063,.104),"anodized",.0031)
    slide.box((0,-.027,0),(.070,.019,.126),"silver",.0012)
    for zz in (-.048,.048):
        for dx in (-.024,.024):
            bolt(slide,(dx,-.0377,zz),.0043,front=True)
    slide.cyl((0,-.061,-.084),.015,.153,"steel",.00082)
    for zz in (-.042,-.110):
        slide.box((0,-.054,zz),(.045,.054,.021),"aluminum",.0011)
        bolt(slide,(0,-.082,zz),.004,front=True)
    slide.cyl((0,-.061,-.163),.008,.014,"brass",.0008,n=6)
    slide.cyl((0,-.061,-.171),.005,.011,"black",.0006)
    slide.cyl((0,-.061,0),.011,.015,"steel",.00051,n=6)
    slide.cyl((0,-.061,.011),.0074,.01,"cable_blue",.001)
    case.cyl((-.071,.607,.470),.012,.024,"steel",.00077,FRONT,n=6)
    case.cyl((-.071,.593,.470),.008,.010,"cable_blue",.001,FRONT)
    a = slide.point((0,-.061,.016))
    plugged_lead(r,"probe_line",[a,(-.287,.463,.452),(-.195,.452,.469),
                 (-.103,.494,.433),(-.073,.540,.457),(-.071,.587,.470)],
                 .0032,slide.name,case.name,step=.044,mat="polymer",
                 start_axis=(0,0,1),stiffness=.96)
    # Machined reliefs behind the inspection bowl.
    case.box((-.264,.609,.226),(.283,.020,.089),"anodized",.0031)
    rounded(case,(-.264,.598,.226),(.274,.081,.0031),.012,"silver",FRONT,.0005)
    for row in range(4):
        for j in range(20-row%2):
            xx = -.368+.011*(j+row%2/2)
            case.cyl((xx,.5962,.209+.011*row),.0025,.00061,
                     "black",.00013,FRONT,False,n=10)
    for xx in (-.386,-.142):
        for zz in (.203,.248):
            bolt(case,(xx,.5960,zz),.0035,front=True)


def shipping_case(r):
    """Reusable hinged single-wafer container on the stock bench."""
    b = r.body("wafer_case",(-.669,.238,.0001),-.08,mass=.198)
    b.box((0,0,.009),(.190,.190,.018),"navy_pp",.0038)
    ring(b,(0,0,.020),.087,.076,.005,"mould_blue",segments=84)
    for a in np.linspace(0,tau,16,endpoint=False):
        b.box((.0815*cos(a),.0815*sin(a),.020),(.010,.032,.005),None,rot=a)
    for side in (-1,1):
        b.rod((.057*side,.093,.017),(.081*side,.093,.017),.0051,"mould_blue")
    lid = r.body("wafer_case_lid",parent=b.name,mass=.085,
                 joint=dict(type="hinge",axis=(-1,0,0),pos=(0,.093,.017),
                            range=(0,1.78),frictionloss=.088,damping=.079))
    lid.box((0,0,.0256),(.190,.191,.004),"clear_pc",.0018)
    for side in (-1,1):
        lid.box((side*.093,0,.021),(.004,.19,.006),"mould_blue",.0017)
    for y in (-.093,.093):
        lid.box((0,y,.021),(.184,.004,.006),"mould_blue",.0014)
    lid.box((0,-.096,.025),(.031,.008,.005),"mould_blue",.0014)
    lid.text("150   SINGLE WAFER",(0,0,.02764),.0067,"paper",font="bold")
    # Handheld lot scanner on its right side. The two lands under the
    # head and heel sit at the same height when laid flat.
    scan = r.body("lot_scanner",(.995,.084,.0001),.73,mass=.159)
    scan.box((0,-.024,.030),(.037,.126,.042),"plastic",.012)
    scan.box((0,-.081,.031),(.047,.029,.062),"rubber",.008)
    scan.box((.013,.048,.031),(.076,.046,.062),"plastic",.013)
    scan.box((.052,.048,.031),(.019,.050,.062),"rubber",.004)
    scan.box((.0616,.048,.031),(.0009,.032,.046),"anodized",.00039,collide=False)
    scan.box((.0622,.048,.031),(.0005,.016,.041),"stop_red",.00024,collide=False)
    scan.box((.0624,.048,.031),(.0004,.026,.042),"clear_pc",.00012,collide=False)
    scan.box((.020,.010,.031),(.008,.026,.026),"yellow",.003,rot=-.17)
    scan.text("DS 2278",(.005,.048,.06207),.0049,"white",font="bold")
    for j in range(8):
        scan.box((0,-.058+j*.0055,.0511),(.014,.001,.00046),
                 "rubber",.0002,collide=False)
    tray = r.body("label_cartridge",(.833,.033,.00008),-.224,mass=.08)
    tray.box((0,0,.014),(.083,.047,.028),"case_enamel_white",.0032)
    tray.box((0,-.023,.014),(.060,.003,.009),"black",.0011,collide=False)
    tray.box((-.012,-.031,.014),(.034,.017,.00026),"wall_label",.00011,collide=False)
    tray.text("LOT    150 - 025",(-.012,-.034,.01422),.0027,"black",font="mono")
    tray.text("150    |    25",(0,.001,.0281),.0082,"navy_pp",font="bold")


def moldings(r):
    # Texture and fasteners follow the native lifting handles through every pose.
    for side,sign in (("left",-1),("right",1)):
        b = r.body("lifter_fasteners_"+side,parent="@lifter_"+side)
        for y in (-.046,.046):
            bolt(b,(sign*.035,y,.0071),.0024)
            bolt(b,(sign*.008,y,.0040),.0020)
        for y in np.arange(-.032,.035,.004):
            b.box((sign*.04012,y,0),(.0005,.00096,.009), "mould_blue",
                  .00023,collide=False)
    # Service labels on the rear tie bar face up when the carrier is seated.
    for label in ("a","b"):
        b = r.body("carrier_label_"+label,parent="@cassette_"+label)
        sticker(b,(0,.14218,.1648),.075,.0092,"wall_label",(pi/2,0,pi))
        b.text("LOAD   /   "+label.upper()+"      150",(0,.14223,.1648),.0053,
               "black",(pi/2,0,pi),font="bold")
    # A spring-loaded guarded stop under a pivoting cover.
    r.hide.append("Mushroom")
    r.hide_geoms.update(("base__Stop_button","visual_base__red"))
    stop = r.body("stop_button",(.41,.115,.308),mass=.036,
                  joint=dict(type="slide",axis=(0,1,0),range=(0,.005),stiffness=1500,damping=3.))
    stop.lathe((0,0,0),[(0,0),(.011,0),(.011,.008),(.017,.010),(.0185,.0112),
                         (.0185,.015),(.018,.016),(.015,.017),(.010,.018), (0,.0187)],
                        "stop_red",FRONT,n=64)
    stop.cyl((0,-.014,0),.0185,.0094,None,rot=FRONT)
    b = r.body("stop_guard",(.41,.117,.343),mass=.041,
               joint=dict(type="hinge",axis=(-1,0,0),range=(0,1.94),damping=.007,
                          frictionloss=.018))
    b.box((0,-.034,-.034),(.073,.0028,.067),"clear_pc",.0011)
    for side in (-1,1):
        b.box((side*.035,-.018,-.034),(.0024,.034,.064),"clear_pc",.0011)
    b.box((0,-.018,-.002),(.073,.034,.0024),"clear_pc",.001)
    b.rod((-.035,0,0),(.035,0,0),.0034,"steel")


def enclosure(r):
    b = r.body("loader_housing")
    b.box((.028,.673,.269),(.982,.108,.534),"inox",.0025)
    b.box((.011,.462,.015),(.933,.332,.030),"inox",.0016)
    for side in (-1,1):
        x = -.483 if side<0 else .503
        b.box((x,.436,.264),(.025,.568,.528),"inox",.0024)
        b.box((x-side*.013,.420,.276),(.0018,.444,.455),"amber_pc",.0006,
              collide=False)
        for z in (.066,.260,.487):
            screw(b,(x,.1518,z),.0033,-1)
    # Waist-level load table is an inset in a taller stainless enclosure.
    b.box((.008,.477,.781),(1.023,.568,.515),"inox",.0033)
    b.box((.008,.479,1.037),(1.025,.569,.020),"case_enamel_white",.0014)
    b.box((.018,.186,.814),(.718,.014,.382),"black",.006)
    b.box((.018,.175,.814),(.704,.009,.369),"charcoal",.004)
    # Swing post carries the LCD by its VESA plate.
    b.box((.036,.157,.832),(.125,.040,.137),"anodized",.0035)
    b.rod((.036,.167,.832),(.036,.099,.832),.022,"black",False)
    # Capture the service loop above the stop and the handling workspace.
    b.box((.441,.204,.526),(.029,.096,.009),"steel",.0016)
    b.box((.441,.152,.492),(.029,.009,.070),"steel",.0015)
    b.box((.441,.130,.463),(.029,.041,.011),"black",.0017)
    b.box((.441,.113,.485),(.029,.008,.046),"black",.002)
    b.box((.441,.131,.505),(.029,.041,.008),"black",.0014)
    screw(b,(.441,.1088,.483),.0036,-1)
    for z in (.782,.882):
        for x in (-.011,.080):
            bolt(b,(x,.136,z),.0044,True)
    for x in (-.461,.48):
        for z in (.553,.985):
            bolt(b,(x,.192,z),.0051,True)
    for x in (-.305,.307):
        b.box((x,.170,.737),(.013,.0034,.201),"black",.0012,collide=False)
        b.box((x,.168,.752),(.002,.0018,.167),"rubber",.0006,collide=False)
    sticker(b,(-.425,.1927,.808),.12,.15,"yellow",FRONT)
    for dz,line in enumerate(("CAUTION","MOVING","PARTS","","Keep hands","clear of the","load port.")):
        b.text(line,(-.425,.1926,.864-dz*.0177),.0120 if dz<3 else .010,
               "black",FRONT,font="bold" if dz<3 else "sans")
    sticker(b,(-.101,.1927,.583),.483,.019,"wall_label",FRONT)
    b.text("CHECK CASSETTE ORIENTATION BEFORE TRANSFER",(-.101,.1925,.583),.0114,
           "black",FRONT,font="bold")
    b.text("LOAD   |   150",(-.386,.1924,1.004),.013,"navy_pp",FRONT,font="bold")
    sticker(b,(-.192,-.195,.03022),.334,.011,"wall_label",0)
    b.text("150 mm   /   SINGLE FLAT ONLY",(-.192,-.195,.03030),.0064,"black",font="bold")
    # Signal stack on the back edge, clear of the aisle and monitor.
    sx,sy = .4,.497
    b.cyl((sx,sy,1.051),.043,.018,"black",.0042)
    b.cyl((sx,sy,1.127),.012,.155,"silver",.0016)
    for i,mat in enumerate(("plastic","green","yellow","red","plastic")):
        z = 1.198+i*.035
        b.cyl((sx,sy,z),.032,.035,mat,.001)
        for dz in (-.013,-.009,.006,.010,.014):
            ring(b,(sx,sy,z+dz),.0324,.031,.0011,mat)
    for i,mat in enumerate(("ledgreen","ledblue","yellow")):
        x = .41+.035*i
        b.cyl((x,.190,.660),.012,.007,"steel",.0008,FRONT)
        b.cyl((x,.185,.660),.008,.005,mat,.0018,FRONT,False)
        b.text(("AC","CTRL","HOLD")[i],(x,.1928,.683),.0056,"black",FRONT,font="bold")
    b.box((.445,.189,.79),(.094,.007,.079),"aluminum",.0018)
    b.text("LOCAL      REMOTE",(.443,.184,.806),.0066,"black",FRONT)
    b.cyl((.445,.177,.776),.015,.024,"rubber",.0012,FRONT)
    b.box((.445,.162,.776),(.014,.011,.027),"black",.0021,rot=(0,-.42,0))
    # Recessed work lights cast warm reflections inside the polished cavity.
    for x in (-.290,.219):
        b.box((x,.290,.521),(.338,.091,.007),"white",.0019,collide=False)
        b.box((x,.290,.517),(.316,.062,.002),"panel_glow",.0008,collide=False)
        r.lights.append(((x,.295,.509),(.296,.050),(1.,.73,.41),.87))
    return b


def build(r):
    r.robot_station = (.02,-.232,.030)
    cabinet(r,"base_cabinet",.012,1.010,-.232,.764,"inox")
    r.assign.update(polypropylene="mould_blue", benchtop="inox", wafer="silicon",
                    silicon_back="lap",brushed="inox",steel="chrome",pilots="navy_pp",
                    esdmat="esdblue",ivory="inox",white="case_enamel_white",
                    anodized="anodized",led="ledgreen")
    b = enclosure(r)
    pump(r,b)
    charger(r,b)
    moldings(r)
    shipping_case(r)
    r.camera("overview",(-.519,-1.853,.786),(.079,.102,.55),31.3,fstop=8.5)
    r.camera("reference",(.113,-1.267,.846),(.012,.029,.462),49.7,
             fstop=11.9,aspect=3/4,roll=.011)
    r.camera("detail",(-.536,-.496,.479),(-.188,-.012,.132),39.,fstop=9.8)
    r.camera("station",(-.142,-.585,.385),(.306,.064,.17),41.,fstop=10.8)
    r.camera("carrier",(-.456,-.239,.417),(-.286,.006,.158),43.,fstop=9.7)
    r.camera("wand",(.151,-.288,.352),(.127,-.03,.068),28.,fstop=12.)
    r.camera("room",(-1.175,-2.813,.715),(.093,.076,.248),26.,fstop=8.0)
