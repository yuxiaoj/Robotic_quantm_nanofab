"""Secondary instruments and stock in the cleanroom aisle."""
from math import cos, sin, pi

import numpy as np

from .props import FRONT, screw


def wipe(r,name,pos,angle,width=.166,depth=.124):
    """Folded nonwoven wipe. A thin rigid contact core carries two creased plies."""
    mat = r.material("cleanwipe","efece0",rough=.66,style="cloth")
    b = r.body(name,pos,angle,mass=.0087,friction=.92)
    b.box((0,0,.00155),(width-.008,depth-.008,.0031),None)
    u,v = np.meshgrid(np.linspace(-1,1,39),np.linspace(-1,1,29))
    idx = np.arange(u.size).reshape(u.shape)
    faces = np.stack((idx[:-1,:-1],idx[:-1,1:],idx[1:,1:],idx[1:,:-1]),axis=-1)
    crease = .0031*np.exp(-((u-.16*v-.20)/.068)**2)
    corner = .021*np.maximum(0,u-.69*v-.831)**2
    roll = .0034*(1+np.sin(11*v-3*u))*np.maximum(0,v*v-u*.3-.38)
    for layer in (0,1):
        z = .00041 + .77*crease + roll + layer*(.00109+corner)
        z += .0012*(np.sin(5.4*u+3.7*v)+1.)
        x = .5*width*u + layer*(.0017*v+.0016)
        y = .5*depth*v - layer*.002*u
        b.mesh(np.stack((x,y,z),axis=-1).reshape(-1,3),faces.reshape(-1,4),mat,smooth=True)


def castor(b, x, y, radius=.041):
    z = radius
    # The parked castor rests on a compressed tread. A coplanar cylinder
    # and the full room floor can yield a spurious deep GJK/EPA contact.
    b.box((x,y,z),(.61*radius,.56*radius,2*radius-.00012),None)
    b.cyl((x,y,z),radius,.60*radius,"rubber",.002,FRONT,False)
    b.cyl((x,y,z),.68*radius,.606*radius,"steel",.001,FRONT,False)
    for side in (-1,1):
        b.box((x,y+side*.36*z,1.51*z),(.62*z,.094*z,1.36*z),
              "silver",.001,collide=False)
    b.cyl((x,y,z),.191*z,.93*z,"chrome",.0007,FRONT,False,n=6)
    b.cyl((x,y,2.185*z),.52*z,.25*z,"steel",.002,collide=False)


def bench(r, name, x, y, w, d, h):
    """Utility table top at world h. Exposed posts, folded hem and lower shelf."""
    b = r.body(name,(x,y,h))
    b.box((0,0,-.017),(w,d,.034),"steel",.003)
    lower = r.floor-h
    for sx in (-1,1):
        u = sx*(w/2-.052)
        for sy in (-1,1):
            v = sy*(d/2-.048)
            b.cyl((u,v,lower+.007),.026,.014,"rubber",.002)
            b.cyl((u,v,lower+.024),.010,.021,"chrome",.001,collide=False)
            b.cyl((u,v,lower/2),.020,-lower-.065,"silver",.001)
            for z in (-.052, lower+.181):
                b.cyl((u,v,z),.024,.048,"steel",.002,collide=False)
            if sy<0:
                screw(b,(u,v-.024,-.05),.003,-1)
    b.box((0,0,lower+.181),(w-.08,d-.055,.023),"steel",.002)
    b.box((0,-d/2,-.03),(w-.014,.003,.006),"chrome",.0014,collide=False)
    return b


