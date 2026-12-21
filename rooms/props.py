"""Portable desktop equipment, modelled at full scale."""
from math import pi

import numpy as np

from .decals import decal

FRONT = (pi/2, 0, 0)
BACK = (pi/2, 0, pi)


def camera_plug(r, lead, parent, tip, rot, size, relief, legend="USB"):
    """Removable camera connector. Local +Z points out along the cable."""
    w, h, length = size
    plug = r.body("camera_plug", tip, rot, mass=.0035 + 890*w*h*length,
                  parent=parent, terminal=(lead,"start"))
    z = -.5*(length+relief)
    plug.box((0,0,z), (w,h,length-relief), "rubber", .0011)
    side = -1 if legend=="DATA" else 1
    plug.box((0,side*h/2,z), (.82*w,.00044,.67*(length-relief)), "plastic",
             .0002, collide=False)
    plug.text(legend, (0,side*(h/2+.00024),z), .00153, "label",
              FRONT if side<0 else (pi/2,-pi/2,pi), font="bold")
    neck = max(.0029,.42*h)
    plug.cyl((0,0,-.5*relief), neck, relief+.0001, "rubber", .00028)
    for j in range(5):
        plug.cyl((0,0,-(j+.5)*relief/5), neck*(1.08+.041*j), .11*relief,
                 "plastic", .00022, collide=False)

    # The shield and contact tongue enter a recessed socket in the camera.
    width, height = (.0105,.0024) if legend=="HDMI" else (.0071,.0027)
    plug.box((0,0,-length-.002), (width,height,.0042), "silver", .00037, collide=False)
    plug.box((0,0,-length-.0041), (.91*width,.71*height,.00023),
             "black", .000083, collide=False)
    for x in np.linspace(-width*.32,width*.32,10 if legend=="HDMI" else 5):
        plug.box((x,.12*height,-length-.00423), (.00028,.00019,.00007),
                 "brass", collide=False)
    jack = r.body("data_jack", tip, rot, parent=parent)
    jack.box((0,0,-length-.0014), (width+.0016,height+.0017,.0025),
             "steel", .00036, collide=False)
    jack.box((0,0,-length-.00013), (width+.0001,height+.0001,.00012),
             "black", .00004, collide=False)


def screw(b, pos, radius=.0024, direction=1):
    x, y, z = pos
    b.cyl(pos, radius, .0007, "steel", .0002, FRONT, False, 16)
    for a, h in ((.27, 1.3), (1.3, .27)):
        b.box((x, y+direction*.00036, z), (radius*a, .00015, radius*h),
              "black", collide=False)


