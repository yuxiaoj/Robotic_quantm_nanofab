"""Rigid sample handling equipment, consumables and service stock."""
from math import asin, cos, pi, sin, tau

import numpy as np

from .decals import decal
from .fabrication_pen import handwrite
from .fabrication_props import (
    AXIS_X, die_case, driver, hex_key, label, marker, petri, ring, tape_roll,
)
from .fabrication_stock import tissues
from .microscopy_props import tweezers, wash_bottle
from .process_equipment_lab import hotplate


def wafer(r,name,pos,yaw,radius=.050):
    """Polished silicon disc with an orientation flat and a ground edge."""
    thickness = .000525 if radius>.035 else .00028
    b = r.body(name,pos,yaw,mass=2320*pi*radius**2*thickness)
    b.cyl((0,0,thickness/2),radius,thickness,None)
    order = np.linspace(-pi/2+.320,tau-pi/2-.320,150)
    rim = np.column_stack((np.cos(order),np.sin(order)))
    vertices = []
    for z,bevel in ((0,.000080),(.000080,0),(thickness-.00008,0),(thickness,.00008)):
        vertices.extend((x*(radius-bevel),y*(radius-bevel),z) for x,y in rim)
    n = len(rim)
    faces = []
    for i in range(3):
        for j in range(n):
            a, b0 = i*n+j,i*n+(j+1)%n
            faces.append((a,b0,b0+n,a+n))
    faces.append(tuple(reversed(range(n))))
    b.mesh(vertices,faces,"pe_etched")
    b.mesh(vertices[3*n:],[tuple(range(n))],"pe_wafer")
    return b


def wafer_box(r,name,pos,yaw,word):
    """Single-wafer hinged mailer with a removable substrate."""
    b = r.body(name,pos,yaw,mass=.078)
    b.box((0,0,.00186),(.117,.117,.00372),"white",.0016)
    for side in (-1,1):
        b.box((side*.057,0,.0068),(.003,.117,.007),"white",.00064)
        b.box((0,side*.057,.0068),(.114,.003,.007),"white",.00064)
    ring(b,(0,0,.0052),.0535,.0507,.0031,"white",segments=96)
    b.cyl((0,0,.0040),.050,.00062,"pe_mask",.00016)
    lid = r.body(name+"_cover",(0,.056,.01035),mass=.044,parent=b.name,
                 joint=dict(type="hinge",axis=(-1,0,0),range=(0,1.90),
                            frictionloss=.019,damping=.00291))
    lid.box((0,-.056,.00184),(.118,.118,.0036),"acrylic",.00144)
    ring(lid,(0,-.056,-.00039),.0503,.0485,.00095,"acrylic",segments=96)
    for s in (-1,1):
        lid.cyl((s*.032,0,0),.0038,.028,"acrylic",.00036,AXIS_X,False)
        b.cyl((s*.047,.056,.01035),.0039,.008,"white",.00042,AXIS_X,False)
    lid.box((0,-.116,-.001),(.018,.0026,.007),"white",.00058)
    lid.box((0,-.017,.00371),(.049,.016,.00016),"paper",rot=.053,collide=False)
    handwrite(lid,word,.0059,"pe_ink",lambda u,v:(u,-.017+v,.003815),tilt=.058)
    wafer(r,name+"_wafer",b.point((0,0,.004335)),yaw+.36)


def cassette(r,pos,yaw):
    """Open PFA cassette with indexed combs and removable vertical wafers."""
    b = r.body("wafer_boat",pos,yaw,mass=.39)
    slot = r.material("pe_pfa","427db5",rough=.386)
    for side in (-1,1):
        b.box((side*.031,0,.007),(.012,.157,.014),slot,.0018)
        side_x = side*.054
        b.box((side_x,0,.062),(.006,.156,.098),slot,.0014)
        for h in (.027,.107):
            b.box((side*.059,0,h),(.007,.153,.010),slot,.00084,collide=False)
        for j in range(26):
            y = (j-12.5)*.0055
            b.box((side*.0482,y,.061),(.007,.0030,.095),slot,.00086)
            b.box((side*.058,y,.062),(.005,.0030,.090),slot,.00084,collide=False)
        b.box((side_x,-.079,.056),(.012,.006,.101),slot,.00093)
        b.box((side_x,.079,.056),(.012,.006,.101),slot,.00093)
    for s in (-1,1):
        b.box((0,.078*s,.020),(.112,.004,.023),slot,.001)
        b.box((0,.078*s,.090),(.113,.004,.021),slot,.001)
    label(b,"100 mm",(0,-.08008,.092),.0055,"label","mono")
    for k in (2,8,19):
        # Contact with the lower guide at x=25 mm holds the round edge.
        p = b.point((0,(k-12)*.0055,.014+(3**.5)*.025+.00006))
        wafer(r,"slot_"+str(k+1),p,(pi/2,0,yaw))


