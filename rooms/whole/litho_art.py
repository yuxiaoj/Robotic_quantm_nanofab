"""Stock printing and instrument displays from the walkthroughs.

Five nonpersonal surface patches in litho_textures come from
room_photolithograph.mp4 after perspective and neutral color correction.
White-background notices and stock labels are redrawn with generic data.
"""
from pathlib import Path

import numpy as np

DESIGNS = {}


def design(fn):
    DESIGNS["decal_litho_"+fn.__name__]=fn
    return fn


def register(name, fn, *args):
    DESIGNS["decal_litho_"+name]=lambda:fn(*args)


def patch(name):
    from PIL import Image
    with Image.open(Path(__file__).with_name("litho_textures")/(name+".webp")) as image:
        return image.convert("RGB")


for name in ("assembly","corning_stains","ohaus_stains","spent"):
    register(name,patch,name)


PAPER="#ede9dc"
INK="#242228"
RED="#aa1c1e"
BLUE="#133f6d"
SILVER="#c7c6bf"


def surface(w,h,bg=PAPER):
    from PIL import Image, ImageDraw
    page=Image.new("RGB",(w,h),bg)
    return page,ImageDraw.Draw(page)


# The camera's live-view raster is replaced only on demand. In the walk the
# flipped-out rear LCD is dark and the PC remains on the writer screen.
DESIGNS["decal_sony_lcd"] = lambda: surface(720, 480, "#080a0a")[0]


def text(draw,x,y,line,height,fill=INK,style="sans",anchor="mm",width=None):
    from ..artwork import face
    font=face(height,style)
    if width:
        span=draw.textlength(line,font=font)
        if span>width:
            font=face(int(height*width/span),style)
    draw.text((x,y),line,font=font,fill=fill,anchor=anchor)


def age(pic,seed=193,amount=.118):
    from ..artwork import aging
    return aging(pic,seed,amount)


def small_label(bg,ink,lines):
    width=512
    height=102*len(lines)
    im,d=surface(width,height,bg)
    for row,line in enumerate(lines):
        text(d,width/2,102*row+49,line,94,ink,"bold",width=481)
    return age(im,3+height,.074)


for tag,bg,ink,*lines in (
    ("spin_model","#edeade",INK,"MODEL WS-650MZ-23NPPB"),
    ("laurell","#dbd1a8",RED,"Laurell","Technologies"),
    ("dmo","#e3d7ba","#875e43","D M O","Durham Magneto Optics Ltd"),
    ("corrosive","#e1e0d7",RED,"CORROSIVE"),
    ("flammable","#e1e0d7",RED,"FLAMMABLE","KEEP FIRE AWAY"),
    ("fire_age","#e7dfc9",RED,"FLAMMABLE  LIQUIDS","KEEP THESE DOORS CLOSED"),
    ("caution","#f6b638",INK,"⚠   CAUTION","ELECTRICAL","EQUIPMENT"),
    ("fisher","#b4ad8d",BLUE,"Fisher Hamilton","LABORATORY FUME HOOD"),
    ("inspection",BLUE,"#ffdd72","Cal","ENVIRONMENT","HEALTH & SAFETY","LABORATORY","FUME HOOD","AIRFLOW CHECK"),
    ("electrical",RED,INK,"WARNING","Disconnect power before servicing"),
    ("razors",PAPER,INK,"SINGLE EDGE","INDUSTRIAL BLADES","Carbon Steel   •   100 pcs."),
    ("dropper",PAPER,INK,"Sample","PMMA"),
    ("spill",PAPER,INK,"SPILL","KIT","STATION"),
    ("broken",PAPER,BLUE,"BROKEN","GLASS","DISPOSAL"),
    ("coatstock","#447976",PAPER,"Microscope Slides","CORNING"),
    ("eyewash","#195542",PAPER,"Emergency","Shower/Eyewash","↕"),
    ("warning_fire","#f1e9d4",RED,"DANGER","FLAMMABLE MATERIAL","NO SMOKING","OR OPEN FLAMES"),
    ("bath_reg",PAPER,INK,"KEEP LID CLOSED","WHEN NOT IN USE"),
    ("methanol",PAPER,INK,"METHANOL"),
):
    register(tag,small_label,bg,ink,lines)


@design
def writer_brand():
    """Narrow lettering screen-printed directly on the lower fascia."""
    from PIL import Image
    background = "#861222"
    strip, _ = surface(2048,146,background)
    legend, d = surface(1280,145,background)
    text(d,640,69,"MicroWriter ML® 3",128,"#e2ded8",width=1245)
    legend = legend.resize((617,98),Image.Resampling.LANCZOS)
    strip.paste(legend,(663,30))
    return age(strip,176,.042)


@design
def barcode():
    from ..artwork import code39
    im,d=surface(368,108)
    code39(d,"64594",(15,15,261,76))
    text(d,139,91,"064  594   A",11,INK,"mono")
    text(d,306,44,"EQUIP.",15,BLUE,"bold")
    text(d,302,71,"LAB",14,INK)
    return age(im)


@design
def rules():
    im,d=surface(700,545,"#eeeeeb")
    text(d,346,144,"Rules of using photolithography",29,INK,width=544)
    for row,s in enumerate(["1. Please make a reservation online.",
                            "2. Please sign the log-book.",
                            "3. Please clean the spin coater and",
                            "    replace the contaminated aluminum foil and",
                            "    wipers after using it."]):
        text(d,80,202+row*32,s,22,RED if row==2 else INK,anchor="lm")
    return age(im)


def form(title,subtitle,lines,accent):
    im,d=surface(475,612)
    d.rectangle((23,28,452,76),fill=INK)
    text(d,237,52,title,28,PAPER,"bold",width=409)
    d.rectangle((28,95,447,171),fill=accent)
    text(d,238,132,subtitle,28,"#fffdf6","bold",width=401)
    for k,line in enumerate(lines):
        text(d,49,202+46*k,line,17,INK,anchor="lm",width=372)
        d.line((46,227+46*k,422,227+46*k),fill="#a09e91",width=1)
    text(d,238,573,"Environment, Health & Safety",16,BLUE,"bold")
    return age(im)


for name,title,sub,lines,accent in (
    ("emergency","LABORATORY EMERGENCY GUIDE","EMERGENCY  911",
     ("Fire or smoke","Pull the alarm and evacuate.","Medical emergency",
      "Request emergency assistance.","Spill or exposure","Follow the posted response plan.",
      "Emergency equipment is inside the lab."),RED),
    ("support","LAB SUPPORT","PHOTO AREA",
     ("Light sensitive materials","Please close both doors when leaving.",
      "Return supplies to their assigned cabinets.","Record use in the log book."),BLUE),
    ("lab_safety","LAB SAFETY","TOP TEN",
     ("Wear appropriate protective equipment.","Keep emergency exits clear.",
      "Use the fume hood as required.","Know how to report an incident.",
      "Separate chemicals by compatibility.","Keep all containers labeled.",
      "Make sure cylinders are secured.","Consult the laboratory safety plan."),BLUE),
):
    register(name,form,title,sub,lines,accent)


@design
def sash_sheet():
    im,d=surface(612,792,"#eeeeea")
    text(d,306,63,"Rules for using Fume Hoods",17,INK,"bold")
    text(d,306,86,"Make sure the hood is inspected before using it.",13)
    text(d,306,118,"PLEASE KEEP THE AREA CLEAN",12,INK,"bold")
    y=166
    for name,lines in (
        ("Chemical storage",("Use the designated cabinets.","Keep labels visible.",
                             "Cap all bottles when finished.","Check labels and dates.")),
        ("Spin coater",("Use a clean sample holder.","Reserve time and log each run.",
                        "Leave the hood ready for the next user.")),
        ("Hot plate",("Turn the power off after use.","Return the tools to their holders.")),
        ("Common area",("Leave a clear space in front of the airfoil.",
                        "Wipe down the working surface and replace soiled foil.",
                        "Report problems to the lab staff before using the equipment.")),
    ):
        text(d,102,y,name,14,INK,"bold","lm")
        for i,line in enumerate(lines):
            y+=18
            text(d,124,y,f"{i+1}.  {line}",12,INK,anchor="lm",width=415)
        y+=43
    text(d,67,614,"Hot plate",18,"#78655d","italic","lm")
    for i,s in enumerate(("Turn OFF  after use", "Wipe off any spills")):
        text(d,69,657+32*i,s,17,"#a35f61","italic","lm")
    return age(im,749,.056)


