"""Compose room furniture, loose equipment and cables with a native MJCF.

A cable is a chain of finite-mass capsules with two bending axes per joint.
Sockets constrain the end point or also the orientation of a molded boot.
"""
from dataclasses import replace
import math
from pathlib import Path
import xml.etree.ElementTree as ET

import mujoco as mj
import numpy as np

from .geometry import bend_axes, cable_path, surface
from .scene import rotation

# These two bits are above the contact masks used by the instruments.
OBJECT = 1 << 26
WIRE = 1 << 27
ALL = (1 << 30) - 1
PREFIX = "room/"
CABLE = "cable/"


def numbers(x):
    return " ".join(f"{v:.10g}" for v in np.ravel(x))


def quaternion(matrix):
    q = np.empty(4)
    mj.mju_mat2Quat(q, matrix.ravel())
    return q


def section(xml, tag):
    found = xml.find(tag)
    return ET.SubElement(xml, tag) if found is None else found


def name_of(parent):
    if parent is None or parent == "world":
        return "world"
    if parent.startswith("@"):
        return parent[1:]
    return PREFIX + parent


def prune_visuals(root, room, visual):
    for parent in root.findall("worldbody") + list(root.iter("body")):
        for g in parent.findall("geom"):
            if g.get("name") == "bench":
                # Floor-stand validation uses this datum even when a room
                # supplies the worktop contact shapes separately.
                continue
            if g.get("name","").startswith(("seg1_", "seg2_", "seg3_", "seg4_", "receiver_level")):
                # The hotplates and dispenser drive these displays even in
                # stripped physics episodes.
                continue
            if g.get("name") in room.hide_geoms or (
                not visual and ("visual" in g.get("class","") or
                                g.get("contype")==g.get("conaffinity")=="0")
            ):
                parent.remove(g)
    asset=root.find("asset")
    if asset is None:
        return
    used={g.get("mesh") for g in root.iter("geom")}
    for mesh in asset.findall("mesh"):
        file=mesh.get("file","")
        if mesh.get("name",Path(file).stem) not in used:
            asset.remove(mesh)
        elif visual and Path(file).name in room.trim_mesh:
            from .mesh_filter import filter_obj
            source=Path(root.find("compiler").get("meshdir",""))/file
            mesh.set("file",str(filter_obj(source,room.trim_mesh[Path(file).name])))


def inertia(node, body):
    """Volume-weighted compound centre of mass and tensor of the colliders."""
    masses, positions, tensors = [], [], []
    for p in body.parts:
        if not p.collide:
            continue
        size = np.asarray(p.size)
        if p.kind == "box":
            volume = np.prod(size)
            v = size*size/12
        elif p.kind == "ellipsoid":
            volume = 4*math.pi*np.prod(size)/3
            v = size*size/5
        elif p.kind == "cylinder":
            a,h = size
            volume = math.pi*a*a*h
            v = np.array([a*a/4,a*a/4,h*h/12])
        else:
            raise ValueError(f"Missing inertia for {p.kind}")
        R = rotation(p.rot)
        masses.append(volume)
        positions.append(p.pos)
        tensors.append((R*v) @ R.T)
    if not masses:
        raise ValueError(f"Movable object {body.name} needs a collision shape")
    m = body.mass*np.asarray(masses)/sum(masses)
    center = m @ positions / body.mass
    offsets = np.asarray(positions) - center
    moment = np.einsum("i,ijk->jk",m,tensors) + (offsets.T*m) @ offsets
    I = np.trace(moment)*np.eye(3) - moment
    # The diagonal form avoids the compiler's absolute tolerance on tiny tools.
    values,R = np.linalg.eigh(I)
    if np.linalg.det(R)<0:
        R[:,0]*=-1
    ET.SubElement(node,"inertial", pos=numbers(center),quat=numbers(quaternion(R)),
                  mass=numbers(body.mass),diaginertia=numbers(np.maximum(1e-13,values)))


