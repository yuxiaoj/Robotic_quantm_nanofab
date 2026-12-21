"""Small equipment and supplies on the E1000 and Axioskop benches.

All bench coordinates denote the support surface. Lids, labels and packed
contents share the rigid motion of their container.
"""
from math import cos, pi, sin, tau
from random import Random

import numpy as np

from .decals import decal
from .fabrication_pen import handwrite
from .fabrication_props import AXIS_X, petri, ring
from .microscopy_details import BACK, FRONT, LEFT, RIGHT, foil_patch, screw
from .optical_trim import rounded, sticker
from .scene import rotation


def cutting_surface(r,top):
    """Flush steel bench inlay in front of the TV in photograph 218."""
    b = r.body("cutting_surface",(.525,.198,top),-.012)
    rounded(b,(0,0,-.00029),(.468,.279,.00072),.007,"bench_pad",bevel=.00013)
    rng = Random(218)
    vertices,faces = [],[]
    for i in range(79):
        x = rng.uniform(-.114,.167)
        y = rng.uniform(-.118,.043)
        angle = rng.uniform(-.191,.716)
        length = rng.uniform(.004,.060)
        width = rng.uniform(.000018,.000108)
        k = len(vertices)
        points = [[0.,0.,0.],[.42*length,-width,0.],[length,0.,0.],[.6*length,width,0.]]
        vertices.extend(points @ rotation(angle).T + [x,y,.000075])
        faces.append((k,k+1,k+2,k+3))
    b.mesh(vertices,faces,"aluminum")
    # Rigid ends trimmed from solid-core leads. Keep the tiny sample of
    # exposed conductor and sleeve together when a tool pushes a clipping.
    for i,(x,y,angle,length) in enumerate(((.589,.174,.093,.047),
                                           (.617,.158,.887,.031))):
        wire = r.body(f"offcut_{i}", (x,y,top), angle, mass=.00016)
        radius = .00066
        a = (-length/2, .0047,radius)
        center = (-.006,0,radius)
        end = (length/2,0,radius)
        wire.rod(a,center,radius,"fb_oxblood")
        wire.rod(center,end,radius,"red")
        wire.rod(end,(end[0]+.0031,0,radius),.00034,"copper",False)
        wire.sphere(center,radius,"red",collide=False)


def marker(r, name, pos, yaw):
    """Silver fine-point pen or the dual-ended lime marker in photo 218."""
    dual = name == "highlighter"
    body = r.body(name,pos,rot=yaw,mass=.014)
    cap = "marker_green" if dual else "black"
    z = .00644
    body.cyl((-.020,0,z),.0058,.091,None,rot=AXIS_X)
    body.cyl((-.064,0,z),.0064,.005,None,rot=AXIS_X)
    body.cyl((.045,0,z),.0064,.046,None,rot=AXIS_X)
    body.box((.042,-.005,.0012),(.037,.0032,.0024),None)
    shell = "black" if dual else "marker_shell"
    body.lathe((0,0,z),[(0,-.0658),(.00536,-.0642),(.0058,-.061),
               (.0058,.0193),(.00561,.021),(.00562,.024),(0,.024)],shell,AXIS_X,n=60)
    tip = -.045 if dual else -.061
    body.lathe((0,0,z),[(0,-.0664),(.00458,-.0664),(.00533,-.0661),
               (.00617,-.0654),(.00638,-.0649),(.00638,tip-.0011),
               (.0061,tip),(.00549,tip),(.00477,-.0658),(0,-.0658)],
               cap if dual else shell,AXIS_X,n=60)
    body.lathe((0,0,z),[
        (.00568,.0216),(.0061,.0216),(.00635,.0221),(.00644,.024),
        (.00635,.0255),(.00632,.042),(.0063,.057),(.00603,.062),
        (.00566,.0644),(.00482,.0661),(.00327,.0673),(.0021,.06776),
        (0,.0679),(0,.043),(.00528,.041)],cap,AXIS_X,n=60)
    # Spring clip bends down to the desk and props the barrel against rolling.
    path = [(.023,-.005,.00153),(.026,-.005,.00094),(.043,-.0054,.00079),
            (.054,-.0055,.00079),(.058,-.0052,.00116),(.060,-.0046,.00248)]
    for a,c in zip(path,path[1:]):
        body.rod(a,c,.00073,cap,collide=False,n=20)
    if dual:
        for x in (-.0442,.0189):
            ring(body,(x,0,z),.00597,.00561,.0011,"pearl",AXIS_X)
        body.text("STAEDTLER",(-.026,0,z+.00584),.00217,"paper",font="bold")
        body.text("Lumocolor   S",(.0042,0,z+.00584),.00193,"paper")
    else:
        decal(r,body,"marker_ink",lambda u,v: (-.021+.047*u,.00584*sin(2.18*v),
              z+.00584*cos(2.18*v)), rows=34, rough=.43)
        body.text("●",(.0071,0,z+.00584),.0024,"black")