def monitor(r, name, pos, width=.56, rot=0, display="ribbons", height=None, wall=False,
            ports=("DC", "DP", "HDMI", "USB")):
    """16:9 glass display, vented rear case and tabletop or VESA support."""
    w = width
    h = (w-.013)*9/16 + .025
    z = height if height is not None else max(.22+.12*w, h/2+.046)
    b = r.body(name, pos, rot, mass=0. if wall else 5.1*(width/.56)**1.8)
    rim = r.material("bezel", "16171b", .12, .268)
    foot = r.material("monitor_foot","38393b",.18,.38,"powder")
    if wall:
        b.box((0,.038,z), (.137,.017,.14), "steel", .004)
    elif width > .75:
        # Wide panels use two splayed feet.
        for side in (-1, 1):
            x = .325*w*side
            b.box((x,.004,.004),(.025,.18,.008),"black",.003)
            b.rod((x,-.085,.006),(x,.005,z-h*.485),.0075,"anodized")
            b.rod((x,.086,.006),(x,.005,z-h*.485),.0075,"anodized")
    else:
        b.box((0,0,.007),(.237,.185,.014),None)
        b.box((0,0,.0044),(.231,.181,.0075),"plastic",.0019,collide=False)
        b.box((0,0,.011),(.237,.185,.006),foot,.00094,collide=False,taper=.003)
        if r.name == "zeiss":
            # Pale marker on the scuffed stand in photograph 250.
            from .fabrication_pen import handwrite
            ink = r.material("paint_pen", "9799ba", rough=.49)
            handwrite(b, "USB", .0061, ink, lambda u,v:(u-.067,v-.039,.01405),tilt=-.08)
            handwrite(b, "CAMERA 2", .0072, ink, lambda u,v:(u-.040,v-.057,.01405),tilt=.06)
        b.box((0,.031,z*.47),(.075,.044,z*.92),rim,.006)
        b.box((0,.010,.026),(.077,.003,.012),"charcoal",.00066,collide=False)
        b.box((0,.045,z),(.084,.032,.083),"plastic",.006)
        b.box((0,.056,z/2),(.044,.006,z*.5),"charcoal",.002,collide=False)
        b.cyl((0,.055,z),.023,.085,"charcoal",.0038,(0,pi/2,0),False)
        # Telescoping rail, tilt pivot and release tab.
        for side in (-1,1):
            b.cyl((side*.043,.054,z),.019,.003,rim,.001,(0,pi/2,0),False)
            b.box((side*.028,.0532,z*.48),(.0012,.001,z*.71),"steel",.0004,collide=False)
        b.box((0,.077,z-.011),(.023,.003,.009),rim,.00075,collide=False)
        for i in range(4):
            b.box((0,.0786,z-.015+i*.0019),(.018,.0006,.0007),"charcoal",
                  .0002,collide=False)
    # Stepped injection-moulding seam around the perimeter.
    b.box((0,-.009,z), (w,.024,h), None)
    b.box((0,-.0168,z), (w,.0084,h), rim, .00125,collide=False)
    b.box((0,-.0048,z), (w-.0007,.0154,h-.0005), "plastic", .00165,collide=False)
    b.box((0,.012,z), (.80*w,.039,.70*h), "plastic", .012)
    b.box((0,-.0212,z+.006), (w-.009,.001,h-.017), "anodized", .0005, collide=False)
    if display=="ribbons" and r.name=="transfer":
        display="arcs"
    screen = r.material("display_"+display, "1e2730", rough=.18, style="display_"+display)
    b.box((0,-.022,z+.005), (w-.013,.0007,h-.025),screen,.0003,collide=False)
    b.box((0,-.022,z-h/2 + .008), (w-.003,.003,.014), rim, .00062, collide=False)
    b.box((0,-.02348,z-h/2+.0144), (w-.008,.0003,.0005), "charcoal",collide=False)
    if w > .75:
        b.text("I N S I G N I A", (0,-.0236,z-h/2+.009), .00375, "aluminum", FRONT, font="bold")
    else:
        for char,dx in zip("DELL",(-.0069,-.0017,.0034,.0075)):
            b.text(char,(dx,-.0236,z-h/2+.009),.00455,"silver",
                   (pi/2, -.48 if char=="E" else 0, 0),font="bold")
    for i, label in enumerate(("−", "+", "≡", "◯")):
        x = w*.5-.063+i*.011
        b.text(label, (x,-.0236,z-h/2+.007), .0024, "silver", FRONT)
        b.box((x,-.012,z-h*.5), (.0075,.006,.0025), "plastic", .001, collide=False)
    b.cyl((w/2-.014,-.0239,z-h/2+.006), .00085,.0004,
          "ledamber" if display=="off" else "ledblue",rot=FRONT,collide=False)
    for x in np.arange(-.319*w,.324*w,.007):
        b.box((x,.03145,z+h*.251),(.0026,.0005,.017), "black", .00024, collide=False)
    for x in (-.368*w,.368*w):
        for zpos in (z-.26*h,z+.265*h):
            b.cyl((x,.03149,zpos),.0041,.0008,"black",.00033, BACK,False)
            screw(b,(x,.03188,zpos),.0024)
    for x in (-.05,.05):
        for dz in (-.05,.05):
            b.cyl((x,.03151,z+dz),.0031,.00035,"anodized",rot=BACK,collide=False)
            b.cyl((x,.0317,z+dz),.0021,.00025,"black",rot=BACK,collide=False)
    decal(r, b, "panel_service",
          lambda u,v: (-.23*w-.085*u, .03156, z-.026+.0316*v-.00039*u))
    b.box((.108,.0317,z-.045),(.109,.001,.020),"rubber",.0005,collide=False)
    for i, label in enumerate(ports):
        x = .070 + i*.023
        b.box((x,.033,z-.045),(.016,.003,.007), "steel", .001, collide=False)
        b.box((x,.0346,z-.045),(.0135,.001,.005), "black", .0005, collide=False)
        b.text(label,(x,.0318,z-.025),.0026,"label",BACK)
    return b


