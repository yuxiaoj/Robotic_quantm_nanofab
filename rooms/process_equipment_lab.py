"""Drawer benches, movable workstations and plug-ended service lines."""
from math import pi, tau, cos, sin

import numpy as np

from .decals import decal, disc
from .fabrication_props import bolt, ring, label
from .fabrication_lab import wall_strip
from .props import FRONT, grille, keyboard, mouse, tower, monitor
from .scene import rotation

REAR = (-pi/2, 0, 0)
LEFT = (0,-pi/2,0)
DOWN = (pi,0,0)


def cabinet(r, name, center, front, width, color, legend):
    """Drawer runners limit each compartment to a little under full extension."""
    b = r.body(name,(center,front,r.floor))
    b.box((0,.334,.057),(width-.036,.603,.114),color,.003)
    b.box((0,.330,.123),(width,.66,.020),color,.002)
    b.box((0,.330,.844),(width,.66,.032),color,.002)
    for side in (-1,1):
        b.box((side*(width/2-.010),.330,.481),(.020,.66,.694),color,.0015)
    b.box((0,.656,.481),(width-.032,.008,.694),color,.001)
    b.box((0,.008,.809),(width-.041,.016,.037),color,.0016)
    b.cyl((0,-.002,.813),.013,.008,"steel",.0014,FRONT,False)
    b.cyl((0,-.0061,.813),.0086,.003,"chrome",.00065,FRONT,False)
    b.box((0,-.00763,.814),(.002,.00022,.009),"black",collide=False)
    x = .074-width/2
    b.box((x,-.0005,.810),(.092,.001,.031),"paper",.00036,collide=False)
    for dx in (-.034,-.025):
        b.box((x+dx,-.00106,.81),(.0067,.00012,.022),"pe_cabinet",rot=(0,.24,0),collide=False)
    label(b,"LISTA",(x+.009,-.0011,.81),.017,"black","hand")
    lower = .138
    for i, height in enumerate((.254,.148,.135,.110)):
        drawer = r.body(name+"_drawer_"+str(i+1),(0,0,lower),parent=name,mass=4,
                        joint=dict(type="slide",axis=(0,-1,0),range=(0,.542),
                                   damping=4.2,frictionloss=4.5))
        w = width-.049
        drawer.box((0,.009,height/2),(w,.017,height-.006),color,.002)
        drawer.box((0,.318,.008),(w-.027,.604,.006),"steel",.0006)
        drawer.box((0,.621,height/2),(w-.027,.003,height-.020),"aluminum",.0012)
        for s in (-1,1):
            drawer.box((s*(w/2-.012),.317,height/2),(.004,.603,height-.012),"aluminum",.00082)
            drawer.box((s*(w/2-.007),.305,.023),(.007,.576,.023),"steel",.0018,collide=False)
        # Rolled pull with a shadow gap and a protected paper index channel.
        drawer.box((0,-.011,height-.011),(w,.025,.016),"aluminum",.0035)
        drawer.box((0,-.021,height-.029),(w,.009,.031),"silver",.0022)
        drawer.box((0,-.0256,height-.028),(w-.003,.001,.019),"steel",.00036,collide=False)
        drawer.box((w/2-.084,-.0263,height-.027),(.142,.00042,.015),"paper",.00015,collide=False)
        label(drawer,legend[i],(w/2-.084,-.02658,height-.027),.008,"black","sans")
        lower += height


def workbench(r, xmin, xmax, front, back, top):
    b = r.body("process_bench")
    # Plasma and spin tasks already own the collision top. complete_model()
    # expands that one primitive and preserves the native grading names.
    length,depth = xmax-xmin,back-front
    xc,yc = (xmin+xmax)/2,(front+back)/2
    b.box((xc,yc,top-.020),(length,depth,.040),
          "pe_stainless" if r.name=="spin" else "pe_epoxy",.0038,
          collide=r.name=="door")
    b.box((xc,back-.042,r.floor+.796),(length-.056,.045,.12),"pe_shell",.002)
    for x in (xmin+.033, xmax-.033):
        for y in (front+.046,back-.044):
            b.box((x,y,r.floor+.446),(.042,.042,.828),"pe_shell",.0019)
            b.cyl((x,y,r.floor+.024),.009,.026,"steel",.0006,collide=False)
            b.cyl((x,y,r.floor+.0075),.026,.015,"rubber",.002,collide=False)
        b.box((x,yc,r.floor+.158),(.038,depth-.120,.047),"pe_shell",.002)


def socket(parent, pos, rot=REAR, kind="gas"):
    """Position of the mating face and direction (+local Z) of the boot."""
    return parent,pos,rot,kind


