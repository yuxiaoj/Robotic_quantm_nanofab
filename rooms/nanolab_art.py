"""Cleanroom equipment plates and screen backgrounds. All artwork is local."""
from math import cos, pi, sin


FIELDS = {
    "etcher_2": ("Chamber", "Pressure", "Load cover", "Viewport"),
    "mla": ("Stage X", "Stage Y", "Vacuum", "Window", "Interlock"),
    "multi_hotplate": tuple(f"Plate {i}" for i in range(1,5)),
    "sink_1": ("Hotplate", "Setpoint", "DI water", "Nitrogen"),
    "sink_2": ("Hotplate", "Setpoint", "DI water", "Nitrogen"),
}
TITLES = {"mla": "Heidelberg Instruments  ·  MLA150", "etcher_2": "XACTIX  XETCH  X3",
          "multi_hotplate": "Bake station", "sink_1": "WAFAB  ·  MSINK 1",
          "sink_2": "WAFAB  ·  MSINK 18"}


def paper(size, fill):
    from PIL import Image, ImageDraw
    from .artwork import face
    image = Image.new("RGB",size,fill)
    draw = ImageDraw.Draw(image)
    def text(x,y,line,height,color="#14212c",bold=False,anchor="lm"):
        draw.text((x,y),line,font=face(height, "bold" if bold else "sans"),fill=color,anchor=anchor)
    return image,draw,text


def screen(kind):
    old = kind=="etcher_2"
    width = 1440 if old else 1920
    out,d,t = paper((width,1080),"#bfd0d9" if old else "#21384b")
    title = TITLES[kind]
    edge,face,ink = ("#29639e","#c1d4e8","#1b274b") if old else ("#5e7284","#354757","#dde5eb")
    d.rectangle((0,0,width,69),fill=edge)
    t(22,36,title,32,"white",True)
    t(width-26,34,"−    □    ×",30,"white",anchor="rm")
    t(27,113,"File       View       System       Maintenance       Help",24,ink)
    d.rectangle((20,165,width*.53,922),fill=face,outline=edge,width=2)
    d.rectangle((width*.55,165,width-23,922),fill=face,outline=edge,width=2)
    if old:
        for i,label in enumerate(("Run Process","Load / Unload Sample","Maintenance Menu")):
            y = 267 + 193*i
            d.rectangle((70,y,703,y+140),fill="#92a5b4",outline=edge,width=3)
            d.rectangle((70,y,698,y+135),fill="#cad7e0",outline="#f2f3ff",width=3)
            t(386,y+65,label,32,ink,True,"mm")
    else:
        d.rectangle((45,198,986,268),fill=edge)
        t(73,235,"Stage map" if kind=="mla" else "Thermal monitor",28,ink)
        d.rectangle((46,281,985,899),fill="#172330")
        for x in range(56,982,40):
            d.line((x,282,x,899),fill="#34475c")
        for y in range(314,899,40):
            d.line((46,y,983,y),fill="#34475c")
        if kind=="mla":
            for r in (246,219,185,157):
                d.ellipse((516-r,594-r,516+r,594+r),outline="#86a3b6",width=2)
            for y in range(7):
                for x in range(7):
                    u,v = 348+x*48,426+y*48
                    if (y-3)**2+(x-3)**2<14:
                        d.rectangle((u,v,u+46,v+46),outline="#99cb72",width=2)
            d.line((494,594,538,594),fill="#edb34b",width=3)
            d.line((516,572,516,616),fill="#edb34b",width=3)
            t(65,872,"Grid  ·  10 mm",21,ink)
        else:
            items = [(515,563)] if kind!="multi_hotplate" else [(345,450),(671,450),(345,732),(671,732)]
            for i,(x,y) in enumerate(items,1):
                d.rounded_rectangle((x-123,y-115,x+123,y+115),radius=13,fill="#8091a0")
                d.rounded_rectangle((x-113,y-109,x+113,y+48),radius=5,fill="#c9d3dc")
                d.rectangle((x-113,y+57,x+113,y+105),fill=edge)
                d.ellipse((x+63,y+66,x+94,y+97),fill=ink)
                t(x,y-16,str(i),54,face,True,"mm")
    t(width*.582,227,"System status",32,ink,True)
    for i,label in enumerate(FIELDS[kind]):
        y = 322 + 117*i
        t(width*.578,y,label,26,ink)
        d.rectangle((width*.744,y-40,width*.964,y+40),fill="#172c3d",outline=edge,width=2)
    d.rectangle((21,954,width-24,1011),fill=face,outline=edge,width=2)
    t(42,978,title,21,ink)
    t(width-49,978,"Local        •        Connected",22,ink,anchor="rm")
    d.rectangle((0,1028,width,1080),fill="#2864a3" if old else "#0f1928")
    d.rectangle((10,1031,128,1076),fill="#4f9148" if old else "#346487")
    t(68,1053,"Start",24,"white",True,"mm")
    t(159,1054,"System Monitor",20,"white")
    return out


