"""Reflected illumination, focus and a square camera crop of the probe station."""
from math import hypot, pi, sqrt

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from benchmarks.nikon_optics import _grain, _sensor
from furnished_lab.benches.hardware import conduit
from furnished_lab.benches.probe import AXIS_X, eyepiece
from rooms import fabrication_props as props
from rooms import optical_equipment as gear
from rooms.optical_trim import flutes, rounded
from rooms.props import FRONT
from .station import (APERTURE, BAR_WIDTH, CHIP_SIZE, NUMBERS, PAD_OFFSET, PAD_WIDTH,
                      SHAFT_RADIUS, THICKNESS, TIP_RADIUS, knob, moving)


NA = .075
WORKING_DISTANCE = .115
FRONT_GLASS = .236
FIELD = .00704 / (5 * .55)
MAX_ANGLE = pi/2
MAX_CROP = 1.20


def build(room, base):
    room.material("scope_cream","d9c795",.064,.276)
    room.material("lens_blue","222247",.64,.038)
    offset = .158 + THICKNESS + WORKING_DISTANCE - FRONT_GLASS
    for x in (-.091,.091):
        base.box((x,.174,.087),(.054,.083,.059),"black_al",.004)
        base.cyl((x,.174,.307),.014,.405,"post_chrome",.001)
        for z in (.125,.500):
            base.cyl((x,.174,z),.020,.026,"oxide",.0013)
        for y in (.144,.203):
            gear.head(base,(x,y,.117),.0039)
    base.box((0,.169,.498),(.241,.076,.035),"plastic",.003)
    head = moving(room,"scope/focus",base,(0,0,offset),1.42,(0,0,1))
    cream = "scope_cream"
    head.box((0,.165,.381),(.231,.082,.062),"anodized",.004)
    head.box((0,.085,.387),(.106,.088,.074),cream,.007)
    head.cyl((0,0,.291),.044,.093,None)
    head.lathe((0,0,0),[(.020,.241),(.033,.241),(.034,.243),(.034,.261),
                        (.044,.311),(.050,.313),(.050,.344),(.034,.348),(.026,.345)],cream,n=96)
    props.ring(head,(0,0,.313),.04999,.0465,.0015,"black_al")
    props.ring(head,(0,0,.252),.0357,.0316,.008,"oxide")
    props.ring(head,(0,0,.242),.053,.030,.017,cream)
    props.ring(head,(0,0,.234),.0527,.0315,.006,"ivory")
    head.cyl((0,0,.242),.053,.021,None)
    head.sphere((0,0,FRONT_GLASS+.003),(.026,.026,.003),"lens_blue",collide=False)
    head.box((0,0,.365),(.112,.094,.068),None)
    rounded(head,(0,0,.365),(.112,.094,.070),.023,cream,bevel=.004)
    rounded(head,(0,0,.396),(.1125,.0945,.0011),.023,"oxide")
    rounded(head,(0,.013,.407),(.133,.097,.022),.034,cream,bevel=.005)
    head.text("Nikon",(.009,-.04712,.376),.0076,"carbon",FRONT,font="bold")
    head.text("SMZ   5×",(.009,-.04715,.367),.0039,"carbon",FRONT)
    for side in (-1,1):
        eyepiece(head, side)
    # Coaxial pairs use one through-shaft; either side drives the same joint.
    for name, p, radius, depth, title in (
        ("scope/focus",(.136,.139,.382),.026,.040,"FOCUS"),
        ("scope/zoom",(.069,.010,.353),.018,.027,"ZOOM"),
    ):
        dial = knob(room,head,name,p,AXIS_X,radius,depth,title,
                    limits=(0,MAX_ANGLE),finish="rubber",drag=.003)
        x = -2*p[0]
        dial.cyl((x,0,0),radius,depth,None,rot=AXIS_X)
        flutes(dial,(x,0,0),radius,depth,"rubber",AXIS_X,teeth=38)
        dial.text(title,(x-depth/2-.0001,0,0),radius*.30,"label",(0,-pi/2,0),font="bold")
    knob(room,head,"scope/light",(0,-.059,.242),FRONT,.012,.013,"LED",
         limits=(0,MAX_ANGLE),drag=.0017)
    head.cyl((0,.038,.471),.023,.116,cream,.0021)
    head.cyl((0,.038,.541),.023,.035,"black_al",.0016)
    flutes(head,(0,.038,.536),.024,.011,"plastic",teeth=54)
    head.cyl((0,.038,.560),.0212,.007,"silver",.00038)
    head.box((0,.038,.591),(.058,.054,.058),"black_al",.003)
    for i in (-1,1):
        for j in (-1,1):
            gear.head(head,(i*.024,.038+.022*j,.621),.0024)
    head.box((0,.01082,.590),(.053,.00026,.020),"red",.0001,collide=False)
    head.text("FLIR",(0,.01056,.590),.008,"label",FRONT,font="bold")
    conduit(head,[(0,.065,.589),(0,.120,.583),(-.047,.099,.507),
                  (-.054,.125,.431),(-.045,.132,.401)],.00276,"rubber")
    conduit(head,[(-.042,.032,.241),(-.067,.036,.231),(-.079,.082,.225),
                  (-.075,.116,.287),(-.044,.127,.360)],.00225,"rubber")