def wash_bottle(r, pos, *, name="wash_bottle", yaw=.19, angle=2.19, reservoir=None):
    """The natural polyethylene bottle and bent yellow spout in photo 218."""
    b = r.body(name, pos, yaw, mass=.205)
    b.cyl((0,0,.066), .0305,.132,None)
    wall = [
        (0,.0017),(.023,.0017),(.025,.0001),(.027,.0001),(.0292,.00082),
        (.0304,.0027),(.031,.006),(.0309,.012),(.0303,.018),(.0305,.089),
        (.031,.105),(.0309,.1111),(.0304,.114),(.0295,.116),(.026,.119),
        (.0227,.121),(.0205,.122),(.0209,.1243),(.0199,.1288),
        (.0192,.1288),(.0195,.122),(.0257,.118),(.0288,.1155),(.0301,.110),
        (.0297,.088),(.0295,.018),(.0301,.007),(.0295,.004),
        (.0258,.0021),(.023,.00265),(0,.00265)]
    # A recessed foot, mold seam, thread and partially filled reservoir.
    if reservoir is None:
        b.lathe((0,0,0),wall,"wash_poly",n=96)
        b.lathe((0,0,0),[(0,.00275),(.023,.00275),(.0258,.0022),(.0294,.0042),
                         (.03001,.007),(.02942,.018),(.02949,.0495),
                         (.02923,.04903),(.02858,.04881),(.026,.04878),(0,.04878)],
                "wash_fluid",n=80)
    else:
        reservoir(r,b,wall)
    for side in (-1,1):
        x,y = side*cos(.62), side*sin(.62)
        for (ra,za),(rb,zb) in zip(wall[4:15],wall[5:16]):
            b.rod((ra*x,ra*y,za),(rb*x,rb*y,zb),.000083,"wash_poly",False,8)
    for i in range(2):
        ring(b,(0,0,.122+i*.0015),.02145,.02057,.00071,"pearl",segments=64)
    b.rod((.008,-.005,.0036),(0,0,.131),.00196,"wash_poly",False)
    b.lathe((0,0,0),[
        (.018,.1238),(.0238,.1238),(.02455,.1243),(.02455,.1252),
        (.0242,.1252),(.02415,.135),(.02378,.138),(.02335,.1393),
        (.0224,.13994),(.015,.1401),(.0057,.13982),(.0044,.1400),
        (.00303,.141),(.0026,.144),(.0024,.144),(.0024,.134),(.0195,.134)],
        "wash_cap",n=96)
    for i in range(80):
        a = tau*i/80
        b.cyl((.02413*cos(a),.02413*sin(a),.13071),.00036,.0108,"wash_cap",
              .00027,n=8,collide=False)
    # One smoothly bent, continuously tapered tube, including its open bore.
    points = [(0.,.137),(0.,.174)]
    for a in np.linspace(0,angle,29)[1:]:
        points.append((.017*(cos(a)-1), .174+.017*sin(a)))
    radii = [.00258]*len(points)
    end_x,end_z = points[-1]
    for distance,radius in ((.014,.00243),(.024,.00239),(.036,.00213),
                            (.044,.00149),(.0485,.00093)):
        points.append((end_x-distance*sin(angle),end_z+distance*cos(angle)))
        radii.append(radius)
    lengths = np.cumsum(np.r_[0., np.linalg.norm(np.diff(points, axis=0), axis=1)])
    tangents = np.gradient(points,lengths,axis=0)
    tangents /= np.linalg.norm(tangents,axis=1,keepdims=True)
    verts,faces = [],[]
    n = 24
    for reverse in (False,True):
        order = range(len(points)-1,-1,-1) if reverse else range(len(points))
        for j in order:
            dx,dz = tangents[j]
            x,z = points[j]
            radius = radii[j] * (.64 if reverse else 1.)
            for k in range(n):
                a = tau*k/n
                verts.append((x+radius*dz*cos(a),radius*sin(a),z-radius*dx*cos(a)))
    for i in range(0,len(verts),n):
        for j in range(n):
            a,c = i+j,i+(j+1)%n
            faces.append((a,c,(c+n)%len(verts),(a+n)%len(verts)))
    b.mesh(verts,faces,"wash_cap",True)
    b.rod((0,0,.14),(-.0044,0,.1854),.004,None)
    x,z = points[-1]
    b.rod((-.0123,0,.1903),(-.066,0,.1585) if angle==2.19 else (x,0,z),.003,None)


def packed_glove(b):
    """A folded glove just inside the punch-out, as in photo 218."""
    b.box((0, 0, .017), (.189, .089, .017), "nitrile", .0061, collide=False)

    def shell(x, y, z, cap=False):
        """Connect adjacent rings, authored in millimetres."""
        rings = np.stack(np.broadcast_arrays(x, y, z), axis=-1)
        steps, sides, _ = rings.shape
        faces = []
        for i in range(steps-1):
            for j in range(sides):
                p = sides*i+j
                q = sides*i+(j+1)%sides
                faces.append((p, p+sides, q+sides, q))
        if cap:
            faces.append(tuple(reversed(range((steps-1)*sides, steps*sides))))
        b.mesh(.001*rings.reshape(-1, 3), faces, "nitrile", True)
        return rings[-1]

    # Each finger is flattened to a ribbon. The two walls share the same
    # crease field so a pinch on one side shows through the other.
    t = np.linspace(0, 1, 48)[:, None]
    angle = np.arange(40) * (tau/40)
    across = np.cos(angle)
    taper = (1-.09*t)*np.sqrt(1-.999*np.maximum(0, 5*t-4)**2)
    profiles = [(-25, -54, 63, 10.4, 52, -.39),
                (-8, -24, 53, 13., 44, .16),
                (13, 2, 62, 15., 50, .04)]
    for index, (root, tip, length, width, height, tilt) in enumerate(profiles):
        phase = 1.68*index
        u = taper*across
        x = root*(1-t)+tip*t + 2.2*np.sin(9*t+phase) + width*u
        y = -42 + length*t + 2*u
        z = 29 + (height-29)*np.sin(2*t) + tilt*width*u
        ripple = 2*np.sin(3.1*u+phase+3*t) - 1.38*np.cos(7*u+3.6*t+phase)
        z += ripple*taper + 3.2*(1-1.6*u*u)*t**4
        crease = 4.8*(t-.64) + .35*u + .04*phase
        z += 3.6*np.exp(-92*crease**2) - 1.8*np.exp(-28*(crease+.18)**2)
        z += .69*np.sin(34*t-7*u+phase)*np.exp(-12*(t-.71)**2)
        z += taper*(1.+.22*np.cos(15*t))*np.sin(angle)
        shell(x, y, z, cap=True)

    # The folded-back wrist sags under the rim. Its open lip has a tiny
    # round bead, formed by rolling the rubber before stripping the mold.
    t = np.linspace(0, 1, 31)[:, None]
    angle = np.arange(72) * (tau/72)
    u = np.cos(angle)
    x = 54 - 12*t + (32-7*t)*u
    y = 42 - 38*t - 9*u + 3*np.sin(4*u-4*t)
    crease = u + .12 + .66*t
    z = 28 + 21.4*t + 3*np.sin(4.1*u+2*t)
    z += 5.9*np.exp(-62*crease**2) - 4*np.exp(-39*(crease-.21)**2)
    z += 1.3*np.sin(16*u+9*t)*np.sin(3*t-2*u)
    z -= np.sin(angle)*(2.2 + 1.5*t*np.cos(6*u-t))
    lip = shell(x, y, z)
    tangent = np.roll(lip, -1, axis=0)-np.roll(lip, 1, axis=0)
    tangent /= np.linalg.norm(tangent, axis=1, keepdims=True)
    radial = np.cross([0., 1., 0.], tangent)
    radial /= np.linalg.norm(radial, axis=1, keepdims=True)
    normal = np.cross(tangent, radial)
    rings = [lip + .39*(radial*cos(a)+normal*sin(a))
             for a in np.linspace(0, tau, 9)]
    shell(*np.asarray(rings).transpose(2, 0, 1))


