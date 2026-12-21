"""Fixed arm mounts and geometric preflight for instrument workcells.

Agents may choose (x, y, yaw) and a fixed pedestal rise above the standard
20 mm plate. Lengths are in metres, angles in radians. The base pose is in
the instrument frame, where the bench surface is at z = -0.001 m.
"""
import math

import mujoco as mj
import numpy as np
from .plates import PLATES

TABLE_Z = -.001
FLOOR_Z = -.901
PLATE = .020
MAX_RISE = .250
EPS = 1e-8


class FloorPose(list):
    """Base coordinates in the same frame as a tabletop pose."""
    surface = 'floor'
    support = None


def base_pose(x, y, yaw, height=0.):
    """Return [x, y, link0 z, yaw]; height is the additional pedestal rise."""
    x, y, yaw, height = map(float, (x, y, yaw, height))
    if not np.isfinite([x,y,yaw,height]).all() or not 0 <= height <= MAX_RISE:
        raise ValueError('Mount must be finite with a pedestal rise of 0 to 0.25 m.')
    return [x, y, TABLE_Z + PLATE + height, yaw]


def parse_mount(value):
    """Accept explicit surface/x/y/yaw/height or a legacy [x,y,z,yaw] pose."""
    if isinstance(value,dict):
        if set(value)-{'surface','x','y','yaw','height','support'} or not {'x','y','yaw'} <= value.keys():
            raise ValueError('A mount needs x, y, yaw; optional fields are surface, support and height.')
        surface = value.get('surface','table')
        height = float(value.get('height',0.))
        support = value.get('support')
        if support is not None and (surface!='floor' or support!='bridge'):
            raise ValueError('Only floor mounts accept support="bridge".')
        if surface=='floor':
            pose = FloorPose(map(float,(value['x'],value['y'],FLOOR_Z+height,value['yaw'])))
            pose.support = support
            if not np.isfinite(pose).all() or not .25 <= height <= 1.60:
                raise ValueError('Floor mounts require a finite pose and height 0.25–1.60 m above the floor.')
            return pose
        if not (surface=='table' and height==0 or surface=='pedestal' and height>0):
            raise ValueError('Use table (height 0), pedestal (positive rise) or floor (height above floor).')
        return base_pose(value['x'],value['y'],value['yaw'],height)
    x, y, z, yaw = map(float,value)
    return base_pose(x,y,yaw,z-(TABLE_Z+PLATE))


def _adapter(m,d,root,plate,arm):
    """Check the compiled mounting face in housing coordinates before checking its support."""
    if m.body(m.geom_bodyid[plate]).name=='duo_head':
        if arm not in (None,'yam7'):raise ValueError('This chest requires YAM-7 side adapters.')
        return
    pads=PLATES.values() if arm is None else (PLATES[arm],)
    half=m.geom_size[plate]
    if (m.geom_type[plate]!=mj.mjtGeom.mjGEOM_BOX or m.geom_bodyid[plate]!=root
            or not np.allclose(d.geom_xmat[plate],d.xmat[root],atol=EPS,rtol=0)
            or not any(np.allclose(half[:2],p.size,atol=EPS,rtol=0) and
                       np.allclose(m.geom_pos[plate],[*p.xy,-half[2]],atol=EPS,rtol=0) for p in pads)):
        raise ValueError(f'{m.body(root).name}: plate must fit and sit flush against the arm housing.')


