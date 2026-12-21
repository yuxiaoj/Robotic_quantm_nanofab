"""Adjustable post-mounted hardware. The clear optical axis is local −Y."""
from math import atan2, cos, pi, sin

import numpy as np

from .fabrication_props import ring
from .optical_equipment import head
from .optical_trim import flutes, rounded, scale
from .props import BACK, FRONT
from .scene import rotation


def fork(b,y,angle,locked):
    """The slotted steel fork catches the flange with two overhanging lips."""
    center = (0,y,0)
    if locked:
        # Aim the slot through a real 1/4-20 tap even when the centre
        # of the post is displaced from the pivot under a mirror.
        origin = b.point(center)[:2]
        world = angle+b.rot[2]
        desired = origin+.042*np.array([cos(world),sin(world)])
        hole = .0254*np.rint(desired/.0254)
        x0,y0 = hole-origin
        length = np.hypot(x0,y0)
        angle = atan2(y0,x0)-b.rot[2]
    axis = rotation(angle)
    def at(x,dy,z):
        return axis@(x,dy,z)+center
    for side in (-1,1):
        b.box(at(.04,.0075*side,.0048),(.038,.008,.0096),"post_chrome",
              .0012,rot=angle)
        b.box(at(.004,.0152*side,.0048),(.029,.006,.0096),"post_chrome",
              .0012,rot=angle)
        b.box(at(.004,.0124*side,.00755),(.027,.003,.0041),"silver",
              .00055,rot=angle,collide=False)
        b.box(at(.0167,.0108*side,.0048),(.012,.010,.0096),"post_chrome",
              .001,rot=angle-.52*side,collide=False)
    for x,sign in ((.024,-1),(.0575,1)):
        b.box(at(x+sign*.0058,0,.0048),(.007,.016,.0096),None,rot=angle)
        # Half-annuli close the ends without covering the open slot.
        t = np.linspace(-pi/2,pi/2,18)
        verts = [at(x+sign*r*cos(v),r*sin(v),z)
                 for v in t for r,z in ((.0115,0),(.0115,.009),(.011,.0096),
                                        (.004,.0096),(.0035,.009),(.0035,0))]
        faces = [(6*i+j,6*i+6+j,6*i+6+(j+1)%6,6*i+(j+1)%6)
                 for i in range(len(t)-1) for j in range(6)]
        b.mesh(verts,faces if sign==1 else [f[::-1] for f in faces],"post_chrome")
    if locked:
        b.cyl(at(length,0,.0103),.0068,.0014,"silver",.00021,collide=False)
        b.cyl(at(length,0,.0132),.00475,.0059,"post_chrome",.00041,collide=False)
        b.cyl(at(length,0,.0162),.00248,.00017,"black",collide=False,n=6)
    b.text("CF125",at(.037,.0076,.00964),.00225,"carbon",rot=angle)


def holder(b,top,*,y=0.,locked=True,foot=0):
    """Slotted pedestal, spring thumbscrew and polished half-inch post."""
    radius = .011
    height = min(top-.016,.0762 if top>.100 else .0508)
    b.box((0,y,.003),(.021,.021,.006),None)
    b.cyl((0,y,.0027),.013,.0054,"silver",.00047,collide=False)
    b.cyl((0,y,.00735),.0107,.0043,"steel",.00036,collide=False)
    if foot is not None:
        fork(b,y,foot,locked)
    b.cyl((0,y,.0095+height/2),radius,height,"black_al",.00093,n=48)
    b.cyl((0,y,(top+height+.009)/2),.00635,top-height-.009,"post_chrome",.00026,n=48)
    for a in (0,pi/2):
        b.cyl((.00628*sin(a),y-.00628*cos(a),top-.007),.00145,.00009,
              "black",rot=(pi/2,0,a),collide=False,n=20)
    zz = height-.004
    b.cyl((0,y+.009,zz),.0029,.013,"post_chrome",.00016,BACK,False)
    flutes(b,(0,y+.02,zz),.00617,.009,"silver",BACK,teeth=20)
    b.cyl((0,y+.0245,zz),.0027,.00026,"oxide",rot=BACK,collide=False,n=6)
    b.text("THORLABS",(.00018,y-radius-.00004,.025),.00258,
           "brightprint",(pi/2,-pi/2,0),font="bold")