def material(asset, name, mat, visual):
    texture = {}
    if visual and mat.style.startswith(("display_", "decal_")):
        from .screens import SCREEN_DIR
        tag = PREFIX + name
        ET.SubElement(asset, "texture", name=tag, type="2d", vflip="true",
                      file=str(SCREEN_DIR / (mat.style+".png")))
        if mat.style.startswith("display_"):
            ET.SubElement(asset, "material", name=tag, texture=tag, rgba="1 1 1 1",
                          emission=".51", specular=".065", shininess=".9")
            return
        texture["texture"] = tag
    opacity = 1-.76*mat.transmission
    ET.SubElement(asset, "material", name=PREFIX+name, rgba=numbers((*mat.rgb,opacity)), **texture,
                  metallic=numbers(mat.metal), roughness=numbers(mat.rough),
                  specular=numbers(.10+.55*mat.metal),shininess=numbers((1.-mat.rough)**2),
                  emission=numbers(min(.95,mat.emission)))


def mesh_asset(asset, name, vertices, polygons, normals, uv=None):
    triangles = [(f[0], f[j], f[j+1]) for f in polygons for j in range(1,len(f)-1)]
    mesh = ET.SubElement(asset, "mesh", name=name, vertex=numbers(vertices),
                         face=numbers(triangles), inertia="shell")
    if normals is not None:
        mesh.set("normal", numbers(normals))
    if uv is not None:
        mesh.set("texcoord", numbers(uv))


def shared_mesh(asset, cache, shape):
    """Reuse local surfaces for screws, rings, keys and rounded housings."""
    data = tuple(map(tuple,shape.data)) if shape.kind=="lathe" else shape.data
    sides = min(shape.n,32)
    key = shape.kind, shape.size, shape.bevel, sides, data
    if key not in cache:
        local = replace(shape, pos=(0.,0.,0.), rot=(0.,0.,0.), n=sides)
        name = f"{PREFIX}surface/{len(cache)}"
        mesh_asset(asset, name, *surface(local))
        cache[key] = name
    return cache[key]


def shape_geom(asset, node, body, p, name, visual, cache=None):
    if p.kind in ("text","readout") or not (p.collide or (visual and p.mat)):
        return
    attrs = dict(name=name, type=p.kind, pos=numbers(p.pos),quat=numbers(quaternion(rotation(p.rot))))
    display = p.mat and p.mat.startswith("display_")
    # Retain the authored taper and edge highlights at wrist-camera distances.
    # Very small rounds stay analytic. The desk has its own UV-mapped finish.
    rounded = (p.kind in ("box","cylinder") and (p.bevel>=.0003 or p.data)
               and not display and name!="room/desk/0")
    if visual and p.mat and cache is not None and (rounded or p.kind=="lathe"):
        if p.collide:
            # Use the original primitive for contacts, ray obstruction and
            # the inertia calculation. The shell is visible to RGB and depth.
            shape_geom(asset,node,body,replace(p,mat=None),name,False)
            attrs["name"] += "/shell"
            p = replace(p,collide=False)
        attrs.update(type="mesh", mesh=shared_mesh(asset,cache,p))
    elif p.kind in ("cylinder","box","ellipsoid") and not display:
        scaled = {"cylinder": (1.,.5), "box": .5, "ellipsoid": 1.}
        attrs["size"] = numbers(np.asarray(p.size)*scaled[p.kind])
    else:
        vertices,polygons,normals = surface(p,simple=True)
        if not len(polygons):
            return
        uv = p.uv
        if uv is None and display:
            xz=vertices[:,[0,2]]
            uv = (xz-xz.min(axis=0))/np.ptp(xz,axis=0)
        mesh_asset(asset,name,vertices,polygons,normals,uv)
        attrs.update(type="mesh",mesh=name,pos="0 0 0",quat="1 0 0 0")
    if p.mat:
        attrs["material"] = PREFIX+p.mat
    attrs["group"]="2" if p.mat else "3"
    if p.collide:
        attrs.update(contype=str(OBJECT),conaffinity=str(ALL),condim="3",
                     friction=numbers((body.friction,.0005,.00001)),
                     solref=".005 1",solimp=".98 .998 .0003")
    else:
        attrs.update(contype="0", conaffinity="0")
    ET.SubElement(node,"geom", mass="0", **attrs)


