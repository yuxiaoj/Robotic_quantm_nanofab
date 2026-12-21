"""Artwork for the operator readouts, identification plates and cleanroom stock."""
from math import tau, cos, sin

from PIL import Image, ImageDraw

from .artwork import aging, code39, design, face
from .screens import taskbar


@design
def rf_warning():
    plate = Image.new("RGB", (768,242), "#fee53e")
    draw = ImageDraw.Draw(plate)
    draw.rounded_rectangle((8,8,759,233),9,outline="#26261c",width=4)
    draw.polygon(((139,30),(30,208),(248,208)), fill="#272525")
    draw.polygon(((139,53),(51,196),(227,196)), fill="#ffe744")
    draw.polygon(((149,81),(109,153),(135,142),(124,188),
                  (163,118),(138,129)),fill="#272525")
    draw.text((265,32),"DANGER",fill="#1b1917",font=face(74,"bold"))
    draw.text((267,130),"HIGH VOLTAGE",fill="#181615",font=face(53,"bold"))
    return aging(plate,81,.26)


@design
def cs_data():
    plate = Image.new("RGB",(1024,540),"#ece9dd")
    d = ImageDraw.Draw(plate)
    d.rectangle((11,11,1012,529),outline="#3d3a38",width=3)
    d.text((31,25),"MARCH  INSTRUMENTS,  INC.",font=face(46,"bold"),fill="#181817")
    d.text((33,89),"PLASMA PROCESSING EQUIPMENT",font=face(30),fill="#2e2f31")
    for i, (item,value) in enumerate([
            ("MODEL     CS-1701", "SERIAL   01714"),
            ("FREQ.   13.56 MHz", "POWER      600 W"),
            ("INPUT   208 V   ~", "50 / 60 Hz")]):
        y = 153+i*65
        d.line((31,y,986,y),fill="#383535",width=3)
        for x,field in ((31,item),(556,value)):
            d.text((x+3,y+11),field,font=face(38,"mono"),fill="#2e2e32")
    code39(d,"01714",(40,368,501,489))
    d.text((546,421),"MADE  IN  U.S.A.",font=face(34,"bold"),fill="#39383b")
    return aging(plate,17,.28)


@design
def clean_tag():
    tag = Image.new("RGB",(948,421),"#f5f1df")
    d = ImageDraw.Draw(tag)
    d.rectangle((16,14,931,406),outline="#24553a",width=5)
    d.rectangle((22,20,925,115),fill="#2b694a")
    d.text((475,65),"CALIBRATION RECORD",font=face(51,"bold"),fill="#fffdee",anchor="mm")
    d.line((25,236,917,236),fill="#407250",width=4)
    d.line((513,117,513,396),fill="#407250",width=3)
    for x,y,s in [(40,127,"DATE"),(531,128,"TECH."),(40,251,"DUE"),(531,251,"CAL. LAB")]:
        d.text((x,y),s,fill="#306844",font=face(28,"bold"))
    d.text((632,321),"METROLOGY",font=face(29,"bold"),fill="#303238")
    return aging(tag,23,.24)


@design
def resist_stock():
    im = Image.new("RGB",(1340,672),"#f7f4e8")
    d = ImageDraw.Draw(im)
    d.rectangle((0,23,1339,167),fill="#243a5e")
    d.text((400,49),"AZ®  1512 HS",font=face(72,"bold"),fill="white")
    d.text((407,190),"POSITIVE PHOTORESIST",font=face(36,"bold"),fill="#192951")
    d.line((400,251,950,251),fill="#233969",width=6)
    for i,word in enumerate(("Batch       8F-124","Keep away from light.","100 mL      PGMEA")):
        d.text((406,278+i*51),word,font=face(33),fill="#303031")
    code39(d,"8F-124",(415,475,777,599))
    for y in (275,476):
        for width,color in ((94,"#c7222b"),(76,"#fff")):
            d.polygon([(278,y-width),(278+width,y),(278,y+width),(278-width,y)],fill=color)
    d.text((279,476),"!",font=face(80,"bold"),anchor="mm",fill="#1b1918")
    d.polygon(((269,316),(250,303),(246,282),(251,259),(265,280),(264,233),
               (292,264),(300,256),(307,284),(300,303),(284,316),(287,298),
               (271,281),(274,302)),fill="#201c18")
    for i,row in enumerate(("WARNING","Flammable liquid","and vapor.","Store tightly closed.","Refer to the SDS.","For laboratory use.")):
        d.text((981,197+i*56),row,font=face(28,"bold" if i==0 else "sans"),fill="#292a2a")
    return aging(im,11,.09)


