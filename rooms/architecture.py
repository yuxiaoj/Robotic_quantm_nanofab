"""The surrounding laboratory, its illumination and articulated furniture."""
from math import atan2, pi

import numpy as np

from .props import FRONT, BACK, screw


def walls(r):
    x0, x1, y0, y1 = r.bounds
    z0, z1 = r.floor, r.ceiling
    xc, yc = (x0+x1)/2, (y0+y1)/2
    w, d, h = x1-x0, y1-y0, z1-z0
    r.material("cove", "686462", rough=.51, style="rubber")
    r.material("door_paint", "777a77", rough=.43, style="paint")
    if r.wall_mat == "paint":
        r.wall_mat = r.material("eggshell", "ecebe6", rough=.66, style="wallcoat")
    b = r.body("walls")
    b.box((xc,yc,z0-.054),(w+.20,d+.20,.108),r.floor_mat)
    b.box((xc,y1+.05,z0+h/2),(w+.2,.10,h),r.wall_mat)
    b.box((xc,y1-.004,z0+.058),(w,.008,.116),"cove",.002,collide=False)
    for x, s in ((x0,-1),(x1,1)):
        b.box((x+s*.05,yc,z0+h/2),(.10,d,h),r.wall_mat)
        b.box((x-s*.004,yc,z0+.058),(.008,d,.116),"cove",.002,collide=False)

    # The door opens into the room. Its frame, leaf and handle are collidable.
    left, right = xc-.49, xc+.49
    head = z0+2.10
    for a, c in ((x0,left),(right,x1)):
        b.box(((a+c)/2,y0-.05,z0+h/2),(c-a,.1,h),r.wall_mat)
        b.box(((a+c)/2,y0+.004,z0+.058),(c-a,.008,.116),"cove",.002,collide=False)
    b.box((xc,y0-.05,(head+z1)/2),(.98,.10,z1-head),r.wall_mat)
    for x in (left,right):
        b.box((x,y0-.045,z0+1.048),(.058,.12,2.096),"door_paint",.003)
    b.box((xc,y0-.045,head),(.923,.12,.06),"door_paint",.003)
    door = r.body("entry", (left+.033,y0+.02,z0+.008),mass=31.)
    door.joint = dict(type="hinge",axis=(0,0,1),range=(0.,1.52),damping=5.6,frictionloss=1.5)
    door.box((.455,-.028,1.03),(.91,.048,2.06),"wood",.003)
    door.box((.455,-.0036,.152),(.883,.0016,.276),"silver",.0007,collide=False)
    for x in (.023,.22,.455,.69,.887):
        for h in (.033,.272):
            screw(door,(x,-.0026,h))
    for h in (.18,1.04,1.89):
        door.cyl((0,0,h),.009,.092,"steel",.001,collide=False)
    door.cyl((.808,0,1.012),.035,.012,"steel",.002,FRONT,False)
    door.cyl((.808,.028,1.012),.016,.052,"silver",.002,FRONT)
    door.box((.754,.056,1.011),(.126,.021,.017),"silver",.006)
    door.box((.446,-.0031,1.53),(.23,.001,.088),"paper",collide=False)
    door.text("KEEP DOOR CLOSED",(.446,-.0024,1.535),.0108,"black",BACK,font="bold")
    b.box((xc,y0+.025,head+.166),(.296,.039,.155),"ivory",.006,collide=False)
    b.text("EXIT",(xc,y0+.045,head+.166),.091,"ledgreen", BACK, font="bold")
    socket(r,"switch", (right+.21, y0, z0+1.14), pi, switch=True)
    # Wall thermostat: shell joint, ventilation slots, recessed LCD.
    t = r.body("thermostat", (right+.39,y0,z0+1.48), pi)
    t.box((0,-.014,0),(.142,.028,.104),"cream",.0035)
    t.box((0,-.021,0),(.1422,.001,.1042),"charcoal",.00038,collide=False)
    t.box((0,-.029,.009),(.105,.003,.057),"charcoal",.0015,collide=False)
    t.box((0,-.0304,.009),(.094,.001,.05),"lcd",.00035,collide=False)
    t.text("21.4 °",(-.011,-.031,.006),.016,"label",FRONT,font="mono")
    t.text("ROOM",(-.030,-.031,.025),.004,"label",FRONT)
    for i,key in enumerate(("HOLD","−","+")):
        x=(i-1)*.032
        t.box((x,-.03,-.031),(.019,.006,.009),"white",.0015,collide=False)
        t.text(key,(x,-.03305,-.031),.003,"charcoal",FRONT,font="bold")
    for h in np.arange(-.026,.038,.004):
        t.box((.0711,-.014,h),(.00025,.015,.002),"charcoal",collide=False)


