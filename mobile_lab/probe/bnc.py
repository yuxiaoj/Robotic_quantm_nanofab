"""Four flexible coaxial leads and two contact-driven BNC bayonets.

The slot walls, pockets and display meshes come from the laboratory's
SR830 coupling nut. That assembly pointed along +Y. Here the insertion
axis points down, so a positive turn about local -Z locks clockwise.
"""
import math
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np

from furnished_lab.workstations import add_body
from furnished_lab.workstations.cables import cable
from mobile_lab.native import numbers
from rooms.geometry import cable_path


ASSETS = Path(__file__).with_name("plugs")
PARTS = ET.parse(ASSETS / "parts.xml")
LEADS = range(1, 5)
PORT_X = {"HI": -.176, "LO": .176}
PORT_Y = .031
MOUTH = 1.074
JACK_HEIGHT = .0124
PARK_Z = 1.058
QUARTER = math.pi / 2
SEAT = .00935
LOCK = .00985
HARD = dict(solref=".002 1", solimp=".995 .9995 .00005", friction=".25 .002 .0001")
# Internal slots collide only with the studs and the nose. An outer envelope
# gives the fingers, cradle and bench a much simpler collision surface.
JACK_BIT = 1 << 17
NUT_BIT = 1 << 18
MATERIALS = dict(nickel="chrome", white="white", brassgold="brass",
                 ink="black", ptfe="ivory", rubber="rubber")
COLORS = ("EDAC20", "E4D8AE", "E18C1B", "F4C650")


def parked(i):
    x = .237 if i % 2 else .298
    return np.array([x if i > 2 else -x, PORT_Y, PARK_Z + .00003])


def jack_at(port):
    return np.array([PORT_X[port], PORT_Y, MOUTH])


def finish(root, room):
    asset = root.find("asset")
    for obj in sorted(ASSETS.glob("*.obj")):
        ET.SubElement(asset, "mesh", name="bnc/" + obj.stem, file=str(obj))
    for end, material in MATERIALS.items():
        color = room.materials[material]
        ET.SubElement(asset, "material", name="bnc/" + end,
                      rgba=numbers((*color.rgb, 1)), metallic=str(color.metal),
                      roughness=str(color.rough), specular=".48")
    for i, color in zip(LEADS, COLORS):
        room.material("lead" + str(i), color, .08, .30)


def parts(node, kind, tag, fixed=False):
    frame = ET.SubElement(node, "frame", euler=numbers((-QUARTER, 0, 0)))
    for spec in PARTS.find("bnc_" + kind):
        shape = dict(spec.attrib)
        shape["name"] = tag + "/" + shape["name"]
        if spec.tag == "visual":
            shape.update(type="mesh", mesh="bnc/" + shape["mesh"], group="2",
                         material="bnc/" + shape["material"], contype="0", conaffinity="0")
        elif fixed:
            continue
        else:
            shape.update(group="3", rgba="0 0 0 0", contype=str(NUT_BIT),
                         conaffinity=str(JACK_BIT), **HARD)
        ET.SubElement(frame, "geom", mass="0", **shape)


