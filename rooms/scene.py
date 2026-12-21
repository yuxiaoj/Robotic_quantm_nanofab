"""One metric description for room physics, interactive views and Cycles.

Coordinates use the original instrument frame. Z is up. Local rotations
are roll, pitch and yaw about fixed axes. A scalar is a yaw angle.
"""
from dataclasses import dataclass, field
from importlib import import_module
from math import atan2, cos, hypot, sin
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
WHOLE = {"sample": "whole.sample", "afm": "whole.afm", "litho": "whole.litho"}
FAMILIES = {
    **WHOLE,
    "nikon": "microscopy", "zeiss": "microscopy",
    "transfer": "fabrication", "bonder": "fabrication",
    "montana": "optical", "atto-free": "optical", "atto-fiber": "optical",
    "beaker": "handling", "mirror": "photoptics", "wafer": "handling",
    "squeeze": "handling", "door": "process_equipment", "lid": "process_equipment",
    "spin": "process_equipment", "table": "photoptics",
    "mla": "nanolab", "etcher_2": "nanolab", "sink_1": "nanolab",
    "sink_2": "nanolab", "multi_hotplate": "nanolab",
}
MICROSCOPE_FEED = {"nikon", "transfer", "zeiss", "bonder"}
TYPEFACES = {"sans": "DejaVuSans.ttf", "bold": "DejaVuSans-Bold.ttf",
             "mono": "DejaVuSansMono.ttf", "hand": "DejaVuSans-BoldOblique.ttf"}


def angles(rot):
    return (0., 0., rot) if np.isscalar(rot) else tuple(rot)


def rotation(rot):
    roll, pitch, yaw = angles(rot)
    a, b, c = cos(roll), cos(pitch), cos(yaw)
    x, y, z = sin(roll), sin(pitch), sin(yaw)
    return np.array([[b*c, x*y*c - a*z, a*y*c + x*z],
                     [b*z, x*y*z + a*c, a*y*z - x*c],
                     [-y, x*b, a*b]])


@dataclass(frozen=True)
class Material:
    hexcolor: str
    metal: float = 0.
    rough: float = .4
    style: str = "plastic"
    emission: float = 0.
    transmission: float = 0.

    @property
    def rgb(self):
        h = self.hexcolor.removeprefix("#")
        return tuple(int(h[i:i+2], 16)/255 for i in (0, 2, 4))


MATERIALS = {
    "silver": Material("c5c8cc", .96, .25, "brushed"),
    "steel": Material("a2a5a7", .94, .31, "steel"),
    "aluminum": Material("caccce", .87, .32, "brushed"),
    "chrome": Material("dcdfdf", 1., .13, "steel"),
    "brass": Material("d5ac60", .93, .28, "steel"),
    "copper": Material("b46c43", .9, .37, "steel"),
    "foil": Material("d6d8d6", .98, .22, "foil"),
    "rubber": Material("171718", 0., .57, "rubber"),
    "plastic": Material("28292b", 0., .36),
    "black": Material("111216", .13, .38),
    "charcoal": Material("363738", .09, .43, "powder"),
    "anodized": Material("24272c", .68, .33, "brushed"),
    "ivory": Material("e5ddc7", .03, .43, "paint"),
    "cream": Material("dad3bf", .04, .39, "paint"),
    "white": Material("e8e7e1", .01, .38),
    "glass": Material("f7fffc", 0., .045, "glass", transmission=1.),
    "acrylic": Material("f7fcff", 0., .082, "glass", transmission=.975),
    "cardboard": Material("b0885c", 0., .65, "cardboard"),
    "wood": Material("c29765", 0., .46, "wood"),
    "paint": Material("dddcd4", 0., .63, "paint"),
    "vinyl": Material("ada89e", 0., .265, "vinyl"),
    "esdblue": Material("468eb6", 0., .51, "rubber"),
    "label": Material("e1e0d8", 0., .5, "flat"),
    "paper": Material("f4f1e7", 0., .61, "paper"),
    "red": Material("bb322a"), "green": Material("317557"),
    "blue": Material("225baf"), "yellow": Material("edbc29"),
    "tape": Material("336eba", 0., .56, "paper"),
    "lcd": Material("36464c", .12, .16, "flat", .18),
    "ledgreen": Material("68ef7f", 0., .22, "flat", 2.8),
    "ledred": Material("ef2013", 0., .22, "flat", 2.2),
    "ledblue": Material("2a9aff", 0., .22, "flat", 3.),
    "ledamber": Material("ffb018", 0., .22, "flat", 2.6),
}


