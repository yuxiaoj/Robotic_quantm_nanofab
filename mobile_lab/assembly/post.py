"""TR2 post, PH2E pedestal and a loose CF125 counterbored clamping fork.

Nominal millimetres from the Thorlabs TR2, PH2E and CF125 public CAD drawings.
The washer sits at mid-slot. The post and tightened thumbscrew form one rigid
piece. The fork and pedestal move separately, bearing on two lips and the heel.
"""
from math import cos, pi, sin

import numpy as np
from scipy.spatial import Delaunay

from .parts import (HARD, SCREWS, annulus, body, collar, hexagon, lathe,
                    loose, mesh, numbers, receiver, shape, thread)


POST_Y = 42.55
SLOT_END = 15.75


def arc(center, radius, start, end, n):
    t = np.linspace(start,end,n)
    return center + radius*np.column_stack((np.cos(t),np.sin(t)))


def fork_outline():
    """Plan view of the through body. +Y points from the heel to the post."""
    y = np.linspace(-SLOT_END,POST_Y,32)
    x = np.interp(y,[-15.75,-7,0,8,15.75,28,39,42.55],
                    [11.65,11.0,10.94,11.4,12.34,14.88,17.6,18.15])
    side = np.vstack((arc([0,-SLOT_END],11.65,-pi/2,0,21),
                      np.column_stack((x[1:],y[1:])),
                      arc([17.20,POST_Y+2.85],.95,0,pi,17),
                      arc([0,POST_Y],16.25,0,-pi/2,21)))
    return np.vstack((side,side[-2:0:-1]*(-1,1)))


def slot(radius):
    # Sample the straight edges too, so planar triangulation preserves both
    # long, narrow strips along the counterbore.
    y = np.linspace(-SLOT_END,SLOT_END,33)[1:-1]
    x = np.full_like(y,radius)
    return np.vstack((arc([0,SLOT_END],radius,0,pi,33),
                      np.column_stack((-x,-y)),
                      arc([0,-SLOT_END],radius,pi,2*pi,33),
                      np.column_stack((x,y))))


def inset(points, offset):
    sides = np.roll(points,-1,axis=0)-points
    normals = np.column_stack((-sides[:,1],sides[:,0]))
    normals /= np.linalg.norm(normals,axis=1)[:,None]
    both = normals+np.roll(normals,1,axis=0)
    return points+offset*both/np.sum(both*normals,axis=1)[:,None]


def inside(poly, xy):
    """Odd number of horizontal ray crossings for interior points."""
    x,y = xy.T
    keep = np.zeros(len(x),dtype=bool)
    for (x0,y0),(x1,y1) in zip(poly,np.roll(poly,-1,axis=0)):
        if y1!=y0:
            crosses = ((y0>y)!=(y1>y)) & (x<(x1-x0)*(y-y0)/(y1-y0)+x0)
            keep ^= crosses
    return keep


def milling(root, parent, name, wall, opening=()):
    """Extrude bevels and provide planar end faces, optionally around a recess."""
    vertices,faces = [],[]
    ends = [[],[]]
    for rings in (wall,opening):
        previous = None
        for z,ring in rings:
            ids = np.arange(len(vertices),len(vertices)+len(ring))
            vertices.extend((x,y,z) for x,y in ring)
            if previous is None:
                ends[0].extend(ids)
            else:
                u,v = previous,ids
                if rings is opening:
                    u,v = v,u
                a,b = np.roll(u,-1),np.roll(v,-1)
                faces.extend(zip(u,a,b))
                faces.extend(zip(u,b,v))
            previous = ids
        if previous is not None:
            ends[1].extend(previous)
    for k,ids in ((0,ends[0]),(-1,ends[1])):
        xy = np.array(vertices)[ids,:2]
        tris = Delaunay(xy).simplices
        mid = xy[tris].mean(axis=1)
        keep = inside(wall[k][1],mid)
        if opening:
            keep &= ~inside(opening[k][1],mid)
        order = tris[keep] if k else tris[keep,::-1]
        faces.extend(np.array(ids)[order])
    mesh(root,parent,name,vertices,faces,"satin_steel")


def bevel(points, bottom, top, width):
    edge = inset(points,width)
    return [(bottom,edge),(bottom+width,points),(top-width,points),(top,edge)]


