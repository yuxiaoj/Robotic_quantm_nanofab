"""Services, neighboring test equipment and storage in the two workrooms."""
import math
import random

from .cartons import shelf_mark
from .decals import decal
from .fabrication_pen import handwrite
from .fabrication_props import (
    FRONT, bolt, die_case, driver, hardware_box, label, marker, note, ring, shipping_box,
)
from .fabrication_stock import cartons


def wall_strip(r, x, y, z, plugged):
    """A bolted power strip. Return the cord end of each installed plug."""
    b = r.body('bench_outlets', (x, y, z))
    b.box((0, .022, 0), (.496, .044, .064), 'ivory', .002)
    b.box((0, -.0005, 0), (.48, .0014, .047), 'cream', .0008, collide=False)
    for xx in (-.232, .232):
        bolt(b, (xx, -.0016, 0), .0021, front=True)
    b.box((-.211, -.003, 0), (.017, .006, .028), 'black', .0012, collide=False)
    b.box((-.211, -.0068, 0), (.012, .005, .022), 'red', .001, collide=False)
    b.box((-.211, -.0094, .005), (.006, .0005, .0024), 'ledamber', collide=False)
    outlets = {}
    for i in range(8):
        xx = -.165 + .052*i
        b.box((xx, -.002, 0), (.038, .002, .033), 'white', .005, collide=False)
        for s in (-1, 1):
            b.box((xx+s*.00635, -.0032, .004), (.0018, .0006, .008),
                  'black', .0003, collide=False)
        b.cyl((xx, -.0032, -.007), .00245, .0005, 'black', rot=FRONT, collide=False)
        if i in plugged:
            b.box((xx, -.016, 0), (.028, .026, .028), 'rubber', .004)
            b.cyl((xx, -.036, 0), .006, .016, 'rubber', .001, FRONT, False)
            for dy in (.032, .035, .038, .041):
                b.cyl((xx, -dy, 0), .0066, .0017, 'plastic', .0003, FRONT, False)
            outlets[i] = b.point((xx, -.044, 0))
    return outlets


def into_outlet(tip):
    """Approach the front face of a molded wall plug along its boot."""
    return tip - (0, .025, 0), tip


def wallboard(r):
    """A magnetic notes board above the workstation with a pinned use log."""
    b = r.body('wallboard', (-1.03, r.bounds[3]-.014, .732))
    b.box((0, 0, 0), (.782, .025, .553), 'aluminum', .005)
    b.box((0, -.013, 0), (.754, .002, .522), 'white', .001, collide=False)
    b.box((0, -.043, -.273), (.61, .078, .007), 'silver', .002)
    b.box((0, -.081, -.268), (.61, .003, .015), 'silver', .001, collide=False)
    marker(r, 'board_pen', b.point((.175, -.044, -.2695)), -.09, 'fb_cobalt')
    if r.name == 'bonder':
        heading = 'Bonding'
        notes = ('25 µm   /   Al-Si', 'Check tail', 'A   to   B', 'Loop height ?')
    else:
        heading = 'Dry transfer'
        notes = ('20x     M Plan Apo', 'Check angle', 'Glass  +  chip', 'Vacuum port')
    label(b, heading, (.098, -.0143, .194), .025, 'fb_navy', 'hand')
    b.box((.10, -.0144, .163), (.281, .00024, .0025),
          'fb_navy', .0001, rot=(0, -.02, 0), collide=False)
    for i, text in enumerate(notes):
        label(b, text, (-.062+.016*(i%2), -.0143, .081-.053*i), .0137,
              'fb_ink' if i<2 else 'fb_oxblood', 'hand', 'LEFT')
    note(b, (.307, -.0144, .20), ['Order', 'spares'], .075, .0059)
    b.box((-.223, -.0147, .021), (.213, .00065, .283), 'paper', .00028, collide=False)
    for x in (-.309, -.144):
        b.cyl((x, -.020, .147), .0081, .010, 'blue', .0015, FRONT, False)
    label(b, 'INSTRUMENT LOG', (-.224, -.01512, .119), .008)
    label(b, 'Date           Start          End          Type',
          (-.223, -.01512, .091), .0047, 'fb_navy', 'mono')
    for i in range(12):
        b.box((-.222, -.0151, .083-.016*i), (.181, .00008, .00042), 'fb_cobalt', collide=False)
    for x in (-.312,-.266,-.220,-.174,-.132):
        b.box((x, -.01514, -.005), (.00042, .00008, .176), 'fb_cobalt', collide=False)
    for i, text in enumerate(('8 / 6        2:00         2:45         test',
                              '8 / 6        3:30         4:18         III',
                              '9 / 6        1:45         2:40       clean',
                              '10 / 6       9:05       11:15         B')):
        label(b, text, (-.225, -.01518, .074-i*.016), .0046, 'fb_ink', 'hand')
    # Flush surface wiring enters the bench's horizontal raceway.
    x = -.612
    z = .225 if r.name == 'bonder' else .192
    service = r.body('service_drop', (x, r.bounds[3]-.018, z))
    service.cyl((0, 0, (r.ceiling-z)/2), .011, r.ceiling-z, 'aluminum')
    for h in (.05, .43, 1.04, 1.41):
        service.cyl((0, 0, h), .013, .016, 'steel', .001, collide=False)
        service.box((0, .009, h), (.047, .014, .011), 'steel', .001, collide=False)
    service.box((0, .005, -.031), (.088, .037, .072), 'cream', .002)
    for x in (-.027, .027):
        bolt(service, (x, -.014, -.034), .002, front=True)


