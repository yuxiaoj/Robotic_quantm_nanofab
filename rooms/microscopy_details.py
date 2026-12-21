"""Photo-based microscope additions in the original instrument body frames."""
from math import atan2, cos, pi, sin, tau
from random import Random

import numpy as np

from .decals import decal
from .optical_trim import inventory, rounded, sticker
from .props import camera_plug
from .scene import rotation


FRONT = (pi / 2, 0., 0.)
BACK = (pi / 2, 0., pi)
RIGHT = (pi / 2, 0., pi / 2)
LEFT = (pi / 2, 0., -pi / 2)


def plugged_lead(r, name, points, radius, start, end,
                 start_axis=(0,1,0), end_axis=(0,-1,0), **jacket):
    """Add straight ends along each plug's outward axis in its panel frame."""
    pitch = 4.5*radius

    def relief(tip, port, axis):
        direction = np.asarray(axis)/np.linalg.norm(axis)
        if port in r.bodies:
            direction = rotation(r.bodies[port].rot) @ direction
        return tip + 1.25*pitch*direction

    path = [points[0], relief(points[0], start, start_axis), *points[1:-1],
            relief(points[-1], end, end_axis), points[-1]]
    r.cable(name, path, radius=radius, start=start, end=end,
            boot_step=pitch, lock_start=True, lock_end=True, **jacket)


def materials(r):
    r.material("bench_laminate", "cbb584", .02, .45, "paint")
    r.material("bench_phenolic", "292727", .16, .36, "powder")
    r.material("old_enamel", "efe7d6", .04, .35, "paint")
    r.material("microscope_stage", "151416", .31, .31, "powder")
    r.material("scuffed_lacquer", "494746", .26, .57, "steel")
    r.material("nickel", "d7d9db", .95, .17, "brushed")
    r.material("objective", "edeeef", .91, .155, "flat")
    r.material("ocular_coating", "dee7ed", 0., .014, "glass", transmission=.998)
    r.material("ocular_tube", "16151a", .42, .23, "plastic")
    r.material("engraving", "100d0d", 0, .43, "flat")
    r.material("dark_nickel", "42454f", .87, .22, "steel")
    r.material("camera_blue", "284897", .62, .27, "brushed")
    r.material("camera_leather", "16171a", .02, .51, "rubber")
    r.material("camera_skin", "252628", .25, .33, "powder")
    r.material("ocular_trim", "19181d", .29, .308, "paint")
    r.material("marker_shell", "e1e2dc", 0, .43)
    r.material("contact_gold", "dcb993", .86, .33, "brushed")
    r.material("cable_gray", "918c85", 0, .48, "rubber")
    r.material("clear_tape", "faf8ef", 0, .105, "glass", transmission=.95)
    r.material("camera_tape", "ccd3dc", 0, .13, "glass", transmission=.76)
    r.material("carrier_blue", "375fa3", .09, .18, "glass", transmission=.31)
    r.material("petri_clear", "f4fbff", 0, .036, "glass", transmission=.995)
    r.material("slide_box", "502749", 0, .52, "paper")
    r.material("gel_orange", "e56928", .03, .31, "glass", transmission=.12)
    r.material("sample_ink","181424", 0, .56,"flat")
    r.material("dust", "675e52", .06, .71, "flat")
    r.material("ink_blue", "232b5a", 0, .60, "flat")
    r.material("marker_green", "a6cb21", 0, .37)
    r.material("pearl", "ebe5d2", .02, .40, "plastic", transmission=.15)
    r.material("rack_red", "b93945", .26, .34, "powder")
    r.material("rack_blue", "435666", .29, .45, "powder")
    r.material("oxidation", "654740", .22, .61, "steel")
    r.material("carton_fiber", "bea280", 0, .74, "paper")
    r.material("bubble_wrap", "f5f9ff", .06, .17, "flat", transmission=.56)
    r.material("teal", "569b96", .02, .53, "paper")
    r.material("resist_blue", "51408c", .65, .13, "flat")
    r.material("frostdrop", "e6e3da", 0, .35, "glass", transmission=.45)
    r.material("sticky", "ffed94", 0, .65, "paper")
    r.material("mint", "bddeb0", 0, .53, "paper")
    r.material("wash_poly", "fffeee", 0, .24, "glass", transmission=.873)
    r.material("wash_fluid", "fcfdfc", 0, .006, "glass", transmission=1.)
    r.material("wash_cap", "f4f208", 0, .41, "plastic")
    r.material("nitrile", "206ea9", 0, .53, "rubber")
    r.material("vinyl_blue", "242e69", 0, .39, "plastic")
    r.material("grinding", "6f6b66", .90, .31, "brushed")
    if r.name == "nikon":
        r.material("rolled_tape", "f4e6b0", 0., .24, "glass", transmission=.52)
    else:
        r.material("rolled_tape", "e5e0da", 0., .52, "glass", transmission=.09)
    r.material("hub_blue", "389eca", 0, .31, "plastic")
    r.material("bench_pad", "afa9a6", .33, .44, "powder")
    r.material("stereo_lens", "34465d", .39, .045, "glass", transmission=.12)
    r.material("zip_poly","fbfcff",rough=.12,style="glass",transmission=.957)
    r.material("bulb_rubber","b11b19",rough=.55,style="rubber")
    r.material("kraft_light","c39e73",rough=.66,style="cardboard")
    r.material("kraft_dark","946849",rough=.62,style="cardboard")
    r.material("stock_poly","dce6eb",rough=.195,style="glass",transmission=.84)
    r.material("stock","e3dcce",rough=.47,style="paper")
    r.material("carbon","262325",rough=.41,style="paper")
    r.material("gum","928977",rough=.62,style="rubber")


