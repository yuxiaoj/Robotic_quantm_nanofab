"""Loose Griffin beakers and Eisco-style stoppered reagent bottles."""
from dataclasses import dataclass
from math import pi, sin, cos
from xml.etree.ElementTree import SubElement

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from ..native import ROOT
from .geometry import annulus, body, cylinder, mesh, shape, turned


@dataclass(frozen=True)
class Vessel:
    radius: float
    outside: float
    floor: float
    height: float
    nominal_ml: int

    @property
    def area(self):
        return pi*self.radius**2

    @property
    def spout(self):
        return .26*self.radius

    def level(self, ml):
        return self.floor + ml*1e-6/self.area


# Inner and outer diameter and height from the CH0126 series. Floor thickness is estimated.
SIZES = {
    25: Vessel(.0163, .017, .0018, .0508, 25),
    100: Vessel(.0241, .025, .0022, .06985, 100),
    250: Vessel(.0329, .034, .0027, .09525, 250),
    1000: Vessel(.05125, .0525, .0033, .14478, 1000),
    3000: Vessel(.0735, .075, .0046, .21082, 3000),
}
CUPS = {f"wet/cup{i}": SIZES[ml] for i, ml in enumerate((25, 100, 250, 250, 1000, 3000))}
BOTTLE = Vessel(.031, .033, .003, .128, 250)
NECK_RADIUS = .0095
STOCK_ML = 225.
CHEMICALS = ('DEVELOPER', 'IPA', 'ACETONE')
BOTTLES = {f"wet/bottle{i}": i for i in range(len(CHEMICALS))}


def contents(obj, spec, ml):
    name = obj.get('name')
    liquid = body(obj, name+'/liquid', (0, 0, 0))
    SubElement(liquid, 'inertial', pos='0 0 .04', mass=str(max(1e-6, ml*.001)),
               diaginertia='1e-8 1e-8 1e-8')
    half = max(.00001, (spec.level(ml)-spec.floor)/2)
    cylinder(obj, (0, 0, spec.floor+half), spec.radius-.0001, half*2,
             'water', False, name='wet/fluid/'+name[4:], rgba=f'.35 .68 .76 {0.38 if ml else 0}')


def curved_print(root, obj, label, strokes, radius, material):
    """Wrap planar strips of printing around the front of a vessel."""
    vertices, faces = [], []
    for left, low, right, high in strokes:
        pieces = max(1, int(np.ceil((right-left)/(.065*radius))))
        for i in range(pieces):
            a = (left+(right-left)*i/pieces)/radius
            b = (left+(right-left)*(i+1)/pieces)/radius
            s = len(vertices)
            vertices.extend((radius*sin(t), -radius*cos(t), z)
                            for t, z in [(a, low), (b, low), (b, high), (a, high)])
            faces.extend(((s, s+1, s+2), (s, s+2, s+3)))
    mesh(root, obj, label, vertices, faces, material)


def beaker(root, name, pos, cup):
    r, a, h, b = cup.outside, cup.radius, cup.height, cup.floor
    wall = 2230*pi*(r*r-a*a)*(h-b)
    bottom = 2230*pi*r*r*b
    weight = wall+bottom
    z = (wall*h/weight+b)/2
    iz = .5*(weight*r*r+wall*a*a)
    ix = iz/2 + (wall*(h-b)**2+bottom*b*b)/12 + wall*bottom/weight*(h/2)**2
    obj = body(root.find('worldbody'), name, pos, weight, (0, 0, z), (ix, ix, iz))
    # Rounded contacts carry the beaker on a flat shelf. Keep the complete
    # interior floor above them to support a dipper inside the glass.
    cylinder(obj, (0,0,(b+.00045)/2), r, b-.00045, name=name+'/base', solref='.003 1')
    for angle in np.arange(6)*pi/3:
        shape(obj,'sphere',(.88*r*cos(angle),.88*r*sin(angle),.00065),(.00065,),
              priority='1',solref='.003 1')
    annulus(obj, a, r, b, h, solref='.003 1')
    skirt = .26*r
    profile = [(0,0), (r-.002,0), (r-.0004,.0008), (r,b), (r,h-skirt),
               (r,h-.002), (r+.00085,h-.00145), (r+.00065,h-.0004), (r,h),
               (a,h), (a,h-skirt), (a,b+.0012), (a-.001,b), (0,b)]
    turned(root, obj, 'glass', profile, 'glassware', (h,skirt,cup.spout))
    marks = []
    for i in range(1,10):
        z = cup.level(cup.nominal_ml*i/10)
        marks.append((-.1*r,z,r*(.28 if i%2==0 else .11),z+.00049))
    marks.append((-.1*r,marks[0][1],-.1*r+.00048,marks[-1][3]))
    curved_print(root,obj,'marks',marks,r+.00015,'white')
    contents(obj,cup,0.)


