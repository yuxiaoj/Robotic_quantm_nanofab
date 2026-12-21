"""Small moulded parts, etched scales and adhesive labels.

All dimensions are metric. The local XY plane faces the operator. These
pieces live on the rigid instrument case, inside its collision envelope.
"""
from math import cos, pi, sin
import random

import numpy as np

from .cartons import barcode
from .fabrication_pen import handwrite
from .scene import rotation


def _shell(b, at, layers, mat, rot):
    """Loft closed contours and retain sharp, planar cap normals."""
    n = len(layers[0])
    faces = []
    for i in range(1,len(layers)):
        for j in range(n):
            a, c = (i-1)*n+j, (i-1)*n+(j+1)%n
            faces.append((a,c,c+n,a+n))
    start = n*len(layers)
    for j in range(n):
        next_j = (j+1)%n
        faces.append((start+next_j,start+j,start+2*n))
        faces.append((start+n+j,start+n+next_j,start+2*n+1))
    layers.extend((layers[0],layers[-1],
                   [[0,0,layers[0][0][2]], [0,0,layers[-1][0][2]]]))
    b.mesh(np.vstack(layers) @ rotation(rot).T + at,faces,mat,True)


def rounded(b, at, size, radius, mat, rot=0, bevel=0.):
    """Moulded rectangle with independent corner and edge radii."""
    half = np.asarray(size[:2])/2
    radius = min(.999*min(half),radius)
    h = size[2]/2
    edge = min(bevel,.96*radius,.96*h)
    corners = np.repeat([[1,1],[-1,1],[-1,-1],[1,-1]],9,axis=0)
    angle = np.concatenate([np.linspace(i,i+1,9) for i in range(4)])*(pi/2)
    normal = np.column_stack((np.cos(angle),np.sin(angle)))
    levels = [(-h,0),(h,0)]
    if edge:
        levels = [(-h,edge),(-h+.293*edge,.293*edge),(-h+edge,0),
                  (h-edge,0),(h-.293*edge,.293*edge),(h,edge)]
    rows = []
    for z,cut in levels:
        xy = (half-radius)*corners+(radius-cut)*normal
        rows.append(np.column_stack((xy,np.full(len(xy),z))))
    _shell(b,at,rows,mat,rot)


def flutes(b, at, radius, depth, mat, rot=0, teeth=32):
    """Raised grip ridges with chamfers at the ends of each flute."""
    t = np.arange(4*teeth)*pi/(2*teeth)
    groove = np.tile((0,0,1,1),teeth)
    pitch = radius*pi/teeth
    edge = min(depth*.14,pitch*.55)
    rows = []
    for z,cut in ((-depth/2,.73),(-depth/2+edge,0),(depth/2-edge,0),(depth/2,.73)):
        r = radius - pitch*(cut+.36*groove*(1-cut))
        rows.append(np.column_stack((r*np.cos(t),r*np.sin(t),np.full(len(t),z))))
    _shell(b,at,rows,mat,rot)


def scale(b, at, radius, start, end, count, mat, rot=0, every=5):
    """Radially aligned major and minor graduations in a single print layer."""
    vertices,faces = [],[]
    for j,a in enumerate(np.linspace(start,end,count+1)):
        length = radius*(.126 if j%every==0 else .054)
        weight = radius*(.014 if j%every==0 else .008)
        n = np.array([cos(a),sin(a),0])
        edge = weight*np.array([-sin(a),cos(a),0])
        inner,outer = (radius-length)*n, radius*n
        vertices.extend((inner-edge,outer-edge,outer+edge,inner+edge))
        faces.append(tuple(range(j*4,j*4+4)))
    b.mesh(vertices @ rotation(rot).T+at,faces,mat)


