"""Loose hardware shared by the dry transfer and wire bonding benches.

Prop positions refer to the support surface. Each loose item has its own
rigid body. Fine print, threads and coatings follow that body.
"""
import math

from .cartons import shipping_box
from .decals import decal
from .fabrication_pen import STROKES, handwrite
from .scene import rotation

__all__ = [
    "FRONT", "AXIS_X", "DESK", "palette", "bolt", "ring", "elbow_plug",
    "path_strip", "label", "die_case", "petri", "spool", "hex_key", "driver",
    "marker", "vial", "tape_roll", "hardware_box", "shipping_box", "note", "reminder",
]

FRONT = (math.pi / 2, 0, 0)
AXIS_X = (0, math.pi / 2, 0)
DESK = -.001


def palette(r):
    r.material('fb_plate', '#a69f91', metal=.83, rough=.405, style='steel')
    r.material('fb_aluminum', '#dcdbd6', metal=.67, rough=.44, style='steel')
    r.material('fb_board', '#a2a19e', metal=.96, rough=.35, style='steel')
    r.material('fb_powder', '#e5dfc9', metal=.06, rough=.49, style='powder')
    r.material('fb_aged_ball', '#ead593', rough=.31)
    r.material('fb_meter', '#8a981d', rough=.26, emission=.14)
    r.material('fb_oxblood', '#751b23', rough=.42)
    r.material('fb_cable_red', '#943519', rough=.42, style='rubber')
    r.material('fb_cable_ivory', '#e8dec7', rough=.54, style='cloth')
    r.material('fb_braid', '#252423', rough=.38, style='cloth')
    r.material('fb_teal', '#31584d', rough=.53, style='powder')
    r.material('fb_navy', '#26416b', rough=.35)
    r.material('fb_cobalt', '#4866a7', rough=.40)
    r.material('fb_postit', '#efc2c4', rough=.75, style='paper')
    r.material('fb_grid', '#b1ccda', rough=.76, style='paper')
    r.material('fb_ink', '#454480', rough=.49)
    r.material('fb_mustard', '#916637', rough=.60)
    r.material('fb_esd', '#477dab', rough=.50, style='rubber')
    r.material('fb_bottle', '#31584d', rough=.45, style='powder')
    r.material('fb_vacuum_hose', '#b5c1ff', rough=.15, style='glass', transmission=.68)
    r.material('fb_vial', '#71330f', rough=.16, style='glass', transmission=.57)
    r.material('fb_tape', '#d0b172', rough=.33, transmission=.20)
    r.material('fb_plastic', '#c9d5dc', rough=.25, transmission=.62)
    r.material('fb_torn_film', '#c9cbc4', rough=.21, style='foil', transmission=.80)
    r.material('fb_old_patch', '#68594a', rough=.38, style='foil', transmission=.26)
    r.material('fb_kraft', '#a5794b', rough=.65, style='cardboard')
    r.material('fb_foam', '#25252a', rough=.80, style='rubber')
    r.material('fb_screen', '#102130', rough=.23, emission=.20)


def bolt(b, pos, radius, front=False, dark=False):
    """Socket head above a face, with a low glint around the hex recess."""
    x, y, z = pos
    rot = FRONT if front else 0
    b.cyl(pos, radius, .75 * radius, 'anodized' if dark else 'chrome',
          bevel=.13 * radius, rot=rot, collide=False, n=24)
    depth = .40 * radius
    top = (x, y - depth, z) if front else (x, y, z + depth)
    b.cyl(top, radius * .48, .06 * radius, 'black',
          rot=rot, collide=False, n=6)


def ring(b, center, outer, inner, height, mat, rot=0, segments=48):
    half = height / 2
    b.lathe(center, [(outer, -half), (outer, half),
                     (inner, half), (inner, -half)], mat, rot=rot, n=segments)


def elbow_plug(body, socket, tilt, *, mains=False, side=None):
    """Fit a right-angle adapter and return its pivot.

    For a locked cable, request the start or end pair of route points.
    They put the jacket at the end of the ribbed boot, in line with it.
    """
    if side not in (None, 'start', 'end'):
        raise ValueError('Expected start or end for the cable terminal')
    x, y, z = socket
    if mains:
        body.box((x, y-.006, z), (.028, .003, .020), 'black', .001, collide=False)
    width, depth = (.022, .017) if mains else (.015, .012)
    body.box((x, y+.001, z+.002), (width, depth, depth), 'rubber',
             .0018, collide=False)
    profile = [(0, -.0105), (.0038, -.0105), (.0041, -.0102)]
    for i in range(4):
        h = -.010 + i*.0018
        radius = .00415 + i*.00017
        profile.extend([(radius, h), (radius+.00037, h+.00026),
                        (radius+.00037, h+.001), (radius, h+.00128)])
    profile.extend([(.0048, 0.), (0, 0.)])
    angle = (.14, -tilt, 0.)
    body.lathe(socket, profile, 'plastic', rot=angle, n=24)
    if side is None:
        return body.point(socket)
    outward = -rotation(angle)[:, 2]
    tip = body.point(socket + .0104*outward)
    bend = body.point(socket + .032*outward)
    return (tip, bend) if side == 'start' else (bend, tip)


