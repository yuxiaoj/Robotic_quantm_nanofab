"""Acquisition cart, service electronics and storage for the two EM rooms."""
from math import pi

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter

from furnished_lab import aisle
from furnished_lab.workstations import add_body
from furnished_lab.workstations.console import console, _views
from mobile_lab.process_demo import shot
from rooms import fabrication_props, fabrication_stock
from rooms.artwork import face
from rooms.props import FRONT, screw
from rooms.scene import Room

DESK = ((1.938,-.824,.900), -pi/2+.015)


def reference(tem):
    """Illustrative saved images. These do not read or grade the specimen."""
    rng = np.random.default_rng(871)
    h, w = 790, 1260
    y,x = np.mgrid[:h,:w].astype(float)
    if tem:
        # Two crystal orientations and a small strain field across the boundary.
        a = np.where(x<.78*y+280+9*np.sin(.024*y),.137,-.21)
        u = x*np.cos(a)-y*np.sin(a)+1.9*np.sin(.012*y)
        v = x*np.sin(a)+y*np.cos(a)
        fields = u, (u+1.732*v)/2, (u-1.732*v)/2
        value = 93 + sum(44*np.cos(f*2*pi/31.2) for f in fields)
    else:
        # Shaded aggregate particles on a textured background.
        value = 43+gaussian_filter(rng.normal(0,67,(h,w)),2)
        for i in range(470):
            size = int(rng.uniform(12,67))
            xx,yy = rng.integers((0,0),(w,h))
            area = np.s_[max(0,yy-size):yy+size, max(0,xx-size):xx+size]
            u,v = (x[area]-xx)/size, (y[area]-yy)/size
            surface = 1-u*u-v*v
            mask = surface>=0
            gain = rng.uniform(.72,1.)
            shade = 172-72*np.sqrt(surface[mask])-63*u[mask]-52*v[mask]
            value[area][mask] = gain*shade
    value = gaussian_filter(value,.65) + rng.normal(0,14.2,(h,w))
    return Image.fromarray(np.clip(value,0,255).astype("uint8"))


def display(software):
    """Acquisition desktop with an explicitly offline reference file."""
    tem = software == "tem"
    file = "Boundary.tif" if tem else "Particles.tif"
    img = Image.new("RGB", (1920,1080), "#252c33")
    draw = ImageDraw.Draw(img)
    def line(x,y,s,size=24,fill="#f0f5f7"):
        draw.text((x,y),s,font=face(size),fill=fill,anchor="lm")
    draw.rectangle((0,0,1920,66),"#111a22")
    line(34,32,("TEAM 0.5" if tem else "Helios 5 UX")+"      /      Image viewer",28)
    line(36,101,"File        Edit        View        Process        Window        Help")
    draw.rectangle((14,149,1411,988),"#12161b")
    scan = reference(tem)
    img.paste(scan, (84,174))
    draw.rectangle((101,880,352,942),"#252c33")
    line(131,902,"1 nm" if tem else "500 nm")
    draw.line([(130,929),(319,929)],"#fff",width=6)
    draw.rectangle((1431,149,1905,988),"#39434b")
    draw.rectangle((1433,154,1898,230),"#205a71")
    line(1461,192,file,28)
    rows = [("Channel", "STEM" if tem else "SE"), ("Width","1260 px"),
            ("Height","790 px"),("Format","8-bit"),("View","100%")]
    for i,(key,val) in enumerate(rows):
        y = 283+i*48
        line(1462,y,key,22,"#b9c8d1")
        line(1718,y,val,22)
    line(1461,588,"Histogram")
    draw.rectangle((1462,632,1874,863),"#222a32")
    counts = np.array(scan.histogram(),float)
    scale = 213/counts[1:-1].max()
    for i,n in enumerate(counts):
        x = 1475+i*1.50
        draw.line((x,852,x,max(640,852-scale*n)),"#7bcbd4",2)
    line(1469,889,"0")
    line(1810,889,"255")
    line(24,1034,"Offline    /    Simulated reference image")
    line(1710,1034,"Read only")
    return img


