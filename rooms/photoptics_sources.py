"""The laser end of IMG_2165 and IMG_2172, scaled against the tap pattern."""
from math import cos,pi,sin

from .fabrication_props import ring
from .optical_bench import _warning
from .optical_equipment import head, tape
from .optical_trim import flutes, inventory, rounded, triangle
from .photoptics_board import PITCH
from .photoptics_mounts import holder
from .photoptics_table import HEIGHT, LAUNCH
from .props import FRONT,BACK
from .scene import rotation


DENSITIES = (0.,.1,.3,.5,1.,2.)
WHEEL_PITCH = .034
HEAD_HEIGHT = .0508


def fixed_optic(b,at,rot,finish="protected_silver"):
    """Short kinematic housing, datum on the upstream reflecting surface."""
    axes = rotation(rot)
    def p(dx,dy,dz):
        return at+axes@(dx,dy,dz)
    # In this frame Z is the optical axis, positive towards the incident beam.
    rounded(b,p(0,0,-.0065),(.041,.042,.0112),.0037,"black_al",rot,.00058)
    b.box(p(0,0,-.009),(.041,.042,.018),None,rot=rot)
    b.cyl(p(0,0,-.0007),.01267,.0014,finish,.00009,rot,False,n=72)
    ring(b,p(0,0,.00035),.0149,.0115,.003,"anodized",rot,56)
    b.text("THORLABS",p(0,.0176,-.00086),.00226,"label",rot,font="bold")
    for x,y in ((-.016,.016),(-.016,-.016),(.016,-.016)):
        head(b,p(x,y,-.00045),.00225,rot)
    for x,y in ((-.016,.016),(.016,-.016)):
        b.cyl(p(x,y,-.021),.0026,.023,"silver",.00024,rot,False,n=20)
        flutes(b,p(x,y,-.031),.0057,.0087,"post_chrome",rot,teeth=18)
        b.cyl(p(x,y,-.03544),.00464,.00036,"oxide",.00017,rot,False,n=28)
        b.cyl(p(x,y,-.03565),.00195,.00011,"black",rot=rot,collide=False,n=6)


def wheel(r,name,at):
    """Six bored cells on one scalloped wheel, white OD stickers and retaining rings."""
    frame = r.body(name+"_stand",at,pi)
    holder(frame,HEIGHT-.024,foot=pi)
    frame.box((0,.009,HEIGHT-.02),(.077,.015,.008),"black_al",.0012)
    frame.box((-.031,.009,HEIGHT+.011),(.009,.011,.062),"anodized",.0012)
    frame.box((-.012,.009,HEIGHT+.034),(.043,.011,.016),"black_al",.001)
    frame.text("FW1A",(.023,.00136,HEIGHT-.020),.00381,"label",FRONT)
    rim = r.body(name,(0,0,HEIGHT+WHEEL_PITCH),mass=.143,parent=frame.name,
                 joint=dict(type="hinge",axis=(0,-1,0),range=(-pi,pi),damping=.002,
                            frictionloss=.012))
    rim.cyl((0,-.0077,0),.0535,.009,None,rot=FRONT)
    rim.cyl((0,-.0077,0),.021,.0087,"black_al",.0008,FRONT,False,n=48)
    flutes(rim,(0,-.0173,0),.013,.011,"black",FRONT,teeth=32)
    rim.cyl((0,-.0228,0),.0112,.00095,"anodized",.00042,FRONT,False)
    head(rim,(0,-.02335,0),.0045,FRONT)
    for i,density in enumerate(DENSITIES):
        theta = i*pi/3
        x,z = -WHEEL_PITCH*sin(theta),-WHEEL_PITCH*cos(theta)
        ring(rim,(x,-.0077,z),.01957,.01269,.0088,"black_al",FRONT,56)
        ring(rim,(x,-.0118,z),.01269,.0115,.0011,"anodized",FRONT,64)
        if density:
            finish = "ND"+str(i)
            r.material(finish,("c0a99e","8d6f65","927b7b","705c65","493742")[i-1],
                       .27,.035,"glass",transmission=10.**(-density))
            rim.cyl((x,-.008,z),.01266,.0037,finish,.00032,FRONT,False,n=52)
        elif name=="vis_wheel":
            rim.cyl((x,-.008,z),.01266,.0037,"waveplate_glass",.00032,FRONT,False,n=52)
        proportional = .50
        field = (x*proportional,-.01215,z*proportional)
        rot = (pi/2,theta,0)
        rim.box(field,(.014,.0053,.00012),"paper",rot=rot,collide=False)
        label = f"{density:.1f}" if density or name=="vis_wheel" else "OPEN"
        rim.text(label,(field[0],-.01224,field[2]),.00317,"black",rot,font="mono")
        for sign in (-1,1):
            rim.box((x+sign*.0121,-.01236,z),(.00117,.00005,.0011),"black",collide=False)


