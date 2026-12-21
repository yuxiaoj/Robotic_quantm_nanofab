"""Isolation-table gantries, electronics and surrounding workstations."""
from math import cos, pi, sin

import numpy as np

from .decals import decal
from .fabrication_pen import handwrite
from .fabrication_props import reminder, ring
from .geometry import loft
from .optical_trim import flutes, inventory, rounded, scale, sticker, write
from .props import BACK, FRONT, keyboard, monitor, mouse, screw, tower


def head(b, p, r=.003, rot=0):
    """Socket-head steel screw, including the inset Allen socket."""
    b.cyl(p, r, r*.64, "silver", r*.085, rot, False, n=20)
    b.cyl(p, r*.48, r*.66, "black", rot=rot, collide=False, n=6)


# Lower the lip of the iris drawer while retaining its handle, runners,
# and the stored kit positions used by the assembly tasks.
DRAWER_TRIM_MM = 12.


def free_drawer(spec):
    """Remove the mounting flanges and leave an air gap under the slab."""
    shapes = spec["shapes"]
    for body in spec["bodies"]:
        if body["id"] not in ("drawer.root", "drawer.tray"):
            continue
        for layer in ("draw", "hit"):
            parts = []
            for item in body[layer]:
                shape = shapes[item[0]]
                if item[1][2] > 60.:  # mounting flange and its screws
                    continue
                if shape[0] == "box" and shape[3] > 60.:
                    item[1][2] -= DRAWER_TRIM_MM/2
                    item[0] = len(shapes)
                    shapes.append([*shape[:3], shape[3]-DRAWER_TRIM_MM, *shape[4:]])
                parts.append(item)
            body[layer] = parts


def drawer_contacts(root):
    """Match the native collision boxes to the shorter sheet-metal sides."""
    for name in ("drawer.root", "drawer.tray"):
        body = root.find(f".//body[@name='{name}']")
        if body is None:
            continue
        for box in body.findall("geom[@type='box']"):
            pos = np.fromstring(box.get("pos"), sep=" ")
            size = np.fromstring(box.get("size"), sep=" ")
            if pos[2] > .060:
                body.remove(box)
            elif size[2] > .030:
                size[2] -= DRAWER_TRIM_MM / 2000
                pos[2] -= DRAWER_TRIM_MM / 2000
                box.set("pos", " ".join(map(str, pos)))
                box.set("size", " ".join(map(str, size)))


def drawer_stand(room, spec):
    """A floor-standing welded bridge above the movable laser chiller."""
    x, y, z = np.asarray(spec["start"]["poses"]["drawer.root"]["p"])*.001
    stand = room.body("drawer_stand", (x, y, room.floor))
    top = z-room.floor-.0015  # underside of the 3 mm drawer floor
    left, right = -.259, .315
    front, rear = -.055, .342
    tube = .025
    for xx in (left, right):
        for yy in (front, rear):
            stand.cyl((xx,yy,.006), .024, .012, "rubber", .0018)
            stand.cyl((xx,yy,.019), .006, .014, "silver", .0004)
            stand.cyl((xx,yy,.023), .010, .006, "steel", .0005, n=6)
            stand.box((xx,yy,(top+.026)/2), (tube,tube,top-.026), "oxide", .0016)
        for height in (.076, top-tube/2):
            stand.box((xx,(front+rear)/2,height), (tube,rear-front-tube,tube),
                      "oxide", .0015)
    for yy in (front, .062, rear):
        stand.box(((left+right)/2,yy,top-tube/2), (right-left-tube,tube,tube),
                  "oxide", .0015)
    for xx in (-.103,.103):
        for yy in (front,.062):
            head(stand,(xx,yy,top-tube),.004,(pi,0,0))


def extrusion(b, center, size, mat):
    """Deep parallel T-slots between the machined lips on all four sides."""
    center, size = np.asarray(center), np.asarray(size)
    mat = "rail" if mat=="anodized" else "rail_bare"
    axis = np.argmax(size)
    depth = .0044
    core = size.copy()
    core[np.arange(3)!=axis] -= 2*depth
    b.box(center, size, None)
    b.box(center, core, "gasket", .00045, collide=False)
    for side in range(3):
        if side == axis:
            continue
        perp = 3 - axis - side
        panel = size.copy()
        panel[side] = depth
        end = size[perp]*.5 - (depth if side<perp else 0)
        slot = size[perp]*.25
        gap = .046*size[perp]
        for sign in (-1, 1):
            at = center.copy()
            at[side] += sign*(size[side]-depth)/2
            for lo,hi in ((-end,-slot-gap),(-slot+gap,slot-gap),(slot+gap,end)):
                panel[perp] = hi-lo
                at[perp] = center[perp]+(lo+hi)/2
                b.box(at,panel,mat,.00043,collide=False)


def _gantry(r, left, right):
    """Floor frame around the laser end of the attoDRY table (photo 297)."""
    b = r.body("extrusion_frame")
    front, back, top = -.084, 2.134, 1.13
    base = r.floor + .042
    metal = "anodized"
    for x in (left, right):
        for y in (front, back):
            b.cyl((x, y, r.floor+.007), .058, .014, "rubber", .001)
            b.cyl((x, y, r.floor+.015), .058, .013, "silver", .002)
            b.cyl((x, y, r.floor+.031), .018, .026, "chrome", .001)
            extrusion(b, (x, y, (base+top)/2), (.072, .072, top-base), metal)
            sx, sy = (1 if x == left else -1), (1 if y == front else -1)
            # End plates sandwich each T joint.
            for side in (-1, 1):
                yy = y + side*.04
                b.box((x+sx*.035, yy, top-.06), (.14, .007, .116),
                      "oxide", .003, collide=False)
                for dx in (-.018, .018, .054, .088):
                    for dz in (.018, .054, .093):
                        head(b, (x+sx*dx, yy+side*.004, top-dz), .0044, FRONT)
            b.box((x+sx*.195, y, top-.23), (.45, .041, .044),
                  metal, .002, rot=(0, -sx*.775, 0))
            # The rear shelf's hanger drops along the centre of this rail.
            # Fit its diagonal brace on the outer land, beside the rod.
            brace_x, width = (x-sx*.023, .024) if y == back else (x, .041)
            b.box((brace_x, y+sy*.196, top-.23), (width, .45, .044),
                  metal, .002, rot=(sy*.775, 0, 0))
        extrusion(b, (x, (front+back)/2, top-.036), (.072, back-front-.072, .072), metal)
    for y in (front, back):
        for z in (top-.036, -.10, -.22):
            extrusion(b, ((left+right)/2, y, z), (right-left-.072, .072, .072), metal)
    for x,angle in ((1.6,.15),(2.49,-.21)):
        tape(b,x,front-.036,-.064,"tape",angle,width=.027,drop=.071)