@dataclass
class Shape:
    kind: str
    pos: tuple
    rot: tuple
    size: tuple
    mat: str | None
    collide: bool = False
    bevel: float = 0.
    n: int = 32
    data: object = None
    uv: object = None


@dataclass
class Body:
    name: str
    pos: tuple
    rot: tuple
    mass: float
    parent: str | None
    friction: float
    parts: list = field(default_factory=list)
    # Rigid bodies can travel along a rail or pivot about a hinge.
    joint: dict | None = None
    # The end link carries this mass. Its design pose is relative to the
    # socket body, or world coordinates for a free tip with no socket.
    terminal: tuple[str, str] | None = None

    def point(self, local):
        """Convert a point to the frame of this body's parent (usually world)."""
        return rotation(self.rot) @ local + self.pos

    def box(self, center, size, mat, bevel=0., rot=0, collide=True, taper=0.):
        """taper insets the top perimeter of a bevelled visual part, in metres."""
        self.parts.append(Shape("box", tuple(center), angles(rot), tuple(size), mat,
                                collide, bevel, data=taper))

    def cyl(self, center, radius, length, mat, bevel=0., rot=0, collide=True, n=32):
        self.parts.append(Shape("cylinder", tuple(center), angles(rot), (radius, length), mat, collide, bevel, n))

    def rod(self, start, end, radius, mat, collide=True, n=20):
        delta = np.subtract(end, start)
        x, y, z = delta
        rot = (0., atan2(hypot(x, y), z), atan2(y, x))
        self.cyl(np.asarray(start) + delta*.5, radius, np.linalg.norm(delta),
                 mat, rot=rot, collide=collide, n=n)

    def sphere(self, center, radii, mat, rot=0, collide=True):
        size = (radii,)*3 if np.isscalar(radii) else tuple(radii)
        self.parts.append(Shape("ellipsoid", tuple(center), angles(rot), size, mat, collide))

    def lathe(self, center, profile, mat, rot=0, n=48):
        self.parts.append(Shape("lathe", tuple(center), angles(rot), (), mat, n=n, data=list(profile)))

    def mesh(self, vertices, faces, mat, smooth=False, *, uv=None):
        if uv is not None and np.shape(uv) != (len(vertices),2):
            raise ValueError("Expected one UV pair per mesh vertex")
        self.parts.append(Shape("mesh", (0.,)*3, (0.,)*3, (), mat,
                                data=(vertices, faces, smooth), uv=uv))

    def text(self, label, center, size, mat="label", rot=0, align="CENTER", font="sans", *, live=False):
        kind = "readout" if live else "text"
        self.parts.append(Shape(kind, tuple(center), angles(rot), (size,), mat, data=(label, align, font)))


@dataclass
class Cable:
    name: str
    points: np.ndarray
    radius: float
    mat: str
    start: str | None
    end: str | None
    step: float
    stiffness: float
    ribbed: bool | float
    lock_start: bool = False
    lock_end: bool = False
    bend_loss_s: float = 0.
    boot_step: float | None = None


@dataclass
class Camera:
    eye: tuple
    target: tuple
    lens: float
    focus: float | None
    fstop: float
    aspect: float = 1.5
    roll: float = 0.


