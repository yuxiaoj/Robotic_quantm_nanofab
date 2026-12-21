"""Cycles equivalents of the tap atlas and the post's transverse bore."""
from pathlib import Path
from runpy import run_path


def brushed_surface():
    import bpy

    name = "Room · tapped_surface"
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    metal = tree.nodes["Principled BSDF"]
    metal.inputs["Base Color"].default_value = (.49,.50,.50,1)
    metal.inputs["Metallic"].default_value = .97
    metal.inputs["Roughness"].default_value = .35
    nodes,links = tree.nodes,tree.links
    position = nodes.new("ShaderNodeNewGeometry")
    stretch = nodes.new("ShaderNodeVectorMath")
    stretch.operation = "MULTIPLY"
    stretch.inputs[1].default_value = (32.,7900.,400.)
    links.new(position.outputs["Position"],stretch.inputs[0])
    grain = nodes.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value = 1.
    grain.inputs["Detail"].default_value = 1.7
    links.new(stretch.outputs[0],grain.inputs["Vector"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = .16
    bump.inputs["Distance"].default_value = .000016
    links.new(grain.outputs["Fac"],bump.inputs["Height"])
    links.new(bump.outputs["Normal"],metal.inputs["Normal"])
    return mat


def table_skin():
    import bpy

    atlas = bpy.data.objects["newport_surface"]
    atlas.hide_render = True
    source = Path(__file__).resolve().parents[2]/"rooms/photoptics_board.py"
    drill = run_path(str(source))["drilled_tile"]
    brushed_surface()
    cache = {}
    for x in range(-47,48,8):
        for y in range(1,48,8):
            size = min(8,48-x),min(8,48-y)
            if size not in cache:
                cache[size] = drill(*size)
            patch = bpy.data.objects.new("Stainless table",cache[size])
            atlas.users_collection[0].objects.link(patch)
            patch.location = (x*.0254,y*.0254,.900)


def drill_post():
    import bpy
    import bmesh

    post = bpy.data.objects["optical_post"]
    ends = [bpy.data.objects[f"post_bore{i}"] for i in (-1,1)]
    bpy.context.view_layer.update()
    p,q = [ob.matrix_world.translation for ob in ends]
    if (p-q).length<.012:
        return
    data = bpy.data.meshes.new("Cross bore")
    bm = bmesh.new()
    bmesh.ops.create_cone(bm,cap_ends=True,cap_tris=False,segments=48,
                          radius1=.0016,radius2=.0016,depth=.0254)
    bm.to_mesh(data)
    bm.free()
    drill = bpy.data.objects.new("Drill",data)
    post.users_collection[0].objects.link(drill)
    drill.location = .5*(q+p)
    drill.rotation_mode = "QUATERNION"
    drill.rotation_quaternion = (q-p).to_track_quat("Z","Y")
    drill.parent = post
    drill.matrix_parent_inverse = post.matrix_world.inverted()
    drill.hide_render = True
    cut = post.modifiers.new("Transverse bore","BOOLEAN")
    cut.object = drill
    cut.operation = "DIFFERENCE"
    cut.solver = "EXACT"
    for ob in ends:
        ob.hide_render = True


def finish(task,seed):
    table_skin()
    drill_post()
