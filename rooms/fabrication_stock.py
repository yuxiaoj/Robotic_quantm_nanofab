"""Optical consumables, packaging and the taped surfaces of the workrooms."""
import math
import random

from .cartons import barcode
from .decals import decal
from .fabrication_props import DESK, label, ring, shipping_box


def torn_tape(body, center, yaw, length, width, material, seed):
    """A partly peeled strip. The low ridges and ragged end catch grazing light."""
    rng = random.Random(seed)
    sine, cosine = math.sin(yaw), math.cos(yaw)
    vertices, faces = [], []
    nx, ny = 17, 13
    # Serrations and an oblique missing corner at each end.
    start = [rng.uniform(0, .085) + .022*max(0, j-8) for j in range(ny)]
    end = [rng.uniform(.902, 1.) - .017*max(0, 4-j) for j in range(ny)]
    for i in range(nx):
        t = i/(nx-1)
        for j in range(ny):
            x = (start[j] + t*(end[j]-start[j]) - .5)*length
            y = (j/(ny-1)-.5)*width
            z = .00006 + rng.random()*.00004
            z += max(.0, .027*j-t-.08)**2*length
            z += max(.0, .14-abs(t+.036*j-.79))**2*length*rng.uniform(.6, 1.3)
            vertices.append((center[0]+x*cosine-y*sine,
                             center[1]+y*cosine+x*sine, center[2]+z))
            if i and j:
                k = len(vertices)-1
                faces.append((k-ny-1, k-1, k, k-ny))
    body.mesh(vertices, faces, material, smooth=True)


def tissues(r, pos, yaw):
    """Small box of lens wipes with a pleated sheet through the dispensing slot."""
    b = r.body('optical_tissue', pos, yaw, mass=.193)
    b.box((0, 0, .047), (.129, .124, .094), 'paper', .0016)
    decal(r,b,'lens_wipes',lambda u,v: (.126*u,-.06208,.047+.091*v))
    b.text('Kimwipes',(.019,.042,.09411),.0103,'fb_teal',font='hand')
    b.box((0,-.035,.09407),(.127,.010,.0001),'fb_teal',collide=False)
    b.text('EX-L   |   SINGLE PLY    •    280 WIPERS',(0,-.035,.09418),.0039,'paper',font='bold')
    b.sphere((0,0,.0942),(.057,.024,.00041),'fb_teal',collide=False)
    b.sphere((0,0,.0946),(.054,.021,.00024),'fb_plastic',collide=False)
    b.sphere((0,0,.09476),(.050,.0067,.00016),'black',collide=False)
    for side in (-1, 1):
        decal(r,b,'lens_wipes',lambda u,v: (side*.06461,.122*side*u,.047+.091*v))
        b.box((side*.06464,0,.044),(.00008,.116,.00022),'fb_teal',collide=False)
    tissue = r.material('fb_cellulose','#f0f1ef',rough=.68,transmission=.12,style='paper')
    vertices, faces = [], []
    n = 54
    for j in range(33):
        t = j/32
        for i in range(n):
            u = i/(n-1)-.5
            w = u-.076*t*math.sin(8*u)+.11*t*t
            ripple = math.sin(23*w-4*t)+.57*math.sin(39*w+.71*t)
            ripple += .142*math.cos(107*u-12*t)
            x = (.085+.032*t)*u - .003*t*ripple
            y = (.039-.071*u)*t*t + (.0024+.006*t)*ripple
            z = .0943 + (.047+.015*math.sin(11*u)+.003*ripple)*math.sin((2.31-1.36*u)*t)
            vertices.append((x, y, z))
            if i and j:
                k = len(vertices)-1
                faces.append((k-n-1, k-n, k, k-1))
    b.mesh(vertices, faces, tissue, smooth=True)


