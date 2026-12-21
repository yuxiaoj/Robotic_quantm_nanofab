"""Free tweezer selection, silicon pickup and release at a mobile workbench."""
import math
import random
from xml.etree.ElementTree import SubElement

import mujoco as mj
import numpy as np
from scipy.spatial.transform import Rotation

from ..native import numbers
from ..room import bench, box, SILVER
from .tools import TOOLS, paddle, tweezers


GOALS = {
    "tweezer.transfer": (
        "Use the loose tweezers on the bench to pick up both the silicon chip and the wafer. "
        "Choose any tools and work in either order. Lift each sample at least 10 mm clear of "
        "its support, hold it face up and level within 15° for 0.2 s, then set it back down "
        "on its support and let go. Keep your hands off both samples."
    ),
}
SMALL = .005
WAFER = .150
THICKNESS = {"chip": .000525, "wafer": .000675}
SILICON_KG_M3 = 2330
PAD = ".13 .37 .48 1"
BLACK = ".082 .102 .112 1"
WHITE = ".9 .878 .814 1"
TIP_FRAME = Rotation.from_euler("x", math.pi/2)
PADDLE_FRAME = TIP_FRAME * Rotation.from_euler("z", math.pi/2)
SEAT = dict(friction=".54 .0002 .00001", solref=".0025 1", solimp=".999 .9999 .00004")


def layout(seed):
    """Positions in metres. Seed shuffles both the tools and sample stations."""
    rng = random.Random(seed)
    order = list(TOOLS) + ["paddle"]
    rng.shuffle(order)
    slots = {}
    for i, kind in enumerate(order):
        x = (i-3.5)*.109 + rng.uniform(-.009,.009)
        y = .26 + rng.uniform(-.045,.045)
        yaw = rng.uniform(-.15,.15)
        slots[f"tool{i}"] = kind, (x, y), yaw
    left = 1 if seed%2 else -1
    stations = {}
    for name, side in (("wafer",left), ("chip",-left)):
        stations[name] = (side*rng.uniform(.81,.96), rng.uniform(.20,.31),
                          1.018 + THICKNESS[name]/2)
    return slots, stations


def cylinder(body, pos, r, h, color, *, collide=True, **kw):
    return SubElement(body, "geom", type="cylinder", pos=numbers(pos),
                      size=numbers((r,h/2)), rgba=color, contype=str(int(collide)),
                      conaffinity=str(int(collide)), **kw)


def mount_tools(root, slots):
    world = root.find("worldbody")
    box(world,(0,.203,.904),(.942,.303,.008),BLACK)
    box(world,(0,.203,.909),(.936,.297,.002),PAD)
    for name, (kind, xy, yaw) in slots.items():
        frame = Rotation.from_euler("z", yaw)
        rack = SubElement(world,"body",pos=numbers((*xy,.910)),euler=numbers((0,0,yaw)))
        length = .130 if kind=="paddle" else .001*TOOLS[kind].length
        # Two narrow supports leave access to the grip from either side.
        for y in (-.049, .012-length):
            box(rack,(0,y,.0025),(.036,.021,.005),SILVER)
            box(rack,(0,y,.031),(.022,.008,.052),BLACK)
            box(rack,(0,y,.0585),(.025,.007,.003),WHITE,**SEAT)
        if kind=="paddle":
            q = frame*PADDLE_FRAME
            z = .970 + .0008 + THICKNESS["wafer"]/2
            paddle(root, name, (*xy,z), np.roll(q.as_quat(),1))
        else:
            spec = TOOLS[kind]
            q = frame*TIP_FRAME
            z = .970 + .0005*spec.width
            tweezers(root, name, kind, (*xy,z), np.roll(q.as_quat(),1),
                     span=SMALL, opening=.001*spec.opening)


def carrier(body, key):
    """Open transfer cases on the original posts, with tool-access notches."""
    liner = ".24 .29 .34 1"
    if key == "chip":
        box(body, (0,0,.108), (.048,.040,.004), liner, name="chip/case_floor")
        for side in (-1,1):
            box(body, (side*.023,0,.115), (.002,.040,.010), BLACK,
                name=f"chip/case_side{side}")
            for half in (-1,1):
                box(body, (half*.016,side*.019,.115), (.012,.002,.010),
                    BLACK, name=f"chip/case_lip{side}_{half}")
        return

    # An opposed pair of tabs on either side of each 45 mm paddle window.
    # The 1.5 mm radial gap allows the wafer to slide before it meets a wall.
    cylinder(body, (0,0,.108), .084, .004, liner, name="wafer/case_floor")
    for quadrant in range(4):
        for j in range(7):
            angle = math.radians(quadrant*90 + 21 + j*8)
            pos = (.079*math.cos(angle),.079*math.sin(angle),.115)
            box(body, pos, (.005,.0115,.010), BLACK,
                name=f"wafer/case_lip{quadrant}_{j}", euler=numbers((0,0,angle)))