def terminal(r, name, side, port, radius):
    parent,pos,rot,kind = port
    # Cable points are in the original instrument frame. Terminal poses are
    # relative to the rigid body containing the socket until compiled.
    plugs = {"AC":(.029,.027,.043),"IEC":(.024,.016,.041),"DP":(.020,.009,.034),
             "DC":(.013,.011,.029),"USB":(.014,.009,.029)}
    if kind in plugs:
        w,h,length = plugs[kind]
        mass = .003 + 580*w*h*length
    else:
        length = radius * (2.5 if kind=="KF" else 4.)
        mass = .010 + 490*radius**2
    axis = rotation(rot)[:,2]
    tip = np.array(pos)+length*axis
    b = r.body(name+"_"+side+"_plug",tip,rot,parent=parent,mass=mass,terminal=(name,side))
    if kind in plugs:
        boot = .013
        b.box((0,0,-(length+boot)*.5),(w,h,length-boot),"rubber",min(.003,h*.2))
        b.cyl((0,0,-boot*.5),radius*1.28,boot,"rubber",.00055)
        for i in range(5):
            b.cyl((0,0,-.0024*i-.002),radius*(1.38+i*.048),.0013,
                  "plastic",.00025,collide=False)
        for i in range(4):
            b.box((0,0,-.003*i-boot-.003),(w+.00026,h+.00026,.001),
                  "plastic",.00046,collide=False)
        if kind=="AC":
            for sx in (-1,1):
                b.box((.00635*sx,.004,-length-.0067),(.0015,.006,.014),
                      "brass",.00022,collide=False)
            b.cyl((0,-.007,-length-.008),.00225,.016,"brass",.0009,collide=False)
        else:
            b.box((0,0,-length-.002),(w*.69,h*.61,.005),"steel",.00045,collide=False)
            b.box((0,0,-length-.00458),(w*.53,h*.39,.00026),"black",collide=False)
    else:
        b.cyl((0,0,-.49*length),1.17*radius,.98*length,None)
        b.lathe((0,0,0),[(radius,-length),(1.31*radius,-length),
                (1.30*radius,-.43*length),(1.16*radius,-.39*length),
                (1.16*radius,-.07*length),(1.10*radius,0),(radius*.97,0)],
                "silver",n=40)
        if kind=="KF":
            ring(b,(0,0,-length),radius*1.75,radius*1.31,.0095,"aluminum")
            for h in (-.004,.004):
                ring(b,(0,0,-length+h),radius*1.76,radius*1.25,.0018,"silver")
            b.box((radius*1.90,0,-length),(radius,.009,.009),"steel",.0014,collide=False)
            b.cyl((radius*2,0,-length),.0028,.029,"steel",.00039,FRONT,False)
            for sign in (-1,1):
                b.rod((radius*2,-.013,-length),(radius*2+.008*sign,-.018,-length),
                      .0024,"aluminum",False)
        else:
            b.cyl((0,0,-.69*length),1.95*radius,.42*length,"steel",
                  .0005,collide=False,n=6 if kind=="gas" else 36)
            ring(b,(0,0,-.38*length),1.41*radius,radius,.0011,"black")
    points = [tip,tip+axis*max(.018,radius*2.4)]
    if not parent.startswith("@"):
        points = [r.bodies[parent].point(p) for p in points]
    return points if side=="start" else points[::-1]


def lead(r, name, start, route, end, radius=.003, mat="rubber", *,
         step=.042, stiffness=1., ribbed=False):
    points = [*terminal(r,name,"start",start,radius),
              *route,*terminal(r,name,"end",end,radius)]
    r.cable(name,points,radius,mat,start[0],end[0],step=step,stiffness=stiffness,
            ribbed=ribbed,lock_start=True,lock_end=True,
            boot_step=min(step,max(.013,2.6*radius)),bend_loss_s=.025)


def desktop(r, top):
    """Wireless input devices leave the bench clear of the wafer route."""
    rear = .18 if r.name=="door" else 0.
    spin = r.name=="spin"
    x = .864 if spin else .766
    w = .467 if spin else .546
    cy = .381+rear
    screen = monitor(r,"process_display",(x,cy,top),width=w,rot=-.195,
                     height=.310,display="off")
    panel = {"lid":"march_pc","door":"nordson_pc","spin":"spin_pc"}[r.name]
    W,H = w-.015,(w-.015)*9/16
    def point(u,v):
        return W*u,-.02253,.315+H*v
    decal(r,screen,panel,point,emission=1.30)
    rows = (300,384,468,712,796) if spin else (300,384,468)
    for row,y in enumerate(rows):
        xp,yp,zp = point(679/1920-.5,.5-y/1080)
        screen.text("Feedback "+str(row),(xp,yp-.00015,zp),W*.0166,
                    "pe_reading",FRONT,font="mono",live=True)
    keyboard(r,"process_keyboard",(x,.013+rear,top),-.067,compact=True)
    mouse(r,"process_mouse",(x+.252,-.005+rear,top),-.149)
    pc = tower(r,"process_pc",(1.208,.328+rear,top),.013)
    wall_strip(r,.943,.670+rear,top+.119,())
    panel = r.bodies["bench_outlets"]
    for xx in (-.211,.211):
        panel.box((xx,.024,-.076),(.017,.017,.086),"steel",.0006)
        panel.box((xx,.015,-.117),(.035,.045,.004),"aluminum",.00046)
    def mains(i):
        return socket(panel.name,(-.165+.052*i,-.0034,0),FRONT,"AC")
    lead(r,"pc_power",socket(pc.name,(.036,.191,.077),kind="IEC"),[
        (1.221, .605+rear, top+.047), (1.166,.590+rear,top+.051)
    ],mains(7),.00335)
    lead(r,"display_power",socket(screen.name,(.07,.035,.265),kind="DC"),[
        (x+.090,cy+.101,top+.232), (x+.042,cy+.129,top+.077),
        (x-.005,cy+.164,top+.040)
    ],mains(1),.00275)
    lead(r,"display_port",socket(screen.name,(.093,.035,.265),kind="DP"),[
        (x+.137,cy+.106,top+.218),(x+.159,cy+.175,top+.059),
        (1.061,cy+.210,top+.018),(1.101,cy+.239,top+.088),
        (1.143,cy+.225,top+.189)
    ],socket(pc.name,(-.055,.191,.220),kind="DP"),.0028)