def service_rack(root, tem):
    """Closed, floor-fixed 19 inch electronics bay with separate faceplates."""
    r = Room("column services")
    b = r.body("em/services",(-1.966,.908,0))
    r.material("enamel","dadcd9",.14,.40,"paint")
    r.material("slate","415366",.29,.35,"powder")
    b.box((0,0,.945),(.598,.70,1.79),"charcoal",.009)
    for x in (-.242,.242):
        for y in (-.270,.270):
            b.cyl((x,y,.025),.038,.050,"rubber",.004)
    b.box((0,0,1.845),(.601,.700,.015),"enamel",.003)
    for s in (-1,1):
        b.box((s*.297,0,.945),(.013,.68,1.74),"enamel",.003)
        b.box((s*.269,-.352,.943),(.038,.026,1.75),"steel",.003)
        for z in (.35,1.58):
            for i in range(18):
                b.box((s*.3038,0,z+.007*i),(.001,.44,.0032),"black",.00045,collide=False)
    units = [(6,"Low voltage"),(6,"Lens supply"),(4,"Beam control"),(5,"Deflectors"),
             (3,"Vibration control"),(3,"Ion pump"),(3,"Vacuum"),(5,"Detector interface"),
             (3,"TEAM 0.5" if tem else "HELIOS")]
    base = .096
    for i,(height,label) in enumerate(units):
        h = height*.04445
        z = base+h/2
        base += h
        panel = "slate" if i in (3,7,8) else "enamel" if i%2==0 else "aluminum"
        b.box((0,-.3538,z),(.481,.008,h-.003),panel,.001)
        for s in (-1,1):
            for dz in (-1,1):
                screw(b,(s*.232,-.3583,z+dz*(h/2-.012)),.0031,-1)
            b.box((s*.212,-.377,z),(.010,.037,h*.66),"anodized",.003)
        b.text(label.upper(),(-.120,-.3584,z+h/2-.026),.012,
               "white" if panel=="slate" else "black",FRONT,font="bold")
        for x in (-.17,-.136,-.102):
            b.cyl((x,-.359,z-.012),.004,.003,"black",.0004,FRONT,False)
            b.cyl((x,-.361,z-.012),.0024,.001,"ledgreen" if x==-.17 else "charcoal",
                  .00045,FRONT,False)
        if i in (4,5,6):
            b.box((.040,-.360,z),(.162,.006,.051),"black",.003)
            b.text(("ACTIVE","REMOTE","STANDBY")[i-4],(.040,-.3632,z),.014,"ledblue",FRONT,font="mono")
            b.cyl((.164,-.371,z),.015,.024,"steel",.002,FRONT)
        else:
            b.box((.070,-.358,z),(.229,.001,h*.65),"black",collide=False)
            for x in np.linspace(-.038,.176,34):
                b.box((x,-.36,z),(.003,.0042,h*.67),panel,.001,collide=False)
    add_body(root,b,r.materials)