def socket(r,name,pos,rot=0,switch=False):
    """Duplex receptacle or rocker in a beveled single-gang plate."""
    b = r.body(name, pos, rot)
    b.box((0,-.0028,0),(.075,.006,.118),"cream",.002,collide=False)
    if switch:
        b.box((0,-.006,0),(.036,.004,.068),"plastic",.001,collide=False)
        b.box((0,-.010,0),(.034,.008,.066),"ivory",.001,rot=(-.07,0,0),collide=False)
        for z in (-.047,.047):
            screw(b,(0,-.006,z),direction=-1)
        return
    screw(b,(0,-.006,0),direction=-1)
    for z in (-.021,.021):
        b.box((0,-.007,z),(.0344,.005,.032),"white",.002,collide=False)
        for x in (-.0064,.0064):
            b.box((x,-.0097,z+.004),(.0018,.0006,.008),"rubber",collide=False)
        b.cyl((0,-.00965,z-.008),.0026,.0007,"black",rot=FRONT,collide=False,n=16)


def ceiling(r):
    x0,x1,y0,y1 = r.bounds
    w,d = x1-x0, y1-y0
    xc,yc = (x0+x1)/2, (y0+y1)/2
    nx,ny = max(2,round(w/.61)), max(2,round(d/1.22))
    sx,sy = w/nx,d/ny
    z = r.ceiling
    b = r.body("ceiling")
    r.material("drop_tile","e4e4dd",rough=.75,style="acoustic")
    r.material("diffuser","ecf4fd",rough=.27,emission=3.5,style="flat")
    r.material("diffuser_warm","fff1da",rough=.27,emission=3.5,style="flat")
    b.box((xc,yc,z+.026),(w,d,.05),"drop_tile")
    for i in range(nx+1):
        b.box((x0+i*sx,yc,z),(.023,d,.006),"white",.001,collide=False)
    for j in range(ny+1):
        b.box((xc,y0+j*sy,z),(w,.018,.005),"white",.001,collide=False)
    # Fittings are the sources of room light and its long highlights in metal.
    for i in range(1,nx,3):
        for j in range(ny):
            if (j+ny)%2 != 1:
                continue
            x, y = x0+sx*(i+.5), y0+sy*(j+.5)
            b.box((x,y,z-.003),(sx-.018,sy-.018,.018),"ivory",.005,collide=False)
            warm = (i + j*3)%5 == 1
            color = (1.,.92,.81) if warm else (.90,.948,1.)
            for k in (-1, 0, 1):
                u = x+k*.293*sx
                b.box((u,y,z-.016),(.225*sx,sy-.085,.017),
                      "diffuser_warm" if warm else "diffuser",.008,collide=False)
                watts = 10.5 if j==ny-1 and not r.optical else 7.8
                r.lights.append(((u,y,z-.026),(.225*sx,sy-.085),color,watts))
    # Stepped concentric HVAC diffuser, optical smoke head and sprinkler.
    v = r.body("vent", (x0+.50*sx,yc,z-.016))
    v.box((0,0,0),(.437,.437,.02),"charcoal",.008,collide=False)
    for k in range(5):
        a=.212-.036*k
        for side in (-1,1):
            v.box((side*a,0,-.014),(.026,2*a+.026,.008),"white",.002,collide=False)
            v.box((0,side*a,-.014),(2*a-.026,.026,.008),"white",.002,collide=False)
    v.box((0,0,-.014),(.093,.093,.008),"white",.004,collide=False)
    xd = x0+2.45*sx
    for k,(radius,mat) in enumerate(((.067,"ivory"),(.05,"plastic"),(.055,"white"))):
        b.cyl((xd,y0+.39*sy,z-.009-.017*k),radius,.019,mat,.004,collide=False)
    b.sphere((xd+.015,y0+.39*sy,z-.053),.002,"ledred",collide=False)
    b.cyl((xc,yc,z-.005),.04,.01,"chrome",.002,collide=False)
    b.cyl((xc,yc,z-.018),.012,.023,"chrome",.001,collide=False)
    b.cyl((xc,yc,z-.031),.017,.003,"brass",.0005,collide=False)