def jds(r):
    """Small fanless Uniphase head, perforated base and separate black controller."""
    b = r.body("laser",(44*PITCH,22*PITCH,0),pi/2)
    b.box((0,0,.0064),(.125,.153,.0128),"black_al",.0016)
    for s in (-1,1):
        for j in range(-5,6):
            x,y = .0508*s,.0127*j
            ring(b,(x,y,.0129),.00336,.00265,.00043,"steel",segments=24)
            b.cyl((x,y,.01289),.00265,.000064,"black",collide=False,n=24)
            if abs(j)==4:
                head(b,(x,y,.0145),.0051)
    b.box((0,0,.02255),(.084,.138,.0195),"black_al",.00077)
    b.box((0,0,HEAD_HEIGHT),(.069,.121,.037),"black_al",.0016)
    b.box((0,0,HEAD_HEIGHT+.021),(.069,.122,.006),"anodized",.00058)
    for j in range(13):
        b.box((0,(j-6)*.00967,HEAD_HEIGHT+.040),(.067,.0027,.033),
              "anodized",.00032,collide=False)
    b.box((0,0,HEAD_HEIGHT+.039),(.067,.119,.031),None)
    for sign in (-1,1):
        rot = (pi/2,0,sign*pi/2)
        b.text("JDS Uniphase",(sign*.03456,0,HEAD_HEIGHT+.002),.0078,
               "brightprint",rot,font="bold")
        b.text("CW   /   532 nm",(sign*.03456,0,HEAD_HEIGHT-.009),.0036,"label",rot)
        for y in (-.052,.052):
            head(b,(sign*.03452,y,HEAD_HEIGHT),.0022,rot)
    b.lathe((0,-.06,HEAD_HEIGHT),[(.004,0),(.012,0),(.012,.003),(.008,.003),
                              (.008,.011),(.004,.011)],"black_al",FRONT,n=48)
    b.cyl((0,-.0645,HEAD_HEIGHT),.004,.001,"waveplate_glass",rot=FRONT,collide=False)
    b.box((0,.061,HEAD_HEIGHT),(.033,.002,.015),"silver",.00055,collide=False)
    driver = r.body("jds_controller",(52*PITCH,.737,0),-.047,mass=1.12)
    driver.box((0,0,.039),(.164,.132,.078),"black_al",.003)
    driver.text("JDS Uniphase",(.017,0,.0781),.0098,"brightprint",rot=pi/2,font="bold")
    driver.text("SHG    PWR",(-.038,0,.0781),.0044,"label",rot=pi/2)
    for x in (-.074,.074):
        for y in (-.058,.058):
            head(driver,(x,y,.078),.0032)
    for x in (-.021,-.019):
        driver.box((x,0,.07808),(.00047,.108,.000066),"silver",collide=False)
    driver.box((-.0823,0,.036),(.0024,.032,.014),"silver",.00056,collide=False)
    driver.box((0,.0662,.031),(.032,.0024,.014),"silver",.00056,collide=False)