def conduit(b,x,y,z0,z1,metal="steel",radius=.012):
    b.cyl((x,y,(z0+z1)/2),radius,z1-z0,metal,.00065)
    for z in np.arange(z0+.114,z1,.479):
        b.cyl((x,y,z),radius+.0015,.017,"aluminum",.00028,collide=False)
        b.box((x,y+.011,z),(2*radius+.040,.017,.017),"steel",.0012,collide=False)
        for side in (-1,1):
            bolt(b,(x+side*(radius+.012),y+.0016,z),.0032,front=True)


def gauge(r,b,x,y,z,angle):
    """Crimp bezel and pointer over a separate printed pressure scale."""
    b.cyl((x,y,z),.031,.023,"steel",.0022,FRONT,n=56)
    ring(b,(x,y-.013,z),.0316,.0267,.006,"silver",FRONT)
    disc(r,b,"delivery_gauge",lambda u,v: (x+.053*u,y-.0118,z+.053*v))
    b.rod((x+.008*sin(angle),y-.0129,z-.008*cos(angle)),
          (x-.021*sin(angle),y-.0129,z+.021*cos(angle)),.00062,"black",False,n=12)
    b.cyl((x,y-.0133,z),.0027,.00096,"black",.0003,FRONT,False)
    b.cyl((x,y-.0149,z),.0268,.0012,"glass",.00016,FRONT,False,n=64)


def valve(r,b,x,y,z,gas,index):
    """Vertical regulator, colour-coded compression unions and gauge."""
    b.box((x,y+.012,z),(.036,.040,.072),"steel",.0046)
    b.cyl((x,y-.018,z),.024,.040,"chrome",.0027,FRONT,False,n=48)
    b.cyl((x,y-.055,z),.022,.039,"plastic",.003,FRONT)
    for a in np.arange(16)*tau/16:
        b.cyl((x+.0218*cos(a),y-.055,z+.0218*sin(a)),.00096,.030,
              "rubber",.00056,FRONT,False,n=10)
    ring(b,(x,y-.073,z),.0225,.019,.003,"black",FRONT)
    b.cyl((x,y-.0741,z),.018,.0013,("blue","green","black")[index],.0004,FRONT,False)
    label(b,gas,(x,y-.07485,z),.011,"paper")
    for zz in (z+.050,z-.049):
        b.cyl((x,y+.005,zz),.008,.028,"silver",.001,collide=False,n=6)
        ring(b,(x,y+.005,zz-.010),.0081,.0075,.0028,"brass")
    b.cyl((x,y-.022,z+.038),.006,.040,"brass",.0007,collide=False,n=6)
    gauge(r,b,x,y-.022,z+.079,(.87,1.16,.71)[index])
    return socket(b.name,(x,y+.005,z-.063),DOWN)