def screw(b, center, radius=.0017, rot=FRONT):
    normal = rotation(rot)[:, 2]
    b.cyl(center, radius, radius*.28, "nickel", radius*.07, rot=rot, collide=False, n=16)
    b.cyl(center + normal*(radius*.15), radius*.47, radius*.06,
          "black", rot=rot, collide=False, n=6)


def foil_patch(b, sample, seed, cols, rows, roughness=.0009, mat="foil"):
    """Triangular creases in a thin sheet traced between folds.

    Each (u,v) sample supplies a rest point and an outward normal. Wide,
    diagonal ridges cross and break up into sharp facets. Jittering the
    sampling lattice avoids a visible regular triangle pattern.
    """
    rng = Random(seed)
    vertices = []
    normals = []
    for j in range(rows + 1):
        for i in range(cols + 1):
            u = (i + (rng.uniform(-.28, .28) if 0 < i < cols else 0)) / cols
            v = (j + (rng.uniform(-.31, .31) if 0 < j < rows else 0)) / rows
            point, normal = sample(u, v)
            a = sin(u*31 + sin(5*v)*2.6 + v*10)
            c = sin(18*v - 9*u + .37*sin(46*u))
            relief = roughness * (.36*rng.random() + a*a + .87*c*c + abs(a - c))
            normal = np.asarray(normal)
            normals.append(normal)
            vertices.append(point + normal*relief)
    faces = []
    for j in range(rows):
        for i in range(cols):
            p = j*(cols + 1) + i
            quad = [p, p + 1, p + cols + 2, p + cols + 1]
            if rng.random() > .5:
                quad = quad[1:] + quad[:1]
            faces.extend(((quad[0], quad[1], quad[2]), (quad[0], quad[2], quad[3])))
    # A room contains hundreds of thousands of small foil facets. Orient
    # each patch together, preserving the seeded creases and triangulation.
    vertices = np.asarray(vertices)
    faces = np.asarray(faces, dtype=np.int32).reshape(-1, 3)
    a, c, d = faces.T
    side = np.cross(vertices[c] - vertices[a], vertices[d] - vertices[a])
    inside = np.einsum("ij,ij->i", side, np.asarray(normals)[a]) < 0
    faces[inside, 1:] = faces[inside, :0:-1]
    b.mesh(vertices, faces, mat)


def coupler_wrap(b, y, z, radius, height):
    """Pull diagonal creases between the two lips of the taped coupling."""
    def collar(u,v):
        a = tau*u+pi/2
        uneven = v*v*(.0008*sin(a*5)+.00053*cos(a*13))
        fold = abs(sin(8*a - 2.481*v + 1.36*cos(3*a)))**17
        fold += .72*abs(sin(6*a + 2.653*v + .47*sin(4*a)))**22
        width = radius+.00129*fold+.0019*(1.-v)**3-.00064*sin(pi*v)
        return (width*cos(a), y+width*sin(a), z+height*v+uneven), (cos(a),sin(a),0)

    foil_patch(b,collar,322,140,14,.00024,mat="camera_tape")


def edge_wear(b, y, z, w, d, seed):
    """Rubbing, curved drag marks and nicks in the lacquer around the guides."""
    rng = Random(seed)
    vertices,faces = [],[]
    for side in (-1,1):
        for k in range(51):
            # Irregular little chains of exposed aluminum stop short of
            # the corner bevels. Keep clear of the sample and screw seats.
            x = rng.uniform(-w*.37,w*.37)
            py = y + side*(d/2 - rng.uniform(.0007,.0011))
            length = rng.uniform(.00005,.0021)
            if k%11 == 0:
                length *= 2.4
            i = len(vertices)
            vertices.extend([(x,py,z),(x+length,py+rng.uniform(-.00035,.00015),z),
                             (x+length*.38,py+rng.uniform(.00004,.0002),z)])
            faces.append((i,i+1,i+2))
    b.mesh(vertices,faces,"grinding")
    vertices,faces = [],[]
    for side in (-1,1):
        # Streaks from wiping the deck and sliding glass and tools over
        # its outer corners. Their chords never enter the specimen seat.
        for k in range(60):
            angle = rng.uniform(-1.1,1.1)
            length = rng.uniform(.003,.021)
            width = rng.uniform(.000012,.000095)
            bend = rng.uniform(-.014,.014)
            start = (side*w*rng.uniform(.337,.423),y-d*rng.uniform(.02,.378),z)
            frame = rotation(angle)
            for j in range(7):
                t = j/6-.5
                pressure = (1.-3.6*t*t)*rng.uniform(.55,1.)
                for sign in (-1,1):
                    local = [length*t,bend*t*t + .5*width*pressure*sign,0.]
                    vertices.append(start+frame@local)
                if j and rng.random()>.148:
                    i = len(vertices)-4
                    faces.append((i,i+2,i+3,i+1))
    b.mesh(vertices,faces,"scuffed_lacquer")


def plinth_guard(b):
    """Foil taped across the front lip in Nikon photos 218 and 225."""
    def apron(u, v):
        x = .155*(u-.5)
        # Rear edge curves around the transmitted-light pedestal.
        back = -.083 - .016*max(0, 1-(x/.041)**2)
        if v < .55:
            return (x, back + (-.136-back)*v/.55, .0456), (0, 0, 1)
        if v < .68:
            a = (v-.55)*pi/.26
            return (x, -.136-.011*sin(a), .0346+.011*cos(a)), (0, -sin(a), cos(a))
        z = .0346 - (v-.68)*(.030 + .002*cos(u*15))/.32
        return (x, -.147, z), (0, -1, 0)

    foil_patch(b, apron, 417, 61, 36)
    for side in (-1, 1):
        def side_fold(u, v):
            y = -.149 + .058*u
            z = .006 + .042*v
            return (side*.0769, y, z), (side, 0, 0)
        foil_patch(b, side_fold, 423 + side, 20, 15)
        b.box((side*.079, -.105, .029), (.00035, .025, .041),
              "clear_tape", .00008, rot=(.07*side, 0, 0), collide=False)
    b.box((0, -.1455, .024), (.157, .009, .042), None)