def add_body(asset, nodes, poses, body, visual, cache, shells=None):
    name=PREFIX+body.name
    parent=name_of(body.parent)
    origin, axes = poses[parent]
    R=rotation(body.rot)
    q=quaternion(R)
    node=ET.SubElement(nodes[parent],"body",name=name,pos=numbers(body.pos),quat=numbers(q))
    nodes[name]=node
    poses[name]=(origin+axes @ body.pos, axes @ R)
    qpos=[]
    if body.mass:
        if body.joint:
            attrs={k:v if isinstance(v,str) else numbers(v) for k,v in body.joint.items()}
            attrs.setdefault("limited","true")
            ET.SubElement(node,"joint",name=name,**attrs)
            qpos=[1., 0., 0., 0.] if attrs.get("type") == "ball" else [0.]
        elif not body.terminal:
            ET.SubElement(node,"freejoint",name=name)
            qpos=[*body.pos,*q]
        inertia(node,body)
    combined = shells.group(asset, node, body) if shells else ()
    for i, p in enumerate(body.parts):
        if i in combined:
            p = replace(p, mat=None)
        shape_geom(asset,node,body,p,f"{name}/{i}",visual,cache)
    return qpos


def bend_frame(a, b, angles):
    """Express a two-axis pivot in its loaded reset frame.

    MuJoCo applies the first rotation around a, then a local rotation
    around b. In the loaded frame, undo the second turn on the first
    axis. This preserves both angular displacements and spring torques
    through mj_resetData and standalone MJCF import.
    """
    qa, qb, loaded = np.empty((3, 4))
    mj.mju_axisAngle2Quat(qa, a, angles[0])
    mj.mju_axisAngle2Quat(qb, b, angles[1])
    mj.mju_mulQuat(loaded, qa, qb)
    qb[1:] *= -1
    local = np.empty(3)
    mj.mju_rotVecQuat(local, a, qb)
    return loaded, local


