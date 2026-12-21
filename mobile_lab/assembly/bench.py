"""Optical table, sample carriers and unmarked selection rack."""
from math import cos, pi, sin, sqrt
from pathlib import Path
from xml.etree.ElementTree import SubElement

import numpy as np

from ..handling.tools import TOOLS, tweezers
from .parts import (HARD, SCREWS, TOOL_CONTACT, annulus, blade_length, body,
                    collar, driver, handle_scale, loft, mesh, mm, numbers, receiver, screw,
                    screw_head, shape)


PITCH = 25.4
TOP = 900.
JAW_KINDS = ("steel", "soft", "flat")
DIES = {"small": 10., "large": 20.}


def layout(seed):
    sign = -1 if seed % 2 else 1
    # Each station moves to the opposite end. Retainer holes face the front.
    columns = {"small":16, "large":22, "post":30}
    if sign < 0:
        columns.update(small=22,large=16)
    places = {k: np.array((sign*c*PITCH,7*PITCH,TOP)) for k,c in columns.items()}
    places["rack"] = np.array((-sign*610.,178.,TOP))
    return places


def solid(parent, pos, size, mat, **kw):
    return shape(parent,"box",pos,size,mat,contype="1",conaffinity="1",**kw)


def surround(parent, limits, outer, bottom, top):
    """Fill a rectangle except for a square patch centred on a clearance hole."""
    left, right, front, back = limits
    for x1,x2,y1,y2 in ((left,right,front,-outer),(left,right,outer,back),
                        (left,-outer,-outer,outer),(outer,right,-outer,outer)):
        shape(parent,"box",((x1+x2)/2,(y1+y2)/2,(bottom+top)/2),
              ((x2-x1)/2,(y2-y1)/2,(top-bottom)/2),**HARD)


def table(root, hole):
    """4 by 8 ft isolation table, first ¼-20 taps 1 inch from the edges."""
    half_x, half_y = 48*PITCH, 24*PITCH
    b = body(root.find("worldbody"),"optical_table",(0,half_y,TOP))
    for x in (-815.,815.):
        for y in (-395.,395.):
            for z, h, r, color in ((-885,15,140,"rubber"),(-580,290,128,"anodized"),
                                    (-285,8,132,"steel"),(-266,12,107,"rubber")):
                shape(b,"cylinder",(x,y,z),(r,h),color,contype="1",conaffinity="1")
    solid(b,(0,0,-134),(half_x,half_y,120),"resin")
    shape(b,"box",(0,0,-250),(half_x+.2,half_y+.2,3.5),"oxide")
    for side in (-1,1):
        shape(b,"box",(side*(half_x-6.35),0,-7),(6.35,half_y,7),"satin_steel")
        shape(b,"box",(0,side*(half_y-6.35),-7),(half_x-12.7,6.35,7),"satin_steel")
    # MuJoCo uses an atlas. The gallery exchanges this surface for recessed steel.
    assets = root.find("asset")
    path = str(Path(__file__).with_name("taps.png"))
    SubElement(assets,"texture",type="2d",file=path,name="newport")
    SubElement(assets,"material",name="newport",texture="newport",texrepeat="47.5 23.5",
               specular=".52",shininess=".33")
    shape(b,"box",(0,0,-3.2),(half_x-12.7,half_y-12.7,3.2),"newport",name="newport_surface")
    # The target is an actual through-hole. Other taps form a common support plane.
    x, y = hole[:2]
    patch = body(b,"table_thread",(x,y-half_y,0))
    surround(patch,(-half_x-x,half_x-x,-y,2*half_y-y),4.7,-14,0)
    collar(patch,3.25,6.66,-14,0,**HARD)


def cradle(root, b, x, y, z, radius):
    """Vee blocks with two small rubber contacts under the cylindrical handle."""
    notch = z-(radius+.50)/cos(pi/6)
    profile = [(0,5),(14,5),(14,notch+14/sqrt(3)),(0,notch)]
    for sign in (-1,1):
        points = [(u*sign,v,h) for v in (-3,3) for u,h in profile]
        g = mesh(root,b,f"cradle_{sign}_{radius:g}",points,None,pos=mm((x,y,0)))
        g.set("material","resin")
        g.set("group","2")
        shape(b,"sphere",(x+sign*(radius+1.3)*.5,y,z-(radius+1.3)*cos(pi/6)),(1.3,),
              "rubber",contype="1",conaffinity="1",**TOOL_CONTACT)


