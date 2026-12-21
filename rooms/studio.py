"""Build and render an editable Cycles room from measured MuJoCo poses.

blender -b -P rooms/studio.py -- rooms/output/nikon/state.json --save
"""
import argparse
from base64 import b64decode
from collections import defaultdict
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from rooms.finishes import panda_fingers, shade, tiles, worktop
from rooms import hardware_finish, jacket_finish, prop_finish, workstation_wear
from rooms.geometry import jacket_paths, surface
from rooms.scene import ROOT, MICROSCOPE_FEED, TYPEFACES, layout
from tools.cycles_device import configure


def collection(name):
    group=bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(group)
    return group


def transform(pose):
    return Matrix.LocRotScale(Vector(pose[:3]),Quaternion(pose[3:]),None)


def position_instrument(bodies, state):
    frames={name:transform(p) for name,p in state["poses"].items() if name in bodies}
    for name, world in frames.items():
        obj=bodies[name]
        if obj.parent:
            mount=obj.parent
            if mount.name=="tweezer_jaw_bearing" and "tweezer" in frames:
                # The 009 CAD assembly inserts this fixed hinge frame between
                # two measured bodies. Its evaluated world pose still belongs
                # to the preceding frame until Blender updates the scene.
                parent=frames["tweezer"] @ mount.matrix_parent_inverse @ mount.matrix_basis
            else:
                parent=frames.get(mount.name,mount.matrix_world)
            obj.matrix_basis=(parent @ obj.matrix_parent_inverse).inverted_safe() @ world
        else:
            obj.matrix_world=world


def add_robots(state):
    """Use the workcell's CAD assemblies at the measured body transforms."""
    from robotics.workcells.floor_preview import OUT, add_wrist, robot_file

    scene = bpy.context.scene
    robot = state["robot"]
    before = set(scene.objects)
    group = collection("Robot workcell")
    layers = bpy.context.view_layer.layer_collection
    bpy.context.view_layer.active_layer_collection = layers.children[group.name]

    def parts(file):
        folder = ROOT/"publish/my-lab/robot/robotics/workcells" if file.startswith("task-rig/") else OUT
        bpy.ops.import_scene.gltf(filepath=str(folder / (file + ".glb")))
        return list(bpy.context.selected_objects)

    bridge = state["profile"].startswith("bridge-")
    fingers = []
    for side, (arm, hand) in robot["arms"].items():
        for obj in parts(robot_file(arm, hand, side)):
            obj.name = side + "_" + obj.name.removeprefix("robot_")
            if hand == "panda" and obj.name.endswith("_finger_shell"):
                fingers.append(obj)
        add_wrist(scene, side, arm, hand, state["scene"], bridge=bridge,
                  pose=robot.get("wrists", {}).get(side))
    if fingers:
        panda_fingers(fingers)
    items = list(robot["supports"])
    if "overhead_mount" in state["poses"]:
        items.append(dict(file="overhead", body="overhead_mount", scale=1.))
    for item in items:
        fittings = parts(item["file"])
        frame = bpy.data.objects.new(item["body"], None)
        group.objects.link(frame)
        for obj in fittings:
            if obj.parent is None:
                obj.parent = frame
                obj.scale.z *= item["scale"]
    for name, spec in robot["cameras"].items():
        camera = bpy.data.cameras.new("View/" + name)
        camera.sensor_fit = "VERTICAL"
        camera.lens = camera.sensor_height / (2 * math.tan(math.radians(spec["fovy"]) / 2))
        camera.clip_start = .0048
        obj = bpy.data.objects.new(camera.name, camera)
        group.objects.link(obj)
        obj.parent = scene.objects[spec["parent"]]
        obj.matrix_basis = transform(spec["pose"])
    # Blender's glTF importer can link directly to the scene root even
    # when a different layer is active. Group every imported part and keep
    # its measured body available on the very first frame.
    added = set(scene.objects) - before
    for obj in added:
        if group not in obj.users_collection:
            group.objects.link(obj)
        if scene.collection in obj.users_collection:
            scene.collection.objects.unlink(obj)
    return {obj.name: obj for obj in added if obj.name in state["poses"]}