def utility_panel(r, door):
    y = 1.187 if door else .748
    base = r.floor if door else .040
    top = 2.20 if door else 1.095
    b = r.body("utility_chase")
    x0,x1 = (-.705,.629) if door else (-1.17,.524)
    b.box(((x0+x1)/2,y+.020,(base+top)/2),
          (x1-x0,.040,top-base),"pe_shell",.0012)
    for x in (x0,x1):
        b.box((x,y+.015,(r.floor+top)/2),(.029,.050,top-r.floor),"aluminum",.0019)
    b.box(((x0+x1)/2,y+.018,top),(x1-x0,.048,.021),"aluminum",.0013)
    # Strut, clamps, labels and supply drops above the pressure station.
    xs = (-.565,-.475,-.385) if door else (-.395,-.305,-.215)
    axis = .776 if door else .421
    for h in (axis,top-.176):
        b.box((xs[1],y-.011,h),(.324,.022,.040),"steel",.001)
        b.box((xs[1],y-.0223,h),(.32,.001,.016),"anodized",collide=False)
        for s in (-1,1):
            bolt(b,(xs[1]+s*.148,y-.024,h),.006,front=True)
    for i,(x,gas) in enumerate(zip(xs,("Ar","O₂","N₂"))):
        jack = valve(r,b,x,y-.059,axis,gas,i)
        pipe_y = y-.054
        conduit(b,x,pipe_y,axis+.062,top,"silver",.0035)
        b.cyl((x,pipe_y,axis+.195),.008,.041,"steel",.001,collide=False,n=6)
        b.cyl((x,pipe_y,axis+.195),.012,.022,"brass",.001,collide=False,n=6)
        b.rod((x,pipe_y-.003,axis+.195),(x,pipe_y-.028,axis+.195),.008,"steel",False)
        b.box((x+.010,pipe_y-.034,axis+.195),(.042,.015,.015),"black",.004)
        b.cyl((x,pipe_y-.042,axis+.195),.004,.003,"chrome",.00036,FRONT,False,n=6)
        b.box((x,pipe_y-.005,axis+.247),(.057,.004,.023),"ivory",.0008,collide=False)
        label(b,gas,(x,pipe_y-.0072,axis+.247),.015)
        b.rod((x,pipe_y,top-.006),(x,y+.001,top-.006),.0042,"steel",False)
        b.cyl((x,pipe_y,top-.008),.0068,.024,"silver",.001,collide=False,n=6)
        if door:
            portx = -.166+i*.057
            port = socket("@base",(portx,.899,.447))
            route = [(portx-.033,.999,.381),(x+.061,1.072,.359),(x,1.109,.568)]
        else:
            portx = -.140+i*.049
            port = socket("@base",(portx,.519,.154))
            route = [(portx-.021,.598,.123),(x+.038,.655,.103),(x,.684,.249)]
        lead(r,("argon","oxygen","nitrogen")[i],port,route,jack,.0035,
             ("pe_ptfe","pe_ptfe","pe_nylon")[i],stiffness=2.15)
    return b



def disconnect(b,x,y,z,top,legend):
    """Sheet-metal disconnect box and its linked power socket."""
    conduit(b,x,y-.025,z+.111,top)
    b.box((x,y-.049,z),(.146,.098,.228),"pe_relay",.0036)
    b.box((x,y-.098,z),(.142,.004,.221),"steel",.0012,collide=False)
    b.box((x,y-.104,z),(.143,.012,.220),"pe_relay",.0024)
    b.box((x+.075,y-.081,z+.014),(.011,.015,.065),"black",.0048)
    b.cyl((x+.080,y-.088,z+.041),.0097,.034,"red",.0028,(.32,0,0),False)
    b.box((x-.012,y-.1101,z+.079),(.086,.0004,.020),"label",.00008,collide=False)
    label(b,legend,(x-.012,y-.11034,z+.079),.008)
    for h in (z-.083,z+.083):
        bolt(b,(x+.061,y-.111,h),.0037,front=True)
    b.box((x,y-.056,z-.115),(.041,.039,.003),"black",.00044,collide=False)
    return socket(b.name,(x,y-.056,z-.117),DOWN,"AC")


def power_inlet(b,x,y,z):
    b.box((x,y+.001,z),(.043,.003,.027),"black",.0012,collide=False)
    b.box((x,y+.0025,z),(.029,.001,.019),"rubber",.00046,collide=False)
    for side in (-1,1):
        b.cyl((x+.0175*side,y+.003,z),.0024,.001,"steel",.00012,REAR,False)
    return socket(b.name,(x,y+.003,z),kind="IEC")