def objective(r):
    """A spare long-working-distance lens in its screw-on clear dust case."""
    b = r.body('spare_objective', (.627, .046, DESK), .12, mass=.246)
    b.cyl((0, 0, .053), .0238, .106, None)
    b.cyl((0, 0, .011), .02384, .022, 'black', .0014, collide=False)
    cap = r.material('fb_clear_cap','#fbfcfe',rough=.028,style='glass',transmission=.997)
    ring(b, (0, 0, .063), .0236, .0222, .083, cap, segments=100)
    b.cyl((0, 0, .105), .0236, .0018, cap, .0007, collide=False, n=96)
    for z in (.02291,.025):
        ring(b,(0,0,z),.02391,.02348,.00081,cap,segments=96)
    for i in range(54):
        t = math.tau*i/54
        b.box((.02365*math.cos(t), .02365*math.sin(t), .012),
              (.00095,.0011,.015), 'plastic', .0004, rot=t, collide=False)
    b.lathe((0, 0, .021), [
        (.013, 0), (.0155, .002), (.0155, .061),
        (.0149, .062), (.0103, .065), (.009, .071),
        (.003, .071), (.003, .069), (0, .069), (0, 0)
    ], 'silver')
    for z in (.034, .039, .074, .076):
        ring(b, (0, 0, z), .01575, .0154, .00058, 'steel')
    ring(b, (0, 0, .070), .0157, .01548, .0015, 'green')
    b.cyl((0, 0, .09), .0029, .0006, 'fb_screen', collide=False)
    for i in range(24):
        a = math.tau*i/24
        b.box((.01548*math.cos(a),.01548*math.sin(a),.031),(.00072,.00167,.008),
              'steel',.00021,rot=a,collide=False)
    decal(r,b,'objective_id',lambda u,v: (.01558*math.sin(3.67*u),
             -.01558*math.cos(3.67*u),.054+.0186*v),cols=56,metal=.64,rough=.39)
    b.cyl((0,0,.106),.018,.0003,'paper',.00013,collide=False)
    b.text('M Plan Apo',(0,.0077,.10616),.0029,'black',font='bold')
    b.text('20×',(0,.00058,.10616),.0069,'fb_teal',font='bold')
    barcode(b,'218142',lambda u,v: (u,v-.008,.10617),.021,.0056)


def glove_cuff(body):
    """Crumpled cuff protruding from the oval opening in the nitrile dispenser."""
    body.sphere((.004,-.008,.072),(.059,.034,.00072),'charcoal',collide=False)
    body.sphere((0,-.010,.0724),(.054,.030,.0023),'fb_glove',collide=False)
    vertices, faces = [], []
    n = 64
    for i in range(34):
        t = i/33
        for j in range(n):
            a = j*math.tau/n
            pleats = math.sin(a*9 - 7*t + math.sin(a*3))+.41*math.sin(a*18+t*t*11)
            radius = (.026 + .007*math.cos(t*9) + .038*t**3)*(1+.076*pleats)
            x = radius*math.cos(a) - .047*t*t
            y = -.003-.069*t + .007*math.sin(4*a+t*9) + x*t*.31
            z = .071+.029*math.sin(t*2.7) + (.005+.005*t)*math.sin(a)
            z += .0029*pleats + .011*t*math.sin(a+.92*t)*math.sin(2*a)
            z -= max(0.,-.094-y)*1.8
            vertices.append((x,y,max(z,.0727) if -.086<y<-.036 else z))
            if i:
                p, q = (i-1)*n+j, (i-1)*n+(j+1)%n
                faces.append((p,q,q+n,p+n))
    body.mesh(vertices, faces, 'fb_glove', smooth=True)
    for j in range(n):
        body.rod(vertices[j-n],vertices[(j+1)%n-n],.00062,'fb_glove',False,n=10)