def jack(root, room, tag, parent, origin, instrument=True):
    """Place a 50 ohm coaxial jack. Origin is the centre of its mouth."""
    b = room.body(tag, origin)
    b.lathe((0, 0, 0), [(.00419, -.0124), (.004825, -.0124),
                        (.004825, -.00057), (.00445, 0), (.00419, 0)], "chrome")
    b.cyl((0, 0, -.0115), .0064, .0018, "steel", .00015, n=6, collide=False)
    b.lathe((0, 0, 0), [(.001065, -.0098), (.00236, -.0098),
                        (.00236, -.00338), (.001065, -.00338)], "ivory")
    b.lathe((0, 0, 0), [(.00070, -.010), (.001065, -.010),
                        (.001065, -.00344), (.00070, -.00344)], "brass")
    b.cyl((0, 0, -.0102), .0042, .0003, "black", collide=False)
    for side in (-1, 1):
        b.cyl((side*.005, 0, -.00423), .001, .00102,
              "chrome", .00012, rot=(0, QUARTER, 0), collide=False)
    node = add_body(root, b, room.materials, parent=parent)
    node.set("name", tag)
    if not instrument:
        return
    # The shell and axial seat replace the hidden pin/finger contacts.
    def collider(name, kind, pos, size, **attrs):
        ET.SubElement(node, "geom", name=tag + "/" + name, type=kind,
                      size=numbers(size), pos=numbers(pos), group="3", rgba="0 0 0 0",
                      contype=str(JACK_BIT), conaffinity=str(NUT_BIT | 2), **HARD, **attrs)

    collider("shell", "cylinder", (0, 0, -.00665), (.004825, .00575))
    collider("nose", "ellipsoid", (0, 0, -.0009), (.004825, .004825, .0009))
    collider("stop", "cylinder", (0, 0, -.00045), (.003, .00045))
    for side in (-1, 1):
        collider("stud" + str(side), "capsule", (side*.0047, 0, -.00423),
                 (.001, .0005), zaxis="1 0 0")


def probe_end(root, room, i):
    """Rigidly dressed input on the moving needle carrier."""
    tag = "probe/" + str(i)
    parent = root.find(f".//body[@name='{tag}/z']")
    jack(root, room, tag + "/input", parent, (0, 0, JACK_HEIGHT), instrument=False)
    pin = ET.SubElement(parent, "frame", pos=numbers((0, 0, JACK_HEIGHT-SEAT)))
    ring = ET.SubElement(parent, "frame", pos=numbers((0, 0, JACK_HEIGHT-LOCK)),
                         euler=numbers((0, 0, -QUARTER)))
    parts(pin, "plug", tag + "/input", fixed=True)
    parts(ring, "nut", tag + "/input", fixed=True)
    b = room.body(tag + "/boot")
    b.cyl((0, 0, .024), .0056, .005, "lead" + str(i), .0004, collide=False)
    b.text(str(i), (0, -.00565, .024), .004, "black", (QUARTER, 0, 0), font="bold")
    b.cyl((0, 0, .011), .00725, .016, None)
    b.cyl((0, 0, .032), .005, .025, None)
    add_body(root, b, room.materials, parent=parent, attach=True)


