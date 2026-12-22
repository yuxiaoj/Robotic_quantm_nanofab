"""Snapshot meshes and measured poses shared by the web inspector and Cycles."""
import base64
import gzip
import json
import math
from pathlib import Path

import mujoco as mj
import numpy as np

from .cell import author
from . import process_demo
from physical_em import FAMILIES


def vector(a):
    return a.astype(float).round(8).tolist()


def binary(array, dtype):
    return base64.b64encode(array.astype(dtype).tobytes()).decode("ascii")


def save(file, data):
    file = Path(file)
    file.parent.mkdir(parents=True,exist_ok=True)
    if file.suffix==".gz":
        with gzip.open(file,"wt",compresslevel=6) as f:
            json.dump(data,f,separators=(",",":"),allow_nan=False)
    else:
        file.write_text(json.dumps(data,separators=(",",":"),allow_nan=False))


def reflectance(name, opacity, metallic, roughness):
    key = name.lower().replace(" ","_")
    if "amberglass" in key:
        return (.0,.085,.79)
    if "wet/water" in key or "wet/fluid" in key:
        return (.0,.07,.87)
    if opacity<.89 or "glassware" in key:
        return (.0,.018,.985)
    if "sample_surface" in key or "si_polished" in key or "silicon" in key:
        return (.84,.135,0.)
    if "anodized" in key or "graphite" in key:
        return (.61,.37,0.)
    if "polish" in key or "chrome" in key:
        return (.96,.19,0.)
    if any(x in key for x in ("shirt","peek","tool_soft","rubber","ptfe","vinyl","paper")):
        return (.02,.52,0.)
    if any(x in key for x in ("stainless","titanium","steel","silver","alu","brushed","machin",
                              "gold","spigot","alloy","brass","satin","metal","newport")):
        return (.87,.32,0.)
    return (max(.04,metallic),roughness if roughness>.01 else .36,0.)


def body_frame(c,*,moving_only=False, instruments=None,monitor=None):
    m,d=c.m,c.d
    mj.mj_kinematics(m,d)
    rows={}
    for i in range(m.nbody):
        if moving_only and (not m.body_rootid[i] or not m.body_weldid[i]):
            continue
        rows[i]=vector(np.r_[d.xpos[i],d.xquat[i]])
    data=dict(time=round(d.time,3),pose=rows)
    if c.task.startswith("fab."):
        from furnished_lab.cleanrooms import readouts
        data["digits"] = readouts(m, monitor or c.monitor)
    elif c.task == "probe.measure":
        data["digits"] = (monitor or c.monitor).panels()
        data["probe"] = instruments
        return data
    if instruments:
        data["liquid"]=instruments
    return data


def export_mesh(m, index, custom):
    first = m.mesh_vertadr[index]
    verts = m.mesh_vert[first:first+m.mesh_vertnum[index]]
    first = m.mesh_faceadr[index]
    region = slice(first,first+m.mesh_facenum[index])
    faces = m.mesh_face[region]
    fields = {}
    # Triangle corners need not share a UV or normal at a seam.
    for key, enabled, data, start, corners in (
            ("uv", True, m.mesh_texcoord, m.mesh_texcoordadr[index], m.mesh_facetexcoord),
            ("normals", custom, m.mesh_normal, m.mesh_normaladr[index], m.mesh_facenormal)):
        if enabled and start>=0:
            fields[key] = data[start:], corners[region]
    if any(not np.array_equal(ids,faces) for values,ids in fields.values()):
        indices = np.stack([faces.ravel(),*(ids.ravel() for values,ids in fields.values())],axis=1)
        unique, inverse = np.unique(indices, axis=0, return_inverse=True)
        faces = inverse.reshape(-1,3)
        verts = verts[unique[:,0]]
        result = {key:binary(values[unique[:,i]],"<f4")
                  for i,(key,(values,_)) in enumerate(fields.items(),1)}
    else:
        result = {key:binary(values[:len(verts)],"<f4") for key,(values,_) in fields.items()}
    return dict(result,verts=binary(verts,"<f4"),faces=binary(faces,"<i4"))