def _footprint(m,d,bench,plate,root):
    """The riser includes the plate. Its bottom and top must both be flush."""
    name = m.body(root).name
    if m.body_weldid[root]!=0 or m.body_mocapid[root]!=-1 or m.geom_bodyid[plate]!=root:
        raise ValueError(f'{name}: base and plate must be fixed to the bench.')
    frames = d.geom_xmat[[bench,plate]].reshape(2,3,3)
    R = d.xmat[root].reshape(3,3)
    if (np.any(m.geom_type[[bench,plate]]!=mj.mjtGeom.mjGEOM_BOX)
            or not np.allclose(frames[:,:,2],[0,0,1],atol=EPS)
            or not np.allclose(R[:,2],[0,0,1],atol=EPS)):
        raise ValueError(f'{name}: mounting surfaces must be horizontal and the base upright.')
    table, center = d.geom_xpos[[bench,plate]]
    bench_size, size = m.geom_size[[bench,plate]]
    top = table[2]+bench_size[2]
    base = d.xpos[root]
    if abs(center[2]-size[2]-top)>EPS or abs(center[2]+size[2]-base[2])>EPS:
        raise ValueError(f'{name}: floating or embedded plate. It must join tabletop and base.')
    if np.any(np.abs(frames[1].T@(base-center))[:2]>size[:2]):
        raise ValueError(f'{name}: base axis is outside its plate.')
    rise = base[2]-top-PLATE
    if not -EPS <= rise <= MAX_RISE+EPS:
        raise ValueError(f'{name}: pedestal rise must be 0 to 0.25 m.')
    local = frames[0].T @ (center-table)
    radius = np.abs(frames[0].T @ frames[1]) @ size
    margin = float((bench_size-np.abs(local)-radius)[:2].min())
    if margin < -EPS:
        raise ValueError(f'{name}: mounting plate overhangs the bench by {-margin*1000:.1f} mm.')
    return dict(surface='pedestal' if rise>EPS else 'table', height_m=float(max(0.,rise)),
                base=[*base.tolist(), math.atan2(R[1,0],R[0,0])], plate_margin_m=margin)


