"""The wafer probers and stereo microscope in photos 2080–2083."""
from math import atan2, cos, pi, sin

import numpy as np

from mobile_lab.process_demo import shot
from rooms import fabrication_props as props
from rooms import fabrication_stock, optical_equipment as gear
from rooms.optical_trim import flutes, inventory, rounded
from rooms.props import FRONT
from rooms.scene import rotation

from .hardware import conduit, oscilloscope, patch, spare_cords


ORIGIN = np.array((.018,.648,.900))
AXIS_X = (0,pi/2,0)


def chuck(r):
    base = r.body("station", ORIGIN)
    for s in (-1,1):
        for t in (-1,1):
            base.cyl((s*.260,t*.166,.013),.035,.026,"rubber",.002)
    base.box((0,0,.041),(.642,.446,.033),"black_al",.006)
    for s in (-1,1):
        # Steel lands carry the magnetic feet of the X-Y-Z positioners.
        base.box((s*.221,0,.100),(.176,.430,.084),"oxide",.004)
        base.box((s*.221,0,.146),(.176,.430,.008),"post_chrome",.002)
        base.box((s*.221,0,.1503),(.162,.417,.00062),"black_al",.00026)
        for x in (.159,.294):
            for y in (-.198,0,.199):
                gear.head(base,(s*x,y,.151),.0037)
        for y in (-.177,-.014,.116):
            gear.head(base,(s*.310,y,.103),.0038,(0,s*pi/2,0))
    base.box((0,0,.071),(.226,.163,.028),"anodized",.002)
    base.box((0,-.018,.096),(.161,.197,.023),"black_al",.001)
    for s in (-1,1):
        base.rod((-.101,.058*s,.084),(.101,.058*s,.084),.004,"chrome",False)
        base.rod((s*.069,-.104,.108),(s*.069,.077,.108),.004,"chrome",False)
        for x in (-.095,.095):
            gear.head(base,(x,s*.072,.085),.004)
    base.cyl((0,-.018,.122),.053,.028,"oxide",.0018)
    base.cyl((0,-.018,.146),.087,.024,None)
    # Concentric vacuum channels are cut into the top face.
    section = [(0,.134),(.085,.134),(.087,.136),(.087,.157),(.086,.158)]
    for rad in (.058,.037,.019):
        section += [(rad+.00035,.158),(rad+.00035,.1562),
                    (rad-.00035,.1562),(rad-.00035,.158)]
        for a in np.arange(4)*pi/2+.25:
            base.cyl((rad*cos(a),rad*sin(a)-.018,.15801),
                     .00072,.00003,"black",collide=False,n=16)
    section += [(0.,.158)]
    base.lathe((0,-.018,0),section,"aluminum",n=144)
    base.cyl((0,-.018,.15801),.00082,.00003,"black",collide=False,n=16)
    for j,x in enumerate((-.061,.059)):
        z = .072+.025*j
        base.cyl((x,-.128,z),.0066,.092,"silver",.00065,FRONT)
        base.cyl((x,-.157,z),.011,.024,"brass",.001,FRONT,n=6)
        base.cyl((x,-.176,z),.0115,.030,None,rot=FRONT)
        flutes(base,(x,-.176,z),.0115,.030,"charcoal",FRONT,teeth=28)
        gear.head(base,(x,-.192,z),.0033,FRONT)
        base.text("XY"[j],(x,-.201,.05755),.0047,"label",font="bold")
    # Vacuum and the coaxial chuck bias emerge below the rear rim.
    for s in (-1,1):
        x = s*.025
        base.cyl((x,.034,.119),.0055,.025,"brass",.0004,FRONT,False,n=6)
        base.cyl((x,.219,.107),.009,.021,"steel",.001,FRONT,n=6)
        conduit(base,[(x,.044,.119),(x,.081,.126),(1.5*x,.126,.133),
                      (1.36*x,.179,.102),(x,.211,.107)],
                .0036,"fb_cable_red" if s==1 else "rubber")
    base.text("M  I  C  R  O  M  A  N  I  P  U  L  A  T  O  R",
              (0,-.22311,.039),.0068,"label",FRONT,font="bold")
    inventory(base,(-.227,-.21506,.10),"PS  024",.069,rot=FRONT)
    # Black hinged light shield behind the optics.
    base.box((0,.233,.322),(.688,.012,.581),"anodized",.003)
    for s in (-1,1):
        base.box((s*.338,.142,.362),(.010,.19,.496),"black_al",.002)
        base.cyl((s*.336,.225,.342),.005,.385,"oxide",.001)
        for z in (.176,.531):
            gear.head(base,(s*.289,.226,z),.004,FRONT)