def instruction_strip():
    """Oblique drawings of the chuck, guide and wafer on the MLA bridge."""
    out,d,t = paper((2048,448),"#222324")
    titles = ("Fit the wafer guide", "Align wafer flat", "Activate chuck vacuum", "Remove alignment aid")
    for i,title in enumerate(titles):
        ox = 512*i
        t(ox+21,45,str(i+1)+".",30,"#f48852",True)
        t(ox+59,46,title,24,"#ece9da",True)
        if i:
            d.line((ox,19,ox,423),fill="#eee9da",width=3)
        def project(x,y,h=0):
            return ox+224+139*x+67*y,270-36*x+64*y-h
        vertices = [(-1,-1),(1,-1),(1,1),(-1,1)]
        for height,paint in ((-12,"#9fa6a4"),(0,"#eeebd9"),(3,"#788386")):
            d.polygon([project(x,y,height) for x,y in vertices],paint,outline="#fbf5d8")
        for j in range(3):
            rad = .72-j*.2
            ring = [project(rad*cos(a*pi/48),rad*sin(a*pi/48),6) for a in range(97)]
            d.line(ring,fill="#d7d4bc",width=3)
        if i:
            points = [project(.65*cos(a*pi/48),max(-.60,.65*sin(a*pi/48)),12)
                      for a in range(97)]
            d.polygon(points,fill="#c9633c" if i==1 else "#414d54",outline="#ebb861",width=4)
        shift = 42 if i==3 else 0
        d.line([project(-.72,y,7+shift) for y in (-.6,.4)],fill="#fdc254",width=12)
        d.line([project(x,-.64,7+shift) for x in (-.72,.23)],fill="#fdc254",width=12)
        d.ellipse((ox+365,325,ox+452,364),fill="#fb7259" if i>1 else "#475460",outline="#e7d3b4",width=3)
        t(ox+407,385,"VACUUM",15,"#ecebdd",True,"mm")
    return out


def laser():
    out,d,t = paper((640,240),"#ffe683")
    d.rectangle((7,7,632,232),outline="#151314",width=7)
    d.polygon([(121,25),(219,204),(24,204)],fill="#1c1512")
    d.polygon([(121,55),(196,190),(46,190)],fill="#ffef7b")
    for i in range(32):
        a = pi*i/16
        v = (18 if i%2 else 40) if i else 48
        d.line((121,141,121+cos(a)*v,141+sin(a)*v),fill="#1c1512",width=3)
    t(420,68,"CAUTION",58,bold=True,anchor="mm")
    t(420,140,"LASER RADIATION",34,bold=True,anchor="mm")
    t(420,180,"Avoid direct exposure",26,anchor="mm")
    return out


def clipboard():
    out,d,t = paper((900,1160),"#eeece7")
    t(448,120,"MSINK 18   ·   Waste collection log",35,bold=True,anchor="mm")
    t(91,196,"Date opened",24)
    t(482,196,"Container ID",24)
    d.line((90,229,810,229),fill="#393639",width=3)
    cols = [67,215,515,661,842]
    for j,title in enumerate(("Date","Material","mL","Initials")):
        t((cols[j]+cols[j+1])/2,291,title,25,bold=True,anchor="mm")
    for x in cols:
        d.line((x,263,x,991),fill="#565455",width=3)
    for y in range(263,993,52):
        d.line((67,y,842,y),fill="#565455",width=3)
    for row,v in enumerate((75,120,150,80)):
        t(588,343+row*52,str(v),26,"#304a77",anchor="mm")
        t(250,343+row*52,"Lift-off",25,"#3d455f")
    t(446,1045,"LIFTOFF WASTE IN THIS BOTTLE",29,bold=True,anchor="mm")
    return out