def nikon_camera(r):
    """Finish the cooling grooves and plug both ports on the blue CCD."""
    b = r.body("ccd_head", parent="@stand")
    r.assign["bluecam"] = "camera_blue"
    for i in range(16):
        b.box((-.02265, -.098+i*.00285, .479), (.00165, .00085, .021),
              "camera_blue", .0002, collide=False)
    for i in range(14):
        for side in (-1, 1):
            b.box(((i-6.5)*.0029, -.076 + side*.0256, .479), (.0009, .00145, .021),
                  "camera_blue", .0002, collide=False)
    for x in (-.014, .014):
        screw(b, (x, -.1023, .4638), .00125)
    camera_plug(r, "ccd_video", "@stand", (-.01,-.074,.525), 0,
                (.0138,.011,.0265), .0115, "DATA")
    b.cyl((.01,-.077,.499), .005, .004, "steel", .00031, collide=False)
    b.cyl((.01,-.077,.501), .0031, .0002, "black", collide=False)
    b.cyl((.01,-.077,.50115), .00071, .00012, "brass", collide=False)
    plug = r.body("trigger_plug", (.01,-.077,.528), parent="@stand",
                  mass=.009, terminal=("ccd_trigger","start"))
    plug.cyl((0,0,-.019), .0055, .017, "nickel", .0005)
    plug.cyl((0,0,-.0275), .0033, .00021, "ivory", .00009, collide=False)
    plug.cyl((0,0,-.029), .00058, .003, "brass", .00022, collide=False)
    for z in (-.026,-.023,-.012):
        plug.cyl((0,0,z), .0065, .0013, "silver", .00018, collide=False)
    for j in range(32):
        a = tau*j/32
        plug.cyl((.00555*cos(a), .00555*sin(a), -.0175),
                 .00024, .009, "nickel", collide=False, n=8)
    plug.cyl((0,0,-.0055), .0047, .011, "rubber", .0004)
    for z in (-.009,-.007,-.005):
        plug.cyl((0,0,z), .0053, .001, "plastic", .00024, collide=False)
    b.cyl((-.007,-.092,.5013),.0035,.0114,"nickel",.00033,collide=False)
    b.box((-.010,-.092,.507),(.012,.008,.009),"black",.0013,collide=False)
    b.cyl((-.0175,-.092,.507),.0024,.009,"rubber",.00055,LEFT,False)
    b.text("DC IN",(.004,-.092,.49704),.00129,"label",font="bold")
    b.text("TRIG",(.011,-.065,.49704),.00129,"label",font="bold")
    b.box((.02344,-.070,.470),(.00018,.025,.005),"label",
          .00007,rot=(.029,0,0),collide=False)
    b.text("DIGITAL   CCD",(.02355,-.070,.470),.00144,
           "black",(pi/2,-.029,pi/2),font="bold")
    coupler_wrap(b,-.076,.431,.0212,.0075)
    coupler_wrap(b,-.076,.451,.0216,.0094)
    # A translucent tag peels slightly away from the taped coupler.
    b.mesh([(-.018,-.089,.451), (-.022,-.085,.451), (-.024,-.088,.455), (-.021,-.094,.456),
            (-.024,-.094,.461), (-.021,-.096,.462)],
           [(0,1,2,3), (3,2,4,5)], "clear_tape")


