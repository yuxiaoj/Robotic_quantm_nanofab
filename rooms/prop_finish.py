"""Mould texture, handling marks and paper finishes on lab accessories."""
import bpy


_ROOMS = {"nikon", "zeiss", "bonder", "transfer", "montana", "atto-free", "atto-fiber", "afm"}
_CASES = {
    "plastic", "black", "white", "ivory", "cream", "bezel", "pc_trim", "bin_pp",
    "fb_bobbin", "fb_bakelite", "fb_cobalt", "fb_navy", "fb_oxblood", "marker_shell",
    "marker_green", "hub_blue", "yellow", "blue", "green", "red", "orange", "wash_cap",
    "sink_epoxy", "chair_vinyl",
}
_GRIPS = {"rubber", "gasket", "bulb_rubber", "mouse_grip", "nitrile", "fb_foam",
          "vinyl_blue", "cutter_collar"}
_CLEAR = {"wash_poly", "acrylic", "fb_plastic", "stock_poly", "carrier_blue", "screwhandle",
          "tinted_sash", "afm_hdpe", "cypher_filter", "wash_flask"}
_PAPER = {"paper", "parcel_label", "sticky", "stock", "fb_postit", "fb_grid", "slide_box",
          "thermal", "security", "warning", "carton_fiber"}


def _noise(tree, coord, scale, detail, label, xy):
    tex = tree.nodes.new("ShaderNodeTexNoise")
    tex.label = label
    tex.location = xy
    tex.inputs["Scale"].default_value = scale
    tex.inputs["Detail"].default_value = detail
    tree.links.new(coord, tex.inputs["Vector"])
    return tex


def _ramp(tree, value, lo, hi, xy):
    node = tree.nodes.new("ShaderNodeMapRange")
    node.location = xy
    node.clamp = True
    node.inputs["From Min"].default_value = lo
    node.inputs["From Max"].default_value = hi
    tree.links.new(value, node.inputs["Value"])
    return node.outputs[0]


def _handling():
    """Reusable metric masks in each rigid object's frame."""
    tree = bpy.data.node_groups.new("Mould grain and handling", "ShaderNodeTree")
    node, link = tree.nodes.new, tree.links.new
    for name in ("Polish", "Scuffs", "Grain"):
        tree.interface.new_socket(name=name, in_out="OUTPUT", socket_type="NodeSocketFloat")
    out = node("NodeGroupOutput")
    out.location = (440, 0)
    uv = node("ShaderNodeTexCoord")
    uv.location = (-1150, 180)
    seed = node("ShaderNodeObjectInfo")
    seed.location = (-1150, -72)
    shift = node("ShaderNodeVectorMath")
    shift.operation = "ADD"
    shift.location = (-954, 82)
    link(uv.outputs["Object"], shift.inputs[0])
    link(seed.outputs["Random"], shift.inputs[1])
    pos = shift.outputs[0]
    rubbed = _noise(tree, pos, 54, 3.6, "Finger polish", (-710, 378))
    rubbed.inputs["Distortion"].default_value = .6
    polish = _ramp(tree, rubbed.outputs[0], .51, .74, (-245, 357))
    link(polish, out.inputs["Polish"])
    # Stretched noise isolates broken hairlines a few millimetres long.
    # Bias the cut direction so a carton or grip can be seen from any side.
    rotation = node("ShaderNodeVectorRotate")
    rotation.rotation_type = "EULER_XYZ"
    rotation.location = (-755, 43)
    rotation.inputs["Rotation"].default_value = (.17, -.21, .81)
    link(pos, rotation.inputs["Vector"])
    stretch = node("ShaderNodeVectorMath")
    stretch.operation = "MULTIPLY"
    stretch.location = (-555, 17)
    stretch.inputs[1].default_value = (84., 1920., 129.)
    link(rotation.outputs[0], stretch.inputs[0])
    scuffs = _noise(tree, stretch.outputs[0], 1., 1., "Short abrasions", (-357, 24))
    hairlines = _ramp(tree, scuffs.outputs[0], .697, .777, (-146, -11))
    patch = node("ShaderNodeMath")
    patch.operation = "MULTIPLY"
    patch.location = (97, 132)
    link(polish, patch.inputs[0])
    link(hairlines, patch.inputs[1])
    link(patch.outputs[0], out.inputs["Scuffs"])
    grain = _noise(tree, pos, 1080, 1.4, "Mould texture", (-665, -318))
    link(grain.outputs[0], out.inputs["Grain"])
    return tree


