"""Octagonal Quantum Design head, vertical breadboard and twin optical towers.

IMG_2167 and the reverse pass at the start of IMG_2173 show the
OptiCool windows. The internal pupil and sample focus are modeled.
"""
from math import cos,pi,sin

import numpy as np

from .fabrication_props import ring
from .optical_equipment import head
from .optical_trim import flutes, rounded
from .photoptics_board import PITCH
from .photoptics_sources import fixed_optic
from .photoptics_table import HEIGHT,SAMPLE_ROW,WINDOW
from .props import FRONT
from .scene import rotation


SAMPLE_PICKOFF = .08
FOCAL_LENGTH = .078


def aperture(b,x,y,z,collar=False):
    """Black tapped aluminium, with a shallow counterbore."""
    r = .0069 if collar else .0033
    b.cyl((x,y,z),r,.00009,"black",collide=False,n=22)
    ring(b,(x,y,z+.00008),r,r*.816,.00014,"oxide",segments=20)


def _window(b,theta):
    rot = (pi/2,0,theta+pi/2)
    axes = rotation(rot)
    def point(x,y,depth):
        return axes@(x,y,depth)+(0,0,WINDOW)
    # Lens windows sit below the silver lip, in four-screw retaining plates.
    b.box(point(0,0,.163),(.136,.139,.018),None,rot=rot)
    for sign in (-1,1):
        b.box(point(0,.055*sign,.163),(.137,.033,.018),
              "black_al",.0013,rot,False)
        b.box(point(.064*sign,0,.163),(.013,.088,.018),
              "black_al",.0012,rot,False)
    angles = np.arange(96)*(2*pi/96)
    unit = np.column_stack((np.cos(angles),np.sin(angles)))
    scale = np.max(np.abs(unit)/(.059,.040),axis=1)
    edge = unit/scale[:,None]
    verts = [point(u,v,.1651) for u,v in np.vstack((edge,.021*unit))]
    faces = [(j,(j+1)%96,96+(j+1)%96,96+j) for j in range(96)]
    b.mesh(verts,faces,"anodized")
    for rad,thickness,depth,mat in ((.0226,.0016,.1651,"silver"),(.021,.003,.162,"black_al"),
                                    (.018,.0018,.158,"post_chrome")):
        ring(b,point(0,0,depth),rad,rad-thickness,.006,mat,rot,64)
    b.cyl(point(0,0,.157),.0164,.0039,
          "waveplate_glass" if theta==0. else "silver",.00041,rot,False,n=96)
    for x in (-.052,.052):
        for y in (-.032,.032):
            head(b,point(x,y,.1654),.0033,rot)
    for offset in (-.049,.049):
        head(b,point(offset,-.083,.175),.0031,rot)
    rounded(b,point(0,.054,.17222),(.109,.017,.00077),.0038,"black",rot)


def _vertical_board(r,cryo):
    frame = r.body("vertical_board",(0,.072,.482),FRONT,parent=cryo.name)
    frame.box((0,0,0),(.305,.305,.014),"black_al",.0013)
    for i in range(-5,6):
        for j in range(-5,6):
            aperture(frame,i*PITCH,j*PITCH,.00708)
    for x in (-.105,.105):
        frame.box((x,-.12,-.016),(.028,.088,.016),"anodized",.002)
        frame.box((x,-.149,-.038),(.028,.012,.064),"anodized",.002)
        head(frame,(x,-.12,.0086),.004)
    for x,y,theta in ((-.079,.066,-.15),(-.033,-.006,.34),(.122,.086,-1.332)):
        frame.cyl((x,y,.036),.0118,.057,"black_al",.0013)
        frame.cyl((x,y,.059),.00635,.036,"post_chrome",.00057)
        frame.box((x,y,.083),(.032,.022,.026),"burnt_orange",.0032,rot=theta)
        for sg in (-1,1):
            u,v = x+sg*.012*cos(theta),y+sg*.012*sin(theta)
            frame.cyl((u,v,.102),.00311,.014,"post_chrome",.0003,collide=False)
            flutes(frame,(u,v,.107),.0056,.008,"brass",teeth=20)
        frame.cyl((x,y,.098),.0071,.005,"protected_silver",.0005,collide=False)
        for side in (-1,1):
            frame.box((x-.019,y+.008*side,.012),(.036,.006,.009),
                      "silver",.002,collide=False)
        head(frame,(x-.032,y,.0176),.005)