def nikon_stand(r):
    r.hide.extend(("Socket number","Split-path legend","Coupler loose transparent upper wrap",
                   "Stage safety label","Stage caution print"))
    r.hide.extend(f"Port {n} engraving" for n in (1,2,6,7))
    b = r.body("scope_trim", parent="@stand")
    plinth_guard(b)
    # The three CCD leads bear on the sides and rounded rear shoulder
    # of the illuminator cover, outside the native roof proxy.
    b.cyl((0,.130,.327),.015,.139,None,rot=(0,pi/2,0))
    b.box((0,.140,.318),(.139,.010,.019),None)
    b.box((0,.014,.320),(.146,.231,.038),None)
    # Printed selector chart above the rod, after photo 224.
    b.box((.05818,-.063,.369),(.00027,.037,.015),"ivory",.00012,collide=False)
    for i,(ratio,camera) in enumerate(((100,0),(20,80),(0,100))):
        y = -.074+.011*i
        b.box((.05836,y,.373),(.00012,.0062,.00024),"black",collide=False)
        b.box((.05836,y-.0032,.373),(.00012,.00024,.0031),"black",collide=False)
        b.box((.05836,y-.0016+.0016*i,.373),(.00012,.0017,.0029),"black",collide=False)
        b.text(str(camera),(.05835,y,.369),.0021,"black",RIGHT)
        b.text(str(ratio),(.05835,y,.3656),.0021,"black",RIGHT)
    for x,y,rad in ((.036,.007,.0068),(-.036,.021,.0043)):
        b.cyl((x,y,.345),rad,.0068,"black",.0007,collide=False)
        b.cyl((x,y,.34842),rad*.65,.00026,"charcoal",.00008,collide=False)
    b.box((0,.0532,.206),(.101,.0021,.024),"plastic",.001,collide=False)
    for x,legend in ((-.026,"CE   GS"),(.025,"UL")):
        b.box((x,.052,.207),(.027,.00024,.012),"silver",.00012,collide=False)
        b.text(legend,(x,.05186,.208),.0061,"black",FRONT,font="bold")
        if x>0:
            b.text("MICROSCOPE",(x,.05186,.203),.0015,"black",FRONT)
    # Second nameplate, inventory sticker, and the projecting left cassette.
    b.box((-.07135,.09,.213), (.0017,.055,.027), "nickel", .0006, collide=False)
    b.box((-.07235,.09,.213), (.001,.053,.025), "black", .00046, collide=False)
    for name, z, size in [("Nikon",.221,.0058), ("ECLIPSE",.213,.0047), ("E1000",.205,.006)]:
        b.text(name, (-.07294,.09,z), size, "paper", LEFT, font="bold")
    inventory(b,(-.05821,-.073,.362),"OPT-0174",.031,rot=(pi/2,-.052,-pi/2))
    b.box((-.079,-.057,.254), (.028,.066,.032), "anodized", .002)
    b.box((-.094,-.057,.254), (.004,.067,.034), "black", .0011, collide=False)
    for y in (-.082,-.032):
        screw(b, (-.0963,y,.249), .0022, LEFT)
    b.box((-.064,.044,.026), (.026,.053,.025), "cream", .0011, collide=False)
    for y, radius in ((.011,.006),(.038,.009)):
        b.cyl((-.08,y,.022), radius, .008, "black", .00066, rot=LEFT, collide=False)
        b.cyl((-.0842,y,.022), radius*.60, .0008, "plastic", rot=LEFT, collide=False)
    b.text("ND    FILTER", (-.0773,.023,.036), .002, "black", LEFT)
    b.cyl((-.08,-.053,.026), .0128, .0095, "rubber", .0016, rot=LEFT, collide=False)
    b.text("LAMP", (-.0772,-.053,.043), .002, "black", LEFT)
    for k in range(11):
        a=(k-5)*.26
        b.text(str(k+2), (-.0772, -.053-.016*sin(a), .026+.014*cos(a)), .00134,
               "black", LEFT)
    deck = r.body("deck_trim",parent="@carriage_x")
    edge_wear(deck,-.070,.157012,.2125,.130,142)
    angle = pi/2-.047
    sticker(deck,(.097,-.080,.157137),.026,.0112,"stock",rot=angle)
    deck.text("▲  CAUTION",(.0952,-.08,.15721),.00260,"carbon",angle,font="bold")
    deck.text("MOVING STAGE",(.099,-.08,.15721),.00218,"carbon",angle)
    # Flush, opaque chip insert. The original flat surface still carries
    # the die, including when the objective is only 1 mm above it.
    for sign in (-1,1):
        deck.box((.054*sign,-.063,.157001),(.00064,.049,.00001),
                 "engraving",collide=False)
        deck.box((0,-.063+.024*sign,.157001),(.108,.00064,.00001),
                 "engraving",collide=False)
        deck.box((0,-.063+.02443*sign,.157001),(.107,.00026,.00001),
                 "dark_nickel",collide=False)
    for side in (-1,1):
        for y in (-.045,-.095):
            screw(deck,(side*.10625,y,.152),.00145,RIGHT if side>0 else LEFT)
        # Small return clips and inspection marks on the specimen guides.
        x = .055*side
        deck.box((x,-.066,.15814),(.0033,.007,.00024),
                 "dark_nickel",.00009,collide=False)
        deck.box((x,-.063,.15828),(.0031,.00039,.00007),"silver",collide=False)
    ring = r.body("socket_labels",parent="@turret")
    # Transparent strips across the bevel of the taped motorized nosepiece.
    def dust_seal(u,v):
        angle = tau*u
        z = .009 + .00425*v - .00048*(1-v)*sin(17*angle)
        radius = .05006 - max(0, z-.009)*.5
        return (radius*sin(angle),radius*cos(angle),z), (sin(angle),cos(angle),0)

    foil_patch(ring,dust_seal,233,115,5,.00035,mat="clear_tape")
    for i in range(7):
        t = -tau*i/7
        ring.box((.04947*sin(t),-.04947*cos(t),.0011),(.0034,.00017,.0035),
                 "paper",.00008,rot=t,collide=False)
        ring.text(str(i+1),(.04960*sin(t),-.04960*cos(t),.0011),
                  .0021,"black",(pi/2,0,t))
    # Fitted cable backshell on the existing moving 25-pin axis connector.
    plug = r.body("axis_plug", parent="@lift")
    plug.box((.125,-.062,.116), (.017,.034,.0145), "contact_gold", .0018)
    plug.box((.126,-.062,.105), (.017,.019,.014), "contact_gold", .003)
    plug.cyl((.126,-.062,.096), .0051, .010, "rubber", .0006, collide=False)
    for x in (.1247,.1253):
        plug.box((x,-.0792,.116),(.0004,.0004,.010),"brass",.00018,collide=False)
    plug.cyl((.13462,-.062,.105),.0068,.00034,"brass",.00012,RIGHT,False)
    plug.cyl((.13477,-.062,.105),.0064,.00034,"contact_gold",.00012,RIGHT,False)
    plug.text("XY", (.13497,-.062,.1058), .0032, "brass", RIGHT,font="bold")
    plug.text("DS-25",(.13497,-.062,.1024),.0016,"brass",RIGHT)
    for y in (-.081,-.043):
        plug.cyl((.123,y,.118), .0018, .017, "chrome", rot=RIGHT, collide=False)
        plug.cyl((.131,y,.110), .0018, .016, "chrome", .00037, collide=False)
        plug.cyl((.131,y,.101), .0026, .008, "nickel", .00079, collide=False)
        for j in range(16):
            angle = tau*j/16
            plug.cyl((.131+.0026*cos(angle), y+.0026*sin(angle), .101), .00021,
                     .0071, "nickel", n=8, collide=False)
        screw(plug, (.132,y,.118), .0023, RIGHT)
    nikon_camera(r)


