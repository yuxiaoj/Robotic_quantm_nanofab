"""Articulated cable carrier between the MLA X saddle and the Y carriage."""
from math import pi, sin
import xml.etree.ElementTree as ET

from .props import screw

# A 150 mm carriage stroke pays out four pitches from the lower run
# and adds four to the upper. Six links turn through a semicircle.
PITCH = .01875
LINKS = 20
HALF_TURN = 6


def angle(i, travel=0.):
    start = 10 - travel / (2 * PITCH)
    return pi * min(1., max(0., (i + .5 - start) / HALF_TURN))


def build(r):
    r.hide.extend(("Cable track", "Link pin"))
    region = [((.198,-.163,.002),(.246,.160,.056))]
    r.trim_mesh.update({"stage_x__black.obj":region,"stage_x__steel.obj":region})
    r.material("carrier_jacket","e6c78e",.06,.32)
    base = r.body("carrier_rail",(.225,.084,.018),parent="@stage_x")
    base.box((-.006,-.091,-.010),(.057,.268,.004),"anodized",.001)
    for sign in (-1,1):
        base.box((sign*.022,-.091,-.006),(.002,.265,.006),"black",.0006,collide=False)
    parent = base.name
    for i in range(LINKS):
        bend = angle(i)-angle(i-1)
        joint = dict(type="hinge",axis=(-1,0,0),range=(-bend-.008,pi/HALF_TURN-bend+.042),
                     armature=.000002,damping=.00021,frictionloss=.00007,
                     solreflimit=(.003,1.),solimplimit=(.981,.998,.001))
        link = r.body(f"carrier_{i:02d}",(0,-PITCH if i else 0,0),(-bend,0,0),
                      parent=parent,mass=.0074,joint=joint)
        parent = link.name
        mid = -PITCH*.5
        link.box((0,mid,0),(.038,PITCH-.0006,.014),None)
        for side in (-1,1):
            link.box((side*.018,mid,0),(.0036,.0198,.013),"plastic",.00135,collide=False)
            link.cyl((side*.0198,-.0015,0),.00345,.001,"anodized",
                     rot=(0,pi/2,0),collide=False,n=16)
            link.box((0,mid,side*.0068),(.038,.0052,.0018),"black",.0008,collide=False)
        for j in range(4):
            link.cyl((-.0117+.0078*j,mid,0),.0036,.0196,
                     "rubber" if j==2 else "carrier_jacket",rot=(pi/2,0,0),collide=False,n=18)
    height = PITCH / sin(pi/(2*HALF_TURN))
    # Subtract the Y stage's offset relative to the X saddle.
    top = r.body("carrier_bracket",(.225,.084-6*PITCH+.027,.018+height-.058),parent="@stage_y")
    top.box((-.032,.016,-.004),(.101,.030,.013),"anodized",.0015)
    top.box((-.044,.016,.004),(.034,.022,.009),"silver",.001,collide=False)
    for x in (-.048,.011):
        screw(top,(x,.018,.009 if x<0 else .00275),.003)
    top.text("X / Y",(-.010,.014,.0028),.005,"label",font="mono")


def constrain(root):
    """Pin the return to the bracket. Adjacent links pivot through contact and stops."""
    name = f"room/carrier_{LINKS-1:02d}"
    link = root.find(f".//body[@name='{name}']")
    bracket = root.find(".//body[@name='room/carrier_bracket']")
    ET.SubElement(link, "site", name="carrier_tip", pos=f"0 -{PITCH} 0", size=".001")
    ET.SubElement(bracket, "site", name="carrier_anchor", size=".001")
    ET.SubElement(root.find("equality"),"connect", name="carrier_loop",
                  site1="carrier_tip",site2="carrier_anchor",
                  solref=".003 1",solimp=".99 .999 .002")


def reset(sim):
    """Fit the chain to the seeded stage before the first integration step."""
    y = sim.q("stage_y")
    for i in range(LINKS):
        bend = angle(i,y)-angle(i-1,y)
        sim.d.joint(f"room/carrier_{i:02d}").qpos[0] = bend - (angle(i)-angle(i-1))
