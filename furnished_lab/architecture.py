"""Cleanroom partitions, service gallery and doors in the original room coordinates.

Walls use local X along the panel, -Y into the room. Glazed openings
have frames, seals and a shallow service corridor behind them.
"""
from itertools import product
from math import ceil, pi, sin, cos
import xml.etree.ElementTree as ET

import numpy as np

from mobile_lab.base import box
from mobile_lab.native import numbers
from rooms.props import FRONT
from rooms.scene import Room
from .workstations import add_body
from .services import access, outlets


def palette(room, amber):
    room.material("cladding", "d5d5c8", .045, .38, "paint")
    room.material("edge", "b9bcb3", .45, .37)
    room.material("filter_frame", "d2d4cb", .13, .4)
    room.material("velour", "161521", rough=.91, style="cloth")
    room.material("exit", "ff3621", rough=.24, emission=.75)
    room.material("safety_glass", "fac757" if amber else "e9faf5",
                  rough=.038, transmission=.945, style="glass")
    room.material("strip", "ffc337" if amber else "fffff5", rough=.19, emission=.94)
    room.material("metal_foil", "bdc0c5", .79, .28)
    room.material("galvanized", "9c9e9a", .74, .334)
    room.material("pipe_dn", "3788ac", .04, .38)
    room.material("floor_cove", "8f948a", .02, .35)


def screw(b,x,y,z,r=.004,slot=True):
    b.cyl((x,y,z),r,.002,"steel",.0005,FRONT,False,n=12)
    if slot:
        b.box((x,y-.0011,z),(.0007,.0003,r*1.3),"charcoal",
              rot=(0,x*38+z,0),collide=False)


def infill(b,left,right,low,high):
    w, h = right-left, high-low
    x, z = (left+right)/2, (low+high)/2
    b.box((x,.053,z),(w,.106,h),"cladding",.002)
    if not low:
        b.box((x,-.006,.073),(w,.013,.146),"floor_cove",.003)
        b.box((x,-.012,.147),(w,.007,.007),"aluminum",.001,collide=False)
    for x in np.linspace(left,right,ceil(w/1.218)+1)[1:-1]:
        b.box((x,-.004,z),(.034,.010,h),"edge",.001,collide=False)
        b.box((x,-.0092,z),(.025,.004,h-.004),"filter_frame",.0008,collide=False)


def frame(b,x,z,w,h,mat,depth,border,y):
    """Edge lengths are measured to the outside of the reveal."""
    for s in (-1,1):
        b.box((x+s*(w-border)/2,y,z),(border,depth,h),mat,.0015,collide=False)
        b.box((x,y,z+s*(h-border)/2),(w-2*border,depth,border),mat,.0015,collide=False)


def glazing(b,x,z,w,h):
    b.box((x,0,z),(w,.0095,h),"safety_glass",.002)
    frame(b,x,z,w+.040,h+.040,"steel",.034,.024,-.004)
    frame(b,x,z,w+.002,h+.002,"rubber",.017,.012,0)
    for i,j in product((-1,1), repeat=2):
        screw(b,x+i*(w/2+.008),-.021,z+j*(h/2-.034),.0025,False)


def door_leaf(r,b,s,view):
    x0 = s*.842
    # Independent inward-swinging leaves on overhead door closers.
    limits = (0,1.57) if s>0 else (-1.57,0)
    leaf = r.body(b.name+("/door_left" if s<0 else "/door_right"),(x0,-.023,.011),
                  parent=b.name, mass=34.0, joint=dict(type="hinge",axis=(0,0,1),
                  range=limits,stiffness=13.,damping=7.,frictionloss=.70))
    x, w, h = -s*.423,.832,2.219
    if view:
        for dx in (-.352,.352):
            leaf.box((x+dx,.023,h/2),(.128,.044,h),"cladding",.002)
        for lo,hi in ((0,1.20),(2.05,h)):
            leaf.box((x,.023,(lo+hi)/2),(.576,.044,hi-lo),"cladding",.002)
        glazing(leaf,x,1.625,.576,.85)
    else:
        leaf.box((x,.023,h/2),(w,.044,h),"cladding",.002)
    leaf.box((x,.0002,.18),(w-.014,.002,.335),"steel",.0007,collide=False)
    for dx,z in product((-.395,.395),(.027,.328)):
        screw(leaf,x+dx,-.001,z)
    for z in (.246,1.103,2.028):
        leaf.cyl((0,0,z),.0071,.115,"chrome",.001,collide=False,n=18)
        for dz in (-.034,-.012,.012,.034):
            leaf.cyl((0,0,z+dz),.0073,.00095,"anodized",collide=False,n=16)
    a = -s*.767
    leaf.box((a,-.001,1.01),(.088,.005,.413),"steel",.002,collide=False)
    for z in (.87,1.15):
        leaf.rod((a,-.004,z),(a,-.086,z),.0104,"chrome")
        leaf.cyl((a,-.005,z),.017,.004,"chrome",.0009,FRONT,False)
    leaf.cyl((a,-.090,1.01),.0135,.330,"steel",.004)
    # Concealed overhead closer and strike plate.
    leaf.box((-.218*s,-.029,2.147),(.279,.063,.069),"aluminum",.007)
    for dx in (-.124,.124):
        screw(leaf,-.218*s+dx,-.061,2.147)