def desk(r):
    x0,x1,y0,y1 = r.desk
    width,depth = x1-x0,y1-y0
    x,y = (x0+x1)/2,(y0+y1)/2
    h = -.001 - r.floor
    b = r.body("desk")
    r.material("cabinet","c1bcb2",.13,.46,"powder")
    r.material("dull_steel","888176",.53,.52,"steel")
    r.material("primer","716859",.08,.59,"paint")
    rng = np.random.default_rng(sum(r.name.encode()))
    # The original MuJoCo 'bench' geom supplies the tabletop collider.
    b.box((x,y,-.019),(width,depth,.036),r.desk_mat,.0024,collide=False)
    if r.name == "nikon":
        # Rolled metal rim around an old laminate top (photo 218).
        for at,height,thick in ((-.019,.032,.0019),(-.006,.0042,.0026),
                                (-.031,.0042,.0024)):
            b.box((x,y0-.0002,at),(width,thick,height),"aluminum",.0006,collide=False)
            for end in (x0,x1):
                b.box((end,y,at),(thick,depth,height),"aluminum",.0005,collide=False)
        for pos in np.linspace(x0+.036,x1-.036,7):
            screw(b,(pos,y0-.00115,-.019),.00285,-1)
    for q in (x0+.039,x1-.039):
        for t in (y0+.053,y1-.053):
            b.box((q,t,r.floor+h/2),(.046,.046,h-.07),"cabinet",.003)
            b.cyl((q,t,r.floor+.021),.012,.041,"steel",collide=False)
            b.cyl((q,t,r.floor+.007),.027,.014,"black",.002)
            b.cyl((q,t,r.floor+.032),.017,.008,"dull_steel",.0009,collide=False,n=6)
            for z in (-.061,-.094):
                b.cyl((q,t-.0236,z),.0081,.0016,"dull_steel",.0004,FRONT,False)
                b.cyl((q,t-.026,z),.006,.0041,"silver",.00047,FRONT,False,n=6)
            if t<0:
                for i in range(7):
                    z = r.floor+rng.uniform(.053,.216)
                    nick(b,rng,(q+rng.choice([-.017,.017]),t-.02303,z),.005,.0016)
        b.box((q,y,-.068),(.046,depth-.125,.060),"cabinet",.002)
    if r.name in ("bonder","transfer"):
        waste_bin(r,(x0+.266,y0+.239,r.floor),.16 if r.name=="bonder" else -.19)
    b.box((x,y1-.046,-.14),(width-.084,.036,.210),"cabinet",.003)
    if not r.pedestal:
        return
    # Drawer sides and recessed handles leave the interiors open for tools.
    dx = x1-.253
    d = min(.55,depth-.178)
    front = y0+.046
    top, bottom = -.074, r.floor+.09
    for a in (-.174,.174):
        b.box((dx+a,front+d*.51,(top+bottom)/2),(.017,d,top-bottom),"cabinet",.002)
    b.box((dx,front+d,(top+bottom)/2),(.34,.018,top-bottom),"cabinet",.002)
    b.box((dx,front+d/2,r.floor+.064),(.342,d-.037,.125),"charcoal",.003)
    for i in range(26):
        nick(b,rng,(dx+rng.uniform(-.132,.092),front+.01847,r.floor+rng.uniform(.018,.076)),
             rng.uniform(.004,.038),.0012)
    z = top-.004
    for i,ratio in enumerate((.21,.26,.53)):
        high = (top-bottom-.04)*ratio-.004
        dr = r.body("drawer"+str(i+1), (dx,front,z), mass=3.6+i*.77)
        dr.joint = dict(type="slide",axis=(0,-1,0),range=(0.,d*.76),
                        damping=4.,frictionloss=1.3)
        dr.box((0,0,-high/2),(.325,.018,high),"cabinet",.0021)
        dr.box((0,d*.49,.008-high),(.309,d-.026,.012),"ivory",.001)
        for a in (-.158,.158):
            dr.box((a,d*.49,-.55*high),(.009,d-.035,high*.85),"cabinet",.001)
        dr.box((0,d-.018,-.55*high),(.324,.011,high*.85),"cabinet",.001)
        for a in (-.077,.077):
            dr.rod((a,-.008,-.053),(a,-.039,-.053),.0055,"chrome")
        dr.box((0,-.040,-.053),(.17,.012,.011),"steel",.0054)
        for j in range(9-2*i):
            nick(dr,rng,(rng.uniform(-.059,.059),-.00902,rng.normal(-.055,.013)),
                 rng.uniform(.003,.013),.00073)
        for j in range(5):
            nick(dr,rng,(rng.uniform(-.154,.154),-.00902,-.0025),.007,.0015)
        if i==0:
            dr.cyl((.132,-.01,-.031),.009,.0035,"chrome",.001,FRONT,False)
            dr.box((.132,-.01185,-.031),(.002,.0003,.007),"black",collide=False)
        if i!=2:
            contents = {"nikon":("Slides", "Filters"), "zeiss":("Cover slips", "Slides"),
                        "transfer":("Stamps","Tape"), "bonder":("Wedges","Spools")}
            tilt=.015 if i==0 else -.011
            dr.box((-.092,-.00905,-.022),(.072,.0002,.015),"paper",
                   rot=(0,tilt,0),collide=False)
            dr.text(contents[r.name][i],(-.092,-.00919,-.022),.0052,"black",
                    (pi/2,tilt,0),font="hand")
        z -= high+.004


