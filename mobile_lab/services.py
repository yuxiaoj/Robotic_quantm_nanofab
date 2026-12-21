"""Bench computer, operator display, articulated USB lead and overhead exhaust."""
from pathlib import Path
import tempfile
import xml.etree.ElementTree as ET
from PIL import Image, ImageDraw, ImageFont
import numpy as np

from .native import ROOT, numbers
from .base import box, DARK, SILVER
from .stations import cyl


def panel(root,wafer):
    asset=root.find("asset")
    path=Path(tempfile.gettempdir())/("mobile-xetch.png" if wafer else "mobile-mla.png")
    if not path.is_file():
        image=Image.new("RGB",(1280,720),"#172737")
        draw=ImageDraw.Draw(image)
        def text(pos,value,size):
            font=ImageFont.truetype(str(ROOT/"assets/fonts/DejaVuSans.ttf"),size)
            draw.text(pos,value,font=font,fill="#eff7ff")
        draw.rectangle((20,38,1260,100),"#126694")
        text((52,53),"XACTIX     XETCH  X3" if wafer else "Heidelberg Instruments     MLA150",26)
        draw.rectangle((30,125,580,659),"#263c52")
        draw.ellipse((88,172,522,606),fill="#395168",outline="#7eafc8",width=5)
        for x in range(5):
            for y in range(5):
                a,b=165+x*57,249+y*57
                draw.rectangle((a,b,a+51,b+51),fill="#50a9b9" if x==y==2 else "#326995")
        text((640,174),"Loaded job",31)
        text((640,268),"Silicon    ·    100 mm" if wafer else "Alignment grid    ·    10 mm",35)
        text((640,389),"Pulsed etch" if wafer else "Direct write",25)
        text((642,432),"1 cycle    30 s" if wafer else "1 field    10 s",34)
        text((640,605),"Local panel control",22)
        with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
            image.save(f,"PNG")
        Path(f.name).replace(path)
    ET.SubElement(asset,"texture",name="loaded_job",type="2d",file=str(path))
    ET.SubElement(asset,"material",name="loaded_job",texture="loaded_job",texuniform="false",emission=".22")


def services(root,wafer):
    world=root.find("worldbody")
    panel(root,wafer)
    pc=ET.SubElement(world,"body",name="display",pos="1.452 -4.315 .90",euler="0 0 3.14159265")
    box(pc,(0,0,.011),(.247,.173,.022),DARK)
    box(pc,(0,.019,.17),(.054,.041,.298),SILVER)
    box(pc,(0,-.022,.337),(.43,.034,.255),DARK)
    box(pc,(0,-.0396,.339),(.405,.228,.001),"1 1 1 1",material="loaded_job",
        euler="1.570796327 0 0",name="monitor_screen",collide=False)
    box(pc,(.188,-.040,.217),(.008,.001,.002),".17 .86 .9 1",collide=False)
    keyboard=ET.SubElement(world,"body",name="keyboard",pos="1.384 -4.016 .91")
    ET.SubElement(keyboard,"freejoint",name="keyboard")
    box(keyboard,(0,0,0),(.258,.096,.02),DARK,mass=".315",friction=".88 .003 .0001")
    for i in range(5):
        for j in range(15):
            if i==4 and 3<=j<=9:
                continue
            box(keyboard,((7-j)*.0166,(i-2)*.017,.012),(.0153,.0154,.004),
                ".239 .262 .273 1",mass="0",collide=False)
    box(keyboard,(.016,.034,.012),(.113,.0154,.004),".239 .262 .273 1",mass="0",collide=False)
    # A slack, multi-link lead. Six universal pivots and a connected plug
    # retain compliance without collisions between adjacent jackets.
    pts=np.array([[1.358,-4.230,.91],[1.304,-4.209,.91],[1.273,-4.175,.91],
                  [1.281,-4.138,.91],[1.304,-4.117,.91],[1.333,-4.097,.91],[1.344,-4.064,.91]])
    prev=world
    for i,(a,b) in enumerate(zip(pts,pts[1:])):
        link=ET.SubElement(prev,"body",name=f"usb{i}",pos=numbers(a if i==0 else a-pts[i-1]))
        for axis in ("0 0 1","1 0 0"):
            ET.SubElement(link,"joint",axis=axis,damping=".00015",stiffness=".0011",armature=".000001")
        ET.SubElement(link,"geom",type="capsule",fromto=numbers((0,0,0,*(b-a))),size=".0021",
                      rgba=".06 .078 .09 1",mass=".0018",friction=".45 .0001 .00001")
        prev=link
    ET.SubElement(root.find("contact"),"exclude",body1="usb0",body2="display")
    ET.SubElement(root.find("contact"),"exclude",body1="usb5",body2="keyboard")
    ET.SubElement(root.find("equality"),"connect",name="usb_socket",body1="usb5",body2="keyboard",
                  anchor=numbers(pts[-1]-pts[-2]))
    for i,x in enumerate((-.772,.772)):
        cyl(world,f"spigot{i}",(x,.247,2.43),.1029,1.158,SILVER)
        for j,z in enumerate((2.59,2.978)):
            cyl(world,f"band{i}_{j}",(x,.247,z),.107,.020,DARK,contype="0",conaffinity="0")
    for i,x in enumerate((-2.5,2.3)):
        box(world,(x,-4.76,1.42),(.1,.036,.098),SILVER)
        for k in (-1,1):
            box(world,(x+.024*k,-4.735,1.42),(.028,.016,.053),DARK,collide=False)
        cyl(world,f"conduit{i}",(x,-4.763,2.2),.012,1.48,SILVER)