def doorway(r,b,view):
    for s in (-1,1):
        b.box((s*.878,.011,1.125),(.064,.125,2.25),"edge",.003)
        b.box((s*.841,.030,1.12),(.012,.007,2.24),"rubber",collide=False)
        door_leaf(r,b,s,view)
    b.box((0,.011,2.27),(1.82,.125,.064),"edge",.0025)
    b.box((0,-.035,2.49),(.312,.067,.189),"white",.009)
    # Letters are red acrylic over the white backplate.
    b.text("EXIT",(0,-.069,2.49),.115,"exit",FRONT,font="bold")
    b.box((1.113,-.023,1.08),(.09,.042,.131),"plastic",.01)
    b.box((1.113,-.045,1.125),(.052,.004,.0035),"ledgreen",.001,collide=False)
    b.text("PROX",(1.113,-.0445,1.064),.010,"edge",FRONT)
    if not view:
        b.box((-.382,-.059,2.49),(.294,.118,.150),"charcoal",.01)
        b.box((-.382,-.121,2.49),(.282,.012,.136),"red",.004,collide=False)
        b.text("LASER\nIN USE",(-.382,-.128,2.489),.042,"white",FRONT,font="bold")


def return_air(b,x):
    z=.578
    b.box((x,-.016,z),(.582,.032,.77),"edge",.003)
    b.box((x,-.032,z),(.539,.003,.728),"charcoal",collide=False)
    for h in np.linspace(z-.35,z+.35,32):
        b.box((x,-.04,h),(.54,.026,.003),"filter_frame",.001,
              rot=(.62,0,0),collide=False)
    frame(b,x,z,.584,.77,"filter_frame",.032,.020,-.034)
    for dx,dz in product((-.28,.28),(-.365,.365)):
        screw(b,x+dx,-.051,z+dz)


def gallery(b):
    """A shallow chase gives real parallax and reflected light in the glass."""
    b.box((0,1.53,1.48),(3.96,.09,3.0),"cladding")
    b.box((0,.80,2.98),(4.,1.49,.08),"cladding")
    b.box((0,.789,-.021),(4.,1.572,.04),"floor_cove",collide=False)
    for s in (-1,1):
        b.box((s*1.96,.79,1.485),(.080,1.40,2.97),"cladding")
    b.box((0,.68,2.936),(2.31,.314,.012),"strip",.002,collide=False)
    for x in (-1.3,-.32,.66,1.64):
        b.box((x,1.474,1.48),(.026,.024,2.93),"edge",.001,collide=False)
    for x in (-.904,-.578):
        b.box((x,1.384,1.44),(.317,.179,.867),"galvanized",.005)
        b.box((x,1.286,1.44),(.306,.016,.849),"filter_frame",.003,collide=False)
        b.box((x+.095,1.267,1.453),(.024,.031,.117),"charcoal",.005,collide=False)
        for dx in (-.055,0.,.055):
            b.cyl((x+dx,1.36,2.405),.016,1.08,"steel",.001,collide=False,n=16)
    for j,material in enumerate(("steel","steel","copper","pipe_dn","metal_foil")):
        x=.35+j*.103
        radius=(.035,.036,.026,.044,.043)[j]
        b.cyl((x,1.354,1.47),radius,2.936,material,.001,n=24)
        for z in (.66,1.85,2.58):
            b.cyl((x,1.354,z),radius+.003,.019,"steel",.001,collide=False,n=20)
    b.box((0,1.47,.099),(3.93,.037,.191),"floor_cove",.002,collide=False)
    b.box((1.33,1.423,1.5),(.352,.128,.46),"galvanized",.003)
    for j in range(3):
        b.cyl((1.235+j*.094,1.35,1.642),.014,.021,("ledgreen","red","charcoal")[j],
              .002,FRONT,False,n=16)