def _hanger(b, x, y, top, support, metal):
    """Threaded rod, double nut, clamping washers and a bolted anchor plate."""
    b.rod((x,y,top-.109), (x,y,support), .007, "steel")
    for z in (top-.085, top-.097, top+.009, support-.012):
        b.cyl((x,y,z),.014,.012,"silver",.00057,n=6,collide=False)
    for z in (top-.0775, top+.0015):
        b.box((x,y,z),(.037,.038,.003),"steel",.00028,collide=False)
    b.box((x,y,support),(.092,.062,.012),metal,.002)
    for dx in (-.018,.018):
        for dy in (-.018,.018):
            head(b,(x+dx,y+dy,support-.0068),.0037)
    # Threads on the adjustment length above the upper lock nut.
    thread=[(.007+.00064*(j%2), j*.001) for j in range(37)]
    b.lathe((x,y,top+.015),thread,"silver",n=16)


def _bridge(b, x, ceiling):
    """Carry both right-hand hangers across the recessed ceiling luminaire."""
    z = ceiling-.094
    extrusion(b,(x,1.036,z),(.044,1.490,.048),"steel")
    for y in (.328,1.745):
        b.rod((x,y,z-.040),(x,y,ceiling),.007,"steel")
        b.cyl((x,y,z-.030),.014,.012,"silver",.0005,n=6,collide=False)
        b.box((x,y,ceiling-.007),(.082,.062,.014),"steel",.0017)
        for dx in (-.031,.031):
            head(b,(x+dx,y,ceiling-.015),.004)
    return z-.030


def _shelf(r, name, x0, x1, y, d, top, support, metal):
    """Suspended electronics shelf resting on two structural channels."""
    b = r.body(name)
    w = x1 - x0 + .06
    x = (x0 + x1)/2
    b.box((x, y+d/2, top-.008), (w, d, .016), "oxide", .002)
    ends = (support, support)
    if name=="instrument_shelf" and r.name=="montana":
        ends = (support,_bridge(b,x1,r.ceiling))
    for rim in (y+.024, y+d-.024):
        extrusion(b, (x, rim, top-.046), (w, .048, .060), metal)
        # Only the front edge of the lower tray hangs from the channel.
        # Both rear bolts meet the steel shelf skin above the channel.
        offset = .060 if name=="lower_tray" and rim>y+d/2 else 0.
        for xx, height in zip((x0,x1),ends):
            _hanger(b,xx,rim,top,height+offset,metal)
    return b


def _tray_conduit(tray, x, a, b, z, ceiling, finish):
    """A continuous run on the basket, with a 165 mm sweep up at each end."""
    bend = .165
    radius = .011
    stations = [(a, ceiling+.001, -pi/2)]
    for center, start in ((a+bend, -pi/2), (b-bend, 0)):
        arc = [(center+bend*sin(t), z+bend*(1-cos(t)), t)
               for t in np.linspace(start, start+pi/2, 19)]
        stations.extend(arc)
        # The basket already bounds the horizontal run. Short cylinders
        # match the curved exits within 1.5 mm of their visual sweep.
        guides = [(x,y,h) for y,h,_ in arc[::3]]
        for p, q in zip(guides, guides[1:]):
            tray.rod(p, q, radius, None)
    stations.append((b, ceiling+.001, pi/2))

    # Orient each section normal to the tangent through both elbows.
    theta = np.arange(20)*2*pi/20
    u, v = radius*np.cos(theta), radius*np.sin(theta)
    sections = [np.column_stack((x+u, y+v*sin(angle), height-v*cos(angle)))
                for y, height, angle in stations]
    loft(tray, sections, finish, closed=False)
    for y in (a, b):
        ring(tray, (x,y,ceiling-.003), .01275, radius, .008, "gasket", segments=24)
        ring(tray, (x,y,ceiling-.008), .0121, radius, .002, "steel", segments=24)
        tray.rod((x,y,z+bend), (x,y,ceiling), radius, None)


def _carrier(r, x, a, b, z):
    """Suspended wire basket with captive utility conduit underneath the grid."""
    arm = r.body("ceiling_tray")
    for s in (-1, 1):
        for h in (0, .074):
            arm.rod((x+s*.129, a, z+h), (x+s*.129, b, z+h), .005, "anodized")
    for y in np.arange(a, b, .109):
        arm.rod((x-.13, y, z), (x+.13, y, z), .003, "black", False, n=10)
        for side in (-1, 1):
            arm.rod((x+side*.129, y, z), (x+side*.129, y, z+.074),
                    .003, "black", False, n=10)
    for y in (a+.08, (a+b)/2, b-.08):
        arm.box((x, y, z-.012), (.33, .025, .024), "steel", .001)
        for xx in (x-.15, x+.15):
            arm.rod((xx, y, z-.019), (xx, y, r.ceiling), .005, "silver")
    arm.box((x, (a+b)/2, z+.008), (.246, b-a, .022), None)
    for i, color in enumerate(("anodized", "rubber", "green", "rubber", "rubber", "silver")):
        xx = x-.10+i*.026
        if r.optical:
            _tray_conduit(arm, xx, a, b, z+.014, r.ceiling, color)
        else:
            arm.rod((xx, a, z+.014), (xx, b, z+.014), .011, color, False)
    for y in np.arange(a+.23, b, .62):
        arm.box((x-.04, y, z+.027), (.164, .008, .005), "plastic", .002, collide=False)


def _socket(b, x, y, z, style="BNC"):
    rad = .00475 if style=="BNC" else .00362
    b.cyl((x,y-.001,z),rad*1.51,.003,"steel",.00021,FRONT,False,n=6)
    profile = [(rad,.001),(rad,.013),(rad-.00029,.0134),
               (.857*rad,.0134),(.815*rad,.013),(.815*rad,.001)]
    b.lathe((x,y,z),profile,"chrome",FRONT,32)
    if style=="BNC":
        b.cyl((x,y-.0094,z),.00091,rad*2.38,"steel",.00011,(0,pi/2,0),False,n=12)
    b.cyl((x,y-.009,z),rad*.736,.0043,"white",.00027,FRONT,False)
    ring(b,(x,y-.01122,z),rad*.214,rad*.134,.00068,"brass",FRONT,segments=16)
    b.cyl((x,y-.01119,z),rad*.135,.00018,"black",rot=FRONT,collide=False,n=16)


def _knob(b, x, y, z, rad=.013, color="charcoal"):
    b.cyl((x, y-.002, z), rad*1.06, .004, "steel", .0004, FRONT, False)
    flutes(b,(x,y-.01,z),rad,.014,color,FRONT,teeth=30 if rad>.01 else 22)
    b.cyl((x, y-.017, z), rad*.845, .0018, color, .00046, FRONT, False)
    a = sin((x+.02)*431-z*15)*.938
    ink = "black" if color in ("steel","silver","white","ivory") else "label"
    at = (x+.57*rad*sin(a),y-.01796,z+.57*rad*cos(a))
    b.box(at,(max(.00054,rad*.049),.0001,rad*.41),ink,rot=(0,a,0),collide=False)