def cable_nodes(cable, world, nodes, poses, equality, contact, dt, optical, plugs,
                loaded=None, chains=None):
    prefix = CABLE+cable.name+"/"
    path = cable_path(cable)
    r = cable.radius
    linear_density = 1500*math.pi*r*r
    # Schematics define sockets, slack and which side of a support the
    # wire passes. A signal cable's bending springs seek a straight jacket.
    # Metal conduit and formed pressure lines retain some manufactured set.
    formed = cable.ribbed or r > .008
    EI = (.00115 if formed else .00037) * (r/.003)**3.35 * cable.stiffness
    node = world
    qpos = []
    points = np.diff(path,axis=0)
    lengths = np.linalg.norm(points,axis=1)
    arc = np.r_[0.,lengths.cumsum()]
    links=[]
    for i, vec in enumerate(points):
        name=prefix+str(i)
        length=lengths[i]
        if length<=1e-7:
            raise ValueError(f"Zero-length segment: {name}")
        pos=points[i-1] if i else path[0]
        node=ET.SubElement(node,"body",name=name,pos=numbers(pos))
        links.append(node)
        mass=linear_density*length
        pitch = .5*(length + lengths[i-1]) if i else length
        bend = EI / pitch
        if i and cable.boot_step:
            # The overmould reinforces the cord close to the ferrule. Ease
            # into the free jacket over eight diameters. Keep this on the
            # chain so an unplugged connector retains its strain relief.
            left = arc[i] if cable.lock_start else math.inf
            right = arc[-1]-arc[i] if cable.lock_end else math.inf
            bend *= 1. + 3.*max(0.,1.-min(left,right)/(16*r))**2
        armature=.12*mass*length**2 + bend*(1.7*dt)**2
        if i==0:
            ET.SubElement(node,"freejoint",name=name)
            pose = loaded[:7] if loaded is not None else [*path[0],1.,0.,0.,0.]
            node.set("pos",numbers(pose[:3]))
            node.set("quat",numbers(pose[3:]))
            qpos.extend(pose)
        else:
            damping=1.45*math.sqrt(bend*(armature+.33*mass*length**2))
            # Viscous bending in the jacket or bellows. Scaling with EI/pitch
            # gives the same material response across different link sizes.
            damping += bend*cable.bend_loss_s
            a,b,angle = bend_axes(points[i-1]/lengths[i-1],vec/length)
            angles = (0.,0.) if loaded is None else loaded[len(qpos):len(qpos)+2]
            if loaded is not None:
                quat,a = bend_frame(a,b,angles)
                node.set("quat",numbers(quat))
            turn = angle * (.24 if formed else 1.)
            for key, axis, ref, spring in ((name,a,angles[0],turn),(name+"/side",b,angles[1],0.)):
                ET.SubElement(node,"joint",name=key,type="hinge",axis=numbers(axis),
                              ref=numbers(ref),springref=numbers(spring),stiffness=numbers(bend),
                              armature=numbers(armature),damping=numbers(damping))
            qpos.extend(angles)
        transverse=mass*(length**2/12+r*r*.25)
        ax=mass*r*r*.5
        # Give a floating link a small finite rotational inertia around its axis.
        if i==0:
            ax+=armature
            transverse+=armature
        q=np.empty(4)
        mj.mju_quatZ2Vec(q,vec/length)
        ET.SubElement(node,"inertial",mass=numbers(mass),pos=numbers(vec*.5),quat=numbers(q),
                      diaginertia=numbers((transverse,transverse,ax)))
        # The optical slabs have a long contact time constant. Use the jacket
        # response there so submillimetre fibres stay on top of the metal.
        ET.SubElement(node,"geom",name=name,type="capsule",size=numbers(r),
                      material=PREFIX+cable.mat,fromto=numbers([0.,0.,0.,*vec]),group="2",
                      contype=str(WIRE),conaffinity=str(ALL),condim="3",
                      friction=".4 .0004 .00001",priority="1" if optical else "0",
                      solref=".004 1" if optical else ".006 1",solimp=".95 .995 .0004")

    for side, index, socket, local in (("start",0,cable.start,(0.,0.,0.)),
                                       ("end",-1,cable.end,points[-1])):
        key = prefix+side
        ET.SubElement(links[index],"site",name=key,pos=numbers(local),group="5",size=".001")
        parent = name_of(socket)
        locked = cable.lock_start if index==0 else cable.lock_end
        plug = plugs.get((cable.name, side))
        if plug:
            origin, axes = poses[plug]
            if (socket is not None and not locked) or np.linalg.norm(origin-path[index]) > 1e-6:
                raise ValueError(f"{plug} must align with terminal {key}")
            # The reference link is world aligned. Attach the casing here
            # so it can hit the panel after release or weigh down a free end.
            hardware = nodes[plug]
            if optical:
                # Use the jacket's short contact time on thin baffles and
                # slab edges to keep a falling plug from sinking into them.
                for geom in hardware.findall(f"geom[@contype='{OBJECT}']"):
                    geom.set("priority", "1")
                    geom.set("solref", ".004 1")
            nodes[parent].remove(hardware)
            hardware.set("pos", numbers(local))
            hardware.set("quat", numbers(quaternion(axes)))
            links[index].append(hardware)
        if socket is None:
            continue
        origin,axes=poses[parent]
        target=axes.T @ (path[index]-origin)
        ET.SubElement(nodes[parent],"site",name=key+"-socket",pos=numbers(target),
                      quat=numbers(quaternion(axes.T)),group="5",size=".001")
        joint = ET.SubElement(equality,"weld" if locked else "connect",
                              name=key,site1=key,site2=key+"-socket",
                              solref=".004 1",solimp=".995 .999 .0001")
        if locked:
            # A miniature connector must hold its tangent against the
            # weight of the entire free span. Scaling by the segment
            # length allows the first link to fold back over the plug.
            joint.set("torquescale","0.8")
        if not plug and parent!="world":
            ET.SubElement(contact,"exclude",body1=parent,body2=links[index].get("name"))
    if chains is not None:
        chains[cable.name] = links,points
    return qpos


def fit_worktop(world, room):
    """Keep the bench name and masks used in native grading, and open up the floor."""
    if not room.desk:
        return
    mast = world.find("body[@name='overhead_mount']")
    if mast is not None:
        # The workcell's default camera sits above this room's ceiling.
        # Seat its known 212 mm mounting flange against the actual tile.
        x,y,_ = np.fromstring(mast.get("pos"),sep=" ")
        mast.set("pos",numbers((x,y,room.ceiling+.001-.212)))
    x0,x1,y0,y1=room.desk
    top=world.find("geom[@name='bench']")
    worktable=world.find("body[@name='worktable']")
    if worktable is not None:
        top=worktable.find("geom[@name='bench']")
        if top is not None:
            worktable.remove(top)
            world.append(top)
        world.remove(worktable)
    if top is None:
        raise ValueError("Missing worktop in "+room.name)
    top.attrib.update(type="box",pos=numbers(((x0+x1)/2,(y0+y1)/2,-.019)),
                      size=numbers(((x1-x0)/2,(y1-y0)/2,.018)),group="3")
    for g in world.findall("geom"):
        name = g.get("name","")
        if name=="lab_floor":
            # Mount checks use the floor plane and its origin as a datum.
            # Room props and arms also use this contact plane.
            # The room's tile finish supplies its appearance in both camera modes.
            g.set("group","5")
        elif name.startswith(("bench_leg","bench_frame","bench_foot")):
            world.remove(g)