@design
def sash_note():
    im,d=surface(590,149,"#eeede5")
    text(d,40,26,"Please use the correct chuck for your sample.",15,"#a09584","italic","lm")
    for i,s in enumerate(("Please clean the chuck and replace","the Al foil.")):
        text(d,76,70+26*i,s,22,INK,"sans","lm")
    return age(im)


@design
def sash_mark():
    im,d=surface(148,238)
    d.rounded_rectangle((7,7,141,225),5,outline=INK,width=8)
    d.rectangle((65,99,131,130),fill=INK)
    d.polygon(((20,114),(77,83),(77,146)),fill=INK)
    return age(im)


@design
def waste_sign():
    im,d=surface(347,457)
    text(d,173,37,"KEEP SHARPS OUT",25,INK,"bold")
    text(d,173,66,"OF THE TRASH",25,INK,"bold")
    d.rectangle((76,92,277,371),fill="#94715d")
    d.polygon(((82,149),(265,147),(249,359),(99,358)),fill="#2d2325")
    d.ellipse((82,113,265,184),fill="#5d4436",outline="#ddcec4",width=4)
    for x,y in ((115,109),(194,144),(157,125)):
        d.polygon(((x-20,y),(x+38,y+15),(x+54,y-8),(x+27,y+31),(x-18,y+23)),
                  fill="#ede6e1")
    d.line((89,114,266,347),fill="#c22421",width=33)
    d.line((264,115,93,353),fill="#cd1e29",width=31)
    text(d,173,403,"Use the designated containers.",17)
    return age(im)


@design
def lab_support():
    im,d=surface(391,476,"#7d776d")
    d.rectangle((0,0,389,76),fill="#27485a")
    d.rectangle((0,330,389,441),fill=PAPER)
    text(d,37,132,"PHOTO",30,PAPER,"sans","lm")
    text(d,37,178,"LAB SUPPORT",39,PAPER,"bold","lm",322)
    return age(im)


@design
def sash_height():
    im,d=surface(273,230)
    d.rectangle((5,5,265,220),outline=INK,width=7)
    text(d,138,49,"MATCH ARROWS",23,INK,"bold")
    text(d,94,114,"TO ENSURE",22,INK,"bold")
    d.rectangle((179,102,226,125),fill=INK)
    d.polygon(((250,113),(219,90),(219,136)),fill=INK)
    text(d,136,175,"ADEQUATE VENTILATION",19,INK,"bold",width=235)
    return age(im)


def stock_label(name,maker,sub):
    from ..artwork import code39
    im,d=surface(440,316)
    text(d,24,28,maker,25,BLUE,"bold",anchor="lm")
    d.line((22,50,421,50),fill=BLUE,width=3)
    code39(d,"42",(21,69,105,237))
    text(d,119,97,name,32,INK,"bold","lm",284)
    text(d,119,139,sub,16,INK,"bold","lm",291)
    for i,line in enumerate(("LABORATORY GRADE","Lot        ML-284   A",
                             "Read safety data sheet","Store in original container")):
        text(d,119,175+23*i,line,15,INK,anchor="lm")
    d.line((20,273,421,273),fill=INK,width=2)
    text(d,233,293,"RESEARCH  AND  DEVELOPMENT  USE",13,INK,"mono")
    return age(im,471,.077)


@design
def drierite():
    im,d=surface(421,319)
    d.rectangle((65,11,330,75),outline=INK,width=4)
    text(d,198,42,"DRIERITE",51,INK,"bold",width=236)
    for i,line in enumerate(("DESICCANT","ANHYDROUS  CALCIUM  SULFATE",
                             "CaSO₄   •   Regular grade")):
        text(d,198,90+17*i,line,15,INK,"bold")
    for x,lines in ((87,("6 – 8 mesh","Drying agent","Keep sealed")),
                    (213,("Laboratory","grade","1 lb."))):
        for j,line in enumerate(lines):
            text(d,x,171+21*j,line,14,INK,"bold","lm")
    d.line((22,241,376,241),fill=INK,width=2)
    text(d,201,268,"W. A. HAMMOND  DRIERITE  CO.",17,INK,"bold")
    text(d,200,294,"X E N I A   •   O H I O",15)
    return age(im,192)


for tag,mark,company,detail in (
    ("duster","DUSTER","TECHSPRAY","Precision dust remover"),
    ("rinse","Deionized Water","RICCA","Reagent grade"),
    ("lor","LOR 3A","KAYAKU","LIFT-OFF RESIST"),
    ("acetone","ACETONE","SOLVENT","Flammable liquid"),
    ("alcohol","2-Propanol","SOLVENT","Flammable liquid"),
):
    register(tag,stock_label,mark,company,detail)


@design
def glass_agent():
    from ..artwork import code39
    im,d=surface(551,406)
    for y in (7,395):
        d.rectangle((0,y,551,y+5),fill=RED)
    d.rectangle((101,26,324,93),fill="#b03c11")
    text(d,214,54,"Contrex®",39,PAPER,"italic")
    text(d,214,79,"AL",17,PAPER,"bold")
    for j,(line,h) in enumerate((("Liquid",33),("Glassware",27),("Cleaner",27))):
        text(d,119,124+j*30,line,h,INK,"bold","lm")
    columns=(
        ("Cleaning agent for laboratory", "use. Suitable for glass, metal", "and plastic surfaces.",
         "Store in original container.", "Consult safety data sheet"),
        ("For industrial use only.", "Net contents     1 L", "Liquid concentrate"))
    for x,y,lines in ((103,229,columns[0]),(351,39,columns[1]),(351,113,columns[0])):
        for j,line in enumerate(lines):
            text(d,x,y+18*j,line,13,INK,"bold","lm",176)
    d.rectangle((100,329,311,364),fill=INK)
    text(d,206,346,"CLEANING AGENT",15,PAPER,"bold")
    code39(d,"18022",(354,268,534,354))
    return age(im,215,.146)


@design
def graphite_jar():
    im,d=surface(548,174)
    for y in (15,90):
        d.rectangle((0,y,547,y+16),fill=INK)
    text(d,263,62,"AQUADAG®",51,INK,"bold")
    text(d,274,138,"32 cc",34,INK,"bold")
    return age(im,661,.135)


@design
def solvent_stock():
    from ..artwork import code39
    im,d=surface(537,400)
    for y in (0,388):
        d.rectangle((0,y,536,y+11),fill=RED)
    text(d,32,58,"2-Propanol",36,INK,"bold","lm")
    d.rectangle((44,93,301,95),fill=INK)
    for j,line in enumerate(("For laboratory use only","Isopropyl alcohol","1 L   •   67-63-0",
                             "FLAMMABLE LIQUID","Read safety data sheet")):
        text(d,43,117+j*25,line,16,INK,"bold","lm")
    code39(d,"67630",(42,253,241,334))
    for y in (100,247):
        d.polygon(((329,y),(400,y-71),(471,y),(400,y+71)),outline=RED,width=7)
    d.polygon(((377,103),(393,75),(392,90),(405,65),(422,101),
               (414,123),(402,106),(387,124)),fill=INK)
    d.line((381,129,418,129),fill=INK,width=4)
    text(d,401,245,"!",79,INK,"bold")
    return age(im,331,.079)


