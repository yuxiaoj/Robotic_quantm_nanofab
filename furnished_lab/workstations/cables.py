"""Finite-mass flexible cords with collision jackets and releasable sockets."""
import math
import xml.etree.ElementTree as ET

import numpy as np

from rooms.dynamics import numbers
from rooms.geometry import bend_axes
from .surfaces import scene_name


def cable(root, name, points, *, start="world", end="world", radius=.003,
          rgba=".092 .090 .086 1", stiffness=1., lock_start=False, lock_end=False):
    """Route a lead through world-space points in metres, one link per interval.

    Start and end take exact MJCF body names. Use None for a dangling end.
    With lock_start/end a moulded boot holds the end tangent in its socket.
    Disconnect by deactivating the corresponding scene/<name>/start or
    scene/<name>/end equality. The returned link elements can carry plug
    casings. Link axes initially coincide with world axes.
    """
    name = scene_name(name)
    path = np.asarray(points, dtype=float)
    if path.ndim != 2 or path.shape[1] != 3 or len(path) < 2 or not np.isfinite(path).all():
        raise ValueError(f"{name} needs at least two finite xyz points")
    segments = np.diff(path, axis=0)
    lengths = np.linalg.norm(segments, axis=1)
    if np.min(lengths) < 1.e-6 or radius <= 0 or stiffness <= 0:
        raise ValueError(f"Invalid cable dimensions for {name}")
    axis = segments / lengths[:, None]
    dt = float(root.find("option").get("timestep", ".002"))
    # Composite copper/polymer jacket, using the room lead model's effective
    # density and bending rigidity. Integrating curvature over the two
    # adjacent half-links gives a rotational spring EI / pitch.
    density = 1500 * math.pi * radius**2
    rigidity = .00037 * (radius/.003)**3.35 * stiffness
    jacket = rgba if isinstance(rgba, str) else numbers(rgba)
    links = []
    node = root.find("worldbody")
    for i,(vector, length) in enumerate(zip(segments, lengths)):
        tag = f"{name}/wire/{i}"
        node = ET.SubElement(node, "body", name=tag, pos=numbers(segments[i-1] if i else path[0]))
        links.append(node)
        mass = density * length
        if i:
            bend = rigidity / (.5*(length + lengths[i-1]))
            armature = .12*mass*length**2 + bend*(1.7*dt)**2
            damping = 1.45*math.sqrt(bend*(armature + mass*length**2/3)) + bend*.018
            a,b,angle = bend_axes(axis[i-1], axis[i])
            for suffix, direction, ref in (("bend",a,angle), ("sway",b,0.)):
                ET.SubElement(node, "joint", type="hinge", name=tag+"/"+suffix,
                              axis=numbers(direction), springref=numbers(ref),
                              stiffness=numbers(bend), damping=numbers(damping),
                              armature=numbers(armature))
        else:
            ET.SubElement(node, "freejoint", name=tag)
        ET.SubElement(node, "geom", name=tag, type="capsule",
                      fromto=numbers([0,0,0,*vector]), size=numbers(radius),
                      mass=numbers(mass), rgba=jacket, friction=".43 .00015 .00001",
                      priority="1", solref=".005 1", solimp=".96 .995 .0003")

    ends = (("start", start, links[0], (0,0,0), lock_start),
            ("end", end, links[-1], segments[-1], lock_end))
    for label, socket, link, point, locked in ends:
        key = name + "/" + label
        ET.SubElement(link, "site", name=key, pos=numbers(point), group="5", size=".001")
        if socket is None:
            continue
        # A weld's anchor is local to body2, a point connection's to body1.
        # MuJoCo finds the mating point from the initial assembly transforms.
        wire = link.get("name")
        if locked:
            attrs = dict(body1=socket, body2=wire, torquescale=".12")
        else:
            attrs = dict(body1=wire, body2=socket)
        ET.SubElement(root.find("equality"), "weld" if locked else "connect",
                      name=key, anchor=numbers(point), solref=".004 1",
                      solimp=".995 .999 .0001", **attrs)
        if socket != "world":
            ET.SubElement(root.find("contact"), "exclude", body1=socket, body2=wire)
    return links