def eyepiece(b, side):
    center = np.array((.0324*side,-.006,.408))
    angle = (.69,0,0)
    frame = rotation(angle)
    def p(z):
        return center+frame[:,2]*z
    b.cyl(p(.046),.032,.091,None,rot=angle)
    b.lathe(center,[(0,-.019),(.030,-.019),(.032,-.015),(.032,.046),
                    (.030,.048),(.023,.048),(.021,.054),(.021,.084),(0,.084)],
            "scope_cream",angle,n=72)
    flutes(b,p(.068),.02162,.008,"scope_cream",angle,teeth=40)
    b.cyl(p(.087),.019,.031,"black_al",.001,angle)
    for t in np.arange(17):
        a = (t-8)*.136
        offset = frame@(.0211*sin(a),-.0211*cos(a),0.)
        b.rod(p(.054)+offset,p(.0563+.002*(t%4==0))+offset,.00012,
              "carbon",False,n=8)
    props.ring(b,p(.099),.0205,.010,.014,"plastic",angle)
    props.ring(b,p(.110),.021,.015,.018,"rubber",angle)
    props.ring(b,p(.108),.015,.0126,.004,"black_al",angle)
    # Convex coated glass inside the recessed, soft eye guard.
    b.sphere(p(.104),(.0129,.0129,.0036),"lens_blue",angle,False)
    loc = p(.09)+frame@(0,-.0191,0)
    b.text("10×",loc,.0046,"label",(pi/2+.69,0,0),font="bold")