def procedure(title, headings, contents):
    im = Image.new("RGB",(880,1130),"#fdfdf9")
    d = ImageDraw.Draw(im)
    d.rectangle((51,65,827,71),fill="#255475")
    d.text((52,90),title,font=face(38,"bold"),fill="#17345a")
    d.text((55,145),"CONTROLLED AREA      /      EQUIPMENT RECORD",font=face(21),fill="#526172")
    y = 234
    for section,rows in zip(headings,contents):
        d.rectangle((54,y-10,826,y+36),fill="#e1e4e6")
        d.text((65,y-4),section,font=face(23,"bold"),fill="#222930")
        for i,(field,value) in enumerate(rows):
            v = y+48+52*i
            d.line((55,v+36,826,v+36),fill="#9b9b9c",width=2)
            d.text((66,v),field,font=face(22),fill="#343537")
            d.text((510,v),value,font=face(22,"mono"),fill="#262e44")
        y += 105 + 52*len(rows)
    d.line((55,1030,826,1030),fill="#626677",width=2)
    d.text((60,1040),"Equipment services    •    Rev. 04",font=face(18),fill="#383942")
    d.text((823,1040),"Page 1 of 1",font=face(18),anchor="ra",fill="#383942")
    return aging(im,19,.072)


@design
def cs_record():
    return procedure("March    CS-1701",("RF generator","Chamber","Inspection"),(
        (("Forward power","600 W max"),("Oscillator","13.56 MHz"),("Output impedance","50 Ω")),
        (("Electrode","150 mm"),("Tool state","Vented"),("Matching network","Automatic")),
        (("Ground strap","Checked"),("Seal / O-ring","Checked"),("Service date","12 / 04"),)))


@design
def spin_record():
    return procedure("Spin coater    /    chuck set",("Carrier","Spindle","Consumables"),(
        (("Small","1 inch"),("Standard","2 inch"),("Large","4 inch")),
        (("Index","Keyed"),("Sample hold-down","Vacuum"),("Lid","Removable")),
        (("Collection bowl","Stainless steel"),("Pipette tips","Disposable"),("Waste stream","Solvent"))))


def spindle_schematic(d):
    """Exploded section on the shaft key's centreline, at 8 px/mm."""
    outline,metal,bore = "#283f5c","#dfe6ed","#629fd1"
    x = 1254
    def rect(left,top,right,bottom,color):
        d.rectangle((x+left,top,x+right,bottom),fill=color,outline=outline,width=3)
    # 64 mm flange, 21 mm hub. The slot cuts through the near wall.
    rect(-188,300,188,319,metal)
    for dx in range(-160,174,28):
        d.line((x+dx,300,x+dx,306),fill=outline,width=4)
    rect(-256,316,256,356,metal)
    rect(-84,354,-40,500,metal)
    rect(40,354,84,424,metal)
    rect(-9,300,9,355,bore)
    d.line((x+40,423,x+83,423),fill="#c35b32",width=5)
    for y in range(438,499,10):
        d.line((x+83,y,x+83,y+5),fill=outline,width=2)
    # A 2 mm radial key and the seal, which travels 5 mm into the seat.
    rect(-139,702,139,765,metal)
    rect(-40,574,40,738,metal)
    rect(-13,574,13,787,bore)
    rect(39,638,56,703,"#f29357")
    for left,right in ((-88,-60),(60,88)):
        rect(left,662,right,686,outline)
    for y in range(365,570,13):
        d.line((x,y,x,y+8),fill=outline,width=2)
    for dx,y,level,word in (
            (202,334,307,"Vacuum chuck"),(76,423,406,"Keyway"),
            (32,585,521,"Spindle"),(48,643,600,"Shaft key"),
            (78,673,677,"Seal ring"),(110,730,752,"Seat"),
            (0,781,832,"Vacuum bore")):
        d.line([(x+dx,y),(1520,level),(1572,level)],fill=outline,width=3)
        d.ellipse((x+dx-5,y-5,x+dx+5,y+5),fill=outline)
        d.text((1586,level),word,font=face(24),fill=outline,anchor="lm")