def load_instrument(room, state):
    from rooms.scene import WHOLE
    if room.name in WHOLE:
        from rooms.whole.blender import load
        return load(room, state)
    if room.optical:
        from rooms.optical_blender import load
        bpy.ops.wm.read_factory_settings(use_empty=True)
        native = load(room.name, state)
        if state.get("robot"):
            parts = add_robots(state)
            position_instrument(parts, state)
            native.update(parts)
        return native
    if room.name == "table":
        bpy.ops.wm.read_factory_settings(use_empty=True)
    else:
        entries=json.loads((ROOT/"catalog.json").read_text())["instruments"]
        source=next(entry["blend"] for entry in entries if entry["id"]==room.name)
        bpy.ops.wm.open_mainfile(filepath=str(ROOT/source),load_ui=False)
    scene=bpy.context.scene
    scene.use_nodes=False
    scene.camera=None
    discard=[]
    for obj in scene.objects:
        if obj.animation_data:
            obj.animation_data_clear()
        if obj.type in ("LIGHT","CAMERA") or obj.name.startswith("Bench surface"):
            discard.append(obj)
        elif any(c.name.startswith("STUDIO") for c in obj.users_collection):
            discard.append(obj)
        elif obj.name.startswith(tuple(room.hide)):
            discard.append(obj)
    bpy.data.batch_remove(discard)
    if state.get("robot"):
        add_robots(state)
    bodies={key:scene.objects[key] for key in state["poses"] if key in scene.objects}
    if room.name=="wafer" and "wand" in bodies:
        # The fixture points the tool nearly straight down at the wafer.
        # Retain its quaternion through the Euler-angle singularity.
        bodies["wand"].rotation_mode="QUATERNION"
    position_instrument(bodies,state)
    return bodies


def typefaces():
    fonts={}
    for style,path in TYPEFACES.items():
        font=bpy.data.fonts.load(str(ROOT/"assets/fonts"/path),check_existing=True)
        if not font.packed_file:
            font.pack()
        fonts[style]=font
    return fonts


def label(part, group, frame, mat, fonts):
    text,align,style=part.data
    tag="Inscription · "+text[:38]
    line=bpy.data.curves.new(tag,"FONT")
    line.body=text
    line.font=fonts[style]
    line.align_x=align
    line.align_y="CENTER"
    line.size=part.size[0]*1.60
    line.space_character=1.
    line.resolution_u=3
    line.materials.append(mat)
    obj=bpy.data.objects.new(tag,line)
    group.objects.link(obj)
    obj.parent=frame
    obj.location=part.pos
    obj.rotation_euler=part.rot


def make_mesh(name,parts,*,stock=False):
    """Batch pieces by rigid link and finish, with exact rounded edge normals."""
    verts=[]
    normals=[]
    faces=[]
    smooth=[]
    offset=0
    for part in parts:
        v,fs,n=surface(part)
        verts.append(v)
        normals.append(n if n is not None else np.zeros_like(v))
        faces.extend(tuple(int(i)+offset for i in f) for f in fs)
        smooth.extend([n is not None or part.data[2]]*len(fs))
        offset+=len(v)
    mesh=bpy.data.meshes.new(name)
    vertices=np.vstack(verts)
    mesh.from_pydata(vertices.tolist(),[],faces)
    mesh.polygons.foreach_set("use_smooth",smooth)
    mesh.normals_split_custom_set_from_vertices(np.vstack(normals).tolist())
    if stock:
        from rooms.whole.finish import edges
        edges(mesh,parts,verts)
    texcoord = None
    if any(part.uv is not None for part in parts):
        texcoord = np.vstack([p.uv if p.uv is not None else np.zeros((len(v),2))
                              for p,v in zip(parts,verts)])
    elif parts[0].mat.startswith("display_"):
        xz=vertices[:,[0,2]]
        texcoord=(xz-xz.min(axis=0))/np.ptp(xz,axis=0)
    if texcoord is not None:
        uv = mesh.uv_layers.new(name="Display" if parts[0].mat.startswith("display_") else "UVMap")
        ids=np.empty(len(mesh.loops),np.int32)
        mesh.loops.foreach_get("vertex_index",ids)
        uv.data.foreach_set("uv",texcoord[ids].astype(np.float32).ravel())
    mesh.update()
    return mesh