def path_strip(b, points, width, mat):
    """Thin XY strip for ink and plotting traces. Offset widths at joins."""
    vertices, faces = [], []
    for i, (x, y, z) in enumerate(points):
        before = points[max(i - 1, 0)]
        after = points[min(i + 1, len(points) - 1)]
        dx, dy = after[0] - before[0], after[1] - before[1]
        half = width / (2 * max(math.hypot(dx, dy), 1e-10))
        vertices.extend([(x + half*dy, y - half*dx, z),
                         (x - half*dy, y + half*dx, z)])
        if i:
            j = 2*i
            faces.append((j - 2, j, j + 1, j - 1))
    b.mesh(vertices, faces, mat)


def label(b, text, pos, size, fg='black', font='bold', align='CENTER'):
    b.text(text, pos, size, mat=fg, rot=FRONT, font=font, align=align)


def die_case(r, name, pos, yaw, printed=False):
    """Classic clear flip-top membrane box and a spare chip in black foam."""
    b = r.body(name, pos, rot=yaw, mass=.014)
    b.box((0, 0, .006), (.048, .048, .012), None)
    b.box((0, 0, .004), (.047, .047, .008), 'black', .0018, collide=False)
    b.box((0, 0, .0078), (.042, .042, .0013), 'fb_foam', .00052, collide=False)
    silicon = r.material('fb_silicon', '#3c3547', metal=.84, rough=.18,style='flat')
    b.box((0, 0, .00866), (.009, .009, .00042), silicon, .000036, collide=False)
    # The contact pattern sits on the die rather than the outside of the lid.
    for i in range(9):
        y = (i-4)*.00089
        for s in (-1,1):
            b.box((s*.0036,y,.008881), (.00082,.00064,.000018), 'brass', collide=False)
            path_strip(b, [(s*.0036,y,.008893),(s*.0032,y,.008893),
                           (s*.0011,y*.36,.008893),(s*.00024,y*.36,.008893)],
                       .00021, 'brass')
    b.box((0,0,.008894),(.00018,.00272,.000024),'silver',collide=False)
    # A thin lid rather than a solid glass cube keeps the sample legible.
    b.box((0, 0, .0114), (.048, .048, .0012), 'acrylic', .0006, collide=False)
    for side in (-1, 1):
        b.box((0, side*.0235, .0093), (.046, .001, .003), 'acrylic', .0003, collide=False)
        b.box((side*.0235, 0, .0093), (.001, .048, .003), 'acrylic', .0003, collide=False)
    b.cyl((0, .023, .007), .0017, .039, 'acrylic', rot=AXIS_X, collide=False)
    b.box((0, -.024, .007), (.009, .0015, .005), 'acrylic', .0005, collide=False)
    for side in (-1,1):
        b.cyl((side*.016,.0229,.00672),.00197,.005,'plastic',.00045,AXIS_X,False)
        b.box((side*.0236,0,.006),(.00093,.046,.00082),'plastic',.00022,collide=False)
    if printed:
        b.box((0, .015, .0121), (.033, .009, .00018), 'paper', .00008, rot=-.045,collide=False)
        handwrite(b,'B3  12/4',.00398,'fb_ink',lambda u,v: (u,.015+v,.01223),tilt=-.047)