def mirror(r,name,pos,angle,height):
    """Tip and tilt about a common pivot. Both threaded adjusters are grippable."""
    b = r.body(name,pos,angle)
    holder(b,height-.0225,y=.022)
    b.box((0,.022,height-.0165),(.045,.013,.012),"black_al",.0018)
    b.box((-.0165,.022,height+.006),(.012,.013,.035),"black_al",.0016)
    b.text(name,(0,.02853,height-.0167),.0035,"brightprint",BACK,font="bold")
    b.sphere((-.017,.011,height-.017),.0031,"chrome",collide=False)
    pivot = (-.017,.002,-.017)
    hinge = dict(type="hinge",pos=pivot,range=(-.045,.045),damping=.011)
    yaw = r.body(name+"_yaw",(0,.009,height),mass=.0012,parent=name,
                 joint=dict(hinge,axis=(0,0,1)))
    yaw.sphere(pivot,.00295,None)
    plate = r.body(name+"_plate",mass=.059,parent=yaw.name,
                   joint=dict(hinge,axis=(1,0,0)))
    plate.box((0,-.004,0),(.044,.011,.044),None)
    rounded(plate,(0,-.003,0),(.044,.044,.008),.005,"black_al",FRONT,.00065)
    ring(plate,(0,-.008,0),.016,.0127,.005,"anodized",FRONT,80)
    plate.cyl((0,-.00836,0),.01269,.00128,"protected_silver",.00015,FRONT,False,n=96)
    ring(plate,(0,-.00943,0),.01262,.01155,.00079,"black_al",FRONT,88)
    for sign in (-1,1):
        plate.box((.0121*sign,-.00982,0),(.00118,.00016,.00083),"black",collide=False)
    plate.text("1 in     /    100 TPI",(0,-.0071,.0188),.00219,"brightprint",FRONT)
    for x,z in ((-.017,-.017),(.017,-.017),(-.017,.017)):
        head(plate,(x,-.00745,z),.0025,FRONT)
    for axis,x,z in (("horizontal",.017,-.017),("vertical",-.017,.017)):
        joint = name+"_"+axis
        b.cyl((x,.032,height+z),.005,.007,"brass",.00055,BACK,False,n=6)
        b.cyl((x,.036,height+z),.0044,.003,"post_chrome",.0003,BACK,False)
        screw = r.body(joint+"_slide",(x,.046,height+z),mass=.0034,parent=name,
                       joint=dict(type="slide",axis=(0,-1,0),range=(-.0014,.0014),
                                  damping=.32))
        screw.cyl((0,-.015,0),.0027,.036,None,rot=BACK)
        handle = r.body(joint,mass=.0072,parent=screw.name,
                        joint=dict(type="hinge",axis=(0,-1,0),range=(-31.42,31.42),
                                   frictionloss=.003,damping=.00014,armature=.000003))
        handle.cyl((0,.004,0),.0064,.011,None,rot=BACK)
        handle.cyl((0,-.015,0),.0027,.036,"steel",.00018,BACK,False)
        # The visible portion of a fine stainless screw.
        profile = [(.00275+.00014*(i%2),-.0105+.000127*i) for i in range(81)]
        handle.lathe((0,0,0),profile,"post_chrome",BACK,n=24)
        flutes(handle,(0,.004,0),.0064,.0094,"post_chrome",BACK,teeth=34)
        handle.cyl((0,.0089,0),.0056,.00086,"black_al",.00027,BACK,False)
        handle.cyl((0,.00936,0),.00161,.00015,"black",rot=BACK,collide=False,n=6)
        handle.cyl((0,.00939,.00397),.00057,.00014,"brightprint",rot=BACK,collide=False,n=20)
        handle.text("100",(0,.00937,-.00344),.00155,"brightprint",BACK,font="bold")
        at = (.55*x,.013,height+z) if axis=="horizontal" else (x,.013,height+.55*z)
        ring(b,at,.00106,.0010,.006,"steel",BACK,28)
        b.lathe(at,[(.00115+.00021*(k%2),-.003+k*.00043)
                    for k in range(16)],"silver",BACK,n=20)
    return plate