def microposit(developer):
    """Bilingual fine print and the bottom barcode on the illustrated jug labels."""
    from ..artwork import code39
    im,d=surface(647,374)
    if developer:
        text(d,216,39,"MICROPOSIT™ MF-319 DEVELOPER",26,INK,"bold",width=394)
        text(d,522,42,"UN1835",39,INK,"bold")
        d.line((426,1,426,372),width=3,fill=INK)
        for j,line in enumerate(("Product","Lot Number","MFG. Date","Exp. Date","Net Weight")):
            text(d,439,99+23*j,line,11,INK,"bold","lm")
        code39(d,"0319",(436,251,608,345))
        x,y,w=29,81,374
    else:
        text(d,333,28,"MICROPOSIT™ S1818™ G2 POSITIVE",28,INK,"bold",width=549)
        text(d,329,59,"PHOTORESIST",29,INK,"bold")
        code39(d,"1818",(288,337,572,361))
        x,y,w=47,103,552
    details=(
        "For industrial and professional use only. Read the entire product label",
        "and the safety data sheet before using or handling this material.",
        "Keep containers tightly closed and store in a well ventilated area.",
        "Use appropriate personal protective equipment. Wear protective gloves,",
        "protective clothing and eye protection. Wash hands thoroughly after use.",
        "See the safety data sheet for additional information on handling and disposal.",
        "Keep in the original container. See product data sheet for storage conditions.",
        "",
        "Réservé à un usage industriel et professionnel. Avant utilisation, consulter",
        "la fiche de données de sécurité. Conserver le récipient bien fermé.",
        "Porter un équipement de protection approprié. Conserver le produit",
        "dans son emballage d'origine. Consulter les instructions du fournisseur.",
    )
    for i,line in enumerate(details):
        if line:
            text(d,x,y+16*i,line,13,INK,anchor="lm",width=w)
    text(d,x,y+208,"Electronic Materials      •      Product Information",14,INK,"bold","lm")
    return age(im,315,.052)


register("photoresist",microposit,False)
register("developer",microposit,True)


@design
def un2810():
    """Only the UN number is legible on the large bottle beside the spinner."""
    from ..artwork import code39
    im,d=surface(314,402)
    text(d,151,38,"UN2810",68,INK,"bold",width=282)
    d.line((16,77,300,77),fill=INK,width=2)
    text(d,29,97,"TOXIC  LIQUID",17,INK,"bold","lm")
    for y in (137,218):
        code39(d,"02810",(26,y,262,y+34))
    for j,line in enumerate(("For laboratory use only","Consult safety data sheet",
                             "before use","Product information")):
        text(d,26,283+23*j,line,15,INK,anchor="lm")
    return age(im,731)


def pmma(grade):
    from ..artwork import code39
    im,d=surface(512,363)
    d.rectangle((18,12,485,69),outline=BLUE,width=3)
    for x,y in ((42,32),(66,37),(47,50),(72,55)):
        d.ellipse((x-11,y-8,x+11,y+8),fill="#5ea3bf")
    text(d,96,32,"KAYAKU",31,BLUE,"bold","lm")
    text(d,98,54,"ADVANCED MATERIALS",12,INK,anchor="lm")
    for j,line in enumerate(("MATERIALS FOR","MICROELECTRONICS","PROCESS CONTROL")):
        text(d,344,25+14*j,line,11,INK,anchor="lm")
    code39(d,"KO",(24,81,91,299))
    text(d,281,109,f"{grade} PMMA A4",40,INK,"bold",width=315)
    text(d,281,156,"1  ×  1 L",19,INK,"bold")
    rows=(("Product Item",f"MZ-{grade} 1000 ML"),("Lot Number","64072-D"),
          ("Grade","A4"),("Inspection","QC 7"))
    for j,(name,value) in enumerate(rows):
        text(d,137,192+j*28,name,15,INK,anchor="lm")
        text(d,278,192+j*28,value,15,INK,"bold","lm")
    text(d,255,319,"Read the safety data sheet for handling and storage requirements.",12)
    text(d,255,337,"Keep in original container. For research and industrial use only.",12)
    return age(im,grade,.088)


for grade in (495,950):
    register("pmma"+str(grade),pmma,grade)


@design
def sharps():
    im,d=surface(536,397)
    d.rectangle((133,16,398,47),fill=INK)
    text(d,266,32,"K E N D A L L",23,PAPER,"italic")
    d.line((13,61,523,61),fill=INK,width=4)
    text(d,19,94,"Sharps Collector",31,INK,"bold","lm")
    text(d,378,94,"LOT  6104 D",14,INK,"mono","lm")
    for k,line in enumerate((
        "ONE  GALLON                                SINGLE USE ONLY",
        "Contents may cause injury if improperly handled.",
        "Use only for disposal of contaminated sharps.",
        "Keep container upright. Secure the lid before use.",
        "Do not reopen the collector after final closure.",
        "Handle and dispose of contents in accordance with",
        "local hazardous waste disposal requirements.",
        "Use the fill line to determine safe capacity.",
    )):
        text(d,19,134+26*k,line,16,INK,"bold" if k==0 else "sans","lm",478)
    d.line((17,343,518,343),fill=INK,width=2)
    text(d,268,368,"CAUTION     •     SHARPS      /      BIOHAZARD",16,INK,"bold")
    return age(im)


@design
def film_roll():
    im,d=surface(488,482)
    d.ellipse((36,38,453,460),fill="#5d5044")
    d.ellipse((27,18,441,432),fill="#e4dfcb",outline="#d1c6ab",width=3)
    points=((139,312),(215,143),(205,304),(314,144),(301,313))
    d.line(points,fill="#58aca8",width=36)
    for x,y in points:
        d.ellipse((x-18,y-18,x+18,y+18),fill="#58aca8")
    text(d,235,242,"PARAFILM",62,INK,"bold",width=376)
    text(d,416,456,"PM-996",15,INK,"bold")
    return age(im,313)


@design
def release_film():
    im,d=surface(534,199,"#edebe3")
    for x in (137,397):
        text(d,x,65,"PARAFILM",34,"#766858","bold")
        text(d,x,101,"M",24,"#847468","bold")
        text(d,x,134,"LABORATORY FILM",14,"#807367")
    return im


@design
def film():
    im,d=surface(606,259)
    d.polygon(((11,57),(139,18),(271,57)),fill="#347671")
    text(d,141,86,"PARAFILM M",27,INK,"bold")
    text(d,141,120,"LABORATORY  FILM",18,BLUE)
    text(d,141,148,"PM-996    4 in. × 125 ft.",16,INK)
    for border in range(0,63,7):
        d.ellipse((325+border,23+border,533-border,231-border),outline=SILVER,width=2)
    d.polygon(((354,194),(413,81),(441,126),(475,56),(512,170)),fill="#537c6e")
    text(d,28,228,"Flexible sealing film",16,BLUE,"sans","lm")
    return age(im)


def wipes_box(accent,white,brand,kind):
    im,d=surface(530,321,accent)
    d.polygon(((0,0),(530,0),(530,112),(273,149),(0,208)),fill=white)
    text(d,28,52,brand,38,accent,"italic","lm")
    text(d,28,101,"LABORATORY  SCIENCE",17,INK,"sans","lm")
    text(d,479,198,kind,40,white,"bold","rm")
    text(d,479,250,"Delicate Task Wipers   •   1 Ply",18,white,"sans","rm")
    text(d,479,283,"10.7 cm  ×  21 cm        280     34155",16,white,"sans","rm")
    d.line((0,308,530,308),fill=white,width=2)
    return age(im)


register("kimwipe",wipes_box,"#266e52",PAPER,"KIMTECH","Kimwipes®")
register("wipes",wipes_box,"#336886",PAPER,"VWR","Cleanroom")


def scored_carton(pic, seed):
    """Scuffed printing at the fold and a diagonal crimp at one end."""
    from PIL import Image
    w,h = pic.size
    y,x = np.mgrid[:h,:w]
    u,v = x/w-.5,.5-y/h
    edge = np.minimum(.5-abs(u),.5-abs(v))
    corner = abs(u+.406+.09*v+.005*np.sin(8*v))
    crease = np.exp(-corner/.0038)*np.maximum(0.,.41+v)
    grain = np.random.default_rng(seed).uniform(0.,1.,edge.shape)
    wear = (.94*np.exp(-edge/.011)+1.24*crease)*grain**3
    rgb = np.asarray(age(pic,seed,.091),dtype=float)
    rgb += ([211,193,156]-rgb)*np.clip(wear[:,:,None],0.,1.)
    return Image.fromarray(rgb.astype("uint8"))