def lid_services(r):
    b = utility_panel(r,False)
    panel = r.body("plasma_inlets")
    mains = disconnect(b,.398,.748,.583,1.095,"RIE   /   2")
    lead(r,"plasma_power",power_inlet(panel,.274,.501,.094),[
        (.294,.616,.070),(.380,.637,.099),(.399,.675,.260)
    ],mains,.004)
    # The vacuum foreline enters a side take-off on the service riser.
    x,y = .260,.697
    conduit(b,x,y,.210,1.095,"silver",.020)
    b.rod((x,y,.220),(x-.031,y,.220),.018,"silver")
    ring(b,(x-.032,y,.220),.027,.015,.006,"steel",LEFT)
    b.cyl((x,y,.409),.033,.066,"steel",.002)
    b.cyl((x,y-.039,.414),.015,.068,"steel",.004,FRONT,False)
    b.cyl((x,y-.075,.414),.032,.031,"anodized",.005,FRONT)
    label(b,"VAC",(x,y-.0906,.414),.0115,"label")
    lead(r,"foreline",socket("@base",(.105,.539,.154),kind="KF"),[
        (.109,.643,.169),(.123,.677,.198)
    ],socket(b.name,(x-.035,y,.220),LEFT,"KF"),.014,"pe_bellows",
        step=.042,stiffness=.38,ribbed=.0058)
    lead(r,"rf_feed",socket("@base",(-.437,.404,.154),kind="RF"),[
        (-.429,.531,.066),(-.373,.591,.053),(-.305,.580,.061)
    ],socket("@base",(-.245,.519,.154),kind="RF"),.00465)
    lead(r,"coolant",socket("@base",(-.1744,.330,.329),LEFT),[
        (-.248,.355,.294),(-.259,.415,.266),(-.232,.457,.304)
    ],socket("@base",(-.196,.464,.2574),0),.00375,"rubber",step=.024)
    ac = disconnect(b,-.582,.748,.536,1.095,"RF   /   2")
    lead(r,"rf_power",power_inlet(panel,-.500,.384,.094),[
        (-.510,.536,.053),(-.578,.617,.090),(-.593,.684,.263)
    ],ac,.00365)
    decal(r,b,"rf_warning",lambda u,v:(-.582+.101*u,.6378,.546+.032*v),rough=.36)
    decal(r,b,"cs_record",lambda u,v:(-.923+.216*u,.74776,.456+.279*v))
    for xx in (-1.01,-.837):
        b.cyl((xx,.746,.582),.0058,.0034,"steel",.0009,FRONT,False)
    backing_pump(r,b,(-.088,.224,r.floor))
    rf_matcher(r)


def door_services(r):
    b = utility_panel(r,True)
    ac = disconnect(b,.459,1.187,1.321,2.20,"CB   09")
    decal(r,b,"rf_warning",lambda u,v:(.459+.101*u,1.0768,1.303+.032*v),rough=.36)
    panel = r.body("plasma_inlets")
    lead(r,"plasma_power",power_inlet(panel,.230,.874,.280),[
        (.248,1.039,.171),(.401,1.113,.179),(.519,1.121,.459),
        (.474,1.116,.871)
    ],ac,.0061,"rubber",step=.067)
    lead(r,"service_loom",socket("@base",(.108,.887,.320),kind="loom"),[
        (.095,.987,.406),(.069,1.007,.641),(.085,.946,.854)
    ],socket("@base",(.108,.835,.917),kind="loom"),.010,"pe_conduit",
        ribbed=.0052,stiffness=.68)
    # KF25 drop to the service panel feeding the backing pump.
    x,y = .332,1.148
    conduit(b,x,y,.195,1.895,"silver",.019)
    b.rod((x,y,.203),(x-.031,y,.203),.018,"silver")
    ring(b,(x-.032,y,.203),.027,.013,.0057,"steel",LEFT)
    ring(b,(x,y,1.894),.022,.016,.020,"steel")
    b.rod((x,y,1.905),(x,1.193,1.905),.018,"silver")
    lead(r,"foreline",socket("@base",(.166,.923,.447),kind="KF"),[
        (.154,1.068,.403),(.158,1.124,.293),(.181,1.14,.229)
    ],socket(b.name,(x-.035,y,.203),LEFT,"KF"),.0154,"pe_bellows",
        step=.050,stiffness=.33,ribbed=.0063)
    backing_pump(r,b,(-.756,.779,r.floor))
    # Jacketed exhaust above the cabinet in the installed AP-class photo.
    intake = r.body("exhaust_collar")
    x,y = .225,.691
    intake.box((x,y,1.362),(.109,.107,.004),"steel",.0011)
    intake.cyl((x,y,1.373),.032,.020,"steel",.0018)
    for h in (-.040,.040):
        for v in (-.04,.04):
            bolt(intake,(x+h,y+v,1.365),.0036)
    b.rod((.107,1.189,2.109),(.107,1.104,2.109),.032,"silver")
    b.cyl((.107,1.104,2.083),.031,.051,"steel",.004)
    lead(r,"enclosure_exhaust",socket(intake.name,(x,y,1.383),0,"KF"),[
        (.204,.713,1.651),(.124,1.025,1.793)
    ],socket(b.name,(.107,1.104,2.057),DOWN,"KF"),.026,"pe_cloth",
        step=.090,stiffness=.035,ribbed=.0085)