def waveplate(r,pos,angle,height):
    b = r.body("rotation_mount",pos,angle)
    holder(b,height-.032)
    b.box((0,0,height-.027),(.040,.013,.010),"black_al",.00149)
    ring(b,(0,0,height),.029,.0216,.013,"black_al",FRONT,80)
    scale(b,(0,-.00654,height),.0277,0,2*pi,180,"brightprint",FRONT,every=10)
    for j in range(12):
        a = pi*j/6
        b.text(str(j*30),(.02327*cos(a),-.00658,height+.02327*sin(a)),
               .00186,"brightprint",(pi/2,pi/2-a,0),font="mono")
    cell = r.body("half_wave",(0,0,height),mass=.038,parent=b.name,
                  joint=dict(type="hinge",axis=(0,-1,0),range=(-pi,pi),
                             damping=.0002,frictionloss=.0013))
    cell.cyl((0,0,0),.021,.016,None,rot=FRONT)
    cell.lathe((0,0,0),[(.0126,-.0077),(.0206,-.0077),(.0212,-.0072),
                        (.0212,.0088),(.0207,.0093),(.013,.0093),(.0126,.0088)],
               "anodized",FRONT,n=88)
    cell.cyl((0,0,0),.0126,.0033,"waveplate_glass",.00032,FRONT,False,n=80)
    for a in (0,pi):
        cell.box((.0183*cos(a),-.00932,0),(.0042,.00015,.00032),"brightprint",collide=False)
    cell.text("λ / 2",(0,-.00938,.0162),.00286,"brightprint",FRONT,font="bold")
    cell.text("532 nm",(0,-.00938,-.01627),.00221,"brightprint",FRONT)
    cell.cyl((0,-.019,.016),.002,.02,"chrome",.00024,FRONT)
    cell.cyl((0,-.026,.016),.0038,.009,None,rot=FRONT)
    flutes(cell,(0,-.026,.016),.0039,.009,"black_al",FRONT,23)


def cube(r,pos,height):
    b = r.body("polarizing_cube",pos)
    holder(b,height-.024)
    for side in (-1,1):
        z = height+side*.020
        b.box((0,0,z),(.047,.047,.008),"black_al",.0011)
        for x in (-.018,.018):
            head(b,(x,side*.018,height+.024),.0022)
        for x in (-.0187,.0187):
            b.box((x,side*.0187,height),(.0096,.0096,.032),"anodized",.0013)
        for a in (side*pi/2, (side-1)*pi/2):
            normal = np.array((sin(a),-cos(a),0.))
            p = np.array((0,0,height))+normal*.020
            ring(b,p,.019,.011,.007,"anodized",(pi/2,0,a),64)
            ring(b,p+normal*.0034,.0134,.011,.0014,"black_al",(pi/2,0,a),64)
    b.box((0,0,height),(.0254,.0254,.0254),"waveplate_glass",.00055)
    b.box((0,0,height),(.0348,.00009,.0243),"pbs_coating",rot=pi/4,collide=False)
    b.text("PBS   /   532",(0,-.011,height+.02404),.00329,"brightprint",font="bold")
    b.text("P →",(.012,.002,height+.02404),.00348,"brightprint",font="bold")
    b.text("↑ S",(0,.012,height+.02404),.00348,"brightprint",font="bold")
    b.box((0,0,height+.02404),(.015,.00042,.00006),"brightprint",rot=pi/4,collide=False)