@design
def cart_stock():
    im,d = surface(828,293,"#153567")
    d.polygon(((0,46),(828,39),(828,165),(730,228),(0,236)),fill=PAPER)
    for y in (18,28,251):
        d.line((0,y,828,y-7),fill="#90acc9",width=4)
    text(d,62,77,"Kimberly-Clark",22,BLUE,"italic","lm")
    text(d,408,124,"Kimwipes®",64,BLUE,"italic")
    text(d,407,182,"Delicate Task Wipers",23,INK,"bold")
    text(d,77,269,"140  WIPERS",18,PAPER,"bold")
    text(d,738,264,"34256",18,PAPER)
    return scored_carton(im,296)


@design
def cart_stock_top():
    im,d = surface(830,383,"#22457a")
    for y in (22,364):
        d.line((0,y,830,y),fill=SILVER,width=3)
    d.rounded_rectangle((58,81,776,302),48,fill=PAPER)
    text(d,59,52,"Kimberly-Clark",22,PAPER,"italic","lm")
    text(d,769,53,"140     •     34256",17,PAPER,anchor="rm")
    text(d,415,331,"Kimwipes®",36,PAPER,"italic")
    return scored_carton(im,9340)


@design
def kimtech_end():
    im,d = surface(482,383,"#297451")
    d.ellipse((-164,60,523,595),fill="#9cac6b")
    d.polygon(((0,226),(173,163),(483,145),(483,235),(276,319),(0,342)),fill=PAPER)
    d.ellipse((-57,111,512,298),fill=PAPER)
    text(d,215,173,"KIMTECH",57,"#275537","italic")
    text(d,225,214,"S C I E N C E",18,"#527647","bold")
    text(d,261,253,"Kimwipes®",34,INK,"bold")
    text(d,83,63,"34155",21,PAPER,"bold")
    text(d,389,327,"280",29,PAPER,"bold")
    text(d,392,350,"WIPERS",13,PAPER)
    return scored_carton(im,351)


@design
def nitrile():
    from ..artwork import code39
    im,d=surface(691,279)
    d.polygon(((0,0),(160,0),(115,279),(0,279)),fill=BLUE)
    text(d,68,46,"VWR",35,PAPER,"italic")
    text(d,62,219,"100",28,PAPER,"bold")
    d.ellipse((550,38,657,145),fill="#409e9d")
    text(d,603,87,"M",62,PAPER,"bold")
    text(d,603,165,"MEDIUM",16,INK,"bold")
    text(d,177,72,"Nitrile Gloves",39,BLUE,"italic","lm")
    text(d,177,112,"Powder-free",25,INK,"sans","lm")
    text(d,177,164,"Non-sterile   •   Ambidextrous",17,INK,"sans","lm")
    text(d,177,192,"Single use       Latex free",16,INK,"sans","lm")
    d.line((159,235,430,235),fill=SILVER,width=3)
    code39(d,"M844",(450,202,664,245))
    text(d,557,258,"LOT  844015    D",12,INK,"mono")
    return age(im)


@design
def foil():
    im,d=surface(1236,194,"#163969")
    d.polygon(((0,0),(79,0),(24,194),(0,194)),fill="#bf2c2a")
    d.polygon(((730,194),(804,0),(838,0),(766,194)),fill="#559bc0")
    d.polygon(((784,194),(852,0),(1012,0),(937,194)),fill="#ac2723")
    text(d,419,89,"Reynolds Wrap®",74,PAPER,"italic",width=635)
    text(d,608,154,"Aluminum Foil",20,PAPER,"bold")
    text(d,894,77,"75",72,PAPER,"bold")
    text(d,894,139,"SQ  FT",19,PAPER,"bold")
    text(d,1101,144,"12 IN.   ×   75 FT.",17,PAPER)
    d.rectangle((1021,54,1184,87),fill=PAPER)
    text(d,1102,70,"STANDARD",19,BLUE,"bold")
    return age(im,821,.159)


@design
def sanitizer():
    im,d=surface(457,362,"#d6d0bf")
    d.polygon(((33,61),(429,16),(398,162),(21,192)),fill="#15357c")
    text(d,226,104,"Purell",88,PAPER,"italic")
    text(d,226,216,"HAND SANITIZER",21,INK,"bold")
    d.rectangle((20,248,437,317),fill=RED)
    text(d,229,280,"PRIME DEFENSE",32,PAPER,"bold")
    text(d,229,339,"2.0 fl. oz.    59 mL",15,INK)
    return age(im)


def hazard(kind):
    im,d=surface(192,170,"#edeade")
    d.polygon([(96,6),(183,162),(9,162)],fill=INK)
    d.polygon([(96,19),(171,154),(21,154)],fill="#ead95f")
    if kind=="pinch":
        d.polygon([(83,63),(95,80),(103,48),(120,78),(113,97),(116,106),(103,104)],fill=INK)
        d.line((66,127,80,106,127,130),width=12,fill=INK)
        for i in range(3):
            d.line((69+6*i,87,83+5*i,109),width=4,fill=INK)
    elif kind=="etch":
        d.line((76,63,91,79,87,84,72,68,76,63),fill=INK,width=5)
        d.line((128,81,107,97,102,92,124,77,128,81),fill=INK,width=5)
        d.ellipse((89,92,96,102),fill=INK)
        d.ellipse((99,108,106,118),fill=INK)
        d.line((66,125,125,125),fill=INK,width=7)
    else:
        text(d,97,103,"!",82,INK,"bold")
    return age(im)


for kind in ("pinch","etch","warning"):
    register(kind,hazard,kind)


@design
def screen():
    im,d=surface(1536,864,"#dbe2ee")
    # Eight paired write regions and the ML3 exposure panel.
    d.rectangle((0,0,1535,46),fill="#161923")
    d.rectangle((0,45,156,614),fill="#f1f4fc",outline="#aeb4c1",width=2)
    for i,label in enumerate(("Align wafer","Import pattern","Expose")):
        y=64+i*45
        d.rectangle((14,y,125,y+34),fill="#ebeef7",outline="#abb4bc",width=2)
        text(d,70,y+17,label,10)
    for i,label in enumerate(("Add mark","Pattern list","Overlay","Settings")):
        y=387+27*i
        d.rectangle((21,y,34,y+13),fill="#c6d9e2",outline="#758592")
        text(d,43,y+7,label,9,anchor="lm")
    d.rectangle((175,10,1299,830),fill="#f4f7ff",outline="#848e9d",width=2)
    text(d,196,25,"Expose",13,anchor="lm")
    text(d,197,59,"Control      Tools",11,anchor="lm")
    d.rectangle((186,105,918,801),fill="#fcfdff",outline="#bac1cb",width=2)
    for i in range(4):
        for pair in (0,1):
            x=258+i*157+66*pair
            for y in (425,478):
                d.rectangle((x,y,x+46,y+46),fill="#5167bc",outline="#14267e",width=3)
    for y,line in ((102,"Global exposure parameters"),(148,"Resolution      1.0")):
        text(d,997,y,line,11,anchor="lm")
    for i,line in enumerate(("System","X  [mm]","Y  [mm]","Dose  [s]")):
        y=195+44*i
        text(d,991,y,line,16,anchor="lm")
        d.rectangle((1069,y-18,1279,y+18),outline="#b9c7db",fill="#f9fcff")
    for k in range(2):
        x=1061+83*k
        d.rectangle((x,429,x+32,475),fill="#454758")
        for i,col in enumerate(("#8d373d","#9c9c37","#50d458")):
            d.ellipse((x+10,431+14*i,x+21,442+14*i),fill=col if not k else "#848997")
    d.rectangle((930,641,1283,657),fill="#bdcff1")
    text(d,1103,647,"Manual focus correction  [µm]",10)
    d.line((944,677,1275,677),fill="#c6cfdf",width=5)
    for j in range(13):
        text(d,953+26*j,696,str((j-6)*5),8)
    text(d,1321,89,"2D shapes",14,INK,"bold","lm")
    for j,row in enumerate(("╱  ⌒  ∿  ∧   ~","○  □  ◇  △  ☆","⬠  ♢  ⌂   ▢  ⬡","↧  ↔   →  ✚  ✧")):
        text(d,1321,143+42*j,row,19,BLUE,anchor="lm")
    d.rectangle((0,826,1536,864),fill="#243050")
    for i,c in enumerate(("white","#888995","#e78a53","#299ecc","#f9d151","#36b964")):
        d.rounded_rectangle((17+41*i,839,32+41*i,853),3,fill=c)
    return im


