"""Optomechanics, access panels and loose items on the two isolation tables."""
from math import cos, pi, sin

import numpy as np

from .fabrication_props import driver, hardware_box, hex_key, marker, ring, shipping_box
from .optical_equipment import extrusion, head, inventory, tape, _knob
from .optical_trim import flutes, led_digits, rounded, scale, sticker, triangle, write
from .props import BACK, FRONT, monitor


def lens_case(r, name, pos, angle=0):
    """A two-piece square optics case, foam insert and coated filter."""
    b = r.body(name,pos,angle,mass=.037)
    b.box((0,0,.0105),(.060,.060,.021),None)
    for z in (.001,.020):
        b.box((0,0,z),(.059,.059,.002),"acrylic",.0009,collide=False)
    for i in (-1,1):
        b.box((i*.029,0,.011),(.002,.056,.018),"acrylic",.0009,collide=False)
        b.box((0,i*.029,.011),(.059,.002,.018),"acrylic",.0009,collide=False)
    b.box((0,0,.0047),(.052,.052,.0054),"flock",.0016,collide=False)
    ring(b,(0,0,.010),.015,.0127,.007,"aluminum")
    b.cyl((0,0,.010),.0126,.0056,"optic",.00057,collide=False,n=48)
    b.box((-.006,-.020,.02125),(.038,.010,.00023),"paper",collide=False)
    b.text("AR    BB 1 / N",(-.006,-.020,.02141),.0022,"black",font="mono")
    return b


def _tape_roll(r, point, finish):
    b = r.body("bench_tape", point, mass=.034)
    ring(b,(0,0,.01),.031,.017,.020, finish)
    ring(b,(0,0,.01),.017,.015,.020,"cream")
    # A polygonal annulus gives stable face contacts with the large table.
    for i in range(8):
        a = i*pi/4
        b.box((.022*cos(a),.022*sin(a),.01),(.014,.020,.020),None,rot=a)


def spare_mount(r, name, pos, angle, height=.159):
    """A freestanding mirror on a pin-and-fork base with two fine adjusters."""
    b = r.body(name,pos,angle,mass=.268)
    b.box((0,0,.003),(.081,.046,.006),"steel",.002)
    for s in (-1,1):
        b.box((s*.027,0,.0061),(.019,.008,.0004),"black",.00018,collide=False)
    b.cyl((0,0,.012),.016,.012,"silver",.00065)
    b.cyl((0,0,.017+height*.227),.010,.454*height,"anodized",.0009)
    b.cyl((0,0,height*.71),.0063,height*.454,"silver",.0005)
    z = .008+height*.40
    b.cyl((0,-.014,z),.0058,.014,"chrome",.0008,FRONT,False,n=20)
    b.cyl((0,-.023,z),.0061,.012,"anodized",.0008,FRONT,False)
    b.box((0,0,height),(.054,.024,.053),"anodized",.002)
    for y in (-.008,.006):
        b.box((0,y,height),(.055,.006,.055),"black",.002,collide=False)
    ring(b,(.003,-.017,height),.021,.0127,.016,"anodized",FRONT)
    b.cyl((.003,-.020,height),.01266,.004,"optic",.00025,FRONT,False,n=40)
    for x,dz in ((-.02,-.02),(.019,.021)):
        b.cyl((x,.018,height+dz),.0025,.034,"steel",rot=FRONT,collide=False,n=16)
        b.cyl((x,.036,height+dz),.0059,.014,"black",.001,FRONT,False)
        b.cyl((x,.043,height+dz),.004,.0008,"aluminum",rot=FRONT,collide=False)
        head(b,(x,.044,height+dz),.0032,FRONT)
    b.box((0,0,height+.0274),(.033,.007,.00034),"laser_red",collide=False)
    b.text("THORLABS",(0,0,height+.02764),.0031,font="bold")
    return b


def _warning(b, pos, width):
    x,y,z=pos
    w=width
    sticker(b,pos,w,.442*w)
    b.box((x,y+.137*w,z+.000033),(.955*w,.124*w,.000044),"orange",collide=False)
    b.text("⚠  WARNING",(x,y+.138*w,z+.000095),.078*w,"carbon",font="bold")
    rows = ("LASER RADIATION","VISIBLE AND INVISIBLE","AVOID EYE OR SKIN EXPOSURE","TO DIRECT OR SCATTERED LIGHT")
    for i,t in enumerate(rows):
        b.text(t,(x+.135*w,y+(.028-.059*i)*w,z+.000065),(.038 if i==0 else .026)*w,
               "carbon",font="bold" if i==0 else "sans")
    triangle(b,(x-.327*w,y-.091*w,z+.000046),w*.237)