def spin_hood(r):
    """Slotted solvent-hood baffle, lift sash, integrated service head and lamp."""
    b = r.body("solvent_hood")
    left,right = -.995,.571
    middle = (left+right)/2
    width = right-left
    b.box((middle,.708,.744),(width,.038,1.427),"pe_hood",.002)
    for x,side in ((left,1),(right,-1)):
        b.box((x,.210,.743),(.030,1.011,1.426),"pe_shell",.004)
        b.box((x+side*.0152,.206,.542),(.001,1.008,1.018),"pe_stainless",.0004,collide=False)
        b.box((x,-.312,.743),(.057,.039,1.426),"aluminum",.003)
        b.box((x+side*.025,-.287,.740),(.007,.028,1.400),"rubber",.00086,collide=False)
        for z in (.107,.688,1.388):
            bolt(b,(x,-.332,z),.0041,front=True)
    b.box((middle,.182,1.422),(width+.028,1.080,.092),"pe_shell",.0045)
    b.box((middle,-.338,1.313),(width,.068,.183),"pe_stainless",.006)
    b.box((middle,-.373,1.307),(.465,.002,.061),"black",.00061,collide=False)
    label(b,"SOLVENT   BENCH     /     02",(middle,-.3742,1.31),.025,"paper")
    b.box((middle,.615,.596),(width-.065,.019,.962),"pe_baffle",.003)
    b.box((middle,.604,.182),(width-.066,.006,.071),"steel",.003,collide=False)
    for x in np.arange(left+.068,right-.055,.017):
        b.box((x,.6009,.181),(.0053,.0008,.046),"pe_filter",.00037,collide=False)
    for z in (.223,.674,1.036):
        for x in np.linspace(left+.061,right-.061,6):
            bolt(b,(x,.605,z),.004,front=True)
    for x in (left+.164,right-.112):
        conduit(b,x,.574,.421,1.358,"silver",.008)
    # Vertical guides continue behind the fascia. Dry friction represents
    # the sash's counterweight; a contact force can raise or lower it.
    sash = r.body("hood_sash",(middle,-.294,.706),parent=b.name,mass=8.5,
                  joint=dict(type="slide",axis=(0,0,1),range=(-.648,.001),
                             damping=32,frictionloss=9))
    sash.box((0,0,.330),(width-.062,.005,.646),"glass",.00069)
    sash.box((0,-.010,.004),(width-.058,.050,.025),"pe_stainless",.004)
    sash.box((0,-.021,-.013),(width-.061,.019,.024),"charcoal",.003)
    for side in (-1,1):
        sash.box((side*(width-.068)/2,0,.334),(.013,.018,.661),"steel",.0012,collide=False)
    # Diffused work light keeps the stainless highlights broad.
    emitter = r.material("pe_diffuser","fdf3c9",rough=.48,style="flat",emission=2.2)
    for y in (-.105,.471):
        b.box((middle,y,1.354),(1.303,.110,.017),"silver",.004,collide=False)
        b.box((middle,y,1.342),(1.28,.093,.012),emitter,.003,collide=False)
        r.lights.append(((middle,y,1.333),(1.27,.091),(1.,.82,.50),15.))
    nitrogen = valve(r,b,left+.164,.569,.359,"N₂",2)
    purge_gun(r,nitrogen)
    end = valve(r,b,right-.112,.569,.359,"VAC",0)
    lead(r,"chuck_vacuum",socket("@base",(.130,.177,.072)),[
        (.161,.306,.042),(.317,.417,.038),(.414,.534,.096)
    ],end,.004,"pe_nylon",stiffness=2.5)
    b.box((-.296,.580,.291),(.226,.052,.111),"pe_relay",.003)
    for x,word in ((-.350,"L1"),(-.248,"L2")):
        b.box((x,.551,.287),(.064,.009,.070),"ivory",.003)
        b.cyl((x,.545,.287),.021,.008,"black",.001,FRONT,False)
        label(b,word,(x,.5537,.333),.0068)
        for dx in (-.006,.006):
            b.box((x+dx,.5407,.291),(.002,.0007,.007),"steel",collide=False)
    lead(r,"spin_power",socket("@base",(.005,.162,.081),kind="IEC"),[
        (-.029,.271,.042),(-.156,.325,.043),(-.266,.424,.135)
    ],socket(b.name,(-.248,.540,.287),FRONT,"AC"),.0036)
    decal(r,b,"spin_record",lambda u,v:(-.583+.190*u,.60527,.407+.248*v))
    for x in (-.653,-.510):
        b.cyl((x,.603,.524),.005,.004,"blue",.00064,FRONT,False)