def fork(root, center):
    b = loose(root.find("worldbody"),"fork",center,71.0,(0,6.,6.4),(2.85e-5,5.9e-6,3.3e-5))
    inner = [(1,5.75),(1.1,5.65),(1.72,5.65),(1.72,3.45),(4.5,3.45),
             (4.6,3.55),(4.6,6.78),(11.62,6.78),(12.2,7.36)]
    milling(root,b,"cf125",bevel(fork_outline(),1.,12.2,.34),
            [(z,slot(r)) for z,r in inner])
    # A 1 mm high heel and the two shouldered lips span the pedestal rim.
    heel = arc([0,-SLOT_END],11.62,-.716*pi,-.284*pi,32)
    milling(root,b,"cf125_heel",bevel(heel,0,1.5,.10))
    shape(b,"box",(0,-25.3,5.95),(5.6,.9,5.95),**HARD)
    for sign in (-1,1):
        lip = np.vstack((arc([0,POST_Y],16.9,-.60,0,12),
                         [[16.9,POST_Y+3.76],[13.65,POST_Y+3.76],[13.,POST_Y+3.1]],
                         arc([0,POST_Y],13.,0,-.60,12)))
        if sign<0:
            lip = lip[::-1]*(-1,1)
        milling(root,b,f"cf125_lip{sign}",bevel(lip,4.70,12.19,.26))
        shape(b,"box",(sign*14.8,POST_Y,8.49),(1.8,3.4,3.71),**HARD)
        shape(b,"box",(sign*17.2,POST_Y,6.6),(.95,3.1,5.6),**HARD)
        for a in (.24,.48):
            x,y = sign*14.5*cos(a),POST_Y-14.5*sin(a)
            shape(b,"box",(x,y,8.49),(1.46,1.84,3.71),
                  euler=numbers((0,0,-sign*a)),**HARD)
        # Two bearing points per lip avoid redundant coplanar contact rows.
        for a in (0,.44):
            shape(b,"sphere",(sign*14.5*cos(a),POST_Y-14.5*sin(a),6.0),(1.3,),**HARD)
        shape(b,"box",(sign*9.0,0.,6.60),(2.18,18.,5.60),**HARD)
        shape(b,"box",(sign*5.12,0.,2.8),(1.67,18.,1.80),**HARD)
        shape(b,"box",(sign*11.5,21.,6.60),(2.20,7.5,5.60),**HARD)
        shape(b,"box",(0,sign*24.35,6.6),(7.,1.72,5.6),**HARD)
        shape(b,"box",(0,sign*20.85,2.8),(5.15,1.64,1.8),**HARD)
    annulus(root,b,"fork_washer",6.35,3.48,4.60,5.50,"steel",bevel=.07)
    collar(b,3.48,6.2,4.6,5.50,**HARD)
    receiver(root,SCREWS["post"],center,b,(0,0,5.5))
    return b


def pedestal(root, center):
    b = loose(root.find("worldbody"),"pedestal",center+(0,POST_Y,0),137.,
              (0,0,37.),(7.2e-5,7.4e-5,9.9e-6))
    annulus(root,b,"ph2e/rim",15.9,1.,0.,4.7,"steel",bevel=.18)
    shape(b,"cylinder",(0,0,2.35),(15.9,2.35),**HARD)
    barrel = [(4.7,12.38),(4.85,12.5),(52.85,12.5),(55.31,11.28),
              (55.5,11.08),(55.5,7.22),(55.15,6.52),(4.70,6.52)]
    lathe(root,b,"ph2e/body",barrel,"anodized",n=64)
    shape(b,"cylinder",(0,0,30.1),(12.5,25.4),**HARD)
    knob = body(b,"thumbscrew",(-12.4,0,42.8),euler="0 -1.57079632679 0")
    # Keep the fixed child massless. All moving mass is in the specified inertia.
    grip = 7.25-.17*(np.arange(144)%2)
    socket = hexagon(4.8,144)
    profile = [(0,.04),(0,3.17),(2.0,3.17),(2.0,6.80),(2.47,grip),
               (9.45,grip),(9.9,6.84),(9.9,socket+.22),(9.68,socket),
               (6.5,socket),(6.5,.04)]
    lathe(root,knob,"ph2e/knob",profile,"anodized",n=144,mass="0")
    shape(knob,"cylinder",(0,0,5.9),(7.25,3.95),mass="0",**HARD)
    top = 81.
    profile = [(top-50.8,.04),(top-50.8,6.1),(top-50.6,6.35),
               (top-3.15,6.35),(top-.10,5.08),(top,4.94),(top,.04)]
    obj = lathe(root,b,"tr2/shaft",profile,"steel",n=64)
    obj.set("name","optical_post")
    shape(b,"cylinder",(0,0,68.25),(6.35,12.75),**HARD)
    # The gallery replaces these bore mouths with a transverse drilled hole.
    for sign in (-1,1):
        shape(b,"cylinder",(0,sign*6.29,top-10.2),(1.6,.075),"anodized",
              zaxis="0 1 0",name=f"post_bore{sign}")
    thread(root,b,"post_stud",4.166,.79375,top,top+4.1,"steel")
    shape(b,"cylinder",(0,0,top+2.05),(2.08,2.05),**HARD)
    shape(b,"cylinder",(0,0,top+4.1),(1.04,.02),"oxide")
    return b