def camera_fittings(b):
    """Viewfinder, hot-shoe cover, split strap loops and open connector door."""
    # The optical axis now points down. The viewfinder and rear panel
    # point up, and the lettering on the top plate reads upside down.
    rounded(b,(.034,-.020,.0402),(.034,.025,.0121),.0048,"camera_skin",bevel=.001)
    rounded(b,(.034,-.020,.0467),(.032,.023,.0068),.0051,"rubber",bevel=.0014)
    rounded(b,(.034,-.020,.05005),(.019,.013,.00062),.0016,"dark_nickel",bevel=.00025)
    rounded(b,(.034,-.020,.05034),(.017,.011,.00043),.0016,"stereo_lens",bevel=.00017)
    b.cyl((.015,-.013,.043),.0049,.004,"camera_leather",.0007,rot=RIGHT,collide=False)
    b.box((-.014,-.0339,.024),(.0227,.0017,.0214),"anodized",.00051,collide=False)
    b.box((-.014,-.03451,.024),(.0214,.00085,.0202),"camera_skin",.00035,collide=False)
    b.box((.0083,-.0341,.0235),(.021,.0022,.0218),"anodized",.00046,collide=False)
    b.box((.0083,-.03513,.0237),(.0165,.0017,.0179),"rubber",.00062,collide=False)
    b.box((.0083,-.03608,.027),(.0097,.00071,.00118),"black",.00039,collide=False)
    for x in (-.00155,.01815):
        b.box((x,-.0352,.024),(.0011,.0015,.0187),"dark_nickel",.00027,collide=False)
    b.box((-.004,-.03258,.03497),(.0621,.00024,.00058),"anodized",collide=False)
    for side,x in ((-1,-.0648),(1,.0538)):
        screw(b,(x,-.023,.026),.00134,LEFT if side<0 else RIGHT)
        b.cyl((x+.001*side,-.024,.017),.0021,.0054,"silver",.00051,RIGHT,False)
        # An overlapping wire loop with a black sleeve. It hangs down
        # from the lug under its own weight on the inverted camera.
        x += .0041*side
        b.lathe((x,-.024,.017),
                [(.00219,-.00197),(.00219,.00194),(.00114,.00194),(.00114,-.00197)],
                "chrome",rot=FRONT,n=24)
        loop = [(-.0266,.017),(-.0208,.017),(-.0177,.0102),(-.0172,.0079),
                (-.0182,.0066),(-.0298,.0067),(-.031,.0078),(-.0307,.0097),
                (-.0266,.017)]
        for p,q in zip(loop,loop[1:]):
            b.rod((x,*p),(x,*q),.00063,"nickel",False,n=12)
            b.sphere((x,*p),.00063,"nickel",collide=False)
        b.box((x,-.024,.0134),(.0037,.0093,.0041),"plastic",.001,collide=False)
    b.box((.0544,.002,.014),(.0014,.027,.010),"anodized",.001,collide=False)
    b.box((.060,.002,.011),(.011,.028,.0016),"camera_skin",.00047,
          rot=(0,-.14,0),collide=False)
    for y in (-.007,.012):
        b.box((.0635,y,.01235),(.0022,.0029,.0009),"black",.00029,collide=False)