def joint_pose(body, state):
    """Moving child shapes are authored in the frame of the enclosing prop."""
    poses = state["props"]
    return transform(poses[body.parent]).inverted() @ transform(poses[body.name])


def add_props(room,materials,state,native):
    fixed=collection("Laboratory")
    mobile=collection("Loose equipment")
    fittings=collection("Instrument fittings")
    fonts=typefaces()
    frames={}
    for name,body in room.bodies.items():
        # Older recordings can lack the lead or the pose of a free end fitting.
        if body.terminal and (body.terminal[0] not in state["cables"]
                              or (body.parent is None and name not in state["props"])):
            continue
        frame=bpy.data.objects.new("room/"+name,None)
        frames[name]=frame
        group=fittings if body.parent else mobile if body.mass else fixed
        group.objects.link(frame)
        frame.empty_display_size=.018
        # A measured plug moves independently of its socket. Recordings from
        # before the plugs were detachable retain the original seated pose.
        parent = None if body.terminal and name in state["props"] else body.parent
        if parent and parent.startswith("@"):
            frame.parent=native.get(parent[1:])
        elif parent:
            frame.parent=frames[parent]
        if body.parent and body.joint and name in state["props"]:
            frame.rotation_mode="QUATERNION"
            frame.matrix_basis=joint_pose(body,state)
        elif frame.parent or name not in state["props"] or (not body.mass and not body.parent):
            # Props added after a recording was made use their layout pose.
            frame.location=body.pos
            frame.rotation_euler=body.rot
        else:
            # In particular, a plug near 90° of pitch loses its roll and
            # yaw precision if Blender decomposes its pose into Euler angles.
            frame.rotation_mode="QUATERNION"
            frame.matrix_world=transform(state["props"][name])
        frame["mass_kg"]=body.mass
        batches=defaultdict(list)
        for part in body.parts:
            if not part.mat:
                continue
            if part.kind in ("text","readout"):
                label(part,group,frame,materials[part.mat],fonts)
            else:
                batches[part.mat].append(part)
        for finish,parts in batches.items():
            mesh=make_mesh(name+" · "+finish,parts,stock=hasattr(room, "instruments"))
            mesh.materials.append(materials[finish])
            solid=bpy.data.objects.new(mesh.name,mesh)
            group.objects.link(solid)
            solid.parent=frame
    return frames


def tube(curve, cable, path):
    widths = None
    if cable.ribbed or "hose_length" in curve:
        # Blender spaces curve UVs by point index. Sample these jackets at
        # equal distances so the print and convolutions follow the hose.
        arc = np.r_[0., np.linalg.norm(np.diff(path, axis=0), axis=1).cumsum()]
        if cable.ribbed:
            pitch = cable.radius*.75 if cable.ribbed is True else cable.ribbed
            turns = curve.get("convolutions", arc[-1]/pitch)
            t = np.linspace(0., 1., max(2, round(8*turns)+1))
            widths = 1. - .078*np.sin(t * np.pi * turns)**2
        else:
            length = curve["hose_length"]
            t = np.linspace(0., 1., max(2, round(length/.0016)+1))
            # Minute extrusion variation, within the collision radius.
            s = length*t + (.11 if cable.name.endswith("1") else 0.)
            widths = .991 + .005*np.sin(140*s) + .004*np.sin(362*s + 9*np.sin(17*s))
        path = np.column_stack([np.interp(arc[-1]*t, arc, v) for v in path.T])
    curve.splines.clear()
    layers = (1., curve["bore_fraction"]) if "bore_fraction" in curve else (1.,)
    co = np.column_stack((path, np.ones(len(path)))).astype(np.float32)
    for index, scale in enumerate(layers):
        if index:
            # Inset the core slightly to avoid coincident end caps.
            co[0] += .12*(co[1]-co[0])
            co[-1] += .12*(co[-2]-co[-1])
        line = curve.splines.new("POLY")
        line.use_smooth = True
        line.material_index = index
        line.points.add(len(path)-1)
        line.points.foreach_set("co", co.ravel())
        if widths is not None:
            line.points.foreach_set("radius", (scale*widths).astype(np.float32))