def wall(r,side,pos,yaw,width,door=False,window=False,laser=False):
    b=r.body("shell/"+side,pos,yaw)
    half=width/2
    opening=.909 if door else 1.191
    if door or window:
        infill(b,-half,-opening,0,3.03)
        infill(b,opening,half,0,3.03)
        infill(b,-opening,opening,2.301,3.03)
        if door:
            doorway(r,b,not laser)
        else:
            infill(b,-opening,opening,0,1.382)
            for x in (-.596,.596):
                glazing(b,x,1.842,1.151,.90)
            b.box((0,-.012,1.842),(.035,.098,.92),"edge",.001)
        gallery(b)
    else:
        infill(b,-half,half,0,3.03)
    if side in ("east","west"):
        for x in (half-.427,-half+.427):
            return_air(b,x)
    return b


def drape(b,left,right,top=2.741):
    """Folded velour curtains on a fixed light baffle, with a sewn lower hem."""
    w=right-left
    panels=ceil(w/1.23)
    mid=(left+right)/2
    b.box((mid,-.069,top+.057),(w+.006,.050,.047),"aluminum",.003)
    b.box((mid,-.056,top/2),(w,.066,top-.04),None)
    for x in np.linspace(left+.018,right-.018,panels+1):
        b.box((x,-.054,top+.100),(.028,.106,.047),"anodized",.004,collide=False)
    for p in range(panels):
        start=left+p*w/panels
        xs=np.linspace(start,start+w/panels+.01,151)
        verts,faces=[],[]
        levels=[.054,.059,.103,.107,.129,.38,.9,1.74,2.4,top-.065,top-.013,top]
        for j,z in enumerate(levels):
            v=z/top
            for i,x in enumerate(xs):
                phase=58*x+.94*sin(16*x)+1.16*sin(5*x)+(1-v)*sin(x*11)
                amp=.025+.010*sin(x*6.)
                y=-.096+amp*(1-.47*v)*sin(phase)+.005*cos(phase*2.2)+.005*(p%2)
                if j in (1,2,10):
                    y-=.0022
                verts.append((x,y,z+.008*cos(phase)*max(1-3*v,0)))
                if i and j:
                    n=len(verts)-1
                    faces.append((n-1-len(xs),n-len(xs),n,n-1))
        b.mesh(verts,faces,"velour",smooth=True)
        for i in range(7,len(xs),18):
            x,y,_=verts[-len(xs)+i]
            b.rod((x,y,top-.028),(x,-.074,top+.044),.0024,"steel",False,n=10)


def pipes(b,width,etch):
    """Utility runs reach the tool backs, with unions, rails and line tags."""
    lines=[("DIW","pipe_dn",.017),("N₂","steel",.0127),
           ("VAC","copper",.019),("CDA","steel",.014)]
    for x in np.linspace(-width/2+.19,width/2-.19,7):
        b.box((x,-.027,2.444),(.032,.046,.429),"galvanized",.003,collide=False)
        for i in range(len(lines)):
            y,z=-.086,2.303+.09*i
            b.box((x,-.069,z),(.021,.049,.046),"steel",.002,collide=False)
            b.cyl((x,y,z),lines[i][2]+.0025,.012,"chrome",rot=(0,pi/2,0),collide=False,n=18)
    for i,(tag,mat,r) in enumerate(lines):
        y,z=-.086,2.303+.09*i
        b.rod((-width/2,y,z),(width/2,y,z),r,mat,True,n=24)
        for x in (-width*.37,width*.37):
            b.cyl((x,y,z),r+.001,.118,"white",rot=(0,pi/2,0),collide=False,n=20)
            b.text(tag+"   →",(x,y-r-.0015,z),.014,"black",FRONT,font="bold")
        for s in (-1,1):
            x=s*((1.02 if etch else 1.32)+i*.081)
            b.rod((x,y,z),(x,-.155,z),r,mat,False,n=20)
            b.sphere((x,-.155,z),r,mat,collide=False)
            b.rod((x,-.155,z),(x,-.155,1.88),r,mat,True,n=20)
            for h in (z-.045,2.16,1.987):
                b.cyl((x,-.155,h),r+.004,.019,"brass",collide=False,n=6)
            b.cyl((x,-.155,2.016),r+.006,.066,"steel",.002,collide=False,n=10)
            b.cyl((x,-.183,2.016),.006,.035,"steel",rot=FRONT,collide=False,n=16)
            b.box((x,-.203,2.047),(.014,.008,.078),
                  ("blue","black","red","green")[i],.003,collide=False)
            b.cyl((x,-.155,1.890),r+.002,.02,"anodized",.002,collide=False,n=20)