def _cryostat(r):
    r.material("cryo_red","ab3939",.27,.312,"powder")
    r.material("burnt_orange","c16829",.69,.287,"brushed")
    b = r.body("cryostat",(-.733,SAMPLE_ROW,0))
    # The two housings share a plinth and a gold vacuum seam.
    b.box((0,.249,.022),(.443,.823,.044),"oxide",.007)
    for x in (-.204,.204):
        for y in (-.147,.148,.654):
            head(b,(x,y,.0448),.0062)
    for y,radius in ((0.,.189),(.41,.257)):
        for low,high,mat in ((.044,.058,"black_al"),(.058,.0602,"brass"),
                             (.0602,.1802,"cryo_red"),(.1802,.187,"black_al")):
            b.cyl((0,y,(low+high)/2),radius,high-low,mat,.0013,pi/8,n=8)
    b.box((0,.182,.117),(.312,.232,.124),"cryo_red",.005)
    b.cyl((0,.41,.418),.222,.465,"black_al",.003,n=96)
    b.cyl((0,.41,.649),.224,.041,"flock",.012,n=96)
    b.cyl((0,.41,.681),.144,.054,"charcoal",.0022,n=64)
    for a in np.arange(8)*pi/4:
        head(b,(.185*cos(a),.41+.185*sin(a),.670),.0051)
    for z in (.189,.647):
        ring(b,(0,.41,z),.224,.217,.018,"anodized",segments=96)
    for i in range(8):
        _window(b,pi*i/4)
    b.cyl((0,0,.325),.187,.011,"silver",.00089,pi/8,n=8)
    b.cyl((0,0,.331),.059,.003,"black_al",.00052,collide=False)
    b.box((0,0,.351),(.057,.058,.034),"anodized",.0012)
    for side in (-1,1):
        for x in np.arange(-.127,.129,.0254):
            aperture(b,x,.104*side,.3306)
    front = -.17466
    b.text("Q",(0,front,.126),.052,"brightprint",FRONT,font="bold")
    b.text("Quantum Design",(0,front,.091),.0099,"brightprint",FRONT,font="bold")
    b.text("OptiCool",(.1747,0,.111),.012,"brightprint",(pi/2,0,pi/2))
    # Objective seen through the open east window.
    optic = (0,pi/2,0)
    b.lathe((0,0,WINDOW),[(.011,.045),(.017,.045),(.022,.056),(.022,.101),
            (.019,.113),(.011,.114)],"post_chrome",optic,n=64)
    b.cyl((FOCAL_LENGTH,0,WINDOW),.011,.005,"waveplate_glass",.001,optic,False,n=48)
    b.box((-.008,0,WINDOW),(.015,.048,.052),"copper",.0017,collide=False)
    b.box((-.00021,0,WINDOW),(.0004,.012,.012),"optic",.00007,collide=False)
    _vertical_board(r,b)


def _tower(r,name,x,y,z):
    b = r.body(name,(x,y,0))
    b.cyl((0,0,z/2),.0127,z,"post_chrome",.00072,n=56)
    aperture(b,0,0,z+.000078)
    b.cyl((0,0,.0062),.0184,.0124,"black_al",.0012)
    for h in (HEIGHT,WINDOW):
        b.box((0,0,h),(.042,.037,.033),"black_al",.002)
        for u in (-.014,.014):
            head(b,(u,-.01865,h),.0033,FRONT)
        flutes(b,(0,.024,h),.0074,.016,"charcoal",FRONT,teeth=23)
    return b


def sample(r):
    _cryostat(r)
    # Offset the shaft to leave the horizontal entrance to the chamber clear.
    shaft = _tower(r,"relay_tower",.089,SAMPLE_ROW,.465)
    for z in (HEIGHT,WINDOW):
        shaft.rod((0,0,z),(-.047,0,z),.00635,"post_chrome")
    other = _tower(r,"collection_tower",.251,.227,.389)
    other.rod((-.016,0,WINDOW),(-.073,0,WINDOW),.00635,"post_chrome")
    other.rod((.016,0,HEIGHT),(.057,0,HEIGHT),.00635,"post_chrome")
    fixed_optic(other,(-.081,0,WINDOW),FRONT)
    ring(other,(.074,0,HEIGHT),.019,.013,.018,"black_al",FRONT)
    pick = r.body("sampler",(PITCH,SAMPLE_ROW,HEIGHT))
    for x in (-.016,.016):
        pick.box((x,0,0),(.006,.044,.031),"black_al",.00086)
        for y in (-.018,.018):
            head(pick,(x,y,.0156),.00206)
    pick.box((0,0,0),(.0254,.0254,.0254),"waveplate_glass",.00034)
    pick.box((0,0,0),(.0244,.0346,.00007),"pbs_coating",rot=(pi/4,0,0),collide=False)
    upper = r.body("upper_relay",(PITCH,SAMPLE_ROW,WINDOW))
    fixed_optic(upper,(0.,0.,0.),(0,-3*pi/4,0))
