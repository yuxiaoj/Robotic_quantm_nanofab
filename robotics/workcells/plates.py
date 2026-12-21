"""Dimensions shared by rendered and physical adapters, in robot coordinates (m)."""
from itertools import product
from typing import NamedTuple
from xml.etree import ElementTree as ET


class Plate(NamedTuple):
    xy: tuple      # center; top of the plate is z = 0
    size: tuple    # half-widths along local X, Y
    anchors: tuple # (x, y, z) at bottom of each washer
    radius: float  # washer radius
    height: float  # including socket head


def _plate(x, w, d, ax, ay, z=0., m=8):
    return Plate((x,0.), (w/2,d/2),
                 tuple((x+u,v,z) for u,v in product((-ax,ax),(-ay,ay))),
                 .009*m/8, .010*m/8)


# Lower housing footprints measured from the original CAD (mm):
# Panda x = [-154.1, 71.6], y = ±94.6; UR5e Ø151.1; RM75-B Ø110;
# YAM-6 70 × 200. YAM-7 already uses a circular Ø114 side coupler
# for a mounting face with a 56.38 mm outer radius.
PLATES = {
    'panda': _plate(-.040,.232,.194,.103,.084),
    'ur5e':  _plate(0.,.156,.156,.065,.065),
    'rm75':  _plate(0.,.114,.114,.047,.047,m=6),
    # Four Ø6 bores through the CAD foot, 10 mm above the adapter.
    'yam':   _plate(0.,.076,.206,.020,.090,z=.010,m=5),
}


def plate(arm):
    """Rectangular adapter in the arm's base frame, independent of tilt."""
    return PLATES[arm]


def add_foot(link, arm):
    """Block the mounting flanges omitted from two upstream collision models.

    Approximate the YAM's 10 mm corner radii and the UR5e's beveled
    outer rim with solid bounding primitives.
    """
    if arm not in ('ur5e','yam') or link.find("geom[@name='mount_foot']") is not None:
        return
    if arm=='ur5e':
        # The tapered bottom cap of Menagerie's shoulder capsule extends
        # into the fixed foot. Lift only this end from z=3 to 26 mm,
        # leaving the top intact and a 1 mm gap at the foot. No exemption
        # between the moving shoulder and the adapter is required.
        cap=link.find("body[@name='shoulder_link']/geom[@name='collision_5']")
        cap.attrib.update(size='.06 .0485',pos='0 0 -.0285')
    else:
        # The original fixed motor capsule reached 7 mm below the foot.
        # Seat a cylinder on the flange, ending 1.1 mm below joint 1.
        motor=link.find("body[@name='yam_foot']/geom[@name='collision_1']")
        motor.attrib.update(type='cylinder',size='.033 .031',pos='0 0 .031')
    shape, pos, size = (('cylinder','0 0 .0125','.0755 .0125') if arm=='ur5e'
                       else ('box','0 0 .005','.035 .100 .005'))
    ET.SubElement(link,'geom',name='mount_foot',type=shape,pos=pos,size=size,group='3',
                  contype='1',conaffinity='127',mass='0',solref='.003 1',solimp='.95 .995 .0001')