def roof(r,world,width,front,back,amber,clean):
    mid,depth=(front+back)/2,back-front
    b=r.body("shell/roof")
    b.box((0,mid,3.03),(width,depth,.038),"edge",.0)
    nx,ny=(5,10) if clean else (4,8)
    sx,sy=width/nx,depth/ny
    row_ratio=(1,ny//2-1,ny-2)
    light_centers=[]
    for col,row in product(range(nx),range(ny)):
        x=(col+.5)*sx-width/2
        y=front+(row+.5)*sy
        b.box((x,y,3.000),(sx-.014,sy-.014,.020),"white",.002,collide=False)
        if row in row_ratio and col in (1,nx-2):
            light_centers.append((x,y))
            b.box((x,y,2.970),(sx-.028,.412,.047),"filter_frame",.005,collide=False)
            b.box((x,y,2.947),(1.204,.354,.008),"aluminum",.002,collide=False)
            for s in (-1,1):
                b.box((x+s*.597,y,2.929),(.019,.336,.032),"white",.003,collide=False)
        elif (clean and row%2==0) or (not clean and col in (0,nx-1) and row in (3,6)):
            # HEPA modules sit flush with the grid. The faces have louvred grilles.
            b.box((x,y,2.985),(sx-.049,sy-.048,.014),"filter_frame",.003,collide=False)
            b.box((x,y,2.978),(sx-.112,sy-.107,.006),"galvanized",collide=False)
            for offset in np.linspace(-sy/2+.066,sy/2-.066,24):
                b.box((x,y+offset,2.970),(sx-.112,.011,.010),"filter_frame",collide=False)
            b.box((x,y,2.964),(.008,sy-.068,.008),"edge",collide=False)
        elif col == nx//2 and row in (1,ny-2):
            b.cyl((x,y,2.980),.051,.020,"chrome",.003,collide=False)
            b.cyl((x,y,2.953),.009,.037,"brass",.001,collide=False)
            b.cyl((x,y,2.932),.022,.006,"steel",.001,collide=False)
    for k,(x,y) in enumerate(light_centers):
        rgb=(1.,.79,.28) if amber else (1.,.99,.966)
        box(world,(x,y,2.932),(1.177,.303,.020),numbers((*rgb,1)),
            name=f"luminaire_{k}",collide=False)
        ET.SubElement(world,"light",pos=numbers((x,y,2.875)),dir="0 0 -1",
                      diffuse=numbers(np.multiply(rgb,.32 if amber else .245)),
                      attenuation="1.0 .10 .08",castshadow="false",cutoff="84",exponent="1.2")


def shell(root,task):
    clean = task.startswith("fab.")
    laser = task.startswith("screw.")
    amber = task in ("fab.coat_bake","fab.write_develop","fab.develop")
    width,front,back = (6.50,-4.80,1.26) if clean else (5.,-3.20,1.58)
    mid=(front+back)/2
    world=root.find("worldbody")
    ET.SubElement(world,"geom",name="epoxy_floor",type="plane",
                  pos=numbers((0,mid,0)),size=numbers((width/2,(back-front)/2,.01)),
                  friction=".76 .001 .0001",rgba=".68 .66 .596 1")
    r=Room("Partitions")
    palette(r,amber)
    north=wall(r,"north",(0,back,0),0,width)
    south=wall(r,"south",(0,front,0),pi,width,door=not clean,laser=laser)
    west=wall(r,"west",(-width/2,mid,0),pi/2,back-front,door=clean)
    east=wall(r,"east",(width/2,mid,0),-pi/2,back-front,window=not laser)
    access(r,west if clean else south,clean,laser)
    outlets(east,-1.610,1.335,1.215)
    if clean:
        pipes(north,width,not amber)
        pipes(south,width,not amber)
    else:
        if not laser:
            outlets(west,-.327,2.106,1.218)
        drape(north,-2.31 if laser else -1.53,2.36 if laser else 1.38)
        if laser:
            drape(west,-1.08,2.29)
    roof(r,world,width,front,back,amber,clean)
    for part in r.bodies.values():
        add_body(root,part,r.materials)
    # Warm the actual robot camera along with the reference views.
    lamp=root.find("visual/headlight")
    lamp.set("ambient",".32 .260 .14" if amber else ".26 .264 .27")
    lamp.set("diffuse",".41 .342 .188" if amber else ".37 .36 .35")
    lamp.set("specular",".05 .05 .05")
    ET.SubElement(world,"camera",name="room/overview",pos=numbers((0,front+.19,1.90)),
                  euler="1.26 0 0",fovy="68")