def logbook(r,pos,yaw,art="cs_record"):
    b = r.body("equipment_log",pos,yaw,mass=.447)
    b.box((0,0,.0075),(.220,.281,.015),None)
    b.box((0,0,.0008),(.22,.281,.0016),"pe_logo",.0006,collide=False)
    for i in range(13):
        b.box((-.001*sin(i*1.13),.00088*cos(i*3.91),.00225+i*.001),
              (.214,.274,.00116),"label" if i%6==3 else "paper",
              .00013,.00222*sin(i*4.4),False)
    decal(r,b,art,lambda u,v:(.212*u,.272*v,.01492+.013*max(u-v-.84,0)**2),
          rows=11,cols=11)
    b.box((-.105,0,.008),(.012,.280,.0152),"pe_logo",.0019,collide=False)
    for y in (-.102,.041):
        b.box((.105,y,.0062),(.018,.016,.0004),"yellow",.00012,collide=False)
    marker(r,"log_marker",b.point((.005,.013,.015)),yaw+.734,"fb_ink")


def lid_stock(r,top):
    logbook(r,(-.889,.056,top),-.119)
    cassette(r,(-.668,.347,top),.306)
    tissues(r,(-.935,.407,top),.116)
    tape_roll(r,"polyimide",(-.661,-.055,top),amber=True)
    driver(r,"caliper_driver",(-1.093,.184,top),-.73,"blue")
    hex_key(r,"driver_key",(-1.102,-.030,top),.676,.089)
    die_case(r,"sample_pack",(-.626,.105,top),.29,True)
    petri(r,"electrode_witness",(.405,.267,top),-.168,"Si 2")
    wafer_box(r,"monitor_wafer",(.424,.114,top),-.21,"SI 02")
    tweezers(r,(.431,-.054,top),.286)
    die_case(r,"probe_pack",(.531,.343,top),-.31)
    hex_key(r,"spanner",(.595,.154,top),1.154)
    wafer(r,"plasma_wafer",(.002,.336,.33904),-.27)


def lab_cart(r,pos):
    """Manual stainless stock trolley with a rolled lip and four locking casters."""
    b = r.body("stock_trolley",pos,-.041,mass=19.,friction=.38)
    width,depth = .667,.570
    for z in (.172,.857):
        b.box((0,0,z-.012),(width,depth,.024),"pe_stainless",.004)
        for s in (-1,1):
            b.box((s*(width/2-.002),0,z+.007),(.004,depth,.018),"silver",.0012)
            b.box((0,s*(depth/2-.002),z+.007),(width-.007,.004,.018),"silver",.0012)
    for x in (-.309,.309):
        for y in (-.260,.260):
            b.cyl((x,y,.482),.014,.752,"chrome",.002)
            for z in (.151,.812):
                b.cyl((x,y,z),.018,.055,"steel",.0022,collide=False)
            b.cyl((x,y,.108),.031,.019,"silver",.0017,collide=False)
            for side in (-1,1):
                b.box((x+side*.021,y+.012,.072),(.004,.044,.064),"steel",
                      .0021,(.23,0,0),False)
            b.cyl((x,y+.021,.043),.043,.029,"rubber",.004,AXIS_X)
            b.cyl((x,y+.021,.043),.031,.0304,"cream",.0018,AXIS_X,False)
            b.cyl((x,y+.021,.043),.009,.049,"steel",.0012,AXIS_X,False)
    for y in (-.245,.245):
        b.rod((-.327,y,.804),(-.398,y,.944),.014,"chrome")
        b.sphere((-.398,y,.944),.014,"chrome",collide=False)
    b.rod((-.398,-.245,.944),(-.398,.245,.944),.014,"chrome")
    return b