def _outside(m,d,bench,side,root,plate,owners,allowed):
    """Verify the continuous path from floor anchor to arm mounting face."""
    duo=m.body(m.geom_bodyid[plate]).name=='duo_head'
    bridge=mj.mj_name2id(m,mj.mjtObj.mjOBJ_BODY,'bridge_head')>=0
    shared='bridge' if bridge else 'duo' if duo else None
    prefix='' if shared else side+'_'
    postid=mj.mj_name2id(m,mj.mjtObj.mjOBJ_GEOM,prefix+'post')
    if postid<0 and not shared:return None
    if postid<0:raise ValueError('Missing shoulder support.')
    # Assign the stand a separate owner to check it against *both* arms.
    bodies=(shared+'_base',shared+'_column',shared+'_head') if shared else (side+'_baseplate',side+'_column')
    if bridge:bodies+=('bridge_left','bridge_right')
    floor=m.geom('lab_floor').id
    foot=m.geom(prefix+'anchor_plate').id
    flange=m.geom(prefix+'post_flange').id
    ident=3 if shared else 3+int(side=='right')
    for name in bodies:owners[m.body(name).id]=ident
    swivel = mj.mj_name2id(m, mj.mjtObj.mjOBJ_BODY, 'shoulder_camera')
    if duo and swivel >= 0:
        # The mast carries the non-load-bearing, movable camera swivel.
        mast = m.geom('head_mast').id
        tip = d.geom_xpos[mast] + d.geom_xmat[mast].reshape(3,3)[:,2] * m.geom_size[mast,1]
        if np.linalg.norm(tip - d.xpos[swivel]) > EPS:
            raise ValueError('The shoulder camera pivot must be attached to the mast.')
        owners[swivel] = ident
    axes=d.xmat[root].reshape(3,3)
    base=d.xpos[root]
    plate_pos=d.geom_xpos[plate]
    top=d.geom_xpos[postid]+[0,0,m.geom_size[postid,2]]
    height=float(base[2]-d.geom_xpos[floor,2])
    def require(ok):
        if not ok:raise ValueError(f'{side}: stand must be upright, fixed to the floor and flush with the arm.')
    def close(a,b):return np.allclose(a,b,atol=EPS,rtol=0.)
    require(.25-EPS<=height<=1.60+EPS and (bridge or close(axes[:,2],[0,0,1])))
    for b in [root,*(m.body(n).id for n in bodies)]:
        require(m.body_weldid[b]==0 and m.body_mocapid[b]==-1)
    xy=d.geom_xpos[foot,:2]
    level=d.geom_xpos[floor,2]
    for g in (foot,flange,postid):
        require(m.geom_type[g]==mj.mjtGeom.mjGEOM_BOX and
                close(d.geom_xmat[g].reshape(3,3)[:,2],[0,0,1]) and
                close(d.geom_xpos[g,:2],xy) and close(d.geom_xpos[g,2]-m.geom_size[g,2],level))
        level+=2*m.geom_size[g,2]
    allowed.add(frozenset((foot,floor)))
    if duo:
        direction=axes[:,1]*(1 if side=='left' else -1)
        chest=d.xpos[m.body('duo_head').id]
        require(m.geom_type[plate]==mj.mjtGeom.mjGEOM_CYLINDER and
                close(m.geom_size[plate,:2],[.057,.004]) and
                close(d.geom_xmat[plate].reshape(3,3)[:,2],direction) and
                close(plate_pos+direction*m.geom_size[plate,1],base) and
                close(chest+.070*direction,base) and close(chest-[0,0,.078],top))
        # Only the manufacturer's mounting face mates with the adapter.
        allowed.add(frozenset((plate,m.geom(side+'_link0_shell').id)))
    else:
        require(close(m.geom_size[plate,2],PLATE/2))
        if bridge:
            seat=_crossbar(m,d,side,root,plate,top)
            allowed.add(frozenset((plate,seat)))
        else:
            require(close(plate_pos-[0,0,PLATE/2],top) and
                    close(d.geom_xmat[postid].reshape(3,3),axes) and
                    np.all(m.geom_size[postid,:2]<=m.geom_size[plate,:2]+EPS))
            allowed.add(frozenset((plate,postid)))
    local=d.geom_xmat[bench].reshape(3,3).T@(base-d.geom_xpos[bench])
    setback=float((np.abs(local)-m.geom_size[bench])[:2].max())
    if setback<=EPS:raise ValueError(f'{side}: floor mount must be outside the table perimeter.')
    return dict(surface='floor',support=shared or 'post',height_m=height,
                base=[*base.tolist(),math.atan2(axes[1,0],axes[0,0])],setback_m=setback)


def _crossbar(m,d,side,root,plate,top):
    """Column → beam → cheek → braces → inclined seat → robot plate."""
    from .floor import TILT
    sign=1 if side=='right' else -1
    head=m.body('bridge_head').id
    shoulder=m.body('bridge_'+side).id
    def geom(name,kind,body):
        g=mj.mj_name2id(m,mj.mjtObj.mjOBJ_GEOM,name)
        if g<0 or m.geom_bodyid[g]!=body or m.geom_type[g]!=kind:
            raise ValueError('Missing crossbar fitting: '+name)
        return g
    def match(a,b):
        if not np.allclose(a,b,atol=EPS,rtol=0.):
            raise ValueError(side+': crossbar support must be continuous and flush with the tilted base.')
    box=mj.mjtGeom.mjGEOM_BOX
    beam=geom('beam',box,head)
    cheek=geom(side+'_cheek',box,head)
    seat=geom(side+'_seat',box,shoulder)
    mat=d.geom_xmat.reshape(-1,3,3)
    pos,size=d.geom_xpos,m.geom_size
    outward=sign*mat[beam,:,0]
    normal=outward*math.sin(TILT)+[0,0,math.cos(TILT)]
    match(mat[beam,:,2],[0,0,1])
    match(pos[beam]-[0,0,size[beam,2]],top)
    match(mat[beam],mat[cheek])
    match(pos[cheek],pos[beam]+outward*(size[beam,0]+size[cheek,0]))
    match(mat[seat,:,0],mat[beam,:,1])
    match(mat[seat,:,2],normal)
    match(mat[seat],d.xmat[root].reshape(3,3))
    match(pos[seat]+normal*(size[seat,2]+size[plate,2]),pos[plate])
    match(size[seat,:2],size[plate,:2]-.001)
    # Check the actual compiled support faces. MuJoCo centres and rotates
    # mesh vertices internally and stores them in single precision.
    for k in range(2):
        g=geom(side+'_brace'+str(k),mj.mjtGeom.mjGEOM_MESH,shoulder)
        mesh=m.geom_dataid[g]
        start=m.mesh_vertadr[mesh]
        vertices=m.mesh_vert[start:start+m.mesh_vertnum[mesh]] @ mat[g].T + pos[g]
        for block,axis,direction in ((cheek,0,sign),(seat,2,-1)):
            local=(vertices-pos[block]) @ mat[block]
            gap=direction*local[:,axis]-size[block,axis]
            face=local[np.abs(gap)<1e-6]
            if gap.min() < -1e-6 or len(face)!=4 or np.any(np.abs(face)>size[block]+1e-6):
                raise ValueError(side+': disconnected or embedded crossbar brace.')
    return seat


