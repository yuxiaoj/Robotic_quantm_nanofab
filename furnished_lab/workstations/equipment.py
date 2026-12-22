"""Dimensions and moulded or folded surfaces of desktop hardware."""
from itertools import product
from math import pi

import numpy as np

from rooms.decals import decal
from rooms.props import FRONT, BACK, screw


def screen_label(monitor, software):
    """Adhesive station tag on the broad trim below the LCD."""
    title = dict(xetch="XETCH",mla="MLA150",optics="CCD",probe="Probe station",
                 tem="TEAM 0.5",sem="Helios")[software]
    monitor.box((-.220,-.02366,.156),(.046,.00032,.0088),"paper",.00014,collide=False)
    monitor.text(title,(-.220,-.02389,.156),.00435,"black",FRONT,font="bold")


def mouse_mat(r, name, pos, yaw):
    mat = r.body(name,pos,yaw,mass=.066,friction=.88)
    fabric = r.material("mousepad","25354b",rough=.69,style="cloth")
    mat.box((0,0,.0014),(.166,.162,.0028),"rubber",.00115)
    mat.box((0,0,.00254),(.163,.159,.00064),fabric,.00026,collide=False)
    # A loop of stitches around the fabric-covered rubber mat.
    vertices,faces = [],[]
    for side in (-1,1):
        for s in np.arange(-.075,.077,.0039):
            for x,y,dx,dy in ((side*.079,s,.00013,.0014), (s,side*.077,.0014,.00013)):
                faces.append(tuple(range(len(vertices),len(vertices)+4)))
                vertices.extend((x+a*dx,y+b*dy,.00289) for a,b in ((-1,-1),(1,-1),(1,1),(-1,1)))
    thread = r.material("mousepad_stitch","587493",rough=.81,style="cloth")
    mat.mesh(vertices,faces,thread)


def mini_pc(r, name, pos, yaw):
    """USB-C docking monitor supplies power and takes video over one lead."""
    pc = r.body(name, pos, yaw, mass=1.08, friction=.84)
    pc.box((0,0,.027),(.156,.176,.054),None)
    pc.box((0,.002,.027),(.154,.17,.046),"anodized",.002,collide=False)
    pc.box((0,0,.0516),(.155,.174,.0048),"charcoal",.0011,collide=False)
    pc.box((0,-.084,.028),(.156,.008,.049),"plastic",.0019,collide=False)
    for x,y in product((-.061,.061),(-.063,.063)):
        pc.cyl((x,y,.0021),.0096,.0042,"rubber",.001,collide=False)
    for y in np.arange(-.062,.065,.0064):
        pc.box((.0771,y,.03),(.001,.003,.024),"black",.0005,collide=False)
    for x in np.arange(-.06,.063,.0042):
        pc.box((x,.054,.05406),(.0019,.041,.00022),"black",.00010,collide=False)
    pc.box((0,-.0881,.043),(.132,.0006,.006),"rubber",.0003,collide=False)
    for x in np.arange(-.064,.065,.0024):
        pc.box((x,-.0885,.043),(.00057,.00051,.006),"charcoal",.0002,collide=False)
    for x in (-.055,-.028):
        pc.box((x,-.0881,.022),(.0142,.00061,.0072),"silver",.00028,collide=False)
        pc.box((x,-.08847,.022),(.0127,.00024,.0057),"black",.0001,collide=False)
        pc.box((x,-.08862,.0234),(.0112,.00025,.0016),"blue",.0001,collide=False)
        pc.text("USB",(x,-.08835,.030),.0024,"label",FRONT,font="bold")
    # Receiver for the wireless mouse.
    pc.box((-.028,-.093,.022),(.014,.009,.0064),"rubber",.0012,collide=False)
    pc.box((-.028,-.0977,.022),(.004,.00028,.0039),"yellow",.00011,collide=False)
    pc.cyl((-.003,-.08825,.021),.0026,.0011,"steel",.0002,FRONT,False)
    pc.cyl((-.003,-.08886,.021),.0018,.00032,"black",rot=FRONT,collide=False)
    pc.cyl((.054,-.08827,.023),.008,.0014,"black",.0003,FRONT,False)
    pc.cyl((.054,-.08906,.023),.0067,.0017,"steel",.00047,FRONT,False)
    pc.cyl((.041,-.0884,.024),.00084,.00067,"ledblue",rot=FRONT,collide=False)
    pc.text("◯",(.054,-.08995,.023),.0041,"black",FRONT,font="bold")
    pc.box((.054,-.08995,.0252),(.00058,.0001,.0031),"black",collide=False)
    decal(r,pc,"core_badge",lambda u,v: (-.057+.016*u,-.063+.017*v,.05412))
    pc.text("Micro",(.045,-.053,.0541),.004,"silver",font="bold")
    for x in (-.068,.068):
        screw(pc,(x,.08735,.019))
    for x,w,h,title in ((.042,.010,.004,"PD • USB-C"),(.003,.016,.006,"HDMI"),
                         (-.041,.016,.013,"LAN")):
        pc.box((x,.0875,.026),(w,.0012,h),"silver",.00055,collide=False)
        pc.box((x,.0882,.026),(w-.0016,.00054,h-.0011),"black",.00024,collide=False)
        pc.text(title,(x,.08715,.0402),.00255,"label",BACK)
    pc.box((-.0775,-.040,.022),(.0014,.0141,.0072),"steel",.00057,collide=False)
    pc.box((-.07827,-.040,.022),(.00034,.0129,.0057),"black",.00015,collide=False)
    pc.text("USB",(-.07715,-.040,.031),.0027,"label",(pi/2,0,-pi/2))
    return pc