def add_views(world, root, room, *, visual=False):
    main=room.cameras.get("overview")
    if main:
        section(root,"statistic").attrib.update(center=numbers(main.target),extent="2.4")
    vis=section(root,"visual")
    section(vis,"global").attrib.update(offwidth="1600",offheight="1200")
    section(vis,"map").attrib.update(znear=".002",zfar="12")
    ambient = ".37 .36 .35" if room.optical else ".49 .48 .46"
    section(vis,"headlight").attrib.update(ambient=ambient,diffuse=".09 .095 .10",
                                           specular=".075 .08 .085")
    # Offscreen multisampling resolves depth at a subpixel location.
    # Use pixel centres to match the robot cameras' deprojection.
    section(vis,"quality").attrib.update(shadowsize="4096", offsamples="0")
    for name,camera in room.cameras.items():
        z=np.subtract(camera.eye,camera.target,dtype=float)
        z/=np.linalg.norm(z)
        up=(0,1,0) if abs(z[2])>.999 else (0,0,1)
        x=np.cross(up,z)
        x/=np.linalg.norm(x)
        y=np.cross(z,x)
        c,s = math.cos(camera.roll),math.sin(camera.roll)
        x,y = c*x + s*y, c*y - s*x
        fov=2*math.degrees(math.atan(18./(camera.aspect*camera.lens)))
        ET.SubElement(world,"camera",name=PREFIX+name,pos=numbers(camera.eye),
                      xyaxes=numbers([*x,*y]),fovy=numbers(fov))
    # A shadow source inside the ceiling lights the bench. An unshadowed
    # opposing source approximates indirect illumination from the walls.
    for light in world.findall("light"):
        world.remove(light)
    x,y,_ = main.target
    key = ET.SubElement(world,"light",pos=numbers((x+.47,y-.83,room.ceiling-.07)),
                  dir="-.24 .45 -1", cutoff="82",exponent="1.2",diffuse=".37 .37 .36",
                  specular=".31 .30 .29",castshadow="true")
    fill = ET.SubElement(world,"light",pos=numbers((x-.8,y+.38,room.ceiling-.07)),
                  dir=".52 -.27 -1",directional="true",diffuse=".21 .23 .255",
                  specular=".17 .18 .20",castshadow="false")
    if visual and room.desk:
        from .native_finish import bench_lights
        bench_lights(world, vis.find("headlight"), key, fill)
    if room.optical:
        # The rack shades much of the optical table. Its two under-shelf
        # strips give contact shadows on the meter, leads and post mounts.
        for pos, _, color, _ in room.lights:
            if pos[2] < 1.:
                diffuse = numbers((.38 if visual else .43)*np.asarray(color))
                specular = numbers((.64 if visual else .43)*np.asarray(color))
                ET.SubElement(world,"light", pos=numbers(pos),dir="0 0 -1",cutoff="70",
                              attenuation="1 0 1.7",diffuse=diffuse,specular=specular,
                              exponent="1.2",castshadow="true")
        if room.name.startswith("atto-"):
            # Illuminate the sample unit and the vacuum cart beyond it.
            ET.SubElement(world,"light",pos="4.74 .48 1.85",dir="0 0 -1", cutoff="72",
                          attenuation="1 0 .35", diffuse=".56 .525 .48",
                          specular=".9 .84 .77" if visual else ".61 .57 .52",
                          exponent="1.2",castshadow="true")
        if visual:
            from .optical_raster import light_table
            light_table(room, world, vis.find("headlight"), key, fill)


def make_xml(room, instrument_xml, *, visual, assets=None):
    """Append room DOFs after the native joints, preserving keyframes and IDs."""
    root = ET.fromstring(instrument_xml)
    add_room(room, root, visual=visual, assets=assets)
    return ET.tostring(root, encoding="unicode")