def free_plug(root, room, i):
    tag = "probe/" + str(i)
    world = root.find("worldbody")
    plug = ET.SubElement(world, "body", name=tag+"/plug", pos=numbers(parked(i)))
    ET.SubElement(plug, "freejoint", name=tag+"/plug")
    ET.SubElement(plug, "inertial", mass=".012", pos="0 0 .024",
                  diaginertia="1.6e-6 1.6e-6 2.5e-7")
    parts(plug, "plug", tag)
    ET.SubElement(plug, "geom", type="cylinder", size=".005 .01425", pos="0 0 .03075",
                  mass="0", group="3", rgba="0 0 0 0", friction=".55 .0005 .00001")
    # The two joints share a body. The compression spring pulls the nut
    # back into the 0.5 mm pockets once the studs pass the ramp crests.
    nut = ET.SubElement(plug, "body", name=tag+"/bayonet")
    ET.SubElement(nut, "inertial", mass=".012", pos="0 0 .016",
                  diaginertia="1.6e-6 1.6e-6 1.1e-6")
    ET.SubElement(nut, "joint", name=tag+"/push", type="slide", axis="0 0 -1",
                  range="0 .0018", damping="2", armature=".01", stiffness="3600",
                  springref="-.0025", solreflimit=".002 1", solimplimit=".999 .9999 .0001")
    ET.SubElement(nut, "joint", name=tag+"/turn", type="hinge", axis="0 0 -1",
                  damping=".0005", armature="2e-7", frictionloss=".004",
                  solreffriction=".002 1", solimpfriction=".999 .999 .001")
    parts(nut, "nut", tag)
    # Extended removable grip sleeve. Its two marks indicate the grooves.
    b = room.body(tag + "/sleeve")
    shade = "lead" + str(i)
    b.lathe((0, 0, 0), [(.0069, .013), (.0114, .014), (.0118, .015),
                        (.0118, .033), (.0112, .034), (.006, .034)], "rubber")
    for k in range(18):
        phi = k*math.tau/18
        b.cyl((.0116*math.cos(phi), .0116*math.sin(phi), .024),
              .00055, .015, "rubber", .0002, n=10, collide=False)
    b.lathe((0, 0, 0), [(.006, .0335), (.0116, .0335),
                        (.0116, .035), (.006, .035)], shade)
    for side in (-1, 1):
        b.box((side*.0088, 0, .035), (.0053, .0009, .00012), "black", collide=False)
        b.text(str(i), (0, side*.0087, .03507), .0047, "black", font="bold")
    add_body(root, b, room.materials, parent=nut, attach=True)
    for label, center, size in (("rim", .0065, ".00725 .0065"),
                                ("grip", .024, ".012 .011")):
        ET.SubElement(nut, "geom", type="cylinder", name=tag+"/"+label,
                      pos=numbers((0, 0, center)), size=size, group="3",
                      mass="0", rgba="0 0 0 0", friction=".72 .001 .0001")
    # Only the item demonstration and interactive fixture may enable this
    # equality. It is inactive in every robot trial and after release.
    hand = tag+"/fixture"
    ET.SubElement(world, "body", name=hand, mocap="true", pos=numbers(parked(i)))
    ET.SubElement(root.find("equality"), "weld", name=hand, body1=hand, body2=tag+"/bayonet",
                  active="false", relpose="0 0 0 1 0 0 0", torquescale=".75",
                  solref=".006 1", solimp=".975 .995 .001")


def cradle(body, x, y, z):
    """An empty insulating well supports the nut but has no centre contact."""
    body.lathe((x, y, z), [(.00742, 0), (.011, 0), (.011, .0118),
                          (.0077, .0118), (.00742, .0115)], "black")
    # A square tangent frame approximates the circular bore.
    for s in (-1, 1):
        body.box((x+s*.00842, y, z+.0058), (.002, .017, .0116), None)
        body.box((x, y+s*.00842, z+.0058), (.017, .002, .0116), None)


def route(i):
    side = 1 if i > 2 else -1
    y = .177 if i % 2 else .363
    start = np.array([side*.174, y, 1.154 + JACK_HEIGHT - SEAT + .045])
    end = parked(i) + (0, 0, .045)
    if i % 2:
        via = [(side*.178, .156, 1.315), (side*.213, .094, 1.348),
               (side*.231, .038, 1.287)]
    else:
        via = [(side*.234, .359, 1.305), (side*.360, .263, 1.312),
               (side*.359, .096, 1.254)]
    return [start, start+(0, 0, .033), *via, end+(0, 0, .033), end]


def wire(root, room, i):
    tag = "probe/" + str(i)
    room.cable(tag + "/lead", route(i), radius=.00125, step=.043,
               boot_step=.022, lock_start=True, lock_end=True)
    spec = room.cables[tag + "/lead"]
    rgba = [*room.materials["lead"+str(i)].rgb, 1.]
    links = cable(root, spec.name, cable_path(spec), start=tag+"/z", end=tag+"/plug",
                  radius=spec.radius, rgba=rgba, lock_start=True, lock_end=True)
    # A coaxial lead can twist. The terminal hinges free axial rotation,
    # independent of the bayonet, while keeping the boot tangent.
    ET.SubElement(links[-1], "joint", name=tag+"/torsion", type="hinge",
                  axis="0 0 1", stiffness=".00006", damping=".00005", armature="1e-7")


def install(root, room):
    finish(root, room)
    for i in LEADS:
        probe_end(root, room, i)
        free_plug(root, room, i)
        wire(root, room, i)