def _fan(b, x, y, z, radius):
    b.cyl((x,y+.00043,z),radius,.00086,"black",rot=BACK,collide=False)
    b.cyl((x,y+.00144,z),radius*.332,.0012,"charcoal",.00032,BACK,False)
    # Swept plastic blades behind the wire finger guard.
    vertices, faces = [], []
    for a in np.arange(7)*2*pi/7:
        for j in range(9):
            r = radius*(.316+j*.074)
            for side in (0,1):
                t = a+.564*side+.009*j*j
                vertices.append((x+r*cos(t),y+.00094+side*.00118,z+r*sin(t)))
            if j:
                k = len(vertices)
                faces.append((k-4,k-3,k-1,k-2))
    b.mesh(vertices,faces,"plastic",True)
    for a in (.20, .39, .57, .75, .93):
        radius_i = a*radius
        b.lathe((x, y+.003, z), ((radius_i, -.0009), (radius_i+.0009, 0),
                                  (radius_i, .0009), (radius_i-.0009, 0)),
                "steel", rot=BACK, n=32)
    for s in (-1, 1):
        for t in (-1, 1):
            b.rod((x+.12*s*radius, y+.004, z+.12*t*radius),
                  (x+.88*s*radius, y+.004, z+.88*t*radius), .0012, "silver", False, n=10)
            screw(b, (x+.88*s*radius, y+.005, z+.88*t*radius))


# Width, depth, height with feet. Photo 303 shows the large modular
# controller and digital laser source below the suspended power bus.
CASES = {
    "piezo": (.482, .341, .151, "oxide"),
    "laser": (.482, .340, .106, "oxide"),
    "dmm": (.308, .287, .091, "panel"),
    "counter": (.421, .318, .094, "panel"),
    "supply": (.252, .296, .124, "cream"),
    "delay": (.449, .331, .093, "anodized"),
    "scope": (.325, .211, .159, "ivory"),
    "shutter": (.221, .330, .116, "oxide"),
    "patch": (.178, .255, .086, "aluminum"),
}


def _lcd(b, pos, w, h, color, values, live=False):
    x, y, z = pos
    b.box((x, y-.001, z), (w+.008, .004, h+.008), "charcoal", .0016, collide=False)
    b.box((x, y-.0031, z), (w, .0008, h), color, .00036, collide=False)
    for k, row in enumerate(values):
        yy = (.5 - (k+.5)/len(values))*h
        text_color = "label" if color=="lcd" else "black"
        size = min(.46*h/len(values), w*.88/max(1, len(row)))
        b.text(row, (x, y-.00362, z+yy), size, text_color, FRONT, font="mono",
               live=live and k>0)
    rounded(b,(x,y-.00393,z),(w+.002,h+.002,.00045),.0011,
            "bezel_lens",FRONT,.00011)


def _face_key(b,x,y,z,w,h,legend,mat="cream",ink="carbon"):
    rounded(b,(x,y-.0005,z),(w+.0016,h+.0016,.001),h*.42,"charcoal",FRONT)
    rounded(b,(x,y-.0021,z),(w,h,.0054),h*.37,mat,FRONT,.0013)
    if legend:
        size = min(.42*h,.84*w/len(legend))
        b.text(legend,(x,y-.00491,z),size,ink,FRONT,font="bold")


def _bench_panel(b,kind,w,h,y):
    """Keep the three cabled ports while varying the controls by instrument."""
    titles = {"counter":"53132A    UNIVERSAL COUNTER    •    225 MHz",
              "supply":"DC POWER SUPPLY    0–30 V", "scope":"DIGITAL STORAGE OSCILLOSCOPE",
              "delay":"DIGITAL DELAY GENERATOR", "dmm":"PRECISION MULTIMETER",
              "shutter":"DUAL SHUTTER   •   TTL"}
    dark = kind in ("shutter","delay")
    ink = "label" if dark else "carbon"
    key = "charcoal" if dark else "cream"
    b.text(titles[kind],(-.38*w,y,h-.009),.0038,ink,FRONT,align="LEFT",font="bold")
    b.box((-.442*w,y-.002,.026),(.017,.005,.021),"gasket",.0013,collide=False)
    b.box((-.442*w,y-.005,.026),(.0128,.0045,.017),"black",.0012,
          rot=(-.23,0,0),collide=False)
    b.text("I\nO",(-.442*w,y-.00735,.0264),.0035,"label",(pi/2-.23,0,0))
    b.text("POWER",(-.442*w,y,.042),.0028,ink,FRONT)
    led = "gasket" if kind=="dmm" or b.name=="stored_counter" else "ld_enable"
    b.cyl((-.442*w,y-.001,h*.64),.003,.002,"steel",.00042,FRONT,False)
    b.sphere((-.442*w,y-.002,h*.64),.00187,led,collide=False)
    tags = {"counter":("1   50 Ω","2   50 Ω","EXT"),"scope":("CH 1","CH 2","EXT TRIG"),
            "dmm":("HI","LO","SENSE"),"delay":("T₀","AB","CD")}.get(kind,("EXT","A","B"))
    for i,legend in enumerate(tags):
        x = (.18+.12*i)*w
        _socket(b,x,y,h*.227)
        b.text(legend,(x,y,h*.227+.011),.00256,ink,FRONT,font="bold")
    if kind=="dmm":
        _lcd(b,(-.172*w,y,.554*h),.381*w,.53*h,"lcd",())
        for i,txt in enumerate(("DC","AC","Ω","Hz","AUTO")):
            _face_key(b,.085*w,y,h*(.803-.114*i),.015,.0063,txt,"panel")
        for i,t in enumerate(("SHIFT","TRIG","HOLD","STORE")):
            _face_key(b,(-.322+i*.098)*w,y,.19*h,.020,.0063,t)
        _knob(b,w*.252,y,h*.671,.015,key)
        b.text("RANGE  /  MENU",(w*.25,y,.417*h),.0027,ink,FRONT)
        inventory(b,(.402*w,y,.731*h),"DMM  4386",.035,rot=FRONT)
        return
    if kind in ("counter","delay"):
        inactive = b.name=="stored_counter"
        values = ("CH1       Frq","79.999845 MHz") if kind=="counter" else ("T + 0.250 ns","TRIG   EXT")
        _lcd(b,(-.292*w,y,.589*h),.184*w,.31*h,
             "lcd" if inactive else "lcdbg",() if inactive else values)
        bank = ("FREQ","TIME","RATIO") if kind=="counter" else ("TRIG","EDGE","DELAY")
        for i,legend in enumerate(bank):
            _face_key(b,-.15*w,y,(.724-.141*i)*h,.019,.0076,legend,key,ink)
        for i,(dx,dz) in enumerate(((-1,0),(1,0),(0,1),(0,-1))):
            _face_key(b,-.025*w+dx*.0134,y,h*.61+dz*.0124,
                      .0115,.009,("◀","▶","▲","▼")[i],key,ink)
        b.text("ADJUST",(-.025*w,y,.334*h),.0027,ink,FRONT)
        rounded(b,(.214*w,y-.00013,.631*h),(.239*w,.426*h,.0003),.006,
                "oxide" if dark else "bezel_silver",FRONT)
        for j in range(3):
            for i in range(4):
                v = str(7+i-3*j) if i<3 else ("−",".","0")[j]
                _face_key(b,(.131+.055*i)*w,y-.0005,h*(.769-j*.134),.017,.008,v,key,ink)
        for j,t in enumerate(("Reset","Local","Enter")):
            _face_key(b,w*.394,y,h*(.786-j*.133),.025,.0079,t,key,ink)
        for j,t in enumerate(("Gate","Trigger","Limit","Math","Offset")):
            _face_key(b,w*(-.352+j*.065),y,.24*h,.022,.0074,t,key,ink)
        return
    if kind=="scope":
        _lcd(b,(-.14*w,y,.56*h),.50*w,.637*h,"lcd",())
        for j in range(9):
            b.box((-.14*w,y-.00353,.55*h+(j-4)*.0108),(.138,.000022,.00018),
                  "slate",collide=False)
        for i in range(11):
            b.box((-.14*w+(i-5)*.0138,y-.00355,.55*h),(.00018,.000024,.0864),
                  "slate",collide=False)
        b.box((-.14*w,y-.00358,.55*h),(.138,.000024,.00035),"yellow",collide=False)
        b.text("CH 1    100 mV    DC                           10 ns",
               (-.14*w,y-.0036,.844*h),.0035,"backlight",FRONT,font="mono")
        for i,t in enumerate(("CURSORS","ACQUIRE","DISPLAY","MATH","SAVE")):
            _face_key(b,w*(-.331+i*.098),y,.147*h,.023,.008,t)
        for i,t in enumerate(("VERTICAL","HORIZONTAL","TRIGGER")):
            x = w*(.187+i*.114)
            b.text(t,(x,y,.792*h),.00297,ink,FRONT)
            _face_key(b,x,y,.885*h,.025,.010,("CH1","CH2","RUN")[i],
                      ("yellow","icy","green")[i])
            _knob(b,x,y,.676*h,.0085,"ivory")
            _knob(b,x,y,.464*h,.012,key)
        return
    rows = ("15.025 V"," 0.004 A") if kind=="supply" else ("ENABLE  02","TRIG    EXT")
    _lcd(b,(-.152*w,y,.603*h),.436*w,.417*h,"lcd" if dark else "icy",rows)
    modes = ("MODE","TIME","EXT","CLOSE") if dark else ("LIMIT","SET","OVP","I/O")
    for j,t in enumerate(modes):
        mat = "laser_red" if j==3 else key
        _face_key(b,(-.316+.112*j)*w,y,.236*h,.019,.011,t,mat,"label" if j==3 else ink)
    for j,t in enumerate(("OPEN","PERIOD") if dark else ("VOLT","CURRENT")):
        x = w*(.197+.196*j)
        _knob(b,x,y,.632*h,.012,key)
        scale(b,(x,y-.0001,.632*h),.017,-.16*pi,1.18*pi,20,ink,FRONT)
        b.text(t,(x,y,.838*h),.0034,ink,FRONT,font="bold")