def zeiss_camera(r):
    """The mirrorless camera looks down the tube in photographs 250/255.

    Its mode dial and shutter face the operator and the LCD folds back.
    Only camera pieces above the existing bayonet are replaced.
    """
    r.hide.extend(("Mirrorless camera body", "Textured camera handgrip", "Camera back",
                   "Camera control dial", "Shutter button", "Rear command wheel",
                   "Camera model", "Camera brand", "Display hinge", "Tilt LCD panel",
                   "LCD display", "Camera LCD status", "Camera strap lug",
                   "Camera top dial shoulder", "Camera connector door",
                   "Clear improvised phototube wrap"))
    r.hide_geoms.add("visual_base__graphite")  # Entire mesh belongs to the old camera.
    for shell in ("Mirrorless_camera_body", "Textured_camera_handgrip", "Camera_back_bezel",
                  "Camera_control_dial", "Camera_control_dial_001", "Shutter_button",
                  "Rear_command_wheel", "Display_hinge", "Tilt_LCD_panel"):
        r.hide_geoms.add("surface_" + shell)
    for mat in ("black", "rubber", "darkmetal", "optic", "paper", "steel"):
        r.trim_mesh["base__" + mat + ".obj"] = .493
    b = r.body("digital_camera", pos=(0, -.045, .509), parent="@base")
    coupler_wrap(b,0,-.0405,.0266,.017)
    b.cyl((0,0,-.0125), .023, .026, "anodized", .0011)
    b.cyl((0,0,-.002), .029, .005, "black", .00075, collide=False)
    b.cyl((0,0,-.0046), .0277, .0009, "dark_nickel", .00026, collide=False)
    for j in range(72):
        t = j*tau/72
        b.cyl((.029*cos(t),.029*sin(t),-.002), .00034, .004, "charcoal",
              n=8, collide=False)
    b.cyl((.0378,0,-.050), .00195, .025, "black", .00037, RIGHT)
    b.cyl((.0506,0,-.050), .0032, .004, "black", .0005, RIGHT, False)
    b.box((-.006,0,.020), (.120,.065,.040), "camera_skin", .0034)
    b.box((-.046,-.001,.010), (.038,.061,.058), "camera_leather", .009)
    b.box((-.046,-.030,.016), (.038,.009,.042), "camera_skin", .0031, collide=False)
    b.box((.009,-.032,.023), (.073,.0025,.0224), "camera_skin", .0011, collide=False)
    b.box((.0533,0,.034),(.002,.054,.002),"charcoal",.0005,collide=False)
    b.box((.0535,-.009,.011),(.0015,.033,.009),"anodized",.00045,collide=False)
    b.text("MULTI",(.05435,-.009,.008),.00141,"label",RIGHT,font="bold")
    b.cyl((.022,-.03329,.017),.00155,.00014,"paper",rot=FRONT,collide=False)
    b.cyl((.022,-.03335,.017),.00108,.00011,"black",rot=FRONT,collide=False)
    b.box((.022,-.033421,.017),(.0062,.000034,.00046),"paper",collide=False)
    camera_fittings(b)
    inverted = (pi/2, pi, 0)
    b.text("α6500", (.036,-.03332,.024), .00445, "paper", inverted, font="bold")
    b.text("SteadyShot INSIDE  4K", (.032,-.03332,.030), .00183, "label", inverted)
    b.text("SONY", (0,-.0305,.00004), .0034, "paper", (pi,0,0), font="bold")
    for j in range(2):
        x = -.055+j*.0085
        b.cyl((x,-.035,.009), .0028, .0025, "black", .0004, FRONT, False)
        b.text(("C1","C2")[j], (x,-.03635,.009), .00237, "paper", inverted, font="bold")
    for x, z, radius in [(-.054,.025,.0072),(-.036,.026,.0096),(-.044,-.007,.0082)]:
        b.cyl((x,-.035,z), radius, .005, "dark_nickel", .00045, FRONT, False)
        b.cyl((x,-.0371,z), radius*.97, .004, "black", .00045, FRONT, False)
        for j in range(60):
            a = tau*j/60
            p = x+radius*sin(a), -.0368, z+radius*cos(a)
            b.cyl(p, .00025, .0035, "plastic", rot=FRONT, collide=False, n=8)
    b.cyl((-.044,-.0397,-.007), .0056, .002, "anodized", .00055, FRONT, False)
    b.text("ON",(-.056,-.0347,.001),.00207,"paper",inverted,font="bold")
    b.text("OFF",(-.056,-.0347,-.003),.00207,"paper",inverted,font="bold")
    for j, glyph in enumerate(["M","1","2","◪","□","SCN","AUTO","P","A","S"]):
        a = tau*j/10 - .35
        b.text(glyph, (-.036+.0068*sin(a),-.03919,.026+.0068*cos(a)),
               .00294 if len(glyph)==1 else .00152,
               "paper" if glyph!="AUTO" else "teal", (pi/2,a,0), font="bold")
    b.box((.054,.004,.024),(.002,.031,.018),"camera_leather",.0008,collide=False)
    camera_plug(r, "capture_link", "@base", (.083,-.041,.534), RIGHT,
                (.012,.0072,.0274), .007, "HDMI")
    # Low-profile recharge plug with a ribbed boot pointing down.
    b.box((.059,.022,.012),(.012,.006,.006),"black",.001,collide=False)
    b.cyl((.062,.022,.0065),.00245,.009,"rubber",.00036,collide=False)
    for z in (.004,.006,.008):
        b.cyl((.062,.022,z),.00283,.001,"rubber",.00024,collide=False)
    # Thumb pad and hinge arms.
    b.box((-.051,.016,.041),(.018,.018,.003),"camera_leather",.001,collide=False)
    b.cyl((-.050,-.009,.041),.0101,.003,"anodized",.00054,collide=False)
    b.cyl((-.050,-.009,.043),.004,.002,"plastic",.00041,collide=False)
    for x in (-.027,.042):
        b.box((x,.010,.0434),(.0035,.0038,.022),"black",.0005,rot=(1.21,0,0),collide=False)
        b.cyl((x,.001,.047),.003,.006,"dark_nickel",.0003,RIGHT,False)
    b.box((.008,.011,.0439),(.039,.005,.014),"charcoal",.0011,rot=(1.18,0,0),collide=False)

    panel = r.body("flip_display", pos=(.007,-.044,.556),
                   rot=(-.24,0,0), parent="@base")
    panel.box((0,0,.020),(.078,.0046,.049),"black",.0016)
    panel.box((0,-.0025,.019),(.070,.00056,.040),"black",.00049,collide=False)
    decal(r,panel,"camera_status",lambda u,v: (.06942*u,-.00280,.019+.03942*v))
    panel.text("SONY",(0,-.00236,.0416),.0022,"label",inverted,font="bold")


def zeiss_deck(r):
    b = r.body("holder_detail",parent="@stage_x")
    edge_wear(b,0,.007013,.202,.154,149)
    # The tiny return spring peeks out behind the slide in photo 257.
    b.box((-.003,.019,.0074),(.022,.0044,.0008),"black",.00021,collide=False)
    for x in (-.0114,.0068):
        b.box((x,.0173,.00786),(.0035,.0028,.00172),
              "dark_nickel",.00037,collide=False)
    span = np.linspace(0.,1.,157)
    vertices,faces = [],[]
    for i,u in enumerate(span):
        phase = 13*tau*u
        for j in range(6):
            a = j*tau/6
            radius = .00071+.00015*cos(a)
            x = -.010+.0157*u+.00015*sin(a)
            vertices.append((x,.017+radius*cos(phase),.00812+radius*sin(phase)))
            if i:
                tail = 6*i+j
                nxt = 6*i+(j+1)%6
                faces.append((tail-6,tail,nxt,nxt-6))
    b.mesh(vertices,faces,"chrome",smooth=True)
    for x in (-.043,.015):
        b.cyl((x,.024,.01242),.00227,.00011,"steel",.00005,collide=False)
    screw(b,(-.039,.020,.0085),.0008,rot=0)
    screw(b,(.005,.022,.0085),.00075,rot=0)
    # Foil folded into the front half-round of the deck opening (257).
    # Leave 28 mm about the stage centre clear for ±25 mm Y travel.
    def lining(u,v):
        y = -.04594 + v*.01764
        x = (2*u-1)*(.022**2-(y+.024)**2)**.5
        z = .00162+.00176*cos(8*u-4*v)+.00091*abs(2*u-1)
        return (x,y,z),(0,0,1)
    foil_patch(b,lining,396,36,19,.00056)
    # A reflective foil collar is visible through the slotted stage.
    # Keep the optical path and the slide itself unobstructed.
    guard = r.body("condenser_collar",parent="@focus")

    def rolled_foil(u,v):
        a = tau*u
        radius = .017+.014*v + .00069*cos(7*a)
        z = .1464 + .0017*sin(pi*v)
        return (radius*cos(a),-.070+radius*sin(a),z),(0,0,1)

    foil_patch(guard,rolled_foil,192,81,9,.00045)