def petri(r, name, pos, yaw=0, marking='', radius=.044):
    """Open dish with a load-bearing bottom and twelve wall contacts."""
    b = r.body(name, pos, rot=yaw, mass=.021)
    inner = radius - .0018
    b.lathe((0, 0, 0), [
        (0, .0004), (inner, .0004), (inner+.00028, .00012),
        (radius-.0007, .00012), (radius-.0002, .00035), (radius, .0008),
        (radius, .0129), (radius-.0003, .0138),
        (radius-.0006, .0142), (inner+.0003, .0142), (inner, .0139),
        (inner, .0034), (inner-.0002, .0025), (inner-.0007, .00167),
        (inner-.0014, .0015), (inner-.0016, .0015), (0, .0015)
    ], 'acrylic', n=72)
    b.cyl((0, 0, .00075), radius, .0015, None)
    reach = (radius+inner)/2
    for i in range(12):
        t = i * math.tau / 12
        b.box((reach*math.cos(t), reach*math.sin(t), .0077),
              (.0018, 2*reach*math.tan(math.pi/12), .0124), None, rot=t)
    if marking:
        title = marking if marking.startswith('Si ') else marking.upper()
        if all(c in STROKES or c==' ' for c in title):
            handwrite(b, title, .0061, 'black', lambda u,v: (u,.023+v,.00157), tilt=-.164)
        else:
            b.text(marking, (0,.023,.00157), .005, 'black', rot=-.164, font='hand')
        handwrite(b, '12 / 9', .0041, 'fb_ink', lambda u,v: (.006+u,.013+v,.00158), tilt=-.079)


def spool(r, name, pos, material='copper', flange='fb_cobalt', yaw=0):
    b = r.body(name, pos, rot=yaw, mass=.052)
    height = .054
    copper = material=='copper'
    if copper:
        material = r.material('fb_enamel','#9b4630',metal=.86,rough=.22,style='steel')
        if flange=='fb_cobalt':
            flange = r.material('fb_bobbin','#2a51a7',rough=.31)
    for z in (.0014, height-.0014):
        ring(b, (0, 0, z), .0265, .0095, .0028, flange)
        ring(b, (0, 0, z), .0267, .0258, .0026, flange)
        b.cyl((0, 0, z), .0267, .0028, None)
    ring(b, (0, 0, .027), .0113, .0095, .0485, flange)
    b.cyl((0, 0, .027), .0146, .048, None)
    profile = [(.0114,.003)]
    for i in range(88):
        t = i/88
        y = .0032 + .0379*t
        radius = .01321 + .00053*math.sin(i*.17) + .00024*math.sin(i*2.8) - .0015*t**4
        profile.extend([(radius,y),(radius+.00031,y+.00021)])
    profile.append((.0114,.041))
    b.lathe((0, 0, 0), profile, material, n=48)
    if copper:
        # Raised diagonal windings and the loose return loop seen in photo 266.
        vertices, faces = [], []
        n = 6
        for j in range(513):
            u = j/512
            theta = math.tau*10.4*u
            z = .027-.012*math.cos(math.tau*2.63*u+.7*math.sin(9*u))
            loose = math.exp(-((u-.920)/.036)**2)
            rad = .01423-.0014*(z/.04)**4+.006*loose
            for k in range(n):
                phi = math.tau*k/n
                rho = rad + .00020*math.cos(phi)
                vertices.append((rho*math.cos(theta),rho*math.sin(theta),
                                 z+.002*loose+.00020*math.sin(phi)))
                if j:
                    p, q = n*j+k, n*j+(k+1)%n
                    faces.append((p-n,p,q,q-n))
        b.mesh(vertices,faces,material,smooth=True)
    return b


def hex_key(r, name, pos, yaw, length=.058):
    b = r.body(name, pos, rot=yaw, mass=.006)
    rod = .0018
    b.box((0, 0, rod), (length, .0032, .0036), None)
    b.box((.5*length, .011, rod), (.0032, .022, .0036), None)
    b.rod((-.5*length, 0, rod), (.5*length, 0, rod), rod, 'anodized', False, n=6)
    b.rod((.5*length, 0, rod), (.5*length, .022, rod), rod, 'anodized', False, n=6)
    b.sphere((.5*length, 0, rod), rod, 'anodized', collide=False)


def driver(r, name, pos, yaw, color='fb_oxblood', grip='rubber'):
    """Moulded driver with a ribbed, waisted grip and rotating end cap."""
    b = r.body(name, pos, rot=yaw, mass=.032)
    z = .008
    b.box((-.027, 0, z), (.063, .016, .016), None)
    b.cyl((-.06, 0, z), .0076, .005, None, rot=AXIS_X)
    b.cyl((.007, 0, z), .006, .009, 'steel', .0005, AXIS_X)
    b.cyl((.033, 0, z), .00185, .052, 'chrome', .0002, AXIS_X)
    b.box((.061, 0, z), (.006, .0028, .0009), 'steel', .0002)
    b.lathe((0,0,z),[(0,-.0628),(.0062,-.0626),(.0075,-.0619),
                     (.0079,-.059),(.0078,-.0568),(.0049,-.0561),
                     (.0049,-.0545),(0,-.0545)],color,rot=AXIS_X)
    profile = [(.0049,-.0558),(.0069,-.0558),(.0076,-.054)]
    for i in range(16):
        x = -.052+i*.00212
        rad = .00798 - .00114*(i/15-.47)**2*4
        profile.extend([(rad,x),(rad-.00032,x+.00052),(rad-.00033,x+.00114)])
    profile += [(.00689,-.018),(.00563,-.012),(.00563,-.004),
                (.00746,0),(.00792,.002),(.0073,.0036),(.0056,.0036)]
    b.lathe((0,0,z), profile, grip, rot=AXIS_X)
    ring(b,(.00208,0,z),.00798,.00762,.00115,color,AXIS_X)
    for x in (.0052,.0067,.0082,.0097):
        ring(b,(x,0,z),.00613,.00595,.0006,'chrome',AXIS_X)
    b.text('3.0', (-.009, 0, .01369), .0022, mat='white', font='bold')