def glove_lid(b, w, d, h):
    """A compressed fold surrounds the printed top and torn oval opening."""
    vertices, white, mint, fibre = [], [], [], []
    rng = Random(921)
    size = 11  # vertices from the punch-out to the fold
    n = 216
    for i in range(n):
        a = tau*i/n
        x, y = cos(a), sin(a)
        edge = np.array([x*w, y*d])/(2*max(abs(x), abs(y)))
        # Deflection decays before it reaches the printing on the panel.
        tear = rng.random()**2*(.0014 if i%4==0 else .00038)
        u, v = .066*x, .029*y
        lip = -.00136 + .0018*sin(3*a) + .00067*sin(7*a+.68)
        lip += .001*sin(16*a)*abs(x)**7
        vertices.extend([(u-x*tear, v-y*tear, h+lip-.00066),
                         (u-x*tear, v-y*tear, h+lip),
                         (u+.004*x, v+.0012*y, h+.64*lip),
                         (u+.012*x, v+.003*y, h+.14*lip),
                         (u+.024*x, v+.005*y, h)])
        # Tuck the scored strip into the side of the end flap. The long
        # sides turn over a soft edge with dents from handling.
        dent = .00022*(1+cos(5*a-.44)*sin(13*a))
        dent += .00055*np.exp(-((a-5.46)/.18)**2)
        for inset, drop in ((.0028, 0), (.0017, .00022+dent*.45),
                            (.00094, .00010+dent), (.00024, .00061+dent),
                            (0, .00129+dent), (0, .00223)):
            ex, ey = edge * (1-np.array([2*inset/w, 2*inset/d]))
            vertices.append((ex, ey, h-drop))
        j, k = size*i, size*((i+1)%n)
        fibre.append((j, j+1, k+1, k))
        top = mint if x>.035 and y>-.36 else white
        for row in range(1, size-1):
            p, q = j+row, k+row
            patch = top if row<5 else white
            patch.append((p, p+1, q+1, q))
    b.mesh(vertices, white, "paper", True)
    b.mesh(vertices, mint, "mint", True)
    b.mesh(vertices, fibre, "carton_fiber")
    peel, flakes = [], []
    for i in (7, 9, 11, 72, 185, 194):
        # Torn flecks of the printed skin lift a fraction of a millimetre.
        p, q = np.array(vertices[size*i+1]), np.array(vertices[size*(i+1)+1])
        tip = .6*p+.4*q
        tip[:2] *= .97
        tip[2] += .00051
        flakes.append((len(peel), len(peel)+1, len(peel)+2))
        peel.extend([p, q, tip])
    b.mesh(peel, flakes, "stock")

    # Scuff through the coated white edge beside the compressed right flap.
    chips, marks = [], []
    for i in (184, 187, 188, 189, 196, 197, 207):
        p = np.array(vertices[size*i+7])
        q = np.array(vertices[size*(i+1)+7])
        rim = np.array(vertices[size*i+8]) - p
        start = p + (0, 0, .000052)
        marks.append(tuple(range(len(chips), len(chips)+4)))
        end = start + (q-p)*rng.uniform(.48,.98)
        chips.extend([start, start+rim*rng.uniform(.17,.68), end+.08*rim, end])
    b.mesh(chips, marks, "stock")