def backing_pump(r, manifold, pos):
    """Air-cooled dry vacuum pump and flexible line to the return manifold."""
    door = r.name=="door"
    b = r.body("dry_pump",pos,rot=.045 if door else -.077,mass=28.4)
    b.box((0,0,.157),(.309,.416,.254),"pe_shell",.015)
    b.box((0,0,.030),(.318,.410,.021),"charcoal",.004)
    for x in (-.128,.128):
        for y in (-.167,.167):
            b.cyl((x,y,.010),.018,.020,"rubber",.003)
    b.box((0,-.205,.149),(.272,.022,.215),"pe_shell",.006)
    b.box((0,-.2164,.199),(.211,.0007,.055),"label",.00028,collide=False)
    b.box((0,-.21684,.216),(.210,.00024,.007),"pe_logo",collide=False)
    label(b,"Edwards",(-.057,-.217,.198),.016,"red")
    label(b,"DRY PUMP",(.061,-.217,.197),.011,"pe_logo")
    label(b,"VACUUM",(.0,-.217,.177),.005,"pe_logo")
    for x in (-.116,.116):
        for z in (.065,.229):
            bolt(b,(x,-.2169,z),.0041,front=True)
    b.box((-.020,-.216,.110),(.154,.002,.084),"black",.001,collide=False)
    grille(b,(-.02,-.218,.110),(1,0,0),21,14,.0069,"pe_shell")
    b.box((.085,-.218,.119),(.027,.004,.043),"black",.002,collide=False)
    b.box((.085,-.2208,.119),(.018,.006,.034),"pe_warning",.002,rot=(-.13,0,0),collide=False)
    for side in (-1,1):
        for h in range(19):
            b.box((side*.1547,0,.082+.008*h),(.00084,.324,.0035),
                  "black",.00039,collide=False)
    for y in (-.170,.170):
        for x in (-.101,.101):
            b.cyl((x,y,.303),.009,.047,"steel",.001)
        b.rod((-.101,y,.325),(.101,y,.325),.0115,"plastic")
    b.cyl((.067,.035,.296),.018,.026,"silver",.002)
    b.cyl((.067,.035,.307),.023,.006,"silver",.001,collide=False)
    decal(r,b,"rf_warning",lambda u,v:(-.060+.092*u,-.052+.029*v,.28417))
    plug = socket(b.name,(.067,.035,.310),0,"KF")
    if door:
        manifold.rod((-.651,1.192,.426),(-.651,1.131,.426),.016,"steel")
        end = socket(manifold.name,(-.651,1.129,.426),FRONT,"KF")
        route = [(-.69,.828,.445),(-.684,.894,.493),(-.658,1.007,.434)]
    else:
        # The vertical service passage is behind the uninterrupted deck.
        conduit(manifold,.080,.759,-.485,.040,"silver",.015)
        manifold.rod((.080,.759,-.478),(.080,.687,-.478),.014,"steel")
        end = socket(manifold.name,(.080,.685,-.478),FRONT,"KF")
        route = [(-.003,.303,-.398),(.043,.402,-.366),(.085,.559,-.465)]
    lead(r,"backing_hose",plug,route,end,.0138,"pe_bellows",
         step=.047,stiffness=.30,ribbed=.0044)


def rf_matcher(r):
    """The rack well and auxiliary meter between the blue BNL drawers."""
    frame = r.body("source_well",(-.12,.092,-.217))
    frame.box((0,0,-.005),(.504,.381,.010),"pe_stainless",.0011)
    for s in (-1,1):
        frame.box((s*.250,0,.105),(.004,.378,.219),"steel",.0011)
        frame.box((s*.239,0,.214),(.025,.378,.006),"steel",.0014)
    unit = r.body("impedance_matcher",frame.pos,mass=4.1)
    unit.box((0,0,.089),(.280,.319,.159),"pe_relay",.005)
    unit.box((0,-.162,.089),(.290,.007,.155),"ivory",.002)
    for x in (-.102,.102):
        for y in (-.116,.116):
            unit.cyl((x,y,.005),.018,.010,"rubber",.00085)
    unit.box((.048,-.166,.117),(.125,.003,.034),"pe_mask",.0014,collide=False)
    unit.box((.048,-.1676,.117),(.117,.0004,.026),"lcd",.00015,collide=False)
    label(unit,"AUTO      0 W",(.048,-.16785,.117),.010,"label","mono")
    label(unit,"ENI",(-.070,-.16562,.117),.019,"pe_logo","hand")
    label(unit,"AUTOMATCH",(-.07,-.16564,.086),.0057)
    for i,key in enumerate(("MENU","SET","▲","▼","ENT")):
        x = -.005+i*.026
        unit.box((x,-.167,.060),(.020,.006,.014),"pe_face",.0017,collide=False)
        label(unit,key,(x,-.1701,.060),.0037,"label")
    unit.box((-.070,-.168,.047),(.028,.011,.024),"plastic",.0022)
    label(unit,"I   O",(-.07,-.17367,.047),.005,"paper")
    for x in (-.125,.125):
        unit.rod((x,-.180,.056),(x,-.18,.126),.006,"black")
        for h in (.056,.126):
            unit.rod((x,-.166,h),(x,-.180,h),.006,"plastic",False)




