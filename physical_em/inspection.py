"""Contact reports for offline inspection. These fields are private during trials."""
import mujoco as mj
import numpy as np


def task_geoms(m):
    """Identify the instrument, workpieces and tools inside the furnished room."""
    chassis = m.body("chassis").id
    return {i for i, body in enumerate(m.geom_bodyid)
            if m.body_rootid[body] != chassis
            and (not m.body(int(body)).name.startswith("scene/") or
                 m.body(int(body)).name.startswith("scene/sem/"))
            and (m.geom_contype[i] or m.geom_conaffinity[i])
            and m.geom_type[i] != mj.mjtGeom.mjGEOM_PLANE}


def contact_pairs(cell, selected):
    """Sum normal and tangential magnitudes at the last solved contact manifold."""
    m, d = cell.m, cell.d
    wrench = np.empty(6)
    pairs = {}
    for i,contact in enumerate(d.contact):
        a,b = map(int,contact.geom)
        if (a not in selected and b not in selected) or contact.efc_address<0:
            continue
        mj.mj_contactForce(m,d,i,wrench)
        if wrench[0] <= 0:
            continue
        names = tuple(m.body(int(m.geom_bodyid[g])).name or m.geom(g).name for g in (a,b))
        key = (*sorted(names),float(contact.friction[0]))
        metrics = pairs.setdefault(key, [0.,0.,0.])
        metrics[0] += wrench[0]
        metrics[1] += np.linalg.norm(wrench[1:3])
        metrics[2] = max(metrics[2],-contact.dist*1e3)
    return [dict(bodies=[a,b],mu=mu,normal_N=round(fn,8),shear_N=round(ft,8),
                 overlap_mm=round(overlap,6)) for (a,b,mu),(fn,ft,overlap) in pairs.items()]


def collision_shapes(m, doc):
    """Use the convex hull for contact meshes, including their local frames."""
    from mobile_lab.visuals import vector, binary
    from scipy.spatial import ConvexHull
    hulls = {}
    shapes = []
    for i in sorted(task_geoms(m)):
        g = m.geom(i)
        kind = mj.mjtGeom(int(g.type[0])).name.removeprefix("mjGEOM_").lower()
        shape = dict(name=g.name or f"geom.{i}",shape=kind,body=int(g.bodyid[0]),
                     position=vector(g.pos),quaternion=vector(g.quat),size=vector(g.size),
                     friction=vector(g.friction),priority=int(g.priority[0]),condim=int(g.condim[0]))
        if kind=="mesh":
            mesh = int(g.dataid[0])
            if mesh not in hulls:
                first = m.mesh_vertadr[mesh]
                points = m.mesh_vert[first:first+m.mesh_vertnum[mesh]]
                hull = ConvexHull(points)
                faces = hull.simplices.copy()
                a,b,c = points[faces].transpose(1,0,2)
                flipped = (np.cross(b-a,c-a)*hull.equations[:,:3]).sum(axis=1)<0
                faces[flipped] = faces[flipped,::-1]
                hulls[mesh] = m.nmesh+len(hulls)
                doc["meshes"][hulls[mesh]] = dict(verts=binary(points,"<f4"),faces=binary(faces,"<i4"))
            shape["mesh"] = hulls[mesh]
        shapes.append(shape)
    return shapes