def instrument_card():
    out,d,t = paper((536,682),"#e9e7df")
    t(271,74,"xetch",57,bold=True,anchor="mm")
    for i,(color,start) in enumerate((("#b04c2a",85),("#d5963b",180),("#32507c",280))):
        d.arc((26,134,221,329),start,start+90,fill=color,width=38)
    t(123,231,"X3",39,bold=True,anchor="mm")
    for i,words in enumerate(("Eye protection","Vacuum system","Tool training")):
        t(263,163+64*i,words,23)
    for i,words in enumerate(("System               XETCH", "Chamber             XeF₂", "Operation            Local", "Unit                     X3")):
        d.line((39,362+65*i,497,362+65*i),fill="#928a74",width=3)
        t(58,392+65*i,words,25)
    return out


def baked(seed):
    """Ceramic with clustered scorch marks and faint vessel-foot rings."""
    import numpy as np
    from PIL import Image
    from .native_worktop import periodic_grain
    size = 1280
    rng = np.random.default_rng(seed)
    coord = np.linspace(-1,1,size)
    x, y = coord[:,None], coord[None,:]
    layers = [(i,i,v) for i,v in ((7,.43),(32,.77),(117,.73),(384,.54),(size,.26))]
    grain = sum(periodic_grain(rng,size,layers))
    radius = np.hypot(x+.06, y-.075)
    weight = np.minimum(1.,.83*np.exp(-(radius/.70)**4))
    if seed==44:
        weight *= 1-np.exp(-(radius/.394)**2)
    rings = np.zeros_like(grain)
    for j in range(9):
        dx,dy = rng.uniform(-.17,.17,2)
        delta = np.hypot(x-dx,y-dy)-rng.uniform(.33,.67)
        rings += np.maximum(0.,1-abs(delta+.0014*grain)/rng.uniform(.001,.014))
    strength = grain*weight + .82*weight + rings*.38 - .55
    density = np.clip(.20*weight + .025*grain + .98*strength, 0., 1.)
    edge = np.minimum(1.,(1.-np.maximum(abs(x),abs(y)))*8.)
    color = np.array([239,232,217]) - (density*edge)[...,None]*[183,196,191]
    color += np.maximum(0.,grain-1.8)[...,None]*[18,18,16]
    return Image.fromarray(np.uint8(np.clip(color,0,255)))


def caution():
    out,d,t = paper((640,410),"#fffef6")
    d.rectangle((6,6,633,403),outline="#232224",width=5)
    d.rectangle((12,12,627,92),fill="#e27632")
    t(317,49,"⚠  WARNING",53,"#100e0d",True,"mm")
    d.rectangle((268,95,273,402),fill="#232224")
    d.ellipse((30,137,238,345),fill="#23496d")
    d.arc((69,166,201,298),178,357,fill="#fffdf3",width=17)
    d.line((78,214,81,286,99,311,159,311,189,285,194,214),fill="#fffdf3",width=8)
    d.line((73,225,197,225),fill="#fffdf3",width=16)
    d.line((107,266,111,289),fill="#fffdf3",width=6)
    for j,line in enumerate(("WEAR","EYE AND","FACE","PROTECTION")):
        t(444,153+58*j,line,36,bold=True,anchor="mm")
    return out


def collection():
    out,d,t = paper((600,438),"#e6e4da")
    d.rounded_rectangle((13,18,586,410),radius=20,outline="#2a4151",width=4)
    d.rectangle((24,27,576,119),fill="#263d60")
    d.ellipse((44,37,113,105),fill="#ebc864")
    t(146,72,"NANOLAB",36,"#f4f1e4",True)
    for i,line in enumerate(("MSINK 18", "Collection containers", "Waste log", "Container ID")):
        t(293,157+62*i,line,31 if i==0 else 25,bold=i==0,anchor="mm")
        d.line((83,185+62*i,511,185+62*i),fill="#746a59",width=3)
    return out