def chameleon(r):
    r.material("laser_case","524f48",.33,.475,"powder")
    configs = (("chameleon",2.631,.608,.305,.172),
               ("compact_opo",2.174,.223,.451,.185),
               ("vis",1.89,.330,.45,.185))
    for key,x,w,d,h in configs:
        y = .664 if key=="chameleon" else .6277
        b = r.body(key,(x,y,0))
        b.box((0,0,h/2+.006),(w,d,h-.028),"laser_case",.0042)
        b.box((0,0,h-.004),(w+.002,d+.003,.008),"laser_case",.00145)
        for sx in (-1,1):
            for sy in (-1,1):
                px,py = sx*(w/2-.021),sy*(d/2-.034)
                b.cyl((px,py,.012),.015,.024,"black_al",.0012)
                for z in (.028,h-.014):
                    head(b,(px,sy*d/2,z),.00385,FRONT)
                head(b,(px,py,h),.00275)
        b.box((-w/2,0,h/2+.011),(.006,d-.012,h-.026),"anodized",.0014,collide=False)
        if key=="chameleon":
            b.text("COHERENT",(.13,-.096,h+.00012),.018,"brightprint",rot=pi,font="bold")
            b.text("Chameleon",(-.195,d/2+.0001,.132),.015,"label",BACK,font="bold")
            triangle(b,(.208,d/2+.00012,.133),.041,rot=BACK)
            triangle(b,(-.268,.07,h+.00015),.051,rot=pi/2)
            ring(b,(-w/2,-.043,.139),.025,.012,.014,"black_al",(0,-pi/2,0))
            b.box((w/2+.001,0,.043),(.002,.029,.019),"black",.001,collide=False)
        elif key=="compact_opo":
            b.text("Compact OPO",(-.035,-.171,h+.0001),.014,"brightprint",rot=pi,font="bold")
            b.text("APE",(.067,-.169,h+.0001),.021,"brightprint",rot=pi,font="bold")
            b.text("COHERENT",(.013,.184,h+.0001),.014,"brightprint",rot=pi,font="bold")
            _warning(b,(-.029,.118,h+.0002),.105)
            tape(b,.012,-d/2,h,"red",-.16,width=.025,drop=.045,top=.04)
        else:
            b.text("VIS",(-.098,-.176,h+.00011),.018,"brightprint",rot=pi,font="bold")
            inventory(b,(-.042,.097,h+.00014),"APE VIS",.122,mat="warning",rot=pi)
            label = r.body("vis_notice",(-.008,.111,h+.000256),pi-.104,parent=b.name)
            _warning(label,(0,0,.000045),.109)
            for j in range(3):
                u,v = -.052+.055*(j-1), .006-.010*j
                ring(b,(u,v,h+.004),.016,.0115,.008,"black_al")
                b.cyl((u,v,h+.002),.01155,.003,"optic" if j==1 else "nd_glass",
                      .00025,collide=False)
            for i in (-1,0,1):
                at = (-.169,.0835+i*.051,HEIGHT)
                ring(b,at,.015,.009,.0047,"black_al",(0,-pi/2,0))
                b.cyl(at,.009,.004,"nd_glass",.00035,(0,-pi/2,0),False)
    # The pale control terminal rests on the pump case, tilted towards
    # the access aisle. Its dark screen is visible in the first video frame.
    screen = r.body("pump_console",(2.521,.658,.172),pi-.042,mass=.761)
    screen.box((0,0,.012),(.158,.083,.024),"black",.006)
    pivot = (0,0,.083)
    rot = (.61,0,0)
    normal = rotation(rot)[:,2]
    screen.box(pivot,(.248,.188,.028),None,rot=rot)
    rounded(screen,pivot,(.248,.188,.028),.013,"white",rot,.0034)
    rounded(screen,pivot+normal*.014,(.218,.158,.001),.006,"charcoal",rot)
    screen.box(pivot+normal*.0146,(.187,.134,.00081),"nd_glass",.0003,rot=rot,collide=False)


def sources(r):
    jds(r)
    chameleon(r)
    # The low finned head needs a two-mirror lift to reach the working row.
    fold = r.body("jds_fold",(51*PITCH,22*PITCH,0))
    holder(fold,HEIGHT+.002,y=.038,foot=.65)
    fold.box((0,.026,HEAD_HEIGHT-.004),(.023,.018,.012),"black_al",.001)
    fold.box((0,.028,HEIGHT),(.023,.026,.012),"black_al",.001)
    fixed_optic(fold,(0,0,HEAD_HEIGHT),(0,-pi/4,0))
    fixed_optic(fold,(0,0,HEIGHT),(3*pi/4,0,0))
    for name,x,y,angle in (("vis_fold",65,28,pi/4),("vis_relay",65,13,-3*pi/4)):
        b = r.body(name,(x*PITCH,y*PITCH,0),angle)
        holder(b,HEIGHT-.021,y=.011,foot=pi/2)
        fixed_optic(b,(0,0,HEIGHT),FRONT)
    wheel(r,"nd_wheel",(51*PITCH,19.66*PITCH,0))
    wheel(r,"vis_wheel",(65*PITCH,24*PITCH,0))
    base = r.body("selector_rail",(51*PITCH,LAUNCH,0))
    base.box((0,-.021,.008),(.085,.102,.016),"anodized",.001)
    for x in (-.025,.025):
        base.rod((x,-.064,.020),(x,.018,.020),.004,"post_chrome",False)
    slide = r.body("source_select",(0,0,.023),parent=base.name,mass=.317,
                   joint=dict(type="slide",axis=(0,-1,0),range=(0.,.048),
                              frictionloss=1.45,damping=1.7))
    slide.box((0,0,.006),(.063,.039,.012),"black_al",.0016)
    slide.cyl((0,0,.053),.009,.084,"post_chrome",.00094)
    fixed_optic(slide,(0,0,HEIGHT-.023),(pi/2,0,-3*pi/4))
    flutes(slide,(-.043,0,.011),.009,.019,"silver",(0,pi/2,0),32)
    slide.cyl((-.042,0,.011),.0088,.022,None,rot=(0,pi/2,0))
    inventory(base,(.035,-.022,.0161),"VIS  /  SHG",.064,rot=pi/2)