def _baffle_hardware(r, spec):
    """Spring clips and cap screws along the native removable light barriers."""
    trim = r.body("baffle_fittings",parent="@hood.root")
    body = next(b for b in spec["bodies"] if b["id"]=="hood.root")
    for idx, at, q, mat in body["draw"]:
        typ, w, d, h, *_ = spec["shapes"][idx]
        if typ != "box" or h!=10:
            continue
        x,y,z=np.asarray(at)*.001
        axis = int(w<d)
        for side in (-1,1):
            p = np.array([x,y,z+.002])
            p[axis] += side*(max(w,d)*.0005-.017)
            for s in (-1,1):
                center=p.copy()
                center[1-axis]+=s*.006
                head(trim,center,.003, FRONT if axis==0 else (0,pi/2,0))
    if r.name=="montana":
        sticker(trim,(2.220,.01761,.127),.251,.084,rot=(pi/2,-.018,0))
        for i,line in enumerate(("Delay stage calibrated for the pump beam",
                                 "Zero reference marked on the rail")):
            trim.text(line,(2.220,.01750,.136-.016*i),.0068,"carbon",
                      rot=(pi/2,-.018,0))
        for x in (2.133,2.288):
            trim.box((x,.01745,.167),(.064,.00018,.017),"acrylic",
                     rot=(0,.014,0),collide=False)
    else:
        for x,y,h,angle in ((2.523,.603,.162,.071),(1.713,.603,.162,-.122),
                            (1.22,.048,.150,-.051)):
            tape(trim,x,y-.003,h+.0014,"tape",angle,width=.044,drop=.022,top=.0068)
        # Raised-board end stops, edge clamps and worn locating tabs.
        for x in (3.642,3.986,4.338):
            for z in (.431,.568):
                head(trim,(x,.7867,z),.0045,FRONT)
            trim.box((x,.778,.406),(.017,.027,.011),"anodized",.001,collide=False)
            head(trim,(x,.773,.412),.0032)
        for y in (.292,.777):
            for z in (.413,.569):
                head(trim,(4.3973,y,z),.0044,(0,pi/2,0))
        trim.box((4.392,.662,.576),(.00025,.025,.033),"black",rot=(.064,0,0),collide=False)
        trim.box((3.989,.7868,.514),(.027,.00038,.055),"black",rot=(0,.081,0),collide=False)


def _sleeves(r, spec):
    """Collar machining, survey marks and lot markings on the moving mounts."""
    index = 0
    for native in spec["bodies"]:
        for ident, pos, quat, finish in native["draw"]:
            sh = spec["shapes"][ident]
            if (sh[0]!="cyl" or sh[1]!=12.5 or sh[2]<31
                    or finish!="anodized" or abs(quat[0])<.9999):
                continue
            x,y,z = np.array(pos)*.001
            top = z+sh[2]*.0005
            b = r.body("collar_"+str(index),parent="@"+native["id"])
            ring(b,(x,y,top-.0011),.01268,.0123,.00056,"oxide",segments=32)
            if index%4==0:
                ring(b,(x,y,z-.007),.0127,.0124,.00063,"steel",segments=32)
            if index%3==0:
                b.box((x,y-.0123,z),(.0094,.00061,.0054),"paper",collide=False)
                b.text("PH3",(x,y-.0127,z),.0019,"charcoal",FRONT,font="bold")
            if index%9==3:
                # Paired marks make it easier to see post rotation and travel.
                for dz in (0,.007):
                    b.box((x,y+.01245,top-.004-dz),(.00083,.00033,.0054),
                          "paper",collide=False)
            index+=1
            break


def _status_unit(r):
    """A compact preamplifier tucked behind the Cryostation."""
    b = r.body("signal_router",(1.251,.971,0),.173,mass=.947)
    b.box((0,0,.091),(.166,.227,.182),"oxide",.003)
    b.box((0,-.114,.091),(.153,.003,.163),"anodized",.0012,collide=False)
    b.text("DETECTOR    /    BIAS",(-.009,-.11567,.153),.0061,"label",FRONT,font="bold")
    for i,t in enumerate(("PWR", "TEMP", "HV", "EXT")):
        x=.030*i-.043
        b.cyl((x,-.116,.097),.0032,.003,"steel",rot=FRONT,collide=False)
        b.cyl((x,-.117,.097),.00255,.002,("ld_enable","ld_enable","ld_ready","black")[i],
              rot=FRONT,collide=False)
        b.text(t,(x,-.11559,.084),.0033,"label",FRONT)
        b.box((x,-.116,.122),(.024,.0011,.020),"black",.00044,collide=False)
        b.text(str(i+1),(x,-.11666,.122),.008, "ledamber", FRONT,font="mono")
    _knob(b,.022,-.116,.047,.015)
    b.box((-.048,-.118,.042),(.017,.0046,.022),"black",.0004,collide=False)
    inventory(b,(-.014,.012,.1823),"LIA 28",.072)


def _cover(r,name,base,size,angle=0):
    """A lift-off light cover. Open below, with four thin acrylic panels."""
    w,d,h=size
    b = r.body(name,base,angle,mass=(w*d+2*(w+d)*h)*5.5)
    b.box((0,0,h-.0025),(w,d,.005),"shroud",.00094)
    for s in (-1,1):
        b.box((s*(w/2-.0025),0,(h-.005)/2),(.005,d,h-.005),"shroud",.0007)
        b.box((0,s*(d/2-.0025),(h-.005)/2),(w-.010,.005,h-.005),"flock",.0007)
        for x in (-w*.48,w*.48):
            head(b,(x,s*.48*d,h),.003)
            for z in (.016,h-.021):
                head(b,(x,s*d/2,z),.003,FRONT)
    _warning(b,(w*.256,d*.167,h+.00017),.119)
    return b