@design
def acetone_wash():
    im,d=surface(519,383,"#e5e5d8")
    d.line((4,78,514,78),fill=RED,width=6)
    d.line((4,343,514,343),fill=RED,width=6)
    text(d,252,47,"ACETONE",42,RED,"bold")
    d.polygon(((268,91),(390,212),(268,333),(146,212)),outline=INK,width=5)
    d.line((206,152,331,271),fill=INK,width=4)
    d.line((205,274,331,151),fill=INK,width=4)
    for letter,center in zip("130",((212,210),(267,149),(326,215))):
        text(d,*center,letter,17)
    text(d,271,363,"RESEARCH  LABORATORY  USE",11,INK)
    return age(im,453,.131)


@design
def di_wash():
    im,d=surface(492,347,"#dedbcf")
    text(d,245,31,"DEIONIZED WATER",28,BLUE,"bold")
    d.line((0,56,491,56),fill=BLUE,width=8)
    d.line((0,327,491,327),fill=BLUE,width=7)
    d.polygon(((244,79),(352,188),(243,292),(134,188)),outline=INK,width=6)
    text(d,244,187,"H₂O",46,BLUE,"bold")
    text(d,252,308,"CAS 7732-18-5",12,INK)
    return age(im)


@design
def ohaus():
    im,d=surface(490,294,SILVER)
    d.rectangle((31,41,461,44),fill=RED)
    d.rectangle((31,45,461,173),fill="#302933")
    text(d,382,24,"GUARDIAN 5000",15,INK,"italic")
    text(d,190,223,"Temp",14)
    text(d,276,224,"Speed",14)
    d.ellipse((4,199,28,223),fill=RED)
    d.line((5,221,27,203),fill=PAPER,width=3)
    text(d,19,235,"OHAUS",9,RED,"italic")
    return age(im)


@design
def meter():
    im,d=surface(312,196,"#39363a")
    d.rectangle((26,24,286,170),fill="#e8e3c8")
    d.arc((19,72,295,201),212,328,fill=INK,width=2)
    for a in np.linspace(-1.05,1.05,13):
        d.line((156+138*np.sin(a),137-68*np.cos(a),156+138*np.sin(a),145-68*np.cos(a)),
               fill=INK,width=2)
    d.line((156,162,117,64),fill=RED,width=3)
    text(d,156,118,"V",23,INK,"bold")
    return age(im)