def perforations(body, x, y, trim):
    """Punched keyholes in the two-millimetre folded steel uprights."""
    vertices, faces = [], []
    n = 24
    for i in range(45):
        z = .053+.041*i
        start = len(vertices)
        for k in range(n):
            a = math.tau*k/n
            c, s = math.cos(a), math.sin(a)
            span = max(abs(c), abs(s))
            # Wide shoulder for the rivet head, narrower slot below it.
            hole = c*(.0035 if s<-.01 else .0056)
            vertices += [(x+.018*c/span, y-.001, z+.0205*s/span),
                         (x+hole, y-.001, z+.009*s),
                         (x+hole, y+.001, z+.009*s),
                         (x+.018*c/span, y+.001, z+.0205*s/span)]
            p, q = start+4*k, start+4*((k+1)%n)
            for j in range(3):
                faces.append((p+j,q+j,q+j+1,p+j+1))
    body.mesh(vertices, faces, trim)
    for base, top in ((0.,.0325), (1.8775,1.905)):
        body.box((x,y,.5*(base+top)), (.036,.002,top-base), trim, .0002, collide=False)
    for side in (-1,1):
        body.box((x+side*.018,y,.9525), (.0003,.00196,1.905), trim, .00012, collide=False)


def shelf(r, x, y, trim):
    """Perforated angle-iron uprights, folded beams and ply inserts."""
    b = r.body('stock_shelves', (x, y, r.floor))
    w, d, height = .917, .44, 1.905
    for sx in (-1, 1):
        for sy in (-1, 1):
            px, py = sx*w/2, sy*d/2
            b.box((px, py, height/2), (.036, .036, height), None)
            b.box((px + .017*sx, py, height/2), (.002, .035, height),
                  trim, .0004, collide=False)
            b.box((px, py, .012), (.050, .050, .024), 'plastic', .003, collide=False)
            perforations(b, px, py+.017*sy, trim)
    levels = (.119, .563, .96, 1.354, 1.87)
    for level in levels:
        b.box((0, 0, level-.008), (w-.01, d-.01, .016), 'wood', .001)
        for sy in (-1, 1):
            b.box((0, sy*d/2, level-.025), (w, .013, .047), trim, .0016)
            for sx in (-1, 1):
                b.box((sx*w*.48, sy*d/2, level-.025), (.036, .017, .056),
                      trim, .002, collide=False)
                if sy < 0:
                    bolt(b, (sx*w*.499, -.238, level-.021), .0052, front=True)
            b.box((0, sy*.225, level-.044), (w-.048, .008, .007), trim, .0015, collide=False)
        for sx in (-1, 1):
            b.box((sx*w/2, 0, level-.025), (.013, d, .047), trim, .0016)
    for x,level,text,angle in ((-.154,2,'HARDWARE',.017),(.226,3,'LEADS',-.062)):
        z = levels[level]-.021
        b.box((x,-.2266,z), (.083,.00016,.014), 'parcel_label', .00005,
              rot=(0,angle,0), collide=False)
        b.text(text,(x,-.22673,z),.0061,'black',(math.pi/2,angle,0),font='mono')

    contents = [
        (-.14, -.016, 0, .53, .36, .338, 'SPARE PARTS', .015),
        (.288, -.017, 0, .245, .336, .255, 'BRACKETS', -.024),
        (-.265, -.005, 1, .28, .322, .216, 'MECHANICAL', -.04),
        (.152, -.005, 1, .464, .342, .176, 'ALLOY', -.043),
        (.166, .000, 3, .460, .326, .318, 'CABLES', .01),
        (-.25, -.037, 3, .26, .277, .226, 'SUPPLIES', -.066),
        (-.192, .017, 4, .377, .33, .201, 'ELECTRICAL', -.065),
    ]
    reused = {'BRACKETS', 'SUPPLIES', 'ALLOY'}
    marks = {'SPARE PARTS': '1/4-20', 'CABLES': 'BNC + USB', 'ALLOY': 'ALLOY STOCK'}
    for i, (dx, dy, level, w, d, h, name, yaw) in enumerate(contents):
        box = shipping_box(r, 'stock_'+str(i), b.point((dx, dy, levels[level])),
                           (w, d, h), None if name in reused else name, yaw)
        if name in marks:
            shelf_mark(box, (w,d,h), marks[name], random.Random(name))
        elif name in reused:
            handwrite(box, name, .37*w/len(name), 'black',
                      lambda x,z: (x-.27*w,-.5*d-.00033,.518*h+z), tilt=.114)
    small_drawers(r, b.point((.208, -.015, levels[2])))
    carry_case(r, b.point((-.225, -.024, levels[2])))
    hardware_box(r, 'stock_bit_set', b.point((-.227, -.012, levels[2]+.109)), .088)
    cartons(r, b)


