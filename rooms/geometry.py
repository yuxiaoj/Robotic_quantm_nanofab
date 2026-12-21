"""Metric surface geometry. This module also runs in Blender's bundled Python."""
from functools import lru_cache
from math import atan2, ceil, cos, pi, sin

import numpy as np

from .scene import rotation


def _ease_both_ends(path, steps, radius, lever):
    """Round the two shoulders of a long link with short Bézier handles."""
    # Below a third of their nominal lengths, the two handles concentrate
    # almost the entire turn at the pivots. Average a short arc on either
    # side, easing in continuously as the cable moves.
    squeeze = np.clip(lever.min(axis=1) / (3*radius) - 3., 0., 1.)
    pivots = np.maximum(squeeze[:-1], squeeze[1:])
    if not np.any(pivots):
        return
    arc = np.r_[0., np.linalg.norm(np.diff(path, axis=0), axis=1).cumsum()]
    blend = np.zeros(len(arc))
    for knot in np.flatnonzero(pivots):
        at = arc[(knot+1)*steps]
        span = min(16*radius, at-arc[1], arc[-2]-at)
        if span > 0:
            weight = pivots[knot]
            bell = np.maximum(0., 1.-((arc-at)/span)**2)**3
            blend = np.maximum(blend, weight**2*(3.-2.*weight)*bell)
    active = blend > 0
    samples = arc[active, None] + np.linspace(-7., 7., 25)*radius
    average = np.column_stack([np.interp(samples, arc, axis).mean(axis=1) for axis in path.T])
    shift = (average-path[active])*blend[active, None]
    limit = .75*radius
    path[active] += shift * (limit / np.maximum(limit, np.linalg.norm(shift, axis=1, keepdims=True)))


def smooth_path(points, subdivisions=8, *, radius=None, boots=(False,False)):
    """Follow the rods, easing from a straight plug into the bending jacket."""
    p = np.asarray(points,dtype=float)
    p = p[np.r_[True, np.linalg.norm(np.diff(p, axis=0), axis=1) > 1e-8]]
    if len(p) < 2:
        raise ValueError("A cable must have nonzero length")
    delta = np.diff(p, axis=0)
    length = np.linalg.norm(delta, axis=1)
    direction = delta / length[:,None]
    a, b = direction[:-1], direction[1:]
    if radius is None:
        interior = np.divide(2*a*b, a+b, out=np.zeros_like(a), where=a*b>0)
    else:
        # Cords sag across coordinate extrema. A monotone interpolator
        # flattens every such extremum, even one halfway between two links.
        # Blend chord slopes in arc length, limiting only at planar contacts.
        fraction = length[:-1] / (length[:-1] + length[1:])
        interior = a + fraction[:,None]*(b-a)
        slope = np.minimum(abs(delta[:-1]),abs(delta[1:]))
        free = np.clip((slope/radius-.01)/.08, 0., 1.)
        # A horizontal boot is not a planar support. Spread its first
        # hinge over the surrounding rods, keeping the plug tangent and
        # zero curvature at the outlet. On a cubic this requires moving
        # the first pivot by length * (tangent - axis) / 3.
        if len(p) >= 4:
            for active, j, pivot, sign in ((boots[0],0,1,1),(boots[1],-1,-2,-1)):
                if active:
                    free[j] = 1.
                    turn = (2./3.)*(interior[j]-direction[j])
                    shift = length[j]*np.linalg.norm(turn)/3.
                    turn *= .18*radius/max(.18*radius,shift)
                    p[pivot] += sign*length[j]*turn/3.
                    interior[j] = direction[j]+turn
            delta = np.diff(p,axis=0)
        interior *= free*free*(3.-2.*free)
    tangent = np.vstack((direction[0], interior, direction[-1]))
    handles = length[:,None,None]*np.stack((tangent[:-1],tangent[1:]),axis=1)
    if radius is not None:
        # Bound sideward bow on each chord independently. At nonuniform
        # link spacing, clipping both handles by the longer chord squeezes
        # the turn onto the shorter one. Their directions stay continuous.
        lever = np.linalg.norm(np.cross(direction[:,None,:],handles),axis=2,keepdims=True)
        handles *= 3*radius/np.maximum(3*radius,lever)
    u = np.linspace(0,1,subdivisions,endpoint=False)[None,:,None]
    bend = (1-u)*handles[:,0:1] - u*handles[:,1:2]
    curve = p[:-1,None,:] + u*u*(3-2*u)*delta[:,None,:]
    curve += u*(1-u)*bend
    path = np.vstack((curve.reshape(-1,3),p[-1]))
    if radius is not None:
        _ease_both_ends(path, subdivisions, radius, lever[:,:,0])
    return path


