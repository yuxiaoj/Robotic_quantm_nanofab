"""Work surfaces, instrumentation and loose supplies for the handling stations."""
from math import cos, pi, sin, tau

import numpy as np

from . import fabrication_props as stock
from . import microscopy_props as tools
from .fabrication_pen import handwrite
from .fabrication_stock import tissues
from .microscopy_details import plugged_lead
from .props import BACK, FRONT, keyboard, monitor, mouse, screw, tower
from .scene import rotation


def palette(r):
    r.material("case_enamel_white", "e6e5db", .09, .349, "paint")
    r.material("laminated_pp", "dee3e3", .01, .34)
    r.material("inox", "babbba", .93, .31, "brushed")
    r.material("cowl_pp", "d3dadc", .02, .29)
    r.material("navy_pp", "1e2b51", .01, .30)
    r.material("mould_blue", "437dc0", .01, .255)
    r.material("clear_pc", "fffdf9", 0., .043, "glass", transmission=1.)
    r.material("film", "fffdee", 0., .112, "glass", transmission=.977)
    r.material("amber_pc", "ec9622", 0., .056, "glass", transmission=.97)
    r.material("glazed", "f2edde", 0., .14, "flat")
    r.material("epoxy", "282930", .09, .362)
    r.material("silicon", "9996af", 1., .073, "flat")
    r.material("lap", "929496", .96, .223, "flat")
    r.material("polymer", "efefeb", 0., .275, transmission=.26)
    r.material("stop_red", "b42429", 0., .21)
    r.material("visor_trim", "262957", 0., .287)
    r.material("wall_label", "f6f2de", 0., .53, "paper")
    r.material("event_log", "b9e4ec", 0., .26, "flat", emission=.49)
    r.material("panel_glow", "e6faff", 0., .29, "flat", emission=5.)
    r.material("cable_blue", "236db2", 0., .33, "rubber")


def cabinet(r, name, x, width, front, back, finish, drawers=False):
    """Closed base cabinet with inset plinth.  Top datum coincides with z=0."""
    b = r.body(name, (x, front, 0))
    d = back - front
    h = -r.floor
    b.box((0,d/2,-.016), (width,d,.032), finish, .002)
    b.box((0,d/2+.035,-h+.057), (width-.088,d-.097,.114), "inox", .0026)
    b.box((0,d/2,-h+.125), (width-.011,d-.025,.024), finish, .0011)
    for s in (-1,1):
        b.box((s*(width/2-.016),d/2+.012,.047-h/2),
              (.021,d-.04,h-.164),finish,.0018)
    b.box((0,d-.019,.047-h/2), (width-.05,.019,h-.164),finish,.0013)
    if drawers:
        heights = (.146,.213,h-.548)
        top = -.042
        for i, height in enumerate(heights, 1):
            drawer = r.body(name+"_drawer_"+str(i), (0,.008,top),
                            mass=4.1, parent=name, joint=dict(type="slide", axis=(0,-1,0),
                            range=(0,.453), damping=6., frictionloss=2.4))
            w = width-.091
            drawer.box((0,0,-height/2),(width-.018,.018,height),finish,.002)
            drawer.box((0,.266,-height+.022),(w,.521,.016),"laminated_pp",.001)
            for side in (-1,1):
                drawer.box((side*(w/2-.006),.268,-height/2),
                           (.012,.524,height-.03),"laminated_pp",.001)
            drawer.box((0,.529,-height/2),(w,.013,height-.03),"laminated_pp",.001)
            handle(drawer, -.009,-.047,.184)
            top -= height+.004
        return
    for s in (-1,1):
        center = s*(width-.014)/4
        b.box((center,.012,.050-h/2),((width-.022)/2,.022,h-.184),finish,.0028)
        # Removable service covers are held by quarter-turn cam catches.
        for dx in (-.185,.185):
            for z in (-.084,-h+.189):
                pos = (center+dx*width,-.0004,z)
                b.cyl(pos,.008,.003,"steel",.00052,FRONT,False)
                b.box((pos[0],-.0021,z),(.008,.00025,.0012),"black",collide=False)
    for x in np.linspace(-.132,.132,19):
        b.box((x+.244,.00066,-.557),(.0064,.00064,.12),"graphite_inset",
              .00032,collide=False)
    r.material("graphite_inset","1c1d1e",rough=.55)
    b.box((-.252,.00060,-.412),(.130,.0008,.067),"paper",.00028,collide=False)
    b.text("SERVICE ACCESS",(-.252,.00013,-.398),.008,"black",FRONT,font="bold")
    b.text("AUTHORIZED PERSONNEL",(-.252,.00013,-.42),.0053,"black",FRONT)