class Room:
    def __init__(self, name, profile=None):
        self.name = name
        self.profile = profile
        self.robot_station = None
        self.bounds = (-2.3, 2.4, -3.4, .5)
        self.floor = -.90
        self.table_extent = None
        self.worktops = None
        self.ceiling = 1.92
        self.desk = None
        self.desk_mat = "ivory"
        self.pedestal = True
        self.floor_mat = "vinyl"
        self.wall_mat = "paint"
        self.bodies = {}
        self.cables = {}
        self.drapes = None
        self.cameras = {}
        self.materials = dict(MATERIALS)
        self.assign = {}
        self.powered = {}
        self.hide = []
        self.hide_geoms = set()
        self.trim_mesh = {}
        self.lights = []

    @property
    def optical(self):
        return FAMILIES[self.name] == "optical"

    @property
    def author(self):
        return import_module("." + FAMILIES[self.name], __package__)

    def material(self, name, hexcolor, metal=0., rough=.4, style="plastic", emission=0., transmission=0.):
        self.materials[name] = Material(hexcolor, metal, rough, style, emission, transmission)
        return name

    def body(self, name, pos=(0., 0., 0.), rot=0, mass=0., parent=None, friction=.67,
             joint=None, terminal=None):
        if name in self.bodies or name in self.cables:
            raise ValueError(f"Duplicate object {name} in {self.name}")
        if terminal and (mass <= 0 or joint):
            raise ValueError(f"{name} needs positive mass and no joint on a cable terminal")
        if mass < 0 or (joint and not mass) or (mass and parent and not (joint or terminal)):
            raise ValueError(f"{name} needs positive mass for a joint and a joint for a moving child")
        body = Body(name, tuple(pos), angles(rot), mass, parent, friction, joint=joint,
                    terminal=terminal)
        self.bodies[name] = body
        return body

    def cable(self, name, points, radius=.003, mat="rubber", start="world",
              end="world", step=.06, stiffness=1., ribbed=False, lock_start=False,
              lock_end=False, bend_loss_s=0., boot_step=None):
        if name in self.cables or name in self.bodies:
            raise ValueError(f"Duplicate cable {name} in {self.name}")
        points = np.asarray(points, dtype=float)
        if points.shape[1:] != (3,) or len(points) < 2 or step <= 0 or radius <= 0 or bend_loss_s < 0:
            raise ValueError(f"Invalid cable {name}")
        if boot_step is not None and boot_step <= 0:
            raise ValueError(f"Invalid pitch at cable boot: {name}")
        self.cables[name] = Cable(name, points, radius, mat, start, end, step,
                                  stiffness, ribbed, lock_start, lock_end, bend_loss_s, boot_step)

    def camera(self, name, eye, target, lens=40., focus=None, fstop=6.3, *, aspect=1.5, roll=0.):
        """Lens in mm on a 36 mm horizontal gate, roll in radians."""
        self.cameras[name] = Camera(tuple(eye), tuple(target), lens, focus, fstop, aspect, roll)


def layout(name, *, profile=None, dock=None):
    if name in WHOLE:
        from .whole.layout import build
        return build(name, profile=profile, dock=dock)
    if dock:
        raise ValueError("Select a whole room to choose a robot dock")
    from .architecture import furnish
    room = Room(name, profile)
    room.author.build(room)
    furnish(room)
    if profile and name == "montana":
        room.camera("robot", (2.30, -.665, 1.19), (1.147, .098, .403), 28, fstop=8)
    elif profile and room.optical:
        room.camera("robot", (5.325, -1.52, 1.25), (4.005, .035, .29), 31, fstop=8)
    elif profile and room.robot_station and "robot" not in room.cameras:
        x, y, z = room.robot_station
        room.camera("robot", (x+1.42, y-1.7, z+1.05), (x, y, z+.21), 31, fstop=9)
    elif profile and "robot" not in room.cameras:
        # Clear the central camera mast and keep both shoulders in frame.
        room.camera("robot", (.34, -1.16, 1.59), (0, -.30, .22), 27, fstop=8)
    return checked(room)


def checked(room):
    for body in room.bodies.values():
        for shape in body.parts:
            if shape.mat and shape.mat not in room.materials:
                raise ValueError(f"{body.name}: unknown material {shape.mat}")
            if shape.size and min(shape.size) <= 0:
                raise ValueError(f"{body.name}: invalid {shape.kind} dimensions {shape.size}")
    return room
