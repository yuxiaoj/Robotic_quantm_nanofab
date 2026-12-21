"""Unmarked, free spring tweezers. Local Z runs from the tip to the heel."""
from dataclasses import dataclass
from math import cos, pi, sin
from xml.etree.ElementTree import SubElement

from ..native import numbers


@dataclass(frozen=True)
class Tool:
    """Dimensions in mm, mass in g and equivalent stiffness in N m/rad."""
    model: str
    length: float
    width: float
    opening: float
    tip: float
    mass: float
    stiffness: float
    friction: float
    finish: str
    tip_thickness: float
    stock: float


TOOLS = {
    "steel": Tool("HOZAN P-891", 125, 9.5, 8, .6, 23, 3.1, .28, "alloy", .47, 2.3),
    "sharp": Tool("HOZAN P-655", 120, 10, 8, .2, 14, 1.9, .28, "alloy", .18, 1.2),
    "polymer": Tool("HOZAN P-640-P", 125, 10, 10, 1.2, 17, 2.4, .36, "pbt", .55, 1.3),
    "soft": Tool("HOZAN P-640-J", 125, 10, 10, 1.5, 17, 2.4, .72, "soft", .57, 1.3),
    "flat": Tool("HOZAN P-645-S", 125, 10, 10, 6, 17, 2.4, .36, "peek", .45, 1.3),
    "narrow": Tool("Ideal-tek 709.CF", 115, 11.5, 11.0, 3.5, 4, .70, .37, "carbon", .20, 1.6),
    "broad": Tool("Ideal-tek 710.CF", 115, 11.5, 8.0, 7.7, 4, .70, .37, "carbon", .20, 1.6),
}
FINISHES = {
    # Linear material parameters for MuJoCo. The Cycles gallery uses the names.
    "alloy": (".59 .65 .71", .94, .28),
    "chrome": (".66 .72 .78", .98, .19),
    "carbon": (".078 .083 .092", .05, .48),
    "soft": (".36 .39 .43", 0, .58),
    "peek": (".083 .094 .109", .03, .34),
    "pbt": (".89 .88 .84", .03, .32),
}
HANDLE = dict(priority="1", condim="6", friction=".82 .00325 .00015",
              solref=".006 1", solimp=".998 .999 .0003")


def mm(values):
    return numbers(x / 1000 for x in values)


def materials(root):
    assets = root.find("asset")
    for key, (rgba, metal, rough) in FINISHES.items():
        name = "tool_" + key
        if assets.find(f"material[@name='{name}']") is None:
            SubElement(assets, "material", name=name, rgba=rgba + " 1",
                       metallic=str(metal), roughness=str(rough),
                       specular=str(.3 + .4*metal), shininess=str(1 - rough))


def inertial(body, grams, center, extent):
    # Principal inertia of an equivalent rectangular mass distribution.
    x, y, z = [d*d for d in extent]
    moment = [grams * v * 1e-9 / 12 for v in (y+z, x+z, x+y)]
    SubElement(body, "inertial", pos=mm(center), mass=str(grams/1000),
               diaginertia=numbers(moment))


def solid(parent, name, pos, size, *, shape="box", **kw):
    return SubElement(parent, "geom", name=name, type=shape, pos=mm(pos),
                      size=mm(size), group="3", **kw)


def detail(parent, finish, pos, size, shape="box", **kw):
    return SubElement(parent, "geom", type=shape, pos=mm(pos), size=mm(size),
                      material="tool_"+finish, group="2", contype="0", conaffinity="0", **kw)


