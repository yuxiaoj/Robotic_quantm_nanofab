"""Hardware and service connections shared by the two dry benches."""
from math import pi

import numpy as np

from rooms import fabrication_props, optical, photoptics
from rooms.decals import decal
from rooms.geometry import loft, smooth_path
from rooms.optical_equipment import CASES, unit
from rooms.scene import rotation


def palette(r):
    optical._materials(r)
    fabrication_props.palette(r)
    r.material("black_al", "222328", .59, .30)
    r.material("post_chrome", "cac9c5", .98, .19)
    r.material("brightprint", "dadbda", .11, .41)
    r.material("nd_glass", "211d36", .25, .14)
    r.material("protected_silver", "d9e2eb", 1., .022)
    r.material("waveplate_glass", "c8e2f8", .03, .036, transmission=.967)
    r.material("pbs_coating", "c4c9ed", .26, .042, transmission=.658)
    r.material("meter_window", "382236", .67, .074)
    r.material("tasklight", "fffae4", rough=.23, emission=4.2)
    r.material("triax", "dda819", .033, .34)
    r.material("fb_glove", "385fc0", rough=.6)
    r.material("case_blue", "315877", .28, .37)
    r.material("case_red", "922c29", .36, .33)


def oscilloscope(r, pos, yaw):
    """The scope screen shows a stored acquisition."""
    b = unit(r, "read_scope", "scope", pos, yaw)
    w,d,h,_ = CASES["scope"]
    y = -d/2-.00453
    decal(r,b,"scope_lcd",lambda u,v:(w*(.496*u-.14),y,h*(.63*v+.56)),
          rough=.28,emission=.46)
    return b


def patch(r, name, start, end, via, *, mat="rubber", radius=.0027):
    """Start/end tuples are (body, local port position, rotation, standard)."""
    a = photoptics.connector(r, name, "start", *start)
    b = photoptics.connector(r, name, "end", *end)
    u = rotation(start[0].rot) @ rotation(start[2])[:, 2]
    v = rotation(end[0].rot) @ rotation(end[2])[:, 2]
    r.cable(name, [a, a+.014*u, *via, b+.014*v, b], radius, mat,
            start=start[0].name, end=end[0].name, lock_start=True, lock_end=True)


def spare_cords(r, shelf, top, places):
    """Stored coax coils can be lifted off the hooks individually."""
    from rooms.optical_auxiliary import _coil

    z = top-.096
    for i,(x,y,radius,turns,jacket) in enumerate(places):
        shelf.box((x,y+.031,z+.046),(.021,.006,.090),"steel",.001)
        shelf.box((x,y,z),(.019,.068,.006),"steel",.001)
        shelf.box((x,y-.030,z+.007),(.019,.005,.018),"steel",.001)
        coil = r.body("spare_coax_"+str(i),(x,y,z+.00751-radius),mass=.115+.024*turns)
        _coil(coil,radius,turns,jacket)


def conduit(b, points, radius, mat, *, rib_pitch=0., collide=True):
    """A clamped run on one assembly, with a parallel-transported cross section."""
    path = smooth_path(points, 8, radius=radius)
    if rib_pitch:
        arc = np.r_[0., np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
        sample = np.linspace(0., arc[-1], max(2, round(4*arc[-1]/rib_pitch)))
        path = np.stack([np.interp(sample, arc, c) for c in path.T], axis=1)
        radii = radius*(.942 + .058*np.cos(2*pi*sample/rib_pitch))
    else:
        radii = np.full(len(path), radius)
    direction = np.gradient(path, axis=0)
    direction /= np.linalg.norm(direction, axis=1, keepdims=True)
    theta = np.arange(16)[:,None]*pi/8.
    u = np.eye(3)[np.argmin(np.abs(direction[0]))]
    rings = []
    for center, axis, rad in zip(path, direction, radii):
        u = u-axis*(u@axis)
        u /= np.linalg.norm(u)
        v = np.cross(axis, u)
        rings.append(center+rad*(u*np.cos(theta)+v*np.sin(theta)))
    loft(b, rings, mat, closed=False)
    if collide:
        for start, end in zip(points, points[1:]):
            b.rod(start, end, radius, None)