def _front(b, kind):
    w, d, h, color = CASES[kind]
    y = -d/2-.0008
    if kind in ("laser", "piezo"):
        b.box((0, y, h*.51), (w-.043, .003, h-.023), "panel", .001, collide=False)
        b.box((-.177, y-.002, h*.51), (.074, .002, h-.023),
              "laser_red", .0008, collide=False)
        y -= .0031
        for side in (-1,1):
            x = side*.231
            rounded(b,(x,y+.003,.54*h),(.019,h-.008,.003),.0026,"anodized",FRONT)
            for z in (.014,h-.009):
                rounded(b,(x,y+.0013,z),(.0117,.007,.00042),.0034,"black",FRONT)
                head(b,(x,y+.00098,z),.0032,FRONT)
        title = "THORLABS" if kind=="laser" else "attocube"
        b.text(title, (-.175, y, h-.020), .006, "label", FRONT, font="bold")
        if kind == "laser":
            _knob(b, -.178, y, .046, .015)
            b.cyl((-.178,y-.018,.046),.0125,.00053,"bezel_silver",.00018,FRONT,False)
            scale(b,(-.178,y-.00018,.046),.019,-.13*pi,1.13*pi,24,"label",FRONT,every=4)
            b.text("ADJUST  •  PUSH",(-.177,y-.00014,.021),.00275,"label",FRONT)
            source = "DPSS" if b.name == "drive_laser" else "Ti:Sa"
            _lcd(b, (-.086, y, .050), .091, .054, "icy",
                 ("TEC     "+source, source+" nm", source+" power", source+" mode"), live=True)
            for row,legend in zip((.028,.050,.072),("Select","Range","Mode")):
                for col,arrow in ((-.025,"◀"),(-.006,"▶")):
                    _face_key(b,col,y,row,.012,.009,arrow,"black","panel")
                b.text(legend,(.006,y,row),.0032,"charcoal",FRONT,align="LEFT")
            b.text("LASER DIODE CONTROLLER", (.106, y, .079), .004, "carbon", FRONT)
            b.text("CURRENT MON.",(.176,y,.052),.003,"carbon",FRONT)
            _socket(b, .176, y, .034)
            inventory(b,(.106,y-.00007,.031),"LD  0532" if source=="DPSS" else "LD  0800",
                      .061,rot=(pi/2,-.026,0))
        else:
            position = ("EXT", "PIEZO", "SYNC")
            if b.name == "drive_piezo":
                position = ("STAGE    mm", "STAGE X", "STAGE Y", "STAGE Z")
            _lcd(b, (-.174, y, .088), .058, .049, "icy", position, live=b.name=="drive_piezo")
            for xx,title in ((-.194,"SCAN"),(-.155,"STEP")):
                _knob(b, xx, y, .034, .007)
                b.text(title,(xx,y,.049),.0032,"stock",FRONT)
            b.text("ANC300",(-.175,y,.019),.0037,"label",FRONT,font="bold")
            for slot in range(7):
                xx = -.113 + slot*.051
                b.box((xx, y-.001, .078), (.050, .003, .126), "panel", .0006, collide=False)
                for z in (.018, .137):
                    screw(b, (xx, y-.0027, z), direction=-1)
                if slot >= 5:
                    _knob(b, xx, y-.003, .089, .008)
                    scale(b,(xx,y-.00277,.089),.011,-.24*pi,1.24*pi,24,"carbon",FRONT,every=4)
                    _socket(b, xx, y-.003, .045, "SMB")
                    _socket(b,xx,y-.003,.067,"SMB")
                    b.text("ANM", (xx, y-.0028, .129), .003, "black", FRONT,font="bold")
                    b.text("IN",(xx-.012,y-.0028,.067),.0025,"black",FRONT)
                    b.text("HV",(xx-.012,y-.0028,.045),.0025,"black",FRONT)
                    b.cyl((xx, y-.003, .119), .0016, .0012, "ld_ready", rot=FRONT, collide=False)
                    b.cyl((xx+.012,y-.003,.119),.0016,.00125,"oxide",rot=FRONT,collide=False)
                    b.text("GND   ON    SCAN",(xx,y-.00276,.112),.0024,"carbon",FRONT)
                    sticker(b,(xx,y-.00277,.028),.029,.009,"stock",FRONT)
                    write(b,"CH "+str(slot-4),(xx,y-.00293,.028),.0044,FRONT)
        return
    if kind == "patch":
        for row in range(2):
            for col in range(6):
                x = -.064+.026*col
                _socket(b, x, y, .031+row*.033)
                b.text(str(row*6+col+1), (x, y-.00015, .018+row*.033),
                       .0034, "charcoal", FRONT, font="bold")
        return
    _bench_panel(b,kind,w,h,y)


