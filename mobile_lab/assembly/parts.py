"""Machined parts for the assembly bench. Construction dimensions are in millimetres."""
from dataclasses import dataclass
from math import cos, pi, sin, tau
from xml.etree.ElementTree import SubElement

import numpy as np

from ..handling.tools import mm
from ..native import numbers


@dataclass(frozen=True)
class Screw:
    name: str
    thread: str
    diameter: float
    length: float
    pitch: float
    head: float
    height: float
    key: float
    depth: float
    plate: float          # Stack thickness above the first thread, including the washer
    grams: float
    torque: float         # Minimum residual tightening torque, N m

    @property
    def travel(self):
        return self.length - self.plate

    @property
    def socket(self):
        return self.key + .05


# ISO 4762 and ASME B18.3. Stack and preload are choices for these fixtures.
SCREWS = {
    "small": Screw("small", "M2 × 0.4", 2., 5., .4, 3.8, 2., 1.5, 1., 1.8, .24, .015),
    "large": Screw("large", "M3 × 0.5", 3., 8., .5, 5.5, 3., 2.5, 1.6, 3., .82, .055),
    "post": Screw("post", "¼-20 UNC", 6.35, 12.7, 1.27, 9.525, 6.35, 4.7625, 3.175, 5.5, 5.6, .15),
}
FINISHES = {
    "steel": (".56 .59 .61", .95, .24),
    "satin_steel": (".55 .57 .59", .94, .32),
    "aluminum": (".75 .78 .79", .92, .29),
    "anodized": (".043 .048 .056", .72, .37),
    "oxide": (".125 .14 .17", .83, .29),
    "rubber": (".04 .044 .052", .03, .60),
    "bench_mat": (".082 .195 .23", .02, .68),
    "overmold": (".023 .42 .35", .05, .4),
    "brass": (".80 .55 .24", .95, .30),
    "silicon": (".145 .131 .31", .78, .18),
    "gold": (".87 .59 .23", .92, .22),
    "resin": (".10 .113 .13", .12, .39),
}
HARD = dict(solref=".002 1", solimp=".998 .9998 .0001")
HEX_CONTACT = dict(solref=".002 1", solimp=".9999 .9999 .00001",
                   condim="3", friction=".26 .00004 .00001")
TOOL_CONTACT = dict(solref=".004 1", solimp=".995 .999 .00012",
                    condim="4", friction=".76 .001 .0001")
DISPLAY = dict(contype="0", conaffinity="0", group="2")
DOWN = "-1.57079632679 0 0"


def materials(root):
    for key, (color, metal, rough) in FINISHES.items():
        SubElement(root.find("asset"), "material", name=key, rgba=color+" 1",
                   metallic=str(metal), roughness=str(rough),
                   specular=str(.22+.65*metal), shininess=str(1-rough))


def body(parent, name, pos=(0, 0, 0), **kwargs):
    return SubElement(parent, "body", name=name, pos=mm(pos), **kwargs)


def loose(parent, name, pos, grams, center, inertia, **orientation):
    b = body(parent, name, pos, **orientation)
    SubElement(b, "freejoint", name=name+"/pose")
    SubElement(b, "inertial", mass=str(grams*.001), pos=mm(center), diaginertia=numbers(inertia))
    return b


def shape(parent, kind, pos, size, mat=None, **kw):
    """Primitive dimensions follow MJCF half lengths. Unfinished parts are colliders."""
    if mat is None:
        kw.setdefault("group", "3")
    else:
        kw.update(material=mat)
        if "contype" not in kw:
            kw.update(DISPLAY)
    return SubElement(parent, "geom", type=kind, pos=mm(pos), size=mm(size), **kw)


def mesh(root, parent, name, vertices, faces, mat=None, **kw):
    assets = root.find("asset")
    if assets.find(f"mesh[@name='{name}']") is None:
        attributes = {}
        if faces is not None:
            attributes.update(face=" ".join(map(str, np.asarray(faces).ravel())), inertia="shell")
        SubElement(assets, "mesh", name=name, vertex=mm(np.asarray(vertices).ravel()), **attributes)
    if mat:
        kw.update(material=mat, **DISPLAY)
    else:
        kw.setdefault("group", "3")
    return SubElement(parent, "geom", type="mesh", mesh=name, **kw)


def loft(root, parent, name, rings, mat, **kw):
    """Join equal-length closed rings around a closed cross section."""
    points = np.asarray(rings)
    rows, n = points.shape[:2]
    a = np.arange(rows*n).reshape(rows,n)
    b = np.roll(a,-1,axis=1)
    c, d = np.roll(b,-1,axis=0), np.roll(a,-1,axis=0)
    faces = np.column_stack((a.ravel(),b.ravel(),c.ravel(),a.ravel(),c.ravel(),d.ravel()))
    return mesh(root, parent, name, points, faces, mat, **kw)


def angles(n):
    return np.arange(n)*tau/n


def hexagon(flats, n=48):
    theta = (angles(n)+pi/6) % (pi/3) - pi/6
    return .5*flats/np.cos(theta)