def carry_case(r, pos):
    b = r.body('hard_case', pos, rot=-.032, mass=2.16)
    b.box((0, 0, .0545), (.344, .279, .109), None)
    b.box((0, 0, .029), (.344, .279, .058), 'plastic', .012, collide=False)
    b.box((0, 0, .083), (.343, .278, .051), 'anodized', .013, collide=False)
    b.box((0, 0, .059), (.345, .280, .005), 'black', .0025, collide=False)
    for side in (-1, 1):
        b.box((side*.11, -.142, .058), (.026, .010, .048), 'charcoal', .0025, collide=False)
        b.box((side*.066, -.159, .05), (.014, .043, .012), 'black', .002)
    b.box((0, -.176, .05), (.13, .018, .026), 'black', .0036)
    b.box((-.078, 0, .1086), (.077, .025, .00025), 'fb_grid', collide=False)
    b.text('OPTICS', (-.078, 0, .10876), .0062, mat='black', font='bold')


def small_drawers(r, pos):
    """Portable organizer. Drawer fronts are fixed within its housing."""
    b = r.body('parts_drawers', pos, rot=.011, mass=3.2)
    b.box((0, 0, .135), (.38, .201, .27), 'plastic', .008)
    codes = ('M2', 'M3', 'M4', 'M5', 'M6')
    for i, code in enumerate(codes):
        for j in range(6):
            x, z = .072*(i-2), .029 + .042*j
            b.box((x, -.107, z), (.068, .015, .038), 'fb_plastic', .002, collide=False)
            b.box((x, -.117, z+.009), (.05, .016, .004), 'fb_plastic', .001, collide=False)
            b.box((x, -.115, z-.005), (.043, .0008, .013), 'paper', .00025, collide=False)
            label(b, code+' x '+str(4+j*2), (x, -.11545, z-.005), .0036, font='mono')