def marker(r, name, pos, yaw, cap='black'):
    b = r.body(name, pos, rot=yaw, mass=.014)
    z = .00644
    b.cyl((-.020, 0, z), .0058, .091, 'ivory', .0004, AXIS_X)
    b.cyl((-.064, 0, z), .0064, .005, cap, .001, AXIS_X)
    b.cyl((.045, 0, z), .0064, .046, cap, .0018, AXIS_X)
    b.box((.042, -.005, .0012), (.037, .0032, .0024), cap, .0007)
    for x in (.024,.026,.028):
        ring(b, (x,0,z), .00658, .00620, .00065, cap, AXIS_X)
    ring(b, (-.061,0,z), .00593,.0057,.0013,cap,AXIS_X)
    decal(r,b,'marker',lambda u,v: (-.020+.077*u, .0059*math.sin(v*4.54),
                                    z+.0059*math.cos(v*4.54)),rows=37,rough=.44)


def vial(r, name, pos, yaw=0):
    """The capped amber jar beside the small West·Bond controller."""
    b = r.body(name, pos, rot=yaw, mass=.052)
    b.cyl((0, 0, .028), .0165, .056, None)
    r.material('fb_amber', '#b4691f', rough=.092, style='glass', transmission=.92)
    cap = r.material('fb_bakelite', '#211c1a', rough=.233, style='plastic')
    b.lathe((0,0,0), [
        (.013,0),(.0149,.0003),(.016,.0011),(.0165,.0025),(.0165,.0343),
        (.0163,.0361),(.0157,.0375),(.0122,.0403),(.012,.0418),
        (.012,.045),(.010,.045),(.010,.0415),(.0141,.036),
        (.0147,.0348),(.0147,.004),(.013,.003),(.00001,.003),(.00001,0)
    ], 'fb_amber',n=88)
    b.cyl((0,0,.018), .0146, .029, 'fb_tape', .0017, collide=False)
    b.lathe((0,0,0), [
        (.013,.042),(.0141,.042),(.0146,.0426),(.0146,.0546),
        (.0144,.0556),(.0139,.056),(.0129,.056),(.0126,.05583),
        (0,.05583),(0,.052),(.0129,.052)
    ], cap,n=88)
    for i in range(72):
        t = math.tau*i/72
        b.box((.01456*math.cos(t), .01456*math.sin(t), .049),
              (.00048, .00053, .0095), cap, .00018, rot=t, collide=False)
    ring(b, (0,0,.0429), .01494,.01442,.0007,cap)

    def paper(u,v):
        a = u*6.027-.179
        radius = .01662 + .00017*max(0.,1-abs(11*u+v))**3
        return (radius*math.sin(a), -radius*math.cos(a), .0185 + .0307*v - .001*u)

    decal(r,b,'wax_label',paper,cols=86,rows=8)


def tape_roll(r, name, pos, amber=False):
    b = r.body(name, pos, mass=.028)
    if amber:
        mat = r.material('fb_polyimide','#c38826',rough=.218,transmission=.28)
    else:
        mat = r.material('fb_wound_clear','#e7e7da',rough=.254,transmission=.41)
    # Uneven edges of wound film, including a last turn with its end doubled back.
    profile = [(.0164,0),(.0288,0),(.029,.0003),(.029,.01745)]
    for i in range(42):
        profile.append((.02888-i*.000302, .01778+.000053*math.sin(i*2.24)))
    b.lathe((0,0,0),profile, mat, n=84)
    ring(b,(0,0,.009),.0164,.0141,.018,'white',segments=72)
    ring(b,(0,0,.0168),.0143,.0138,.00062,'cream',segments=72)
    b.box((0,-.029,.0097),(.005,.00033,.016),mat,.00012,rot=.014,collide=False)
    b.cyl((0, 0, .009), .029, .018, None)