def _dot(a, b):
    return np.einsum("...i,...i->...", a, b)


def _crossings(start, end, radius, owner):
    """Sweep link boxes along the room's widest axis. Include the bow of each spline."""
    reach = 1.75*radius[:,None]
    low = np.minimum(start,end)-reach
    high = np.maximum(start,end)+reach
    axis = np.argmax(np.ptp(low,axis=0))
    order = np.argsort(low[:,axis])
    stop = np.searchsorted(low[order,axis],high[order,axis],side="right")
    # Each sorted row i covers candidates i+1 through stop[i]-1.
    count = stop-np.arange(len(order))-1
    a = np.repeat(order,count)
    b = order[np.arange(len(a))+np.repeat(stop-count.cumsum(),count)]
    near = owner[a] != owner[b]
    for k in range(3):
        if k != axis:
            near &= (low[a,k]<=high[b,k]) & (low[b,k]<=high[a,k])
    a,b = a[near],b[near]
    # Closest points on the finite links define a separating plane.
    u,v,w = end[a]-start[a], end[b]-start[b], start[a]-start[b]
    uu,vv,uv,uw,vw = _dot(u,u),_dot(v,v),_dot(u,v),_dot(u,w),_dot(v,w)
    s = np.clip((uv*vw-vv*uw)/np.maximum(uu*vv-uv*uv,1e-30),0,1)
    t = np.clip((uv*s+vw)/vv,0,1)
    s = np.clip((uv*t-uw)/uu,0,1)
    p,q = start[a]+s[:,None]*u, start[b]+t[:,None]*v
    distance = np.linalg.norm(q-p,axis=1)
    near = (distance>1e-9) & (distance<1.75*(radius[a]+radius[b]))
    return a[near],b[near],p[near],q[near],distance[near]


def _table_contact(path, steps, radius, tops):
    """Ease out a cubic's undershoot between rods resting on the slab.

    Pinning the tangent at both pivots creates a tight kink. Instead lift
    the rounded bend to its first point of contact, with zero slope and
    curvature at the ends of each correction. Retain any compression
    already present in the simulated links.
    """
    knots = path[::steps]
    x, y, z = knots.T
    left, front, right, back, height = tops.T[:, :, None]
    above = (z >= height) & (x >= left) & (x <= right) & (y >= front) & (y <= back)
    below = np.where(above[:, :-1] & above[:, 1:], height, -np.inf).max(axis=0)
    limit = np.minimum(below + radius, np.minimum(z[:-1], z[1:]))
    dip = np.repeat(limit, steps) - path[:-1,2]
    indices = np.flatnonzero(dip > .00001)
    if not len(indices):
        return
    arc = np.r_[0., np.linalg.norm(np.diff(path, axis=0), axis=1).cumsum()]
    for i in indices[np.argsort(-dip[indices])]:
        # Preserve the direction of the first and last segment at the plug.
        span = min(18*radius, arc[i]-arc[1], arc[-2]-arc[i])
        if dip[i] > .00001 and span > 0:
            lift = dip[i] * np.maximum(1.-((arc-arc[i])/span)**2, 0.)**3
            path[:,2] += lift
            dip -= lift[:-1]