def handle(b, y, z, length):
    for s in (-1,1):
        x = s*(length/2-.007)
        b.rod((x,y,z), (x,y-.033,z), .007, "chrome")
    b.cyl((0,y-.033,z),.007, length, "inox", .0017, (0,pi/2,0))


def plug(r, wire, end, host, socket, *, rear=False, ac=False):
    """Detachable moulding, contact shell and strain relief on a moving link."""
    axis = BACK if rear else FRONT
    length = .039 if ac else .03
    tip = np.asarray(socket) + rotation(axis) @ (0,0,length)
    b = r.body(wire+"_"+end+"_plug",tip,axis,mass=.021 if ac else .009,
               terminal=(wire,end),parent=host.name)
    w,h = (.023,.018) if ac else (.016,.0092)
    head = length-.011
    b.box((0,0,-length+head/2),(w,h,head),"rubber",.0016)
    b.cyl((0,0,-.0055),h*.37,.0111,"rubber",.0005)
    for j in range(4):
        b.cyl((0,0,-.0019-.0024*j),h*(.41+.016*j),.0011,
              "plastic",.00028,collide=False)
    if ac:
        for x in (-.006,.006):
            b.box((x,0,-length-.005),(.0016,.005,.010),"silver",.0003,collide=False)
    else:
        b.box((0,0,-length-.003),(.0105,.003,.0062),"silver",.00061,collide=False)
        b.box((0,0,-length-.0061),(.0091,.0016,.00044),"black",.0002,collide=False)
    return host.point(tip)


def workstation(r):
    from .handling_screen import readout_overlay

    cabinet(r,"workstation",.92,.799,-.316,.607,"case_enamel_white",drawers=True)
    pc = tower(r,"computer",(1.212,.149,0.))
    keyboard(r,"keyboard",(.795,-.154,0),.022,compact=False)
    mouse(r,"mouse",(1.115,-.187,0),-.144)
    sockets = r.body("bench_outlets",(.95,.569,0))
    sockets.box((0,0,.078),(.498,.056,.15),"aluminum",.0021)
    for i in range(6):
        x = .079*(i-2)
        sockets.box((x,-.030,.078),(.069,.004,.066),"ivory",.0013,collide=False)
        sockets.box((x,-.032,.078),(.036,.004,.029),"white",.002,collide=False)
        screw(sockets,(x,-.032,.104),.0017,-1)
        for s in (-1,1):
            sockets.box((x+s*.006,-.0341,.082),(.0016,.0002,.0061),
                        "black",collide=False)
        sockets.cyl((x,-.0341,.071),.0025,.00035,"black",rot=FRONT,collide=False)
    sockets.box((-.214,-.030,.077),(.029,.006,.046),"black",.0019)
    sockets.box((-.214,-.035,.077),(.018,.006,.031),"stop_red",.0021,collide=False)
    pc.box((.028,.188,.351),(.029,.004,.022),"plastic",.001,collide=False)
    name = "computer_power"
    a = plug(r,name,"start",pc,(.028,.191,.351),rear=True,ac=True)
    b = plug(r,name,"end",sockets,(.079,-.0345,.082),ac=True)
    plugged_lead(r,name,[a,(1.24,.446,.259),(1.202,.461,.026),
                         (1.071,.401,.010),b],.0034,pc.name,sockets.name,step=.045)
    name = "display_link"
    if r.name=="wafer":
        # The cleanroom photo shows a service loop beside an overhead LCD.
        w,h = .518,.169
        panel = monitor(r,"display",(.035,.046,.663),w,-.017,r.name,h,wall=True,
                        ports=("DP","USB-C","HDMI"))
        panel.mass = 4.12
        panel.joint = dict(type="hinge",pos=(0,.056,h),axis=(0,0,1),
                           range=(-.31,.31),frictionloss=.43,damping=.21)
        route = [(.208,.125,.528),(.329,.130,.456),(.405,.130,.483),
                 (.449,.130,.484),(.539,.110,.395),(.656,.104,.045),
                 (.787,.269,.015),(.954,.407,.008),(1.137,.405,.071)]
    else:
        w,h = .548,.307
        panel = monitor(r,"display",(.824,.211,0),w,-.094,r.name,h,
                        ports=("USB-C","DP","HDMI"))
        route = [(.967,.363,.195),(1.015,.368,.033),
                 (1.054,.409,.030),(1.146,.432,.114)]
    port = .093 if r.name=="wafer" else .070
    a = plug(r,name,"start",panel,(port,.0353,h-.045),rear=True)
    b = plug(r,name,"end",pc,(-.055,.19,.220),rear=True)
    plugged_lead(r,name,[a,*route,b],.003, panel.name,pc.name,step=.048,end_axis=(0,1,0))
    r.powered["display_"+r.name] = ("display_link","computer_power")
    readout_overlay(r,panel,w-.013,h+.005)