def lathe(root, parent, name, profile, mat, n=48, **kw):
    """Outer profile up, inner profile down. Radius arrays allow polygonal sections."""
    t = angles(n)
    rings = [np.column_stack((r*np.cos(t), r*np.sin(t), np.full(n,z))) for z,r in profile]
    return loft(root,parent,name,rings,mat,**kw)


def annulus(root, parent, name, outer, inner, bottom, top, mat, bevel=.10, **kw):
    b = bevel
    profile = [(bottom,outer-b), (bottom+b,outer), (top-b,outer),
               (top,outer-b), (top,inner+b), (top-b,inner),
               (bottom+b,inner), (bottom,inner+b)]
    return lathe(root,parent,name,profile,mat,**kw)


def collar(parent, radius, outer, bottom, top, *, n=12, xy=(0, 0), **kw):
    """Separate planar walls leave the clearance hole open in collision space."""
    half_length = (outer-radius)*.5
    half_width = outer*np.tan(pi/n)
    for a in angles(n):
        x, y = np.array(xy) + (radius+half_length)*np.array([cos(a), sin(a)])
        shape(parent, "box", (x,y,(top+bottom)/2), (half_length, half_width,(top-bottom)/2),
              euler=numbers((0,0,a)), **kw)


def thread(root, parent, name, diameter, pitch, z0, z1, mat):
    """60-degree right-hand V helix with truncated crest and root."""
    radius = diameter/2
    depth = .60*pitch
    a = np.arange(0,(z1-z0)/pitch+.93,1/24)*tau
    turns = z0 + pitch*(a/tau-.45)
    xy = np.column_stack((np.cos(a),np.sin(a)))
    profile = [(-.42,radius-depth),(-.07,radius),(.07,radius),(.42,radius-depth)]
    strips = []
    for phase, r in profile:
        z = turns+phase*pitch
        edge = (np.minimum(z-z0,z1-z)+.03).clip(0,depth)
        r = np.minimum(radius-depth+edge,r)
        strips.append(np.column_stack((xy*r[:,None],np.clip(z,z0,z1))))
    i = np.arange(len(a)-1)
    rows = []
    for k in range(len(profile)-1):
        j = i+k*len(a)
        rows.append(np.column_stack((j,j+1,j+1+len(a),j,j+1+len(a),j+len(a))))
    mesh(root,parent,name,strips,rows,mat)
    shape(parent,"cylinder",(0,0,(z1+z0)/2),(radius-depth+.002,(z1-z0)/2),mat)


def screw_head(root, parent, s, pos=(0,0,0)):
    r, t = s.head/2, s.height
    b = min(.18, t*.05)
    h = hexagon(s.socket)
    profile = [(0,r-b), (b,r), (t-b,r), (t,r-b),
               (t,h+b*.55), (t-b*.55,h), (t-s.depth,h),
               (t-s.depth,.035), (0,.035)]
    lathe(root,parent,"shcs/"+s.name,profile,"steel",pos=mm(pos))


def screw(root, s, pos, yaw):
    # Small screws need extra rotational inertia for stable tip and socket contacts
    # at 1 ms, as in the fridge assembly. Translational masses stay at physical scale.
    name = "screw/"+s.name
    scale = (s.diameter/3)**2
    b = loose(root.find("worldbody"),name,pos,s.grams,(0,0,-.09*s.length),
              np.array([1.4e-7,1.4e-7,2e-7])*scale,euler=numbers((0,0,yaw)))
    body(b,name+"/axis",euler=DOWN)
    screw_head(root,b,s)
    thread(root,b,name+"/thread",s.diameter,s.pitch,-s.length,-.5*s.pitch,"steel")
    shape(b,"cylinder",(0,0,-.25*s.pitch),(s.diameter/2,.25*s.pitch),"steel")
    shape(b,"cylinder",(0,0,-s.length/2),(s.diameter/2,s.length/2),name=name+"/shaft",
          friction=".28 .00001 .00001",**HARD)
    # The outside of the head is smooth to a gripping tool. The driver bit instead
    # sees the six internal flats and a floor. Reserve bits 4/8/16 for this pair.
    gap = .18
    shape(b,"cylinder",(0,0,(s.height+gap)/2),(s.head/2,(s.height-gap)/2),
          name=name+"/head",contype="4",conaffinity="3",**HARD)
    floor = s.height-s.depth
    shape(b,"cylinder",(0,0,(floor+gap)/2),(s.head/2,(floor-gap)/2),
          contype="16",conaffinity="8",**HEX_CONTACT)
    collar(b,s.socket/2,s.head*.46,floor,s.height,n=6,contype="16",conaffinity="8",**HEX_CONTACT)
    return b


def blade_length(s):
    return 100. if s.name=="post" else 60.


def handle_scale(s):
    return 1.68 if s.name=="post" else 1.