def _keep(tree, old, new):
    if old.links:
        tree.links.new(old.links[0].from_socket, new)
    else:
        new.default_value = old.default_value


def _grip_ends(tree, rubbed, color):
    """Lighten the rubbed patches near the lip and heel of each grip."""
    node, link = tree.nodes.new, tree.links.new
    axes = node("ShaderNodeSeparateXYZ")
    axes.location = (-620, 742)
    link(tree.nodes["Texture Coordinate"].outputs["Generated"], axes.inputs[0])
    center = node("ShaderNodeMath")
    center.operation = "SUBTRACT"
    center.location = (-443, 742)
    link(axes.outputs["Y"], center.inputs[0])
    center.inputs[1].default_value = .5
    distance = node("ShaderNodeMath")
    distance.operation = "ABSOLUTE"
    distance.location = (-260, 742)
    link(center.outputs[0], distance.inputs[0])
    edge = node("ShaderNodeMath")
    edge.operation = "MULTIPLY"
    edge.location = (160, 742)
    link(_ramp(tree, distance.outputs[0], .32, .50, (-55, 742)), edge.inputs[0])
    link(rubbed.outputs["Polish"], edge.inputs[1])
    fade = node("ShaderNodeMixRGB")
    fade.location = (335, 596)
    fade.blend_type = "ADD"
    link(edge.outputs[0], fade.inputs[0])
    _keep(tree, color, fade.inputs[1])
    fade.inputs[2].default_value = (.083, .073, .054, 1.)
    link(fade.outputs[0], color)


def _polymer(mat, group, name):
    tree = mat.node_tree
    node, link = tree.nodes.new, tree.links.new
    bsdf = tree.nodes["Principled BSDF"]
    inputs = bsdf.inputs
    if name == "vinyl_blue":
        # Make room beyond the pre-existing workstation wear nodes.
        for texture in tree.nodes:
            texture.location.x -= 760
    rubbed = node("ShaderNodeGroup")
    rubbed.name = "Handling"
    rubbed.location = (-461, -565)
    rubbed.node_tree = group
    soft, clear = name in _GRIPS, name in _CLEAR
    # Clean acrylic collects a hazy film. On matte ABS or elastomer the
    # same handling smooths the peaks left by the mould and sharpens glints.
    oil = node("ShaderNodeMath")
    oil.operation = "MULTIPLY_ADD"
    oil.location = (5, -154)
    link(rubbed.outputs["Polish"], oil.inputs[0])
    oil.inputs[1].default_value = .024 if clear else (-.22 if soft else -.145)
    if name == "wash_poly":
        # A narrow haze range on the frosted bottle avoids sharp patches
        # in the refracted view of the liquid after denoising.
        oil.inputs[2].default_value = .197
    else:
        _keep(tree, inputs["Roughness"], oil.inputs[2])
    scatter = node("ShaderNodeMath")
    scatter.operation = "MULTIPLY_ADD"
    scatter.location = (200, -192)
    link(rubbed.outputs["Scuffs"], scatter.inputs[0])
    scatter.inputs[1].default_value = .017 if clear else .38
    link(oil.outputs[0], scatter.inputs[2])
    link(scatter.outputs[0], inputs["Roughness"])
    if not clear:
        wear = node("ShaderNodeMixRGB")
        wear.location = (141, 273)
        wear.blend_type = "ADD"
        wear.use_clamp = True
        link(rubbed.outputs["Scuffs"], wear.inputs[0])
        _keep(tree, inputs["Base Color"], wear.inputs[1])
        wear.inputs[2].default_value = (.094, .086, .073, 1.)
        link(wear.outputs[0], inputs["Base Color"])
    relief = node("ShaderNodeBump")
    relief.location = (173, -456)
    relief.inputs["Strength"].default_value = .6
    relief.inputs["Distance"].default_value = .000003 if clear else (.00007 if soft else .000032)
    link(rubbed.outputs["Grain"], relief.inputs["Height"])
    if inputs["Normal"].links:
        _keep(tree, inputs["Normal"], relief.inputs["Normal"])
    link(relief.outputs[0], inputs["Normal"])
    if soft:
        inputs["Sheen Weight"].default_value = .06
    if name in ("vinyl_blue", "cutter_collar"):
        # The blue sleeve already has a map of fingerprints and cuts.
        # Coarser stippling and local scuffing break up the long highlight.
        oil.inputs[1].default_value = .19
        wear.inputs[2].default_value = (.31, .27, .21, 1.)
        relief.inputs["Distance"].default_value = .00019
        _grip_ends(tree, rubbed, inputs["Base Color"])
    if name in ("wash_cap", "wash_poly"):
        inputs["Subsurface Weight"].default_value = .29
        inputs["Subsurface Radius"].default_value = (1., .92, .66)
        inputs["Subsurface Scale"].default_value = .0018
    bsdf.location.x = 540
    if "Light Path" in tree.nodes:
        tree.nodes["Light Path"].location = (540, 760)
        tree.nodes["Transparent BSDF"].location = (540, 440)
        tree.nodes["Mix Shader"].location = (835, 480)
    tree.nodes["Material Output"].location.x = 1060