def add_room(room, root, *, visual, assets=None, shells=None):
    """Extend a native MJCF tree in place before finalizing its contact pairs."""
    world = section(root,"worldbody")
    section(root,"compiler").set("fusestatic","false")
    root.set("model","lab_"+room.name)
    option=section(root,"option")
    option.set("jacobian","sparse")
    if room.name in ("bonder","transfer"):
        # MuJoCo scales stopping error by DOF count and mean inertia. With
        # equipment and cables in the solve, the native tolerance can lift
        # the chip a fraction of a micron during loading or wedge contact.
        option.set("tolerance", "1e-13")
    dt=float(option.get("timestep",".002"))
    if room.optical:
        from .optical import prepare_contacts
        prepare_contacts(root,room.name)
    prune_visuals(root,room,visual)
    fit_worktop(world,room)
    if room.name == "transfer" and "armored_fiber_end_plug" in room.bodies:
        # The original sliding head includes its rigid ferrule. Split its
        # mass off onto the guide, retaining the existing counterweight.
        head = world.find(".//body[@name='scope_focus']")
        load = head.find("inertial")
        total = float(load.get("mass"))
        bare = total - room.bodies["armored_fiber_end_plug"].mass
        load.set("mass", numbers(bare))
        head.set("gravcomp", numbers(float(head.get("gravcomp", "0")) * total / bare))
    # Reference transforms determine both sockets' offsets on the original instrument.
    native=mj.MjModel.from_xml_string(ET.tostring(root,encoding="unicode"),assets=assets)
    data=mj.MjData(native)
    if native.nkey:
        mj.mj_resetDataKeyframe(native,data,0)
    mj.mj_kinematics(native,data)
    nodes={b.get("name"):b for b in world.iter("body")}
    nodes["world"]=world
    poses={native.body(i).name:(p.copy(),R.reshape(3,3).copy())
           for i,(p,R) in enumerate(zip(data.xpos,data.xmat))}
    poses["world"]=(np.zeros(3),np.eye(3))
    del data,native

    asset,eq,con=(section(root,t) for t in ("asset","equality","contact"))
    if visual:
        from .screens import create_decals, create_displays
        create_displays(room)
        create_decals(room)
    for name, spec in room.materials.items():
        material(asset,name,spec,visual)
    qextra=[]
    surfaces = {}
    for b in room.bodies.values():
        qextra.extend(add_body(asset,nodes,poses,b,visual,surfaces,shells))
    if getattr(room,"curtains",None):
        from .curtain import install
        install(room,root,visual)
    if visual:
        from .legends import add as add_legends
        from .native_worktop import add as add_worktop
        add_legends(room,asset,nodes)
        add_worktop(room,asset,nodes)
    if world.find("geom[@name='lab_floor']") is not None:
        # The first shape of the wall assembly is the floor finish.
        nodes[PREFIX+"walls"].find("geom").attrib.update(contype="0",conaffinity="0")
    from .drape import read
    drapes = read(room) if room.drapes is None else room.drapes
    chains = {} if visual else None
    plugs = {}
    for body in room.bodies.values():
        if body.terminal:
            wire, side = body.terminal
            if (side not in ("start", "end") or wire not in room.cables
                    or body.parent != getattr(room.cables[wire], side) or body.terminal in plugs):
                raise ValueError(f"Invalid terminal {body.terminal} on {body.name}")
            plugs[body.terminal] = PREFIX + body.name
    for c in room.cables.values():
        qextra.extend(cable_nodes(c,world,nodes,poses,eq,con,dt,room.optical,
                                  plugs,drapes.get(c.name),chains))
    if chains:
        from .jackets import add_jackets
        add_jackets(section(root,"deformable"), room.cables, chains,
                    asset=asset, table_extent=room.table_extent, worktops=room.worktops)
    if visual and "aqueous" in room.materials:
        from .handling_liquid import add_skins
        add_skins(room,section(root,"deformable"))
    for key in root.iter("key"):
        if key.get("qpos"):
            key.set("qpos",key.get("qpos")+" "+numbers(qextra))
    add_views(world,root,room,visual=visual)
    if visual and (room.desk or room.assign):
        from .native_finish import add as finish_bench
        finish_bench(room,root)
    if visual and room.optical:
        from .optical_raster import finish_materials
        finish_materials(asset)
    if hasattr(room.author, "complete_model"):
        room.author.complete_model(room, root, visual)
