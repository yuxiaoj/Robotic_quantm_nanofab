"""Small MJCF solids for the wet bench, in metres."""
from math import pi, cos, sin, tan
from xml.etree.ElementTree import SubElement

import numpy as np
from scipy.spatial import Delaunay

from ..native import numbers


def body(parent, name, pos, mass=None, center=None, moment=None):
    obj = SubElement(parent, 'body', name=name, pos=numbers(pos))
    if mass is not None:
        SubElement(obj, 'freejoint', name=name + '/pose')
        SubElement(obj, 'inertial', mass=str(mass), pos=numbers(center),
                   diaginertia=numbers(moment))
    return obj


def shape(obj, kind, pos, size, material=None, collision=True, **attrs):
    if material:
        attrs['material'] = 'wet/' + material
    if not collision:
        attrs.update(group='2', contype='0', conaffinity='0', density='0')
    elif not material:
        attrs['group'] = '3'
    return SubElement(obj, 'geom', type=kind, pos=numbers(pos), size=numbers(size), **attrs)


def box(obj, pos, dims, material=None, collision=True, **attrs):
    return shape(obj, 'box', pos, np.array(dims) / 2, material, collision, **attrs)


def cylinder(obj, pos, radius, length, material=None, collision=True, **attrs):
    return shape(obj, 'cylinder', pos, (radius, length/2), material, collision, **attrs)


def mesh(root, obj, name, vertices, faces, material, pos=(0, 0, 0)):
    name = obj.get('name') + '/' + name
    SubElement(root.find('asset'), 'mesh', name=name, inertia='shell',
               vertex=numbers(np.ravel(vertices)), face=' '.join(map(str, np.ravel(faces))))
    SubElement(obj, 'geom', name=name, type='mesh', mesh=name, material='wet/'+material,
               pos=numbers(pos), group='2', contype='0', conaffinity='0', density='0')


def turned(root, obj, name, profile, material, spout=None, gap=0):
    """Revolve a closed radial section, optionally flaring a pouring lip."""
    n = 72
    vertices, faces = [], []
    for r, z in profile:
        for t in np.linspace(gap-pi/2, 3*pi/2-gap, n, endpoint=bool(gap)):
            radius, height = max(r, 1e-6), z
            if spout is not None:
                top, depth, reach = spout
                fraction = max(cos(t), 0)**48 * max(1 - (top-z)/depth, 0)
                radius += reach*fraction
                height -= .001*fraction
            vertices.append((radius*cos(t), radius*sin(t), height))
    for row in range(len(profile)):
        lower, upper = n*row, n*((row+1) % len(profile))
        for j in range(n-int(bool(gap))):
            k = (j+1) % n
            faces.extend(((lower+j, lower+k, upper+k), (lower+j, upper+k, upper+j)))
    if gap:
        for i in range(1, len(profile)-1):
            faces.extend(((0, i*n, (i+1)*n), (n-1, (i+2)*n-1, (i+1)*n-1)))
    mesh(root, obj, name, vertices, faces, material)


def annulus(obj, inner, outer, low, high, count=16, gap=0, **attrs):
    """Collide only with the walls, keeping the well open through the rim."""
    arc = (2*pi-2*gap)/count
    middle = (inner+outer)/2
    for i in range(count):
        angle = -pi/2 + gap + (i+.5)*arc
        box(obj, (middle*cos(angle), middle*sin(angle), (low+high)/2),
            (outer-inner, 2*outer*tan(.5*arc), high-low),
            euler=numbers((0, 0, angle)), **attrs)


def perforated(root, obj, radius, height, pitch, bore):
    """Perforated PTFE. Its contact proxy averages apertures smaller than the sample."""
    xy, rings, labels = [], [], []
    def ring(x, y, r, sides):
        labels.extend([len(rings)]*sides)
        rings.append(np.arange(len(xy), len(xy)+sides))
        for i in range(sides):
            angle = 2*pi*i/sides
            xy.append((x+r*cos(angle), y+r*sin(angle)))
    ring(0, 0, radius, 72)
    for j in range(-6, 7):
        for i in range(-6, 7):
            x, y = (i+.5*(j % 2))*pitch, j*pitch*.8660254
            if np.hypot(x, y) < radius-1.9*bore:
                ring(x, y, bore, 16)
    n = len(xy)
    vertices = [(x, y, z) for z in (0, height) for x, y in xy]
    faces = []
    for a, b, c in Delaunay(xy).simplices:
        if labels[a] and labels[a] == labels[b] == labels[c]:
            continue
        faces.extend(((c, b, a), (a+n, b+n, c+n)))
    for i, indices in enumerate(rings):
        edge = indices[::-1] if i else indices
        for a, b in zip(edge, np.roll(edge, -1)):
            faces.extend(((a, b, b+n), (a, b+n, a+n)))
    mesh(root, obj, 'floor', vertices, faces, 'ptfe')