def enclosure_trim(root):
    """Panel construction on the acoustic enclosure's service side."""
    r = Room("enclosure")
    b = r.body("em/acoustic_panels",(1.435,-.300,0))
    r.material("graphite_enamel","41474d",.19,.377,"powder")
    r.material("powder_grey","c1c6c5",.14,.41,"paint")
    for x in (-.4525,.4525):
        for z,h,finish in ((.516,.955,"powder_grey"),(1.827,1.651,"graphite_enamel")):
            b.box((x,-.007,z),(.898,.014,h),finish,.003)
            for dx in (-.407,.407):
                for dz in (-h*.455,0,h*.455):
                    screw(b,(x+dx,-.0146,z+dz),.0057,-1)
        # Filtered return-air slots sit beneath the removable outer screens.
        b.box((x,-.017,.350),(.724,.009,.383),"aluminum",.0024)
        b.box((x,-.022,.350),(.693,.002,.356),"charcoal",collide=False)
        b.box((x,-.029,.350),(.705,.018,.36),None)
        for z in np.linspace(.184,.518,37):
            b.box((x,-.029,z),(.692,.014,.0021),"powder_grey",.00076,
                  rot=(.50,0,0),collide=False)
        for s in (-1,1):
            b.box((x+.349*s,-.029,.350),(.007,.017,.36),"powder_grey",.0014,collide=False)
    b.box((-.4525,-.017,1.82),(.591,.006,.180),"slate_plate",.0025)
    r.material("slate_plate","253947",.37,.30,"powder")
    b.text("TEAM 0.5",(-.4525,-.02015,1.844),.083,"silver",FRONT,font="bold")
    b.text("TRANSMISSION ELECTRON MICROSCOPE",(-.4525,-.02015,1.771),
           .018,"label",FRONT)
    add_body(root,b,r.materials)


def prep_bench(root, tem):
    """Replace the top finish, retaining one continuous support collider."""
    r = Room("Preparation bench")
    fabrication_props.palette(r)
    r.material("esd_slate","556874",.012,.59,"rubber")
    table = root.find("worldbody/body[@name='prep/table']")
    geom = table.find("geom[@name='prep/worktop']")
    w,d,height = np.fromstring(geom.get("size"),sep=" ")*2
    geom.set("group","3")
    geom.set("friction",".58 .0003 .00005")
    b = r.body("em/pad",np.fromstring(table.get("pos"),sep=" "))
    b.box((0,0,.900-(height+.0027)/2),(w,d,height-.0027),"white",.0021,collide=False)
    b.box((0,0,.89865),(w,d,.0027),"esd_slate",.0012,collide=False)
    for y in (-d/2+.023, d/2-.023):
        b.cyl((-w/2+.023,y,.901),.006,.002,"chrome",.00065)
        b.cyl((-w/2+.023,y,.9021),.0022,.0003,"black",.00012,collide=False)
    if tem:
        fabrication_stock.tissues(r,(-2.312,-.430,.90005),.04)
        fabrication_props.marker(r,"em/marker",(-2.338,-.653,.90005),1.65)
        fabrication_props.tape_roll(r,"em/tape",(-2.188,-.472,.90005),amber=True)
    else:
        fabrication_stock.tissues(r,(-2.332,-.048,.90005),1.50)
        fabrication_props.marker(r,"em/marker",(-2.304,-1.125,.90005),.304)
        fabrication_props.tape_roll(r,"em/tape",(-2.172,-1.145,.90005),amber=True)
    for b in r.bodies.values():
        add_body(root,b,r.materials)


def decorate(root, task, seed):
    if task.startswith("sem"):
        from .umbilical import add
        add(root)
    aisle.decorate(root,task)
    console(root,"acquisition",*DESK,software=task[:3],cart=True)
    service_rack(root,task.startswith("tem"))
    if task.startswith("tem"):
        enclosure_trim(root)
    prep_bench(root,task.startswith("tem"))


def shots(task,seed):
    return _views(*DESK,True)


def panorama(task):
    return [.07,-1.96,1.53]


def composition(views,task,seed,pivot):
    title = "TEAM 0.5" if task.startswith("tem") else "Helios 5 UX"
    views["room"] = shot(title+" room",(-.56,-2.98,1.70),(.05,.26,1.21),19)
    views["plan"] = dict(shot(title+" room cutaway",(-7.22,-10.02,10.08),
                              (-.03,-.78,1.16),45),cut=["south","west","roof"])
    dx = 1.76 if pivot[0]<-1.12 else -1.12
    eye = pivot + [dx,-1.39,.43]
    eye[1] = max(-2.86,eye[1])
    views["robot"] = shot("Mobile YAM-7 Duo",eye,pivot,24)