def door_stock(r):
    cart = lab_cart(r,(-.844,.191,.00008))
    cassette(r,cart.point((-.140,.141,.857)),.33)
    wafer_box(r,"reference",cart.point((.082,.014,.857)),.16,"SI 04")
    wafer_box(r,"run_stock",cart.point((.188,.182,.857)),-.07,"P 104")
    petri(r,"spare_samples",cart.point((-.096,-.081,.857)),.22,"clean")
    die_case(r,"chip_set",cart.point((-.194,-.15,.857)),-.45,True)
    tweezers(r,cart.point((.063,-.188,.857)),.49)
    marker(r,"bench_pen",cart.point((.239,-.089,.857)),1.37)
    tissues(r,cart.point((-.20,-.121,.172)),.113)
    tape_roll(r,"splicing_tape",cart.point((-.03,-.113,.172)),True)
    driver(r,"service_driver",cart.point((.173,-.102,.172)),.41,"blue")
    wafer(r,"upper_wafer",(-.068,.119,1.07704),-.42)
    wafer(r,"middle_wafer",(.058,.155,.98404),.24)
    die_case(r,"io_samples",(.507,.268,.9),-.33)
    hex_key(r,"cabinet_key",(.506,.168,.9),.26,.077)


def resist_bottle(r,name,pos,yaw):
    """Amber stock bottle, partly filled, with an independently removable closure."""
    b = r.body(name,pos,yaw,mass=.223)
    amber = r.material("pe_amber","9e5f22",rough=.067,transmission=.934,style="glass")
    liquid = r.material("pe_resist","58240b",rough=.092,transmission=.71,style="glass")
    cap = r.material("pe_bakelite","131313",rough=.251)
    b.lathe((0,0,0),[(0,.002),(.017,.002),(.020,0),(.022,0),(.0243,.00093),
            (.026,.004),(.026,.014),(.0256,.016),(.0256,.065),(.026,.068),
            (.0258,.073),(.0237,.079),(.015,.0855),(.0123,.089),
            (.012,.104),(.0093,.104),(.0093,.089),(.012,.084),
            (.020,.078),(.0223,.075),(.0235,.069),(.0235,.010),(.023,.006),
            (.017,.0041),(0,.0041)],amber,n=88)
    b.cyl((0,0,.025),.0234,.040,liquid,.002,collide=False,n=72)
    b.cyl((0,0,.038),.026,.076,None)
    b.cyl((0,0,.090),.012,.028,None)
    for h in (.095,.099,.103):
        ring(b,(0,0,h),.01285,.0118,.001,amber)
    lid = r.body(name+"_cap",b.point((0,0,.10402)),yaw,mass=.0068)
    lid.cyl((0,0,.002),.0146,.004,None)
    for a in np.arange(12)*tau/12:
        lid.box((.01405*cos(a),.01405*sin(a),-.0070),(.00175,.0077,.014),None,rot=a)
    lid.lathe((0,0,0),[(.013,-.014),(.0147,-.014),(.0151,-.0126),(.015,.0026),
                       (.014,.004),(.0089,.004),(.00865,.0033),(0,.0033),
                       (0,0),(.013,0)],cap,n=72)
    for a in np.arange(52)*tau/52:
        lid.cyl((.015*cos(a),.015*sin(a),-.0054),.00051,.0136,cap,
                .00036,collide=False,n=12)
    def wrap(u,v):
        a = 3.97*u
        return .02571*sin(a),-.02571*cos(a),.040+.045*v+.0004*u
    decal(r,b,"resist_stock",wrap,cols=57)