def rack(root, pos, seed):
    b = body(root.find("worldbody"),"tool_rack",pos)
    solid(b,(0,0,2.5),(232,125,2.5),"bench_mat")
    # Every row has its own order. There is no correspondence between columns.
    screw_order = ("large","post","small") if seed % 2 else ("post","small","large")
    driver_order = ("post","small","large") if seed % 2 else ("large","post","small")
    tweezer_order = ("steel","flat","soft") if seed % 2 else ("soft","steel","flat")
    for i, key in enumerate(screw_order):
        s = SCREWS[key]
        center = np.array((-57+i*38,-16,34.))
        cup = body(b,"rest/"+key,center)
        # The shank rests in a short blind hole. Its upper threads are exposed.
        socket = s.diameter/2+.075
        depth = .56*s.length
        shape(cup,"cylinder",(0,0,-14.5),(12,14.5),"anodized",
              contype="1",conaffinity="1",**HARD)
        annulus(root,cup,"rim/"+key,12,socket,0,depth,"anodized",bevel=.22)
        collar(cup,socket,11.6,0,depth,**HARD)
        screw(root,s,pos+center+(0,0,s.length+.005),.15+.18*i+.15*(seed%2))
    for i, key in enumerate(tweezer_order):
        spec = TOOLS[key]
        x, y, z = -204+49*i, -63, 43.
        for dy in (37.,112.):
            # The taper of each model has a different width at the front rail.
            if dy==112.:
                width = spec.width
            elif key=="steel":
                width = spec.width*(.84+.16*4/15)
            else:
                width = 7.9+(9.6-7.9)*9/16
            under = z+(spec.width-width)*.5-1.5
            solid(b,(x,y+dy,(under+5)*.5),(14,2.5,(under-5)*.5),"resin")
            shape(b,"capsule",(x,y+dy,under),(1.5,12),"rubber",zaxis="1 0 0",
                  contype="1",conaffinity="1",**TOOL_CONTACT)
        span = {"steel":3.8,"soft":5.5,"flat":6.35}[key]
        tweezers(root,"tweezer/"+key,key,(pos+(x,y,z+spec.width/2+.01))*.001,
                 (sqrt(.5),-sqrt(.5),0,0),span=span*.001,opening=spec.opening*.001)
    for i, key in enumerate(driver_order):
        s = SCREWS[key]
        x, y, z = 76+63*i, -16, 51.
        for dy, radius in ((8.,4.),(92.,5.7)):
            cradle(root,b,x,y+dy,z,radius*handle_scale(s))
        driver(root,s,pos+(x,y-blade_length(s),z+.015))


def rounded_rectangle(bounds, bevel):
    left, right, bottom, top = bounds
    corners = [(right,top), (left,top), (left,bottom), (right,bottom)]
    points = []
    for i, (x,y) in enumerate(corners):
        center = np.array((x,y)) - bevel*np.sign((x,y))
        arc = np.linspace(i*pi/2,(i+1)*pi/2,6)
        for t in arc:
            points.append(center+bevel*np.array((cos(t),sin(t))))
        edge = np.array(corners[(i+1)%4])-np.array((x,y))
        edge -= 2*bevel*np.sign(edge)
        start = points[-1]
        points.extend(start+fraction*edge for fraction in np.linspace(0,1,16)[1:-1])
    return np.array(points)


def plate(root,parent,name,bounds,bottom,top,hole,material,corner=1.):
    """Rounded, chamfered plate with an open bore at local (0, 0)."""
    outer = rounded_rectangle(bounds,corner)
    r = np.linalg.norm(outer,axis=1)
    direction = outer/r[:,None]
    edge = min(.16,.18*(top-bottom))
    profile = [(bottom,r-edge), (bottom+edge,r), (top-edge,r), (top,r-edge),
               (top,hole+edge), (top-edge,hole), (bottom+edge,hole), (bottom,hole+edge)]
    rings = [np.column_stack((direction*np.asarray(w).reshape(-1,1),np.full(len(r),z)))
             for z,w in profile]
    loft(root,parent,name,rings,material)
    outer = min(hole+.38,min(abs(v) for v in bounds)*.92)
    surround(parent,bounds,outer,bottom,top)
    collar(parent,hole,outer*1.415,bottom,top,**HARD)


def holder(root,s,center):
    """Custom fixed die carriers with two opposed retaining leaves."""
    name = "holder/"+s.name
    b = body(root.find("worldbody"),name,center)
    small = s.name=="small"
    side = DIES[s.name]
    offset = side/2+s.head/2+1.3
    width, depth, anchoring = (75,35,PITCH) if small else (120,55,2*PITCH)
    solid(b,(0,0,4),(width/2,depth/2,4),"anodized",**HARD)
    for x in (-anchoring,anchoring):
        annulus(root,b,"anchor_washer",6.3,3.3,8,9.25,"satin_steel",pos=mm((x,0,0)))
        screw_head(root,b,SCREWS["post"],(x,0,9.25))
        shape(b,"cylinder",(x,0,12.4),(4.78,3.16),**HARD)

    # The free retainer bore and the tapped seat share the same axis.
    half = 14. if small else 22.
    front = body(b,name+"/front",(0,-offset,0))
    plate(root,front,name+"/platen",(-half,half,offset-half,offset+half),8,18,
          s.diameter/2+.055,"brass",corner=2.2)
    die = body(b,"sample/"+s.name,(0,0,18.))
    thickness = .5
    solid(die,(0,0,thickness/2),(side/2,side/2,thickness/2),"silicon")
    # Lithographed test structures on polished silicon.
    for x in (-.30,0,.30):
        for y in (-.27,0,.27):
            for dx in (-.069,.069):
                shape(die,"box",((x+dx)*side,y*side,.501),(.021*side,.021*side,.001),"gold")
            shape(die,"box",(x*side,y*side,.501),(.048*side,.003*side,.001),"gold")
    w = 3.2 if small else 4.8
    tongue = offset-side/2+1.
    back = body(b,name+"/back",(0,offset,0),euler=numbers((0,0,pi)))
    for leaf in (front,back):
        plate(root,leaf,name+"/shim",(-w,w,-w,tongue-1.10),18.,18.+thickness,
              s.diameter*.58,"satin_steel",corner=.8)
        plate(root,leaf,name+"/leaf",(-w,w,-w,tongue),18.+thickness,18.+s.plate,
              s.diameter*.58,"steel",corner=1.)
    screw_head(root,back,s,(0,0,18.+s.plate))
    shape(back,"cylinder",(0,0,18+s.plate+s.height/2),(s.head/2,s.height/2),**HARD)
    receiver(root,s,center+(0,-offset,18.),front,(0,0,18.+s.plate))