def _rear(b,kind,w,d,h):
    y = d/2
    ink = "label" if kind in ("shutter","laser","piezo","delay") else "carbon"
    for x in (-w/2+.009,w/2-.009):
        for z in (.016,h-.008):
            head(b,(x,y,z),.0023,BACK)
    if kind=="patch":
        # A passive feedthrough panel has matching rear ports and no power supply.
        for row in range(2):
            for col in range(6):
                x,z = -.064+.026*col,.031+row*.033
                b.cyl((x,y+.004,z),.005,.009,"steel",.00034,BACK,False)
                b.cyl((x,y+.0086,z),.004,.00043,"black",rot=BACK,collide=False)
        return
    _fan(b,-.292*w,y,h*.53,min(h*.34,w*.131))
    for i,tag in enumerate(("A","B","EXT","GATE")):
        x,z = -.024+.024*i,.55*h
        b.cyl((x,y+.001,z),.007,.0026,"steel",.00024,BACK,False,n=6)
        ring(b,(x,y+.007,z),.0051,.0043,.012,"chrome",BACK)
        b.cyl((x,y+.009,z),.0041,.003,"ivory",rot=BACK,collide=False)
        b.cyl((x,y+.0104,z),.00147,.001,"brass",rot=BACK,collide=False)
        b.cyl((x,y+.011,z),.00092,.00022,"black",rot=BACK,collide=False)
        b.text(tag,(x,y+.00024,z-.012),.0028,ink,BACK)
    # IEC inlet with fuse tray, stamped earth pin and rocker.
    x=.369*w
    rounded(b,(x,y+.001,.034),(.039,.043,.0026),.0043,"plastic",BACK,.0008)
    rounded(b,(x,y+.0024,.026),(.028,.018,.001),.003,"gasket",BACK)
    b.box((x,y+.0024,.044),(.021,.006,.012),"black",.0011,rot=(0,0,-.168),collide=False)
    b.text("I    O",(x,y+.00567,.044),.0041,"label",(pi/2,0,pi-.168))
    for offset in (-.007,0,.007):
        b.box((x+offset,y+.0033,.027 if offset==0 else .023),(.0019,.0022,.0032),
              "silver",.00032,collide=False)
    b.text("100–240 V   AC",(x,y+.00031,.061),.0029,ink,BACK,font="bold")
    width = min(.148,.37*w)
    rounded(b,(.011,y+.00031,h-.017),(width,.021,.00034),.0011,"black",BACK)
    b.text("EMC   •   50/60 Hz     CE     FUSE  2AT",(.011,y+.00056,h-.013),
           width*.026,"label",BACK,font="mono")
    b.text("DISCONNECT SUPPLY BEFORE SERVICE",(.011,y+.00056,h-.021),
           width*.024,"panel",BACK)
    if h>.1:
        # DE-9 metal rim, staggered rows and tapped jack posts.
        x,z = -.017,.027
        rounded(b,(x,y+.002,z),(.023,.0114,.006),.0034,"silver",BACK)
        rounded(b,(x,y+.005,z),(.021,.0097,.001),.0029,"black",BACK)
        for k in range(9):
            b.cyl((x+.00143*(k-4),y+.006,z+.00146*(-1)**k),.00045,.0016,
                  "brass",rot=BACK,collide=False,n=8)
        for side in (-1,1):
            p = (x+side*.014,y+.005,z)
            b.cyl(p,.0032,.008,"steel",rot=BACK,collide=False,n=6)
            b.cyl(p,.0014,.0082,"black",rot=BACK,collide=False,n=12)
        b.text("RS-232",(x,y+.0002,.0395),.0029,ink,BACK)
        inventory(b,(.36*w,y+.00026,h-.021),"AS  "+str(round(d*w*41475)),
                  min(.064,w*.176),rot=(pi/2,.033,pi))


def unit(r, name, kind, base, yaw=0):
    w, d, h, color = CASES[kind]
    b = r.body(name, base, yaw, mass=max(.85, w*d*h*260))
    # Convex envelope includes the feet. Vented cover and end caps remain
    # separate in the editable model.
    b.box((0,0,h/2), (w,d,h), None)
    for x in (.38*w,-.38*w):
        for y in (.37*d,-.37*d):
            b.cyl((x,y,.004), .011, .008, "rubber", .0014, collide=False)
    b.box((0, 0, (h+.008)/2), (w-.005, d, h-.008), color, .0035, collide=False)
    for side in (-1,1):
        x = side*(w/2-.00245)
        b.box((x,0,.024),(.00031,d-.007,.0011),"black",collide=False)
        rot = (pi/2,0,side*pi/2)
        for y in (-.435*d,.445*d):
            for z in (.029,h-.007):
                head(b,(x,y,z),.00228,rot)
        if kind!="patch":
            for k in range(15):
                b.box((x,.122*d+(k-7)*.008,.567*h),(.00033,.0032,.363*h),
                      "gasket",collide=False)
        for z in (.015,h-.009):
            screw(b, (side*(w/2-.013), -d/2, z), direction=-1)
        if kind in ("scope","dmm","counter","supply"):
            b.box((x,-d*.445,.515*h),(.004,d*.092,.946*h),
                  "oxide" if kind=="scope" else "bezel_silver",.0013,collide=False)
            b.cyl((x,-d*.184,.512*h),.023,.0023,"plastic",.00045,rot,False)
            flutes(b,(x,-d*.184,.512*h),.0124,.0044,"bezel_silver",rot,teeth=22)
    _rear(b,kind,w,d,h)
    if name in ("drive_piezo","lock_piezo","read_scope","tune_supply","aux_piezo"):
        inventory(b,(w*.245,-d*.346,h+.00024),"OPT  "+str(int(w*h*35000)))
        sticker(b,(.048,d/2+.00029,.022),.044,.014,"thermal",(pi/2,-.041,pi))
        write(b,"REF / 2",(.048,d/2+.00041,.022),.0061,BACK)
    _front(b, kind)
    return b