def driver(root, s, pos):
    """Unmarked hex drivers. The two micro handles follow Wera 2054 proportions."""
    name = "driver/"+s.name
    r = handle_scale(s)
    shaft = blade_length(s)
    b = loose(root.find("worldbody"),name,pos,22*r**2,(0,0,shaft+44),
              np.array([3.5e-5,3.5e-5,1.e-6])*r**3,euler=DOWN)
    flats = s.key-.02
    chamfer = .125*s.key
    # A single convex bit transfers torque directly to the six socket flats.
    a = angles(6)+pi/6
    def ring(width, z):
        x, y = width/np.sqrt(3)*np.array([np.cos(a),np.sin(a)])
        return np.column_stack((x,y,np.full(6,z)))

    points = [ring(flats*.84,0),ring(flats,chamfer),ring(flats,7)]
    g = mesh(root,b,name+"/bit",points,None,contype="8",conaffinity="1",**HEX_CONTACT)
    g.set("name",name+"/bit")
    profile = [(0,hexagon(flats*.84)),(chamfer,hexagon(flats)),
               (shaft,hexagon(flats)),(shaft,.05),(0,.05)]
    lathe(root,b,name+"/shank",profile,"oxide")
    shape(b,"cylinder",(0,0,(shaft+7)/2),(flats*.54,(shaft-7)/2),**HARD)
    rubber = [(0,.05),(0,2.9),(.7,3.46),(18,3.67),(24,4.17),(32,5.46),
              (72,5.46),(81,4.68),(86,4.44),(87,3.9),(87,.05)]
    lathe(root,b,name+"/handle",[(shaft+z,r*w) for z,w in rubber],"rubber")
    rad = hexagon(11.56)
    profile = [(29,5.0),(33,rad-.16),(34,rad),(66,rad),(67,rad-.12),
               (72,5.40),(72,4.50),(29,4.50)]
    lathe(root,b,name+"/grip",[(shaft+z,r*w) for z,w in profile],"overmold")
    cap = [(87.05,.05),(87.05,4.5),(88.3,5.61),(94,5.7),(96.4,5.1),(97,4.1),(97,.05)]
    lathe(root,b,name+"/cap",[(shaft+z,r*w) for z,w in cap],"resin")
    for z in (4,8,12):
        annulus(root,b,name+"/bead"+str(z),4.08*r,3.42*r,shaft+z,shaft+z+1.25,"overmold")
    shape(b,"cylinder",(0,0,shaft+14),(4*r,14),**TOOL_CONTACT)
    shape(b,"cylinder",(0,0,shaft+82.5),(5.7*r,14.5),**TOOL_CONTACT)
    grip = mesh(root,b,name+"/grip_hull",
                [ring(11.56*r,shaft+32),ring(11.56*r,shaft+68)],None,**TOOL_CONTACT)
    grip.set("name",name+"/grip_hull")
    return b


def receiver(root, s, pos, pad, pad_pos):
    """Loose screw catches a pitch-coupled hinge and slide at the first thread."""
    name = "thread/"+s.name
    b = body(root.find("worldbody"),name,np.array(pos)+(0,0,s.length))
    SubElement(b,"inertial",mass=".0001",pos="0 0 0",diaginertia="1e-9 1e-9 1e-9")
    SubElement(b,"joint",type="slide",axis="0 0 -1",name=name+"/travel",
               range=mm((-.4,s.travel+.6)),armature="1",solreflimit=".002 1")
    SubElement(b,"joint",type="hinge",axis="0 0 -1",name=name+"/angle",
               frictionloss=str(s.torque*.018),damping="1e-5",armature="1e-6",
               solreffriction=".002 1",solimpfriction=".999 .999 .001")
    body(b,name+"/axis",euler=DOWN)
    eq = root.find("equality")
    precision = dict(solref=".002 1",solimp=".999 .9999 .0001")
    SubElement(eq,"joint",joint1=name+"/angle",joint2=name+"/travel",
               polycoef=numbers((0,1000*tau/s.pitch,0,0,0)),**precision)
    SubElement(eq,"weld",name=name+"/weld",body1=name+"/axis",body2="screw/"+s.name+"/axis",
               active="false",**precision)
    shape(b,"cylinder",(0,0,-s.length-.3),(s.diameter/2,.3),name=name+"/start",**HARD)
    # This pair models the compressible bearing face. Its torsional friction and
    # the lead angle yield K*D*F with K=.20, following the fridge bench's preload model.
    mask = dict(contype="0",conaffinity="0")
    shape(b,"sphere",(0,0,0),(.3,),name=name+"/seat",**mask)
    shape(pad,"box",np.array(pad_pos)-(0,0,1.3),(1.25,1.25,1),name=name+"/pad",**mask)
    mu = (.20*s.diameter-s.pitch/tau)*.001
    # The movable fork has a smaller reduced mass than a fixed sample platen.
    impedance = ".9997 .9997 .001" if s.name=="post" else ".99 .99 .001"
    SubElement(root.find("contact"),"pair",geom1=name+"/seat",geom2=name+"/pad",condim="4",
               friction=numbers((.02,.02,mu,.0001,.0001)),solref=".006 1",solimp=impedance)
