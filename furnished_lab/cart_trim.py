"""Machined mounting plates, cable ducts and hub fasteners on the swerve base."""
from itertools import product
from math import pi, sin, cos
from rooms.scene import Room
from rooms.props import FRONT
from .workstations import add_body

AXLE=(0,pi/2,0)


def screw(body,x,y,z,r=.004,side=0):
    angle=AXLE if side else 0
    body.cyl((x,y,z),r,.0016,"chrome",.0003,angle,False,n=16)
    body.cyl((x+side*.00085,y,z if side else z+.00085),r*.53,
             .00016,"black",rot=angle,collide=False,n=6)


def trim(root):
    """All pieces lie on fixed plates. They add no contact mass or friction."""
    world=root.find("worldbody")
    r=Room("Swerve base")
    b=r.body("chassis_hardware")
    b.box((0,-.010,.314),(.285,.258,.013),"aluminum",.002,collide=False)
    for sx,sy in product((-1,1),repeat=2):
        x,y=.13*sx,.104*sy-.01
        b.cyl((x,y,.321),.009,.002,"silver",.0003,collide=False)
        screw(b,x,y,.3226,.0062)
        screw(b,sx*.272,sy*.263,.3096)
        b.box((sx*.049,sy*.023,.415),(.006,.033,.092),
              "aluminum",.002,collide=False)
        for h in (.385,.445):
            screw(b,.0528*sx,sy*.023,h,.0051,side=sx)
        for h in (.238,.290):
            screw(b,.3036*sx,sy*.257,h,.0048,side=sx)
    b.box((0,-.053,.785),(.031,.018,.842),"charcoal",.002,collide=False)
    for h in (.386,.538,.884,1.164):
        b.box((0,-.059,h),(.077,.010,.016),"anodized",.0014,collide=False)
        for x in (-.025,.025):
            b.cyl((x,-.065,h),.003,.002,"steel",rot=FRONT,collide=False,n=12)
    # Removable service panel with a recessed serial plate on the rear.
    b.box((0,-.288,.278),(.197,.003,.039),"graphite",.001,collide=False)
    b.text("YAM-7   DUO",(0,-.2897,.277),.014,"white",FRONT,font="bold")
    for side in (-1,1):
        b.box((side*.244,-.290,.246),(.017,.004,.006),"ledgreen",.001,collide=False)
        b.cyl((side*.087,-.290,.278),.003,.0013,"silver",rot=FRONT,collide=False,n=12)
    r.material("graphite","252729",.52,.33,"powder")
    add_body(root,b,r.materials,parent=world.find("body[@name='chassis']"),attach=True)
    for i in range(4):
        b=r.body(f"wheel_hardware_{i}")
        for s in (-1,1):
            for j in range(6):
                a=pi*j/3
                screw(b,s*.0313,.036*cos(a),.036*sin(a),.0032,side=s)
            b.cyl((s*.0328,0,0),.022,.0022,"steel",.001,AXLE,False)
        parent=world.find(f".//body[@name='wheel{i}']")
        add_body(root,b,r.materials,parent=parent,attach=True)