def stop():
    out,d,t = paper((610,481),"#f5f1dc")
    d.regular_polygon((302,176,157),8,rotation=22.5,fill="#912833")
    d.regular_polygon((302,176,147),8,rotation=22.5,outline="#f6f0de",width=4)
    d.rounded_rectangle((266,136,344,258),radius=18,fill="white")
    for i in range(4):
        d.rounded_rectangle((265+20*i,(89,74,84,107)[i],281+20*i,170),radius=8,fill="white")
    d.line((266,207,238,151),fill="white",width=19)
    t(305,373,"Check the waste label",31,bold=True,anchor="mm")
    t(305,423,"Record all additions on the log",24,anchor="mm")
    return out


def oven_tags():
    out,d,t = paper((1280,648),"#efeeda")
    t(89,89,"Effective immediately",56,bold=True)
    t(89,176,"Every cassette must have a label (ID tag) on",47)
    t(89,239,"the outside of the door.",47)
    t(139,318,"Use clips or tape.",39)
    t(139,376,"Write the position, your name and the date.",39)
    t(89,496,"The oven is generally used for a few hours.",46)
    t(139,564,"For longer use, contact process staff.",37)
    return out


def sts_warning():
    out,d,t = paper((592,788),"#ffe144")
    out.paste(stop().crop((118,4,491,343)).resize((309,281)),(142,51))
    t(296,424,"Caution!",54,bold=True,anchor="mm")
    for i,line in enumerate(("Keep the back of the wafer", "free of scribe marks.", "Scribing can cause loss of", "contact with the chuck.")):
        t(296,528+i*52,line,30,bold=True,anchor="mm")
    return out


def wafab():
    out,d,t = paper((928,466),"#eeedd9")
    d.rounded_rectangle((16,17,432,449),25,fill="#b9d4c6")
    for j in range(15):
        x,y = 49+7*j,79+22*j
        for k in (0,135):
            d.line((x+k,y,x+k+89,y),fill="#24777a",width=17)
    t(455,117,"WAFAB",102,bold=True)
    t(457,205,"International",55,bold=True)
    d.line((458,245,886,245),width=4,fill="#15222b")
    t(455,301,"Wet process systems",38)
    t(456,369,"Fremont, California",31)
    return out


def storage_map():
    out,d,t = paper((960,728),"#f5f3e5")
    t(480,172,"Msink1 Chemical Storage",39,bold=True,anchor="mm")
    for i,color in enumerate(("#fdcc56","#ffcc57","#1484ab","#ebebd7","#89c8d0")):
        x = 26+182*i
        d.rectangle((x,230,x+169,507),fill=color,outline="#403c3a",width=3)
        for j in range(2):
            for k in range(3):
                u, v = x+44+80*j,281+87*k
                d.ellipse((u-33,v-33,u+33,v+33),fill="#f8f2d1",outline="#342c1c",width=3)
                t(u,v,str(j+1+k*2),21,bold=True,anchor="mm")
    return out


def wet_work():
    out,d,t = paper((688,945),"#86aea1")
    t(344,85,"WET BENCH",50,bold=True,anchor="mm")
    for i,lines in enumerate((("Work area","Check the airflow gauge.","Keep the vents clear."),
                             ("Containers","Check the collection label.","Enter additions on the log."),
                             ("After use","Rinse the workspace.","Return unused equipment."))):
        y = 157+i*237
        d.line((42,y,648,y),fill="#21372b",width=3)
        for j,line in enumerate(lines):
            t(53,y+48+61*j,line,34,bold=j==0)
    return out


DESIGNS = {"decal_mla_load":instruction_strip, "decal_mla_laser":laser,
           "decal_oven_tags":oven_tags, "decal_sts_warning":sts_warning,
           "decal_wafab":wafab, "decal_storage_map":storage_map, "decal_wet_work":wet_work,
           "decal_msink_log":clipboard, "decal_xetch_card":instrument_card,
           "decal_face_protection":caution, "decal_collection":collection,
           "decal_stop_hand":stop, "decal_plate_sear":lambda: baked(53),
           "decal_plate_ring":lambda: baked(44)}