def _clamp(b, x,y,z):
    b.cyl((x,y,z+.005),.0157,.011,"brass",.00059,n=6)
    b.cyl((x,y,z+.017),.017,.014,"silver",.0007,n=8)
    b.cyl((x,y,z+.031),.011,.014,"chrome",.0005)


def _montana_cryostat(r):
    b = r.body("cryostation_service",parent="@cryo.root")
    # Lifting plate and its countersunk screws. Local axes follow the
    # Cryostation rather than the table grid.
    ring(b,(0,-.483,.4059),.094,.088,.0017,"silver")
    b.cyl((0,-.483,.407),.082,.0026,"oxide",.001,collide=False,n=64)
    for i in range(10):
        t=pi*(.1+.2*i)
        head(b,(.089*cos(t),-.483+.089*sin(t),.407),.0023)
    for x in (-.092,.092):
        for y in (-.567,-.411):
            head(b,(x,y,.397),.0045)
        _clamp(b,x,-.544,.397)
    for side in (-1,1):
        rot=(pi/2,0,side*pi/2)
        b.box((side*.132,-.492,.285),(.0009,.131,.056),"oxide",collide=False)
        for i,row in enumerate(("MONTANA  INSTRUMENTS","CRYOSTATION","He   /   CLOSED CYCLE")):
            b.text(row,(side*.13256,-.492,.301-i*.015),.005,"label",rot,
                   font="bold" if i==0 else "mono")
    for x in (-.043,.043):
        for z in (.212,.351):
            head(b,(x,-.3349,z),.0024,BACK)
    # Folded seam, bright return and black end cap of each vertical cheek.
    for side in (-1,1):
        for z in (.191,.382):
            b.box((side*.088,-.345,z),(.044,.001,.001),"steel",collide=False)
        b.box((side*.054,-.335,.283),(.001,.002,.182),"anodized",collide=False)
        b.box((side*.053,-.3341,.284),(.00037,.0002,.182),"silver",collide=False)
    # Rear communications panel and data connector.
    b.box((0,-.6255,.321),(.096,.003,.074),"black",.001,collide=False)
    b.box((-.026,-.629,.322),(.023,.006,.017),"silver",.0015,collide=False)
    b.box((-.026,-.647,.322),(.021,.036,.016),"black",.002,collide=False)
    b.text("RS-232       SYNC",(0,-.6273,.344),.0047,"label",FRONT,font="mono")
    b.cyl((.022,-.63,.322),.006,.007,"steel",.0003,FRONT,False)
    inventory(b,(.004,-.476,.4085),"CRYO   0218",.070)
    # Three keyed signal sockets in the left cheek of the cold head.
    b.box((.130,-.402,.018),(.003,.036,.073),"oxide",.00052,collide=False)
    for z,label in ((.001,"1"),(.018,"2"),(.035,"3")):
        b.text(label,(.13162,-.412,z),.0033,"label",(pi/2,0,pi/2),font="bold")
        for x,h,d,color,n in ((.132,.004,.0061,"silver",6),
                              (.137,.007,.0049,"steel",24),
                              (.141,.002,.0053,"black",20),
                              (.143,.004,.0033,"gasket",20)):
            b.cyl((x,-.401,z),d,h,color,.00027,(0,pi/2,0),False,n=n)
    b.cyl((-.088,-.343,.087),.008,.024,"silver",.00067,BACK,False,n=6)
    b.cyl((-.088,-.328,.087),.004,.013,"black",.0006,BACK,False)
    b = r.body("shroud_locks",parent="@cryo.cover")
    for side in (-1,1):
        b.box((side*.063,-.205,.08668),(.061,.009,.00047),"charcoal",
              .00015,collide=False)
        b.text("HIGH VACUUM",(side*.063,-.205,.087),.0032,"label",rot=pi,font="bold")
        for z in (-.065,.052):
            head(b,(side*.067,-.00955,z),.0036,BACK)
    for j in range(3):
        win = r.body("window_trim_"+str(j),parent="@cryo.window"+str(j))
        ring(win,(0,.0129,0),.0401,.0397,.0013,"steel",BACK)
        ring(win,(0,.0133,0),.0279,.0266,.0012,"rail",BACK)
        ring(win,(0,.013,0),.0234,.0226,.0015,"oxide",BACK)
        for k in range(6):
            a=k*pi/3
            head(win,(.036*cos(a),.013,.036*sin(a)),.00164,BACK)
        for x in (-.069,.069):
            for z in (-.067,.067):
                head(win,(x,.0035,z),.00272,BACK)


