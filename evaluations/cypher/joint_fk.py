"""Robot-only geometry for the evaluator's offline forward-kinematics calculator."""
from functools import lru_cache


@lru_cache(maxsize=2)
def geometry(hand):
    """Express each hinge in neutral hand axes, relative to its parent hinge.

    No base placement, camera extrinsics, scene geometry or runtime MJData
    are inputs. The guest locates the kinematic chain from the observed wrist.
    """
    import mujoco as mj
    from robotics.workcells.embodiments import compose
    if hand not in ('sharpa','wuji'):
        raise ValueError('Expected Sharpa or Wuji')
    model = {}
    for side in ('left','right'):
        # Match native pad centroids: MuJoCo recenters visual mesh assets
        # slightly differently from the simplified portable contact hulls.
        xml,meta = compose('yam7',hand,side,visual=True)
        m = mj.MjModel.from_xml_string(xml)
        d = mj.MjData(m)
        d.qpos[:] = 0
        mj.mj_kinematics(m,d)
        ids = [m.joint(j).id for j in meta['arm_joints']+meta['hand_joints']]
        wrist = m.body('hand').id
        neutral = d.xmat[wrist].reshape(3,3).T
        lookup = {int(m.jnt_bodyid[j]): i for i,j in enumerate(ids)}
        assert len(lookup)==len(ids)==m.njnt and len(meta['arm_joints'])==7
        assert all(m.jnt_type[j]==mj.mjtJoint.mjJNT_HINGE for j in ids)

        def frame(body, point):
            while body and body not in lookup:
                body = int(m.body_parentid[body])
            parent = lookup.get(body,-1)
            origin = d.xanchor[ids[max(parent,0)]]
            return [parent, (1000*(neutral @ (point-origin))).tolist()]

        joints = []
        for i,j in enumerate(ids):
            base, delta = frame(int(m.body_parentid[m.jnt_bodyid[j]]),d.xanchor[j])
            assert base < i and (base==-1)==(i==0)
            joints.append([base,delta,(neutral @ d.xaxis[j]).tolist()])
        tcp = m.site('tcp').id
        points = {'wrist':frame(wrist,d.xpos[wrist]),'tcp':frame(m.site_bodyid[tcp],d.site_xpos[tcp])}
        assert points['wrist'][0]==6
        for digit in ('thumb','index','middle','ring','pinky'):
            g = m.geom('pad_'+digit).id
            points[digit] = frame(m.geom_bodyid[g],d.geom_xpos[g])
        model[side] = {'joints': joints,'points': points}
    return model


# Monty guest: values and elementary arithmetic only. A quaternion accumulates
# hinge rotations without multiplying matrices for every link. obs and model
# arrive as plain JSON objects. No simulator access or inverse solver.
PRELUDE = """
import math
_fk_origin = {}
def _fk_add(a,b):
    return [a[0]+b[0],a[1]+b[1],a[2]+b[2]]
def _fk_mul(a,b):
    w,x,y,z=a
    v,i,j,k=b
    return [w*v-x*i-y*j-z*k,w*i+x*v+y*k-z*j,
            w*j+y*v+z*i-x*k,w*k+z*v+x*j-y*i]
def _fk_rotate(a,b):
    w,x,y,z=a
    i,j,k=b
    u=2*(y*k-z*j)
    v=2*(z*i-x*k)
    t=2*(x*j-y*i)
    return [i+w*u+y*t-z*v,j+w*v+z*u-x*t,k+w*t+x*v-y*u]
def _fk_linear(R,b):
    x,y,z=b
    return [a[0]*x+a[1]*y+a[2]*z for a in R]
def _fk_chain(spec,q,count):
    pos=[]
    rot=[]
    for i in range(count):
        parent,offset,axis=spec['joints'][i]
        angle=q[i]*0.5
        s=math.sin(angle)
        turn=[math.cos(angle),axis[0]*s,axis[1]*s,axis[2]*s]
        if parent<0:
            pos.append([0,0,0])
            rot.append(turn)
        else:
            pos.append(_fk_add(pos[parent],_fk_rotate(rot[parent],offset)))
            rot.append(_fk_mul(rot[parent],turn))
    return pos,rot
def _fk_point(pos,rot,endpoint):
    parent,offset=endpoint
    return _fk_add(pos[parent],_fk_rotate(rot[parent],offset))
def fk(side,q,axes=False):
    spec=model[side]
    if len(q)!=len(spec['joints']):
        raise ValueError('Supply one angle for each arm and hand joint')
    if side not in _fk_origin:
        seen=obs[side]
        pos,rot=_fk_chain(spec,seen['q_rad'],7)
        palm=_fk_point(pos,rot,spec['points']['wrist'])
        R=[_fk_rotate(rot[6],row) for row in seen['hand_R']]
        delta=_fk_linear(R,palm)
        p=seen['points_mm']['wrist']
        _fk_origin[side]=([p[0]-delta[0],p[1]-delta[1],p[2]-delta[2]],R)
    base,R=_fk_origin[side]
    pos,rot=_fk_chain(spec,q,len(q))
    points={}
    for name,endpoint in spec['points'].items():
        points[name]=_fk_add(base,_fk_linear(R,_fk_point(pos,rot,endpoint)))
    points['pinch']=[v*0.5 for v in _fk_add(points['thumb'],points['index'])]
    w,x,y,z=rot[6]
    hand=[_fk_rotate([w,-x,-y,-z],row) for row in R]
    result={'points_mm':points,'hand_R':hand}
    if axes:
        result['joint_origins_mm']=[_fk_add(base,_fk_linear(R,p)) for p in pos]
        result['joint_axes']=[_fk_linear(R,_fk_rotate(rot[i],spec['joints'][i][2])) for i in range(len(q))]
    return result
"""