def _stack(r, name, kinds, x, y, z, backwards=False):
    """Align a stack of instruments with the front edge of a shelf."""
    for j,kind in enumerate(kinds.split()):
        _, d, h, _ = CASES[kind]
        # Offset the top unit just enough to avoid coincident vertical faces.
        yaw = (pi if backwards else 0) + j*.008
        unit(r, name+"_"+kind, kind, (x-.005*j, y+d/2+.006*j, z), yaw)
        z += h


def tape(b, x, y, z, color, tilt, width=.041, drop=.058, top=.024):
    """Adhered strip creased over a right-angle lip, with two hand-torn ends."""
    rng = np.random.default_rng(int(abs(x+y)*1e5))
    across = np.linspace(-.5,.5,26)
    vertices, faces = [], []
    for j,t in enumerate((-1., -.63, -.2, -.015, 0., .02, .32, .86, 1.)):
        for i,u in enumerate(across):
            distance = t * (top if t<0 else drop)
            if abs(t) == 1:
                distance += width*(rng.uniform(-.035,.027) + u*tilt)
            # Adhesive wrinkle ending just below the bend.
            lift = .00081*np.exp(-3.4*t*t-443*(u-.314+t*.136)**2)
            rise = .00031 + lift
            px = x + u*width - distance*tilt
            py = y - distance if t<0 else y-rise
            pz = z - distance if t>0 else z+rise
            vertices.append((px,py,pz))
            if i and j:
                k = len(vertices)-1
                faces.append((k-1,k,k-len(across),k-len(across)-1))
    b.mesh(vertices,faces,color,True)


def _task_lights(r, y, z):
    """Strip lamps clipped beneath the rack illuminate the tapped steel."""
    b = r.bodies["instrument_shelf"]
    for x,power in ((.978,4.09),(2.273,3.42)):
        b.box((x,y,z-.038),(.706,.054,.044),"aluminum",.006)
        for s in (-1,1):
            b.box((x+s*.335,y,z-.042),(.035,.056,.045),"black",.002,collide=False)
        b.box((x,y,z-.061),(.639,.031,.008),"diffuser",.003,collide=False)
        r.lights.append(((x,y,z-.066),(.637,.029),(.918,.976,1.),power))


def install_racks(r):
    if r.name == "montana":
        _carrier(r, -.10, -.90, 3.50, 1.42)
        front = _shelf(r, "instrument_shelf", .25, 2.88, .395, .482, .900,
                       r.ceiling, "steel")
        _task_lights(r, .514, .900)
        _shelf(r, "rear_shelf", .14, 2.85, 1.62, .488, .847, r.ceiling, "steel")
        _shelf(r, "lower_tray", .81, 1.70, 1.653, .37, .58, .765, "steel")
        tower(r, "controller_pc", (.969, .631, .90))
        for name, kinds, x in (
            ("near", "patch", .463), ("pico", "shutter", .693),
            ("drive", "piezo laser", 1.366), ("count", "dmm counter", 2.064),
            ("read", "scope", 2.606)):
            _stack(r, name, kinds, x, .401, .90)
        _stack(r, "time", "delay", .503, 1.624, .847)
        _stack(r, "loop", "patch", .947, 1.629, .847)
        _stack(r, "omni", "laser shutter", 1.665, 1.639, .847, True)
        _stack(r, "aux", "piezo", 2.449, 1.622, .847)
        _stack(r, "tune", "supply", 1.016, 1.661, .58)
        _stack(r, "clock", "counter", 1.399, 1.663, .58)
        for x, color in ((1.822,"tape"), (1.868,"black"), (2.373,"red")):
            tape(front, x, .395, .900, color, .07)
    else:
        _gantry(r, -.080, 2.827)
        # Stop the basket and rear hanger in front of the transverse HVAC duct.
        _carrier(r, .315, -.56, 2.70, 1.36)
        _shelf(r, "instrument_shelf", -.08, 2.827, .32, .445, .755, 1.052, "anodized")
        _task_lights(r, .563, .755)
        back = _shelf(r, "rear_shelf", -.08, 2.827, 1.46, .464, .817, 1.052, "anodized")
        tape(back, 1.15, 1.46, .817, "tape", -.17)
        _stack(r, "near", "patch", .153, .324, .755)
        _stack(r, "drive", "piezo laser", .649, .332, .755)
        _stack(r, "read", "scope", 1.279, .331, .755, True)
        _stack(r, "lock", "piezo", 1.873, .326, .755, True)
        _stack(r, "pico", "shutter", 2.258, .321, .755, True)
        _stack(r, "sync", "patch", 2.536, .323, .755)
        _stack(r, "time", "delay", .624, 1.464, .817)
        _stack(r, "loop", "patch", 1.047, 1.462, .817)
        _stack(r, "bias", "supply dmm", 1.419, 1.471, .817, True)
        _stack(r, "clock", "counter", 2.001, 1.467, .817)
        _stack(r, "aux", "piezo", 2.527, 1.464, .817)


def _bench(r, name, base, yaw, width):
    """Freestanding test bench with a laminate top and a drawer pedestal."""
    h = base[2]-r.floor
    b = r.body(name, base, yaw)
    b.box((0, 0, -.021), (width, .711, .042), "wood", .003)
    surface = r.material("lab_laminate", "d7cdb7", rough=.43, style="paint")
    b.box((0, 0, -.0013), (width-.002, .709, .0027), surface, .001, collide=False)
    for x in (.057-width/2, width/2-.057):
        for y in (-.291, .291):
            b.box((x, y, -(h-.004)/2), (.046, .046, h-.088), "panel", .003)
            b.cyl((x, y, .012-h), .028, .024, "rubber", .003)
            b.cyl((x, y, .034-h), .010, .025, "chrome")
        b.box((x, 0, .141-h), (.041, .551, .043), "panel", .002)
    for y in (-.287, .287):
        b.box((0, y, -.073), (width-.12, .032, .061), "panel", .002)
    x = width/2-.295
    dtop = -.102
    b.box((x, 0, (dtop-h)/2), (.416, .604, h+dtop), "cream", .004)
    for j, depth in enumerate((.115, .11, .125, .23)):
        b.box((x, -.315, dtop-depth/2), (.400, .025, depth-.005), "white", .002)
        b.box((x, -.336, dtop-.018), (.398, .024, .019), "aluminum", .002)
        if j in (0, 3):
            b.box((x-.112, -.3276, dtop-.052), (.11, .0004, .027), "tape", collide=False)
            b.text("PATCH" if j==0 else "ALIGN", (x-.112,-.32795,dtop-.052),
                   .0066, "black", FRONT, font="hand")
        dtop -= depth
    return b