def _swing_screen(r):
    """An operator can swing the secondary display clear of the optics."""
    hinge = r.body("vesa_mount")
    # Two spacers bear on the underside of the shelf channel at 824 mm.
    # The hanger rod, lock nuts and square washer fit between them.
    hinge.box((.252,.419,.749),(.070,.059,.080),"steel",.003)
    for x in (.2255,.2745):
        hinge.box((x,.419,.8065),(.010,.046,.035),"steel",.001)
        for y in (.405,.433):
            head(hinge,(x,y,.709),.004,(pi,0,0))
    hinge.box((.252,.291,.726),(.035,.217,.037),"black",.004)
    b = monitor(r,"alignment_display",(.240,.093,.650),.52,.372,
                height=0,display="off",wall=True,ports=("DC","HDMI","DP","USB"))
    b.mass = 4.32
    b.joint = dict(type="hinge",axis=(0,0,1),pos=(0,.064,0),
                   range=(-.65,.57),damping=.75,frictionloss=.27)
    x,y,z=b.point((0,.064,0))
    hinge.rod((.252,.207,.723),(x,y,z+.063),.018,"black",False)
    hinge.cyl((x,y,z+.036),.016,.063,"steel",collide=False)
    b.box((0,.056,0),(.035,.024,.024),"black",.002,collide=False)
    b.box((.091,.044,-.045),(.021,.024,.009),"black",.0017,collide=False)
    b.box((-.048,-.02375,-.147),(.122,.0003,.011),"paper",collide=False)
    b.text("TDTR   -   MICROSCOPE",(-.048,-.02395,-.147),.0041,"black",FRONT,font="mono")


def _montana_bench(r):
    _montana_cryostat(r)
    _swing_screen(r)
    _status_unit(r)
    _cover(r,"front_lid",(2.448,.219,0),(.745,.351,.238))
    _cover(r,"rear_lid",(2.554,2.055,0),(.874,.584,.296))
    # Small parked items in the blind parts of the collection enclosure.
    for j,(x,y,t) in enumerate(((2.886,.267,-.3),(2.949,.440,-.617),
                                (2.900,1.373,1.91),(1.808,1.751,2.18),
                                (1.917,1.666,.63),(.735,1.751,1.19),
                                (.827,1.519,-.712))):
        spare_mount(r,"spare_mirror_"+str(j),(x,y,0),t,.125+.021*(j%3))
    for j,(x,y,t) in enumerate(((1.749,1.088,.482),(1.688,1.203,-.201),
                                (.435,.110,.711),(2.884,1.136,1.223))):
        lens_case(r,"filter_case_"+str(j),(x,y,0),t)
    _tape_roll(r,(.524,.190,0),"fb_tape")
    hardware_box(r,"metric_toolkit",(.712,.465,0),.104)
    hex_key(r,"small_allen",(1.972,.107,0),1.028)
    hex_key(r,"spare_allen",(1.849,1.031,0),-.432,.086)
    driver(r,"allen_3mm",(1.805,.822,0),.643)
    driver(r,"optics_driver",(.654,1.557,0),1.716,"yellow")
    shipping_box(r,"tissue_box",(1.853,2.077,0),(.324,.201,.139),"LENS TISSUE",.281)
    shipping_box(r,"old_filters",(.861,1.941,0),(.212,.123,.070),"FILTERS",.037)
    shipping_box(r,"spares",(2.139,.239,r.floor),(.424,.527,.353),"THORLABS",-.192)


def _hex_stand(r):
    """Cantilever the driver bar from the independent floor frame."""
    x,y,z=3.092,-.031,-.014
    b = r.body("hex_stand", (x, y, z), parent="extrusion_frame")
    # Right face of the gantry post. Keep the slots at their measured
    # positions and carry the load below the bar, clear of the shafts.
    face = 2.863 - x
    beam_start, beam_end = face + .006, .211
    b.box((face+.003, -.053, -.056), (.006, .072, .104), "oxide", .0015)
    for dy in (-.071, -.035):
        for dz in (-.095, -.017):
            head(b, (beam_start+.0015, dy, dz), .0048, (0, pi/2, 0))
    extrusion(b, ((beam_start+beam_end)/2, -.033, -.056),
              (beam_end-beam_start, .029, .032), "aluminum")
    b.box((beam_end+.001, -.033, -.056), (.002, .029, .032), "charcoal", .0009)
    for s in (-1,1):
        b.box((.0915,s*.012,-.018),(.234,.013,.036),"charcoal",.0015)
    for j in range(8):
        b.box(((j-.5)*.0305,0,-.018),(.020,.011,.036),"charcoal",.0012)
    for u in (-.021,.202):
        b.box((u, -.0145, -.038), (.014, .066, .004), "oxide", .0009)
        head(b, (u, -.04025, -.0348), .0038)
        head(b,(u,-.019,-.011),.0027,FRONT)
        head(b,(u,-.019,-.027),.0027,FRONT)
    for j,(diameter,height) in enumerate(((1.5,.064),(2,.071),(2.5,.071),
                                          (3,.082),(4,.087),(5,.103),(6,.121))):
        u=j*.0305
        b.text(str(diameter),(u,-.01872,-.013),.0055,"label",FRONT,font="bold")
        spanner = r.body("hex_driver_"+str(j),(x+u,y,z),-.313*j,mass=.023+.009*j)
        radius=.010+height*.023
        size=max(.002,diameter*.00058)
        # The bearing collar contacts the rim of the slot. A thin shaft
        # passes through it, not through an invisible solid shelf.
        spanner.box((0,0,.006),(.0186,.0186,.012),None)
        spanner.cyl((0,0,height*.51),radius,height*.91,None)
        spanner.cyl((0,0,-.33*height),size,2.26*height,
                    "steel",rot=0,collide=False,n=6)
        spanner.cyl((0,0,-height*.73),size,height*1.46,None)
        spanner.cyl((0,0,.006),radius*.89,.012,"chrome",.001,collide=False)
        profile=[(.004,.088),(.94,.088),(.915,.138),(.81,.208),
                 (.82,.267),(1,.444),(1,.935),(.85,.985),(.27,.995),(.004,.956)]
        spanner.lathe((0,0,0),[(radius*u,height*v) for u,v in profile],"screwhandle",n=12)
        spanner.text(str(diameter),(0,0,height),.0035,"black",font="bold")


