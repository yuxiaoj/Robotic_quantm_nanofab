"""Cleanroom instrument layout and physical modifications for shared samples."""
import math
from pathlib import Path
import tempfile
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .base import box, DARK, SILVER
from .native import ROOT, numbers, install
from .room import bench, ENAMEL
from .handling.tools import tweezers, paddle

MLA = np.array([0.,-3.88,0.])
ETCHER = np.array([0.,-3.88,0.])
SPIN = np.array([2.16,-3.837,.90])
PLATES = np.array([-1.94,-3.94,.862])
TRANSFER = np.array([2.01,-3.837,.90])
CHIP = np.array([1.58,-3.69,.92327])
WAFER = np.array([1.68,-3.837,.9932625])
SILICON = ".28 .27 .41 1"
GREEN = ".14 .63 .45 1"
BLUE = ".13 .32 .58 1"


def point(origin, x, y, z):
    """The four stations face into the aisle, opposite the wet hood."""
    return origin + [-x,-y,z]


def cyl(p, name, pos, radius, height, rgba, **attrs):
    return ET.SubElement(p,"geom",name=name,type="cylinder",pos=numbers(pos),
                         size=numbers((radius,height/2)),rgba=rgba,**attrs)


def legend(root, body, name, text, p, width, *, euler="0 0 0"):
    # Legends occur only on real controls and chemical containers.
    path = Path(tempfile.gettempdir()) / ("mobile-panel-"+name+".png")
    if not path.is_file():
        canvas=Image.new("RGB",(512,100),"#182830")
        font=ImageFont.truetype(str(ROOT/"assets/fonts/DejaVuSans-Bold.ttf"),60)
        ImageDraw.Draw(canvas).text((256,50),text,fill="white",font=font,anchor="mm")
        with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as file:
            canvas.save(file,format="PNG")
        Path(file.name).replace(path)
    asset=root.find("asset")
    ET.SubElement(asset,"texture",name=name,type="2d",file=str(path))
    ET.SubElement(asset,"material",name=name,texture=name,texuniform="false")
    box(body,p,(width,width*100/512,.00024),"1 1 1 1",collide=False,
        name=name,material=name,euler=euler,mass="0")


def button(root, parent, name, label, pos, color):
    b = ET.SubElement(parent,"body",name=name,pos=numbers(pos),gravcomp="1")
    ET.SubElement(b,"joint",name=name,type="slide",axis="0 0 -1",range="0 .004",
                  stiffness="850",damping="3")
    cyl(b,name+"_face",(0,0,.0085),.010,.013,color,mass=".010")
    cyl(parent,name+"_rim",pos,.014,.005,SILVER,contype="0",conaffinity="0")
    legend(root,parent,name+"_legend",label,np.array(pos)+[0,-.021,.00025],.052)


def carrier(root,wafer):
    world = root.find("worldbody")
    xyz = WAFER if wafer else CHIP
    x,y,z = xyz
    if wafer:
        # The 009 H-bar supports a 100 mm adaptor rather than an oversize
        # 150 mm cassette wafer. Peripheral access for the lower paddle.
        cyl(world,"boat",(x,y,.98025),.074,.0155,ENAMEL)
        cyl(world,"home",(x,y,.9905),.037,.005,DARK)
        for k in range(3):
            t = math.pi/6 + k*2*math.pi/3
            cyl(world,f"locator{k}",(x+.053*math.cos(t),y-.053*math.sin(t),.992),
                .002,.008,DARK)
    else:
        box(world,(x,y,.908),(.086,.073,.016),DARK)
        box(world,(x,y,.918),(.068,.053,.004),".41 .46 .49 1")
        box(world,(x,y,.9215),(.006,.008,.003),DARK,name="home")
        for sign in (-1,1):
            box(world,(x+sign*.0405,y,.923),(.005,.073,.014),DARK)
            box(world,(x,y+.034*sign,.923),(.076,.005,.014),DARK)
        lid=ET.SubElement(world,"body",name="box_cover",pos=numbers((x,y-.036,.9305)))
        ET.SubElement(lid,"joint",name="box_cover",axis="1 0 0",range="0 2.3",
                      damping=".004",frictionloss=".009",armature=".00003")
        box(lid,(0,.036,.0014),(.087,.073,.0028),".65 .72 .8 .42",name="clear_cover",mass=".018")
        box(lid,(0,.077,.003),(.026,.016,.005),DARK,mass=".003")
    b=ET.SubElement(world,"body",name="sample",pos=numbers(xyz))
    ET.SubElement(b,"freejoint",name="sample_pose")
    attrs=dict(priority="1",friction=".38 .00003 .000004",condim="4",
               solref=".002 1",solimp=".9998 .99995 .00001",density="2330")
    if wafer:
        cyl(b,"sample_surface",(0,0,0),.050,.000525,SILICON,**attrs)
    else:
        box(b,(0,0,0),(.010,.010,.00054),SILICON,name="sample_surface",**attrs)
    # A raised open rest allows the hand to close around the shank.
    fx,fy=1.39,-3.765
    box(world,(fx,fy+.065,.903),(.071,.166,.006),BLUE)
    for dy in (.018,.112):
        box(world,(fx,fy+dy,.928),(.052,.008,.046),DARK,friction=".72 .001 .00002")
    if wafer:
        paddle(root,"pick",(fx,fy,.9522),(.5,-.5,-.5,-.5),span=.000525,padded=True)
    else:
        tweezers(root,"pick","soft",(fx,fy,.9562),(.70710678,-.70710678,0,0),span=.010)