def _chair(r, pos, yaw):
    """Height-adjustable swivel task chair, with a short contoured back."""
    b = r.body("desk_chair", pos, yaw, mass=9.1, friction=.22)
    for k in range(5):
        a = 2*pi*k/5
        x, y = .26*cos(a), .26*sin(a)
        b.box((x*.50, y*.50, .103), (.284, .034, .027), "plastic",
              .008, rot=(0, .183, a))
        b.cyl((x, y, .061), .008, .040, "chrome")
        b.sphere((x, y, .029), .029, None)
        for side in (-1, 1):
            wheel = (x+side*.014*sin(a), y-side*.014*cos(a), .029)
            b.cyl(wheel, .029, .016, "rubber", .003, (pi/2, 0, a), False)
    b.cyl((0, 0, .179), .041, .194, "plastic", .004)
    b.cyl((0, 0, .323), .029, .174, "chrome", .001)
    b.box((0, 0, .406), (.38, .351, .066), "plastic", .03)
    b.box((0, -.010, .450), (.442, .432, .093), "flock", .043)
    b.box((0, .188, .487), (.059, .052, .263), "charcoal", .012, (-.30,0,0))
    b.box((0, .238, .668), (.412, .09, .271), "flock", .040, (-.118,0,0))
    b.box((0, .280, .666), (.396, .038, .242), "plastic", .018, (-.118,0,0), False)


def _ballpoint(r, book):
    """The two wider collars support the clear barrel across the open page."""
    pos = book.point((.024,-.003,.01791))
    b = r.body("ballpoint",pos,book.rot[2]-.283,mass=.013)
    axis = (-pi/2,0,0)
    b.cyl((0,-.038,0),.0056,.035,None,rot=axis)
    b.cyl((0,.044,0),.0056,.018,None,rot=axis)
    b.cyl((0,.009,0),.00485,.083,None,rot=axis)
    # Keep the refill and pushrod visible through the annular barrel.
    b.rod((0,-.027,0),(0,.022,0),.0017,"fb_navy",False)
    b.rod((0,.022,0),(0,.038,0),.00175,"ivory",False)
    ring(b,(0,.009,0),.00482,.00424,.066,"acrylic",axis)
    b.lathe((0,0,0),[(0,-.066),(.0013,-.066),(.005,-.056),
                    (.005,-.052),(0,-.052)],"steel",axis)
    b.cyl((0,-.038,0),.00553,.035,"fb_navy",.00072,axis,False)
    for i in range(10):
        ring(b,(0,-.05+.0028*i,0),.00561,.00541,.0008,"fb_navy",axis)
    b.cyl((0,.044,0),.00557,.018,"fb_navy",.00072,axis,False)
    ring(b,(0,.052,0),.0053,.0031,.004,"chrome",axis)
    b.cyl((0,.0592,0),.003,.011,"fb_navy",.001,axis,False)
    b.box((0,.044,.00566),(.005,.009,.004),"fb_navy",.0014)
    b.box((0,.028,.00732),(.0048,.036,.00166),"fb_navy",.00062)
    b.text("GEL   0.5",(0,.028,.0082),.00215,"label",pi/2,font="bold")


def _lab_book(r, pos, angle):
    """A pocket logbook with wire binding and a thumbed, handwritten page."""
    b = r.body("calibration_book", pos, angle, mass=.167)
    b.box((0,0,.0061),(.115,.157,.0122),None)
    b.box((0,.081,.0078),(.105,.011,.0156),None)
    b.box((0,0,.0011),(.115,.158,.0022),"fb_navy",.00087,collide=False)
    rng = np.random.default_rng(47)
    for i in range(20):
        slip = rng.uniform(-.0006,.0004)
        b.box((slip,slip*.63,.00245+.0005*i),(.112,.156,.0005),
              "paper",.00013,rot=slip*4,collide=False)
    for i in range(-5,6):
        for side in (-1,1):
            x = i*.010 + side*.0011
            ring(b,(x,.079,.00782),.0078,.0072,.00064,"steel",(0,pi/2,0))

    def page(x,y,lift=0.):
        # The top edge is pinned at the binding. The front corner lifts
        # where pages are turned. The handwriting follows the same surface.
        curl = 2.4*max(0., x-y-.093)**2 + .21*max(0., -y-.025)**2
        return x, y, .01227 + curl + lift

    decal(r,b,"grid_paper",lambda u,v:page(.112*u,.156*v),
          cols=19,rows=26,rough=.76)

    def jot(line,x,y,height=.0033):
        handwrite(b,line,height,"fb_ink",lambda u,v:page(u+x,v+y,.00009),
                  left=True,tilt=rng.uniform(-.051,.028))

    jot("AR LAMP / 720",-.047,.054,.0046)
    jot("LINE",-.046,.039)
    jot("PIXEL",-.007,.039)
    for i,nm in enumerate((696.54,706.72,714.70,727.29,738.40,750.39)):
        y = .029-.0076*i
        jot(f"{nm:.2f}",-.043,y)
        jot(str(round(1024+(nm-720)*2048/108.67)),-.008,y)
    jot("DARK FIRST!",-.044,-.046,.0041)
    jot("RECHECK SLIT",-.027,-.063)
    # Pen sketch of line positions, with a local baseline drift.
    x = np.linspace(-.046,.045,190)
    trace = -.034 + .00049*np.sin(x*270) + rng.normal(0,.00019,len(x))
    for peak,height in ((-.037,.010),(-.022,.013),(-.011,.004),(.006,.009),
                        (.022,.007),(.039,.017)):
        trace += height*np.exp(-((x-peak)/.0014)**2)
    ink = [page(a,h,.00009) for a,y in zip(x,trace) for h in (y-.00021,y+.00021)]
    b.mesh(ink,[(i,i+2,i+3,i+1) for i in range(0,len(ink)-2,2)],"fb_ink")
    for y,mat in ((-.051,"tape"),(-.016,"fb_postit")):
        b.box((.058,y,.006+.05*y),(.013,.012,.00014),mat,rot=y-.011,collide=False)
    _ballpoint(r,b)