def microscope(r):
    r.material("scope_cream","d9c795",.064,.276)
    r.material("lens_blue","222247",.64,.038)
    frame = r.body("head_support",ORIGIN)
    # A split clamp and two ground columns support the coarse focus block.
    for x in (-.091,.091):
        frame.box((x,.154,.087),(.054,.083,.058),"black_al",.004)
        frame.cyl((x,.154,.283),.014,.362,"post_chrome",.001)
        for z in (.126,.453):
            frame.cyl((x,.154,z),.020,.026,"black_al",.0013)
        for y in (.125,.186):
            gear.head(frame,(x,y,.116),.004)
    frame.box((0,.151,.454),(.241,.076,.036),"plastic",.003)
    for x in (-.093,.093):
        gear.head(frame,(x,.112,.453),.0054,FRONT)
    frame.box((0,.147,.382),(.231,.082,.062),"anodized",.004)
    frame.box((0,.077,.387),(.106,.102,.074),"scope_cream",.008)
    for s in (-1,1):
        x = s*.133
        frame.cyl((x,.127,.382),.026,.044,None,rot=AXIS_X)
        flutes(frame,(x,.127,.382),.026,.044,"rubber",AXIS_X,teeth=38)
        frame.cyl((s*.1555,.127,.382),.021,.0023,"black",.00061,AXIS_X,False)
        gear.head(frame,(s*.157,.127,.382),.004,AXIS_X)
    b = r.body("stereo_head",ORIGIN+[0,-.018,0])
    cream = "scope_cream"
    b.cyl((0,0,.291),.044,.095,None)
    b.lathe((0,0,0),[(.020,.241),(.033,.241),(.034,.243),(.034,.261),
                     (.044,.311),(.050,.313),(.050,.344),(.034,.348),(.026,.345)],cream,n=80)
    props.ring(b,(0,0,.313),.04999,.0465,.0015,"black_al")
    props.ring(b,(0,0,.252),.0357,.0316,.008,"oxide")
    props.ring(b,(0,0,.242),.053,.030,.017,cream)
    props.ring(b,(0,0,.234),.0527,.0315,.006,"tasklight")
    b.cyl((0,0,.242),.053,.021,None)
    b.sphere((0,0,.239),(.026,.026,.003),"lens_blue",collide=False)
    for t in (.118,2.24,4.47):
        u = np.array((cos(t),sin(t),0))
        pt = np.array((0,0,.241))+.057*u
        b.rod(pt-.007*u,pt,.0024,"steel",False)
        flutes(b,pt,.0045,.009,"brass",(0,pi/2,t),teeth=15)
    # Zoom housing, focus dial, parfocal adjustment and binocular bridge.
    b.box((0,0,.365),(.112,.094,.068),None)
    rounded(b,(0,0,.365),(.112,.094,.070),.023,cream,bevel=.004)
    rounded(b,(0,0,.396),(.1125,.0945,.0011),.023,"oxide")
    rounded(b,(0,.013,.407),(.133,.097,.022),.034,cream,bevel=.005)
    b.text("Nikon",(.009,-.04712,.376),.0076,"carbon",FRONT,font="bold")
    b.text("SMZ",(.009,-.04715,.368),.0035,"carbon",FRONT)
    for side in (-1,1):
        eyepiece(b, side)
        p = (.069*side,.010,.353)
        b.cyl(p,.018,.028,None,rot=AXIS_X)
        b.cyl((.063*side,.010,.353),.0178,.014,"black_al",.0007,AXIS_X,False)
        flutes(b,(.076*side,.010,.353),.0183,.016,"plastic",AXIS_X,teeth=34)
        for j,v in enumerate(("0.8","1","1.5","2","3","4","5")):
            a = (j-3)*.48
            at = (.063*side,.010-.01786*cos(a),.353+.01786*sin(a))
            b.text(v,at,.00264,"label",(pi/2-a,0,0))
    # Straight camera port, C-mount adapter and USB image sensor.
    b.cyl((0,.038,.471),.023,.116,cream,.0021)
    b.cyl((0,.038,.541),.023,.035,"black_al",.0016)
    flutes(b,(0,.038,.536),.024,.011,"plastic",teeth=54)
    b.cyl((0,.038,.56),.0212,.007,"silver",.00038)
    b.box((0,.038,.591),(.058,.054,.058),"black_al",.003)
    for i in (-1,1):
        for j in (-1,1):
            gear.head(b,(i*.024,.038+.022*j,.621),.0024)
    b.box((0,.01082,.59),(.053,.00026,.020),"red",.0001,collide=False)
    b.text("FLIR",(0,.01056,.59),.008,"label",FRONT,font="bold")
    # The illuminator power lead is clipped along the focus column.
    b.cyl((-.041,.034,.241),.0033,.015,"gasket",.0007,(0,-pi/2,-.60))
    conduit(frame,[(-.045,.019,.241),(-.069,.031,.231),(-.079,.073,.219),
                   (-.074,.127,.247),(-.074,.146,.325)],.00225,"rubber")
    frame.cyl((-.091,.154,.321),.020,.011,"flock",.001,collide=False)
    return b


def micrometer(b, at, normal):
    """Fifty-division thimble on a ground screw and a hexagonal bush."""
    origin = np.asarray(at)
    axis = rotation(normal)
    def c(z):
        return origin+axis[:,2]*z
    b.cyl(c(.025),.0089,.050,None,rot=normal)
    b.cyl(c(.0035),.008,.007,"brass",.00055,normal,False,n=6)
    b.cyl(c(.015),.0045,.017,"steel",.00028,normal,False)
    b.cyl(c(.029),.0079,.018,"post_chrome",.001,normal,False)
    flutes(b,c(.041),.0089,.014,"steel",normal,teeth=26)
    gear.head(b,c(.049),.003,normal)
    for j in range(25):
        phase = 2*pi*j/25
        p = axis@(.00796*cos(phase),.00796*sin(phase),0)
        b.rod(c(.021)+p,c(.025 if j%5==0 else .023)+p,.000095,"black",False,n=6)