def purge_gun(r,nitrogen):
    """Pressable trigger and a replaceable membrane filter on the N₂ line."""
    b = r.body("nitrogen_gun",(-.444,.352,.03005),.153,mass=.128)
    b.box((-.027,0,.0165),(.106,.024,.033),"white",.0104)
    b.box((.030,.014,.0165),(.036,.059,.032),"white",.0107)
    b.cyl((.030,.055,.0165),.012,.042,"white",.004,FRONT)
    for i in range(4):
        b.sphere((-.056+i*.018,.011,.0165),(.006,.004,.016),"white",collide=False)
    b.text("N₂",(-.060,0,.03315),.0084,"pe_logo",font="bold")
    b.text("FILTERED",(-.025,0,.03315),.0046,"black")
    trigger = r.body("purge_trigger",(.013,.028,.0165),mass=.011,parent=b.name,
                     joint=dict(type="hinge",axis=(0,0,1),range=(0,.242),
                                stiffness=.287,damping=.012))
    trigger.box((-.025,.002,0),(.051,.010,.015),"blue",.00236,rot=-.077)
    trigger.cyl((0,0,0),.007,.016,"blue",.00084,collide=False)
    bolt(b,(.014,.026,.031),.003)
    b.cyl((.03,.073,.0165),.0161,.009,"pe_nylon",.0018,FRONT)
    for i in range(20):
        a = i*tau/20
        b.cyl((.030+.016*cos(a),.073,.0165+.016*sin(a)),.00051,.007,
              "pe_nylon",.00023,FRONT,False,n=10)
    b.cyl((.030,.107,.0165),.0036,.060,None,rot=FRONT)
    b.lathe((.030,.076,.0165),[(.002,0),(.009,0),(.007,.004),(.004,.013),
            (.0038,.059),(.0032,.061),(.002,.061)],"steel",REAR)
    b.cyl((-.084,0,.0165),.008,.016,"steel",.00064,LEFT,False,n=6)
    lead(r,"nitrogen_hose",socket(b.name,(-.092,0,.0165),LEFT),[
        (-.612,.342,.036),(-.647,.438,.036),(-.499,.526,.035),
        (-.561,.565,.038),(-.787,.531,.063)
    ],nitrogen,.00375,"pe_nylon",step=.039,stiffness=1.18)


def hotplate(r,pos):
    """Portable ceramic-topped Fisher plate patterned after the adjacent station."""
    b = r.body("bake_plate",pos,.030,mass=2.4)
    for x in (-.073,.073):
        for y in (-.074,.084):
            b.cyl((x,y,.0065),.012,.013,"rubber",.0017)
    b.box((0,.012,.032),(.196,.198,.043),"ivory",.0115)
    b.box((0,.012,.0553),(.181,.164,.011),"black",.003,collide=False)
    b.box((0,.012,.068),(.180,.181,.023),"silver",.005)
    ceramic = r.material("pe_hotplate","c5beb0",rough=.37,style="paint")
    b.box((0,.012,.075),(.183,.183,.016),ceramic,.0036)
    tilt = (.593,0,0)
    offset = (0,-.094,.041)
    basis = rotation(tilt)
    def at(x,y,h):
        return offset + basis @ [x,y,h]
    b.box(offset,(.203,.076,.023),"ivory",.0085,tilt)
    b.box(at(0,0,.0120),(.192,.060,.0028),"pe_hood",.0013,tilt,False)
    b.box(at(0,-.026,.01352),(.188,.007,.00025),"pe_logo",.00012,tilt,False)
    b.text("Fisher Scientific",at(.055,.017,.0136),.0047,"pe_logo",tilt,font="hand")
    b.text("Isotemp",at(.060,-.017,.0136),.0037,"black",tilt,font="bold")
    b.text("°C",at(-.006,.015,.0136),.0042,"black",tilt)
    b.box(at(-.035,.017,.0137),(.043,.018,.0015),"steel",.0007,tilt,False)
    b.box(at(-.035,.017,.0146),(.039,.015,.0012),"black",.00053,tilt,False)
    b.text("Bake plate",at(-.035,.017,.0154),.0124,"ledblue",tilt,font="mono",live=True)
    b.cyl(at(-.034,-.011,.0243),.0168,.022,"plastic",.0018,tilt)
    b.cyl(at(-.034,-.011,.0353),.0144,.0008,"pe_mask",.00032,tilt,False)
    b.box(at(-.034,-.011,.039),(.005,.026,.0075),"ivory",.002,tilt,False)
    b.box(at(-.034,-.004,.04279),(.0017,.007,.00016),"black",.00007,tilt,False)
    for s in (-1,1):
        for k in range(12):
            b.box((s*.098,-.031+.01*k,.033),(.0007,.0035,.017),
                  "black",.00032,collide=False)
    outlet = r.body("heater_receptacle",(-.979,.104,.284))
    outlet.box((.016,0,0),(.032,.081,.119),"steel",.003)
    outlet.box((.031,0,0),(.005,.052,.094),"ivory",.002,collide=False)
    for h in (-.021,.021):
        outlet.box((.034,0,h),(.004,.037,.035),"pe_hood",.0014,collide=False)
        for s in (-1,1):
            outlet.box((.036, .006*s,h+.005),(.001,.0014,.009),"black",collide=False)
    lead(r,"heater_power",power_inlet(b,-.064,.111,.032),[
        (-.872,.104,.039),(-.917,.204,.044),(-.848,.157,.180)
    ],socket(outlet.name,(.0368,0,-.021),(pi/2,0,pi/2),"AC"),.0034)