def pipette(r,pos,yaw):
    """Variable-volume pipette with a spring plunger and ejector rail."""
    b = r.body("micropipette",pos,yaw,mass=.085)
    b.box((.003,0,.0126),(.108,.022,.0252),None)
    b.lathe((0,0,.0126),[(0,-.062),(.007,-.062),(.009,-.058),(.0109,-.051),
            (.0123,-.045),(.0123,-.022),(.0108,-.002),(.011,.029),(.0126,.047),
            (.0126,.056),(.0115,.062),(0,.062)],"pe_shell",rot=AXIS_X)
    b.box((.053,-.013,.0124),(.012,.026,.021),"pe_shell",.005,rot=.18)
    b.box((-.014,0,.02385),(.034,.011,.0025),"plastic",.0011,collide=False)
    for i,digit in enumerate("150"):
        x = -.015-(i-1)*.0081
        b.box((x,0,.0251),(.0069,.0078,.00032),"black",.00011,collide=False)
        b.text(digit,(x,0,.02530),.006,"paper",rot=-pi/2,font="mono")
    b.text("P200",(.036,0,.02495),.0043,"pe_logo",rot=-pi/2,font="bold")
    for x,rad,length,finish in ((-.058,.011,.019,"blue"),(-.104,.0042,.076,"silver"),
                                 (.065,.0078,.011,"blue")):
        b.cyl((x,0,.0126),rad,length,finish,.00068,AXIS_X)
    for a in np.arange(24)*tau/24:
        b.cyl((-.061,.011*cos(a),.0126+.011*sin(a)),.00045,.009,
              "blue",.00027,AXIS_X,False,n=12)
    b.lathe((0,0,.0126),[(.001,-.170),(.0018,-.170),(.0038,-.143),
                         (.0038,-.137),(.001,-.137)],"ivory",rot=AXIS_X)
    b.cyl((-.154,0,.0126),.0024,.029,None,rot=AXIS_X)
    b.rod((-.066,.006,.012),(.053,.011,.012),.0017,"steel",False)
    b.rod((.055,.011,.012),(.069,.013,.012),.0026,"steel",False)
    b.box((.069,.013,.012),(.008,.009,.012),"blue",.0022)
    plunger = r.body("pipette_plunger",(.073,0,.0126),parent=b.name,mass=.008,
                    joint=dict(type="slide",axis=(-1,0,0),range=(0,.012),
                               stiffness=380.,damping=1.72))
    plunger.cyl((.007,0,0),.0029,.023,"steel",.00039,AXIS_X,False)
    plunger.cyl((.019,0,0),.009,.008,"blue",.0017,AXIS_X)
    plunger.cyl((.0232,0,0),.007,.001,"ivory",.00027,AXIS_X,False)
    plunger.text("200",(.0238,0,0),.004,"pe_logo",AXIS_X,font="bold")


def tips(r,pos,yaw):
    """Pipette tip box with a transparent lift-up lid."""
    b = r.body("tip_rack",pos,yaw,mass=.133)
    b.box((0,0,.040),(.125,.085,.080),None)
    b.box((0,0,.033),(.125,.085,.066),"pe_logo",.0038,collide=False)
    b.box((0,0,.066),(.116,.076,.0047),"blue",.002,collide=False)
    for i in range(12):
        for j in range(8):
            x,y = .009*(i-5.5),.009*(j-3.5)
            b.cyl((x,y,.06848),.0033,.0003,"pe_face",.00014,collide=False,n=16)
            if i+12*j>=17:
                ring(b,(x,y,.073),.00310,.00263,.010,"pe_ptfe",segments=24)
    b.box((0,-.0426,.025),(.080,.00024,.025),"paper",.00009,collide=False)
    label(b,"PIPETTE TIPS",(-.001,-.04276,.031),.0064)
    label(b,"200 µL   •   PP   •   96 tips",(0,-.04276,.020),.004,"pe_logo")
    lid = r.body("tip_lid",(0,.043,.064),parent=b.name,mass=.020,
                 joint=dict(type="hinge",axis=(-1,0,0),range=(0,1.93),
                            frictionloss=.011,damping=.0027))
    lid.box((0,-.043,.021),(.131,.091,.0018),"acrylic",.00068)
    for side in (-1,1):
        lid.box((side*.0648,-.043,.0093),(.0016,.091,.023),"acrylic",.00061)
        lid.box((0,-.043+side*.0447,.0093),(.128,.0016,.023),"acrylic",.00062)
    lid.box((0,-.090,.001),(.021,.003,.014),"acrylic",.001)
    lid.cyl((0,0,0),.0031,.089,"acrylic",.0012,AXIS_X,False)