def settings(d):
    crop = 1 + (MAX_CROP-1)*np.clip(d.joint("scope/zoom").qpos[0]/MAX_ANGLE,0,1)
    light = np.clip(d.joint("scope/light").qpos[0]/MAX_ANGLE,0,1)
    return dict(crop=float(crop), light=float(light), field_width_m=FIELD/crop)


def optical_state(d):
    state = settings(d)
    head = d.body("scope/focus").xpos
    focus = head[2]+FRONT_GLASS-WORKING_DISTANCE
    pads = (d.site("probe/A").xpos+d.site("probe/B").xpos)/2
    return dict(**state,axis_xy_m=head[:2],focus_m=focus,
                defocus_m=pads[2]-focus,center_error_m=hypot(*(pads-head)[:2]))


def optical_frame(d, state):
    """Replay coordinates in µm relative to the centre of best focus."""
    origin = np.r_[state["axis_xy_m"],state["focus_m"]]
    def point(xyz):
        return ((xyz-origin)*1e6).round(3).tolist()

    tips = []
    for i in NUMBERS:
        end = d.geom(f"probe/{i}/point").xpos
        vector = d.body(f"probe/{i}/needle").xpos-end
        tips.append([point(end),(vector/np.linalg.norm(vector)).round(8).tolist()])
    chip = d.body("probe/chip")
    axes = chip.xmat.reshape(3,3)
    return dict(chip=point(chip.xpos+axes[:,2]*THICKNESS/2),
                x=axes[:,0].round(8).tolist(),y=axes[:,1].round(8).tolist(),
                stage=point(d.body("chuck/z").xpos),tips=tips,
                light=round(state["light"],5),width=round(state["field_width_m"]*1e6,3))


def sigma(defocus):
    """Diffraction core plus second moment of the geometric blur disc."""
    return np.hypot(.21*550e-9/NA,.5*NA*defocus/sqrt(1-NA*NA))