def glove_box(r, pos, yaw):
    b = r.body("gloves", pos, yaw, mass=.244)
    w,d,h = .211,.117,.061
    b.box((0,0,h*.5),(w,d,h),None)
    paper = "stock"
    b.box((0,0,.0008),(w,d,.0016),paper,.0004,collide=False)
    for side in (-1,1):
        b.box((0,side*(d/2-.0005),(h-.002)/2),(w,.001,h-.002),
              "paper",.0004,collide=False)
        # Printed flaps turn around the ends of the carton.
        b.box((side*(w/2-.0005),0,(h-.002)/2),(.001,d-.002,h-.0026),
              paper,.00038,collide=False)
        b.box((side*w/2,0,h*.35),(.00054,d-.0016,h*.673),
              "paper",.00018,collide=False)
        direction = RIGHT if side>0 else LEFT
        for z,line,sz in ((.032,"LOT   1256-A",.003),(.025,"MFG   2023-08",.00245),
                          (.019,"EXP   2028-08",.00245)):
            b.text(line,(side*(w/2+.00031),-side*.021,z),sz,"ink_blue",direction,font="mono")
        b.box((0,side*(d/2-.00113),.0308), (w-.0022,.00024,.057),
              "carton_fiber",.00008,collide=False)
    glove_lid(b,w,d,h)
    packed_glove(b)
    top = h+.00014
    for i,t in enumerate(("VWR® PF Finger-Textured","Nitrile Examination Gloves")):
        b.text(t,(.098,-.049+.0092*i,top),.00691,"ink_blue",pi,align="LEFT")
    b.cyl((-.083,.036,top),.0135,.0001,"ink_blue",collide=False)
    b.text("L",(-.083,.0365,top+.00008),.010,"paper",pi)

    def logo(at, facing):
        # The word and wave sit flush with the print on either face.
        axes = rotation(facing)
        b.text("avantor", at+axes[:,0]*.0048, .0056, "ink_blue", facing, font="bold")
        points = []
        for u in np.linspace(0., 1., 25):
            lift = .00147*sin(tau*u)
            p = at + axes @ [-.0173+u*.0082,lift,0]
            points.extend([p, p + .00126*axes[:,0]])
        faces = []
        for i in range(24):
            quad = (2*i, 2*i+1, 2*i+3, 2*i+2)
            faces.append(quad[::-1] if 6 <= i < 18 else quad)
        b.mesh(points, faces, "ink_blue")

    logo((-.081,-.049,top),pi)
    for i,t in enumerate(("Non-sterile / Powder free   •   Non stériles, non poudrés",
                          "Ambidextrous / Single use only   •   À usage unique",
                          "100 gloves / gants   |   Blue / Bleu   |   Large / Grand")):
        b.text(t,(.097,.036+.0059*i,top),.00307,"ink_blue",pi,align="LEFT")
    for index, side in enumerate((-1,1)):
        y, direction = side*.05857, (FRONT, BACK)[index]
        b.cyl((side*.087,y,.022),.0109,.00012,"ink_blue",rot=direction,collide=False)
        face = y+side*.000085
        b.text("L",(side*.087,face,.022),.0072,"paper",direction,font="bold")
        b.text("delivered by VWR®",(side*-.084,face,.0472),.00239,"ink_blue",direction)
        logo((side*-.080,face,.052),direction)
        for i,t in enumerate(("VWR® PF Finger-Textured","Nitrile Examination Gloves")):
            b.text(t,(side*.098,face,.051-.0076*i),.0051,"ink_blue",direction,align="LEFT")
        for i,t in enumerate(("Contains 100 gloves / Contient 100 gants   |   Non-sterile / Non stériles",
                              "Store in a cool, dry place. Protect from direct sunlight and strong light.",
                              "À conserver au frais et au sec, à l’abri des rayons directs du soleil.")):
            b.text(t,(0,face,.0127-.0031*i),.00246,"ink_blue",direction)
        b.text("CAT   89105-978",(side*-.077,face,.008),.0023,"ink_blue",direction,font="mono")


def cutter_grip(b, side):
    """A dipped vinyl sleeve: flared lip, oval palm swell and closing bead."""
    # Longitudinal position, centre, half-width and thickness in millimetres.
    profile = [
        (-64,16.8,.7,.6),(-63.6,17.,2.7,2.2),(-62.5,17.3,4.4,3.6),
        (-60.7,17.7,5.7,4.7),(-58.1,18.2,6.5,5.5),(-54,18.85,6.9,5.79),
        (-48,19.5,6.92,5.91),(-42,19.85,6.8,5.98),(-36,19.93,6.59,6.),
        (-29,19.64,6.27,5.86),(-23,19,6.03,5.74),(-16,17.9,5.77,5.55),
        (-10,16.53,5.61,5.47),(-3,14.69,5.57,5.54),(3,12.83,5.52,5.39),
        (7,11.4,5.34,5.22),(8,11.04,5.31,5.22),(8.56,10.8,5.13,5.02),
        (8.78,10.72,4.82,4.72)]
    n = 28
    verts,faces = [],[]
    slopes = np.gradient([p[1] for p in profile],[p[0] for p in profile])
    for i,(y,x,width,lift) in enumerate(profile):
        for j in range(n):
            theta = j*tau/n
            # Slight asymmetry, as on cooled dip-moulded grips.
            depth = cos(theta) * (width + .073*cos(i*.56+theta))
            verts.append((1e-3*side*(x+depth),1e-3*(y-slopes[i]*depth),
                          .006+1e-3*lift*sin(theta)))
            if i:
                u,v = n*i+j,n*i+(j+1)%n
                faces.append((u-n,u,v,v-n))
    faces.extend([tuple(range(n)),tuple(reversed(range(len(verts)-n,len(verts))))])
    b.mesh(verts,faces if side==1 else [f[::-1] for f in faces],"vinyl_blue",True)
    b.rod((side*.01073,.00866,.006),(side*.00918,.01228,.006),.00493,"rack_red",False,32)
    for i in range(2):
        b.rod((side*(.01071-i*.00137),.00867+i*.0032,.006),
              (side*(.01056-i*.00137),.00908+i*.0032,.006),.00517,"red",False,32)