def led_digits(b, value, at, height, rot):
    """Slanted, bevel-ended seven-segment dies under a smoked window."""
    codes = dict(zip("0123456789-",("abcdef","bc","abdeg","abcdg","bcfg","acdfg",
                                    "acdefg","abc","abcdefg","abcdfg","g")))
    frame = rotation(rot)
    shape = np.array([[-.216,0],[-.170,-.044],[.169,-.044],
                      [.217,0],[.165,.044],[-.17,.044]])
    segments = ((0,.456),(.228,.228),(.228,-.228),(0,-.456),
                (-.228,-.228),(-.228,.228),(0,0))
    active, idle = [],[]
    x = -.397*(len(value.replace(".",""))-1)
    for digit in value:
        if digit==".":
            p = frame @ (height*np.array([x-.462,-.452,0]))+at
            b.cyl(p,.059*height,.00002,"digit",rot=rot,collide=False,n=18)
            continue
        for key,(u,v) in zip("abcdefg",segments):
            target = active if key in codes[digit] else idle
            path = shape if not u else shape[:,::-1]*[-1,1]
            for a,c in path+[u,v]:
                target.append((x+a+.124*c,c,0))
        x += .794
    for verts,mat in ((active,"digit"),(idle,"digit_off")):
        if verts:
            hexagons = [tuple(range(i,i+6)) for i in range(0,len(verts),6)]
            b.mesh(height*np.array(verts) @ frame.T + at,hexagons,mat)


def sticker(b, at, width, height, mat="stock", rot=0):
    """Die-cut stock. Keep the printed centre flat, wrinkle the lifted edges."""
    rng = random.Random(b.name+str(tuple(at)))
    vertices, faces = [], []
    # Reserve the outer 3% for little nicks and raised corners.
    u = np.r_[-1., np.linspace(-.954,.954,17),1.]
    v = (-1.,-.942,-.68,0,.67,.942,1.)
    dogear = rng.choice((-1,1))
    rim = min(.00072,height*.025)
    for j,y in enumerate(v):
        for i,x in enumerate(u):
            z = 0.
            px, py = x*width*.5, y*height*.5
            if abs(x)==1 or abs(y)==1:
                chip = rng.random()**5
                z = rim*rng.uniform(-.05,.11)
                if abs(x)==1:
                    px -= x*min(rim,.02*width)*chip
                if abs(y)==1:
                    py -= y*rim*chip
                if x*dogear>.92 and y<-.64:
                    z += rim*(x*dogear-.92)*18
            vertices.append((px,py,z))
            if i and j:
                k = len(vertices)-1
                faces.append((k-len(u)-1,k-len(u),k,k-1))
    b.mesh(vertices @ rotation(rot).T+at,faces,mat,True)
    # Slightly oversized adhesive, visible at the chipped edges.
    lift = rotation(rot)[:,2]*.00009
    b.box(at-lift,(width+.00024,height+.00011,.000072),"gum",rot=rot,collide=False)


def write(b, text, center, height, rot=0, mat="marker_ink"):
    frame = rotation(rot)
    handwrite(b,text,height,mat,lambda u,v: frame@[u,v,0.]+center)


def triangle(b, at, width, rot=0):
    """ISO laser burst symbol; keep the radial wedges clear of the border."""
    frame = rotation(rot)
    def patch(outline,dz,mat):
        vertices = [frame @ [x*width,y*width,dz]+at for x,y in outline]
        vertices.append(np.mean(vertices,axis=0))
        b.mesh(vertices,[(0,1,3),(1,2,3),(2,0,3)],mat)
    patch(((-.5,-.291),(.5,-.291),(0,.575)),0.,"carbon")
    patch(((-.412,-.243),(.412,-.243),(0,.470)),.000023,"warning")
    # One mesh for the wedges; one longer ray exits horizontally.
    points = []
    for i in range(24):
        a = i*pi/12
        length = .257 if i==0 else (.156 if i%2 else .208)
        for angle,r in ((a-.128,.044),(a,length),(a+.128,.044)):
            points.append(frame@[r*cos(angle)*width,r*sin(angle)*width,.000055]+at)
    b.mesh(points,[(j,j+1,j+2) for j in range(0,len(points),3)],"carbon")
    b.cyl(frame@[0,0,.000055]+at,.048*width,.000014,"carbon",rot=rot,collide=False)


def inventory(b, center, value, w=.059, mat="stock", rot=None):
    """Machine-readable Code 39 asset strip, printed flush with the label."""
    rng = random.Random(value)
    if rot is None:
        rot = rng.uniform(-.081,.051)
    frame = rotation(rot)
    sticker(b,center,w,w*.37,mat,rot)
    b.text(value,frame @ [0,w*.091,.000074]+center,w*.073,
           "carbon",rot,font="mono")
    def project(x,y):
        return frame @ [x,y-.0615*w,.00007]+center
    barcode(b,value.replace(" ",""),project,.803*w,.157*w,"carbon")