def zeiss_stand(r):
    r.hide.append("Zeiss barrel engraving")
    zeiss_camera(r)
    zeiss_deck(r)
    b = r.body("scope_trim",parent="@base")
    # Retain the shells and give each eyecup a distinct stepped edge.
    r.hide.extend(("Hollow rubber eyecup","Ocular field marking","Diopter number",
                   "Eyepiece inner black well"))
    r.trim_mesh["base__rubber.obj"] = [.493,
        ((-.0515,-.211,.405),(-.0105,-.181,.445)),
        ((.0105,-.211,.405),(.0515,-.181,.445))]
    axis_angle = atan2(.850, .5268)
    for side in (-1,1):
        origin = (.031*side,-.135,.387)
        rot = (axis_angle,0,0)
        axes = rotation(rot)
        b.lathe(origin,[(.0132,.0618),(.0132,.0646),(.0112,.0646),(.0107,.0640),
                        (.0106,.0626),(.0081,.0624),(.0081,.0618)],
                "anodized",rot=rot,n=64)
        b.lathe(origin,[(0,.0623),(.008,.0625),(.0106,.0631),(.0106,.0637),
                        (.0102,.0641),(.0087,.0647),(.007,.0651),(.004,.06558),
                        (0,.06572)],"ocular_coating",rot=rot,n=64)
        # Broad white diopter marks run parallel to the optical axis.
        for j in range(8):
            a = j*pi/4+.073
            rim = origin+axes @ [.01907*cos(a),.01907*sin(a),.0511]
            b.cyl(rim,.00029,.0056,"paper",rot=rot,n=10,collide=False)
        b.sphere(origin+axes@[.01902, .0013, .0363],.00068,"red",collide=False)
        b.lathe(origin,[(.017,.061),(.017,.0645),(.0188,.065),
                        (.0191,.066),(.0191,.068),(.013,.068),(.013,.061)],
                "ocular_trim",rot=rot,n=80)
        b.lathe(origin,[(.0133,.0668),(.0133,.0687),(.0126,.0687),
                        (.0122,.0679),(.0126,.0674)],"dark_nickel",
                rot=rot,n=64)
        b.lathe(origin,[(.0192,.0676),(.0196,.0682),(.0196,.0691),
                        (.0185,.06945),(.0185,.0705),(.0199,.071),
                        (.020,.0751),(.0192,.076),(.0162,.076),(.0153,.0751),
                        (.0145,.0718),(.0136,.0694),(.0136,.0676)],
                "ocular_trim",rot=rot,n=96)
        b.lathe(origin,[(.0186,.06952),(.0186,.06982),(.0179,.06982),(.0179,.06952)],
                "dark_nickel",rot=rot,n=80)
    # Pivot cover carries a small index on the interpupillary bridge.
    b.cyl((0,-.141,.411),.018,.0029,"anodized",.00048,rot=(axis_angle,0,0),
          n=72,collide=False)
    b.text("∞ / 1×",(0,-.1427,.4118),.00196,"paper",(axis_angle,0,0),font="bold")
    # Epoxy warning plate on the lamp, with fasteners and a strain relief.
    b.box((.0376,.184,.359),(.00022,.035,.020),"cream",.00009,collide=False)
    b.text("6 V    30 W", (.0378,.184,.363), .0028,"ink_blue",RIGHT,font="bold")
    b.text("HALOGEN",(.0378,.184,.3565),.0021,"black",RIGHT)
    for y in (.158,.208):
        for z in (.336,.403):
            screw(b,(.0376,y,z),.0015,RIGHT)
    b.cyl((0,.218,.338),.0057,.012,"rubber",.0011,rot=BACK,collide=False)
    b.cyl((.175,.176,.039),.0061,.012,"rubber",.0011,rot=BACK,collide=False)
    b.box((.229,.179,.038),(.015,.018,.018),"black",.001,collide=False)
    plugged_lead(r, "lamp_cord", [(0,.224,.338),(.002,.265,.318),(.007,.276,.243),
                 (.026,.253,.097),(.066,.237,.028),(.117,.237,.009),
                 (.155,.228,.021),(.175,.182,.039)],
                 radius=.0031, step=.041, start="@base", end="@base",
                 end_axis=(0,1,0), stiffness=1.3)
    b.box((.187,.0198,.0437),(.044,.00064,.0209),"acrylic",.00026,collide=False)
    for x in (.1655,.2085):
        b.box((x,.02045,.0437),(.0012,.0016,.022),"anodized",.0003,collide=False)
    for z in (.0327,.0546):
        b.box((.187,.02045,z),(.043,.0016,.0014),"anodized",.0003,collide=False)
    for side in (-1,1):
        rot = RIGHT if side==1 else LEFT
        for y in (.047,.151):
            for z in (.013,.059):
                screw(b,(.203+side*.0536,y,z),.0016,rot)

    # A DC barrel coupler and adhesive clip on the side of the rear arm
    # keep the thin camera lead clear of the movable neutral-density rod.
    b.box((.056,.100,.311),(.002,.017,.016),"clear_tape",.0006,collide=False)
    b.box((.062,.100,.311),(.012,.014,.024),"black",.0021)
    b.cyl((.062,.101,.311),.004,.042,"rubber",.0007,collide=False)
    b.box((.068,.1,.311),(.002,.015,.003),"plastic",.0006,collide=False)