def cutters(r, pos, yaw):
    """Flush cutters with lapped cheeks, side-ground edges and a leaf spring."""
    b = r.body("flush_cutters",pos,yaw,mass=.032)
    wing = r.body("cutter_arm",parent=b.name,mass=.028,
                  joint=dict(type="hinge",pos=(0,.026,.006),axis=(0,0,1),
                             range=(-.080,.11),stiffness=.68,damping=.003,
                             frictionloss=.0005,solreflimit=(.002,1.)))
    # The long handles close by 7 mm as the 28 mm jaws meet.
    for side,half in ((-1,b),(1,wing)):
        arm = [(0,.027,.006),(.011*side,.011,.006),(.018*side,-.015,.006),
               (.0183*side,-.058,.006)]
        for p,q,radius in zip(arm,arm[1:],(.0037,.006,.0059)):
            half.rod(p,q,radius,None)
        cutter_grip(half,side)
        # Stamped plate steps up to straddle the pivot, then down to form
        # the flush-cutting beak. Each plate continues to the opposite grip.
        z = .00612 if side<0 else .00291
        stations = [(-.007,.01575,.00271,z,z+.003),
                    (.0142,.0078,.0032,z,z+.003),
                    (.020,.0021,.0062,z,z+.003),
                    (.024,0.,.0092,z,z+.003),
                    (.028,0.,.0094,z,z+.003),
                    (.0301,-.0012,.0077,z,z+.003),
                    (.0341,-.0048,.0043,.00323,.0095),
                    (.0381,-.00431,.00377,.00279,.00934),
                    (.043,-.00342,.00273,.00226,.00678),
                    (.0525,-.00219,.0011,.00131,.00291),
                    (.054,-.00219,.00038,.00116,.00187)]
        verts,faces,ground = [],[],[]
        for j,(y,center,width,base,top) in enumerate(stations):
            a,c = center-width,center+width
            edge = min(.00034,width*.21)
            chamfer = width*.71 if j>=7 else edge
            corner_z = base+.00022 if j>=7 else top-edge
            pairs = [(a,base+edge),(a,top-edge),(a+edge,top),(c-chamfer,top),
                     (c,corner_z),(c,base),(a+edge,base)]
            verts.extend((side*x,y,z) for x,z in pairs)
            if j:
                for i in range(7):
                    u,v = j*7+i,j*7+(i+1)%7
                    batch = ground if j>6 and i in (3,4) else faces
                    batch.append((u-7,v-7,v,u))
        faces.extend([tuple(reversed(range(7))),tuple(range(len(verts)-7,len(verts)))])
        if side<0:
            faces = [f[::-1] for f in faces]
            ground = [f[::-1] for f in ground]
        half.mesh(verts,faces,"dark_nickel")
        half.mesh(verts,ground,"grinding")
        # A collision face slopes away from the joint by half the opening
        # angle. The two blades can pinch a strand as the handles close.
        half.box((-side*.00325,.040,.00472),(.00536,.012,.00465),
                 None,rot=side*.040)
        half.box((-side*.00226,.0496,.00268),(.00261,.0085,.00225),
                 None,rot=side*.040)
        # The restoring leaves slip alongside one another under load.
        path = [(side*x,y,.006+side*.00045) for x,y in
                ((.0062,.012),(.00492,.006),(.00334,.002),(.00047,-.00177))]
        for p,q in zip(path,path[1:]):
            half.rod(p,q,.00044,"nickel",False,12)
    b.cyl((0,.026,.005),.0106,.010,None)
    b.lathe((0,.026,0),[(0,.00065),(.0033,.00068),(.00424,.0013),
            (.00448,.0025),(.003,.003),(.003,.0091),(.0049,.0093),
            (.0049,.0102),(.00449,.0108),(.002,.0111),(0,.01108)],
            "grinding",n=44)
    b.text("170",(-.0068,.0254,.00915),.00132,"nickel",pi/2)
    b.text("Cu 1.0",(.0071,.0248,.00915),.00104,"nickel",pi/2)


def remote(r, pos):
    b = r.body("remote",pos,-.37,mass=.039)
    b.box((0,0,.0061),(.033,.091,.0122),"plastic",.006)
    b.box((0,0,.0086),(.0337,.091,.0078),"black",.0034,collide=False)
    b.cyl((-.0085,.033,.013),.0036,.002,"blue",.0008,collide=False)
    b.text("⏻",(-.0085,.033,.0141),.0028)
    for i,legends in enumerate((("1","2","3"),("4","5","6"),("7","8","9"),
                                 ("–","0","+"),("◀","●","▶"))):
        y = .018-.008*i
        for j,legend in enumerate(legends):
            x = .009*(j-1)
            b.box((x,y,.013),(.0071,.005,.0025),"charcoal",.0011,collide=False)
            b.text(legend,(x,y,.01431),.0024)
    b.text("INPUT",(.007,.031,.01264),.00195)
    b.text("INSIGNIA",(0,-.032,.01264),.0028,font="bold")


def slide(r,name,pos,yaw,mark=None):
    b = r.body(name,pos,yaw,mass=.0046)
    b.box((0,0,.00049),(.075,.025,.00098),"glass",.0001)
    b.box((.0287,0,.000997),(.017,.0248,.000032),"frostdrop",.00001,collide=False)
    if mark:
        handwrite(b,mark,.0046,"sample_ink",lambda u,v: (.029-v,.002+u,.001029),tilt=-.122)


def marked_dish(r,pos,yaw):
    """Click-on lid with broad black marker strokes as in image 255."""
    petri(r,"chip_dish",pos,yaw)
    b = r.bodies["chip_dish"]
    b.cyl((0,0,.01474),.0454,.0011,None)
    b.lathe((0,0,0),[(.0449,.0054),(.0452,.0054),(.0455,.0057),
                     (.0455,.0142),(.0451,.01497),(.0446,.0153),(.043,.0153),
                     (0,.0153),(0,.01426),(.04417,.01426),(.04422,.0054)],
            "petri_clear",n=84)
    b.box((-.008,.007,.00189),(.012,.013,.00074),"resist_blue",.00011,
          rot=.104,collide=False)
    for line,x,y,tilt in (("Si  10", -.005,.019,.056),("18/11",-.002,.003,-.148),
                           ("BLK",.012,-.013,-.038)):
        handwrite(b,line,.00791,"sample_ink",lambda u,v: (x+u,y+v,.015356),tilt=tilt)


def carrier(r,name,pos,yaw,notes):
    """Round blue-bottomed specimen carrier under its clear lid."""
    b = r.body(name,pos,yaw,mass=.031)
    radius = .040
    b.cyl((0,0,.007),radius,.014,None)
    b.cyl((0,0,.0021),.0376,.0042,"carrier_blue",.0006,collide=False)
    b.lathe((0,0,0),[(.0398,.002),(.040,.0024),(.040,.013),(.039,.014),
                     (.0379,.014),(0,.014),(0,.01255),(.0384,.01255),(.0384,.002)],
            "petri_clear",n=80)
    ring(b,(0,0,.00084),.0389,.0373,.0016,"acrylic",segments=72)
    for i,a in enumerate((-.24,.03,.07)):
        b.box((-.022+.019*i,-.007+i*.002,.00463),(.012,.012,.00074),
              "resist_blue" if i==0 else "anodized",.00013,rot=a,collide=False)
    for i,line in enumerate(notes):
        handwrite(b,line,.00756,"sample_ink",
                  lambda u,v: (u-.003+i*.009, .019-i*.012+v, .014052), tilt=-.179+.046*i)