def specimen(d, state, size):
    """Project the chuck and chip using their measured positions and rotations."""
    n = 2*size
    pixels = n/state["field_width_m"]
    stage = d.body("chuck/z").xpos
    origin = state["axis_xy_m"]

    def project(pos):
        x,y = (pos[:2]-origin)*pixels
        return n/2+x,n/2-y

    image = Image.new("RGB",(n,n),(15,16,19))
    draw = ImageDraw.Draw(image)
    cx,cy = project(stage)
    radius = .087*pixels
    draw.ellipse((cx-radius,cy-radius,cx+radius,cy+radius),fill=(106,101,92))
    for groove in (.058,.037,.019,APERTURE):
        r = pixels*(groove+.00030 if groove>APERTURE else groove)
        fill = None if groove>APERTURE else (2,2,3)
        draw.ellipse((cx-r,cy-r,cx+r,cy+r),fill=fill,outline=(17,17,21),
                     width=max(1,round(pixels*.0006)))
    error = stage[2]-state["focus_m"]
    chip = d.body("probe/chip")
    if state["center_error_m"]<.009 and chip.xpos[2]>stage[2]-.001:
        axes = chip.xmat.reshape(3,3)
        face = chip.xpos + axes[:,2]*THICKNESS/2
        gold = (222,165,58)
        def xy(x,y):
            return project(face+axes[:,0]*x+axes[:,1]*y)

        def rect(x,y,width,height,color):
            draw.polygon([xy(x+i*width/2,y+j*height/2)
                          for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))],fill=color)

        rect(0,0,CHIP_SIZE,CHIP_SIZE,(38,22,71))
        if axes[2,2]>0:
            from benchmarks.pads_optics import _LETTERS
            rect(0,0,2*PAD_OFFSET,BAR_WIDTH,(83,108,119))
            for i,sign in enumerate((-1,1)):
                x = sign*PAD_OFFSET
                rect(x,0,PAD_WIDTH,PAD_WIDTH,gold)
                for points in _LETTERS[i]:
                    draw.line([xy(x+a*.000108,-.00031+b*.000108) for a,b in points],
                              fill=gold,width=max(1,round(pixels*.000017)))
                for row in (-1,1):
                    for w,h in ((.000095,.000009),(.000009,.000095)):
                        rect(sign*.00123,row*.00055,w,h,gold)
        error = state["defocus_m"]
    blur = sigma(error)
    image = image.filter(ImageFilter.GaussianBlur(min(n*.25,pixels*blur)))
    image = image.resize((size,size),Image.Resampling.LANCZOS)
    linear = np.asarray(image,np.float32)/255
    linear *= 1 + _grain(chip,state,size,blur)[::-1,::-1,None]
    return linear


def capture(d, size=512):
    """Render one public camera observation. Its right/up axes are +X/+Y."""
    state = optical_state(d)
    if state["light"]<.002:
        return np.zeros((size,size,3),np.uint8)
    linear = specimen(d,state,size)
    u,v = _sensor(size)
    width = state["field_width_m"]
    # Defocus grows along the tapered shank. Blur softens its silhouette
    # and conserves the projected width in the out-of-focus region.
    tips = sorted(NUMBERS,key=lambda i:d.geom(f"probe/{i}/point").xpos[2])
    for i in tips:
        center = d.geom(f"probe/{i}/point").xpos
        direction = d.body(f"probe/{i}/needle").xpos-center
        direction /= np.linalg.norm(direction)
        distance = center[:2]-state["axis_xy_m"]
        x, y = u*width-distance[0], -v*width-distance[1]
        axis = (x*direction[0]+y*direction[1]) / (1-direction[2]**2)
        axis = np.maximum(axis,0)
        lateral = np.hypot(x-axis*direction[0],y-axis*direction[1])
        wire = TIP_RADIUS+(SHAFT_RADIUS-TIP_RADIUS)*np.minimum(axis/.0025,1.)
        height = center[2]+axis*direction[2]
        blur = np.hypot(sigma(height-state["focus_m"]),width/size*.35)
        near = np.tanh((wire-lateral)/blur*.8)
        far = np.tanh((wire+lateral)/blur*.8)
        opacity = (near+far)*.5
        # Narrow axial highlight from the ring illuminator.
        highlight = .26*np.exp(-3*(lateral/np.hypot(wire*.64,blur))**2)
        for c,tint in enumerate((.84,.92,1.)):
            linear[:,:,c] += opacity*(tint*(.04+highlight)-linear[:,:,c])
    linear *= (state["light"]*(1.-.24*(u*u+v*v)))[:,:,None]
    noise = np.random.default_rng(417+round(d.time*1000))
    linear += noise.standard_normal(linear.shape,dtype=np.float32)*np.sqrt(1e-7+linear/22000)
    linear = np.clip(linear,0,1)
    encoded = np.where(linear<=.0031308,12.92*linear,1.055*linear**(1/2.4)-.055)
    return np.uint8(np.rint(encoded*255))