def receptacle(body, pos, direction):
    """Ground-down NEMA receptacle, facing either side of a vertical panel."""
    x,y,z = pos
    body.box((x,y,z),(.031,.005,.031),"ivory",.002,collide=False)
    for side in (-1,1):
        height = .0075 if side == direction else .0061
        body.box((x+side*.00635,y+direction*.0025,z+.005),
                 (.00165,.00038,height),"black",.00016,collide=False)
    body.cyl((x,y+direction*.0025,z-.007),.00251,.00054,"black",rot=FRONT,collide=False)


def backup_power(r, name, pos, yaw):
    b = r.body(name,pos,yaw,mass=9.76,friction=.79)
    b.box((0,0,.112),(.148,.355,.224),None)
    b.box((0,.003,.115),(.145,.346,.216),"anodized",.002,collide=False)
    b.box((0,-.168,.115),(.148,.018,.218),"charcoal",.004,collide=False)
    for s in (-1,1):
        b.box((s*.051,0,.004),(.025,.26,.008),"rubber",.001,collide=False)
        for y in np.arange(-.110,.137,.009):
            b.box((s*.0726,y,.166),(.00079,.0039,.055),"black",.00035,collide=False)
        for z in (.032,.203):
            screw(b,(s*.061,.17635,z))
    for z in np.arange(.036,.106,.004):
        b.box((0,-.1771,z),(.110,.0007,.0023),"black",.00034,collide=False)
    b.box((0,-.1772,.161),(.097,.0017,.078),"plastic",.0008,collide=False)
    lcd = r.material("ups_display","122537",rough=.158,emission=.26)
    b.box((0,-.1782,.178),(.081,.0008,.031),lcd,.00036,collide=False)
    b.text("AC     120 V",(0,-.17868,.183),.0073,"label",FRONT,font="mono")
    for i in range(5):
        b.box((-.032+i*.005,-.17869,.169),(.0039,.00009,.0043),"ledblue",collide=False)
    for x,mark in ((-.032,"TEST"),(0,"ON"),(.032,"OFF")):
        b.cyl((x,-.1783,.142),.0058,.0029,"rubber",.0008,FRONT,False)
        b.text(mark,(x,-.1781,.129),.0034,"label",FRONT)
    b.text("UPS   750 VA",(0,-.1772,.022),.0067,"silver",FRONT,font="bold")
    for x in (-.026,.026):
        for z in (.068,.108,.148):
            receptacle(b,(x,.178,z),1)
    b.text("BATTERY  +  SURGE",(0,.17618,.184),.0048,"label",BACK)
    return b


def ground_outlet(r, name, pos, yaw):
    b = r.body(name,pos,yaw)
    b.box((0,0,0),(.106,.057,.120),"steel",.002)
    b.box((0,-.0291,0),(.110,.002,.122),"silver",.00091,collide=False)
    for x in (-.023,.023):
        for z in (-.020,.020):
            receptacle(b,(x,-.0318,z),-1)
        screw(b,(x,-.03025,0),direction=-1)
    b.cyl((0,.011,.960),.010,1.80,"silver")
    for z in (.071,.78,1.34):
        b.cyl((0,.011,z),.015,.023,"steel",.00086,collide=False)
    return b


def connector(r, name, pos, rot, kind):
    """Moulding on a cord terminal. Local +Y points out of the receptacle."""
    w,h,length,mass = PLUGS[kind]
    b = r.body(name,pos,rot,mass=mass,friction=.57)
    tail = length*.36
    if kind != "boot":
        b.box((0,-.5*(tail+length),0),(w,length-tail,h),"plastic",.0014)
        if kind in ("USB","USB-C"):
            for side in (-1,1):
                for j in range(5):
                    b.box((side*w*.496,-tail-.0017*(j+2),0),
                          (.00058,.00063,h*.69),"charcoal",.00024,collide=False)
            b.text(kind,(0,-length*.72,h/2+.00004),min(.00255,.91*w/len(kind)),
                   "label",font="bold")
            usb = kind == "USB"
            sw, sh, depth = (.012,.0045,.0117) if usb else (.0082,.0024,.0064)
            b.box((0,-length-depth*.5,0),(sw,depth,sh),"silver",.00038,collide=False)
            b.box((0,-length-depth,0),(sw*.91,.00028,sh*.81),"black",collide=False)
        elif kind == "AC":
            for x in (-.00635,.00635):
                b.box((x,-length-.007,.005),(.00145,.014,.0062),"brass",collide=False)
            b.cyl((0,-length-.008,-.007),.0023,.016,"silver",rot=FRONT,collide=False)
        else:
            b.box((0,-length-.006,0),(.019,.012,.011),"rubber",.001,collide=False)
    else:
        tail = length
    b.cyl((0,-tail/2,0), h*.385,tail,"rubber",.0005,FRONT)
    for j in range(6):
        b.cyl((0,-(j+.5)*tail/6,0),h*(.413+j*.011),tail*.089,
              "plastic",.00026,FRONT,False,n=20)
    return b


PLUGS = {
    "boot": (.007,.007,.012,.0016),
    "USB": (.016,.0087,.035,.0063),
    "USB-C": (.0124,.0079,.029,.0049),
    "IEC": (.022,.015,.047,.018),
    "AC": (.030,.028,.047,.026),
}
