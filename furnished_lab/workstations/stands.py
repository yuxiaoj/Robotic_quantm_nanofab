"""Workstation stands sized for the gaps between the native instruments."""
from itertools import product
from math import pi

from rooms.props import FRONT, screw


def leaf(r):
    """Clamp a shallow return to the left side of the transfer/coater bench."""
    b = r.body("computer/return", (1.235,-4.16,.900))
    top = r.material("console_laminate","dce1de",.04,.37)
    b.box((-.163,0,-.015),(.326,.540,.030),top,.0016)
    for y in (-.196,.172):
        b.box((-.150,y,-.044),(.288,.028,.028),"steel",.0013)
        b.box((.014,y,-.076),(.035,.040,.057),"steel",.0015)
        b.rod((.011,y,-.091),(-.263,y,-.056),.011,"silver")
        for z in (-.065,-.084):
            b.cyl((-.006,y,z),.0046,.006,"chrome",rot=(0,pi/2,0),collide=False,n=6)
    return b


def _caster(r, b, i, pos):
    """Single crowned polyurethane tire on a steel swivel caster."""
    axle = (0, pi/2, 0)
    h = r.body(b.name+f"/yoke{i}", pos, rot=(-.09,.13,.06,-.05)[i], parent=b.name, mass=.231,
               joint=dict(type="hinge",axis=(0,0,1),frictionloss=.017,damping=.0014))
    h.cyl((0,0,.060), .023,.022, "steel", .0011)
    h.cyl((0,0,.066), .024,.0026,"charcoal",.00064,collide=False)
    h.cyl((0,.013,0), .004,.052, "chrome", .00031,axle,False)
    for side in (-1,1):
        h.box((side*.018,.006,.026),(.004,.026,.070),"steel",.0012,rot=(.243,0,0))
        h.cyl((side*.022,.013,0),.0064,.004,"steel",rot=axle,collide=False,n=6)
    if pos[1] < 0:
        h.box((0,-.032,.033),(.034,.016,.007),"black",.002)
        for side in (-1,1):
            h.rod((side*.019,-.029,.033),(side*.019,.013,.009),.0032,"steel",False)
        h.text("STOP",(0,-.032,.03656),.0041,"paper",font="bold")
    wheel = r.body(b.name+f"/wheel{i}", (0,.013,0), parent=h.name, mass=.202, friction=.9,
                   joint=dict(type="hinge",axis=(1,0,0),damping=.0023,frictionloss=.048))
    wheel.sphere((0,0,0),(.013,.043,.043),None)
    wheel.cyl((0,0,0),.043,.024,"rubber",.006,axle,False,n=48)
    for side in (-1,1):
        wheel.cyl((side*.0115,0,0),.027,.0026,"plastic",.00053,axle,False)
        wheel.cyl((side*.013,0,0),.012,.0026,"silver",.00056,axle,False)


def mobile_cart(r, name, pos, yaw):
    x,y,height = pos
    b = r.body(name,(x,y,0),yaw,mass=17.2)
    frame = r.material("post_enamel","ccd2d5",.13,.336,"powder")
    laminate = r.material("console_laminate","e4e3db",.047,.48)
    b.box((0,0,height-.015), (.70,.60,.03),laminate,.0038)
    b.box((0,0,height-.027), (.701,.601,.006),"charcoal",.0011,collide=False)
    b.box((0,0,.217), (.645,.494,.022),frame,.0018)
    for side in (-1,1):
        b.box((side*.317,0,.237),(.007,.446,.028),frame,.0012)
        b.box((side*.313,0,height-.052),(.027,.50,.044),frame,.0016)
        b.box((0,side*.247,height-.052),(.619,.028,.044),frame,.002)
    corners = product((-.307,.307),(-.243,.243))
    for i,(x,y) in enumerate(corners):
        mid, span = (height+.084)/2, height-.144
        b.box((x,y,mid),(.031,.031,span),frame,.0021)
        b.box((x,y,.123),(.040,.040,.019),"steel",.0015,collide=False)
        for z in (.22,height-.074):
            b.box((x,y,z),(.038,.038,.041),frame,.0011,collide=False)
            screw(b,(x,y-.01938,z),.0034,-1)
        _caster(r,b,i,(x,y,.043))
    # Recessed pull below the front lip.
    for x in (-.133,.133):
        b.cyl((x,-.281,height-.060),.010,.044,"steel",.001,FRONT)
    b.box((0,-.294,height-.065),(.280,.019,.019),"plastic",.006)
    return b