def station(root, key, pos):
    world = root.find("worldbody")
    x, y, z = pos
    body = SubElement(world,"body",name=key+"/support",pos=numbers((x,y,.9)))
    radius = .053 if key == "wafer" else .032
    box(body,(0,0,.002),(.29,.27,.004),PAD)
    cylinder(body,(0,0,.010), radius*1.4,.012,SILVER)
    cylinder(body,(0,0,.055), radius*.68,.078,BLACK)
    cylinder(body,(0,0,.099), radius,.01,SILVER)
    cylinder(body,(0,0,.105), radius,.002,BLACK)
    carrier(body, key)
    for i in range(3):
        theta = math.pi/2 + i*2*math.pi/3
        dx, dy = math.cos(theta), math.sin(theta)
        cylinder(body, (radius*1.17*dx,radius*1.17*dy,.016),.003,.0002,BLACK,collide=False)
        if key == "wafer":
            p = (.039*dx,.039*dy)
            cylinder(body, (*p,.1125),.003,.005,WHITE)
            # Rounded PEEK posts provide three independent analytic contacts.
            SubElement(body,"geom",name=f"{key}/seat{i}",type="sphere",pos=numbers((*p,.115)),
                       size=".003",rgba=WHITE,**SEAT)
    if key == "chip":
        # A raised ridge leaves both long edges accessible to the jaws.
        box(body,(0,0,.114),(.003,.014,.008),WHITE,name="chip/seat",**SEAT)

    sample = SubElement(world, "body", name=key, pos=numbers(pos))
    SubElement(sample, "freejoint", name=key+"/pose")
    kwargs = dict(name=key+"/sample", density=str(SILICON_KG_M3), **SEAT)
    if key == "wafer":
        cylinder(sample, (0,0,0), WAFER/2, THICKNESS[key], ".20 .25 .35 1",
                 material="si_polished", **kwargs)
    else:
        box(sample, (0,0,0), (SMALL,SMALL,THICKNESS[key]), ".14 .16 .32 1",
            material="si_polished", **kwargs)
        top = THICKNESS[key]/2
        for side in (-1,1):
            for v in np.linspace(-.00182,.00182,8):
                for a,b in ((v,.00215*side),(.00215*side,v)):
                    box(sample,(a,b,top+.000001),(.00016,.00016,.000002),".93 .68 .30 1",
                        name=f"gold_{a:.7f}_{b:.7f}", mass="0",collide=False)
        for i in range(3):
            for j in range(3):
                box(sample,((i-1)*.00114,(j-1)*.00114,top+.000001),
                    (.00105,.00105,.000002),".22 .31 .48 1",mass="0",collide=False)


def build(root, task, seed):
    slots, stations = layout(seed)
    bench(root.find("worldbody"),0,.45,2.40,.90,.90)
    SubElement(root.find("asset"), "material", name="si_polished", metallic=".82",
               roughness=".15", specular=".88", shininess=".84")
    mount_tools(root, slots)
    for key, position in stations.items():
        station(root, key, position)
    return (0., -.62, 0.)


def shot(title, center, offset, lens):
    return dict(title=title,target=list(center),eye=list(np.add(center,offset)),lens=lens)


def shots(m,d,task,seed):
    slots, _ = layout(seed)
    samples = {}
    for key, title, offset in (
        ("wafer","Wafer on three posts",(.26,.13,.28)),
        ("chip","Chip on its support",(.026,.033,.038)),
    ):
        samples[key] = shot(title,d.body(key).xpos,offset,76)
    views = {
        "overview": shot("Tweezer workbench", (0,.16,.86),(-1.98,-1.85,1.76), 40),
        "rack": shot("Tool rests", (0,.204,.975),(.22,.56,1.30), 50),
        **samples,
    }
    for name, (kind, _, _) in slots.items():
        if kind == "paddle":
            title = "PELCO Pro 6WF · 20 mm paddle"
            target, offset = (.0032,0,.0025), (.060,.059,-.048)
            lens = 110
        else:
            spec = TOOLS[kind]
            title = f"{spec.model} · {spec.tip:g} mm tips"
            target, offset = (0,0,.003), (.036,.052,-.012)
            lens = 109 if spec.tip < 2 else 87
        body = d.body(name)
        axes = body.xmat.reshape(3,3)
        views["tip-"+kind] = shot(title, body.xpos + axes @ target, axes @ offset, lens)
    return views


from .grade import Monitor


def replay(m, d, task, seed):
    from .reference import sequence
    yield from sequence(m,d,task,seed)