def _computer(r, desk, offset):
    angle = desk.rot[-1]

    def at(x, y, z=0):
        return desk.point((offset+x, y, z))

    screen = monitor(r, "acquisition_display", at(-.182, .115), width=.621,
                     height=.305, rot=angle+.045, display="spectrum",
                     ports=("DP","HDMI","USB","DC"))
    cpu = tower(r, "acquisition_pc", at(.422, .042), rot=angle)
    keyboard(r, "desk_keyboard", at(-.205, -.18), angle+.035)
    mouse(r, "desk_mouse", at(.122, -.154), angle-.28)
    if r.name == "montana":
        reminder(screen,(-.228,-.02364,.133),["AR LAMP","P. 47","SLIT?"],.062,.0052)
        _lab_book(r,at(.067,.031), angle-.239)
    else:
        reminder(screen,(.164,-.02364,.134),["CHECK ND","BEFORE","SCAN"],.065,.0055)
        _lab_book(r,at(-.426,.044), angle+.172)
    # A DP cable with enough slack to pivot the monitor.
    screen.box((.07,.05,.26), (.018,.032,.010), "rubber", .003, collide=False)
    cpu.box((-.042,.196,.146), (.020,.026,.012), "rubber", .002, collide=False)
    screen.cyl((.07,.072,.26),.0043,.015,"plastic",.0006,FRONT,False)
    cpu.cyl((-.042,.215,.146),.0043,.014,"plastic",.0006,FRONT,False)
    r.cable("display_port", [screen.point((.07,.079,.26)), screen.point((.07,.111,.26)),
                             at(-.107,.249,.236),
                             at(-.003,.285,.077), at(.162,.316,.014),
                             at(.314,.298,.055), cpu.point((-.042,.254,.146)),
                             cpu.point((-.042,.222,.146))],
            start=screen.name, end=cpu.name, step=.043,boot_step=.010,
            lock_start=True,lock_end=True)
    chair = at(-.35 if r.name=="montana" else -.05, -.627)
    chair[2] = r.floor
    _chair(r, chair, angle + pi-.56)


def _parts_cabinet(r, at, yaw):
    """Blue steel card-file cabinet of optical components."""
    b = r.body("drawers_small", at, yaw, mass=17.2)
    b.box((0, 0, .246), (.556, .321, .492), "navy", .005)
    names = ("POST HOLDERS", "ADAPTERS", "M6", "OPTICS", "LENS TUBES", "1/4 - 20",
             "RET. RINGS", "BLANKS")
    for i, caption in enumerate(names):
        z = .044+.057*i
        b.box((0,-.162,z), (.517,.018,.053), "blue", .002, collide=False)
        b.box((0,-.179,z+.012), (.497,.020,.019), "steel", .002, collide=False)
        x = -.133 if i != 3 else -.077
        b.box((x,-.1892,z+.012),(.108,.0007,.013),"paper",.0002,collide=False)
        b.text(caption,(x,-.1897,z+.012),.005,"charcoal",FRONT,font="mono")
    return b


def _cryo_ui(r, screen, height):
    """Stacked readout panes and temperature histories on the service monitor."""
    r.material("phosphor","b7bed2",rough=.16,style="flat",emission=.32)
    r.material("chart","2f364b",rough=.18,style="flat",emission=.28)
    for part in screen.parts:
        if part.mat == "display_off":
            part.mat = "phosphor"
        elif part.mat == "ledamber":
            part.mat = "ledblue"
    y = -.02252
    screen.box((0,y,height+.117),(.432,.0002,.023),"chart",collide=False)
    screen.text("attoDRY  •  Temperature control",(-.098,y-.00014,height+.117),
                .0053,"label",FRONT,font="bold")
    for j,(name,value,col) in enumerate((("Sample","4.20 K","icy"),("Head","3.69 K","ledgreen"),
                                          ("Field","0.00 T","ledamber"))):
        z = height+.052-.065*j
        screen.box((-.092,y,z),(.195,.0002,.046),"chart",collide=False)
        screen.text(name,(-.188,y-.00014,z+.031),.0049,"ink",FRONT,align="LEFT")
        screen.text(value,(.004,y-.00014,z+.031),.0046,"ink",FRONT,align="RIGHT",font="mono")
        trace,faces=[],[]
        for i in range(138):
            x = -.179+i*.00132
            level = z-.008+.023*np.exp(-(.023+j*.025)*i) if j<2 else z
            level += (.00054/(1+j))*np.sin(i*1.955+j)+.00021*np.sin(i*3.711+j)
            face = y - .00025 + .000007*np.sin(i/12)
            trace.extend(((x,face,level-.00037),(x,face,level+.00037)))
            if i:
                faces.append((i*2-2,i*2,i*2+1,i*2-1))
        screen.mesh(trace,faces,col)
    for i,(name,value) in enumerate((("Controller","Connected"), ("Magnet","Hold"),
                                      ("Heater","Auto"),("Setpoint","4.20 K"),("Interlocks","Ready"))):
        z=height+.083-i*.018
        screen.box((.142,y,z),(.067,.0002,.013),"chart",.00009,collide=False)
        screen.text(value,(.142,y-.00014,z),.0045,"backlight",FRONT)
        screen.text(name,(.048,y-.00014,z),.0048,"ink",FRONT,align="LEFT")
        screen.cyl((.187,y,z),.0019,.00025,"ledgreen",rot=FRONT,collide=False)
    screen.text("attocube",(.142,y-.00014,height-.082),.010,"ink",FRONT,font="bold")


def _screen_cable(r):
    """The little cryostat monitor stands on the rear service cabinet."""
    height = .366
    screen = monitor(r, "cryostat_display", (4.147, 1.327, .16), .461, .216,
                     height=height, display="off",ports=("DP","HDMI","USB","DC"))
    for part in screen.parts:
        if part.mat in ("plastic", "charcoal", "black"):
            part.mat = "panel"
    _cryo_ui(r, screen, height)
    screen.box((.072, .050, height-.045),(.021,.035,.009), "rubber", .002, collide=False)
    port = r.body("cryo_video", (-.321, .055, -.302), parent="@cryo.shell_SU")
    port.box((-.008,0,0),(.025,.026,.031), "black", .002, collide=False)
    port.cyl((-.026,0,0),.0054,.014,"rubber",.0006,(0,pi/2,0),False)
    screen.cyl((.072,.073,height-.045),.0045,.014,"rubber",.0007,FRONT,False)
    r.cable("cryo_dp",
            [screen.point((.072,.080,height-.045)), screen.point((.072,.113,height-.045)),
             (4.290,1.494,.347),
             (4.407,1.486,.182), (4.448,1.435,-.263), (4.457,1.298,-.486),
             (4.479,1.189,-.394), (4.503,1.153,-.20), (4.467,1.145,-.142),
             (4.434,1.145,-.142)],
            start=screen.name, end="@cryo.shell_SU", step=.038,boot_step=.010,
            lock_start=True,lock_end=True)


def install_workstations(r):
    from .optical_interior import walls_and_floor, secondary_equipment
    if r.name == "montana":
        station = _bench(r, "operator_bench", (2.624,3.565,-.11), 0, 2.32)
        _computer(r, station, .065)
        _parts_cabinet(r, station.point((-.785,.063,0)), -.032)
        other = _bench(r, "test_bench", (-1.056,1.67,-.064), pi/2, 2.47)
    else:
        station = _bench(r, "operator_bench", (4.251,2.989,-.12), 0, 2.19)
        _computer(r, station, -.425)
        _parts_cabinet(r, station.point((.597,.118,0)), .014)
        other = _bench(r, "test_bench", (1.329,2.950,-.066), 0, 2.31)
        _screen_cable(r)
    walls_and_floor(r)
    secondary_equipment(r, other, station)
