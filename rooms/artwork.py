"""Original lab labels and auxiliary readouts shared by both renderers."""
from functools import lru_cache
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .cartons import bar_spans
from .scene import ROOT


DESIGNS = {}


def design(render):
    DESIGNS['decal_'+render.__name__] = render
    return render


@design
def grid_paper():
    """Five-millimetre quadrille on a pocket notebook, with slotted punches."""
    page = Image.new("RGB", (1120,1560), "#fffaeb")
    d = ImageDraw.Draw(page)
    for x in range(60,1070,50):
        d.line((x,160,x,1510), fill="#adc2d3", width=2)
    for y in range(160,1511,50):
        d.line((60,y,1060,y), fill="#adc2d3", width=2)
    d.text((996,87), "47", font=face(32), fill="#505c79")
    for x in range(60,1061,100):
        d.rounded_rectangle((x-25,35,x+25,69), 6, fill="#6d6553")
        d.rounded_rectangle((x-21,38,x+21,65), 5, fill="#272628")
    return aging(page, 47, .076)


@lru_cache(maxsize=64)
def face(size, style='sans'):
    files = {'sans':'DejaVuSans.ttf', 'bold':'DejaVuSans-Bold.ttf',
             'mono':'DejaVuSansMono.ttf', 'italic':'DejaVuSans-BoldOblique.ttf'}
    return ImageFont.truetype(str(ROOT/'assets/fonts'/files[style]), size)