def add_leads(room,materials,state):
    group=collection("Flexible leads")
    paths = jacket_paths(room.cables, state["cables"], table_extent=room.table_extent, worktops=room.worktops)
    whole = hasattr(room, "instruments")
    textured = whole or room.optical or room.name in ("nikon", "zeiss", "transfer", "bonder")
    jackets = {}
    if textured:
        jacket_finish.ensure_maps(room.cables[name] for name in paths)
    for name,path in paths.items():
        cable = room.cables[name]
        curve=bpy.data.curves.new("cable/"+name,"CURVE")
        curve.dimensions="3D"
        curve.bevel_depth=cable.radius
        curve.bevel_resolution=5
        curve.resolution_u=1
        curve.twist_mode="MINIMUM"
        curve.use_fill_caps=True
        obj=bpy.data.objects.new(curve.name,curve)
        finish = room.materials[cable.mat]
        hollow = cable.name in jacket_finish.AIR_LINES
        if textured and (hollow or not whole or not finish.transmission):
            jacket_finish.dress(obj, cable, finish, jackets)
        else:
            curve.materials.append(materials[cable.mat])
        tube(curve,cable,path)
        group.objects.link(obj)


def lights_and_views(room):
    group=collection("Room lighting and views")
    scene=bpy.context.scene
    scene.world=bpy.data.worlds.new("Ambient")
    scene.world.use_nodes=True
    scene.world.node_tree.nodes["Background"].inputs["Color"].default_value=(.45,.48,.55,1.)
    lamps = []
    for pos,extent,colour,watts in room.lights:
        lamp=bpy.data.lights.new("Luminaire","AREA")
        lamp.shape="RECTANGLE"
        lamp.size,lamp.size_y=extent
        lamp.color=colour
        lamp.energy=watts
        lamps.append(lamp)
        obj=bpy.data.objects.new(lamp.name,lamp)
        obj.location=pos
        group.objects.link(obj)
    if room.name in ("sample", "afm"):
        from rooms.whole.blender import ceiling_circuit
        ceiling_circuit(room, scene, lamps)
    for name,c in room.cameras.items():
        camera=bpy.data.cameras.new("View/"+name)
        obj=bpy.data.objects.new(camera.name,camera)
        group.objects.link(obj)
        obj.location=c.eye
        gaze=Vector(c.target)-Vector(c.eye)
        orient = gaze.to_track_quat("-Z","Y") @ Quaternion((0,0,1), c.roll)
        obj.rotation_euler=orient.to_euler()
        camera["frame_aspect"] = c.aspect
        camera.sensor_fit = "HORIZONTAL"
        camera.lens=c.lens
        camera.sensor_width=36.
        camera.clip_start=.002
        camera.clip_end=50.
        camera.dof.use_dof=c.fstop>0
        camera.dof.aperture_fstop=max(.5,c.fstop)
        camera.dof.aperture_blades=7
        camera.dof.focus_distance=c.focus if c.focus is not None else gaze.length
    scene.camera=bpy.data.objects["View/robot" if room.profile else "View/overview"]