@design
def mat():
    im,d=surface(672,448,"#747578")
    for step in (28,140):
        for x in range(0,672,step):
            d.line((x,0,x,447),fill=PAPER,width=1+step//100)
        for y in range(0,448,step):
            d.line((0,y,671,y),fill=PAPER,width=1+step//100)
    for x in range(17):
        text(d,7+28*x,441,str(x+1),9,PAPER)
    for k in (257,448):
        d.line((0,448,k,0),fill=PAPER)
    return age(im,67,.068)


@design
def dim():
    im,d=surface(354,298,"#cbc6ac")
    d.arc((83,46,271,234),133,412,INK,3)
    for i in range(13):
        a=i*.391-2.365
        d.line((177+99*np.sin(a),140-99*np.cos(a),
                177+114*np.sin(a),140-114*np.cos(a)),INK,width=2)
    text(d,86,245,"OFF",15,INK,"bold")
    text(d,262,245,"MAX",15,INK,"bold")
    return age(im)


@design
def airflow():
    im,d=surface(246,623)
    text(d,123,63,"Airflow Monitor",17,RED,"bold")
    d.rectangle((37,110,208,185),fill="#291c27")
    d.rectangle((33,239,211,398),fill="#adb8ba")
    for k,t in enumerate(("Normal","Caution","Alarm")):
        d.ellipse((49,266+k*35,59,276+k*35),fill="#433522")
        text(d,76,270+k*35,t,17,anchor="lm")
    for x in (73,168):
        d.rounded_rectangle((x-25,433,x+26,483),7,outline=INK,width=2)
    text(d,73,457,"◇",29)
    text(d,168,457,"×",23)
    text(d,125,572,"FEV-0128",26)
    return age(im)


@design
def service():
    im,d=surface(250,434)
    d.rectangle((1,1,247,43),fill=RED)
    text(d,124,23,"INSPECTION RECORD",16,PAPER,"bold")
    d.rectangle((1,79,247,117),fill=INK)
    text(d,124,97,"AIRFLOW",17,PAPER,"bold")
    for x in range(9,242,58):
        d.line((x,118,x,419),fill=INK)
    for i in range(13):
        d.line((9,119+25*i,240,119+25*i),fill=INK)
        if i<5:
            text(d,76,132+25*i,f"{2020+i}      {98+i}",13,"#71656e","italic")
            text(d,186,132+25*i,"✓",17,"#514863")
    return age(im)


@design
def sash_strip():
    im,d=surface(1504,40,INK)
    d.rectangle((6,4,1497,35),fill="#9cbe6b")
    d.rectangle((581,4,1183,35),fill="#f4d757")
    d.rectangle((1184,4,1498,35),fill="#b11d27")
    text(d,750,19,"CLOSE THE SASH     •     MORE SAFE, LESS ENERGY",24,INK,"bold")
    d.line((52,20,429,20),fill=INK,width=3)
    d.polygon(((36,20),(63,9),(63,32)),fill=INK)
    text(d,1336,18,"SETUP ONLY",22,PAPER,"bold")
    return age(im.rotate(90,expand=True))


def worktop(number):
    """Clouded phenolic resin, old beaker rings and wipe tracks near the airfoil."""
    from PIL import Image,ImageDraw
    rng=np.random.default_rng(827+number)
    w,h=896,592
    def field(scale):
        noise=rng.random((h//scale,w//scale)).astype("float32")
        return np.asarray(Image.fromarray(noise).resize((w,h),Image.Resampling.BICUBIC))
    noise=.5*field(58)+.25*field(24)+.13*field(7)+.12*field(2)
    v,u = np.mgrid[:h,:w]
    opacity=np.maximum(noise-.491,0.)*(.35+.53*(v/h))
    if number in (4,5):
        opacity+=np.clip(.72*(noise+.68*v/h-.784),0,.444)
    if number==2:
        # Patchy deposits around the cleaner's drain behind the airfoil.
        footprint=np.exp(-((u/w-.827)/.142)**4-((v/h-.84)/.41)**4)
        opacity+=np.clip((noise-.365)*2.431,0,.443)*footprint
    rgb=np.array([39.,36.,36.])+(noise[:,:,None]-.5)*23.
    rgb+=opacity[:,:,None]*np.array([139.,122.,111.])
    # Dried rings leave a light outer deposit and a darker center.
    for _ in range(23 if number>2 else 10):
        radius=rng.uniform(17,87)
        x,y=rng.uniform(17,w-13), rng.uniform(.47*h,1.09*h)
        dr=np.hypot(u-x,v-y)-radius-4*(noise-.5)
        amplitude=rng.uniform(.37,1.)*np.maximum(0.,noise-.24)
        ripple=70*np.exp(-((dr-1.5)*.78)**2)-42*np.exp(-(dr+.89)**2*.32)
        rgb+=(ripple*amplitude)[:,:,None]
    im=Image.fromarray(rgb.clip(4,244).astype("uint8"))
    d=ImageDraw.Draw(im,"RGBA")
    for _ in range(248):
        x,y=rng.uniform(0,w),rng.uniform(.352*h,h)
        d.line((x,y,x+rng.normal(0,26),y+rng.normal(0,3)),fill=(219,186,160,int(rng.integers(7,36))))
    return im


for i in range(1,6):
    register("worktop_"+str(i),worktop,i)
register("develop",small_label,PAPER,INK,["PR DEVELOP - DI WATER"])
register("mf319",small_label,PAPER,INK,["MF319"])


def residue(rgb, radius, deposits, seed):
    """Drying resist collects around a broken tide line and thins toward the middle."""
    from PIL import Image
    rng = np.random.default_rng(seed)
    h, w = rgb.shape[:2]
    for cx, cy, dx, dy, count in deposits:
        centers = rng.normal([cx, cy], [dx, dy], size=(count, 2))*[w, h]
        for x, y in centers:
            a = radius*np.clip(rng.lognormal(-.62, .839), .134, 3.57)
            b = a*rng.uniform(.515, 1.43)
            reach = int(1.7*max(a, b) + 2)
            x0, x1 = max(0, int(x)-reach), min(w, int(x)+reach)
            y0, y1 = max(0, int(y)-reach), min(h, int(y)+reach)
            if x1 <= x0 or y1 <= y0:
                continue
            u = np.arange(x0, x1)[None, :] - x
            v = np.arange(y0, y1)[:, None] - y
            t = rng.uniform(-np.pi, np.pi)
            s = (np.cos(t)*u - np.sin(t)*v)/a
            z = (np.cos(t)*v + np.sin(t)*u)/b
            angle = np.arctan2(z, s)
            grain = rng.normal(0., 1., angle.shape)
            distance = np.hypot(s, z)*(1. + .16*np.cos(3*angle) + .08*np.sin(5*angle + t))
            distance += .056*grain
            film = np.clip(.5 + (1. - distance)*a, 0., 1.)
            ridge = np.exp(-((.89-distance)/.165)**2)*(.5 + .21*np.cos(angle))
            pigment = rng.uniform(.09, .66) + ridge + .048*grain
            opacity = np.clip(pigment*film, 0., .941)[:, :, None]
            color = (138, 21, 14) if t < 1.35 else (193, 73, 23)
            region = rgb[y0:y1, x0:x1]
            region[:] = region*(1.-opacity) + color*opacity
    return Image.fromarray(rgb.astype("uint8"))


@design
def spin_control():
    """Restore the fine spray on the lower part of the photographed membrane."""
    from PIL import Image
    face = patch("spin_control").resize((976, 1472), Image.Resampling.LANCZOS)
    return residue(np.asarray(face, dtype="float32"), 2.9,
                   [(.378, .891, .219, .118, 246), (.937, .489, .041, .207, 187),
                    (.089, .521, .042, .318, 120)], seed=308)


@design
def lid_wear():
    """A few fine droplets and two diluted wipe trails beside the latch."""
    h, w = 316, 2144
    v, u = np.mgrid[:h, :w]
    u = u/w
    v = v/h
    stain = .149*np.exp(-((u - .567 + .005*np.sin(7*v))/.012)**2 - ((v-.631)/.307)**2)
    stain += .131*np.exp(-((u - .441 + .018*v)/.036)**2 - ((v-.787)/.111)**2)
    stain *= np.random.default_rng(71).uniform(.21, 1.42, (h,w))
    rgb = np.array([237, 234, 222]) - stain[:, :, None]*[56., 167., 212.]
    return residue(rgb, 2.14, [(.551, .688, .142, .229, 403), (.716, .731, .068, .12, 93)],
                   seed=307)


@design
def coater_wear():
    """Dried sprays around the rim, thumb marks and runoff either side of the latch."""
    from PIL import Image
    w,h=1980,664
    rng=np.random.default_rng(307)
    v,u=np.mgrid[:h,:w]
    u=u/w-.5
    v=v/h
    # Broad wiping marks with irregular pigment deposits caught in their edges.
    noise=np.zeros((h,w))
    for scale,strength in ((33,.12),(12,.23),(4,.20),(1,.13)):
        a=rng.normal(0,strength,(h//scale,w//scale)).astype("float32")
        noise+=np.asarray(Image.fromarray(a).resize((w,h),Image.Resampling.BICUBIC))
    opacity=.26*np.exp(-(u/.267)**2-((v-.108)/.086)**2)
    for x,y,rx,ry,power in (
        (-.055,.294,.021,.09,.62),(.048,.241,.028,.058,.56),
        (.057,.441,.008,.172,.82),(.087,.656,.02,.036,.39),
        (.153,.508,.036,.136,.43),(-.152,.122,.021,.051,.5),
        (.195,.183,.023,.048,.54),(.223,.198,.018,.048,.41),
        (-.333,.084,.023,.051,.58),(-.192,.047,.023,.028,.84),
    ):
        offset=(u-x+.0031*noise)/rx
        opacity+=power*np.exp(-offset**2-((v-y)/ry)**2)
    alpha=(opacity*(.89+noise)).clip(0.,.94)[:,:,None]
    rgb=(1-alpha)*np.array([237,234,222])+alpha*np.array([176,48,21])
    return residue(rgb,3.12,[(.495,.123,.295,.059,548),(.506,.224,.131,.239,663),
                             (.837,.045,.064,.036,264)],seed=311)


@design
def corning():
    im,d=surface(812,314,"#5f5954")
    d.rounded_rectangle((3,3,809,311),20,outline="#423a36",width=3)
    text(d,203,234,"CORNING",56,"#ed9e80")
    text(d,203,278,"PC-400D",26,PAPER)
    text(d,179,72,"POWER",20,PAPER)
    text(d,66,72,"⚠",34,PAPER)
    d.rectangle((441,122,593,190),fill="#421519",outline="#352317",width=4)
    text(d,518,159,"888",49,"#591f1c","mono")
    text(d,597,207,"°C",20,PAPER)
    d.arc((626,97,792,266),136,405,fill=PAPER,width=3)
    text(d,709,81,"Heat",21,PAPER)
    text(d,643,259,"Off",16,PAPER)
    rng=np.random.default_rng(316)
    for i in range(415):
        x=rng.normal(415,117)
        y=rng.normal(292,12)
        d.line((x,y,x+rng.uniform(-7,3),y-rng.uniform(1,3)),fill="#958777")
    return age(im,438,.138)


@design
def branson():
    im,d=surface(818,308,"#16202c")
    text(d,777,74,"BRANSON",68,PAPER,"bold","rm")
    text(d,769,211,"2200",143,"#dfc993","bold","rm")
    for y in range(118,273,11):
        d.line((14,y,805,y),fill="#1f2830",width=2)
    d.line((9,119,799,119),fill="#9b2520",width=3)
    d.rectangle((4,4,814,304),outline="#d5b895",width=5)
    return age(im,191)


@design
def develop_liner():
    """Uneven solvent tide marks spreading through an overlapping paper liner."""
    from PIL import Image, ImageDraw
    w,h=986,702
    rng=np.random.default_rng(260)
    y,x=np.mgrid[:h,:w]
    u,v=x/w,y/h
    a=rng.normal(size=(42,57)).astype('float32')
    variation=np.asarray(Image.fromarray(a).resize((w,h),Image.Resampling.BICUBIC))
    base=np.broadcast_to((238.,236.,221.),(h,w,3)).copy()
    for cx,cy,width,height,color,fade in (
        (.543,.824,.096,.137,(239,165,31),.87),
        (.521,.718,.048,.085,(217,43,17),.83),
        (.154,.722,.032,.074,(177,83,62),.34),
        (.764,.236,.106,.038,(169,132,91),.28),
    ):
        radius=np.hypot((u-cx)/width,(v-cy)/height)+.067*variation
        weight=fade*((.856+.041*variation)*np.clip(14*(.95-radius),0,1)
                     +.212*np.exp(-((radius-.87)/.04)**2))
        base+=np.clip(weight[:,:,None],0.,1.)*(color-base)
    base+=rng.normal(0.,5.,(h,w,1))
    im=Image.fromarray(base.clip(0,255).astype('uint8'))
    d=ImageDraw.Draw(im,"RGBA")
    for k in range(432):
        x,y=rng.normal((433,519),(192,75))
        a=rng.lognormal(.13,.72)
        d.ellipse((x-a,y-a,x+a,y+a),fill=(148,67,25,int(rng.integers(17,92))))
    return im


@design
def timer():
    im,d=surface(288,246)
    d.rectangle((11,32,278,235),fill="#777876")
    d.rectangle((56,47,229,219),fill="#a19f8d")
    for i in range(3):
        text(d,141,79+53*i,"00 00" if i==0 else "-- --",31,INK,"mono")
        for x in (36,252):
            d.ellipse((x-9,64+53*i,x+9,82+53*i),fill=PAPER)
    return age(im)


def cleaner(dark):
    from .litho_cleaners import COLUMNS
    w,h=960,388
    im,d=surface(w,h,"#171717" if dark else "#172543")
    d.rounded_rectangle((7,7,w-8,h-8),12,outline="#afafa9",width=2)
    if dark:
        text(d,135,52,"CREWORKS",34,PAPER,"bold")
        text(d,488,52,"DIGITAL ULTRASONIC CLEANER",24,PAPER,"bold",width=451)
    else:
        text(d,145,35,"V E V O R",27,PAPER,"bold")
        text(d,286,63,"DIGITAL ULTRASONIC CLEANER",25,PAPER)
    d.line((44,88,912,88),fill=SILVER,width=2)
    for j in range(2):
        x=774+j*91
        text(d,x,32,"OK" if j else "NO",14,SILVER)
        d.line([(x-37,43),(x-29,43),(x-19,72),(x+19,72),(x+29,43),(x+37,43)],fill=SILVER,width=3)
        if j:
            for i in range(4):
                d.line((x-16,51+i*5,x+16,51+i*5),fill=SILVER)
        else:
            text(d,x,57,"×",28,SILVER)
    heat,run=COLUMNS["creworks" if dark else "bath"]
    for i,cx in enumerate((heat,run)):
        x=w*(cx+.5)
        d.rounded_rectangle((x-86,109,x+86,172),4,fill="#190f16")
        text(d,x-42,188,"SET" if not i else "MINUTES",13,SILVER,"bold")
        text(d,x+42,188,"ACTUAL" if not i else "SECONDS",13,SILVER,"bold")
        text(d,x,344,"TEMP" if not i else "TIME",14,PAPER,"bold")
        text(d,x+(-110 if i else 110),188,"ON",14,PAPER)
    text(d,960*(.601+heat),123,"°C",14,SILVER)
    x=44 if dark else 658
    block=159 if dark else 224
    text(d,x+.5*block,214 if dark else 144,"⚠  WARNING",23,PAPER if dark else RED,"bold")
    copy=("FOR INDOOR USE ONLY","Do not run the tank dry.",
          "Check the liquid level before","using this equipment.",
          "Read the manual before use.")
    for i,line in enumerate(copy):
        text(d,x,(237+i*13) if dark else (187+i*28),line,
             12 if dark else 17,SILVER,anchor="lm",width=block)
    if not dark:
        d.rectangle((37,318,113,358),fill=PAPER)
        text(d,75,338,"ULTRASONIC",12,RED,"bold",width=73)
    return age(im,436,.046)


register("bath_panel",cleaner,False)
register("creworks",cleaner,True)


@design
def bath_warning():
    im,d=surface(306,192,"#dfbf57")
    d.rounded_rectangle((2,3,302,189),9,outline=INK,width=2)
    for i,(mark,title,note) in enumerate((("⚠","BEFORE OPERATION","Read the manual."),
                                         ("♨","HOT SURFACE","Avoid direct contact."),
                                         ("⊗","ELECTRICAL","Unplug before draining."))):
        y=33+i*62
        text(d,51,y,mark,43,INK)
        text(d,98,y-10,title,16,INK,"bold","lm",191)
        text(d,98,y+11,note,14,INK,"sans","lm",181)
    return age(im,196,.194)


@design
def six_inches():
    im,d=surface(475,204,"#eae0c2")
    d.rectangle((7,5,468,197),outline=INK,width=6)
    d.polygon(((237,15),(268,49),(250,49),(250,70),
               (224,70),(224,49),(207,49)),fill=INK)
    text(d,236,96,"Keep all work at least",40,INK)
    text(d,236,147,"6 inches inside hood",40,INK)
    return age(im,30,.11)


def glove_box(top):
    im,d=surface(732,286,"#f1eff1")
    red="#9b1425"
    d.polygon(((23,56),(57,11),(123,11),(148,56),(122,99),(47,99)),fill="#237491")
    text(d,84,42,"MED",24,PAPER,"bold")
    text(d,84,69,"PRIDE",20,PAPER,"bold")
    d.polygon(((603,12),(731,12),(731,51),(634,51)),fill=red)
    text(d,674,33,"Small",26,PAPER,"bold")
    y=222 if top else 142
    text(d,25,y,"Medical Examination",25,red,anchor="lm")
    text(d,24,y+33,"Nitrile Gloves",38,red,anchor="lm")
    if not top:
        text(d,24,211,"POWDER FREE    •    NON-STERILE",17,INK,anchor="lm")
        d.line((25,227,415,227),fill=red,width=2)
        text(d,25,242,"Single use. Latex free.",14,INK,anchor="lm")
    for j,word in enumerate(("100","S","✓","CE")):
        x=637-(j%2)*75
        y=206+j//2*47
        d.polygon(((x-32,y),(x-19,y-21),(x+18,y-21),
                   (x+31,y),(x+18,y+21),(x-19,y+21)),fill=red)
        text(d,x,y,word,15,PAPER,"bold")
    return scored_carton(im,124+int(top))


register("medpride",glove_box,False)
register("medpride_top",glove_box,True)


@design
def bath_liner():
    im,d=surface(683,660)
    rng=np.random.default_rng(2305)
    for i in range(190):
        x,y=rng.uniform([0,0],[683,660])
        a=min(9.,rng.lognormal(-.182,.943))
        d.ellipse((x-a,y-a,x+a,y+a),fill=rng.choice(["#b1a081","#dbcaab","#d1afa0"]))
    return age(im,142,.14)


@design
def filter_stock():
    im,d=surface(224,456)
    text(d,12,43,"3M",47,RED,"bold","lm")
    for i,line in enumerate(("Particulate Respirator","Respirador para partículas",
                              "Respirateur contre les","particules")):
        text(d,17,76+17*i,line,16,INK,"bold","lm",191)
    text(d,21,221,"N95",45,INK,"bold","lm")
    text(d,21,271,"10   Pack",19,INK,"sans","lm")
    for i in range(17):
        d.line((21,323+i*6,197-18*(i%4),323+i*6),fill=INK)
    return age(im)


@design
def vents():
    im,d=surface(548,335,"#e5e4dc")
    for x in range(10,502,76):
        for y in range(16,318,34):
            d.rounded_rectangle((x,y,x+45,y+7),3,fill="#bcbdb6")
            d.rounded_rectangle((x,y-2,x+44,y+4),3,fill="#d3d4cc")
            d.line((x+4,y-2,x+40,y-2),fill="#f2f3f3",width=1)
    return im


@design
def storage_rules():
    im,d=surface(466,361)
    for title,x,y,rows in (("Storage",23,31,["Keep in assigned", "cabinet or tray"]),
                            ("Flammables",247,31,["Store separately", "in this locker"]),
                            ("Labels",23,195,["Identify every jar","and bottle"]),
                            ("Waste",247,195,["Use a suitable", "labeled container"])):
        d.rectangle((x,y,x+201,y+134),outline=INK,width=2)
        text(d,x+96,y+21,title,18,INK,"bold")
        d.line((x+21,y+66,x+35,y+52,x+49,y+66,x+35,y+80,x+21,y+66),RED,width=3)
        text(d,x+35,y+66,"!",14,INK,"bold")
        for i,line in enumerate(rows):
            text(d,x+62,y+62+i*21,line,12,anchor="lm")
    return age(im)


register("soap",small_label,"#8b9750",PAPER,["HAND","SOAP"])
register("pull",small_label,"#afafa6",BLUE,["▾","▾","SHOWER","PULL","⬇"])
register("sink_sign",small_label,"#eee3c1",INK,["CAUTION","Use for hand washing"])


@design
def writer_notes():
    """An anonymized copy of the loose printed pages next to the housing."""
    im,d=surface(710,930,"#f4f1df")
    text(d,43,61,"MicroWriter ML3    /    Alignment notes",26,INK,"bold","lm")
    d.line((42,83,663,83),INK,1)
    for j,line in enumerate((
        "Place the substrate on a clean platen and center the patterned area.",
        "Confirm the selected objective and position of the registration marks.",
        "Use the camera view to check rotation about the alignment cross.",
    )):
        text(d,42,116+23*j,line,16,INK,anchor="lm",width=610)
    d.rectangle((167,222,548,469),fill="#843f2d")
    for j in range(12):
        for k in range(7):
            x,y=199+26*j,260+25*k
            d.rectangle((x,y,x+18,y+18),fill="#925347",outline="#dab995")
    d.line((326,336,401,336),fill=PAPER,width=3)
    d.line((364,298,364,377),fill=PAPER,width=3)
    text(d,360,492,"Fig. 4       Marker array and corrected writing window",16)
    text(d,43,563,"Verification",20,INK,"bold","lm")
    for j,line in enumerate((
        "Record the exposure parameters in the log book. Inspect the pattern",
        "against the alignment marks and enter any residual offset in the notes.",
        "Clear the platform and close the hatch after use.",
    )):
        text(d,42,611+24*j,line,16,INK,anchor="lm",width=610)
    for y in range(723,823,32):
        d.line((54,y,671,y),fill=SILVER)
    text(d,633,890,"4",15,INK)
    return age(im,824,.066)


@design
def fridge_warning():
    im,d=surface(548,261)
    d.rectangle((12,12,536,76),fill="#14487d")
    text(d,274,45,"N O T I C E",46,PAPER,"italic")
    d.ellipse((34,102,171,239),outline=RED,width=12)
    d.polygon(((68,131),(68,175),(90,175),(90,131)),fill=INK)
    d.line((77,165,77,207),fill=INK,width=8)
    for x in (75,83):
        d.line((x,131,x,157),fill=PAPER,width=4)
    d.polygon(((110,125),(140,125),(134,169),(124,176),(114,169)),fill=INK)
    d.line((125,169,125,201),fill=INK,width=5)
    d.line((115,202,135,202),fill=INK,width=4)
    d.line((54,128,151,218),fill=RED,width=12)
    for j,line in enumerate(("NO FOOD OR DRINK","FOR LABORATORY","USE ONLY")):
        text(d,358,135+35*j,line,23,INK,"bold")
    return age(im)


@design
def fridge_caution():
    im,d=surface(548,233)
    d.rectangle((12,12,536,72),fill=INK)
    text(d,274,44,"CAUTION",49,"#f3bc4b","bold")
    for j,line in enumerate(("UNSAFE","FOR STORAGE OF","FLAMMABLE","SOLVENTS")):
        text(d,272,97+32*j,line,29,INK,"bold")
    return age(im)


def veneer(writer):
    """Horizontal grain, with the exposed end of the writer bench flaked bare."""
    from PIL import Image,ImageDraw
    rng=np.random.default_rng(972+writer)
    w,h=(1305 if writer else 1750),1000
    def field(dx,dy):
        grid=rng.random((2+h//dy,2+w//dx)).astype("f")-.5
        return np.asarray(Image.fromarray(grid).resize((w,h),Image.Resampling.BICUBIC))
    grain=.44*field(396,6)+.43*field(124,2)+.13*field(11,1)
    mottling=.45*field(62,47)+.24*field(18,17)+.17*field(6,6)+.14*field(3,2)
    tone=[116,63,34] if writer else [86,68,39]
    grain_weight=1. if writer else .754
    rgb=tone+(grain_weight*grain+.486*mottling)[:,:,None]*[43,33,23]
    if writer:
        y,x=np.ogrid[:h,:w]
        wrist=np.exp(-.5*((x-135)**2/239**2+(y-862)**2/270**2))
        worn=np.clip(10*(.295*wrist+mottling+.057*grain-.302),0,1)
        rgb+=worn[:,:,None]*[39,34,25]
    im=Image.fromarray(rgb.clip(0,255).astype("uint8"))
    d=ImageDraw.Draw(im,"RGBA")
    for i in range(234):
        x,y=rng.uniform(1,w),rng.uniform(.516*h,h)
        dx=rng.normal(0,71 if i<94 else 34)
        dy=rng.normal(0,11)
        d.line((x,y,x+dx,y+dy),fill=(38,20,12,41))
        d.line((x,y+1,x+dx,y+dy+1),fill=(195,151,97,int(rng.integers(28,84))))
    if not writer:
        # Scratches where glass and power supplies slide across the grain.
        for x0,y0 in ((309,834),(824,621),(1430,492)):
            for j in range(175):
                x,y=rng.normal((x0,y0),(78,49))
                angle=rng.normal(-.47,.69)
                rad=rng.weibull(.693)*12
                dx,dy=np.cos(angle)*rad,np.sin(angle)*rad
                d.line((x,y,x+dx,y+dy),fill=(179,149,121,int(rng.integers(29,104))))
        for i in range(246):
            x,y=rng.normal((387,851),(144,88))
            size=min(2.7,rng.exponential(.637))
            d.ellipse((x,y,x+2*size,y+size),fill=(227,216,185,i%165+32))
    return im


register("writer_veneer",veneer,True)
register("desk_veneer",veneer,False)


@design
def blue_end():
    im,d=surface(355,280,"#203862")
    text(d,176,73,"KIMTECH SCIENCE",13,PAPER,"bold")
    text(d,176,122,"Kimwipes",39,PAPER,"italic")
    text(d,178,158,"Delicate Task Wipers",16,PAPER)
    d.rectangle((18,12,337,267),outline=SILVER,width=3)
    text(d,54,236,"140",17,PAPER,"bold")
    text(d,283,239,"34256",13,PAPER,"sans")
    return scored_carton(im,71)


@design
def cart_tray():
    """Moulded black plastic with a rubbed heel near the handle."""
    from PIL import Image,ImageDraw
    rng=np.random.default_rng(258)
    w,h=1080,608
    def field(scale):
        a=rng.random((2+h//scale,2+w//scale)).astype("f")
        return np.asarray(Image.fromarray(a).resize((w,h),Image.Resampling.BICUBIC))
    y,x=np.ogrid[:h,:w]
    heel=np.exp(-.5*((x-753)**2/103**2+(y-528)**2/56**2))
    noise=.163*field(64)+.197*field(19)+.374*field(4)+.266*field(2)
    white=np.clip(12*(.452*heel+noise-.919),0.,1.)
    gray=48+62*(noise-.5)+91*white
    im=Image.fromarray((gray[:,:,None]+[0,-2,-3]).clip(0,255).astype("uint8"))
    d=ImageDraw.Draw(im,"RGBA")
    for i in range(293):
        x,y=rng.uniform(27,w-28), rng.uniform(h*.147,h*.944)
        d.line((x,y,x+rng.normal(0,34),y+rng.normal(0,17)),
               fill=(192,169,128,int(rng.integers(9,71))))
    return im