def aging(image, seed, amount=.11):
    """Yellowing, rubbed ink and small fibre flecks on older printed labels."""
    rng = np.random.default_rng(seed)
    height, width = image.height, image.width
    small = rng.uniform(.12,1.,(height//17+1,width//17+1)).astype('f')
    clouds = np.asarray(Image.fromarray(small).resize(image.size, Image.Resampling.BICUBIC))
    y,x = np.ogrid[:height,:width]
    edge = np.minimum(np.minimum(x,width-1-x),np.minimum(y,height-1-y))
    rubbed = np.exp(-edge/(.082*min(width,height)))*clouds
    grain = rng.random((height,width))
    wear = np.clip(amount*(.133*grain + np.maximum(clouds-.58,0.) + .66*rubbed),0,.6)
    rgb = np.asarray(image, dtype=float)
    rgb += ([118.,96.,66.]-rgb)*wear[:,:,None]
    rgb[grain > .997] = (171,141,105)
    return Image.fromarray(rgb.astype('uint8'))


def code39(draw, serial, box):
    x,y,right,bottom = box
    center = (right+x)/2
    for a,b in bar_spans(serial, right-x):
        draw.rectangle((round(center+a),y,round(center+b)-1,bottom), fill='#1d1b18')


@design
def wax_label():
    paper = Image.new('RGB', (1296,396), '#fffdf3')
    d = ImageDraw.Draw(paper)
    ink, blue = '#161a1d', '#162950'
    d.text((30,22), 'Mounting wax', ink, face(47,'bold'))
    d.rectangle((28,84,410,89), fill=blue)
    d.text((28,100),'Temporary bond',blue,face(34,'bold'))
    d.text((28,147),'Semiconductor grade',ink,face(29))
    d.text((28,220),'Net wt. 20 g', ink, face(38,'bold'))
    d.text((28,294),'Ref. MW-46-20', ink, face(25,'mono'))
    d.text((28,330),'Lot 18B    12/25',ink,face(25,'mono'))
    d.line((426,18,426,373), fill=ink, width=2)
    lines = ['Read SDS and product', 'information before use.', 'For temporary mounting',
             'of glass, silicon or metal.', 'Keep container closed.', 'Store in a cool, dry area.',
             'Avoid foreign material.', 'Retain the lot number', 'for traceability.',
             'For laboratory use only.']
    for j,line in enumerate(lines):
        d.text((456,15+j*36),line,ink,face(29,'bold' if j in (0,1,4,9) else 'sans'))
    d.text((907,52),'MW-46', blue,face(45,'bold'))
    code39(d, '046018', (908,127,1250,257))
    d.text((958,264),'*046018*', ink,face(35,'mono'))
    d.text((908,334),'20 g     REV   03',ink,face(25,'mono'))
    return aging(paper, 266)


@design
def camera_status():
    """Perspective-corrected LCD crop from the Axioskop photograph."""
    with Image.open(ROOT/'assets/microscopy/camera_status.png') as image:
        return image.convert('RGB')


@design
def marker_ink():
    """Print extracted from the silver marker on the Axioskop bench."""
    with Image.open(ROOT/'assets/microscopy/pen_mask.png') as mask:
        barrel = Image.new('RGB', mask.size, '#e1e2dc')
        ink = Image.new('RGB', mask.size, '#262026')
        return Image.composite(ink, barrel, mask)


@design
def marker():
    paper = Image.new('RGB',(1080,370),'#e1e2dc')
    d = ImageDraw.Draw(paper)
    ink = '#1e2123'
    d.text((117,92),'Permanent',ink,face(93,'italic'))
    d.text((128,221),'FINE  POINT   /   WATER  RESISTANT',ink,face(26,'bold'))
    d.arc((97,137,685,210),6,182,fill=ink,width=6)
    d.rounded_rectangle((790,115,965,235), radius=10, outline=ink, width=4)
    d.text((877,152),'FINE',ink,face(40,'bold'),anchor='mm')
    d.text((877,198),'0.5 mm',ink,face(32),anchor='mm')
    d.text((200,321),'REPLACE CAP FIRMLY     •     PERMANENT INK',ink,face(27))
    return aging(paper, 156)


@design
def tip_stock():
    paper = Image.new('RGB',(780,365),'#f6dc9e')
    d = ImageDraw.Draw(paper)
    d.text((33,8),'PRECISION  INSTRUMENTS', '#5e3928', face(38,'bold'))
    d.rectangle((30,65,744,68), '#513122')
    d.text((32,85),'Spare tips    •    set of 5', '#171818',face(45))
    code39(d,'433205',(32,170,490,293))
    d.text((151,311),'43320 5', '#171818',face(31,'mono'))
    d.text((519,181),'REF. 43', '#171818', face(33,'bold'))
    d.text((519,250),'LOT  32', '#171818', face(31,'mono'))
    return aging(paper, 451, .21)


@design
def film_end():
    """Arrow and stock size on the end of the open sealing-film dispenser."""
    paper = Image.new('RGB',(860,764),'#f5f2de')
    d = ImageDraw.Draw(paper)
    blue = '#083650'
    d.polygon([(55,233),(429,48),(805,233),(735,225),(735,264),
               (120,264),(120,224)],fill=blue)
    for y,text,sz in [(313,'Dispense Parafilm Through This Opening',32),
                      (354,'Keep protective paper backing in place',22),
                      (386,'until ready to use.',22), (508,'4 IN. X 125 FT.',63),
                      (575,'101.6 mm  ×  38.1 m',28)]:
        d.text((430,y),text,blue,face(sz,'bold'),anchor='mm')
    d.line((12,431,848,431), fill='#8f957f', width=5)
    d.text((38,680),'PM-996',blue,face(31,'bold'))
    code39(d,'996004',(498,639,804,726))
    return aging(paper,362,.13)


@design
def film_carton():
    paper = Image.new('RGB',(894,768),'#dbda5c')
    d = ImageDraw.Draw(paper)
    d.ellipse((45,23,839,740),fill='#fcfaf0')
    d.text((454,340),'M','#2583a9',face(478,'bold'),anchor='mm')
    d.text((449,325),'PARAFILM', '#071e39',face(119,'bold'),anchor='mm',
           stroke_width=3, stroke_fill='#fcfaf0')
    d.text((448,562),'LABORATORY FILM','#123159',face(40,'bold'),anchor='mm')
    d.text((452,629),'4 IN. × 125 FT.','#183852',face(30),anchor='mm')
    return aging(paper,266)


@design
def film_liner():
    paper = Image.new('RGB',(800,1185),'#fdfff9')
    d = ImageDraw.Draw(paper)
    blue = '#20366f'
    for col in range(2):
        for row in range(3):
            x, y = 200+400*col, 198+395*row
            d.rectangle((x-196,y-192,x+196,y+192),outline=blue,width=2)
            d.text((x,y-1),'M',blue,face(120,'bold'),anchor='mm')
            d.text((x,y-15),'PARAFILM',blue,face(52,'bold'),
                   anchor='mm',stroke_width=3,stroke_fill='#fdfff9')
            d.text((x,y+79),'LABORATORY FILM',blue,face(24),anchor='mm')
            d.text((x,y-112),'PM-996',blue,face(19),anchor='mm')
    return aging(paper,250,.036)


@design
def wire_lot():
    paper = Image.new('RGB',(591,333),'#fff3db')
    d = ImageDraw.Draw(paper)
    ink = '#161618'
    d.text((20,11),'AlSi1   •   BOND WIRE',ink,face(43,'bold'))
    d.line((18,72,570,72),fill=ink,width=4)
    for i,line in enumerate(('DIAM.   .001 in    25.4 µm','SPOOL   2 in     Al / Si 1%', 'BATCH   A06182   NO.   1370')):
        d.text((20,82+i*36),line,ink,face(28,'mono'))
    code39(d,'618201',(18,208,559,306))
    return aging(paper,267,.204)


@design
def nitrogen():
    white, green, black = '#fffdf3','#095339','#17191c'
    plate = Image.new('RGB',(1460,377),white)
    d = ImageDraw.Draw(plate)
    d.text((32,33),'NITROGEN',black,face(48,'bold'))
    d.text((32,93),'COMPRESSED',black,face(34,'bold'))
    d.text((35,167),'UN 1066',black,face(59,'bold'))
    code39(d,'1706141',(38,252,343,331))
    # Green Class 2.2 transport diamond with a cylinder silhouette.
    x,y = 558,188
    for size,fill in ((186,green),(176,white),(173,green)):
        d.polygon([(x,y-size),(x+size,y),(x,y+size),(x-size,y)],fill=fill)
    d.rounded_rectangle((494,120,620,144),radius=7,fill=white)
    d.rectangle((617,127,630,137),fill=white)
    for word,z,sz in [('NON-FLAMMABLE',176,23),('GAS',209,30),('2',297,36)]:
        d.text((x,z),word,white,face(sz,'bold'),anchor='mm')
    for j,line in enumerate(('WARNING', 'Contents under pressure.',
                             'Store cylinder secured in an upright position.',
                             'See product safety data sheet.')):
        d.text((786,48+j*52),line,black,face(42 if j==0 else 24,'bold'))
    d.line((791,271,1409,271),fill=black,width=3)
    d.text((790,294),'CGA 580   /   N₂         GAS      041',black,face(25,'mono'))
    return aging(plate,265,.23)


@design
def bottle_lot():
    paper = Image.new('RGB',(692,256),'#f9efe5')
    d = ImageDraw.Draw(paper)
    code39(d,'N1706141',(34,36,653,157))
    d.text((342,198),'N1 7061 41     N₂', '#201d19',face(49,'mono'),anchor='mm')
    return aging(paper,620,.33)


def gauge(limit):
    paper = Image.new('RGB',(540,540),'#faf4df')
    d = ImageDraw.Draw(paper)
    ink, accent = '#151819', '#ad2621'

    def point(angle, radius):
        phi = math.radians(angle)
        return (270+radius*math.sin(phi),270-radius*math.cos(phi))

    for i in range(101):
        a = -134+i*2.68
        length = 31 if i%10==0 else (18 if i%5==0 else 11)
        d.line((point(a,245),point(a,245-length)),fill=ink,width=4 if i%10==0 else 2)
        if i%10==0:
            d.text(point(a,171),str(limit*i//100),ink,face(34,'bold'),anchor='mm')
    # Pressure in psi follows the same angles as the outer bar scale.
    for j in range(20):
        psi = j*(200 if limit>100 else 10)
        if psi>limit*14.5:
            break
        a = -134+268*psi/(limit*14.5)
        d.line((point(a,141),point(a,129)),fill=accent,width=3)
        if j%5==0:
            d.text(point(a,97),str(psi),accent,face(20,'bold'),anchor='mm')
    for y,line,sz,color in [(327,'psi',23,accent),(371,'bar',40,ink),
                             (449,'EN 837-1',19,ink), (474,'CL  2.5',17,ink)]:
        d.text((270,y),line,color,face(sz,'bold'),anchor='mm')
    return aging(paper,481,.082)


@design
def delivery_gauge():
    return gauge(10)


@design
def tank_gauge():
    return gauge(250)


@design
def pump_motor():
    foil = Image.new('RGB',(552,620),'#d4d2cb')
    d = ImageDraw.Draw(foil)
    ink, accent = '#26262b','#662528'
    d.rounded_rectangle((7,6,544,614),radius=5,outline=ink,width=4)
    d.rectangle((10,9,541,142),accent)
    d.text((276,46),'DIAPHRAGM','#faf5da',face(47,'bold'),anchor='mm')
    d.text((276,108),'VACUUM  PUMP','#faf5da',face(39,'bold'),anchor='mm')
    for j,line in enumerate(('TYPE     MINI DC','S/N 0885039','CONT. DUTY', 'OIL FREE')):
        d.text((48,154+j*52),line,ink,face(37,'mono'))
    code39(d,'0885039',(49,380,500,465))
    d.line((28,481,522,481),ink,width=2)
    d.text((276,512),'Permanent magnet motor',ink,face(29),anchor='mm')
    d.text((276,569),'DC        +   RED      −    BLK',ink,face(27,'bold'),anchor='mm')
    return aging(foil,264,.24)


@design
def objective_id():
    label = Image.new('RGB',(1006,326),'#cfccc3')
    d = ImageDraw.Draw(label)
    ink = '#282322'
    d.text((502,47),'M   Plan   Apo',ink,face(55),anchor='mm')
    d.text((502,143),'20×  /  0.42',ink,face(72,'bold'),anchor='mm')
    d.text((502,251),'∞   /   0     WD 20',ink,face(44,'mono'),anchor='mm')
    d.text((66,282),'218142',ink,face(25,'mono'))
    d.text((875,47),'M  20',ink,face(28,'mono'))
    return aging(label,803,.056)


@design
def lens_wipes():
    paper = Image.new('RGB',(904,653),'#fdfbf1')
    d = ImageDraw.Draw(paper)
    green, pale = '#084738','#fefcf4'
    d.polygon([(0,0),(452,0),(814,321),(905,343),(905,480),(0,480)], fill=green)
    d.polygon([(406,0),(490,0),(766,241),(903,299),(903,331),(765,288)],fill='#68aa71')
    d.polygon([(534,0),(559,0),(773,216),(903,271),(903,288),(769,233)],fill=green)
    d.text((46,43),'EX-L   /   PROFESSIONAL',pale,face(30,'bold'))
    d.text((31,147),'Kimwipes',pale,face(121,'italic'))
    d.text((52,298),'Delicate Task Wipers',pale,face(56,'bold'))
    d.text((52,378),'Low lint     •     Single ply     •     White',pale,face(35))
    d.text((690,13),'280',green,face(65,'bold'))
    d.text((682,88),'WIPERS',green,face(31,'bold'))
    for j,line in enumerate(('4.4 × 8.4 in', '11.2 × 21.3 cm    •    REF   34155')):
        d.text((28,498+j*67),line,green,face(39 if j==0 else 25,'bold'))
    code39(d,'34155',(566,502,868,598))
    d.text((719,617),'034155',green,face(23,'mono'),anchor='mm')
    return aging(paper,232,.093)


@design
def esd_warning():
    sheet = Image.new('RGB',(772,429),'#ffc435')
    d = ImageDraw.Draw(sheet)
    ink = '#3c3022'
    d.rounded_rectangle((11,11,760,415),radius=11,width=5,outline=ink)
    # Static-sensitive package marking, rendered directly on the folded sticker.
    d.polygon([(123,48),(34,215),(217,215)], fill=ink)
    d.polygon([(121,75),(56,202),(195,202)], fill='#ffc435')
    d.polygon([(123,113),(91,159),(119,155),(113,192),(149,141),(121,145)],fill=ink)
    d.text((245,52),'ATTENTION',ink,face(70,'bold'))
    d.text((240,147),'Electrostatic sensitive devices',ink,face(32))
    d.line((42,244,726,244),fill=ink,width=4)
    d.text((386,277),'OBSERVE HANDLING PRECAUTIONS',ink,face(33,'bold'),anchor='mm')
    d.text((386,322),'Open only at a static-safe workstation',ink,face(29),anchor='mm')
    d.text((386,375),'SEMICONDUCTOR COMPONENTS',ink,face(24,'mono'),anchor='mm')
    return aging(sheet,329,.19)


@design
def scope_lcd():
    """Illustrative CH1 acquisition matching the 25 Hz source next to it."""
    lcd = Image.new('RGB',(1358,900),'#161b27')
    d = ImageDraw.Draw(lcd)
    pale, grid, yellow, cyan = '#d8eaff', '#525d6f', '#ffd347', '#70cfee'
    d.rectangle((56,87,1056,807), fill='#0b1019', outline='#63728c', width=2)
    for j in range(1,50):
        x = 56+20*j
        if j%5==0:
            d.line((x,87,x,807),grid)
        for y in (92,447,802):
            d.line((x,y-4,x,y+4),grid,width=2)
    for j in range(1,40):
        y = 87+18*j
        if j%5==0:
            d.line((56,y,1056,y),grid)
        for x in (61,556,1051):
            d.line((x-4,y,x+4,y),grid,width=2)
    # Ten 10 ms divisions span 2.5 periods. A 1 Vpp trace spans
    # four 250 mV divisions. Trigger at its rising zero crossing.
    x = np.arange(1001)
    amplitude = 180*np.sin((x-500)*math.pi/200)
    y = 447-amplitude+np.random.default_rng(84).normal(0,1.46,len(x))
    trace = list(zip(56+x,y))
    d.line(trace,'#634515',width=12)
    d.line(trace,yellow,width=5)
    d.polygon([(8,427),(35,427),(56,447),(35,467),(8,467)],yellow)
    d.text((23,445),'1','#181a30',face(29,'bold'), anchor='mm')
    d.rectangle((260,12,878,63),'#1a263e',outline=grid,width=2)
    d.line(list(zip(280+x*.553,38-amplitude*.108)),cyan,width=2)
    d.polygon([(545,76),(567,76),(556,92)],'#e8873f')
    d.polygon([(1057,447),(1076,436),(1076,458)],yellow)
    d.text((65,22),'Trig’d','#90e201',face(37,'bold'))
    d.text((941,22),'0.00 s','#e8873f',face(32,'mono'))
    d.text((1096,22),'MEASURE',pale,face(30,'bold'))
    rows = [('Source','CH 1'), ('Period','40.00 ms'), ('Freq','25.00 Hz'),
            ('Pk-Pk','1.01 V'), ('RMS','354 mV'), ('More','1 of 2')]
    for i,(key,value) in enumerate(rows):
        top = 87+120*i
        d.rounded_rectangle((1090,top,1345,top+113),radius=6,
                            fill='#22496c' if i==0 else '#242e43')
        d.text((1110,top+12),key,cyan,face(31,'bold'))
        d.text((1110,top+61),value,yellow if i<5 else pale,face(32,'mono'))
    for x,label,color in ((57,'1  250 mV',yellow),(342,'2  OFF','#597581'),
                          (557,'M  10.00 ms',pale),(923,'CH 1   DC   0.00 V',yellow)):
        d.text((x,835),label,color,face(34,'mono'))
    return lcd


@design
def generator_lcd():
    lcd = Image.new('RGB',(1080,510),'#a9d1cb')
    d = ImageDraw.Draw(lcd)
    ink, backlight = '#0f3b46', '#b5e3dc'
    d.rectangle((4,4,1076,89),ink)
    x = np.arange(193)
    d.line(list(zip(44+x,48-25*np.sin(x*math.tau/192))),backlight,width=7)
    d.text((288,17),'SINE          1        OUT',backlight,face(48,'mono'))
    d.text((543,198),'25.0000 Hz',ink,face(127,'mono'),anchor='mm')
    d.rectangle((15,292,1065,363),outline=ink,width=3)
    d.text((35,300),'1.00 Vpp    0.00 mV    0.0°    Hi Z',ink,face(47,'mono'))
    for i,label in enumerate(('Freq','Ampl','Offset','Phase','Load')):
        x = 18+210*i
        d.rectangle((x,419,x+198,493),ink if i==0 else backlight,outline=ink,width=4)
        d.text((x+99,455),label,backlight if i==0 else ink,face(42,'mono'),anchor='mm')
    return lcd


# Equipment inventory labels
@design
def pc_asset():
    paper = Image.new('RGB', (990, 372), '#f7f5dd')
    d = ImageDraw.Draw(paper)
    navy = '#263c5d'
    d.rectangle((10, 9, 977, 88), navy)
    d.text((26, 18), 'LAB EQUIPMENT', '#f4efe8', face(45, 'bold'))
    d.text((720, 22), 'COMPUTING', '#fbfbfc', face(36))
    code39(d, '2106456', (44, 107, 926, 269))
    d.text((49, 280), 'IMAGING      •      TAG     2106456', navy, face(39, 'mono'))
    return aging(paper, 218, .38)


@design
def core_badge():
    """Metallic processor badge on the replaceable front bezel."""
    paper = Image.new('RGB', (284, 334), '#a0b9d4')
    d = ImageDraw.Draw(paper)
    d.rounded_rectangle((7, 7, 275, 325), 17, '#12569b')
    d.polygon([(8,14), (259,9), (215,94), (8,210)], '#1e7daf')
    d.polygon([(140,325), (273,192), (273,317)], '#24437b')
    white = '#fbfbf9'
    d.arc((77, 46, 193, 110), 3, 358, white, 5)
    d.text((134, 77), 'intel', white, face(30, 'bold'), anchor='mm')
    d.text((142, 170), 'CORE  i7', white, face(47, 'bold'), anchor='mm')
    d.text((142, 239), 'inside', white, face(32), anchor='mm')
    return aging(paper, 302, .08)


@design
def panel_service():
    paper = Image.new('RGB', (1314, 488), '#302f2b')
    d = ImageDraw.Draw(paper)
    pale = '#c9c8bd'
    d.text((39, 20), 'LCD  MONITOR', pale, face(48, 'bold'))
    d.text((509, 28), 'MONITEUR  LCD', pale, face(42))
    d.line((32, 88, 1279, 88), pale, 4)
    for i, row in enumerate(('INPUT        100–240 V ~   1.5 A   50 / 60 Hz',
                             'For indoor use only. Use a grounded outlet.',
                             'CAUTION    Risk of electric shock. Do not open.',
                             'ATTENTION  Risque de choc électrique.')):
        d.text((43, 111+57*i), row, pale, face(24, 'mono'))
    d.rounded_rectangle((779, 129, 1257, 303), 5, '#e5e4d6')
    code39(d, '073260', (797, 148, 1238, 241))
    d.text((813, 254), 'REV. A01   SN 073260', '#2c2822', face(29, 'mono'))
    d.text((43, 368), '▣     IPX0      CE', pale, face(54))
    d.text((649, 398), 'Information Technology Equipment', pale, face(29))
    return aging(paper, 209)


# Reference sheets on the optical lab noticeboard
@design
def board_cork():
    """Pressed cork granules, with small scars left by removed pins."""
    rng = np.random.default_rng(214)
    grain = rng.normal(0,9,(896,1280))
    for scale, contrast in ((3,17), (9,6), (82,4)):
        chips = rng.normal(0,contrast,(896//scale,1280//scale)).astype("f")
        grain += np.asarray(Image.fromarray(chips).resize((1280,896),Image.Resampling.BICUBIC))
    pixels = (179,128,82) + np.rint(grain[:,:,None]/5)*(5.7,5.,3.8)
    im = Image.fromarray(pixels.clip(0,255).astype("uint8"))
    d = ImageDraw.Draw(im)
    for x,y in rng.uniform((22,19),(1260,872),(88,2)):
        d.ellipse((x-1,y,x+1,y+2),"#4c3227")
    return im


@design
def optics_check_sheet():
    im = Image.new("RGB", (864,1116), "#fafaf6")
    d = ImageDraw.Draw(im)
    ink = "#313343"
    d.text((58,78), "WEEKLY CHILLER CHECK", ink, face(30,"bold"))
    d.text((58,137), "Laser cooling loop           /           19.5 °C set point", ink, face(19))
    columns = [54,173,295,419,587,812]
    d.rectangle((54,187,812,240), fill=ink)
    for j,title in enumerate(("Date","Temp °C","Level","Strainer","Comments")):
        d.text((columns[j]+9,202),title,"#ffffff",face(17,"bold"))
    for x in columns:
        d.line((x,237,x,945),ink,2)
    for y in range(237,946,59):
        d.line((54,y,812,y),ink,2)
    rng = np.random.default_rng(94)
    dates = ("5/02","5/09","5/16","5/23","5/31","6/06","6/13")
    for j,date in enumerate(dates):
        y = 267+59*j
        pen = "#324a79" if j%3 else "#282824"
        d.text((78,y-11),date,pen,face(21,"italic"))
        d.text((206,y-13),str(round(rng.uniform(19.2,19.7),1)),pen,face(20,"italic"))
        for x in (357,490):
            u = x+rng.integers(-19,19)
            d.line(((u-12,y+1),(u-3,y+13),(u+22,y-rng.integers(11,32))),pen,3)
    d.text((613,370),"Topped up","#324a79",face(20,"italic"))
    d.text((607,546),"Rinsed mesh","#324a79",face(20,"italic"))
    d.text((58,980), "Record service dates and parts in the maintenance log.", ink, face(17))
    return aging(im, 112, .049)


@design
def lamp_chart():
    im = Image.new("RGB", (840,1188), "#fff5d8")
    d = ImageDraw.Draw(im)
    ink = "#292929"
    d.text((69,76), "Spectrometer reference lines", ink, face(27,"bold"))
    d.line((67,123,768,123),ink,3)
    d.text((69,142), "Selected lines of the calibration lamps in air", ink, face(18))
    lines = {"Hg I": (404.66,435.83,546.07,576.96,579.07),
             "Ne I": (585.25,588.19,594.48,603.00,607.43,614.31,626.65,
                      633.44,638.30,640.22,650.65,659.90,667.83,692.95)}
    def px(nm):
        return 141+2*(nm-400)
    for j,(lamp,values) in enumerate(lines.items()):
        y = 233+73*j
        d.text((69,y), lamp, ink, face(19))
        d.rectangle((138,y-17,747,y+37),fill="#242427")
        for nm in values:
            hue = "#ff7a45" if nm>580 else "#ffec85" if nm>480 else "#a6b6fe"
            d.line((px(nm),y-12,px(nm),y+33),"#78e09c" if nm==546.07 else hue,3)
    for nm in range(400,701,50):
        d.text((px(nm),363),str(nm),ink,face(16),anchor="mt")
    d.text((440,396),"Wavelength (nm)",ink,face(18),anchor="mt")
    for x,(lamp,values) in zip((74,434),lines.items()):
        d.text((x+2,480), lamp, ink, face(24,"bold"))
        d.text((x+188,490), "nm        eV", ink, face(17,"mono"))
        d.line((x,526,x+313,526),ink,2)
        for j,nm in enumerate(values):
            y = 535+33*j
            if nm in (435.83,546.07,640.22):
                d.rectangle((x+118,y,x+311,y+28),"#efdf56")
            d.text((x+144,y),f"{nm:.2f}   {1239.842/nm:.3f}",ink,face(19,"mono"))
    d.line((70,1028,765,1028),ink,2)
    d.text((73,1041),"Photon energies are approximate.",ink,face(19))
    return aging(im, 463, .138)


@design
def filter_scan():
    im = Image.new("RGB", (1116,864), "#fcfcfb")
    d = ImageDraw.Draw(im)
    ink = "#292a2e"
    d.text((545,77),"BP 700/40     ·     Angle of incidence",ink,face(30),anchor="mt")
    d.text((103,138),"Transmission (%)",ink,face(20))
    d.rectangle((104,180,984,680),outline=ink,width=3)
    for j in range(11):
        x = 104+88*j
        d.line((x,680,x,670),ink,2)
        d.text((x,692),str(640+j*10),ink,face(19),anchor="mt")
    for j in range(6):
        y = 680-100*j
        d.line((106,y,982,y),"#c2c1ba",1)
        d.text((90,y),str(20*j),ink,face(19),anchor="rm")
    d.text((542,728),"Wavelength (nm)",ink,face(23),anchor="mt")
    wave = np.linspace(640,740,820)
    for j,(angle,color) in enumerate(((0,"#1e4479"), (15,"#d33526"), (30,"#347852"))):
        center = 700*np.sqrt(1-(np.sin(np.deg2rad(angle))/1.87)**2)
        offset = wave-center
        peak = 95-j+1.1*np.sin(offset*1.51)
        transmission = peak / (1+np.exp((abs(offset)-20)/(.9+.6*j)))
        d.line(list(zip(104+8.8*(wave-640),678-4.96*transmission)),color,5)
        d.line((875,248+j*40,911,248+j*40),color,4)
        d.text((929,248+j*40),f"{angle}°",ink,face(19),anchor="lm")
    d.text((102,799),"B27 / 07          0.5 nm bandpass          unpolarized",ink,face(15,"mono"))
    return aging(im, 388, .045)


@design
def fiber_face():
    """Illustrative inspection print of a 50/125 µm multimode fiber end."""
    rng = np.random.default_rng(231)
    y,x = np.mgrid[:492,:732]
    radius = np.hypot(x-346,y-227)
    gray = 24 + 67*np.exp(-(radius/198)**56)
    gray += 70*np.exp(-((radius-204)/4)**2) + 51*np.exp(-((radius-197)/2)**2)
    grain = rng.normal(0,1,(74,108)).astype("f")
    speckle = np.asarray(Image.fromarray(grain).resize((732,492),Image.Resampling.BICUBIC))
    gray += (96 + 34*speckle)*np.exp(-(radius/81)**24)
    gray += rng.normal(0,6,radius.shape) + (.6*x-y)*.04
    pixels = gray[:,:,None]*(.91,.97,1.075)
    im = Image.new("RGB", (800,604), "#fffdf8")
    im.paste(Image.fromarray(pixels.clip(0,255).astype("uint8")), (34,33))
    d = ImageDraw.Draw(im)
    d.line((640,483,704,483),"white",5)
    d.text((672,455),"20 µm","white",face(17),anchor="mt")
    d.text((35,541),"FC/PC        50/125 µm                 tip_004.tif","#2c2926",face(21,"mono"))
    return aging(im, 68, .08)