def _remote_plugs(r, case):
    """Round sensor jack and two-row readout connector. Plug Z faces the case."""
    right = (0,pi/2,0)
    case.cyl((.07335,-.002,.015),.0066,.0011,"silver",.00014,right,False)
    ring(case,(.07525,-.002,.015),.00525,.00460,.0029,"steel",right)
    ring(case,(.07484,-.002,.015),.0032,.00102,.002,"ivory",right)
    ring(case,(.07473,-.002,.015),.00104,.00054,.00180,"brass",right)
    coax = r.body("head_sensor_end_plug",(.092,-.002,.015),(0,-pi/2,0),
                  parent=case.name,mass=.006,terminal=("head_sensor","end"))
    coax.cyl((0,0,.005),.0043,.010,"black",.0006)
    for z in (.001,.0035,.006):
        coax.cyl((0,0,z),.00463,.0011,"gasket",.00036,collide=False)
    coax.cyl((0,0,.0133),.0071,.0096,None)
    coax.lathe((0,0,0),[(.00542,.0085),(.0061,.0085),(.0067,.0091),
                        (.0067,.0178),(.00646,.0181),(.00542,.0181)],"silver")
    flutes(coax,(0,0,.012),.00725,.00496,"steel")
    ring(coax,(0,0,.0158),.00428,.00371,.003,"chrome")
    coax.cyl((0,0,.0149),.0036,.001,"ivory",.00014,collide=False)
    coax.cyl((0,0,.01655),.00050,.0028,"brass",.0002,collide=False,n=20)

    rounded(case,(.058,.047,.019),(.013,.011,.0015),.0013,"gasket",FRONT,.00024)
    plug = r.body("stage_readout_end_plug",(.058,.063,.019),FRONT,
                  parent=case.name,mass=.004,terminal=("stage_readout","end"))
    plug.box((0,0,.0075),(.013,.011,.015),"gasket",.0013)
    rounded(plug,(0,0,.015),(.011,.008,.00028),.0011,"black")
    for x in (-.00381,-.00127,.00127,.00381):
        for y in (-.00127,.00127):
            ring(case,(.058+x,.04783,.019+y),.00081,.00055,.00018,"brass",FRONT,20)
            plug.cyl((x,y,.01518),.00054,.00017,"brass",.00007,collide=False,n=20)


