"""Build editable Cycles scenes from the mobile laboratory export."""
import argparse
import base64
from collections import defaultdict
import gzip
import json
import math
from pathlib import Path
import runpy
import sys
import tempfile

import bpy
from mathutils import Vector
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from rooms import geometry, finishes
from rooms.scene import Material
from rooms.studio import setup_render

# Fine rolled and brushed sheet on worktops, housings and fittings.
finishes.SURFACES.update(brushed=(5300,.000012,.025,.062),
                         steel=(5300,.000006,.021,.048))


def load(path):
    with (gzip.open(path,'rt') if path.suffix==".gz" else path.open()) as f:
        return json.load(f)


def texture(info):
    with tempfile.NamedTemporaryFile(suffix=".png") as f:
        f.write(base64.b64decode(info["file"]))
        f.flush()
        image=bpy.data.images.load(f.name)
        image.pack()
        image.filepath="//"+image.name
        return image


def material(key,spec,images,*,microfinish=False):
    base=spec["base"]
    if base.startswith("scene/") and base not in images:
        name,style,emission,_ = base[6:].rsplit("/",3)
        tint = "".join(f"{round(c*255):02x}" for c in spec["color"][:3])
        mat = finishes.shade(name, Material(tint,spec["metal"],spec["rough"],
                                           style,float(emission),spec["transmit"]))
        if name=="velour":
            inputs = mat.node_tree.nodes["Principled BSDF"].inputs
            inputs["Sheen Weight"].default_value = .28
            inputs["Sheen Tint"].default_value = (.048,.052,.069,1.)
            inputs["Specular IOR Level"].default_value = .24
        return mat
    mat=bpy.data.materials.new(key)
    mat.use_nodes=True
    tree=mat.node_tree
    shader=tree.nodes["Principled BSDF"]
    inputs=shader.inputs
    color=tuple(max(0.,v)**2.04 for v in spec["color"][:3])+(1.,)
    if spec["transmit"]>.80:
        color=tuple(.95+.05*c for c in color)
    inputs["Base Color"].default_value=color
    mat.diffuse_color=color
    inputs["Roughness"].default_value=spec["rough"]
    inputs["Metallic"].default_value=spec["metal"]
    inputs["Transmission Weight"].default_value=spec["transmit"]
    if "water" in key:
        inputs["IOR"].default_value=1.333
    if spec["base"] in images:
        tex=tree.nodes.new("ShaderNodeTexImage")
        tex.image=images[spec["base"]]
        if spec.get("decal"):
            tree.links.new(tex.outputs["Alpha"],inputs["Alpha"])
        if not spec["glow"]:
            tree.links.new(tex.outputs["Color"],inputs["Base Color"])
        if spec["glow"]:
            inputs["Base Color"].default_value=(.004,.004,.004,1.)
            inputs["IOR"].default_value=1.39
            tree.links.new(tex.outputs["Color"],inputs["Emission Color"])
            inputs["Emission Strength"].default_value=1.34
    elif key.startswith("luminaire") or spec["glow"]>0:
        inputs["Emission Color"].default_value=color
        inputs["Emission Strength"].default_value=3 if key.startswith("luminaire") else spec["glow"]
    if spec["transmit"]>.79:
        # Approximate the light through a thin pane for shadow rays while
        # preserving camera refraction across the actual glass walls.
        path = tree.nodes.new("ShaderNodeLightPath")
        clear = tree.nodes.new("ShaderNodeBsdfTransparent")
        clear.inputs[0].default_value = (.95,.95,.95,1.)
        mix = tree.nodes.new("ShaderNodeMixShader")
        tree.links.new(path.outputs["Is Shadow Ray"],mix.inputs[0])
        tree.links.new(shader.outputs[0],mix.inputs[1])
        tree.links.new(clear.outputs[0],mix.inputs[2])
        tree.links.new(mix.outputs[0],tree.nodes["Material Output"].inputs[0])
    if spec["transmit"] or spec["rough"]<.20 or spec.get("decal"):
        return mat
    # Real-world material coordinates keep the finish scale invariant at macro zoom.
    coords=tree.nodes.new("ShaderNodeTexCoord")
    grain=tree.nodes.new("ShaderNodeTexNoise")
    grain.inputs["Detail"].default_value=2.
    axis=coords.outputs["Object"]
    brushed=spec["metal"]>.72
    if brushed:
        vec=tree.nodes.new("ShaderNodeVectorMath")
        vec.operation="MULTIPLY"
        vec.inputs[1].default_value=(1.,.9,.013)
        tree.links.new(axis,vec.inputs[0])
        axis=vec.outputs[0]
    tree.links.new(axis,grain.inputs["Vector"])
    grain.inputs["Scale"].default_value=580 if key=="epoxy_floor" else (7800 if brushed else 3500)
    bump=tree.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value=.19
    bump.inputs["Distance"].default_value=.00009 if key=="epoxy_floor" else .000013
    tree.links.new(grain.outputs["Fac"],bump.inputs["Height"])
    tree.links.new(bump.outputs["Normal"],inputs["Normal"])
    rough=tree.nodes.new("ShaderNodeMapRange")
    rough.inputs["To Min"].default_value=spec["rough"]-.13
    rough.inputs["To Max"].default_value=spec["rough"]+.13
    tree.links.new(grain.outputs[0],rough.inputs[0])
    tree.links.new(rough.outputs[0],inputs["Roughness"])
    if microfinish and brushed:
        # Fine machining under the macro lens. Keep the depth submicron
        # so that a 20 µm copper foil still appears smooth at its edge.
        grain.inputs["Scale"].default_value=54000
        vec.inputs[1].default_value=(1.,.92,.067)
        bump.inputs["Strength"].default_value=.17
        bump.inputs["Distance"].default_value=1.05e-6
        inputs["Anisotropic"].default_value=.18
        blemish=tree.nodes.new("ShaderNodeTexNoise")
        blemish.inputs["Scale"].default_value=306.
        blemish.inputs["Detail"].default_value=4.
        tree.links.new(coords.outputs["Object"],blemish.inputs["Vector"])
        modulation=tree.nodes.new("ShaderNodeMixRGB")
        modulation.inputs[0].default_value=.42
        tree.links.new(grain.outputs[0],modulation.inputs[1])
        tree.links.new(blemish.outputs[0],modulation.inputs[2])
        tree.links.new(modulation.outputs[0],rough.inputs[0])
        rough.inputs["From Min"].default_value=.12
        rough.inputs["From Max"].default_value=.88
    if key=="epoxy_floor":
        ramp=tree.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position=.29
        ramp.color_ramp.elements[0].color=(.072,.064,.058,1)
        ramp.color_ramp.elements[1].position=.74
        ramp.color_ramp.elements[1].color=(.82,.78,.71,1)
        ramp.color_ramp.elements.new(.419).color=(.44,.405,.355,1)
        rough.inputs["To Min"].default_value=.21
        rough.inputs["To Max"].default_value=.39
        tree.links.new(grain.outputs["Fac"],ramp.inputs[0])
        tree.links.new(ramp.outputs[0],inputs["Base Color"])
    return mat