def cartons(r, shelf):
    """Printed supply packs and an older taped package on the upper shelf."""
    boxes = [
        (.165, -.012, 1.672, .259, 'Cleanroom swabs', 'fb_navy', -.11),
        (.142, -.021, 1.744, .257, 'Lint-free wipes', 'fb_teal', .043),
        (-.260, -.018, 1.58, .241, 'Nitrile Gloves', 'fb_cobalt', -.037),
    ]
    r.material('fb_glove', '#3b7da8', rough=.51, style='rubber')
    desc = ('Flat head   |   Polyester knit   |   125 mm',
            'Low particle  •  Presaturated  •  6 × 6 in',
            'Textured    •    Powder free    •    4 mil')
    accent = ('fb_oxblood','green','fb_teal')
    for i, (x, y, z, w, text, color, yaw) in enumerate(boxes):
        b = r.body('supply_box'+str(i+1), shelf.point((x, y, z)), yaw, mass=.284)
        b.box((0,0,.036), (w,.169,.072), None)
        b.box((0,0,.036), (w-.0023,.169,.0719), 'paper', .001, collide=False)
        for s in (-1,1):
            # Offset the two end flaps enough to catch a thin shadow line.
            b.box((s*(w*.5-.00055),0,.050), (.0011,.167,.0436),
                  color, .00037, collide=False)
            b.box((s*(w*.5-.00083),0,.014), (.00064,.166,.028),
                  'paper', .00025, collide=False)
            b.text(text, (s*(w/2+.00007),0,.051), .0078, 'white',
                   (math.pi/2,0,s*math.pi/2), font='bold')
            barcode(b, ('470125','180661','564018')[i],
                    lambda u,v: (s*(w/2-.00045), u*s+.028, v+.014), .084,.021)
        # Two-colour printed sleeve with a separate lot and size panel.
        light = i==1
        b.mesh([(-w*.491,-.08455,.001), (w*.266,-.08455,.001),
                (w*.350,-.08455,.071), (-w*.491,-.08455,.071)],
               [(0,1,2,3)], 'white' if light else color)
        b.mesh([(w*.25,-.08459,.001),(w*.28,-.08459,.001),
                (w*.364,-.08459,.071),(w*.332,-.08459,.071)],
               [(0,1,2,3)], accent[i])
        ink = color if light else 'paper'
        label(b, text, (-w*.450, -.08469, .042), .014, ink,
              'hand' if i==1 else 'bold', 'LEFT')
        label(b, desc[i], (-w*.449, -.08470, .024), .0048, ink, 'sans', 'LEFT')
        label(b, ('CLEANING   |   ASSEMBLY','OPTICAL   GRADE','DISPOSABLE')[i],
              (-w*.447, -.08466, .060), .0039, ink, 'mono', 'LEFT')
        label(b, ('REF  470125','REF  180661','NON-STERILE')[i]+'     REV  02',
              (-w*.442, -.08466, .009), .0035, ink, 'sans', 'LEFT')
        label(b, 'M' if i==2 else '100', (w*.408,-.08461,.039),
              .019 if i==2 else .012, color)
        label(b, ('SWABS','WIPES','MEDIUM')[i], (w*.396,-.08461,.025), .0045, color)
        if i==2:
            label(b, '100 / BOX', (w*.396,-.08461,.012), .0048, color)
            glove_cuff(b)
        else:
            b.text(text, (0,.013,.07204), .015, color, font='bold')
            b.text(desc[i], (0,-.010,.07204), .0065, color, font='sans')
    shipping_box(r, 'backorder', shelf.point((.212, .023, 1.87)),
                 (.289, .319, .227), 'ELECTRONICS', .089)


def sample_pouch(r, pos):
    """Antistatic pouch with a foam insert and a crimped, folded border."""
    b = r.body('antistatic_pouch', pos, -.146, mass=.082)
    b.box((0, 0, .006), (.138, .081, .012), None)
    b.box((0, 0, .006), (.092, .050, .0094), 'anodized', .001, collide=False)
    material = r.material('fb_film', '#787883', metal=.67, rough=.223,
                          style='foil', transmission=.19)
    sine = math.sin

    def relief(x, y, layer=1):
        edge = max(abs(x)/.069, abs(y)/.0405)
        press = max(0.,min(1.,(.921-edge)*4.38))
        loose = 1.-press
        crease = sine(163*x + 49*y)*sine(592*x + 820*y + 4*sine(117*y))
        seam = max(0., abs(x)/.069-.91)
        # Broad package in the middle, collapsed bag sides and an impressed seal.
        half = .000065 + .00564*press
        return (.006 + layer*half + .000211*sine(121*x+14*y)
                + loose*(.0012*sine(47*x+105*y)+.0009*crease)
                + seam*.00189*sine(y*1760))

    vertices, faces = [], []
    n = 81
    for layer in (-1, 1):
        for j in range(67):
            for i in range(n):
                x,y = .138*(i/(n-1)-.5),.081*(j/66-.5)
                vertices.append((x,y,relief(x,y,layer)))
                if i and j:
                    k = len(vertices)-1
                    f = (k-n-1,k-n,k,k-1)
                    faces.append(f if layer==1 else f[::-1])
    b.mesh(vertices,faces,material,smooth=True)

    def label_pos(u,v):
        x,y = .052*u-.002*v-.004, .029*v+.004*u-.005
        return x,y,relief(x,y)+.00018

    decal(r,b,'esd_warning',label_pos,cols=15,rows=8,rough=.34)