def photographic_response(scene):
    """Subtle highlight spill and off-axis falloff with no pixel displacement."""
    scene.use_nodes = True
    nodes = scene.node_tree.nodes
    nodes.clear()
    connect = scene.node_tree.links.new
    source = nodes.new("CompositorNodeRLayers")
    source.location = (0,250)
    glare = nodes.new("CompositorNodeGlare")
    glare.location = (260,255)
    glare.name = "Halation"
    glare.glare_type = "FOG_GLOW"
    glare.quality = "MEDIUM"
    glare.mix = -.87
    glare.threshold = 2.15
    glare.size = 7 if scene.render.resolution_x<1800 else 8
    connect(source.outputs["Image"],glare.inputs["Image"])
    radius = nodes.new("CompositorNodeTexture")
    radius.location = (0,-120)
    radius.texture = bpy.data.textures.new("Relative image height",type="BLEND")
    radius.texture.progression = "SPHERICAL"
    radius.inputs["Scale"].default_value = (.79,.55,1.)
    mask = nodes.new("CompositorNodeValToRGB")
    mask.location = (242,-120)
    mask.color_ramp.elements[0].color = (.82,.82,.82,1.)
    mask.color_ramp.elements[1].position = .67
    mask.color_ramp.interpolation = "EASE"
    connect(radius.outputs[0],mask.inputs[0])
    gain = nodes.new("CompositorNodeMixRGB")
    gain.name = "Lens falloff"
    gain.location = (555,200)
    gain.blend_type = "MULTIPLY"
    gain.inputs[0].default_value = 1.
    connect(glare.outputs["Image"],gain.inputs[1])
    connect(mask.outputs[0],gain.inputs[2])
    result = nodes.new("CompositorNodeComposite")
    result.location = (795,240)
    connect(gain.outputs[0],result.inputs[0])


def select_view(scene, key, sensors=()):
    """The low-light Montana view leaves the instrument indicators on."""
    scene.camera = bpy.data.objects["View/"+key]
    aspect = 16/9 if key in sensors else scene.camera.data.get("frame_aspect",1.5)
    scene.render.resolution_y = round(scene.render.resolution_x / aspect)
    if "room_exposure" in scene:
        from rooms.whole.blender import meter_view
        meter_view(scene, key)
    elif scene.get("lab_room") in ("montana", "atto-free", "atto-fiber") and "View/plan" in scene.objects:
        flat = key.startswith("pano-") or key == "plan"
        scene.node_tree.nodes["Lens falloff"].mute = flat
        scene.node_tree.nodes["Halation"].mute = flat
    if scene.get("lab_room")!="montana":
        return
    dark = key == "dark"
    factor = .013 if dark else 1.
    for obj in scene.objects:
        if obj.type == "LIGHT":
            lamp = obj.data
            if "nominal_watts" not in lamp:
                lamp["nominal_watts"] = lamp.energy
            lower_strip = dark and obj.location.z < 1.4
            lamp.energy = lamp["nominal_watts"] * (.061 if lower_strip else factor)
    for name in ("diffuser","diffuser_warm"):
        mat = bpy.data.materials["Room · "+name]
        power = mat.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
        power.default_value = 3.5 * factor
    scene.view_settings.exposure = 2.42 if dark else -.25
    glare = scene.node_tree.nodes["Halation"]
    glare.threshold = .168 if dark else 2.15
    glare.mix = -.21 if dark else -.87
    glare.size = 9 if dark else (7 if scene.render.resolution_x<1800 else 8)
    from rooms.optical_scatter import low_light
    low_light(scene, dark)


def setup_render(scene, width, samples):
    scene.render.engine="CYCLES"
    scene.unit_settings.system="METRIC"
    scene.unit_settings.scale_length=1.
    scene.view_settings.view_transform="AgX"
    scene.view_settings.look="AgX - Medium High Contrast"
    scene.view_settings.exposure=-.25
    scene.view_settings.gamma=1.
    scene.render.resolution_percentage=100
    scene.render.resolution_x=width
    scene.render.resolution_y=round(width/1.5)
    scene.render.film_transparent=False
    scene.render.use_persistent_data=True
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    scene.render.image_settings.color_depth="8"
    scene.cycles.samples=samples
    scene.cycles.use_denoising=True
    scene.cycles.use_adaptive_sampling=True
    if samples>=256:
        scene.cycles.adaptive_threshold=.004
        scene.cycles.adaptive_min_samples=32
    else:
        scene.cycles.adaptive_threshold=.008 if samples>80 else .026
        scene.cycles.adaptive_min_samples=16 if samples>80 else min(samples,4)
    scene.cycles.max_bounces=12
    scene.cycles.diffuse_bounces=6
    scene.cycles.glossy_bounces=5
    scene.cycles.transmission_bounces=12
    scene.cycles.transparent_max_bounces=12
    scene.cycles.sample_clamp_indirect=5.
    scene.cycles.caustics_reflective=False
    scene.cycles.caustics_refractive=False
    photographic_response(scene)
    if scene.get("lab_room") in ("afm", "sample", "litho"):
        from rooms.whole.blender import exposure
        exposure(scene)
    configure(scene)
    # The saved file opens looking through the reference camera.
    for area in bpy.context.screen.areas:
        if area.type=="VIEW_3D":
            view=area.spaces.active
            view.clip_start=.002
            view.overlay.show_overlays=False
            view.region_3d.view_perspective="CAMERA"
            view.shading.color_type="MATERIAL"