def landscape(c):
    m,d=c.m,c.d
    meshes,materials,textures,solids={},{},{},[]
    for mat in c.root.findall("asset/material[@texture]"):
        name=mat.get("texture")
        png=c.root.find(f"asset/texture[@name='{name}']")
        if png is not None and png.get("file"):
            textures[mat.get("name")]=dict(
                file=base64.b64encode(Path(png.get("file")).read_bytes()).decode("ascii"),
                alpha=png.get("nchannel")=="4",
                repeat=list(map(float,mat.get("texrepeat","1 1").split())))
    for i in range(m.ngeom):
        if m.geom_group[i]>2:
            continue
        g=m.geom(i)
        name=g.name or f"geom.{i}"
        kind=mj.mjtGeom(int(g.type[0])).name.split("_")[-1].lower()
        mat_id=m.geom_matid[i]
        matname = m.mat(int(mat_id)).name if mat_id>=0 else ""
        color = g.rgba
        if mat_id>=0 and np.allclose(color,[.5,.5,.5,1]):
            color=m.mat_rgba[mat_id]
        if name.startswith("indicator/"):
            color=m.mat_rgba[mat_id]
        fluid=name.startswith("wet/fluid")
        if color[3]<=0 and not fluid:
            continue
        spec=reflectance(matname+"/"+name,color[3], m.mat_metallic[mat_id] if mat_id>=0 else 0,
                         m.mat_roughness[mat_id] if mat_id>=0 else 0)
        if matname.startswith("scene/"):
            transmission = min(1.,(1.-float(color[3]))/.76) if color[3]<.95 else 0.
            spec = m.mat_metallic[mat_id], m.mat_roughness[mat_id], transmission
        finish = (matname or "finish")+"-"+"".join(f"{int(v*255):02x}" for v in color)
        if name.startswith("luminaire") or name in ("sample_surface","epoxy_floor"):
            finish=name
        elif not matname:
            finish+=str(round(spec[0],2))
        if finish not in materials:
            materials[finish]=dict(color=vector(color),metal=float(spec[0]),rough=float(spec[1]),
                                   transmit=float(spec[2]),base=matname,
                                   decal=textures.get(matname,{}).get("alpha",False),
                                   glow=float(m.mat_emission[mat_id]) if mat_id>=0 else 0)
        obj=dict(name=name,shape=kind,body=int(g.bodyid[0]),material=finish,
                 position=vector(g.pos),quaternion=vector(g.quat),size=vector(g.size))
        mount = m.body(obj["body"]).name
        if mount.startswith("scene/shell/"):
            obj["shell"] = mount.split("/")[2]
        if obj["body"] == 0 and g.pos[2] > 2.91 and not name.startswith("band"):
            obj["shell"] = "roof"
        if kind=="mesh":
            mid=int(g.dataid[0])
            obj["mesh"]=mid
            if mid not in meshes:
                meshes[mid] = export_mesh(m,mid,custom=matname.startswith("scene/"))
        if kind=="capsule" and "/wire/" in name:
            # Each joint lies at the start of its link. The last endpoint
            # is twice the midpoint in link-local coordinates.
            obj["wire"] = name.split("/wire/")[0]
        solids.append(obj)
    body_names=[m.body(i).name for i in range(m.nbody)]
    robot=m.body("chassis").id
    custom=process_demo if c.task.startswith("fab.") else author(c.task)
    shots=custom.shots(m,d,c.task,c.seed)
    if c.task.split(".")[0] in FAMILIES:
        from physical_em import room as views
    else:
        from furnished_lab import views
    shots.update(views.shots(c.task,c.seed))
    # Static station views omit the robot so it cannot occlude small workpieces.
    for shot in shots.values():
        shot["hide_robot"]=True
    posed=d.body("chassis")
    xy=posed.xpos[:2]
    pivot=np.array([*xy,.85])
    offset=(1.20,1.86,.82) if c.task.startswith("fab.") else ((1.84 if c.seed==0 else -1.84),-1.35,.76)
    shots["robot"]=process_demo.shot("Mobile YAM-7 Duo",pivot+offset,pivot,25)
    if c.task.startswith("fab."):
        shots["plan"]=dict(process_demo.shot("Room cutaway",(-12.6,6.54,12.90),
                                              (-.32,-1.56,1.20),47),cut=["west","north","roof"])
        shots["drive"]=process_demo.shot("Four-wheel base",pivot+[.98,.79,-.54],
                                         pivot+[0,0,-.56],43)
    views.composition(shots,c.task,c.seed,pivot)
    return dict(task=c.task,seed=c.seed,robots=np.flatnonzero(m.body_rootid==robot).tolist(),
                bodies=body_names,solids=solids,materials=materials,meshes=meshes,textures=textures,
                shots=shots,panorama=views.panorama(c.task),
                start=body_frame(c,instruments=c.frame().get("instruments")))