def wash(r,pos):
    tools.wash_bottle(r,pos)
    b = r.bodies["wash_bottle"]
    label = lambda u,v: (.0308*sin(2*u),-.0308*cos(2*u),.062+.032*v)
    vertices = []
    for u in np.linspace(-.5,.5,48):
        vertices.extend((label(u,-.5),label(u,.5)))
    b.mesh(vertices,[(i,i+2,i+3,i+1) for i in range(0,94,2)],"wall_label",smooth=True)
    handwrite(b,"DI",.011,"sample_ink",lambda u,v: (.03086*sin(u/.031),
              -.03086*cos(u/.031),.064+v),tilt=.08)


def spatula(r,name,pos,yaw):
    b = r.body(name,pos,yaw,mass=.0128)
    b.cyl((0,0,.0024),.0024,.126,"steel",.00045,(0,pi/2,0))
    b.sphere((.069,0,.0023),(.0143,.0058,.0019),"chrome")
    b.box((-.071,0,.0023),(.021,.008,.0018),"chrome",.00067)
    for x in (-.039,.038):
        b.cyl((x,0,.0024),.00245,.00065,"anodized",rot=(0,pi/2,0),collide=False)


def pinch_tool(r,pos,yaw):
    """Spring tong on its side, with graspable and independently colliding jaws."""
    frame = r.body("ptfe_forceps",pos,yaw,mass=.014,friction=.58)
    child = r.body("ptfe_jaw",parent=frame.name,mass=.009,friction=.58,
                   joint=dict(type="hinge",axis=(0,0,-1),pos=(-.068,0,.005),
                              range=(0,.151),stiffness=1.4,damping=.004,armature=.00003))
    frame.box((-.071,0,.005),(.017,.010,.010),"polymer",.002)
    for s,b in ((-1,frame),(1,child)):
        b.box((-.013,.007*s,.005),(.11,.004,.010),"polymer",.00086,rot=.077*s)
        b.box((.056,.011*s,.0048),(.031,.003,.0085),"polymer",.0008,rot=-.016*s)
        b.box((.067,.0094*s,.0048),(.015,.0014,.0064),"glazed",.00056)
        for x in np.arange(-.016,.034,.0034):
            b.box((x,(.0101+.077*x)*s,.005),(.0011,.00056,.0078),
                  "white",.00023,collide=False)
    frame.text("PTFE",(-.050,-.004,.01004),.0025,"ink_blue",-.075,font="bold")


def sample_dish(r,name,pos,radius=.042):
    """Shallow metal sample dish with an open, contact-receiving interior."""
    b = r.body(name,pos,mass=.036)
    b.cyl((0,0,.0008),radius,.0016,None)
    b.lathe((0,0,0),[(0,0),(radius-.003,0),(radius-.001,.0006),
            (radius,.003),(radius,.016),(radius+.00065,.0171),
            (radius+.00065,.018),(radius,.0185),(radius-.001,.0184),
            (radius-.0014,.0174),(radius-.0014,.003),
            (radius-.003,.0016),(0,.0016)],"inox",n=88)
    hollow_wall(b,radius-.0007,.0014,.0016,.018,14)
    return b