def srd(r, tag, x, y, angle, number):
    """Two enclosed spin rinse dryers bolted to a movable stainless cart."""
    b = r.body(tag,(x,y,r.floor),angle,mass=106.,friction=.31)
    for u in (-.238,.238):
        for v in (-.23,.23):
            castor(b,u,v)
            b.box((u,v,.551),(.027,.027,.916),"silver",.0016)
    for z in (.110,.435,.985):
        b.box((0,0,z),(.574,.550,.029),"steel",.002)
        b.box((0,-.271,z+.007),(.573,.010,.009),"chrome",.001,collide=False)
    for j in (-1,1):
        u = j*.115
        b.box((u,-.166,.361),(.213,.156,.103),"cr_ivory",.005)
        b.box((u,-.245,.361),(.158,.002,.081),"black",.001,collide=False)
        for z in (.343,.376):
            b.box((u-.008,-.247,z),(.104,.003,.022),"charcoal",.001,collide=False)
            b.text("0000" if z>.35 else "RESET",(u-.008,-.249,z),.009,"label",FRONT,font="mono")
            b.cyl((u+.058,-.247,z),.004,.004,"ledamber",rot=FRONT,collide=False)
    for k,h in enumerate((.662,1.212)):
        face = -.26
        # Open front chamber; a moving door carries its blue annular bezel.
        b.box((0,.08,h),(.535,.375,.415),"cr_ivory",.011)
        for s in (-1,1):
            b.box((0,-.18,h+.174*s),(.535,.155,.066),"cr_ivory",.004)
        for u,ww in ((-.196,.143),(.231,.073)):
            b.box((u,-.18,h),(ww,.155,.283),"cr_ivory",.004)
        b.cyl((.036,-.112,h),.124,.010,"anodized",.003,FRONT,False,n=56)
        b.lathe((.036,face,h),[(.112,-.142),(.123,-.142),(.147,-.005),
                (.145,.001),(.11,.001)],"steel",rot=FRONT,n=64)
        for s in (-1,1):
            b.box((.036+s*.065,-.191,h),(.004,.133,.095),"chrome",.0012,collide=False)
        for dx in range(-4,5):
            b.box((.036+dx*.014,-.163,h-.045),(.006,.085,.002),"silver",.0007,collide=False)
        b.box((-.210,face,h),(.053,.009,.314),"anodized",.001,collide=False)
        b.text("VERTEQ",(-.210,face-.005,h+.134),.0067,"paper",FRONT,font="bold")
        b.text("350" if k else "0350",(-.210,face-.005,h+.097),.011,"cr_digits",FRONT,font="mono")
        b.text("180",(-.210,face-.005,h+.063),.011,"cr_digits",FRONT,font="mono")
        for j in range(12):
            v = -.220+.020*(j%2)
            z = h+.012-(j//2)*.021
            b.box((v,face-.0048,z),(.014,.002,.017),"cr_gasket",.0008,collide=False)
            b.box((v,face-.006,z),(.012,.001,.014),"cr_green",.00045,collide=False)
            b.text(str((j+1)%10),(v,face-.0066,z),.0053,"label",FRONT)
        b.text("srdmsink"+str(number),(.033,face-.0001,h-.185),.018,"black",FRONT)
        for u in (-.131,.197):
            for j in (0,1):
                z = h-.142+.056*j
                mat = ("green" if u<0 else "red") if j==0 else "cr_ivory"
                b.cyl((u,face,z),.014,.012,"chrome",.0009,FRONT,False)
                b.cyl((u,face-.009,z),.012,.008,mat,.002,FRONT,False)
        hinge = (-.13,face-.015,h)
        lid = r.body(tag+"_door"+str(k+1),hinge,mass=1.95,parent=tag,
                     joint=dict(type="hinge",axis=(0,0,-1),range=(0,1.77),damping=.53,frictionloss=.26))
        lid.cyl((.166,0,0),.153,.019,None,rot=FRONT)
        lid.lathe((.166,0,0),[(.085,-.009),(.150,-.009),(.153,-.007),
                  (.153,.009),(.150,.011),(.084,.011),(.083,.007)],"cr_teal",rot=FRONT,n=72)
        lid.cyl((.166,0,0),.084,.009,"cr_glazing",.0007,FRONT,False,n=64)
        lid.text("VERTEQ",(.166,-.0113,-.113),.0081,"paper",FRONT,font="bold")
        for a in np.arange(6)*pi/3:
            screw(lid,(.166+.142*cos(a),-.011,.142*sin(a)),.0034,-1)
        for v in (0,.331):
            for s in (-1,1):
                lid.box((v+(.015 if not v else -.015),-.011,s*.059),
                        (.043,.025,.019),"steel",.002,collide=False)
                lid.cyl((v,-.018,s*.059),.008,.036,"chrome",.001,FRONT,False)
            lid.cyl((v,-.032,0),.009,.162,"silver",.002)
        if number==2:
            lid.box((.166,-.006,0),(.134,.002,.014),"label",collide=False)
            lid.text("METAL   /   Si",(.166,-.0071,0),.0069,"black",FRONT,font="bold")
    return b


def utility_cabinet(r, name, pos, angle=0.):
    """Through-wall pump controller, pressure gauges and a service drawer."""
    b = r.body(name,pos,angle)
    b.box((0,0,.065),(.711,.635,.13),"charcoal",.008)
    b.box((0,0,1.0),(.765,.685,1.74),"cr_shell",.012)
    b.box((0,-.347,1.),(.664,.016,1.60),"cr_gasket",.004)
    b.box((0,-.365,.591),(.65,.025,.763),"cr_shell",.006)
    b.box((.212,-.382,.804),(.074,.015,.126),"black",.004)
    for j in range(10):
        b.box((-.04,-.379,.302+j*.018),(.44,.004,.007),"cr_gasket",.0016,collide=False)
    b.box((0,-.375,1.21),(.651,.046,.463),"steel",.003)
    for i in range(5):
        x = (i-2)*.115
        b.cyl((x,-.405,1.36),.046,.022,"chrome",.002,FRONT,False)
        b.cyl((x,-.416,1.36),.041,.003,"paper",.001,FRONT,False)
        for a in np.arange(-2.46,2.5,.246):
            b.box((x+.035*sin(a),-.41765,1.36+.035*cos(a)),(.0007,.00015,.006),
                  "black",rot=(0,a,0),collide=False)
        a = .16*i-.57
        b.box((x+.012*sin(a),-.418,1.36+.012*cos(a)),(.0019,.001,.037),
              "black",rot=(0,a,0),collide=False)
        for z in (1.19,1.115):
            b.cyl((x,-.417,z),.020,.044,"chrome",.002,FRONT,False)
            b.cyl((x,-.439,z),.024,.024,"charcoal",.003,FRONT,False,n=12)
        b.box((x,-.400,1.259),(.068,.002,.018),"label",collide=False)
        b.text(("PURGE","CDA","N₂","VAC","EXH")[i],(x,-.4012,1.259),.009,
               "black",FRONT,font="bold")
    for h in (1.533,1.702):
        b.box((0,-.372,h),(.651,.036,.166),"cr_ivory",.003)
        b.box((-.041,-.393,h),(.391,.01,.095),"black",.003,collide=False)
        b.text("  39.5    35.4" if h>1.6 else "  AUTO   18.00",
               (-.064,-.399,h),.020,"cr_digits",FRONT,font="mono")
        b.cyl((.238,-.413,h),.037,.047,"charcoal",.003,FRONT)
    b.text("FACILITIES   /   GAS PANEL",(-.07,-.344,1.83),.017,"black",FRONT)


def hood(r,name,x,y):
    """Adjacent polypropylene bench beyond the operator's work area."""
    b = r.body(name,(x,y,r.floor))
    b.box((0,0,.06),(1.77,.73,.12),"cr_gasket",.01)
    b.box((0,0,.508),(1.89,.914,.790),"cr_shell",.007)
    for i in (-1,0,1):
        u = i*.605
        b.box((u,-.455,.43),(.6,.010,.520),"cr_gasket",.003,collide=False)
        b.box((u,-.462,.43),(.593,.011,.512),"cr_shell",.003,collide=False)
        b.box((u,-.471,.618),(.12,.007,.025),"charcoal",.005,collide=False)
        b.box((u,0,1.629),(.605,.915,.338),"cr_shell",.004)
        b.box((u,-.46,1.64),(.525,.01,.211),"white",.002,collide=False)
        b.box((u-.14,-.468,1.643),(.094,.015,.087),"black",.003,collide=False)
        b.text("20.0",(u-.14,-.476,1.643),.018,"cr_digits",FRONT,font="mono")
        for j,mat in enumerate(("cr_green","red","ledamber")):
            b.cyl((u+.021+j*.062,-.470,1.668),.016,.016,"chrome",.001,FRONT,False)
            b.cyl((u+.021+j*.062,-.481,1.668),.013,.009,mat,.002,FRONT,False)
        b.box((u,-.415,1.397),(.578,.003,.128),"acrylic",.0008)
        b.box((u,-.422,1.349),(.068,.014,.011),"black",.002)
        b.box((u,-.303,1.456),(.529,.052,.009),"cr_strip",.002,collide=False)
    for j in range(8):
        b.box((0,.327,.943+j*.065),(1.82,.032,.059),"cr_shell",.002,collide=False)
    b.box((0,.387,1.193),(1.801,.074,.58),"charcoal")
    for s in (-1,1):
        b.box((s*.922,.014,1.36),(.032,.874,.912),"cr_shell",.003)
        b.box((s*.385,.016,.907),(.318,.308,.006),"steel",.002,collide=False)
        b.box((s*.385,.016,.929),(.114,.018,.040),"cr_ivory",.003,collide=False)
    b.cyl((0,.178,1.023),.016,.237,"white",.002)
    b.cyl((0,.080,1.14),.013,.207,"white",.002,FRONT)
    b.cyl((0,-.024,1.116),.014,.062,"white",.003)
    b.text("WAFAB",(-.745,-.458,.778),.032,"cr_green",FRONT,font="bold")
    r.lights.append(((x,y-.24,r.floor+1.449),(1.54,.09),(.89,.93,1.),2.4))


def neighbours(r):
    if r.name=="sink_1":
        srd(r,"left_dryer_cart",-1.58,-.148,.128,2)
        srd(r,"right_dryer_cart",1.585,-.118,-.095,1)
    elif r.name=="sink_2":
        hood(r,"neighbour_left",-2.203,.032)
        hood(r,"neighbour_right",2.207,.056)
    elif r.name=="mla":
        from . import nanolab_probe
        from .nanolab_neighbours import profilometer
        profilometer(r)
        nanolab_probe.build(r)
    elif r.name=="etcher_2":
        from .nanolab_neighbours import sts
        sts(r)
        srd(r,"dryer_cart",-1.799,-.087,.10,2)
    elif r.name=="multi_hotplate":
        from .nanolab_neighbours import oven
        oven(r)
        srd(r,"dryer_cart",1.879,.018,-.157,1)
    elif r.name in ("beaker", "spin", "squeeze"):
        hood(r,"extraction_bay",-2.402,.197)
        srd(r,"dryer_cart",1.823,.018,-.157,1)
    else:
        srd(r,"dryer_cart",-1.799,-.087,.10,2)
        utility_cabinet(r,"vacuum_service",(1.941,.219,r.floor),-.048)
    # The sidewall service modules face the aisle.
    utility_cabinet(r,"gas_panel",(-3.20,-1.423,r.floor),pi/2)
    utility_cabinet(r,"side_panel",(3.20,-1.0,r.floor),-pi/2)