def contour(z, center, stock, width, radius):
    """Counter-clockwise section of a blade with a rolled edge."""
    rx, ry = stock/2, width/2
    radius = min(radius, .95*rx, .95*ry)
    points = []
    for i, (dx, dy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for j in range(4):
            angle = pi/2 * (i + j/3)
            points.append((center + dx*(rx-radius) + radius*cos(angle),
                           dy*(ry-radius) + radius*sin(angle), z))
    return points


def blade(root, body, name, sections, finish, *, radius=.10, collide=True):
    """A surface through (Z, X, thickness, width) sections, in mm."""
    rings = [contour(*section, radius) for section in sections]
    n = len(rings[0])
    top = n*(len(rings)-1)
    faces = []
    for i in range(1, n-1):
        faces.extend(((0, i+1, i), (top, top+i, top+i+1)))
    for row in range(0, top, n):
        for i in range(n):
            a, b = row+i, row+(i+1) % n
            faces.extend(((a, b, b+n), (a, b+n, a+n)))
    SubElement(root.find("asset"), "mesh", name=name, inertia="shell",
               vertex=mm(x for ring in rings for p in ring for x in p),
               face=" ".join(str(i) for f in faces for i in f))
    contact = HANDLE if collide else dict(contype="0", conaffinity="0")
    SubElement(body, "geom", type="mesh", mesh=name, name=name,
               material="tool_"+finish, group="2", **contact)


def replaceable_tip(jaw, spec, sign, center):
    # Two moulded pegs, a raised cross-head screw and the dark polymer spine.
    for z in (31, 36.6):
        x = center + sign*(1.4 - (z-28)*.04)
        detail(jaw, spec.finish, (x, 0, z), (1.05, .17), "cylinder",
               euler="0 1.57079633 0")
    x = center + sign*1.03
    detail(jaw, "chrome", (x, 0, 44), (1.7, .37), "cylinder", euler="0 1.57079633 0")
    for length, width in ((1.04, .19), (.19, 1.04)):
        detail(jaw, "peek", (x + sign*.37, 0, 44), (.007, width, length))


def tweezers(root, name, kind, pos, quat, *, span=.008, opening=None):
    """Add a passive tool. Units m and WXYZ. L/R close along +/-X.

    The optional span sets the nominal parallel grip. The handling bench
    supplies a catalog opening. Other stations can request a widened spring.
    """
    materials(root)
    spec = TOOLS[kind]
    gap = (1000*span + 6 if opening is None else opening*1000) / 2
    width, length = spec.width, spec.length
    pivot = length - 20
    relief = (gap - 500*span)/pivot
    stock = spec.stock
    handle = "carbon" if spec.finish == "carbon" else "alloy"
    tool = SubElement(root.find("worldbody"), "body", name=name,
                      pos=numbers(pos), quat=numbers(quat))
    SubElement(tool, "freejoint", name=name+"/pose")
    inertial(tool, .16*spec.mass, (0, 0, length-10), (2, width, 20))
    heel = [(pivot, 0, 2.2, width)]
    for i in range(13):
        t = pi*i/24
        heel.append((length-width/2*(1-sin(t)), 0, 2.2, max(.08, width*cos(t))))
    blade(root, tool, name+"/heel", heel, handle)

    for side, sign in (("L",-1), ("R",1)):
        jaw = SubElement(tool, "body", name=name+"/leaf_"+side)
        x = sign*(gap + stock/2)
        inertial(jaw, .42*spec.mass, (.81*x, 0, pivot*.57), (stock, width*.95, pivot*.89))
        SubElement(jaw, "joint", name=name+"/bend_"+side, type="hinge", axis=f"0 {sign} 0",
                   pos=mm((sign*.55, 0, pivot)), range=numbers((-.025, gap/pivot+.005)),
                   stiffness=str(spec.stiffness), damping=str(.004*spec.stiffness), armature="2e-5",
                   solreflimit=".004 1", solimplimit=".997 .999 .00003")
        # Flat faces give the fingers a distributed grip. Separate shank and
        # spring solids keep the empty space between the leaves open.
        blade(root, jaw, name+"/spring_"+side,
              [(70, x, stock, width), (pivot, sign*.55, 1.06, width)], handle)
        solid(jaw, name+"/grip_"+side, (x,0,59), (stock/2, width/2, 11), **HANDLE)
        blade(root, jaw, name+"/grip_surface_"+side,
              [(48,x,stock,width), (70,x,stock,width)], handle, collide=False)

        thick = spec.tip_thickness
        axis = sign*(gap+thick/2)
        tip_end = (3, axis-sign*3*relief, thick, spec.tip)
        end = (48, x, stock, width)
        if spec.finish == "alloy":
            sections = [tip_end, (17, x, .66*stock, .35*width),
                        (33, x, stock, .84*width), end]
        elif spec.finish == "carbon":
            land = 11.4 if kind == "narrow" else 11.3
            sections = [tip_end, (land, x, stock, spec.tip),
                        (land+5, x, stock, 3.6), (34, x, stock, 9), end]
        else:
            neck = 2.5 if kind == "flat" else 3.2
            sections = [tip_end, (10, axis, .86, neck),
                        (28, x, 2.7, 7.9), (44, x, 1.6, 9.6), end]
            replaceable_tip(jaw, spec, sign, x)
        blade(root, jaw, name+"/taper_"+side, sections, spec.finish)
        solid(jaw, name+"/tip_"+side, (axis-sign*1.5*relief, 0, 1.5),
              (thick/2, spec.tip/2, 1.5), euler=numbers((0, -sign*relief, 0)),
              priority="2", condim="4", friction=f"{spec.friction} .00004 .000001",
              solref=".004 1", solimp=".993 .998 .00008")
        blade(root, jaw, name+"/land_"+side,
              [(0,axis,thick*.87,spec.tip*.94), (.045,axis,thick,spec.tip),tip_end],
              spec.finish, radius=.035, collide=False)
    return tool


def paddle(root, name, pos, quat, *, span=.000675, padded=False):
    """Single spring jaw above a solid PELCO 6WF-style lower paddle.

    +X points to the top jaw and +Z from the leading edge to the heel.
    At .06 rad of squeeze the working faces are parallel and straddle X=0.
    """
    materials(root)
    tool = SubElement(root.find("worldbody"), "body", name=name, pos=numbers(pos), quat=numbers(quat))
    SubElement(tool, "freejoint", name=name+"/pose")
    inertial(tool, 16, (-.6, 0, 63), (1.8, 10.2, 130))
    face = 500*span
    x = -face-.4
    upper = 2.55
    length = 130
    pivot = 115
    angle = .06
    heel = [(pivot, (upper+x)/2, upper-x+.8, 9)]
    for i in range(13):
        t = pi*i/24
        heel.append((length-4.5*(1-sin(t)), (upper+x)/2, upper-x+.8, max(.08, 9*cos(t))))
    blade(root, tool, name+"/heel", heel, "alloy")
    offset = (upper*(1-cos(angle)) + pivot*sin(angle), 0,
              pivot*(1-cos(angle)) - upper*sin(angle))
    jaw = SubElement(tool, "body", name=name+"/leaf_R", pos=mm(offset), euler="0 -.06 0")
    inertial(jaw, 12, (upper, 0, 60), (1, 10.3, 114))
    SubElement(jaw, "joint", name=name+"/bend_R", type="hinge", pos=mm((upper,0,pivot)),
               axis="0 1 0", range="-.008 .067", stiffness="1.8", damping=".025", armature="2e-5",
               solreflimit=".004 1", solimplimit=".997 .999 .00003")
    for side, member, center in (("L", tool, x), ("R", jaw, upper)):
        front = [(8.5,20), (11,20), (13,16), (16,12.6), (19,10.7), (24,9.4), (29,9)]
        for j, ((start,w), (end,v)) in enumerate(zip(front,front[1:])):
            blade(root, member, name+f"/neck_{side}_{j}",
                  [(start,center,.8,w), (end,center,.8,v)], "alloy")
        blade(root, member, name+"/handle_"+side,
              [(29,center,.8,9), (pivot,center,.8,9)], "alloy", collide=False)
        solid(member, name+"/grip_"+side, (center,0,72), (.4,4.5,43), **HANDLE)
        ridge_x = center + (.4 if side == "R" else -.4)
        for i in range(28):
            detail(member, "alloy", (ridge_x,0,54+1.35*i), (.10,4), "capsule",
                   euler="1.57079633 0 0")

    # Flush sphere contacts give the cylinder a stable footprint. The underlying
    # metal also collides, slightly recessed behind the working faces.
    contact = dict(priority="2", condim="4", solref=".002 1", solimp=".999 .9999 .00002",
                   friction=(".72" if padded else ".35") + " .00025 .00001")
    surface = "soft" if padded else "chrome"
    blade(root, tool, name+"/paddle",
          [(0,x,.8,16), (.4,x,.8,18.4), (1.6,x,.8,20), (8.5,x,.8,20)],
          surface, collide=False)
    solid(tool, name+"/paddle_back", (x-.09,0,4.25), (.31,9.95,4.25), **HANDLE)
    for z in (.6, 4, 7.3):
        for y in (-7.8,-2.6,2.6,7.8):
            solid(tool, name+f"/tip_L_{z}_{y}", (x,y,z), (.4,), shape="sphere", **contact)
    wall_x, wall_height = (upper+.4+face)/2, upper+.4-face
    solid(jaw, name+"/stop", (wall_x,0,8.9), (wall_height/2,9.94,.4), **HANDLE)
    detail(jaw, "alloy", (wall_x,0,8.91), (wall_height/2,10,.42))
    for i in range(6):
        y = (i-2.5)*3.3
        finger = face+.35
        solid(jaw, name+f"/finger_back_{i}", (finger+.09,y,6), (.26,1.08,2.5), **HANDLE)
        detail(jaw, surface, (finger,y,6), (.35,1.11,2.54))
        for z in (4, 7.1):
            solid(jaw, name+f"/tip_R_{i}_{z}", (finger,y,z), (.35,), shape="sphere", **contact)
    return tool
