"""Fittings and bench supplies observed in the photolithography room."""
from math import cos, pi, sin, tau

import numpy as np

from ..decals import decal
from ..fabrication_pen import handwrite
from ..fabrication_props import bolt, ring
from ..geometry import smooth_path
from ..scene import rotation

FRONT = (pi/2, 0, 0)
SIDE = (0, pi/2, 0)
WEST = -pi/2


def palette(r):
    for name, color, metal, gloss, finish in (
        ("wall", "e5e2d9", .0, .67, "wallcoat"),
        ("grid", "ceccc3", .11, .46, "powder"),
        ("acoustic", "e4e3da", .0, .82, "acoustic"),
        ("mahogany", "6a4526", .01, .35, "wood"),
        ("dark_door", "523628", .015, .397, "wood"),
        ("stainless", "bfc0c0", .94, .328, "brushed"),
        ("polished_pan", "adaea9", .99, .152, "brushed"),
        ("cabinet", "e1e0d7", .06, .29, "powder"),
        ("hood_enamel", "e5e4dc", .05, .32, "paint"),
        ("baffle", "ddd8c6", .02, .46, "paint"),
        ("hood_liner", "d0b896", .02, .475, "paint"),
        ("phenolic", "282628", .02, .37, "powder"),
        ("edgeband", "696660", .12, .42, "rubber"),
        ("bench", "644433", .01, .34, "wood"),
        ("maroon", "852826", .15, .36, "powder"),
        ("teal", "277168", .10, .35, "powder"),
        ("brown", "612621", .15, .43, "powder"),
        ("hatch", "ededeb", .06, .25, "paint"),
        ("crimson", "a40d23", .22, .21, "paint"),
        ("shell", "cbc6ac", .0, .32, "plastic"),
        ("aged_label", "e2d9bb", .01, .65, "paper"),
        ("cap_white", "e6e4da", .0, .44, "plastic"),
        ("ultramarine", "114489", .0, .306, "plastic"),
        ("warm_grey", "6f6b5c", .1, .48, "plastic"),
        ("oil", "824818", .13, .21, "paint"),
        ("resist", "841717", .38, .18, "paint"),
        ("char", "29201c", .18, .57, "rubber"),
        ("orange", "f8800e", .0, .36, "plastic"),
        ("pink_note", "fda4cc", .0, .56, "paper"),
        ("lime_note", "c9d95f", .0, .55, "paper"),
        ("folding_vinyl", "35436d", .01, .43, "rubber"),
        ("upholstery", "3c3936", .0, .39, "rubber"),
        ("cart", "252326", .05, .53, "powder"),
        ("lid", "dedbca", .03, .34, "plastic"),
    ):
        r.material(name, color, metal, gloss, finish)
    for name, color, rough, amount in (
        ("sash", "ebe0c0", .021, 1.),
        ("wound_film", "b1a11d", .252, .72),
        ("hood_glass", "ecdfcc", .013, 1.),
        ("amber", "873b05", .145, .65),
        ("dark_glass", "401e12", .153, .48),
        ("amber_guard", "ff7d16", .08, .964),
        ("amber_film", "ff9c3f", .07, .943),
        ("ldpe", "ebeae2", .34, .27),
        ("pe_bag", "f5f3ee", .21, .9),
        ("pp", "f6fcfb", .214, .74),
        ("water_jug", "5ca6ce", .17, .83),
    ):
        r.material(name, color, rough=rough, style="glass", transmission=amount)


def hinge(axis, travel, damping=.85, friction=.32):
    return dict(type="hinge", axis=axis, range=travel, damping=damping,
                frictionloss=friction, solreflimit=(.004, 1))


def slide(axis, travel, damping=8., friction=2.):
    return dict(type="slide", axis=axis, range=travel, damping=damping,
                frictionloss=friction, solreflimit=(.004, 1))


def print_label(r, body, name, center, width, height, rot=FRONT, **kwargs):
    axes = rotation(rot)
    decal(r, body, "litho_"+name,
          lambda x,y: center + axes @ (x*width, y*height, 0.), **kwargs)