def _sample_remote(r):
    """Clamshell hand unit with the silver bezel and jog keys in photo 296."""
    r.hide_geoms.add("cryo.readout.0")
    # The plugged-in assembly weighs 284 g, including both cable ends.
    b = r.body("sample_remote",(4.012,.404,.160),.079,mass=.274)
    b.box((0,0,.015),(.147,.094,.030),None)
    b.cyl((.041,.012,.035),.014,.009,None)
    for z,w,d,h,rad,mat in ((.0062,.146,.093,.0124,.010,"maroon"),
                             (.0125,.145,.092,.003,.009,"rubber"),
                             (.0211,.147,.094,.017,.011,"maroon"),
                             (.0296,.139,.086,.0018,.008,"bezel_silver"),
                             (.0305,.129,.075,.0007,.005,"black")):
        rounded(b,(0,0,z),(w,d,h),rad,mat,bevel=min(.0027,h*.28))
    rounded(b,(-.022,0,.03091),(.075,.058,.00021),.0027,"lcd")
    rounded(b,(-.022,0,.03142),(.077,.060,.00052),.0023,"bezel_lens",bevel=.00018)
    b.text("POSITION",(-.054,.022,.03106),.0030,"backlight",align="LEFT",font="bold")
    b.text("mm",(.009,.022,.03106),.0032,"backlight",align="RIGHT")
    b.box((-.022,.0173,.03104),(.065,.00024,.000024),"icy",collide=False)
    b.text("attocube",(-.042,.0332,.03097),.004,"label",font="bold")
    b.text("POSITION SENSING",(.001,.0332,.03097),.0020,"label")
    for i,axis in enumerate("XYZ"):
        b.text(axis+"   0.000",(-.024,.0079-i*.0128,.03106),.0060,"icy",font="mono",live=True)
        x=.027+i*.0134
        rounded(b,(x,-.012,.0319),(.0108,.0086,.0026),.003,"bezel_silver",bevel=.00081)
        b.text(axis,(x,-.012,.03326),.0032,"carbon",font="bold")
    for x,legend in ((.031,"MODE"),(.05,"ZERO")):
        rounded(b,(x,-.025,.03192),(.0156,.0082,.00263),.0033,"bezel_silver",bevel=.0009)
        b.text(legend,(x,-.025,.03329),.0024,"carbon",font="bold")
    b.cyl((.041,.012,.033),.016,.0046,"gasket",.0011,collide=False,n=56)
    flutes(b,(.041,.012,.035),.014,.0067,"plastic",teeth=52)
    ring(b,(.041,.012,.038),.0131,.0057,.0014,"bezel_silver")
    for j in range(4):
        a = j*pi/2
        x,y = .041+.009*cos(a),.012+.009*sin(a)
        b.cyl((x,y,.03873),.00187,.00004,"carbon",rot=a,collide=False,n=3)
        x,y = .041+.0095*cos(a+pi/4),.012+.0095*sin(a+pi/4)
        b.box((x,y,.03875),(.0076,.00048,.00008),"black",rot=a+pi/4,collide=False)
    b.cyl((.041,.012,.0384),.0053,.0022,"bezel_silver",.00072,collide=False)
    b.text("SET",(.041,.012,.03957),.00225,"carbon",font="bold")
    b.text("JOG",(.041,.0317,.03098),.0024)
    for side in (-1,1):
        for dx in (-.056,.055):
            head(b,(dx,side*.0458,.006),.00146,FRONT)
    # Flush barrel jack and inset slide switch visible from the aisle.
    ring(b,(.004,-.047,.021),.0048,.0031,.0016,"silver",FRONT)
    b.cyl((.004,-.04715,.021),.0033,.00052,"gasket",rot=FRONT,collide=False)
    b.cyl((.004,-.04751,.021),.00086,.00061,"brass",.00028,FRONT,False)
    rounded(b,(.036,-.0472,.021),(.0225,.0086,.0011),.0037,"bezel_silver",FRONT,.00035)
    rounded(b,(.036,-.04776,.021),(.0184,.0045,.00046),.00165,"black",FRONT)
    b.box((.039,-.0485,.021),(.009,.0015,.0035),"ivory",.00058,collide=False)
    b.text("DC     IN",(.004,-.04691,.0066),.0020,"label",FRONT)
    b.text("0            I",(.036,-.04691,.0066),.0020,"label",FRONT)
    _remote_plugs(r,b)


def _atto_stage(r):
    b=r.body("probe_fittings",parent="@cryo.cover")
    b.cyl((.046,-.046,-.107),.0045,.0067,"black",.00031,collide=False)
    ring(b,(0,0,.209),.0274,.0268,.0014,"black")
    ring(b,(0,0,.232),.0275,.0268,.0016,"silver")
    for i in range(28):
        a=2*pi*i/28
        b.cyl((.02697*cos(a),.02697*sin(a),.222),.00047,.016,"laser_red",
              collide=False,n=6)
    b.cyl((0,0,.236),.018,.0011,"oxide",.0004,collide=False)
    b.text("DET.  01",(0,0,.23672),.0042,"paper",rot=pi)
    for i in range(3):
        a=2*pi*i/3
        head(b,(.014*cos(a),.014*sin(a),.23654),.0014)
    _sample_remote(r)
    for name in ("DRY","SU"):
        side = r.body(name+"_corner_trim",parent="@cryo.shell_"+name)
        d=.64 if name=="DRY" else .476
        # Flush access screws and folded return along the bottom sill.
        for s in (-1,1):
            side.box((0,s*(d/2+.00014),-.964),(.568,.0012,.061),"charcoal",
                     .0003,collide=False)
            for xx in (-.287,.287):
                for zz in (-.050,-.508,-.952):
                    head(side,(xx,s*(d/2+.0001),zz),.003,FRONT)
        if name=="DRY":
            # Receiver for the orange lead from the sensor atop the cabinet.
            side.cyl((-.123,.322,-.967),.007,.003,"steel",.00032,BACK,False,n=6)
            flutes(side,(-.123,.325,-.967),.0059,.004,"silver",BACK,teeth=24)
            side.cyl((-.123,.329,-.967),.0034,.005,"rubber",.00048,BACK,False)
            side.text("SENSOR",(-.123,.321,-.949),.0038,"label",BACK)
    b = r.body("board_mark",parent="@board.root")
    sticker(b,(.205,-.32530,-.012),.081,.0215,rot=(pi/2,.014,0))
    b.text("METRIC",(.205,-.32541,-.012),.013,"carbon",(pi/2,.014,0),font="bold")
    tape(b,-.320,-.325,0,"tape",-.164,width=.036,drop=.018,top=.012)
    side = r.body("tmc_mark",parent="@table.root")
    side.text("TMC",(1.7504,-.843,-.053),.035,"blue",rot=(pi/2,0,pi/2),font="bold")