def monitor_preview(room, state):
    """Update the packed workstation texture, keeping the idle image for playback."""
    if hasattr(room, "instruments"):
        if room.name in ("sample", "afm"):
            from rooms.whole.blender import set_ceiling
            # Recordings made before the entrance switch used full power.
            set_ceiling(bpy.context.scene, state.get("ceiling_light", 1.))
        for name, leads in room.powered.items():
            material = bpy.data.materials["Room · " + name]
            power = material.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
            on = all(all(state["plugs"].get(key, {}).values()) for key in leads)
            power.default_value = room.materials[name].emission if on else 0.
            if "Image Texture" in material.node_tree.nodes:
                set_preview(name, state.get("monitors", {}).get(name))
        return
    if room.name not in MICROSCOPE_FEED:
        return
    screen = next(k for k, mat in room.materials.items() if mat.style.startswith("display_"))
    set_preview(screen, state.get("monitor_png"))


def set_preview(screen, data):
    texture = bpy.data.materials["Room · " + screen].node_tree.nodes["Image Texture"]
    previous = texture.image
    if data is None:
        if "idle_display" not in texture:
            return
        texture.image = texture["idle_display"]
        del texture["idle_display"]
    else:
        png = b64decode(data, validate=True)
        if "idle_display" not in texture:
            texture["idle_display"] = previous
        # Cycles retains an image's cached pixels across persistent renders.
        # Give each new exposure its own ID and retire the previous exposure.
        image = bpy.data.images.new("Microscope camera preview", 1, 1)
        image.source = "FILE"
        image.filepath_raw = "//microscope-camera.png"
        image.pack(data=png, data_len=len(png))
        image.buffers_free()
        texture.image = image
    if previous.users == 0:
        bpy.data.images.remove(previous)


def furnish(room, state, native):
    """Add room fixtures, lamps and measured free bodies to an instrument scene."""
    scene=bpy.context.scene
    originals={obj.name:obj for obj in scene.objects}
    materials={name:shade(name,mat) for name,mat in room.materials.items()}
    for name in workstation_wear.MAPS:
        if name in materials:
            workstation_wear.finish(name,materials[name])
    if room.name in ("nikon","zeiss"):
        worktop(room, materials[room.desk_mat])
    if hasattr(room, "instruments"):
        from rooms.whole.blender import finish
        finish(room, state, originals, materials)
    else:
        tiles(room,materials[room.floor_mat])
    for old,new in room.assign.items():
        if old in bpy.data.materials:
            bpy.data.materials[old].user_remap(materials[new])
    module=room.author
    if hasattr(module,"customize"):
        module.customize(room,state,originals,materials)
    hardware_finish.apply(room, materials)
    add_props(room,materials,state,native)
    if room.optical or state.get("soft"):
        from rooms.whole.soft_mesh import update
        update(room,state)
    prop_finish.apply(room, materials)
    if room.optical:
        from rooms import lens_finish
        from rooms.whole.blender import survey_views
        lens_finish.apply(room)
        survey_views(room)
    add_leads(room,materials,state)
    if hasattr(room, "instruments"):
        from rooms.whole.finish import apply
        apply(room,originals,materials)
    lights_and_views(room)
    return scene