def swatch(body, mat, project, cols, rows):
    """Thin plain sheet. Like a decal, both coordinates run from -.5 to .5."""
    vertices = [project(x, y) for y in np.linspace(-.5, .5, rows+1)
                for x in np.linspace(-.5, .5, cols+1)]
    faces = []
    for row in range(rows):
        for k in range(row*(cols+1), row*(cols+1)+cols):
            faces.append((k, k+1, k+cols+2, k+cols+1))
    body.mesh(vertices, faces, mat, True)


def wrap_label(r, body, name, center, radius, height, angle, yaw=0):
    x, y, z = center
    decal(r, body, "litho_"+name,
          lambda u,v: (x+radius*sin(yaw+u*angle), y-radius*cos(yaw+u*angle), z+v*height),
          cols=max(20, int(18*abs(angle))))


def prism(b, x, width, yz, mat):
    """Extrude a convex YZ contour along X for a folded or sloped panel."""
    n = len(yz)
    signed_area = sum(y1*z2-z1*y2 for (y1,z1),(y2,z2) in zip(yz, yz[1:]+yz[:1]))
    if signed_area < 0:
        yz = list(reversed(yz))
    vertices = [(x+offset, y, z) for offset in (-width/2,width/2) for y,z in yz]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2*n))]
    for i in range(n):
        j = (i+1)%n
        faces.append((i, j, j+n, i+n))
    b.mesh(vertices, faces, mat)


def bend(b, points, radius, mat, sides=12, steps=4, collide=False):
    """Parallel-transport round stock along a curved pipe or formed handle."""
    path = smooth_path(points, steps, radius=radius)
    tangent = np.gradient(path, axis=0)
    tangent /= np.linalg.norm(tangent, axis=1, keepdims=True)
    normal = np.eye(3)[abs(tangent[0]).argmin()]
    angle = np.arange(sides)*tau/sides
    vertices, faces = [], []
    for i, (point,t) in enumerate(zip(path, tangent)):
        normal = normal-t*np.dot(normal,t)
        normal /= np.linalg.norm(normal)
        cross = np.cross(t,normal)
        vertices.extend(point + radius*(np.outer(np.cos(angle),normal) + np.outer(np.sin(angle),cross)))
        if i == 0:
            continue
        for j in range(sides):
            p = sides*i+j
            q = sides*i+(j+1)%sides
            faces.append((p-sides, q-sides, q, p))
    faces.extend([tuple(reversed(range(sides))), tuple(range(len(vertices)-sides, len(vertices)))])
    b.mesh(vertices, faces, mat, True)
    if collide:
        for p,q in zip(points,points[1:]):
            b.rod(p, q, radius, None)


def pull(b, x, y, z, span=.105, rise=.036, mat="stainless", radius=.0047, vertical=True):
    def p(u,v):
        return (x,y-v,z+u) if vertical else (x+u,y-v,z)
    a, rr = .5*span, .008
    bend(b, [p(-a,0), p(-a,rise-rr), p(-a+rr*.29,rise-rr*.29), p(-a+rr,rise),
             p(a-rr,rise), p(a-rr*.29,rise-rr*.29), p(a,rise-rr), p(a,0)],
         radius, mat, 16)
    b.rod(p(-a+.001, rise), p(a-.001, rise), radius, None)
    for end in (-a,a):
        b.rod(p(end,0), p(end,rise-.001), radius, None)


def ribbed(b, center, radius, height, mat, rot=0, teeth=54, depth=.00045):
    """Injection moulding ribs with a rounded cap edge and skirt."""
    axes = rotation(rot)
    vertices, faces = [], []
    h = height/2
    b.cyl(center, radius-depth, height, mat, .00075, rot, n=48)
    n = 2*teeth
    for row, z in enumerate((-h*.82, -h*.69, h*.76, h*.88)):
        for i in range(n):
            rad = radius-depth if row in (0,3) or i%2 else radius
            a = tau*i/n
            vertices.append(center + axes @ (rad*cos(a), rad*sin(a), z))
            if row:
                p = (row-1)*n+i
                q = (row-1)*n+(i+1)%n
                faces.append((p,q,q+n,p+n))
    b.mesh(vertices,faces,mat)