def hollow_wall(b,radius,wall,base,height,count):
    width = 2*radius*np.tan(pi/count)
    for a in np.arange(count)*tau/count:
        b.box((radius*cos(a),radius*sin(a),(height+base)/2),
              (wall,width,height-base),None,rot=a)


def jar(r,name,pos,yaw,label,amber=False):
    """Laboratory storage bottle with a GL45 closure, raised seam and paper band."""
    b = r.body(name,pos,yaw,mass=.277)
    b.cyl((0,0,.057),.035,.114,None)
    b.cyl((0,0,.129),.026,.045,None)
    wall=[(0,.0011),(.026,.0011),(.029,0),(.032,0),(.034,.002),
          (.035,.008),(.035,.099),(.0344,.105),(.031,.111),
          (.022,.119),(.021,.123),(.021,.139),(.0194,.139),(.0194,.124),
          (.020,.118),(.029,.110),(.0326,.105),(.03325,.098),
          (.03325,.009),(.0315,.0048),(.028,.003),(0,.003)]
    b.lathe((0,0,0),wall,"amber_pc" if amber else "glass",n=100)
    cap = "stop_red" if amber else "blue"
    b.cyl((0,0,.1368),.0255,.027,cap,.0015,collide=False,n=64)
    stock.ring(b,(0,0,.124),.0269,.021,.0024,cap,segments=64)
    stock.ring(b,(0,0,.15),.017,.0164,.0011,cap,segments=64)
    b.text("GL 45",(0,0,.15038),.0048,"navy_pp",font="bold")
    for a in np.arange(48)*tau/48:
        b.cyl((.02545*cos(a),.02545*sin(a),.138),.00052,.018,
              cap,.00026,collide=False,n=8)
    rows = []
    for a in np.linspace(-1.39,1.39,64):
        for h in (.046,.0695,.075):
            rows.append((.03507*sin(a),-.03507*cos(a),h+.0011*a))
    for j,mat in enumerate(("wall_label",cap)):
        b.mesh(rows,[(i,i+3,i+4,i+1) for i in range(j,len(rows)-3,3)],mat,True)
    handwrite(b,label,.007,"sample_ink", lambda u,v: (.03514*sin(u/.035),
              -.03514*cos(u/.035),.057+v),tilt=.051)
    for j,z in enumerate((.032,.045,.058,.071,.084)):
        x = -.03506
        b.box((x,0,z),(.00013,.005,.0007),"label",collide=False)
        b.text(str(50*(1+j)),(x,.007,z),.0025,"label",(pi/2,0,-pi/2))
    return b


def supplies(r):
    # Shared portable work area is a static steel bench. Loose objects on
    # its horizontal face are eligible for the seeded clearance test.
    cabinet(r,"sample_bench",-.921,.799,-.291,.607,"inox")
    tools.glove_box(r,(-1.164,.40,.00004),.07)
    tissues(r,(-.928,.404,.00004),-.078)
    tools.marker(r,"marker",(-1.15,-.208,0),.11)
    tools.tweezers(r,(-.662,-.184,0),.26)
    tools.carrier(r,"sample_carrier",(-.894,-.172,0),-.339,["Si  12","B3"])
    stock.die_case(r,"die_case",(-1.03,-.058,0),.273,printed=True)
    pinch_tool(r,(-.71,-.091,.00006),.251)
    stock.petri(r,"glass_tray",(-.893,.089,0),.32,marking="Si")
    if r.name=="wafer":
        tools.mini_tape(r,"kapton",(-1.15,.013,0),-.22,amber=True)
        tools.blower(r,(-.817,.279,0))
        stock.hex_key(r,"key_3mm",(-.984,.188,0),-.54)
        stock.driver(r,"bit_driver",(-1.18,.189,0),-.119)
    else:
        jar(r,"rinse_jar",(-1.185,.162,0),-.34,"RINSE")
        jar(r,"amber_jar",(-1.064,.222,0),.22,"IPA",True)
        sample_dish(r,"boat",(-1.192,-.055,0))
        spatula(r,"spatula",(-.914,-.044,0),1.03)
    wash(r,(-1.292,.247,0) if r.name=="wafer" else (-.903,.257,0))