def build(room,state):
    if room.name == "sample":
        state = room.author.playback(state)
    elif room.optical:
        from rooms.optical_blender import playback
        state = playback(room, state)
    native=load_instrument(room,state)
    scene=furnish(room,state,native)
    monitor_preview(room,state)
    module=room.author
    if hasattr(module,"sync"):
        module.sync(room,state)
    bpy.context.view_layer.update()
    scene["lab_room"]=room.name
    scene["time_s"]=float(state["time"])
    return scene


def update_furniture(room, state):
    objects=bpy.context.scene.objects
    for key,pose in state["props"].items():
        frame=objects["room/"+key]
        # Older optical recordings place the fixed track on a side wall.
        if key == "laser_curtain" and room.optical:
            continue
        if not frame.parent:
            frame.matrix_world=transform(pose)
        elif room.bodies[key].joint:
            frame.matrix_basis=joint_pose(room.bodies[key],state)
    if room.optical or state.get("soft"):
        from rooms.whole.soft_mesh import update
        update(room,state)
    paths = jacket_paths(room.cables, state["cables"], table_extent=room.table_extent, worktops=room.worktops)
    for key,path in paths.items():
        tube(objects["cable/"+key].data,room.cables[key],path)


def update(room,state):
    """Refresh measured poses in an existing room for motion playback."""
    if room.name == "sample":
        state = room.author.playback(state)
    elif room.optical:
        from rooms.optical_blender import playback
        state = playback(room, state)
    objects=bpy.context.scene.objects
    native={name:objects[name] for name in state["poses"] if name in objects}
    if room.optical:
        from rooms.optical_blender import update as apply_optics
        apply_optics(native,state)
    else:
        position_instrument(native,state)
    update_furniture(room,state)
    monitor_preview(room,state)
    module=room.author
    if hasattr(module,"sync"):
        module.sync(room,state)
    bpy.context.scene["time_s"]=float(state["time"])
    bpy.context.view_layer.update()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("state",type=Path)
    p.add_argument("--out",type=Path,help="Defaults to the snapshot directory")
    p.add_argument("--width",type=int,default=2400)
    p.add_argument("--samples",type=int,default=96)
    p.add_argument("--views",nargs="*",help="Named views, all by default. Supply no names to skip rendering.")
    p.add_argument("--save",action="store_true",help="Save a packed .blend in the output folder")
    p.add_argument("--all-ceiling-levels", action="store_true",
                   help="Render the five sample or AFM room light settings for the gallery")
    args=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    out=(args.out or args.state.parent).resolve()
    out.mkdir(parents=True,exist_ok=True)
    state=json.loads(args.state.read_text())
    if args.all_ceiling_levels:
        if state["scene"] not in ("sample", "afm"):
            p.error("--all-ceiling-levels requires a sample or AFM room")
        state["ceiling_light"] = .5
    room=layout(state["scene"], profile=state.get("profile"), dock=state.get("dock"))
    scene=build(room,state)
    setup_render(scene,args.width,args.samples)
    if args.save:
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=str(out/(room.name+".blend")),compress=True)
    sensors=state.get("robot",{}).get("cameras",{})
    default_views=["robot",*sensors] if sensors else room.cameras
    views=args.views if args.views is not None else default_views
    for key in views:
        # Both entrance panoramas use exactly the same eye. Move the
        # carriers for this exposure only, preserving the captured folds.
        opened = room.optical and key == "pano-entrance-open"
        select_view(scene,"pano-entrance" if opened else key,sensors)
        if args.all_ceiling_levels:
            from rooms.whole.blender import render_levels
            render_levels(scene, out, key)
            continue
        scene.render.filepath=str(out/(key+".png"))
        sliders = {}
        if opened:
            for name in ("curtain_return","curtain_pull"):
                frame = scene.objects["room/"+name]
                sliders[frame] = frame.location.y
                frame.location.y = room.bodies[name].joint["range"][1]
        try:
            bpy.ops.render.render(write_still=True)
        finally:
            for frame, y in sliders.items():
                frame.location.y = y
        print("Rendered",room.name,key,flush=True)


if __name__=="__main__":
    main()