def open_cylinder(b, center, radius, thickness, height, segments=16):
    """Collidable hollow wall with a clear interior and conservative inside clearance."""
    x,y,z = center
    for i in range(segments):
        a = i*tau/segments
        rad = radius-thickness/2
        b.box((x+rad*cos(a),y+rad*sin(a),z),
              (thickness, 2*radius*sin(pi/segments), height), None, rot=a)


def basin(b, center, size, mat="steel", t=.003, rim=.004):
    """Open-topped tray. Z is the supporting surface."""
    x, y, z = center
    w, d, h = size
    b.box((x, y, z+t/2), (w,d,t), mat, t*.38)
    for side in (-1,1):
        b.box((x+side*(w-t)/2, y, z+(t+h)/2), (t,d,h-t), mat, t*.48)
        b.box((x, y+side*(d-t)/2, z+(t+h)/2), (w-2*t,t,h-t), mat, t*.48)
        if rim:
            b.box((x+side*(w+rim-t)/2,y,z+h-.5*t),(rim+t,d+2*rim,t),
                  mat, .46*t, collide=False)
            b.box((x,y+side*(d+rim-t)/2,z+h-.5*t),(w-2*t,rim+t,t),
                  mat, .46*t, collide=False)


def drawn_shell(b,w,d,rows,mat,bottom=True):
    """Sweep an outside-to-inside sheet profile around a rounded rectangle."""
    vertices,faces=[],[]
    n=32
    for i,(inset,z,rad) in enumerate(rows):
        for corner,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
            for a in (corner+np.linspace(0.,1.,n//4))*pi*.5:
                x=sx*(.5*w-inset-rad)+rad*np.cos(a)
                y=sy*(.5*d-inset-rad)+rad*np.sin(a)
                vertices.append((x,y,z))
        if i:
            for j in range(n):
                p=i*n+j
                q=i*n+(j+1)%n
                faces.append((p-n,q-n,q,p))
    faces.append(tuple(range(len(vertices)-n,len(vertices))))
    if bottom:
        faces.append(tuple(reversed(range(n))))
    b.mesh(vertices,faces,mat,True)


def bottle(r, name, pos, height, radius, body, cap="black", label="", yaw=0, *,
           mass=None, neck=.45, nozzle=False, lid=True, fill=None):
    """Screw-top reagent or squeeze bottle, including mould seams and threaded finish."""
    h, a = height, radius
    if mass is None:
        mass = max(.014, pi*a*a*h*630)
    b = r.body(name, pos, yaw, mass=mass, friction=.72)
    b.cyl((0,0,.373*h), a, .746*h, None)
    b.cyl((0,0,.814*h), a*neck, .168*h, None)
    profile = [(0,.015),(.63,.015),(.77,0),(.885,0),(.95,.01),(.991,.027),
               (1,.059),(1,.677),(.991,.714),(.959,.746),(.86,.775),
               (neck*.91,.819),(neck*.87,.854),(neck*.96,.857),
               (neck*.97,.875),(neck*.86,.878),(neck*.84,.929),(neck*.75,.930)]
    if fill:
        from .litho_wash import shell
        shell(r, b, profile, h, a, neck, *fill)
    else:
        if lid:
            profile.append((0,.93))
        else:
            profile.extend([(neck*.7,.822),(.89,.701),(.93,.05),(0,.05)])
        b.lathe((0,0,0), [(a*u,h*v) for u,v in profile], body, n=48)
    ring(b, (0,0,h*.079), a*1.002, a*.991, h*.0025, body)
    if lid:
        depth = min(.00138,a*neck*.043)
        ribbed(b,(0,0,h*.941),a*neck+depth-.00045,.118*h,cap,teeth=48,depth=depth)
    if label=="water":
        rad=a*1.0046
        handwrite(b,"DI WATER",a*.162,"charcoal",
                  lambda u,v: (rad*sin(u/a),-rad*cos(u/a),h*.536+v),tilt=.096)
    elif label:
        wrap_label(r,b,label,(0,0,h*.389),a*1.0025, .452*h, 2.67)
        if label in ("pmma495","pmma950","photoresist"):
            # A slanted inventory seal follows the taper on the shoulder.
            angle={"pmma495":.788,"pmma950":-.825,"photoresist":-.126}[label]
            def sticker(u,v):
                t=.761+.05*v+u*.019*angle
                rad=a*np.interp(t,(.714,.746,.775,.819),(.991,.959,.86,neck*.91))+.00037
                ang=angle+.872*u
                return (rad*sin(ang),-rad*cos(ang),h*t)
            decal(r,b,"litho_barcode",sticker,rows=9,cols=20)
    if nozzle=="curved":
        bend(b,[(0,0,.99*h),(.067*a,0,1.167*h),(.164*a,0,1.249*h),(.358*a,0,1.286*h),
                (.583*a,0,1.29*h),(.863*a,0,1.28*h),(1.41*a,0,1.238*h)],
             .069*a,cap,collide=True)
        tip=(1.41*a,0,1.238*h)
        b.cyl(tip,.038*a,.00018,"black",rot=(0,1.87,0),collide=False,n=12)
    elif nozzle:
        bend(b,[(0,0,.99*h),(0,0,1.16*h),(.08*a,0,1.224*h),(.3*a,0,1.256*h),
                (1.04*a,0,1.28*h),(1.42*a,0,1.285*h)], .07*a, cap, collide=True)
    return b


def beaker(r,name,pos,radius,height,rot=0,mat="glass",mass=None,marked=True,lip=None):
    a, h = radius,height
    t = min(.0023,.035*a)
    b = r.body(name,pos,rot,mass=max(.025, .41*a*h*100) if mass is None else mass)
    b.cyl((0,0,t*.7),a,1.4*t,None)
    open_cylinder(b,(0,0,(h+t)/2),a,t,h-t,segments=12)
    profile = [(0,0),(.925*a,0),(.981*a,.012*h),(a,.04*h),(a,.076*h),
               (a,.907*h),(a,.925*h), (a+.27*t,.966*h),(a+1.42*t,h-t),
               (a+1.31*t,h-.11*t), (a+.71*t,h),(a+.23*t,h-.23*t),(a-t,.938*h),
               (a-t,.916*h),(a-t,max(.098*h,2.8*t)),(a-t,max(.052*h,2.4*t)),
               (a-2*t,t*1.44),(a-2.6*t,t*1.4),(0,t*1.4)]
    if lip is None:
        b.lathe((0,0,0),profile,mat,n=56)
    else:
        pouring_lip(b,profile,a,h,mat,lip)
    if marked:
        for k in range(13):
            z = h*(.14+k*.051)
            arc = .18 if k%3 else .40
            points=[((a+.00008)*sin(j), -(a+.00008)*cos(j), z) for j in (-arc,-.5*arc,0)]
            bend(b, points, .00024, "label",sides=5,steps=2)
        b.text("PYREX", (0,-a-.0002,h*.856), min(.007,a*.122), "label", FRONT, font="bold")
    return b


def pouring_lip(b,profile,a,h,mat,angle):
    """Flare both glass surfaces smoothly into the pouring spout."""
    n = 112
    turn = angle + np.arange(n)*tau/n
    bulge = np.exp(38*(np.cos(turn-angle)-1.))
    vertices, faces = [], []
    for i, (r,z) in enumerate(profile[1:-1]):
        stretch = bulge*max(0., min(1., (z/h-.92)/.067))**1.31
        radius = r + .192*a*stretch
        vertices.extend(zip(radius*np.cos(turn),radius*np.sin(turn),z-.016*h*stretch))
        if i:
            for j in range(n):
                u, v = n*i+j, n*i+(j+1)%n
                faces.append((u-n,v-n,v,u))
    faces.extend((tuple(reversed(range(n))), tuple(range(len(vertices)-n,len(vertices)))))
    b.mesh(vertices,faces,mat,True)
    # Grip contact at the two sides of the pinched rim.
    tip = vertices[8*n]
    for j in (-5,5):
        b.rod(vertices[8*n+j%n],tip,.00105,None)


def rocker(b, x,y,z, on, width=.017):
    b.box((x,y,z),(width,.006,width*1.43),"plastic",.0011,collide=False)
    b.box((x,y-.004,z),(.81*width,.009,width*1.22),
          "black",.0012,rot=(-.15 if on else .15,0,0),collide=False)
    b.text("I   O",(x,y-.0098,z),.0038,"label",(pi/2,pi/2,0))


def folded_bag(b, size):
    """Upright PE sleeve with a flat base and a slack, folded mouth."""
    rng = np.random.default_rng(sum(b.name.encode()))
    xphase, yphase = rng.uniform(0., tau, 2)
    count = 79
    a = np.linspace(0., tau, count, endpoint=False)
    across = np.sign(np.cos(a))*abs(np.cos(a))**.66
    depth = np.sign(np.sin(a))*abs(np.sin(a))**.66
    rings = []
    for t in np.linspace(0., 1., 29):
        turn = max(0.,(t-.63)/.37)
        slack = 1.-.09*np.cos(t*tau)
        # Short pleats grow from the corners and wander diagonally on each face.
        crease = np.abs(np.cos(7*a+3*t+np.sin(3*a+5*t)+xphase))**6
        crease += .61*np.abs(np.sin(13*a-11*t+yphase))**8
        scale = .46*slack-.074*crease-.026*np.cos(5*a-17*t+xphase)
        x = across*scale+.054*t*np.sin(5*t+xphase)
        y = depth*scale*(1.-.912*turn**.81)
        y += turn*(.192+.041*np.sin(8*across+xphase))
        # A folded corner hangs lower than the middle of the cut edge.
        z = t*(.85+.061*np.sin(5*across+yphase))-.09*turn**2*(across+.5)
        rings.append(np.column_stack((x,y,z)))
    faces = [tuple(reversed(range(count)))]
    for j in range(1, len(rings)):
        for i in range(count):
            p = j*count+i
            q = j*count+(i+1)%count
            faces.append((p-count,q-count,q,p))
    b.mesh(np.vstack(rings)*size,faces,"pe_bag",smooth=True)


def foil_scrap(r, name, pos, size, yaw, mat="foil"):
    """Loose wrapping, either gathered plastic or a flattened radial foil scrap."""
    w,d,h = size
    b = r.body(name,pos,yaw,mass=max(.004, w*d*.7))
    b.box((0,0,h*.385),(w*.72,d*.72,h*.77),None)
    if mat == "pe_bag":
        folded_bag(b, size)
        return b
    rng = np.random.default_rng(sum(name.encode()))
    vertices, faces = [],[]
    n = 47
    for row,rad in enumerate(np.linspace(.024,1,12)):
        for j in range(n):
            a = (j+rng.uniform(-.24,.24))*tau/n
            ruffle = .057*sin(a*7+rad*8)+rng.uniform(-.043,.041)
            reach = .5*rad*(1+ruffle)
            z = (.19+abs(.46*sin(2.8*a+rad*3.8)) + rng.normal(0,.14))
            z *= 1-.57*rad**2
            vertices.append((w*reach*cos(a),d*reach*sin(a),max(.00025,h*z)))
            if row:
                k = row*n+j
                q = row*n+(j+1)%n
                faces.extend(((k-n,k,q-n),(k,q,q-n)))
    faces.append(tuple(range(n)))
    b.mesh(vertices,faces,mat)
    return b


def foil_wad(r,name,pos,size,yaw):
    """Crushed foil with re-entrant folds and a flattened bearing surface."""
    w,d,h=size
    b=r.body(name,pos,yaw,mass=max(.002,w*d*.594))
    b.box((0,0,.182*h),(.488*w,.475*d,.364*h),None)
    b.sphere((0,0,.461*h),(.464*w,.484*d,.437*h),None)
    rng=np.random.default_rng(sum(name.encode()))
    n=39
    phi,angle=np.meshgrid(np.linspace(-1.041,1.496,21),np.linspace(0.,tau,n,endpoint=False),
                          indexing="ij")
    phi+=rng.uniform(-.043,.043,phi.shape)
    angle+=rng.uniform(-.053,.053,angle.shape)
    wave=.134*np.sin(4*angle+1.86*phi)+.138*np.sin(15*phi-3*angle)
    crease=np.abs(np.cos(3*angle+1.96*phi+.19))**29
    radius=.949+wave+rng.uniform(-.092,.117,phi.shape)-.389*crease
    x=radius*np.cos(phi)*np.cos(angle)
    y=radius*np.cos(phi)*np.sin(angle)
    z=np.maximum(-.78,radius*np.sin(phi))
    z[0,:]=-.78
    vertices=np.column_stack((x.ravel(),y.ravel(),z.ravel()))
    vertices=(vertices-vertices.min(0))*size/np.ptp(vertices,axis=0)-[w/2,d/2,0.]
    faces=[tuple(reversed(range(n)))]
    for i in range(1,len(phi)):
        for j in range(n):
            p=n*i+j
            q=n*i+(j+1)%n
            faces.extend(((p-n,q-n,p),(q-n,q,p)))
    faces.append(tuple(range(len(vertices)-n,len(vertices))))
    b.mesh(vertices,faces,"foil")
    return b


def scissor_blade(body,side):
    """Flat mating face, rounded tip and an inward-facing cutting edge."""
    sections = []
    # As the hinge opens, the lower blade turns toward +Y. The upper
    # blade cuts on its +Y edge. The two tips lap at the closed stop.
    for x,spine,edge in ((-.025,-.003,.004),(.007,-.0024,.0084),
                         (.020,-.0021,.009),(.031,-.0019,.0082),
                         (.101,-.0019,.0016),(.106,-.0016,.0011),
                         (.1077,-.001,.00034),(.108,-.00052,-.00012)):
        grind = min(.0013 if x>.007 else .00007, .38*(edge-spine))
        contour = [(spine,0),(edge,0),(edge,.0017-1.23*grind),
                   (edge-grind,.0017),(spine+.00008,.0017),(spine,.00161)]
        sections.append([(x,side*y,.006+side*z) for y,z in contour])
    # Independent vertices preserve sharp edges in both the mesh batcher's
    # split normals and the MuJoCo renderer.
    planes = [sections[0][::-1],sections[-1]]
    for a,b in zip(sections,sections[1:]):
        planes.extend((a[i-1],a[i],b[i],b[i-1]) for i in range(len(a)))
    vertices,faces = [],[]
    for face in planes:
        faces.append(tuple(range(len(vertices),len(vertices)+len(face))))
        vertices.extend(face)
    body.mesh(vertices,faces,"steel")


def scissors(r,name,pos,yaw,frame="warm_grey",*,rim=None,lining="orange"):
    fixed=r.body(name,pos,yaw,mass=.048)
    pivot=r.body(name+"_blade",mass=.037,parent=name,
                 joint=hinge((0,0,1),(-.012,1.25),.004,.014))
    for b,s in ((fixed,1),(pivot,-1)):
        z=.006+.00085*s
        scissor_blade(b,s)
        b.box((.047,s*.003,z),(.108,.006,.0017),None)
        bend(b,[(-.002,0,.006),(-.023,s*.005,.006),(-.041,s*.015,.006)],
             .006,frame,16,collide=True)
        center=(-.067,s*.019,.006)
        reach=.026 if s==1 else .021
        for inset,rad,mat in ((0,.006,rim or frame),(.0046,.0028,lining)):
            points=[(center[0]+(reach-inset)*cos(t), center[1]+(.0145-inset)*sin(t),center[2])
                    for t in np.linspace(0,tau,21)]
            bend(b,points,rad,mat,12,steps=2)
        for y in (-.013,.013):
            b.box((center[0],center[1]+y,.006),(.038,.01,.012),None)
        for x in (-reach,reach):
            b.box((center[0]+x,center[1],.006),(.011,.019,.012),None)
    fixed.cyl((0,0,.0078),.006,.0016,"chrome",.00045,collide=False)
    bolt(fixed,(0,0,.0088),.0034)


def plug(host,seat,face,direction,radius=.0035,mat="rubber"):
    """Seat and jacket outlet in the socket's local frame."""
    normal=np.array(face,dtype=float)
    normal/=np.linalg.norm(normal)
    axis=np.array(direction,dtype=float)
    axis/=np.linalg.norm(axis)
    return host,seat,normal,axis,radius,mat


def appliance_inlet(host,b,seat,base,face,mat):
    """Flanged IEC inlet and matching three-contact cord end."""
    across=np.cross((0.,0.,1.),face)
    yaw=np.arctan2(across[1],across[0])
    # Embed the skirt into the rounded panel so the plug meets the flange.
    width=.026 if host.name=="monitor" else .03
    host.box(seat-.0033*face,(width,.0066,.021),"plastic",.0018,rot=yaw,collide=False)
    host.box(seat,(.023,.00041,.0155),"black",.0002,rot=yaw,collide=False)
    b.box(base+.0074*face,(.026,.015,.018),mat,.0021,rot=yaw,collide=False)
    b.box(base-.0056*face,(.022,.0116,.0147),mat,.0017,rot=yaw,collide=False)
    for x,z in ((-.007,-.002),(.007,-.002),(0,.002)):
        offset=x*across+(0.,0.,z)
        host.box(seat+offset+.00024*face,(.002,.0003,.004),
                 "silver",.00013,rot=yaw,collide=False)
        b.box(base+offset-.01137*face,(.0025,.0003,.0046),
              "black",.0001,rot=yaw,collide=False)


def data_port(host,b,seat,base,face,display,mat):
    """Flat signal plug with a metal shroud and recessed insert."""
    width=.016 if display else .012
    yaw=np.arctan2(face[0],-face[1])
    host.box(seat-.00255*face,(width+.0025,.0052,.0065),
             "aluminum",.00071,rot=yaw,collide=False)
    host.box(seat+.00014*face,(width+.0004,.0003,.0048),
             "black",.00013,rot=yaw,collide=False)
    b.box(base+.0043*face,(width+.0033,.0088,.0084),
          mat,.0016,rot=yaw,collide=False)
    b.box(base-.005*face,(width,.0103,.0042),
          "aluminum",.00032,rot=yaw,collide=False)
    b.box(base-.0102*face,(width-.0015,.0004,.0028),
          "black",.00016,rot=yaw,collide=False)


def terminal(r,name,side,socket):
    """Attach a collidable plug to the end link. It follows the cord on release."""
    host,seat,face,axis,rad,mat=socket
    tip=seat+6*rad*(face+axis)
    b=r.body(name+"_"+side+"_plug",tip,mass=.002+349000*rad**3,
             parent=host.name,terminal=(name,side))
    corner=-6*rad*axis
    base=corner-6*rad*face
    gas=name in ("coater_vacuum","blower_air","coater_purge")
    outlet=host.name=="distribution" or host.name.startswith("hood_") and not gas
    color="brass" if gas else mat
    start=base+.27*rad*face
    b.rod(start,corner+rad*face,3.02*rad,color,n=6 if gas else 24)
    b.rod(base-.0001*face,start,3.03*rad,color,collide=False)
    b.sphere(corner,2.41*rad,color,collide=False)
    b.rod(corner,(0,0,0),1.23*rad,mat)
    for t in (2.,3.,4.,5.):
        p=corner+t*rad*axis
        b.rod(p,p+.55*rad*axis,(1.71-.07*t)*rad,mat,collide=False)
    # The pins are recessed in the panel while the terminal weld is active.
    if outlet:
        across=np.cross((0.,0.,1.),face)
        yaw=np.arctan2(across[1],across[0])
        b.box(base+.0037*face,(.024,.0077,.022),mat,.0034,rot=yaw,collide=False)
        for s in (-1,1):
            p=base-.0071*face+s*.00635*across+(0.,0.,.004)
            b.box(p,(.0015,.015,.0056),"silver",.00042,rot=yaw,collide=False)
        earth=base-(0.,0.,.007)
        b.rod(earth-.017*face,earth,.00234,"silver",collide=False)
    elif name in ("display_port","writer_link") or (name.endswith("_usb") and host.name=="desktop"):
        data_port(host,b,seat,base,face,name=="display_port",mat)
    elif name.endswith(("_mains","_ac")):
        appliance_inlet(host,b,seat,base,face,mat)
    else:
        # Pneumatic unions and low-voltage jacks retain their seat on release.
        host.rod(seat-.0053*face,seat+.00013*face,2.39*rad,
                 "brass" if gas else "charcoal",collide=False,n=6 if gas else 24)
        host.rod(seat+.00013*face,seat+.00031*face,1.42*rad,"black",collide=False)
        b.rod(base-.0072*face,base,1.36*rad,"silver",collide=False)
    axis_end=tip+max(.024,7*rad)*axis
    return host.name,host.point(tip),host.point(axis_end)


def lead(r,name,start,via,end,radius=.0035,mat="rubber",stiffness=.63,step=.081):
    a,tip1,tangent1=terminal(r,name,"start",start)
    b,tip2,tangent2=terminal(r,name,"end",end)
    r.cable(name,[tip1,tangent1,*via,tangent2,tip2],radius,mat,a,b,step,stiffness,
            lock_start=True,lock_end=True,boot_step=.021,bend_loss_s=.018)


def specks(b, center, spread, project, count, seed, materials=("oil","resist","char"),
           size=.0011, keep=None):
    """Attach a sparse field of partly dried droplets to a housing or bench."""
    rng=np.random.default_rng(seed)
    groups={m:([],[]) for m in materials}
    for _ in range(count):
        x,y = np.asarray(center) + spread*rng.normal(size=2)
        rad = size*min(4.,max(.18,rng.lognormal(-.5,.674)))
        if keep and not keep(x,y,rad):
            continue
        vertices, faces = groups[rng.choice(materials)]
        n=9
        scale=rng.uniform(.66,1.44)
        start=len(vertices)
        for i in range(n):
            a=tau*i/n
            extent=rad*rng.uniform(.69,1.18)
            vertices.append(project(x+extent*scale*sin(a),y+extent*cos(a)))
        faces.append(tuple(range(start,start+n)))
    for mat,(vertices,faces) in groups.items():
        if vertices:
            b.mesh(vertices,faces,mat)


def sectors(b,inner,outer,z0,z1,left,right,material,contact=False):
    """Annular sector with solid ends and independent inner and outer normals."""
    contour=((inner,z0),(outer,z0),(outer,z1),(inner,z1))
    for j in range(4):
        vertices,faces=[],[]
        for i,t in enumerate(np.linspace(left,right,65)):
            for a,z in (contour[j-1],contour[j]):
                vertices.append((a*sin(t),-a*cos(t),z))
            if i:
                faces.append((2*i-2,2*i,2*i+1,2*i-1))
        b.mesh(vertices,faces,material,True)
    for t in (left,right):
        b.mesh([(a*sin(t),-a*cos(t),z) for a,z in contour],
               [tuple(range(4)) if t==right else (3,2,1,0)],material)
    if contact:
        # Size tangent boxes at the outer edge. Using the mean radius leaves
        # wedge-shaped gaps that can swallow small objects on a lid or vat.
        n=max(6,round((right-left)/.21))
        half_width=outer*sin((right-left)*.5/n)
        rad=.5*(inner+outer)
        for i,a in enumerate(np.linspace(left,right,n+1)):
            u0=0 if i==0 else -half_width
            u1=0 if i==n else half_width
            shift=(u0+u1)/2
            b.box((rad*sin(a)+shift*cos(a),-rad*cos(a)+shift*sin(a),(z0+z1)/2),
                  (u1-u0,outer-inner,z1-z0),None,rot=a)