def positioner(r, number, offset, color):
    reach = np.linalg.norm(offset)
    theta = atan2(-offset[1],-offset[0])
    origin = ORIGIN + np.array([*offset,.15061]) - (0,.018,0)
    b = r.body("positioner_"+str(number),origin,theta)
    b.box((0,0,.007),(.094,.086,.014),"black_al",.003)
    for x in (-.038,.038):
        for y in (-.035,.035):
            gear.head(b,(x,y,.014),.0041)
    for k in (0,1):
        z = .024+k*.021
        b.box((0,0,z),(.067,.069,.0195),"anodized",.0016)
        for s in (-1,1):
            pts = np.array([[-.029,.034*s,z-.001],[.029,.034*s,z-.001]])
            if k:
                pts = pts[:,[1,0,2]]
            b.rod(*pts,.0023,"post_chrome",False)
    b.box((-.011,0,.078),(.039,.061,.044),"black_al",.002)
    b.box((.019,0,.084),(.022,.052,.036),"oxide",.002)
    micrometer(b,(-.034,0,.024),(0,-pi/2,0))
    micrometer(b,(0,-.030,.045),FRONT)
    micrometer(b,(-.013,0,.100),0.)
    b.text("MODEL  550",(-.009,.018,.10008),.00332,"label",font="bold")
    b.text("MANIPULATOR",(-.009,.014,.10008),.00249,"label")
    # A swivelling needle carrier, dielectric sleeve and replaceable point.
    b.cyl((.031,0,.093),.010,.027,"brass",.001,FRONT)
    flutes(b,(.031,-.019,.093),.009,.013,"rubber",FRONT,teeth=21)
    start = np.array((.031,0,.093))
    stop = np.array((reach-.006,0,.012))
    tip = np.array((reach-.0027,0,.0086))
    def along(t):
        return (1-t)*start+t*stop
    b.rod(start,along(.33),.00532,"post_chrome")
    for lo,hi,mat in ((.20,.25,"ivory"),(.256,.30,"oxide"),(.30,.36,"silver")):
        b.rod(along(lo),along(hi),.0061,mat,False)
    b.rod(along(.36),along(.795),.0022,"brass")
    b.rod(along(.79),along(.87),.0026,"ivory",False)
    b.rod(along(.870),stop,.001,"steel")
    b.rod(stop,tip,.00026,"post_chrome",False)
    b.cyl((.018,.019,.105),.005,.012,"silver",.0007,n=6)
    conduit(b,[(.018,.019,.107),(.040,.022,.107),(.081,.024,.078),
               along(.31)],.00152,color,collide=False)
    return b


def manipulators(r):
    for side in (-1,1):
        # Yellow triaxial leads loop between the tips and the shielded bus.
        name = "west" if side<0 else "east"
        hub = r.body("probe_bus_"+name, ORIGIN+(.406*side,.076,0))
        hub.box((0,0,.119),(.093,.095,.238),"black_al",.004)
        hub.box((0,-.048,.174),(.081,.002,.107),"silver",.001)
        hub.text("TRIAX   /   GUARD",(0,-.04908,.214),.0054,"carbon",FRONT,font="bold")
        hub.text("SENSE         HIGH",(0,-.04908,.155),.005,"carbon",FRONT)
        for x in (-.036,.036):
            gear.head(hub,(x,-.049,.130),.0035,FRONT)
            gear.head(hub,(x,-.049,.219),.0035,FRONT)
        for j in (0,1):
            dx = side*(.021-.042*j)
            gear._socket(hub,dx,-.049,.181)
            color = "triax" if j==0 else "fb_cable_ivory"
            number = (1 if side<0 else 3)+j
            tool = positioner(r,number,(side*(.226-.020*j),-.077+.185*j),color)
            via = [(side*.258,-.146,.334),(side*.323,-.169,.275),
                   (side*.393,-.141,.204),(side*.426,-.075,.178)]
            if j:
                via = [(side*.253,.052,.331),(side*.319,-.022,.277),
                       (side*.376,-.071,.201)]
            patch(r, "triax_"+str(number), (tool,(.018,.019,.110),0.,"FC"),
                  (hub,(dx,-.060,.181),FRONT,"BNC"),ORIGIN+via,
                  mat=color,radius=.00225)