def nick(body,rng,center,width,height):
    """A broken flake of paint on the front of an enamelled part."""
    theta = np.arange(11)*2*pi/11
    size = rng.uniform(.19,.57,len(theta))
    dx = width*size*np.cos(theta)
    dz = height*size*np.sin(theta) + rng.normal(0,.12)*dx
    vertices = np.column_stack((dx,np.zeros_like(dx),dz)) + center
    body.mesh(vertices,[list(range(len(theta)))],rng.choice(["primer","dull_steel"]))


def waste_bin(r,pos,yaw):
    """An open, tapered polypropylene basket with a bunched liner folded over the lip."""
    b = r.body("waste_bin", pos, yaw, mass=.79)
    shell = r.material("bin_pp","67605a" if r.name=="bonder" else "294269",rough=.39)
    bag = r.material("bin_liner","b9b6ac",rough=.26,transmission=.35)
    # Arc-length sampling gives the rolled edge and liner even tessellation
    # along both the flat sides and the four tight corner radii.
    angle = np.linspace(0,2*pi,1001)
    uv = np.array((np.cos(angle),np.sin(angle)))
    outline = np.sign(uv)*np.abs(uv)**.24
    distance = np.r_[0,np.linalg.norm(np.diff(outline,axis=1),axis=0).cumsum()]
    count = 288
    rings = np.arange(count)/count
    x,y = [np.interp(rings*distance[-1],distance,p) for p in outline]

    def surface(rows,mat):
        vertices = []
        for z,lip in rows:
            radius = .065*z+lip
            vertices.extend(zip(x*(.111+radius), y*(.15+radius), np.broadcast_to(z,count)))
        faces = []
        for row in range(len(rows)-1):
            for i in range(count):
                a,beta = row*count+i,row*count+(i+1)%count
                faces.append((a,beta,beta+count,a+count))
        b.mesh(vertices,faces,mat,True)

    # The sloping colliders and bottom leave the whole cavity usable.
    b.box((0,0,.006),(.216,.296,.012),None)
    for z,flipped in ((0,True),(.012,False)):
        face = list(range(count))
        vertices = np.column_stack((x*.108,y*.147,np.full(count,z)))
        b.mesh(vertices,[face[::-1] if flipped else face],shell)
    for length,start,angle in ((.300,.111,0),(.222,.150,pi/2)):
        for side in (-1,1):
            reach = side*(start+.0098)
            at = (reach*np.cos(angle),reach*np.sin(angle),.196)
            b.box(at,(.006,length,.378),None,rot=(0,side*atan2(.065,1),angle))
    for sx in (-1,1):
        for sy in (-1,1):
            axis = atan2(sy,sx)
            b.box((sx*.113,sy*.147,.197),(.006,.043,.379),None,
                  rot=(0,atan2(.085,1),axis))
    surface([(0,-.003),(.006,0),(.015,0),(.351,0),(.360,.006),(.378,.008),
             (.383,.006),(.384,-.001),(.382,-.005),(.012,-.005)],shell)
    # Gathered folds wander diagonally away from the rim and flatten on it.
    phase = 2*pi*rings
    end = .247+.014*np.sin(5*phase+.6)+.032*np.cos(3*phase)
    folds = .5+.5*np.sin(48*phase+6*np.sin(9*phase)+np.cos(27*phase))
    rows = []
    for t in np.linspace(0,1,13):
        z = (1-t)*end+t*.376
        pleats = .5+.5*np.cos(58*phase+7*t+4*np.sin(16*phase))
        rows.append((z,.009+.003*pleats+.006*(1-t)*folds))
    rows.extend([(.383,.008+.001*folds),(.385,.005),(.386,-.003)])
    for z in (.384,.371,.33,.28,.12,.012):
        rows.append((z,-.006-(.004+.002*np.sin(14*phase+z*40))*folds))
    surface(rows,bag)