def _paper(mat, carton):
    """Small undulations of the outer ply beneath the printed image or flutes."""
    tree = mat.node_tree
    bsdf = tree.nodes["Principled BSDF"]
    normal = bsdf.inputs["Normal"]
    coord = tree.nodes["Texture Coordinate"].outputs["Object"]
    wrinkle = _noise(tree, coord, 72 if carton else 140, 1.8,
                     "Creased stock", (-500, -940))
    wrinkle.inputs["Distortion"].default_value = .95
    bump = tree.nodes.new("ShaderNodeBump")
    bump.location = (294, -636)
    bump.inputs["Distance"].default_value = .00034 if carton else .00013
    _keep(tree, normal, bump.inputs["Normal"])
    tree.links.new(wrinkle.outputs[0], bump.inputs["Height"])
    tree.links.new(bump.outputs[0], normal)
    bsdf.inputs["Sheen Weight"].default_value = .115 if carton else .065
    if carton:
        # Loosen the regularity of the fine flutes without losing the
        # scored edges and crushed corners of the box model.
        embossed = tree.nodes["Bump.001"]
        tree.links.new(wrinkle.outputs[0], embossed.inputs["Strength"])


def apply(room, materials):
    """Dress accessories, preserving the display, instrument and jacket shaders."""
    if room.name not in _ROOMS:
        return
    group = _handling()
    if "flush_cutters" in room.bodies:
        # These red sleeves share the storage rack's colour in the layout.
        # Give only the cutter parts their own elastomer material.
        from .finishes import shade
        from .scene import Material
        collar = shade("cutter_collar", Material("a92935", 0., .42, "plastic"))
        _polymer(collar, group, "cutter_collar")
        for arm in ("flush_cutters", "cutter_arm"):
            for band in ("rack_red", "red"):
                bpy.data.objects[arm + " · " + band].active_material = collar
    for name, mat in materials.items():
        finish = room.materials[name]
        if finish.emission:
            continue
        if name in _CASES or name in _GRIPS or name in _CLEAR:
            _polymer(mat, group, name)
        elif name in _PAPER or finish.style.startswith("decal_") or finish.style == "cardboard":
            _paper(mat, finish.style == "cardboard")
        elif name in ("fb_wound_clear", "fb_polyimide"):
            from .microscopy_finish import tape_winding
            tape_winding(mat)
        elif name in ("parcel_seal", "parcel_honey", "tape"):
            _paper(mat, False)
            if name != "tape":
                tree = mat.node_tree
                tree.nodes["Bump"].inputs["Distance"].default_value = .00011
                tree.nodes["Principled BSDF"].inputs["Sheen Weight"].default_value = 0.