def geometry_data(g,data):
    kind=g["shape"]
    a,b,c=g["size"]
    if kind=="mesh":
        info=data["meshes"][str(g["mesh"])]
        pts=np.frombuffer(base64.b64decode(info["verts"]),dtype="<f4").reshape(-1,3)
        faces=np.frombuffer(base64.b64decode(info["faces"]),dtype="<i4").reshape(-1,3)
        normals = None
        if "normals" in info:
            normals=np.frombuffer(base64.b64decode(info["normals"]),dtype="<f4").reshape(-1,3)
        return pts,faces,normals
    if kind=="plane":
        return [(-a,-b,0),(a,-b,0),(a,b,0),(-a,b,0)],[(0,1,2,3)],None
    if kind=="box":
        return geometry.box((2*a,2*b,2*c),min(.002,min(a,b,c)*.125))
    if kind in ("cylinder","capsule"):
        rim=min(.0015,min(a,b)*.108) if kind=="cylinder" else a*.995
        length = 2*b if kind=="cylinder" else 2*(a+b)
        return geometry.lathe(geometry.cylinder_profile(a,length,rim),56)
    radii=(a,a,a) if kind=="sphere" else (a,b,c)
    return geometry.ellipsoid(radii,24)


def mesh(g,data,materials):
    pts,faces,normals=geometry_data(g,data)
    obj=bpy.data.meshes.new(g["name"])
    obj.from_pydata(pts,[],faces)
    obj.update()
    matid=g["material"]
    tag=data["materials"][matid]["base"]
    obj.materials.append(materials[matid])
    if tag in data["textures"]:
        src=data["meshes"].get(str(g.get("mesh")), {})
        if "uv" in src:
            uv=np.frombuffer(base64.b64decode(src["uv"]),dtype="<f4").reshape(-1,2)
        else:
            size=np.array(g["size"])
            uv=(np.array(pts)[:,:2]/size[:2]+1)*.5
            uv*=data["textures"][tag]["repeat"]
        vi=np.empty(len(obj.loops),dtype=np.int32)
        obj.loops.foreach_get("vertex_index",vi)
        layer=obj.uv_layers.new()
        layer.data.foreach_set("uv",uv[vi].astype(np.float32).ravel())
    if normals is not None:
        obj.polygons.foreach_set("use_smooth",np.ones(len(obj.polygons),bool))
        obj.normals_split_custom_set_from_vertices(normals)
    elif g["shape"]=="mesh":
        if data["task"].startswith(("tem","sem")) and max(g["size"])<.32 and g["body"] not in data["robots"]:
            # OBJ CAD exports can split the normals of each sector of a
            # turned part. Weld only coincident vertices in the render mesh.
            import bmesh
            bm=bmesh.new()
            bm.from_mesh(obj)
            bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-9)
            bm.to_mesh(obj)
            bm.free()
        obj.polygons.foreach_set("use_smooth",np.ones(len(obj.polygons),bool))
        obj.set_sharp_from_angle(angle=math.radians(32))
    return obj