def blower(r,pos):
    """Red rubber lens blower, resting on three small fins."""
    b = r.body("air_blower",pos,mass=.054)
    b.cyl((0,0,.012),.024,.024,None)
    b.sphere((0,0,.055),(.031,.031,.047),"bulb_rubber")
    ring(b,(0,0,.056),.0314,.0309,.00087,"bulb_rubber")
    for i in range(3):
        angle = tau*i/3
        b.box((.017*cos(angle),.017*sin(angle),.016),
              (.017,.008,.032),"bulb_rubber",.0021,rot=angle,collide=False)
    b.cyl((0,0,.099),.011,.011,"bulb_rubber",.001,collide=False)
    b.cyl((0,0,.1315),.004,.056,None)
    b.lathe((0,0,.101),[(.0103,0),(.0095,.004),(.004,.013),(.003,.058),
                        (.0021,.060),(.0012,.060),(.0013,.013),(.003,.001)],"pearl")
    ring(b,(0,0,.102),.0116,.0095,.005,"clear_tape")


def mini_tape(r,name,pos,yaw,amber=False):
    body = r.body(name,pos,yaw,mass=.032)
    body.cyl((0,0,.011),.026,.022,None)
    body.box((.0335,0,.011),(.029,.014,.022),None)
    # Clear polystyrene, following the hook beside the blade. The label
    # and hub show through the top at different depths.
    clear = r.name=="nikon"
    hub = "pearl" if clear else "hub_blue"
    ring(body,(0,0,.011),.0222,.0129,.016,"rolled_tape", segments=96)
    ring(body,(0,0,.011),.0130,.00968,.0169,hub,segments=64)
    ring(body,(0,0,.011),.0096,.00874,.0196,"acrylic",segments=64)
    for a in range(8):
        phi = a*tau/8
        body.box((.01122*cos(phi),.01122*sin(phi),.01983),
                 (.00312,.00057,.00074),hub,.00021,rot=phi,collide=False)
    for z in (.0009,.0210):
        body.lathe((0,0,z),[
            (.00886,-.00059),(.0252,-.00059),(.02549,-.00042),
            (.02557,.00054),(.0253,.00068),(.0248,.00059),
            (.02453,.00047),(.01022,.00047),(.00942,.00076),(.00886,.0007)],
            "acrylic",n=76)
        # The two curved cheek plates narrow at the neck of the dispenser.
        vertices,faces = [],[]
        for x,a,c in ((.0181,-.0173,.0173),(.021,-.0142,.0142),
                      (.024,-.0121,.0098),(.026,-.011,.0076),
                      (.029,-.0098,.0054),(.033,-.0087,.0041),
                      (.037,-.0078,.0042),(.041,-.0073,.0057),(.046,-.0074,.0071)):
            n = len(vertices)
            vertices.extend([(x,a,z-.00061),(x,c,z-.00061),(x,c,z+.00054),(x,a,z+.00054)])
            if n:
                for i in range(4):
                    u,v = n+i,n+(i+1)%4
                    faces.append((u-4,v-4,v,u))
        faces += [(3,2,1,0),tuple(range(n,n+4))]
        body.mesh(vertices,faces,"acrylic")
    body.box((.046,.0001,.011),(.0033,.0145,.0216),"acrylic",.0011,collide=False)
    body.box((.0467,-.0072,.011),(.004,.00043,.0206),"nickel",.00017,collide=False)
    for i in range(20):
        body.box((.0485,-.0072,.00182+.000967*i),(.0007,.00034,.0007),
                 "nickel",.00011,rot=(0,pi/4,0),collide=False)
    body.box((.0261,-.0146,.011),(.043,.000045,.015),
             "clear_tape",rot=.348,collide=False)
    # Tiny concentric differences in the winding of the tape.
    for j in range(6):
        a = .01448+.00136*j
        ring(body,(0,0,.01902),a,a-.000092,.000069,"clear_tape")
    if amber:
        ring(body,(0,0,.02027),.024,.0126,.000082,"wash_cap",segments=72)
        body.box((.033,-.001,.02027),(.022,.009,.000082),"wash_cap",rot=.032,collide=False)
        body.text("3M",(.040,-.0006,.02033),.00425,"red",font="bold")
        for side in (-1,1):
            body.box((0,side*.01813,.02034),(.0243,.00715,.000074),"black",.00003,collide=False)
            body.text("Scotch",(0,side*.01813,.0204),.00418,"paper",font="bold")
        body.text("19 mm  ×  7.6 m",(-.01842,0,.02041),.00202,"carbon",pi/2)
        body.text("CLEAR",(.0182,0,.02041),.00264,"carbon",-pi/2,font="bold")
    else:
        body.text("19",(.041,-.00063,.02161),.00242,"cable_gray")
        body.cyl((.0438,.004,.011),.001,.0219,"acrylic",.0003,collide=False)


def tweezers(r,pos,yaw,*,name="wafer_tongs"):
    """Spare antimagnetic forceps with an asset marker over the spot weld."""
    b = r.body(name,pos,yaw,mass=.023)
    b.box((-.013,0,.002),(.080,.0095,.004),None)
    b.box((.037,0,.004),(.026,.006,.0073),None)
    # Broad flat blades taper to a blunt pair of ground tips. A continuous
    # hairline chamfer and the inset finger grooves catch the bench lights.
    profile = [(-.058,.00094,.00099),(-.0576,.0022,.00099),(-.0564,.0038,.00099),
               (-.0548,.00479,.00099),(-.053,.005,.00099),(-.035,.00509,.00099),
               (-.025,.00511,.0013),(-.021,.00511,.0015)]
    for i in range(13):
        dx = i*.001292
        profile += [(dx-.011,.00523,.00204+dx*.059),
                    (dx-.0107,.00508,.00188+dx*.059),
                    (dx-.0104,.00515,.00203+dx*.059)]
    profile += [(.022,.00502,.0046),(.034,.00414,.00546),(.037,.0031,.00566),
                (.042,.00195,.00589),(.049,.00134,.00631),(.055,.00078,.00676)]
    for upper in (False,True):
        vertices,faces = [],[]
        for i,(x,w,lift) in enumerate(profile):
            t = .001 if x<.039 else .00124-.024*(x-.039)
            e = .000192
            z = lift if upper else .00001
            for y,dz in ((-w+e,0),(w-e,0),(w,e),(w,t-e),
                          (w-e,t),(-w+e,t),(-w,t-e),(-w,e)):
                vertices.append((x,y,z+dz))
            if i:
                for j in range(8):
                    p,q = 8*i+j,8*i+(j+1)%8
                    faces.append((p-8,q-8,q,p))
        faces.extend([tuple(range(7,-1,-1)),tuple(range(len(vertices)-8,len(vertices)))])
        b.mesh(vertices,faces,"nickel")
    sticker(b,(-.0429,0,.00212),.019,.0086,"paper",-.084)
    handwrite(b,"SP 3",.0041,"sample_ink",lambda u,v: (u-.0429,v,.002192), tilt=-.119)
    b.text("DUMONT  3",(.015,0,.00496),.00152,"anodized",rot=(0,-.098,0))