def _piezo(r):
    """Keyed TEC supply under the shield at the exposed table end (photo 293)."""
    b=r.body("temperature_driver",(3.03,.158,0),.032,mass=.913)
    b.box((0,0,.062),(.216,.211,.124),"anodized",.003)
    b.box((0,-.1056,.063),(.208,.001,.115),"plastic",.00045,collide=False)
    b.box((0,-.10615,.015),(.207,.0002,.016),"laser_red",collide=False)
    b.text("TEMPERATURE CONTROL",(.051,-.10638,.015),.00291,"label",FRONT,font="bold")
    b.text("TEC  3002",(0,-.10624,.1153),.003,"label",FRONT)
    rounded(b,(-.009,-.107,.081),(.092,.031,.0024),.002,"gasket",FRONT,.00068)
    led_digits(b,"-0.01",(-.009,-.10832,.081),.023,FRONT)
    rounded(b,(-.009,-.109,.081),(.087,.027,.0012),.0016,"red_window",FRONT,.00027)
    sticker(b,(-.030,-.10643,.10493),.126,.0138,"warning",(pi/2,.011,0))
    b.text("EMERGENCY STOP",(-.030,-.10652,.105),.007,"carbon",(pi/2,.011,0))
    for x in (-.098,.098):
        for z in (.015,.112):
            head(b,(x,-.10627,z),.00242,FRONT)
    b.cyl((-.084,-.108,.082),.0124,.0045,"gasket",.0011,FRONT,False)
    ring(b,(-.084,-.110,.082),.0105,.0092,.0034,"steel",FRONT)
    b.cyl((-.084,-.113,.082),.0093,.0065,"red",.0018,FRONT,False)
    b.box((-.084,-.108,.041),(.019,.0037,.025),"black",.0013,collide=False)
    b.box((-.084,-.111,.04),(.0137,.005,.020),"laser_red",.0011,rot=(-.22,0,0),collide=False)
    b.text("I\nO",(-.084,-.11372,.0407),.0049,"label",(pi/2-.22,0,0))
    b.text("POWER",(-.084,-.10622,.057),.0023,"label",FRONT)
    for i,legend in enumerate(("READY", "TEMP", "OUT")):
        x = -.043+.033*i
        b.cyl((x,-.1077,.040),.0046,.0036,"silver",.00032,FRONT,False)
        b.cyl((x,-.1097,.040),.0036,.0014,"gasket",rot=FRONT,collide=False)
        b.sphere((x,-.1101,.040),.0024,"ledamber" if i==0 else "black",collide=False)
        b.text(legend,(x,-.10629,.050),.00245,"label",FRONT)
    # Ten-turn dial with mechanical turns counter and independently keyed output.
    x=.071
    b.cyl((x,-.111,.082),.0163,.0103,"silver",.001,FRONT,False,n=48)
    b.cyl((x,-.116,.082),.0145,.0011,"ivory",.00027,FRONT,False,n=48)
    scale(b,(x,-.11662,.082),.0134,.7*pi,2.28*pi,36,"carbon",FRONT,every=4)
    flutes(b,(x,-.121,.082),.0083,.0105,"black",FRONT,teeth=25)
    b.box((x,-.11661,.0934),(.006,.00025,.0041),"gasket",collide=False)
    b.text("0",(x,-.11681,.0934),.0028,"label",FRONT,font="mono")
    b.text("SET  TEMP",(x,-.1064,.105),.003,"label",FRONT)
    b.cyl((x,-.109,.041),.0101,.0056,"chrome",.00064,FRONT,False)
    ring(b,(x,-.112,.041),.008,.0074,.00062,"oxide",FRONT)
    b.text("OFF         ON",(x,-.10632,.056),.0027,"label",FRONT)
    b.box((x,-.119,.041),(.0015,.016,.007),"brass",.00047,collide=False)
    rounded(b,(x,-.128,.041),(.015,.017,.0027),.004,"silver",(0,pi/2,0),.00047)
    for d in (0,.0012):
        ring(b,(x,-.133-d,.025),.0137,.0127,.00125,"chrome",(pi/2,.15,-.312))
    for j in range(14):
        b.box((-.108, .092-.0089*j,.078),(.00031,.00433,.047),"gasket",collide=False)
    inventory(b,(.044,.068,.12432),"TEC  3002",.057)


def _atto_bench(r):
    _atto_stage(r)
    _hex_stand(r)
    _piezo(r)
    for j,(x,y,t) in enumerate(((.567,.799,2.451),(.638,.653,2.773),
                                (2.253,.748,.592),(1.897,.742,-1.108),
                                (.488,1.359,.771),(.351,1.602,-1.244),
                                (1.697,1.144,1.849))):
        spare_mount(r,"spare_mirror_"+str(j),(x,y,0),t,.147-.011*(j%3))
    _tape_roll(r,(3.319,.306,0),"tape")
    lens_case(r,"case_473",(3.333,.197,0),.123)
    lens_case(r,"case_532",(2.38,.857,0),-.071)
    hex_key(r,"spare_allen",(3.404,.237,0),1.331,.092)
    hardware_box(r,"stage_kit",(1.796,.882,0),.249)
    driver(r,"optical_driver",(3.252,.223,0),1.862,"yellow")
    marker(r,"tip_marker",(3.28,.103,0),-.30)
    _cover(r,"bench_cover",(.774,1.58,0),(.368,.50,.238))
    shipping_box(r,"box_adapters",(.387,1.893,0),(.251,.151,.11),"ADAPTERS",-.402)
    shipping_box(r,"replacements",(1.033,.221,r.floor),(.442,.52,.386),"THORLABS",.191)