def stockroom(r):
    """Powder-coated stores cupboard by the entrance, with accessible shelves."""
    from .fabrication_props import shipping_box

    coat = r.material("locker", "a2afa8" if r.optical else "c5c4ba", .12,.48,"powder")
    x0,_,y0,_ = r.bounds
    b = r.body("locker", (x0+.692,y0+.224,r.floor),pi)
    b.box((0,0,.061),(.884,.382,.122), "charcoal",.0025)
    b.box((0,.193,.987),(.902,.017,1.729),coat,.0011)
    for side in (-1,1):
        b.box((side*.448,0,.987),(.024,.387,1.729),coat,.0016)
    b.box((0,0,1.872),(.922,.405,.040),coat,.002)
    for z in (.14,.711,1.174,1.574):
        b.box((0,0,z-.009),(.871,.355,.018),coat,.0014)
    for side in (-1,1):
        name = "cupboard_left" if side<0 else "cupboard_right"
        door = r.body(name,b.point((side*.446,-.218,.131)),pi,mass=4.6)
        door.joint = dict(type="hinge",axis=(0,0,side),range=(0.,1.84),
                          frictionloss=.23,damping=1.1)
        x = -side*.219
        door.box((x,.010,.859),(.451,.019,1.717),coat,.0015)
        for z in (.133,.817,1.583):
            for i in (-1,0,1):
                door.cyl((0,0,z+i*.018),.006,.0177,coat,.0007,collide=False)
        # Air slots stamped into two shallow rows in the sheet metal.
        for z in (.106,1.589):
            for k in range(4):
                h=z+k*.013
                door.box((x,0,h),(.247,.0012,.004),"charcoal",.00055,collide=False)
                door.box((x,-.001,h+.0036),(.250,.004,.0067),coat,.0012,
                         rot=(-.26,0,0),collide=False)
        u=-side*.394
        door.box((u,-.004,.860),(.048,.012,.140),"black",.0035)
        for z in (.811,.908):
            door.box((u,-.013,z),(.018,.024,.009),"steel",.001)
        door.box((u,-.023,.86),(.022,.008,.108),"chrome",.002)
        door.cyl((u,-.027,.819),.0076,.004,"brass",.001,FRONT,False)
        door.box((u,-.029,.819),(.001,.0003,.006),"black",collide=False)
        if side<0:
            door.box((x,0,1.36),(.184,.0013,.050),"paper",.0003,
                     rot=(0,-.014,0),collide=False)
            door.text("OPTICS" if r.optical else "LAB SUPPLIES",
                      (x,-.0008,1.36),.014,"black",(pi/2,-.014,0),font="bold")
    for i,(x,z,w,h,title) in enumerate((
            (-.008,.14,.746,.44,"SPARES"), (-.206,.711,.354,.231,"CLEAN WIPES"),
            (.191,.711,.345,.336,"GLOVES"), (.205,1.174,.315,.228,"COMPONENTS"),
            (-.202,1.574,.346,.184,"LENS TISSUE"))):
        shipping_box(r, "stored_"+str(i), b.point((x,0,z)),
                     (w,.314,h), title,pi+(-.024 if i%2 else .011))
    # Dust-capped socket and service conduit beside the cabinet.
    socket(r,"service_outlet",(x0+.061,y0,r.floor+.416),pi)


def furnish(r):
    from .scene import FAMILIES
    if FAMILIES[r.name] in ("handling", "process_equipment", "nanolab"):
        from .cleanroom import interior
        interior(r)
        return
    walls(r)
    ceiling(r)
    if FAMILIES[r.name] == "photoptics":
        return
    if r.desk:
        desk(r)
    stockroom(r)