def jacket_paths(cables, vertices, *, table_extent=None, worktops=None):
    """Smooth measured links, locally limiting inward bow at cable crossings.

    Both renderers infer contacts from the polyline in a snapshot or a loaded
    pose. The simulation's own overlap at a contact can remain visible.
    """
    steps = 12
    paths = {}
    if table_extent is not None:
        worktops = np.array([[0., 0., *table_extent, 0.]])
    for name,points in vertices.items():
        c = cables[name]
        paths[name] = smooth_path(points, steps, radius=c.radius, boots=(c.lock_start,c.lock_end))
        if worktops is not None and len(worktops):
            _table_contact(paths[name], steps, c.radius, worktops)
    if len(paths)<2:
        return paths
    counts = np.array([(len(p)-1)//steps for p in paths.values()])
    owner = np.repeat(np.arange(len(paths)),counts)
    radius = np.repeat([cables[k].radius for k in paths],counts)
    points = np.concatenate(list(paths.values()))
    knot = np.arange(len(owner))*steps + owner
    start,end = points[knot],points[knot+steps]
    a,b,p,q,distance = _crossings(start,end,radius,owner)
    if not len(a):
        return paths

    # Share the free space in proportion to each jacket's radius.
    ids,other = np.r_[a,b],np.r_[b,a]
    origin = np.r_[p,q]
    normal = (q-p)/distance[:,None]
    normal = np.r_[normal,-normal]
    width = radius[ids]+radius[other]
    clearance = np.maximum(0,np.tile(distance,2)/width-1)*radius[ids]
    row = knot[ids,None]+np.arange(1,steps)
    excess = np.maximum(0,_dot(points[row]-origin[:,None],normal[:,None])-clearance[:,None])
    # Taper toward measured pivots and away from the opposing link.
    vec = end-start
    offset = points[row]-start[other,None]
    opposing = vec[other,None]
    t = np.clip(_dot(offset,opposing)/_dot(opposing,opposing),0,1)
    gap = np.linalg.norm(offset-t[:,:,None]*opposing,axis=2)/width[:,None]
    local = np.clip((5-gap)/3,0,1)
    u = np.arange(1,steps)/steps
    taper = np.minimum(1,4*np.minimum(u,1-u))
    excess *= local*local*(3-2*local)*taper*taper*(3-2*taper)
    neighbors = np.pad(excess,((0,0),(1,1)))
    excess = .64*excess+.18*(neighbors[:,:-2]+neighbors[:,2:])

    # Suppress displacement off planar supports. Blend simultaneous contacts
    # by squared depth so the order of the sweep cannot introduce jumps.
    free = np.minimum(1,abs(vec[ids])/(.14*radius[ids,None]))
    direction = normal*free / np.maximum(.65,_dot(normal*free,normal))[:,None]
    weight = excess**2
    total = np.zeros(len(points))
    np.add.at(total,row,weight)
    depth = excess*weight/np.maximum(total[row],1e-20)
    np.subtract.at(points,row,depth[:,:,None]*direction[:,None])
    return dict(zip(paths,np.split(points,np.cumsum(steps*counts+1)[:-1])))


def bend_axes(before, after):
    """First axis unbends the jacket. The second lets it sway out of that plane."""
    axis = np.cross(after, before)
    angle = atan2(np.linalg.norm(axis), np.dot(after, before))
    if np.linalg.norm(axis) < 1e-8:
        axis = np.cross(after, np.eye(3)[np.argmin(abs(after))])
    axis /= np.linalg.norm(axis)
    return axis, np.cross(after, axis), angle


def cable_path(cable):
    """Link centres sampled by arc length with adaptive refinement in bends."""
    curve = smooth_path(cable.points, 16)
    s = np.r_[0., np.linalg.norm(np.diff(curve,axis=0),axis=1).cumsum()]
    steps = max(2,ceil(s[-1]/cable.step))
    u = np.linspace(0,s[-1],steps+1)
    # A long patch cord retains only a short stiff section past a strain
    # relief. Let it start bending well before the first full-length link.
    if cable.boot_step:
        # Use short rods under the strain relief, then graduate the link
        # lengths. A single short rod beside a 65 mm span puts almost the
        # entire change of direction on the first hinge.
        span = min(steps//2, ceil(16*cable.radius/u[1]))
        pitch = min(cable.boot_step,u[1])
        stations = np.linspace(0,u[span],max(span,round(u[span]/pitch))+1)
        if span < steps//2 and u[1] > 2.6*pitch:
            transition = np.linspace(u[span],u[span+1],ceil(u[1]/(2.6*pitch))+1)
            stations = np.r_[stations,transition[1:]]
            span += 1
        if cable.lock_start:
            u = np.r_[stations[:-1],u[span:]]
        if cable.lock_end:
            u = np.r_[u[:-span],s[-1]-stations[-2::-1]]
    elif u[1] > .048 and cable.radius < .005:
        boot = .016
        if cable.lock_start:
            u = np.insert(u, 1, boot)
        if cable.lock_end:
            u = np.insert(u, len(u)-1, s[-1]-boot)

    def interpolate(x):
        return np.stack([np.interp(x,s,c) for c in curve.T],axis=-1)

    for _ in range(3):
        p = interpolate(u)
        mid = (u[:-1]+u[1:])*.5
        error = np.linalg.norm(interpolate(mid) - (p[:-1]+p[1:])*.5,axis=1)
        split = (error > max(1.5*cable.radius,.065*cable.step)) & (np.diff(u)>5*cable.radius)
        if not split.any():
            break
        u = np.sort(np.r_[u,mid[split]])
    path = interpolate(u)
    if cable.boot_step:
        # These knots specify the outlet axes. The sampled spline can turn
        # a few degrees before the first hinge, especially on oblique plugs.
        for i, j, locked in ((0,1,cable.lock_start),(-1,-2,cable.lock_end)):
            if locked:
                axis = cable.points[j]-cable.points[i]
                if np.linalg.norm(axis) > 1e-8:
                    path[j] = path[i]+axis*(abs(u[j]-u[i])/np.linalg.norm(axis))
    return path


def loom_materials(index):
    accent = ("black", "navy", "ivory", "gasket")[index % 4]
    return ("rubber", accent, "gasket", "ivory")


def loom_parts(index, radius, path, u, v):
    """Four strands and five ties within a single collision envelope.

    Material indices and fractional radii apply to both Cycles curves and
    MuJoCo skins. Return distances along the core for binding the ties.
    """
    distance = np.r_[0., np.linalg.norm(np.diff(path,axis=0),axis=1).cumsum()]
    s = distance/distance[-1]
    bands = np.array([0., .18+.022*(index%4), .63-.057*(index%3), .856, 1.])
    weight = np.sin(np.pi*np.interp(s,bands,np.arange(len(bands))))**2
    phase = s*(9.3+index*.523)+.76*np.sin(7*s+index)
    for wire in range(4):
        angle = phase + wire*np.pi/2 + weight*.078*np.cos(14*s+wire)
        spread = .418 + weight*(.256 + .046*np.sin(11*s-wire))
        offset = u*np.cos(angle[:,None]) + v*np.sin(angle[:,None])
        strand = path + radius*spread[:,None]*offset
        yield strand, .28, (0,1,2,0)[wire], distance
    for j, mark in enumerate(bands):
        length = .037 if j in (0,4) else .007
        at = np.clip(distance[-1]*mark+np.array([-.5,.5])*length,0,distance[-1])
        ends = np.column_stack([np.interp(at,distance,row) for row in path.T])
        yield ends, .813, 3 if (index+j)%3==1 else 2, at


@lru_cache(maxsize=1024)
def box(size, bevel):
    """Minkowski sum of a smaller box and a sphere, with analytic normals."""
    half = np.asarray(size)*.5
    radius = min(bevel, min(half)*.975)
    inner = half - radius
    vertices, normals, quads = [], [], []
    for k in range(3):
        i,j = (k+1)%3, (k+2)%3

        def span(axis):
            if not radius:
                return [-half[axis],half[axis]]
            start = [inner[axis],inner[axis]+.41421*radius,half[axis]]
            return [-x for x in reversed(start)]+start

        a,b = np.meshgrid(span(i),span(j),indexing='ij')
        for side in (1,-1):
            p = np.zeros((a.size,3))
            p[:,i]=a.ravel()*side
            p[:,j]=b.ravel()
            p[:,k]=half[k]*side
            if radius:
                surface=np.clip(p,-inner,inner)
                n=p-surface
                n=n/np.linalg.norm(n,axis=1,keepdims=True)
                p=surface+radius*n
            else:
                n=np.zeros_like(p)
                n[:,k]=side
            order=np.arange(a.size).reshape(a.shape)+len(vertices)*a.size
            quads += list(zip(order[:-1,:-1].ravel(),order[1:,:-1].ravel(),
                              order[1:,1:].ravel(),order[:-1,1:].ravel()))
            vertices.append(p)
            normals.append(n)
    return np.vstack(vertices),quads,np.vstack(normals)


@lru_cache(maxsize=1024)
def lathe(profile, n):
    """Smooth around the axis, preserving sharp lips at profile corners."""
    pts=np.asarray(profile, dtype=float)
    pts=pts[np.linalg.norm(pts-np.roll(pts,1,axis=0),axis=1)>1e-10]
    steps=np.roll(pts,-1,axis=0)-pts
    norm=steps[:,[1,0]]*[1,-1]
    norm/=np.linalg.norm(norm,axis=1,keepdims=True)
    alpha=np.arange(n)*2*pi/n
    circle=np.column_stack((np.cos(alpha),np.sin(alpha)))
    verts,normals,faces=[],[],[]
    count=0
    for i in range(len(pts)):
        next_i=(i+1)%len(pts)
        if max(pts[i,0],pts[next_i,0])<1e-9:
            continue
        rows=[]
        for j,k in ((i,i-1),(next_i,next_i)):
            radius,z=pts[j]
            tangent=norm[i].copy()
            if tangent @ norm[k] > .62:
                tangent+=norm[k]
                tangent/=np.linalg.norm(tangent)
            if radius<1e-9:
                verts.append(np.array([[0.,0.,z]]))
                normals.append(np.array([[0.,0.,np.sign(norm[i,1])]]))
                rows.append([count]*n)
                count+=1
            else:
                verts.append(np.column_stack((circle*radius,np.full(n,z))))
                normals.append(np.column_stack((circle*tangent[0],np.full(n,tangent[1]))))
                rows.append(list(range(count,count+n)))
                count+=n
        low,high=rows
        for j in range(n):
            m=(j+1)%n
            face=(low[j],low[m],high[m],high[j])
            faces.append(tuple(dict.fromkeys(face)))
    return np.vstack(verts),faces,np.vstack(normals)


def cylinder_profile(radius,length,bevel):
    h=length*.5
    edge=min(bevel,radius*.975,h*.975)
    profile=[(0.,-h)]
    if edge:
        for side in (-1,1):
            for theta in np.linspace(0,pi/2,5):
                a=theta-pi/2 if side<0 else theta
                profile.append((radius-edge+edge*cos(a),side*(h-edge)+edge*sin(a)))
    else:
        profile.extend(((radius,-h),(radius,h)))
    profile.append((0.,h))
    return tuple(profile)


@lru_cache(maxsize=128)
def ellipsoid(radii,n):
    profile=tuple((cos(a),sin(a)) for a in np.linspace(-pi/2,pi/2,n//2+1))
    verts,faces,_=lathe(profile,n)
    normals=verts/radii
    normals/=np.linalg.norm(normals,axis=1,keepdims=True)
    return verts*radii,faces,normals


def loft(body, rings, mat, closed=True):
    """Join successive rings and either close the section or cap its ends."""
    n = len(rings[0])
    a = np.arange(n*len(rings)).reshape(-1, n)
    b = np.roll(a, -1, axis=1)
    faces = np.stack((a, b, np.roll(b, -1, axis=0), np.roll(a, -1, axis=0)), axis=-1)
    if closed:
        faces = faces.reshape(-1, 4)
    else:
        faces = [*faces[:-1].reshape(-1, 4), a[0,::-1], a[-1]]
    body.mesh(np.vstack(rings), faces, mat, True)


def surface(shape, *, simple=False):
    """Vertices, polygon indices and optional split normals in body coordinates."""
    kind,dim=shape.kind,shape.size
    n=min(shape.n,16) if simple else shape.n
    bevel=0. if simple else shape.bevel
    if kind=="box":
        vertices,faces,normals=box(dim,bevel)
        if shape.data:
            vertices = vertices.copy()
            normals = normals.copy()
            slope = 2 * shape.data / (np.asarray(dim[:2]) * dim[2])
            scale = 1 - (vertices[:,2:3] + dim[2]/2) * slope
            normals[:,:2] /= scale
            normals[:,2] += (normals[:,:2] * vertices[:,:2]) @ slope
            normals /= np.linalg.norm(normals,axis=1,keepdims=True)
            vertices[:,:2] *= scale
    elif kind=="cylinder":
        vertices,faces,normals=lathe(cylinder_profile(*dim,bevel),n)
    elif kind=="lathe":
        vertices,faces,normals=lathe(tuple(tuple(p) for p in shape.data),n)
    elif kind=="ellipsoid":
        vertices,faces,normals=ellipsoid(dim,n)
    elif kind=="mesh":
        vertices,faces,_=shape.data
        normals=None
    else:
        raise ValueError(kind)
    orient=rotation(shape.rot)
    vertices=np.asarray(vertices) @ orient.T + shape.pos
    if normals is not None:
        normals=normals @ orient.T
    return vertices,faces,normals