def label_ink(title,detail):
    font = ImageFont.truetype(str(ROOT/'assets/fonts/DejaVuSans-Bold.ttf'), 40)
    for line, height, width, z in [(title,.008,.067,.055),(detail,.004,.052,.039)]:
        bounds = font.getbbox(line)
        pixel = min(width/(bounds[2]-bounds[0]), height/(bounds[3]-bounds[1]))
        image = Image.new('L',(bounds[2]-bounds[0],bounds[3]-bounds[1]))
        ImageDraw.Draw(image).text((-bounds[0],-bounds[1]),line,font=font,fill=255)
        for j,row in enumerate(np.asarray(image)):
            edges = np.flatnonzero(np.diff(np.r_[False,row>120,False]))
            y = z+(image.height/2-j)*pixel
            for start,end in zip(edges[::2],edges[1::2]):
                yield (pixel*(start-image.width/2),y-pixel,pixel*(end-image.width/2),y)


def bottle(root,name,pos,component):
    world=root.find("worldbody")
    obj=body(world,name,pos,.132,(0,0,.057),(.00023,.00023,.00011))
    cylinder(obj,(0,0,.042),.033,.084,name=name+'/base',solref='.003 1')
    cylinder(obj,(0,0,.091),.023,.014,solref='.003 1')
    annulus(obj,NECK_RADIUS,.0118,.098,.128,12,solref='.002 1',priority='1',
            friction='.26 .00005 .000001')
    turned(root,obj,'amber_body',[(0,0),(.027,0),(.032,.002),(.033,.006),(.033,.080),
           (.031,.085),(.012,.102),(.0118,.123),(.013,.124),(.013,.1268),(.0118,.128),
           (.0095,.128),(.0095,.102),(.031,.083),(.031,.005),(.028,.003),(0,.003)],'amberglass')
    # Only the customary chemical identification is visible. No task or destination is printed.
    curved_print(root,obj,'label',[(-.041,.023,.041,.070)],.0332,'white')
    curved_print(root,obj,'stripe',[(-.039,.065,.039,.0675),(-.039,.025,.039,.026)],.03333,'indigo')
    detail=('MIF  0.26 N','ISOPROPANOL','CAS 67-64-1')[component]
    curved_print(root,obj,'identity',label_ink(CHEMICALS[component],detail),.03339,'ink')
    cap=body(world,name+'/cap',np.asarray(pos)+[0,0,.1281],.012,(0,0,.003),
             (.000002,.000002,.0000013))
    # A free press-in stopper with an elastic interference band inside the neck.
    cylinder(cap,(0,0,-.013),.009,.026,solref='.002 1')
    # Three point contacts represent the elastic band. This avoids solving
    # dozens of redundant normal constraints around the cylindrical neck.
    for a in np.arange(3)*2*pi/3:
        shape(obj,'sphere',(.0104*cos(a),.0104*sin(a),.123),(.001,))
    cylinder(cap,(0,0,-.005),.00945,.006,name=name+'/band',priority='2',
             solref='.003 1',friction='.32 .00002 .000001',solimp='.92 .98 .001')
    cylinder(cap,(0,0,.0035),.012,.007,solref='.003 1')
    cylinder(cap,(0,0,.011),.018,.008,solref='.003 1')
    turned(root,cap,'stopper',[(0,-.026),(.0086,-.026),(.009,-.0255),(.0095,-.002),
           (.012,0),(.012,.007),(.0175,.007),(.018,.008),(.018,.014),(.017,.015),(0,.015)],'ptfe')
    contents(obj,BOTTLE,STOCK_ML)