def hardware_box(r, name, pos, yaw, width=.17):
    """A transparent, latching parts box with inserts and taped tool bits."""
    b = r.body(name, pos, rot=yaw, mass=.126)
    b.box((0, 0, .0115), (width, .064, .023), None)
    for z in (.001, .022):
        b.box((0, 0, z), (width, .064, .002), 'acrylic', .0009, collide=False)
    for s in (-1, 1):
        b.box((s*(width/2-.001), 0, .0115), (.002, .064, .019), 'acrylic', .0009, collide=False)
        b.box((0, s*.031, .0115), (width-.004, .002, .019), 'acrylic', .0009, collide=False)
        b.box((s*width*.29, -.032, .015), (.009, .003, .011), 'fb_plastic', .001, collide=False)
        # Integral hinges and retaining bosses are cast into the clear lid.
        b.cyl((s*.31*width,.032,.012), .0028, .014, 'acrylic',
              .0005, AXIS_X, collide=False)
        b.cyl((s*.31*width,.032,.012), .00082, .016, 'steel',
              .0002, AXIS_X, collide=False)
        b.box((s*.255*width, 0, .003), (.009,.054,.002),
              'fb_plastic',.0006,collide=False)
        for j in range(6):
            b.box((s*.255*width,.010*j-.025,.0062),(.009,.0032,.005),
                  'fb_plastic', .0006, collide=False)
        b.box((0,s*.032,.013), (width-.006,.0011,.0026),
              'acrylic', .00047, collide=False)
    for i in range(5):
        shift = (.5-i%2)*width*.067
        y = .010*i-.020
        # Turned shank, relieved neck and five differently tapered tips.
        profile = [(0,-.400),(.0022,-.399),(.0023,-.39),(.0023,-.17),(.0017,-.156),
                   (.0017,-.141),(.0023,-.138),(.0023,.324),(.0012,.354),
                   (.00016+.00012*i,.403),(0,.404)]
        b.lathe((shift,y,.00632),[(rad,axial*width) for rad,axial in profile],
                'steel' if i%3 else 'chrome',rot=AXIS_X)
        for j in range(i+1):
            ring(b,(shift-.36*width+.0016*j,y,.00632),
                 .00237,.00227,.00064,'black',AXIS_X,segments=16)

    def sticker(u,v):
        return (.14*width+u*.043+v*.0021, -.007+v*.020-u*.0041,
                .02311+.012*max(0.,u-v-.71)**2)
    decal(r,b,'tip_stock',sticker,cols=9,rows=6,rough=.36)


def note(b, pos, lines, width=.06, line_size=.004, textmat='fb_ink'):
    """A reminder on a vertical face with its unglued bottom curling away."""
    x, y, z = pos
    rows = 14
    vertices = []
    faces = []
    for i in range(rows + 1):
        f = i/rows
        for dx in (-width/2, width/2):
            vertices.append((x+dx, y-width*.18*f*f, z-f*width))
        if i:
            k = i*2
            faces.append((k-2, k, k+1, k-1))
    b.mesh(vertices, faces, 'fb_postit')
    for i, line in enumerate(lines):
        f = .19 + .68*(i+.5)/len(lines)
        angle = math.pi/2 - math.atan(.36*f)
        b.text(line, (x, y-width*.18*f*f-.00012, z-f*width), line_size,
               mat=textmat, rot=(angle, 0, 0), font='hand')


def reminder(b, pos, lines, width=.06, line_size=.004, textmat='fb_ink', *, trim=0.):
    """Curled sticky note with an optionally trimmed lower margin."""
    x, y, z = pos
    rows, cols = 16, 9

    def project(u, v, lift=0.):
        corner = max(u-v-1.06*width, 0.)
        return (x+u+.031*v, y - (.17*v*v + .34*corner*corner)/width - lift,
                z + v - .042*u)

    vertices = []
    faces = []
    for i in range(rows + 1):
        for j in range(cols):
            vertices.append(project((j/(cols-1)-.5)*width, -(width-trim)*i/rows))
            if i and j:
                k = len(vertices)-1
                faces.append((k-cols-1, k-1, k, k-cols))
    b.mesh(vertices, faces, 'fb_postit', smooth=True)
    for i, line in enumerate(lines):
        mid = -width*(.054+.69*(i+.5)/len(lines))
        handwrite(b, line.upper(), line_size, textmat,
                  lambda u, v: project(u, v+mid, .00015), tilt=.06*math.sin(i+2))