def coating_stock(r,top):
    r.material("wash_poly","efeeda",rough=.29,transmission=.55)
    r.material("wash_cap","d7a127",rough=.42)
    r.material("wash_fluid","dfedee",rough=.146,transmission=.9,style="glass")
    r.material("pearl","f8f6e7",rough=.34)
    wash_bottle(r,(-.413,.227,top))
    tissues(r,(-.708,.170,top),.192)
    tips(r,(.304,.112,top),-.12)
    tray = r.body("solvent_tray",(.393,.247,top),-.023,mass=.176)
    tray.box((0,0,.0021),(.199,.135,.0042),"white",.0018)
    for sign in (-1,1):
        tray.box((sign*.098,0,.014),(.0036,.135,.025),"white",.0014)
        tray.box((0,sign*.066,.014),(.196,.0036,.025),"white",.0014)
    label(tray,"RESIST",(.046,-.06795,.014),.0073)
    resist_bottle(r,"resist",tray.point((.039,-.025,.00421)),.161)
    resist_bottle(r,"spare_resist",tray.point((-.034,.011,.00421)),-.317)
    pipette(r,(.315,-.100,top),1.255)
    wafer_box(r,"silicon_box",(-.470,.048,top),-.30,"SI 07")
    tweezers(r,(-.412,-.116,top),.29)
    petri(r,"substrate",(-.544,-.155,top),.164,"Si 3")
    wafer(r,"test_wafer",(-.548,-.157,top+.00154),.201,.0254)
    cassette(r,(-.798,.368,top),.222)
    marker(r,"substrate_pen",(.458,-.056,top),-1.39)
    die_case(r,"coupon_case",(-.389,-.244,top),-.22)
    tape_roll(r,"mount_tape",(-.543,-.245,top),True)
    driver(r,"precision_driver",(.916,.163,top),.524,"blue")
    hotplate(r,(-.740,-.093,top))
    wafer(r,"bake_wafer",(-.742,-.079,top+.08309),-.182)
    spare_chuck(r,1,(-.139,-.142,top+.00204),-.27)
    # The large chuck rests face-down on the edge of a clean handling pad.
    pad = r.body("chuck_liner",(-.15,-.181,top+.001))
    pad.box((0,0,0),(.291,.172,.002),"pe_mask",.00072,collide=False)
    pad.text("VACUUM  CHUCKS",(-.048,-.067,.001035),.0053,"label",font="bold")
    spare_chuck(r,4,(-.070,-.197,top+.02704),(pi,0,-.77))


def spare_chuck(r,size,pos,rot):
    """Two more sizes of the native keyed mount. Geometry is hub-local."""
    radius,flange,mass = (.0125,.022,.035) if size==1 else (.046,.054,.158)
    b = r.body(f"spare_{size}_in",pos,rot,mass=mass)
    b.cyl((0,0,.0205),flange,.005,None)
    b.cyl((0,0,.024),radius,.002,None)
    bore,hub,key_width = .00505,.01050,.0033
    profile = [(bore,.0095),(hub,.0095),(hub,.0172),(hub+.0003,.0177),
               (hub+.0008,.018),(flange-.00032,.018),(flange,.01832),
               (flange,.0227),(flange-.0003,.023),(radius,.023),
               (radius,.0247),(radius-.0003,.025)]
    for g in np.linspace(radius-.003,.0037,3*size):
        profile.extend([(g+.00036,.025),(g+.00027,.02488),(g+.00027,.02426),
                        (g-.00027,.02426),(g-.00027,.02488),(g-.00036,.025)])
    profile += [(.00126,.025),(.00111,.02485),(.00111,.018),(bore,.018)]
    b.lathe((0,0,0),profile,"pe_etched",n=144)
    # The C-shaped end has the same bore and keyway as the two-inch hub.
    v,f = [],[]
    for i,t in enumerate(np.linspace(0.,1.,97)):
        for rad,h in ((hub,0),(hub,.0095),(bore,.0095),(bore,0)):
            a0 = asin(key_width/(2*rad))
            a = a0+t*(tau-2*a0)
            v.append((rad*cos(a),rad*sin(a),h))
        if i:
            for j in range(4):
                k,l = (i-1)*4+j,(i-1)*4+(j+1)%4
                f.append((k,k+4,l+4,l))
    f.extend([(0,1,2,3),tuple(reversed(range(len(v)-4,len(v))))])
    b.mesh(v,f,"pe_etched")
    b.text(str(size)+"″",(0,-(flange+radius)/2,.023044),.0028,"black",font="bold")
    b.box(((flange+radius)/2,0,.02304),(.0064,.001,.00005),"red",collide=False)