def scope(r, pos, yaw):
    """Bench oscilloscope with four BNC inputs and a luminous graticule."""
    b = r.body('oscilloscope', pos, yaw, mass=3.3)
    b.box((0, 0, .108), (.354, .16, .216), 'ivory', .016)
    b.box((0, -.081, .108), (.35, .022, .206), 'cream', .01)
    b.box((-.075, -.091, .128), (.182, .008, .125), 'plastic', .003, collide=False)
    decal(r,b,'scope_lcd',lambda u,v: (-.075+.169*u,-.09524,.128+.112*v),
          rough=.22,emission=1.93)
    label(b,'DSO 4104',(-.135,-.0923,.198),.0072,'fb_navy')
    label(b,'100 MHz     1 GSa/s    |    Digital Storage Oscilloscope',
          (-.051,-.0923,.198),.0031,'fb_navy')
    channel = ('yellow','blue','fb_oxblood','green')
    panels = [
        (.054,'VERTICAL','Position','Volts / Div',('1','2','3','4','Math','Ref')),
        (.094,'HORIZONTAL','Position','Time / Div',('Menu','Zero','Zoom','XY','Save','Print')),
        (.134,'TRIGGER','Level','Select',('Auto','Norm','Run','Single','Meas','Cursor')),
    ]
    for x,group,first,second,caps in panels:
        b.box((x,-.09213,.126),(.0375,.0003,.145),'ivory',.00014,collide=False)
        label(b,group,(x,-.09242,.192),.0034)
        for z,legend in ((.164,first),(.104,second)):
            label(b,legend,(x,-.09242,z+.0168),.0029)
            ring(b,(x,-.09249,z),.0137,.0133,.00038,'fb_navy',FRONT)
            # Finger flutes around a short-throw encoder.
            b.cyl((x,-.102,z),.011,.019,'ivory',.0013,FRONT)
            b.cyl((x,-.1111,z),.009,.003,'white',.0014,FRONT,False)
            for k in range(20):
                a = math.tau*k/20
                p = (x+.01066*math.cos(a),-.104,z+.01066*math.sin(a))
                b.cyl(p,.0007,.0126,'ivory',.0004,FRONT,False,n=12)
        for k,cap in enumerate(caps):
            z = (.142,.129,.074)[k//2]
            px = x + (.008 if k%2 else -.008)
            tint = channel[k] if cap.isdigit() else 'fb_navy'
            b.box((px,-.094,z),(.014,.005,.008),tint,.002,collide=False)
            label(b,cap,(px,-.09663,z),.0039 if cap.isdigit() else .0028,
                  'black' if cap=='1' else 'label')
    for j in range(6):
        b.box((.025,-.094,.091+j*.015),(.0115,.006,.009),'charcoal',.002,collide=False)
    for i,color in enumerate(channel):
        x = .024 + .04*i
        ring(b, (x, -.093, .034), .011, .009, .002, color, FRONT)
        ring(b, (x, -.101, .034), .0064, .0047, .017, 'chrome', FRONT)
        ring(b,(x,-.101,.034),.0044,.00127,.013,'white',FRONT)
        ring(b,(x,-.104,.034),.0013,.00066,.009,'brass',FRONT,segments=16)
        for side in (-1,1):
            b.cyl((x,-.104,.034+side*.0064),.001,.0023,'steel',.00023,collide=False,n=16)
        label(b, str(i+1), (x, -.0925, .051), .0045)
    label(b,'ALL INPUTS    1 MΩ  ||  15 pF       300 Vrms',(.09,-.09249,.018),.0026)
    b.cyl((-.138,-.096,.039),.009,.008,'fb_teal',.0011,FRONT,False)
    label(b,'POWER',(-.138,-.0924,.054),.0033)
    b.cyl((-.123,-.093,.039),.0015,.0025,'ledgreen',.0007,FRONT,False)
    b.box((-.098,-.0927,.039),(.014,.0018,.006),'silver',.0004,collide=False)
    b.box((-.098,-.09354,.039),(.013,.00036,.005),'black',.00016,collide=False)
    b.box((-.098,-.0938,.040),(.011,.0002,.0015),'fb_cobalt',collide=False)
    label(b,'USB',(-.098,-.0924,.047),.0027)
    for x in (-.046,-.024):
        b.box((x,-.093,.037),(.013,.0024,.011),'plastic',.0009,collide=False)
        ring(b,(x,-.096,.037),.004,.0029,.0008,'silver')
    label(b,'PROBE COMP     1 kHz',(-.035,-.0924,.049),.0028)
    for j in range(21):
        b.box((.177, -.063+j*.006, .115), (.00045, .0027, .106),
              'charcoal', .0002, collide=False)
    for x in (-.12, .12):
        b.box((x, .012, .229), (.018, .025, .045), 'ivory', .004)
    b.box((0, .012, .247), (.257, .032, .016), 'ivory', .005)
    return b


def generator(r, pos, yaw):
    b = r.body('signal_generator', pos, yaw, mass=2.73)
    b.box((0, 0, .057), (.225, .296, .114), 'ivory', .01)
    for side in (-1, 1):
        b.box((0, .14*side, .057), (.233, .02, .114), 'fb_navy', .003, collide=False)
    b.box((0, -.149, .055), (.217, .006, .104), 'cream', .003)
    b.box((-.045,-.152,.062),(.115,.002,.057),'plastic',.001,collide=False)
    decal(r,b,'generator_lcd',lambda u,v: (-.045+.108*u,-.15326,.062+.051*v),
          rough=.25,emission=1.29)
    label(b,'FG  2020',(-.084,-.1521,.096),.0056,'fb_navy')
    label(b,'20 MHz   FUNCTION GENERATOR',(-.026,-.1521,.096),.0032,'fb_navy')
    b.cyl((.078, -.162, .075), .016, .022, 'plastic', .001, FRONT)
    b.cyl((.078, -.173, .075), .014, .002, 'silver', .0004, FRONT, collide=False)
    b.cyl((.072,-.174,.068),.0039,.00035,'black',.00015,FRONT,False)
    ring(b,(.072,-.1744,.068),.004,.0036,.0006,'steel',FRONT)
    for i in (-1,1):
        x = .078+i*.008
        b.box((x,-.154,.048),(.012,.004,.0078),'fb_navy',.002,collide=False)
        label(b,'◀' if i<0 else '▶',(x,-.1561,.048),.0029,'label')
    ring(b, (.083, -.157, .023), .0064, .0047, .014, 'chrome', FRONT)
    label(b, 'OUTPUT', (.083, -.1521, .039), .003, 'black')
    b.box((.060,-.154,.023),(.011,.004,.0074),'fb_teal',.0018,collide=False)
    b.cyl((.060,-.153,.030),.0011,.0024,'ledgreen',.00052,FRONT,False)
    label(b,'On',(.060,-.1561,.023),.0027,'label')
    label(b,'50 Ω',(.099,-.1521,.024),.0026)
    for i in range(5):
        b.box((-.087+.021*i,-.154,.024),(.014,.004,.008),'fb_navy',.0017,collide=False)
    keypad = [('Mod','Trig','Run'), '789','456','123','−0.']
    for j,row in enumerate(keypad):
        for i,cap in enumerate(row):
            x,z = .022+i*.012,.082-j*.013
            b.box((x,-.155,z),(.0099,.006,.0088),'charcoal',.0018,collide=False)
            label(b,cap,(x,-.1581,z),.0029 if j==0 else .0039,'label')
    for side in (-1,1):
        for j in range(18):
            b.box((side*.1124,.023+j*.005,.058),(.0004,.002,.075),
                  'charcoal',.00018,collide=False)
    return b


def neighboring_bench(r):
    """Along the left wall, parallel to the aisle, facing into the room."""
    x = r.bounds[0] + .35
    b = r.body('test_bench', (x, -.763, -.075), rot=math.pi/2)
    b.box((0, 0, -.018), (1.64, .648, .036), None)
    b.box((0, 0, -.0187), (1.64, .648, .0346), 'wood', .003, collide=False)
    b.box((0, 0, -.0007), (1.635, .645, .0014), 'ivory', .0006, collide=False)
    height = b.pos[2] - r.floor
    for side in (-1, 1):
        b.box((side*.578, 0, -.045-height/2), (.446, .609, height-.09),
              'charcoal', .003)
        b.box((side*.578, 0, -.063), (.45, .604, .053), 'ivory', .002)
        for i in range(4):
            z = -.12-.161*i
            b.box((side*.578, -.309, z), (.440, .02, .156), 'ivory', .0025)
            b.box((side*.578, -.335, z+.031), (.188, .018, .015), 'steel', .005)
            for dx in (-.078,.078):
                b.rod((side*.578+dx, -.335, z+.031), (side*.578+dx, -.316, z+.031),
                      .006, 'steel', collide=False)
    # Utility cupboard mounted high enough to leave the display and handles clear.
    b.box((0, .159, .895), (1.50, .306, .60), 'ivory', .003)
    for i in range(4):
        edge = (i-1.5)*.375
        b.box((edge, .003, .884), (.372, .021, .57), 'cream', .002)
        hx = edge + (.149 if i%2==0 else -.149)
        b.rod((hx, -.044, .665), (hx, -.044, .785), .006, 'steel')
        for zz in (.667, .783):
            b.rod((hx, -.008, zz), (hx, -.044, zz), .005, 'steel', collide=False)
    # A loose lead terminates at two bodies which can both be lifted.
    first = generator(r, b.point((-.163, .025, 0)), math.pi/2-.016)
    second = scope(r, b.point((.195, .097, 0)), math.pi/2+.043)
    plugs = [(first, .083, -.164, .023), (second, .024, -.1095, .034)]
    ends = []
    for body, px, py, pz in plugs:
        body.cyl((px, py-.012, pz), .0074, .026, 'chrome', .001, FRONT, False)
        body.cyl((px, py-.027, pz), .0043, .018, 'rubber', .0007, FRONT, False)
        ends.append((body.point((px, py-.036, pz)),
                     body.point((px, py-.056, pz))))
    r.cable('coaxial_patch',
            [*ends[0], b.point((-.058, -.243, .014)), b.point((.025, -.272, .003)),
             b.point((.149, -.241, .003)), b.point((.208, -.130, .012)), *reversed(ends[1])],
            radius=.0026, start=first.name, end=second.name, step=.042,
            lock_start=True, lock_end=True, boot_step=.016)
    shipping_box(r, 'transit_case', b.point((-.546, .043, 0)),
                 (.365, .245, .205), 'CONNECTORS', math.pi/2+.017)
    hardware_box(r, 'test_probe_set', b.point((.58, .022, 0)), 1.40)
    marker(r, 'test_pen', b.point((.45, -.135, 0)), .91)
    die_case(r, 'test_chip_case', b.point((.652, -.199, 0)), 1.27)
    driver(r, 'bench_driver', b.point((-.476, -.202, 0)), .98)