def coat(root):
    install(root,"spin",SPIN,prefix="spin/",yaw=math.pi)
    w = root.find("worldbody")
    frame = w.find("body[@name='spin/base']")
    spindle = frame.find("body[@name='spin/spindle']")
    spindle.find("joint").attrib.update(damping=".00002",frictionloss=".002")
    seal = spindle.find("body")
    seal.remove(seal.find("joint"))
    seal.set("pos","0 0 -.005")
    chuck=w.find("body[@name='spin/chuck']")
    w.remove(chuck)
    chuck.remove(chuck.find("freejoint"))
    chuck.attrib.update(pos="0 0 0",quat="1 0 0 0")
    spindle.append(chuck)
    box(chuck,(0,0,.0275),(.006,.006,.005),DARK,name="vac_port",priority="2",
        friction=".60 .0005 .00002",condim="4",solref=".002 1",solimp=".9999 .99999 .00001")
    ET.SubElement(root.find("equality"),"weld",name="vac_seal",body1="spin/chuck",body2="sample",
                  active="false",solref=".002 1",solimp=".9999 .9999 .0001",torquescale=".008")
    ET.SubElement(root.find("actuator"),"velocity",name="rpm",joint="spin/spindle_angle",
                  kv=".008",forcerange="-.16 .16")
    # Clearance for the removable lid uses the 24-segment flange from 012.
    lid=w.find("body[@name='spin/lid']")
    for g in lid.findall("geom"):
        if "Lid_lip" in g.get("name",""):
            lid.remove(g)
    for i in range(24):
        a=i*math.tau/24
        box(lid,(.09425*math.cos(a),.09425*math.sin(a),-.003),
            (.0015,.0248,.006),SILVER,euler=numbers([0,0,a]),group="3")
    box(frame,(.134,-.162,.050),(.132,.063,.04),DARK)
    button(root,frame,"vac_key","VAC / VENT",(.103,-.156,.070),BLUE)
    button(root,frame,"run_key","SPIN",(.167,-.156,.070),GREEN)
    x,y=.251,-.03
    cyl(frame,"pr_rest",(x,y,.04),.026,.02,DARK)
    for i in range(12):
        a=i*math.tau/12
        box(frame,(x+.013*math.cos(a),y+.013*math.sin(a),.094),
            (.005,.0074,.088),BLUE,euler=numbers([0,0,a]))
    pr = ET.SubElement(w,"body",name="resist",pos=numbers(point(SPIN,x,y,.050)),quat="0 0 0 1")
    ET.SubElement(pr,"freejoint",name="resist")
    cyl(pr,"tip",(0,0,.028),.001,.056,SILVER,mass=".004")
    cyl(pr,"cartridge",(0,0,.104),.010,.096,".98 .46 .05 1",mass=".047")
    legend(root,pr,"pr_legend","PR 25 µL",(0,-.0101,.115),.020,euler="1.5707963 0 0")
    plunger=ET.SubElement(pr,"body",name="plunger",pos="0 0 .167",gravcomp="1")
    ET.SubElement(plunger,"joint",name="stroke",type="slide",axis="0 0 -1",range="0 .0025",
                  stiffness="380",damping="1.8",frictionloss=".13",solreflimit=".002 1")
    cyl(plunger,"pr_stem",(0,0,-.01),.002,.021,SILVER,mass=".001")
    cyl(plunger,"pr_plunger",(0,0,0),.009,.006,ENAMEL,mass=".007")


def stations(root,wafer):
    w=root.find("worldbody")
    bench(w,2.01,-3.983,1.55,.90,.90)
    bench(w,-1.94,-3.97,1.58,.94,PLATES[2])
    install(root,"plates",PLATES,prefix="plate/",yaw=math.pi,omit=("chip","tool"))
    for i in range(4):
        key="plate/base__Ceramic_top" + (f"_{i+1}" if i else "")
        ceramic=w.find(".//geom[@name='"+key+"']")
        x,y,z=np.fromstring(ceramic.get("pos"),sep=" ")
        p=point(PLATES,x,y,z+.010)
        # Thermally coupled aluminium insert with an edge overhang for the jaws.
        cyl(w,f"bake{i}",p,.038 if wafer else .003,.004,SILVER)
    if wafer:
        install(root,"xetch",ETCHER,prefix="x/",yaw=math.pi,omit=("substrate",))
        cyl(w,"etch_seat",point(ETCHER,0,-.044,1.1025),.036,.003,SILVER)
        install(root,"wafer",TRANSFER,prefix="transfer/",yaw=math.pi,
                omit=("wafer_1","wafer_2","wafer_3","wand","tweezer"))
        frame=w.find("body[@name='x/base']")
        box(frame,(.28,-.241,1.083),(.077,.064,.024),DARK)
        button(root,frame,"etch_key","ETCH",(.28,-.236,1.095),GREEN)
        legend(root,frame,"pump_legend","PUMP / VENT",(.28,-.201,1.0955),.06)
    else:
        install(root,"mla",MLA,prefix="mla/",yaw=math.pi,omit=("chip","tool"),
                drives=("sash_drive","stage_x_drive","stage_y_drive"))
        frame=w.find("body[@name='mla/base']")
        box(frame,(.479,-.706,.91),(.085,.073,.05),DARK)
        button(root,frame,"write_key","EXPOSE",(.479,-.705,.935),GREEN)
        legend(root,frame,"sash_legend","WINDOW",(.57,-.655,.815),.058,euler="1.5708 0 0")
        legend(root,frame,"vac_legend","VAC / VENT",(.416,-.443,.8855),.06)
        coat(root)
    carrier(root,wafer)