def instruments(r, scope):
    # A two-post rack behind the table leaves the working edge clear.
    top = 1.268
    b = r.body("bench_rack")
    for x in (-1.122,1.122):
        gear.extrusion(b,(x,1.180,.633),(.048,.048,1.230),"aluminum")
        b.box((x,1.154,.018),(.094,.431,.036),"oxide",.003)
        for y in (1.015,1.308):
            gear.head(b,(x,y,.036),.0064)
    for y in (.986,1.312):
        gear.extrusion(b,(0,y,1.219),(2.334,.040,.054),"aluminum")
    b.box((0,1.148,top-.012),(2.388,.412,.024),"panel",.003)
    b.box((0,.942,top-.012),(2.379,.004,.023),"post_chrome",.001)
    b.box((.51,1.005,1.228),(.666,.044,.031),"white",.002)
    b.box((.51,1.005,1.208),(.622,.029,.009),"tasklight",.0024,collide=False)
    props.reminder(b,(-.566,.939,top-.006),["ESD","CHECK","STRAP"],.073,.0085)
    gear.unit(r,"timing","delay",(-.822,1.143,top+.00012))
    source = gear.unit(r,"bias","supply",(-.911,1.148,top+.0932),-.024)
    gear.unit(r,"receiver","shutter",(-.427,1.151,top+.00011))
    gear.unit(r,"piezo_stage","piezo",(.611,1.143,top+.00008),.018)
    gear.unit(r,"freq","counter",(.599,1.161,top+.1512),.012)
    props.shipping_box(r,"relay_switch",(.991,1.136,top+.0001),(.209,.268,.102),"RELAYS",-.083)
    # Fastened camera processor connects to the sensor above the binocular port.
    image = r.body("image_capture",(-.204,1.072,top))
    image.box((0,0,.037),(.152,.177,.074),"case_blue",.003)
    for j in range(11):
        image.box((0,(j-4)*.009,.074),(.120,.003,.00038),"black",collide=False)
    image.text("USB 3.0",(-.026,-.08865,.048),.0045,"label",FRONT,font="bold")
    patch(r,"camera",(scope,(0,.038,.620),0.,"USB"),
          (image,(.036,-.089,.040),FRONT,"USB"),
          [(-.058,.697,1.618),(-.169,.800,1.607),(-.221,.919,1.538),
           (-.214,.923,1.395)],radius=.00276)
    meter = gear.unit(r,"ohmmeter","dmm",(-.751,.714,.9001),.033)
    gear.unit(r,"bias_switch","patch",(-.749,.708,.99121),.077)
    receiver = oscilloscope(r,(.748,.723,.90013),-.069)
    gear.unit(r,"mux","patch",(.987,1.142,top+.10228),-.044)
    left, right = (r.bodies["probe_bus_"+s] for s in ("west","east"))
    patch(r,"voltage",(left,(0,-.048,.082),FRONT,"BNC"),
          (meter,(.0554,-.1569,.021),FRONT,"BNC"),
          [(-.413,.563,.929),(-.494,.496,.906),(-.608,.475,.907)])
    patch(r,"sense",(right,(0,-.048,.082),FRONT,"BNC"),
          (receiver,(.0585,-.119,.0361),FRONT,"BNC"),
          [(.467,.562,.920),(.536,.504,.905),(.664,.494,.905),(.758,.507,.915)])
    patch(r,"dc_bias",(left,(-.016,0,.238),0.,"BNC"),
          (source,(.0454,-.1614,.0282),FRONT,"BNC"),
          [(-.470,.703,1.225),(-.604,.716,1.197),(-.766,.771,1.218),
           (-.855,.845,1.294)],mat="fb_cable_red")
    spare_cords(r,b,top,[(-.528,1.110,.099,5,"rubber"),(.916,1.041,.084,5,"ivory")])