def chamber_schematic(d, name):
    navy,steel,blue = "#222d41","#8c9aaa","#457db9"
    x,y = 1392,410
    if name=="door":
        d.rounded_rectangle((x-115,y-180,x+115,y+48),17,fill=steel,outline=navy,width=5)
        d.rounded_rectangle((x-99,y-165,x+99,y+31),9,fill="#516886",outline=navy,width=3)
        for rad,col in ((60,steel),(46,navy)):
            d.ellipse((x-rad,y-70-rad,x+rad,y-70+rad),fill=col)
        for a in range(6):
            u,v = x+53*cos(a*tau/6), y-70+53*sin(a*tau/6)
            d.ellipse((u-4,v-4,u+4,v+4),fill=navy)
        d.rounded_rectangle((x-112,y-74,x-64,y-58),4,fill=navy)
    else:
        for dy in range(82):
            d.ellipse((x-208,y-84-dy,x+208,y+52-dy),fill=(84+dy//4,124,155))
        for w,h,shade in [(209,70,navy),(202,66,"#a1abb3"),(178,62,steel),(170,58,blue)]:
            d.ellipse((x-w,y-98-h,x+w,y-98+h),fill=shade)
        for a in range(8):
            u,v = x+190*cos(a*tau/8), y-98+61*sin(a*tau/8)
            d.ellipse((u-6,v-3,u+6,v+3),fill=navy)
    d.text((x,y+6),"CHAMBER",font=face(21,"bold"),fill="white",anchor="mm")
    for width,col in ((13,navy),(9,steel),(4,"#bdc2cb")):
        d.line([(1415,458),(1415,515),(1678,515),(1678,743)],fill=col,width=width)
        for x0 in (1163,1269,1375):
            d.line([(x0,812),(x0,546),(1375,546),(1375,457)],fill=col,width=width)
    for i,word in enumerate(("Gas 1","Gas 2","Vent")):
        x0 = 1163 + 106*i
        for v in (613,735):
            d.polygon([(x0-26,v-26),(x0+26,v-26),(x0-26,v+26),(x0+26,v+26)],
                      fill="#b1adb0",outline=navy)
        d.rectangle((x0-36,660,x0+35,688),fill=navy)
        d.text((x0,675),"0",font=face(20,"mono"),fill="#5be77a",anchor="mm")
        d.text((x0,841),word,font=face(23),fill=navy,anchor="mm")
    d.ellipse((1627,710,1729,812),fill="#e8ecef",outline=navy,width=4)
    for side in (-1,1):
        d.line((1678,712,1678+43*side,789),fill=navy,width=4)
    d.text((1678,841),"Vacuum",font=face(23),fill=navy,anchor="mm")


def desktop(name):
    """An equipment schematic with sensor fields and plasma RF in standby."""
    title = {"lid":"CS-1701", "door":"Nordson MARCH", "spin":"Spin coater"}[name]
    spin = name=="spin"
    im = Image.new("RGB",(1920,1080),"#34404b")
    d = ImageDraw.Draw(im)
    ink = "#172239"

    def text(x,y,s,size=23,color=ink,style="sans"):
        d.text((x,y),s,font=face(size,style),fill=color)

    d.rectangle((57,34,1864,988),fill="#dfdfe1",outline="#3d3f44",width=3)
    d.rectangle((61,38,1860,77),fill="#f8f9fb")
    d.rectangle((74,43,104,73),fill="#2c769d")
    d.line([(77,65),(83,65),(88,47),(97,67),(101,52)],fill="white",width=2)
    text(117,44,title+"   –   Process monitor",21)
    text(1720,42,"−    □    ×",23)
    text(77,88,"File     View     Instrument     Record     Utilities     Window     Help",20)
    d.rectangle((68,124,1852,182),fill="#283f6b")
    text(84,135,title+"   |   Equipment status",28,"#fff","bold")
    text(1548,139,"LOCAL       /    LIVE" if spin else "LOCAL      /     IDLE",23,"#fff","mono")
    d.rectangle((84,205,917,583),fill="#c3c6ca",outline="#81848b",width=2)
    text(105,219,"Position sensors",26,style="bold")
    rows = {
        "spin":("Cover","2″ chuck offset","Spindle angle"),
        "door":("Chamber","Door angle","Latch angle"),
        "lid":("Chamber","Lid angle","Handle height"),
    }[name]
    def sensor(y,label):
        d.ellipse((118,y-10,143,y+15),fill="#43954b",outline="#556056",width=2)
        text(170,y-18,label,29)
        d.rectangle((493,y-32,866,y+32),fill="#132038",outline="#596570",width=4)
    for y,label in zip((300,384,468),rows):
        sensor(y,label)
    text(115,525,"Acquisition           Continuous       •       Position feedback",21)
    d.rectangle((84,604,917,924),fill="#c3c6ca",outline="#83898f",width=2)
    if spin:
        text(105,619,"Process sensors",26,style="bold")
        sensor(712,"Chuck vacuum")
        sensor(796,"Spindle speed")
        text(115,864,"Pressure reference       Ambient       •       Seal diameter  5.8 mm",21)
    else:
        text(105,617,"RF power  (W)",23,style="bold")
        text(698,619,"Drive disabled",20)
        d.rectangle((169,662,868,859),fill="#202631")
        for i in range(11):
            d.line((176+i*68,665,176+i*68,856),fill="#4f5963",width=1)
            text(165+i*68,869,str(i*6),17)
        for i in range(5):
            d.line((172,676+i*43,865,676+i*43),fill="#4f5963",width=1)
            text(105,665+i*43,str((4-i)*150),17)
        d.line((175,848,862,848),fill="#42ed8b",width=4)
        text(473,893,"Time  (s)",17)
    d.rectangle((941,205,1826,924),fill="#a3bdd2",outline="#7d8ea1",width=2)
    if spin:
        text(966,220,"Two-inch chuck    /    exploded section",24,style="bold")
        spindle_schematic(d)
    else:
        text(966,220,"System overview",20)
        chamber_schematic(d,name)
    text(82,950,"Ready    |    Local acquisition",19)
    text(1608,951,"Position monitor",19)
    taskbar(d,title)
    return im


@design
def march_pc():
    return desktop("lid")


@design
def nordson_pc():
    return desktop("door")


@design
def spin_pc():
    return desktop("spin")


@design
def nordson_hmi():
    im = Image.new("RGB",(640,436),"#dedfd7")
    d = ImageDraw.Draw(im)
    d.rectangle((0,0,640,61),fill="#274c89")
    d.text((17,11),"Chamber Status",font=face(33,"bold"))
    d.text((521,19),"LOCAL",font=face(23))
    for i,item in enumerate(["Door", "Pressure", "RF power", "Mode"]):
        y = 84+70*i
        d.text((24,y),item,font=face(31),fill="#151932")
        d.rectangle((259,y-5,503,y+44),fill="#101b35",outline="#839296",width=2)
        if i:
            d.text((388,y+18),["","ATM","0 W","IDLE"][i],anchor="mm",font=face(31,"mono"),fill="white")
        d.ellipse((557,y+5,585,y+33),fill="#278e4d" if i==1 else "#73757b",
                  outline="#2a2b32",width=3)
    for x,word in enumerate(("MAIN","MANUAL","SYSTEM","LOG")):
        u = 13+156*x
        d.rectangle((u,365,u+137,425),fill="#98b2ce",outline="#30537a",width=2)
        d.text((u+68,393),word,font=face(20,"bold"),anchor="mm",fill="#1b2641")
    return im


@design
def spin_hmi():
    im = Image.new("RGB",(640,392),"#113578")
    d = ImageDraw.Draw(im)
    d.rectangle((7,7,632,384),outline="#5378bb",width=2)
    d.text((324,105),"SPIN COATER",font=face(51,"bold"),anchor="mm")
    d.rectangle((128,162,511,167),fill="#57bdec")
    d.text((26,235),"LID",font=face(26,"bold"))
    d.rectangle((117,221,408,283),fill="#091b39",outline="#6c99bc",width=2)
    d.text((22,330),"VAC",font=face(25,"bold"))
    d.rectangle((117,308,408,373),fill="#091b39",outline="#6c99bc",width=2)
    d.rectangle((432,221,615,373),fill="#091b39",outline="#6c99bc",width=2)
    d.text((524,340),"RPM",font=face(25,"bold"),anchor="mm")
    return im



def hazard(code,heading,lines):
    im = Image.new("RGB",(670,295),"#f1eee5")
    d = ImageDraw.Draw(im)
    dark = "#1e2225"
    d.rounded_rectangle((6,6,663,288),8,outline="#67665c",width=3)
    d.rectangle((283,8,662,82),fill="#ef641e" if heading=="WARNING" else "#f1bb30")
    d.line((281,7,281,287),fill=dark,width=3)
    d.text((470,48),heading,font=face(53,"bold"),fill=dark,anchor="mm")
    for i,text in enumerate(lines):
        d.text((298,105+i*38),text,fill=dark,font=face(23 if i else 26,"bold" if not i else "sans"))
    if code=="book":
        d.ellipse((36,40,249,249),fill="#174a82")
        d.ellipse((132,81,177,126),fill="white")
        d.polygon([(95,130),(143,149),(189,129),(189,196),
                   (145,213),(99,197)],fill="white")
        d.line((144,146,144,210),fill="#173985",width=4)
    else:
        for offset,color in ((0,dark),(16,"#fdd900")):
            d.polygon([(141,34+offset),(21+offset,239-offset),
                       (262-offset,239-offset)],fill=color)
        if code=="hot":
            for x in (113,145,177):
                d.line([(x+7*sin(i*.144),131+i) for i in range(68)],fill=dark,width=8)
            d.line((78,208,206,208),fill=dark,width=9)
        elif code=="pinch":
            d.rectangle((77,204,209,216),fill=dark)
            d.polygon([(141,107),(167,147),(151,147),(151,160),
                       (134,160),(134,146),(116,146)],fill=dark)
            d.polygon([(179,148),(201,174),(175,198),(98,198),(94,183),(156,168)],fill=dark)
        else:
            d.polygon([(154,85),(108,163),(142,154),(125,213),
                       (173,124),(148,136)],fill=dark)
    return aging(im,97,.137)


@design
def pe_hot():
    return hazard("hot","CAUTION",["HOT SURFACE","Allow chamber to cool","before handling","electrodes or samples."])


@design
def pe_pinch():
    return hazard("pinch","WARNING",["PINCH POINT","Keep hands clear","of latch and hinges","when closing door."])


@design
def pe_manual():
    return hazard("book","CAUTION",["READ MANUAL","Vent chamber before","releasing latch. Refer","to operator manual."])


@design
def pe_rf():
    return hazard("voltage","WARNING",["HAZARDOUS VOLTAGE","Disconnect power","before servicing.","Qualified personnel only."])


@design
def march_membrane():
    """Partly delaminated grey overlay on the right UIUC selector panel."""
    import numpy as np

    width,height = 1600,868
    rng = np.random.default_rng(1701)
    x,y = np.meshgrid(np.linspace(0.,1.,width),np.linspace(0.,1.,height))
    clouds = np.zeros_like(x)
    # Frayed edge between the still-black film and the milky delamination.
    for n,amp in ((9,.104),(38,.044),(84,.022),(280,.016)):
        a = Image.fromarray(rng.random((n,2*n)).astype("float32")-.5)
        clouds += amp*np.asarray(a.resize((width,height),Image.Resampling.BICUBIC))
    edge = ((x-.57)/.237)**2 + ((y-.751)/.433)**2-1
    edge = np.minimum(edge, ((x-.774)/.083)**2+((y-.46)/.158)**2-1)
    edge += 3.7*clouds
    # Scuffs where the protective front film is pinched by the housing.
    for side in (0,1):
        for h in (0,1):
            dist = abs(x-side)*1.49+abs(y-h)
            edge = np.minimum(edge,(dist-.11-clouds)*4)
    etched = np.clip(edge*31,-1,1)*.5+.5
    noise = rng.normal(0,1.8,(height,width))
    light = 43+etched*71 + 90*clouds + noise
    im = Image.fromarray(np.uint8(np.clip(light[...,None]*[.967,.992,1.057],0,255)))
    d = ImageDraw.Draw(im)
    for k in range(153):
        x,y = rng.integers([0,0],[width,height])
        value = np.mean(im.getpixel((x,y)))+rng.uniform(-13,26)
        rgb = tuple(int(c*value) for c in (1.,1.,1.04))
        d.line((x,y,x+rng.integers(-41,56),y+rng.integers(-5,7)),fill=rgb)
    return im