def keyboard(r, name, pos, rot=0, compact=False, *, chiclet=False):
    w = .34 if compact else .438
    b = r.body(name, pos, rot, mass=.63)
    chiclet = chiclet or r.name == "zeiss"
    body = r.material("keyboard_case","222326" if chiclet else "17171a",rough=.456)
    b.box((0,0,.0116), (w,.142,.0232), None)
    b.box((0,0,.005), (w-.003,.141,.008), "plastic", .0038, collide=False)
    b.box((0,0,.013), (w,.142,.008), body, .00268 if chiclet else .00187, collide=False)
    if not chiclet:
        b.box((0,0,.01645), (w-.011,.130,.0012),"black",.00052,collide=False)
    for x in (-w*.41,w*.41):
        for y in (-.055,.055):
            b.box((x,y,.0006),(.023,.011,.0012),"rubber",.00045,collide=False)
    r.material("keycap", "1b1b1e", rough=.381)
    r.material("key_shine", "1c1c1e", rough=.296)
    r.material("keyink", "edeee9", rough=.5, style="flat")
    unit = .018 if compact else .0185
    left = -(18.25 if compact else 22.60)*unit/2
    shifted = dict(zip("`1234567890-=[]\\;',./", '~!@#$%^&*()_+{}|:"<>?'))
    numpad = dict(zip("012346789.", ("Ins","End","↓","Pg Dn","←","→","Home","↑","Pg Up","Del")))
    rng = np.random.default_rng(250 if chiclet else 218)

    def key(col, row, letter, kw=1., kh=1.):
        x = left + unit*(col + kw*.5)
        pitch = .0179 if chiclet else .019
        y = (.0635 if chiclet else .059) - pitch*(row+kh*.5)
        gap = .00247 if chiclet else .00105
        sx, sy = kw*unit-gap, kh*pitch-gap
        taper = .00023 if chiclet else .00139
        mat = "key_shine" if letter in ("A","S","R","E","","Enter","Backspace","T","N","Ctrl") else "keycap"
        # Profile the rows and let each cap sit slightly off square on its stem.
        tilt = .0 if chiclet else .023*(row-1.5)
        tilt += rng.normal(0.,.0047)
        yaw = np.clip(rng.normal(0.,.008),-.018,.018) / max(kw,kh)
        z = (.02235 if chiclet else .0234) + rng.uniform(-.00014,.00014)
        angles = (tilt,0.,yaw)
        axis = np.array((np.cos(yaw),np.sin(yaw),0.))
        rear = np.array((-np.sin(yaw)*np.cos(tilt),np.cos(yaw)*np.cos(tilt),np.sin(tilt)))
        up = np.cross(axis,rear)
        def point(dx,dy,dz=.000034):
            return (x,y,z) + axis*dx + rear*dy + up*dz
        b.box(point(0,0,-.0035), (sx,sy,.007), mat, .00142 if chiclet else .00057,
              rot=angles, collide=False, taper=taper)
        if chiclet:
            b.box((x,y,.0160), (sx+.0015,sy+.0015,.0032), "black", .00132,collide=False)
        if letter:
            main, second = letter, ""
            if col<15 and letter in shifted:
                main, second = shifted[letter], letter
            elif col>=18.6:
                second = numpad.get(letter,"")
            start = -sx*.5+taper+.00174
            size = min(.00445 if len(main)<=2 else .00264, .77*sx/len(main))
            if letter == "◇":
                for dx in (-.00128,.00128):
                    for dy in (-.00128,.00128):
                        b.box(point(dx,dy),(.00225,.00225,.00002),"keyink",rot=angles,collide=False)
            else:
                b.text(main,point(start,.157*sy),size,"keyink",angles,align="LEFT",
                       font="bold" if len(main)==1 else "sans")
            if row == 0 and letter.startswith("F"):
                symbol = ("◉","−","+","◀","▷","▶","→","⇱","∿","⌂","☰","×")[int(letter[1:])-1]
                b.text(symbol,point(.255*sx,-.15*sy),.0025,"label",angles)
            if second:
                b.text(second,point(start,-.181*sy),min(.00363,.011/len(second)),
                       "keyink",angles,align="LEFT")
        if letter in ("F","J"):
            b.box(point(0,-.31*sy),(.0038,.0007,.00035),"keycap",.00016,rot=angles,collide=False)

    rows = [
        [("`",1), *list("1234567890-="), ("Backspace",2.)],
        [("Tab",1.5), *list("QWERTYUIOP[]"), ("\\",1.5)],
        [("Caps Lock",1.75), *list("ASDFGHJKL;'"), ("Enter",2.25)],
        [("Shift",2.25), *list("ZXCVBNM,./"), ("Shift",2.75)],
        [("Ctrl",1.25),("◇",1.25),("Alt",1.25),("",6.25),
         ("Alt",1.25),("◇",1.25),("≡",1.25),("Ctrl",1.25)],
    ]
    for i,row in enumerate(rows):
        col = 0.
        for item in row:
            letter, span = (item,1.) if isinstance(item,str) else item
            key(col,i+1.18,letter,span)
            col += span
    key(0,0,"Esc",kh=.82)
    for i in range(12):
        key(2 + i + .5*(i//4),0,"F"+str(i+1),kh=.82)
    for row, labels in enumerate((("PrtSc","Scr Lk","Pause"),("Ins","Home","Pg Up"),
                                  ("Del","End","Pg Dn"),(),("","↑",""),("←","↓","→"))):
        for col,letter in enumerate(labels):
            if letter:
                key(15.25+col,row+(.18 if row else 0),letter,kh=1. if row else .82)
    if not compact:
        for row,labels in enumerate((("Num","/","*","−"),("7","8","9","+"),
                                     ("4","5","6"),("1","2","3","Enter"))):
            for col,letter in enumerate(labels):
                key(18.6+col,row+1.18,letter,kh=2. if letter in ("+","Enter") else 1.)
        key(18.6,5.18,"0",2)
        key(20.6,5.18,".")
        for i in range(3):
            x = left+(19.45+i)*unit
            b.box((x,.055,.0173),(.005,.0011,.0004),"ledgreen" if i==0 else "black",collide=False)
            b.text(("1","A","↓")[i],(x,.047,.01704),.0025,"label")
        if r.name=="nikon":
            b.box((.195,.05,.01716),(.024,.013,.00024),"paper",rot=.046,collide=False)
            b.text("K03",(.195,.05,.01731),.0052,"black",.046,font="mono")
        elif r.name=="zeiss":
            b.text("KM636",(.203,.056,.01706),.0032,"steel",align="RIGHT")
    return b


def mouse_shell(b, band):
    """Loft the palm and two separately moulded key shells over the side band."""
    from .geometry import smooth_path
    # Y, half-width and ridge height (mm). Pinch in at the thumb.
    profile = smooth_path([(-54,3,12),(-52,12,16),(-44,23,24),
                           (-33,29.6,30),(-19,31.3,34.6),(-8,30.4,35.2),
                           (3,29.2,34.6),(13,28.1,32.8),(31,28,27.6),
                           (46,25,22.3),(53,17,18.8),(54,5,16)],6)
    Y, width, top = profile.T
    zrim = top*.43 + 5
    perimeter = np.array([(w,y,z) for y,w,z in zip(Y,width,zrim)] +
                         [(-w,y,z) for y,w,z in zip(Y[::-1],width[::-1],zrim[::-1])])
    count = len(perimeter)
    sides = []
    for s,t in ((.85,0.),(.87,.076),(.985,.90),(1.,.952),(1.,1.)):
        layer = perimeter * (s,.72+.28*s,t)
        layer[:,2] += (1-t)*.65
        sides.append(layer)
    faces = []
    for i in range(len(sides)-1):
        for k in range(count):
            p = count*i+k
            q = count*i+(k+1)%count
            faces.append((p,q,q+count,p+count))
    faces.append(tuple(reversed(range(count))))
    b.mesh(np.vstack(sides)*.001, faces, band, smooth=True)
    # Shallow parting line around the battery door and lower rubber grip.
    def ridge(s):
        return .001*(perimeter*(.868+.13*s,.965+.033*s,s)+(0,0,.32))
    outline = [(i,(i+1)%count,(i+1)%count+count,i+count) for i in range(count)]
    b.mesh(np.vstack((ridge(.227),ridge(.254))),outline,"black",smooth=True)
    for side in (-1,1):
        for i,y in enumerate(np.arange(-15.,20.,2.15)):
            width_at_y = np.interp(y,Y,width)
            h = np.interp(y,Y,zrim)
            length = .15 + .17*np.sin(pi*i/16)
            bottom, upper = .569-length*.5, .569+length*.5
            p = [(.001*side*(.861+.14*t)*width_at_y, .001*y,.001*(t*h+.39))
                 for t in (bottom,upper)]
            b.rod(*p,.00029,band,collide=False,n=12)

    def patch(ymin,ymax,side,finish,gap=0,offset=0):
        y = np.r_[ymin,Y[(Y>ymin)&(Y<ymax)],ymax]
        w = np.interp(y,Y,width)[:,None]
        h = np.interp(y,Y,top)[:,None]
        rim = np.interp(y,Y,zrim)[:,None]
        angle = np.linspace(0,1.42,20)
        x = gap + (w-gap)*np.sin(angle)/np.sin(angle[-1])
        z = rim + (h-rim)*(np.cos(angle)-np.cos(1.42))/(1-np.cos(1.42))
        vertices = np.stack((side*x,np.broadcast_to(y[:,None],x.shape),z+offset),axis=-1)
        grid = np.arange(x.size).reshape(x.shape)
        a = grid[:-1,:-1].ravel()
        quads = np.stack((a,a+1,a+21,a+20),axis=1)
        if side<0:
            quads = quads[:,::-1]
        b.mesh(vertices.reshape(-1,3)*.001,quads.tolist(),finish,smooth=True)

    for side in (-1,1):
        patch(-54,54,side,"black",offset=-.24)
        patch(-54,3,side,"mouse_palm",offset=.09)
        patch(3.65,54,side,"mouse_key",gap=3.1,offset=.16)
        b.box((.020*side,0,.00042),(.0018,.048,.00084),"black",.0004,collide=False)


def mouse(r, name, pos, rot=0):
    b = r.body(name, pos, rot, mass=.112, friction=.39)
    r.material("mouse_key","1c1c1e",rough=.31)
    r.material("mouse_palm","18181b",rough=.40)
    band = r.material("mouse_grip","68676a" if r.name=="nikon" else "292a2c",
                      rough=.49,style="rubber")
    b.box((0,0,.009),(.045,.084,.018),None)
    b.sphere((0,-.009,.0179),(.0308,.0448,.0173),None)
    b.sphere((0,.018,.017),(.0268,.036,.0137),None)
    mouse_shell(b,band)
    b.cyl((0,.025,.0255),.0084,.0045,"rubber",.0004,rot=(0,pi/2,0),collide=False)
    for a in np.linspace(0,pi,20):
        y,z = .025+.0084*np.cos(a),.0255+.0084*np.sin(a)
        b.rod((-.0017,y,z),(.0017,y,z),.00026,"plastic",False,n=8)
    b.box((0,.009,.0336),(.0044,.0052,.0016),"charcoal",.00055,
          rot=(-.19,0,0),collide=False)
    ink = "Bt☼" if r.name=="zeiss" else "logitech"
    b.text(ink,(0,-.022,.03436),.0051 if r.name=="zeiss" else .00338,
           "label",rot=(.207,0,0),font="bold")
    b.box((0,0,.00048),(.007,.011,.00044),"black",.0002,collide=False)
    b.cyl((0,0,.0003),.0022,.00013,"lcd",collide=False)
    return b


def grille(body, center, u, cols, rows, pitch, mat):
    """A punched panel with a rolled lip and a dark well behind each opening."""
    v = np.array([0,0,1])
    normal = np.cross(u, v)
    a = np.arange(6)*pi/3 + pi/6
    rim = np.outer(np.cos(a),u) + np.outer(np.sin(a),v)
    radius = pitch/np.sqrt(3)
    unit = np.vstack((rim*radius, rim*(radius*.77) - .00017*normal,
                      rim*(radius*.75) - .00121*normal))
    locations = []
    for j in range(rows):
        count = cols - j%2
        x = (np.arange(count)-(count-1)/2)*pitch
        y = (j-(rows-1)/2)*pitch*np.sqrt(3)/2
        locations.extend(np.outer(x,u) + center + v*y)
    vertices = (np.array(locations)[:,None,:] + unit).reshape(-1,3)
    k = np.arange(12)
    following = np.where(k%6==5,k-5,k+1)
    cell = np.column_stack((k,following,following+6,k+6))
    index = np.arange(len(locations))*len(unit)
    faces = (cell + index[:,None,None]).reshape(-1,4)
    body.mesh(vertices,faces.tolist(),mat)


def side_panel(b):
    """Inset service door, finger recess, pressed airflow grille and retaining screws."""
    b.box((-.0846,.006,.199),(.0016,.353,.367),"case_enamel",.00065,collide=False)
    b.box((-.08545,.117,.307),(.0014,.068,.026),"black",.00065,collide=False)
    b.box((-.0861,.131,.307),(.0039,.032,.022),"charcoal",.00135,collide=False)
    for y in (.117,.121,.125):
        b.box((-.088,y,.307),(.00096,.0012,.017),"plastic",.00042,collide=False)
    b.box((-.08539,.034,.177),(.0002,.1391,.1303),"rubber",collide=False)
    grille(b,(-.087,.034,.177),(0,-1,0),22,23,.00627,"case_enamel")
    for z in (.112,.242):
        b.box((-.086,.034,z),(.0022,.139,.008),"case_enamel",.00094,collide=False)
    for y in (-.035,.103):
        b.box((-.086,y,.177),(.0022,.007,.130),"case_enamel",.00094,collide=False)
    for z in (.032,.358):
        b.cyl((-.072,.189,z),.0061,.0077,"plastic",.0013,BACK,False,n=20)
        screw(b,(-.072,.1931,z),.0032)


def tower(r, name, pos, rot=0):
    """Modular workstation in a folded steel chassis, with accessible I/O."""
    b = r.body(name,pos,rot,mass=7.3)
    old = r.name in ("nikon","transfer","montana")
    enamel = r.material("case_enamel", "373938" if old else "252527",.18,.46,"powder")
    trim = r.material("pc_trim", "343536" if old else "242529",.10,.32)
    b.box((0,0,.195),(.17,.372,.39),None)
    b.box((0,.005,.193),(.1683,.357,.381),enamel,.0018,collide=False)
    b.box((0,.005,.3869),(.170,.357,.0062),enamel,.00125,collide=False)
    b.box((.0843,.004,.196),(.0014,.350,.369),enamel,.00066,collide=False)
    for x in (-.069,.069):
        for y in (-.156,.154):
            b.cyl((x,y,.002),.012,.004,"rubber",.0011,collide=False)
    side_panel(b)
    # An insert, two snap-fit strips and a metal-mesh inlet in the front bezel.
    b.box((0,-.18,.196),(.169,.016,.384),trim,.0018,collide=False)
    b.box((0,-.188,.129),(.143,.0009,.213),"rubber",.00034,collide=False)
    for x in (-.076,.076):
        b.box((x,-.188,.193),(.011,.0041,.378),"plastic",.0014,collide=False)
        b.box((x*.953,-.190,.191),(.0012,.00037,.367),"charcoal",collide=False)
    if old:
        for z in np.arange(.03,.235,.0058):
            b.box((0,-.1898,z),(.141,.003,.0032),trim,.00048,
                  (.29,0,0),collide=False)
    else:
        grille(b,(0,-.18999,.128),(1,0,0),20,35,.00707,trim)
    b.box((0,-.189,.018),(.141,.0048,.014),trim,.0007,collide=False)
    b.box((0,-.189,.245),(.141,.0047,.018),trim,.00057,collide=False)
    b.text("PRECISION" if old else "OptiPlex",(-.060,-.19138,.245),.0048,
           "silver",FRONT,align="LEFT",font="bold")
    b.text("T3600" if old else "7040",(.060,-.19138,.244),.0034,
           "silver",FRONT,align="RIGHT")
    b.cyl((0,-.1918,.182),.017,.004,"silver",.00055,FRONT,False)
    b.cyl((0,-.1939,.182),.0157,.00043,"black",.00018,FRONT,False)
    for char,x in zip("DELL",(-.0091,-.0023,.0044,.0098)):
        b.text(char,(x,-.19418,.182),.006,"silver",
               (pi/2, -.48 if char=="E" else 0, 0),font="bold")
    # Tray, eject button, access lamp and the manual-release pinhole.
    b.box((0,-.1884,.352),(.141,.0025,.046),"black",.0006,collide=False)
    b.box((0,-.1893,.358),(.137,.0025,.026),trim,.00065,collide=False)
    b.text("DVD",(-.052,-.1906,.358),.0043,"silver",FRONT,font="hand")
    b.text("MULTI  RECORDER",(.038,-.1906,.358),.002,"silver",FRONT,font="bold")
    b.box((.052,-.1904,.337),(.022,.0021,.006),trim,.0005,collide=False)
    b.box((-.054,-.1897,.337),(.004,.0003,.0015),"lcd",collide=False)
    b.cyl((.012,-.18975,.337),.00072,.00027,"rubber",rot=FRONT,collide=False)
    b.box((0,-.1886,.310),(.141,.002,.034),trim,.00078,collide=False)
    decal(r,b,"core_badge",lambda u,v: (-.051+u*.018,-.18981,.311+v*.021-.00025*u),
          metal=.21,rough=.256)
    for x in (.008,.015,.022):
        b.cyl((x,-.188,.286),.00088,.0004,"lcd",rot=FRONT,collide=False)
    for x in (.014,.027):
        b.cyl((x,-.18855,.274),.0034,.0014,"silver",.00032,FRONT,False)
        b.cyl((x,-.18921,.274),.00253,.0007,"rubber",rot=FRONT,collide=False)
    for i in range(3):
        x = -.045+i*.022
        b.box((x,-.1899,.274),(.015,.0015,.0063),"aluminum",.0006,collide=False)
        b.box((x,-.1907,.274),(.012,.001,.0048),"black",.0005,collide=False)
        b.box((x,-.19125,.275),(.011,.0002,.0015),"blue" if i==0 else "plastic",collide=False)
        b.text("SS" if i==0 else "USB",(x,-.1882,.265),.0022,"silver",FRONT)
    b.cyl((.051,-.19,.282),.010,.003,"silver",.001,FRONT,False)
    b.cyl((.051,-.192,.282),.0084,.002,"black",.0008,FRONT,False)
    for a in np.linspace(.49,2*pi-.49,24):
        b.sphere((.051+.0036*np.sin(a),-.19307,.282+.0036*np.cos(a)),.00048,
                 "ledblue",collide=False)
    b.box((.051,-.1931,.2845),(.00089,.00026,.0046),"ledblue",collide=False)
    # Partially lifted adhesive tag on the top near the service edge.
    decal(r,b,"pc_asset",
          lambda u,v: (-.046+.052*u, -.128+.0196*v+.0011*u,
                       .39010+.0063*max(0.,u-v-.69)**2),
          cols=14,rows=6)
    b.box((0,.185,.2),(.157,.002,.368),"steel",.00037,collide=False)
    b.box((-.039,.1864,.242),(.055,.002,.179),"silver",.00071,collide=False)
    for i in range(6):
        for x in (-.055,-.033):
            b.box((x,.188,.17+i*.025),(.014,.003,.009),"black", .001,collide=False)
    for i in range(8):
        z = .040+i*.012
        b.box((.0,.186,.040+i*.012),(.111,.002,.009),"aluminum",.00076,collide=False)
        for x in (-.035,0,.035):
            b.box((x,.187,z),(.028,.0004,.0024),"black",.00019,collide=False)
        screw(b,(.058,.187,z))
    b.box((.036,.186,.248),(.068,.0006,.071),"black",collide=False)
    grille(b,(.036,.1878,.248),(-1,0,0),11,13,.006,"steel")
    for side in (-1,1):
        for z in (.215,.281):
            screw(b,(.036+side*.035,.188,z),.00335)
        screw(b,(side*.066,.1862,.366))
    return b