def zip_packet(r,name,pos,yaw,legend,*,pressed=False):
    """Clear zip pouch, slack around a few off-centre slips."""
    b = r.body(name,pos,yaw,mass=.011)
    b.box((0,-.004,.002),(.090,.112,.004),None)
    rng = Random(name)
    for i in range(5):
        b.box((rng.uniform(-.007,.007),-.023+.005*i,.00096+i*.00043),(.048,.011,.0004),
              "glass" if i%2 else "silver",.00006,rot=.246*i-.357,collide=False)
    # Lay flat against the top of the stack. Along the margins,
    # diagonal pleats extend into wavy heat-welded seams.
    def point(u,v,upper=True):
        x = (u-.5)*.095
        y = (v-.5)*.125
        curl = abs(2*u-1)**5
        edge = abs(2*v-1)**5
        border = max(curl,edge)
        fold = abs(sin(34*v+12*u+.83*sin(21*u)))
        fold += .6*abs(sin(19*u-17*v-1.2*cos(9*v)))
        if pressed:
            # Pouches trapped under other supplies fit inside their
            # four-millimetre contact envelope, including the raised zip.
            z = .00008 + .00057*border*fold
        else:
            z = .00016 + .0024*border*fold
        if upper:
            arch = min(1., 2.*max(0.,sin(pi*u)*sin(pi*v))**.41)
            edge_distance = max(abs(x)/.038,abs(y)/.051)
            texture = min(1.,max(0.,(edge_distance-.47)*4.))
            if pressed:
                z += arch*(.00312+.00018*texture*sin(24*v-18*u)**2)
                z = min(z, .00336 if v>.91 else .00379)
            else:
                z += arch*(.00383+texture*(.00046*fold**3+.00084*sin(24*v-18*u)**4))
        if pressed:
            x *= .898
            y = .856*y-.004
        return (x+curl*.0013*sin(v*15),y+edge*.001*sin(u*32),z)
    for upper in (True,False):
        verts,faces = [],[]
        cols,rows = 46,58
        for j in range(rows+1):
            for i in range(cols+1):
                verts.append(point(i/cols,j/rows,upper))
                if i and j:
                    k = len(verts)-1
                    f = (k-cols-2, k-cols-1, k, k-1)
                    faces.append(f if upper else f[::-1])
        b.mesh(verts,faces,"zip_poly",smooth=True)
    for side in (-1,1):
        pts = [point(i/44, .945+.011*side) for i in range(45)]
        for p,q in zip(pts,pts[1:]):
            b.rod(p,q,.00052,"petri_clear",False,n=12)
    axes = rotation(.213)
    def under_marker(a,c):
        x,y = (axes@[a,c,0])[:2]
        u,v = (x-.003)/.095+.5,(y+.013)/.125+.5
        x,y,z = point(u,v)
        return x,y,z+.00012
    handwrite(b,legend,.006,"sample_ink",under_marker,tilt=.052)


def cover_glass(r,pos,yaw):
    """Open cover-slip box and amber gel carrier in front of the Nikon TV."""
    b = r.body("covers_box",pos,yaw,mass=.064)
    w,d,h = .072,.056,.021
    b.box((0,0,h/2),(w,d,h),None)
    b.box((0,0,.003),(w,d,.006),"paper",.00043,collide=False)
    for side in (-1,1):
        b.box((side*(w/2-.00052),0,h/2),(.00104,d-.0011,h),
              "slide_box" if side==1 else "paper",.00037,collide=False)
        b.box((0,side*(d/2-.0006),h/2),(w,.0012,h),"paper",.00037,collide=False)
    b.mesh([(x,-.5*d-.00003,z) for x,z in ((-.009,0),(.0356,0),(.0356,h),(.005,h))],
           [(0,1,2,3)],"slide_box")
    for z,text,size in ((.005,"VWR®",.0045),(.0152,"Microscope",.0026),(.011,"Cover Glass",.0026)):
        b.text(text,(.017,-d*.5-.000067,z),size,"paper",FRONT,font="bold")
    b.text("22 × 22",(-.022,-d*.5-.000063,.013),.0033,"black",FRONT)
    b.text("No. 1½",(-.022,-d*.5-.000063,.0079),.0024,"black",FRONT)
    b.text("100 COVER GLASSES",(.03602,0,.009),.0027,"paper",RIGHT,font="bold")
    # The slightly buckled short ends of an unglued white inner sleeve.
    for side in (-1,1):
        b.box((side*.0334,.002,.022),(.001,.042,.011),"stock",.00012,
              rot=(.082,side*.306,0),collide=False)
    b.box((-.007,0,.011),(.038,.034,.010),"acrylic",.0023,rot=.074,collide=False)
    b.box((-.007,0,.021),(.038,.037,.016),"gel_orange",.0028,rot=.148,collide=False)
    rounded(b,(-.007,0,.030),(.0376,.0366,.0021),.004,"petri_clear",rot=.148,bevel=.00041)
    b.box((-.007,0,.025),(.038,.037,.010),None,rot=.148)
    handwrite(b,"22",.0054,"ink_blue",lambda u,v: (-.013+u,.007+v,.03108),tilt=.318)