def stock(r, *, handling=True):
    from rooms import microscopy_details, microscopy_props

    microscopy_details.materials(r)
    top = .90004
    microscopy_props.glove_box(r,(1.071,.725,top),1.486)
    microscopy_props.wash_bottle(r,(-1.045,.786,top),yaw=1.56)
    microscopy_props.blower(r,(-.992,.568,top))
    if handling:
        microscopy_props.zip_packet(r,"shim_packet",(.559,.318,top),.127,"SHIMS")
    fabrication_stock.objective(r)
    r.bodies["spare_objective"].pos = (-.528,.814,top)
    props.vial(r,"adhesive",(-1.110,.729,top),-.33)
    props.marker(r,"felt_tip",(-1.148,.541,top),1.453)
    if handling:
        props.die_case(r,"gel_1",(-.560,.250,top),-.32)
        props.die_case(r,"gel_2",(-.587,.351,top),.082,True)
        props.die_case(r,"gel_3",(.560,.182,top),.128)
    props.hardware_box(r,"needle_set",(.979,.534,top),-.227,.157)
    props.petri(r,"die_dish",(-.482,.435,top),-.131,"TEST",.039)
    props.tape_roll(r,"polyimide",(.522,.786,top),amber=True)
    props.hex_key(r,"scope_key",(-.969,.738,top),1.835,.073)
    for i,(x,y,z,w,h,legend,a) in enumerate((
             (-.73,.443,.195,.406,.232,"TRIAX",-.20),
             (-.75,.461,.427,.294,.141,"DC",-.074),
             (-.22,.366,.195,.272,.322,"PROBE",.127),
             (.589,.392,.195,.508,.259,"WAFER",.041),
             (.602,.404,.454,.344,.171,"CASSETTE",-.180))):
        props.shipping_box(r,"stock_"+str(i),(x,y,z+.00009), (w,.348,h),legend,a)
    if not handling:
        return
    rim = r.body("mat_grounds")
    for sign in (-1,1):
        x = sign*.445
        rim.cyl((x,.328,.9109),.0088,.00185,"steel",.00048,collide=False)
        rim.cyl((x,.328,.9125),.0049,.0026,"chrome",.00064,collide=False)
    # A captive grounding strap runs from the mat to the front corner screw.
    rim.cyl((.445,.328,.915),.006,.006,"black",.0012)
    conduit(rim,[(.445,.328,.915),(.449,.356,.912),(.469,.397,.902),
                 (.472,.461,.902),(.401,.482,.903),(.339,.469,.938)],.00167,"rubber")
    for x in (-1.161,1.161):
        for z in (.169,.843):
            gear.head(rim,(x,.019,z),.0062,FRONT)
    inventory(rim,(-.937,-.00029,.882),"LT  765",.071,rot=FRONT)


def support_trim(r, seed):
    """Machined collars and flush fasteners below the sample and tool seats."""
    from mobile_lab.handling import TOOLS, layout

    slots, stations = layout(seed)
    for key, (x,y,_) in stations.items():
        b = r.body(key+"_stand_trim",(x,y,.900))
        plate = .053 if key=="wafer" else .032
        shaft = plate*.68
        # A knurled height collar and unnumbered witness marks.
        flutes(b,(0,0,.038),shaft+.0017,.021,"black_al",teeth=64)
        for z in (.021,.026,.050,.084,.088):
            props.ring(b,(0,0,z),shaft+.00055,shaft-.00014,.0011,"steel")
        for j in range(40):
            a = j*pi/20
            p = ((shaft+.000024)*sin(a),-(shaft+.000024)*cos(a),.054)
            b.box(p,(.00035,.000065,.004 if j%5==0 else .00197),
                  "ivory",rot=a,collide=False)
        for j in range(3):
            a = pi/2+j*2*pi/3
            xy = (1.17*plate*cos(a),1.17*plate*sin(a))
            props.ring(b,(*xy,.01623),.00465,.0031,.0004,"steel")
            gear.head(b,(*xy,.01679),.00354)
        for z,radius in ((.008,1.4*plate),(.101,plate)):
            props.ring(b,(0,0,z),radius+.000039,radius-.00018,.00096,"anodized")
    for name,(kind,xy,angle) in slots.items():
        b = r.body("rest_"+name,(*xy,.910),angle)
        length = .130 if kind=="paddle" else .001*TOOLS[kind].length
        for y in (-.049,.012-length):
            for side in (-1,1):
                gear.head(b,(.0143*side,y,.00552),.0023)
                # Recesses for the pad screws and a narrow extrusion seam.
                gear.head(b,(.0062*side,y-.00385,.0531),.00136,FRONT)
                b.box((.0091*side,y-.00404,.030),(.00082,.00010,.039),
                      "black",.000031,collide=False)
                b.box((.0097*side,y-.00406,.030),(.00037,.00012,.039),
                      "oxide",.000041,collide=False)


def build(r, seed):
    chuck(r)
    scope = microscope(r)
    manipulators(r)
    instruments(r, scope)
    stock(r)
    support_trim(r, seed)


def shots():
    return {
        "probe_bench": shot("Wafer handling and inspection", (-1.911,-1.467,1.726),(.12,.43,1.11),35),
        "rack": shot("Tool rests",(.243,-.365,2.212),(0,.183,.975),45),
        "microscope": shot("Stereo microscope and probe arms",(.352,-.536,1.649),ORIGIN+[0,0,.293],43),
        "probes": shot("Probe tips above the vacuum chuck",(.193,.085,1.229),ORIGIN+[0,-.023,.170],55),
    }
