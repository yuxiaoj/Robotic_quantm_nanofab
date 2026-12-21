"""Shared modular walls, return grilles, lighting and bolted bench frames."""
from itertools import product
import math
import xml.etree.ElementTree as ET
import numpy as np
from .native import numbers
from .base import box, DARK, SILVER

PANEL = ".847 .85 .825 1"
ENAMEL = ".865 .884 .872 1"


def wall(parent, pos, length, yaw, doorway=False, services=False):
    b = ET.SubElement(parent, "body", pos=numbers(pos),euler=numbers([0,0,yaw]))
    box(b,(0,.049,1.53),(length,.10,3.06),PANEL)
    box(b,(0,-.012,.083),(length,.02,.166),SILVER,collide=False)
    n = math.ceil(length/1.18)
    for x in np.linspace(-length/2,length/2,n+1)[1:-1]:
        box(b,(x,-.005,1.6),(.023,.012,2.85),SILVER,collide=False)
        box(b,(x,-.012,1.6),(.003,.002,2.83),".43 .46 .46 1",collide=False)
    if doorway:
        box(b,(0,-.06,1.16),(1.75,.08,2.32),SILVER)
        for i in (-1,1):
            x=i*.412
            box(b,(x,-.101,1.135),(.817,.018,2.27),ENAMEL)
            box(b,(x,-.112,1.63),(.638,.008,.905),SILVER,collide=False)
            box(b,(x,-.12,1.63),(.597,.009,.87),".23 .36 .40 1",collide=False,material="partitionglass")
            for z in (.82,1.06):
                box(b,(.075*i,-.13,z),(.02,.048,.02),SILVER,collide=False)
            box(b,(.075*i,-.165,.94),(.021,.022,.26),DARK)
            box(b,(x,-.111,.18),(.807,.014,.34),SILVER,collide=False)
    if services:
        for x in (-length*.34,length*.34):
            box(b,(x,-.028,.57),(.588,.045,.704),ENAMEL)
            box(b,(x,-.051,.57),(.532,.005,.65),DARK,collide=False)
            for z in np.linspace(.26,.88,25):
                box(b,(x,-.06,z),(.528,.024,.018),SILVER,collide=False,euler=".3 0 0")


def shell(root,task):
    process = task.startswith("fab.")
    width, front, back = (6.5,-4.8,1.26) if process else (5.,-3.2,1.58)
    mid = (front+back)/2
    depth = back-front
    asset,world = root.find("asset"),root.find("worldbody")
    ET.SubElement(asset,"material",name="partitionglass",specular=".82",shininess=".76")
    ET.SubElement(world, "geom", name="epoxy_floor", type="plane", size=numbers((width/2,depth/2,.01)),
                  pos=numbers((0,mid,0)),friction=".76 .001 .0001",rgba=".66 .70 .70 1")
    wall(world,(0,back,0),width,0,services=True)
    wall(world,(0,front,0),width,math.pi,doorway=not process)
    wall(world,(-width/2,mid,0),depth,math.pi/2,doorway=process)
    wall(world,(width/2,mid,0),depth,-math.pi/2,services=True)
    box(world,(0,mid,3.04),(width,depth,.06),".78 .8 .78 1",name="ceiling")
    for x in np.arange(-width/2,width/2,1.2):
        box(world,(x,mid,3.),(.021,depth,.017),SILVER,collide=False)
    for y in np.arange(front,back,.60):
        box(world,(0,y,3.),(width,.019,.017),SILVER,collide=False)
    warm = task in ("fab.write_develop","fab.coat_bake","fab.develop")
    diffuse = ".38 .335 .244" if warm else ".35 .36 .384"
    for i,(x,y) in enumerate(product((-width/4,width/4),np.linspace(front+.70,back-.66,3))):
        box(world,(x,y,2.967),(1.23,.258,.073),ENAMEL,collide=False)
        color = "1 .86 .52 1" if warm else "1 .995 .972 1"
        box(world,(x,y,2.921),(1.186,.222,.023),color,collide=False,name=f"luminaire_{i}")
        ET.SubElement(world,"light",pos=numbers((x,y,2.871)),dir="0 0 -1",
                      diffuse=diffuse,attenuation="1.0 .07 .06",castshadow="false",
                      cutoff="85",exponent="1")
    ET.SubElement(world,"camera",name="room/overview",pos=numbers((0,front+.19,1.90)),
                  euler="1.26 0 0",fovy="68")


def bench(world,x,y,width,depth,top):
    b=ET.SubElement(world,"body",pos=numbers((x,y,0)))
    box(b,(0,0,top-.02),(width,depth,.04),ENAMEL)
    for i,j in product((-1,1),repeat=2):
        X,Y = i*(width/2-.04),j*(depth/2-.04)
        box(b,(X,Y,top/2),(.042,.042,top-.080),SILVER)
        box(b,(X,Y,.025),(.053,.053,.049),DARK)
    for z in (.16,top-.055):
        for j in (-1,1):
            box(b,(0,j*(depth/2-.04),z),(width-.06,.032,.032),SILVER)
        for i in (-1,1):
            box(b,(i*(width/2-.04),0,z),(.032,depth-.06,.032),SILVER)
    box(b,(0,0,.184),(width-.125,depth-.055,.022),ENAMEL)
    return b