def tissue_pack(r,pos,yaw):
    b = r.body("tissue_pack",pos,yaw,mass=.058)
    b.box((0,0,.0135),(.086,.055,.027),"fb_navy",.0011)
    b.box((0,0,.025),(.0867,.0556,.005),"paper",.00062,collide=False)
    b.text("LENS PAPER",(0,-.0276,.018),.0049,"paper",FRONT,font="bold")
    b.text("SOFT  /  LOW LINT    100 SHEETS",(0,-.0276,.0077),.0021,"label",FRONT)
    rounded(b,(0,0,.02745),(.061,.006,.00031),.003,"charcoal")
    sticker(b,(.011,.015,.02769),.032,.010,"fb_tape",-.091)
    handwrite(b,"12/7",.0044,"sample_ink",lambda u,v:(.011+u,.015+v,.02777),tilt=-.123)
    def tissue(u,v):
        span = .055+.012*v
        wave = sin(12*u+.472*cos(v*2-.6))-.714*sin(25*u-v)
        y = -.025*v+.002*sin(pi*v)*wave
        x = span*(u-.5)-.0082*v
        z = .02764+.0148*sin(pi*v)+.0036*wave*sin(.68*pi*v)+.0056*v
        return (x,y,z),(0,0,1)
    foil_patch(b,tissue,210,40,25,.000173,"paper")


# Side-panel pin, moulded elbow tip and outward direction in the CCD drive frame.
CCD_JACKS = {
    "ccd_video": (-.120, (-.131,-.054,.057), (.43,-.90,-.03)),
    "ccd_trigger": (-.126, (-.135,-.019,.036), (.32,-.92,.24)),
}


def controller_stack(r, pos):
    """E1000 XY drive, CCD control box and foil-shielded LED controller.

    Stacked units sit on separate rigid bodies. Their panel connectors
    define the physical cable terminations used by the bench layout.
    """
    axis = r.body("xy_drive",pos,mass=3.9)
    axis.box((0,0,.054),(.236,.212,.108),"aluminum",.0028)
    axis.box((.119,0,.053),(.007,.210,.105),"charcoal",.0016)
    for i in range(21):
        axis.box(((i-10)*.0088,-.10615,.055),(.003,.0007,.058),
                 "black",.0003,collide=False)
    for y in (-.096,.096):
        for z in (.014,.095):
            screw(axis,(.12257,y,z),.00234,RIGHT)
    axis.text("MOTOR DRIVER      XY  •  Z",(.12265,0,.082),.0058,"label",RIGHT,font="bold")
    axis.box((.126,-.072,.034),(.008,.041,.014),"silver",.0012,collide=False)
    axis.box((.136,-.072,.034),(.015,.040,.012),"contact_gold",.0014,collide=False)
    for y in (-.088,-.056):
        screw(axis,(.1436,y,.034),.002,RIGHT)
    axis.cyl((.147,-.072,.034),.0051,.012,"rubber",rot=RIGHT,collide=False)
    camera = r.body("camera_drive",axis.point((-.012,-.003,.108)),mass=2.1)
    camera.box((0,0,.047),(.205,.179,.094),"steel",.003)
    camera.box((-.103,0,.047),(.002,.166,.086),"charcoal",.0006,collide=False)
    camera.box((.103,0,.047),(.002,.166,.086),"aluminum",.0008,collide=False)
    for side in (-1,1):
        x,direction = .1044*side, LEFT if side==-1 else RIGHT
        for y in (-.074,.074):
            for z in (.012,.078):
                screw(camera,(x,y,z),.002,direction)
        camera.cyl((x,.030,.045),.026,.0008,"black",rot=direction,collide=False)
        for rad in (.010,.015,.020,.025):
            ring(camera,(x+side*.001,.030,.045),rad,rad-.0013,.001,
                 "chrome",direction)
        for diagonal in (-1,1):
            camera.rod((x+side*.001,.009,.045-.021*diagonal),
                       (x+side*.001,.051,.045+.021*diagonal),.00074,
                       "silver",collide=False)
        camera.text("DC 12V" if side==1 else "CCD", (x,-.043,.074),
                    .0037,"black" if side==1 else "paper",direction,font="bold")
    camera.box((-.112,-.054,.057),(.018,.012,.008),"black",.0012,collide=False)
    camera.cyl((-.115,-.019,.036),.0068,.024,"nickel",.001,LEFT,False)
    # Side-facing plugs with molded elbows clear the fan and let the CCD
    # leads leave toward the front. The relief ends at each measured socket.
    for pin, tip, direction in CCD_JACKS.values():
        axis_out = np.array(direction)/np.linalg.norm(direction)
        bend = tip - .007*axis_out
        camera.rod((pin, tip[1], tip[2]), bend, .00545, "rubber", False)
        camera.sphere(bend, .00545, "rubber", collide=False)
        camera.rod(bend, tip+.0007*axis_out, .0045, "rubber", False)
        for depth in (.001, .0028, .0046):
            band = tip - depth*axis_out
            camera.rod(band, band+.0008*axis_out, .00497, "plastic", False)
    camera.cyl((.113,-.05,.042),.0058,.020,"rubber",.00068,RIGHT,False)
    camera.cyl((.106,-.031,.045),.0017,.004,"ledgreen",.00042,RIGHT,False)
    source = r.body("illumination_drive",camera.point((.019,.024,.094)),mass=.85)
    source.box((0,0,.040),(.144,.120,.080),"silver",.0011)
    source.box((0,-.0604,.040),(.136,.001,.074),"anodized",.0004,collide=False)
    source.cyl((.039,-.067,.025),.0056,.014,"green",.001,FRONT,False)
    source.cyl((-.043,-.067,.026),.0129,.014,"charcoal",.0008,FRONT,False)
    source.cyl((-.043,-.074,.026),.010,.001,"nickel",.0003,FRONT,False)
    source.text("RGB      5W",(0,-.061,.06),.0054,"label",FRONT,font="bold")

    def cover(u,v):
        y = .131*(v-.5)
        if u < .21:
            return (-.0728,y,.017+.064*u/.21),( -1,0,0)
        if u > .8:
            return (.0728,y,.081-.041*(u-.8)/.2),(1,0,0)
        return (.1456*(u-.505)/.59,y,.081),(0,0,1)

    foil_patch(source,cover,700,68,44,.0016)
    return axis,camera,source