def validate(m, d, sides=('left','right'), *, hardware=None):
    """Call after setting the initial pose and mj_forward, before any integration.

    Returns mount details by arm or raises ValueError on an invalid start.
    Checks MuJoCo collision shapes, including fixed pairs that never appear
    in d.contact. Reachability and clearance throughout a motion are separate.
    """
    if not np.isfinite(d.qpos).all():
        raise ValueError('Nonfinite starting pose.')
    bench = m.geom('bench').id
    report = {}
    owners = np.zeros(m.nbody,dtype=int)
    allowed = set()
    for i,side in enumerate(sides,1):
        root = m.body(side+'_link0').id
        plate = m.geom(side+'_riser').id
        _adapter(m,d,root,plate,hardware[side]['arm'] if hardware else None)
        outside = _outside(m,d,bench,side,root,plate,owners,allowed)
        report[side] = outside or _footprint(m,d,bench,plate,root)
        if not outside:allowed.add(frozenset((plate,bench)))
        owners[root] = i
    # Names such as left_z_knob also occur on the probe instrument.
    # Robot ownership comes from the kinematic tree, not a name prefix.
    for i in range(1,m.nbody):
        if not owners[i]:
            owners[i] = owners[m.body_parentid[i]]
    owner = owners[m.geom_bodyid]
    def reject(a,b):
        raise ValueError(f'Initial collision: {m.geom(a).name} / {m.geom(b).name}.')
    for contact in d.contact:
        a,b = contact.geom
        if min(a,b)>=0 and contact.dist<=0 and (owner[a] or owner[b]):
            reject(a,b)

    # MuJoCo suppresses collisions between geoms welded to the world.
    # Check each fixed arm part against nearby obstacles independently
    # of the contact filter, using convex narrow-phase signed distances.
    solid = (m.geom_contype | m.geom_conaffinity)!=0
    fixed = m.body_weldid[m.geom_bodyid]==0
    rot = d.geom_xmat.reshape(-1,3,3)
    center = d.geom_xpos + np.einsum('nij,nj->ni',rot,m.geom_aabb[:,:3])
    radius = np.einsum('nij,nj->ni',np.abs(rot),m.geom_aabb[:,3:])
    for a in np.flatnonzero(solid & fixed & (owner!=0)):
        near = np.all(np.abs(center-center[a])<=radius+radius[a]+EPS,axis=1)
        for b in np.flatnonzero(solid & near & (owner!=owner[a])):
            if frozenset((a,b)) in allowed:
                continue
            if mj.mj_geomDistance(m,d,a,b,.001,None)<=EPS:
                reject(a,b)
    return report