def stage_finish(mat, zeiss):
    """Broken lacquer and faint direction-dependent handling scuffs.

    Coordinates are local to the moving deck. Long, narrow thresholded
    noise streaks die out in broad irregular patches beneath handled areas.
    """
    nodes, link = mat.node_tree.nodes, mat.node_tree.links.new
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = .32
    link(bsdf.outputs[0],out.inputs[0])
    coord = nodes.new("ShaderNodeTexCoord").outputs["Object"]
    grain = nodes.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value = 51
    grain.inputs["Detail"].default_value = 4
    link(coord,grain.inputs["Vector"])
    # Map physical millimetres, rather than the size of the mesh.
    stretch = nodes.new("ShaderNodeVectorMath")
    stretch.operation = "MULTIPLY"
    stretch.inputs[1].default_value = (234,1730,920)
    link(coord,stretch.inputs[0])
    marks = nodes.new("ShaderNodeTexNoise")
    marks.inputs["Scale"].default_value = 1.
    marks.inputs["Detail"].default_value = 4.
    marks.inputs["Distortion"].default_value = .87
    link(stretch.outputs[0],marks.inputs["Vector"])
    mix = nodes.new("ShaderNodeMath")
    mix.operation = "MULTIPLY"
    link(grain.outputs["Fac"],mix.inputs[0])
    link(marks.outputs["Fac"],mix.inputs[1])
    tint = nodes.new("ShaderNodeValToRGB")
    elements = tint.color_ramp.elements
    elements[0].position = .24
    elements[0].color = (.006,.006,.0065,1)
    elements[1].position = .478
    peak = .102 if zeiss else .082
    elements[1].color = (peak*.93,peak*.95,peak,1)
    elements.new(.342 if zeiss else .366).color = (.023,.023,.024,1)
    link(mix.outputs[0],tint.inputs[0])
    link(tint.outputs["Color"],bsdf.inputs["Base Color"])
    rough = nodes.new("ShaderNodeMapRange")
    rough.inputs["From Min"].default_value = .28
    rough.inputs["From Max"].default_value = .77
    rough.inputs["To Min"].default_value = .16 if zeiss else .24
    rough.inputs["To Max"].default_value = .57
    link(grain.outputs[0],rough.inputs["Value"])
    link(rough.outputs[0],bsdf.inputs["Roughness"])
    bump = nodes.new("ShaderNodeBump")
    bump.invert = True
    bump.inputs["Distance"].default_value = .000024
    bump.inputs["Strength"].default_value = .6
    link(tint.outputs[0],bump.inputs["Height"])
    link(bump.outputs[0],bsdf.inputs["Normal"])


def customize(r, state, originals, materials):
    from .microscopy_finish import (
        NIKON_PORTS, barrel_stamp, bubble_wrap, camera_status, coating_wear, lens_print, objective_lights,
        tape_glints, tape_winding, turned_chrome,
    )
    stage = materials["microscope_stage"]
    zeiss = r.name=="zeiss"
    if zeiss:
        camera_status(materials["decal_camera_status"])
    else:
        water = materials["wash_fluid"].node_tree.nodes["Principled BSDF"]
        water.inputs["IOR"].default_value = 1.333
    ink = materials["sample_ink"].node_tree.nodes["Principled BSDF"]
    ink.inputs["Specular IOR Level"].default_value = .086
    stage_finish(stage,zeiss)
    turned_chrome(materials["objective"])
    bubble_wrap(materials["bubble_wrap"])
    tape_glints(materials["clear_tape"])
    tape_winding(materials["rolled_tape"])
    tape_glints(materials["camera_tape"],1.68,.17)
    tape_glints(materials["zip_poly"],1.407,.046)
    coating_wear(materials["old_enamel"],originals["base" if zeiss else "stand"],zeiss)
    objective_lights(r,originals)
    lens = materials["ocular_coating"].node_tree.nodes["Principled BSDF"]
    lens.inputs["IOR"].default_value = 1.716
    lens.inputs["Thin Film Thickness"].default_value = 99
    lens.inputs["Thin Film IOR"].default_value = 1.48
    for name, ob in originals.items():
        if name.startswith(("Stage scale","Y stage scale number",
                            "Axioskop model name","Zeiss front logo","Made in Germany",
                            "Binocular Nikon","Supply maker","Cassette identification",
                            "Filter position legend","Panel SHUTTER","Panel FILTER BLOCKS",
                            "AC voltage reading","Supply rating")) and ob.type == "FONT":
            ob.scale *= 1.57
        if zeiss and name.startswith("Scale index") and ob.location.z>.383:
            ob.hide_render = True
            ob.hide_viewport = True
        if ob.type != "MESH":
            continue
        if name.startswith(("Black 212.5", "Mechanical stage with longitudinal opening")):
            ob.active_material = stage
        elif name.startswith(("Recessed eyepiece meniscus","Secondary internal eyepiece lens",
                              "Recessed curved eyepiece glass")):
            ob.active_material = materials["ocular_coating"]
        elif name.startswith(("Eyepiece seat","Eyepiece adjustable barrel","Eyepiece tube",
                              "Ocular mounting socket")):
            ob.active_material = materials["ocular_tube"]
            if name.startswith("Eyepiece tube"):
                rows = [(.031,.00331,"Pl 10×/20","DejaVuSans-Bold.ttf")]
                barrel_stamp(ob,rows,materials["paper"],.618,.019)
        elif "CFI objective body" in name:
            ob.active_material = materials["objective"]
            mag = NIKON_PORTS[int(name.split()[1])]
            lens_print(ob,"Nikon",mag,materials["engraving"])
        elif name.startswith("Zeiss machined objective"):
            ob.active_material = materials["objective"]
            mag = int(name.split()[-1])
            lens_print(ob,"Zeiss",mag,materials["engraving"])
        elif name.startswith(("Lower cast plinth","Rear stabilizer foot","Upper illuminator cover",
                              "Elongated ivory binocular prism","Trinocular roof cap",
                              "Spine and bridge casting","Trinocular curved side cheeks",
                              "Inclined objective-carrier casting","Separate epi beam-tube",
                              "Axioskop observation-head","Lamp supply rounded sheet",
                              "Supply front bezel","Axioskop sloping C stand","Axioskop cast foot")):
            ob.active_material = materials["old_enamel"]