def add_collection(name):
    c=bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c


def light(name,position,aim,energy,width,height,color):
    data=bpy.data.lights.new(name,type="AREA")
    data.shape="RECTANGLE"
    data.size=width
    data.size_y=height
    data.energy=energy
    data.color=color
    obj=bpy.data.objects.new(name,data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location=position
    obj.rotation_euler=(Vector(aim)-Vector(position)).to_track_quat("-Z","Y").to_euler()
    return obj


class Jacket:
    """Interpolate the measured bend joints without changing contact geometry."""

    def __init__(self,name,parts,anchors,material,collection):
        self.anchors = [anchors[str(g["body"])] for g in parts]
        self.tip = 2 * Vector(parts[-1]["position"])
        curve = bpy.data.curves.new(name,"CURVE")
        curve.dimensions = "3D"
        curve.resolution_u = 6
        curve.bevel_resolution = 5
        curve.bevel_depth = parts[0]["size"][0]
        curve.use_fill_caps = True
        curve.materials.append(material)
        line = curve.splines.new("BEZIER")
        self.points = line.bezier_points
        self.points.add(len(parts))
        collection.objects.link(bpy.data.objects.new(name,curve))
        self.last = None

    def update(self):
        end = self.anchors[-1]
        coords = [a.location.copy() for a in self.anchors]
        coords.append(end.location + end.rotation_quaternion @ self.tip)
        if coords == self.last:
            return
        self.last = coords
        for i,(p,xyz) in enumerate(zip(self.points,coords)):
            left = xyz-coords[i-1] if i else coords[1]-xyz
            right = coords[i+1]-xyz if i<len(coords)-1 else left
            unit = (left.normalized()+right.normalized())/6
            p.co = xyz
            p.handle_left = xyz-left.length*unit
            p.handle_right = xyz+right.length*unit


class Studio:
    def __init__(self,doc):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.scene=bpy.context.scene
        self.doc=doc
        self.anchors={}
        self.fluids={}
        self.indicators=[]
        self.illuminator=[]
        self.shell={}
        self.robot=add_collection("Mobile YAM-7 Duo")
        environment=add_collection("Laboratory")
        equipment=add_collection("Instruments and tools")
        textures={key:texture(spec) for key,spec in doc["textures"].items()}
        em=doc["task"].startswith(("tem","sem"))
        mats={key:material(key,spec,textures,microfinish=em) for key,spec in doc["materials"].items()}
        for i, name in enumerate(doc["bodies"]):
            group=self.robot if i in doc["robots"] else equipment if name and i else environment
            empty=bpy.data.objects.new("Body • "+(name or str(i)),None)
            empty.empty_display_size=.015
            empty.rotation_mode="QUATERNION"
            self.anchors[str(i)]=empty
            group.objects.link(empty)
        library={}
        leads=defaultdict(list)
        for g in doc["solids"]:
            if "wire" in g:
                leads[g["wire"]].append(g)
                continue
            anchor=self.anchors[str(g["body"])]
            key=(g["shape"],g.get("mesh"),*g["size"],g["material"])
            if key not in library:
                library[key]=mesh(g,doc,mats)
            geom=bpy.data.objects.new(g["name"],library[key])
            anchor.users_collection[0].objects.link(geom)
            geom.parent=anchor
            geom.location=g["position"]
            geom.rotation_mode="QUATERNION"
            geom.rotation_quaternion=g["quaternion"]
            if "shell" in g:
                self.shell[geom]=g["shell"]
            if g["name"].startswith("wet/fluid"):
                self.fluids[g["name"]]=(geom,g)
            if g["name"].startswith("indicator/"):
                _,digit,bit = g["name"].split("/")
                self.indicators.append((geom,int(digit),1<<int(bit)))
            if g["name"].startswith("luminaire"):
                x,y,_=g["position"]
                fab=doc["task"].startswith("fab.")
                warm=doc["task"] in ("fab.write_develop","fab.develop","fab.coat_bake")
                rgb=(1.,.61,.070) if warm else (.964,.955,1.)
                light("Panel",(x,y,2.888),(x,y,0.),64 if fab else 37,1.143,.282,rgb)
        self.leads = [Jacket(k,g,self.anchors,mats[g[0]["material"]],equipment)
                      for k,g in leads.items()]
        bounce = (1.,.64,.09) if warm else (1.,.955,.875)
        light("Aisle bounce",(0,-1.57,2.57),(0,-1.5,.60),31,2.75,.88,bounce)
        if fab:
            for s in (-1,1):
                x = 3.98*s
                light("Service chase",(x,-1.77,2.91),(x,-1.76,.77),39,1.14,.44,bounce)
        else:
            light("Adjacent bay",(3.2,-.82,2.91),(3.2,-.82,.88),30,1.12,.41,(.76,.86,1.))
        if doc["task"].startswith("fab."):
            cabinet=doc["shots"]["cabinet"]["target"]
            x=cabinet[0]
            light("Cabinet strip",(x,-.242,1.41),(x,-.14,1.04),2.4,.86,.03,bounce)
            if doc["task"] in ("fab.write_develop","fab.develop","fab.coat_bake"):
                light("Amber chamber light",(.05,-3.337,1.321),(.16,-3.56,.94),
                      3.2,.21,.092,(1.,.71,.36))
                light("Platen strip",(.201,-3.619,1.014),(.16,-3.55,.94),
                      .087,.12,.012,(1.,.78,.462))
            elif "transfer" in doc["shots"] or any("transfer" in name for name in doc["bodies"]):
                for x in (1.791,2.30):
                    light("Cassette lamp",(x,-4.132,1.409),(x,-4.132,.98),
                          .87,.296,.050,(1.,.73,.41))
        elif doc["task"].startswith("screw."):
            for x in (-.522,.522):
                light("Rail light",(x,.721,1.748),(x,.72,.90),
                      2.9,.941,.041,(.88,.94,1.))
        elif doc["task"].startswith(("tem","sem")):
            # Light reflected onto the deck from the pale aisle and return air panels.
            light("Station fill",(-.64,-.16,1.85),(-1.96,-.42,.97),
                  7.,.81,.52,(.84,.92,1.))
            light("Column fill",(-.71,-.27,1.88),(1.,.50,1.31),
                  8.,.44,.77,(1.,.945,.86))
            if doc["task"].startswith("tem"):
                light("Airlock work lamp",(.625,.735,2.040),(.970,.590,1.455),
                      3.7,.036,.265,(.93,.965,1.))
        else:
            if doc["task"]=="probe.measure":
                focus=self.anchors[str(doc["bodies"].index("scope/focus"))]
                for i in range(4):
                    a=i*math.pi/2
                    center=(.040*math.cos(a),.040*math.sin(a),.229)
                    led=light("Stereo ring",center,(*center[:2],.121),0.,.014,.056,(.89,.95,1.))
                    led.parent=focus
                    led.rotation_euler.z=a
                    self.illuminator.append(led.data)
            else:
                light("Objective LED",(.018,.630,1.128),(.018,.630,1.058),
                      .18,.095,.095,(.80,.91,1.))
            light("Shelf lamp",(.51,1.005,1.199),(.51,1.005,.88),
                  .9,.622,.029,(.83,.94,1.))
        self.move(doc["start"])
        bpy.context.view_layer.update()
        if doc["task"].startswith("screw"):
            runpy.run_path(str(ROOT/"mobile_lab/assembly/detail.py"))["finish"](doc["task"],doc["seed"])
        self.cameras={}
        for name,shot in doc["shots"].items():
            self.cameras[name]=self.camera(name,shot)
        self.tracked=self.camera("Replay",doc["shots"]["robot"])

    def camera(self,name,view):
        cam=bpy.data.cameras.new(view["title"])
        ob=bpy.data.objects.new("View • "+name,cam)
        self.scene.collection.objects.link(ob)
        self.view(ob,view)
        return ob

    def view(self,obj,view):
        obj.location=view["eye"]
        direction=Vector(view["target"])-Vector(view["eye"])
        obj.rotation_euler=direction.to_track_quat("-Z","Y").to_euler()
        obj.data.lens=view["lens"]
        obj.data.clip_start=min(.001, direction.length*.01)
        obj.data.clip_end=36
        obj.data.display_size=.08
        obj.data.dof.use_dof=view.get("fstop")!=0
        obj.data.dof.focus_distance=direction.length
        # A macro inspection needs enough depth of field to resolve both jaws.
        if obj.data.dof.use_dof:
            obj.data.dof.aperture_fstop=view.get("fstop",max(9.,min(90.,view["lens"]*.08/direction.length)))
        self.scene.camera=obj
        self.robot.hide_render=view.get("hide_robot",False)
        cut=view.get("cut",[])
        for part,side in self.shell.items():
            part.visible_camera = side not in cut
        self.scene.render.film_transparent = bool(cut)
        self.scene.render.image_settings.color_mode = "RGBA" if cut else "RGB"

    def move(self,frame):
        if self.illuminator and frame.get("probe"):
            intensity=frame["probe"]["optics"]["light"]
            for light in self.illuminator:
                light.energy=.12*intensity
        for i,pose in frame["pose"].items():
            ob=self.anchors[i]
            ob.location=pose[:3]
            ob.rotation_quaternion=pose[3:7]
        for lead in self.leads:
            lead.update()
        if frame.get("digits"):
            for ob,digit,mask in self.indicators:
                hidden = not (frame["digits"][digit] & mask)
                ob.hide_render = hidden
                ob.hide_viewport = hidden
        for name,(ob,g) in self.fluids.items():
            spec=frame.get("liquid",{}).get(name)
            visible=bool(spec) if "liquid" in frame else ("bottle" in name)
            ob.hide_render=not visible
            if visible and spec:
                ob.location=spec[:3]
                a,b,c=spec[3:6]
                r=a/g["size"][0]
                ob.scale=(r,r,b/g["size"][1] if g["shape"]=="cylinder" else r)

    def render(self,out,view):
        self.view(self.tracked,view)
        self.scene.render.filepath=str(out)
        bpy.ops.render.render(write_still=True)

    def panorama(self,out):
        self.view(self.tracked,self.doc["shots"]["room"])
        cam = self.tracked
        cam.location = self.doc["panorama"]
        cam.rotation_euler = (math.pi/2,0.,0.)
        cam.data.type = "PANO"
        cam.data.panorama_type = "EQUIRECTANGULAR"
        cam.data.dof.use_dof = False
        self.scene.render.resolution_y = self.scene.render.resolution_x//2
        self.scene.node_tree.nodes["Lens falloff"].inputs[0].default_value = 0.
        self.scene.render.filepath = str(out)
        bpy.ops.render.render(write_still=True)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("data",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--frames",type=Path)
    parser.add_argument("--width",type=int,default=2880)
    parser.add_argument("--samples",type=int,default=128)
    parser.add_argument("--names",nargs="+")
    parser.add_argument("--begin",type=int,default=0)
    parser.add_argument("--limit",type=int)
    parser.add_argument("--save",action="store_true")
    parser.add_argument("--panorama",action="store_true")
    opt=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    opt.output.mkdir(exist_ok=True,parents=True)
    model=Studio(load(opt.data))
    setup_render(model.scene,opt.width,opt.samples)
    # Packed downloads do not contain staging directories or machine paths.
    if opt.save:
        model.view(model.cameras["room"],model.doc["shots"]["room"])
        model.scene.render.filepath="//"
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=str(opt.output/(opt.data.stem+".blend")),compress=True)
    if opt.panorama:
        model.panorama(opt.output/"panorama.png")
    elif opt.frames:
        frames=load(opt.frames)
        if model.doc["task"]=="probe.measure":
            # Resolve the 100 nm film in Cycles' single-precision ray tests.
            # Move the entire scene, including every camera, as a unit.
            origin=bpy.data.objects.new("Measurement origin",None)
            model.scene.collection.objects.link(origin)
            for obj in list(model.scene.objects):
                if obj.parent is None and obj != origin:
                    obj.parent=origin
            origin.location.z=-1.
        for i in range(opt.begin,min(len(frames),opt.limit or len(frames))):
            row=frames[i]
            model.move(row)
            model.render(opt.output/(f"{i:04d}.png"),row["view"])
    else:
        for key in opt.names or model.doc["shots"]:
            model.render(opt.output/(key+".png"),model.doc["shots"][key])


if __name__=="__main__":
    main()