def _spectrograph(r, name):
    base = "@"+name+"."
    is_streak = name=="streak"
    b = r.body(name+"_labels",parent=base+"cover")
    _warning(b,(-.267,-.218,.1123),.063)
    inventory(b,(-.034,-.134,.1123),"STRK  486" if is_streak else "CCD   5970",.052)
    sticker(b,(-.047,-.186,.11224),.082,.023,"tape",.107)
    write(b,"TIME" if is_streak else "1200 BLZ",(-.047,-.186,.11236),.009,.093)
    b = r.body(name+"_panels",parent=base+"root")
    for y in (-.103,-.065,-.242):
        for z in (.076,-.069):
            head(b,(-.319,y,z),.0031,(0,pi/2,0))
    inventory(b,(-.31923,-.064,.023),"MS  1238",.062,rot=(pi/2,.013,-pi/2))
    for x in (-.303,-.063,.037):
        for z in (-.064,.079):
            head(b,(x,-.00843,z),.0032,BACK)
    b.box((-.137,-.00849,.095),(.351,.00062,.0011),"charcoal",collide=False)
    b.box((-.139,-.27758,.041),(.237,.0012,.088),"oxide",.00054,collide=False)
    for x in (-.245,-.035):
        for z in (.005,.076):
            head(b,(x,-.2782,z),.0026,FRONT)
    inventory(b,(-.200,-.27843,.013),"HG  31",.056,rot=FRONT)
    b.text("REMOTE   •   USB",(-.169,-.27846,.061),.0038,"label",FRONT)
    for x in (-.191,-.150):
        rounded(b,(x,-.280,.044),(.018,.009,.004),.0018,"silver",FRONT)
        rounded(b,(x,-.282,.044),(.015,.0069,.00047),.0012,"black",FRONT)
    # The slit thimble rotates 720°/mm. Each of its 50 graduations
    # represents 10 µm and travels with the original driven shell.
    scale_body = r.body(name+"_vernier",parent=base+"slit_knurl")
    ring(scale_body,(0,0,.0026),.00842,.0079,.0053,"bezel_silver")
    for i in range(50):
        a = pi/2-i*pi/25
        x,y = .00848*cos(a),.00848*sin(a)
        h = .0019 if i%5==0 else .00094
        scale_body.box((x,y,h/2+.0003),(.000035,.00014,h),"carbon",rot=a,collide=False)
        if i%5==0:
            scale_body.text(str(i),(x,y,.00364),.00161,"carbon",
                            (pi/2,0,a+pi/2),font="mono")
    b = r.body(name+"_fiducial",parent=base+"micrometer")
    b.box((0,.00702,.012),(.00039,.000046,.009),"label",collide=False)
    b.box((0,.00561,.018),(.00029,.000041,.003),"carbon",collide=False)
    if is_streak:
        # Louvered sweep-module cover, gate inputs and relay tube in photo 293.
        b = r.body("sweep_case",parent=base+"direct_detector")
        side=(pi/2,0,-pi/2)
        rounded(b,(-.1205,-.215,.012),(.133,.101,.007),.0045,"cream",side,.0014)
        b.text("SYNCHROSCAN    SWEEP",(-.12421,-.215,-.011),.0041,"charcoal",side)
        for y in (-.163,-.265):
            head(b,(-.1241,y,.01),.00247,side)
        for j in range(17):
            b.box((-.12046,-.16-.0065*j,.06258),(.0043,.0029,.00024),
                  "gasket",rot=.28,collide=False)
        for z,legend in ((.031,"TRIG"),(.008,"EXT"),(-.015,"SYNC")):
            ring(b,(-.121,-.295,z),.00688,.0058,.0053,"steel",side)
            b.text(legend,(-.1171,-.295,z+.009),.0024,"charcoal",side)
        for y in (-.116,-.324):
            for z in (-.079,.115):
                head(b,(-.109,y,z),.0036,side)
        inventory(b,(-.037,-.302,.13226),"HAM  0846",.083,rot=.013)
        sticker(b,(-.10927,-.246,-.076),.059,.027,"thermal",side)
        write(b,"GATE",(-.10941,-.246,-.076),.0095,side)
        for y in (-.082,-.071,-.055):
            ring(b,(0,y,0),.0484,.0467,.0017,"anodized",BACK)


def install_hardware(r, spec):
    for name in ("spec",) if r.name=="montana" else ("spec","streak"):
        _spectrograph(r,name)
    _baffle_hardware(r,spec)
    _sleeves(r,spec)
    if r.name=="montana":
        _montana_bench(r)
    else:
        _atto_bench(r)
