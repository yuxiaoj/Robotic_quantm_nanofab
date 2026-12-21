"""Cycles materials in physical scale. Object coordinates follow moving props."""
import bpy

from .scene import ROOT, Material


def linear(t):
    return t/12.92 if t<=.04045 else ((t+.055)/1.055)**2.4


# Frequency / m, bump height / m, colour variation, roughness variation.
SURFACES = {
    "acoustic": (276,.0011,.29,.085),
    "brushed": (1280,.000032,.06,.232),
    "cardboard": (1460,.00018,.34,.155),
    "cloth": (2360,.00027,.21,.147),
    "foil": (224,.00077,.05,.168),
    "paint": (964,.000052,.068,.104),
    "paper": (2100,.000047,.105,.11),
    "plastic": (2450,.000024,.064,.11),
    "powder": (1250,.000078,.105,.164),
    "rubber": (1720,.000065,.139,.12),
    "steel": (1280,.000016,.054,.24),
    "vinyl": (450,.00010,.32,.122),
    "wallcoat": (690,.00034,.092,.165),
    "wood": (156,.00008,.31,.21),
}


def shade(name,finish):
    mat=bpy.data.materials.new("Room · "+name)
    rgb=tuple(linear(c) for c in finish.rgb)
    mat.use_nodes=True
    mat.diffuse_color=(*rgb,1)
    nodes, link=mat.node_tree.nodes, mat.node_tree.links.new
    bsdf=nodes.get("Principled BSDF")
    inputs=bsdf.inputs
    inputs["Base Color"].default_value=mat.diffuse_color
    inputs["Roughness"].default_value=finish.rough
    inputs["Metallic"].default_value=finish.metal
    inputs["Transmission Weight"].default_value=finish.transmission
    inputs["Emission Color"].default_value=mat.diffuse_color
    inputs["Emission Strength"].default_value=finish.emission
    style=finish.style
    backlit = style.startswith("decal_") and finish.emission > 0.
    if style.startswith("display_") or backlit:
        inputs["Base Color"].default_value=(.002,.002,.002,1.)
        glossy = style in ("display_ribbons","display_arcs","display_off")
        inputs["IOR"].default_value=1.53 if glossy else 1.38
        uv=nodes.new("ShaderNodeTexCoord")
        film=nodes.new("ShaderNodeTexNoise")
        film.inputs["Scale"].default_value=9
        film.inputs["Roughness"].default_value=.56
        film.inputs["Detail"].default_value=3.
        film.inputs["Distortion"].default_value=1.4
        link(uv.outputs["Object"],film.inputs["Vector"])
        rough=nodes.new("ShaderNodeMapRange")
        rough.inputs["From Min"].default_value=.54
        rough.inputs["From Max"].default_value=.76
        rough.inputs["To Min"].default_value=.046 if glossy else .19
        rough.inputs["To Max"].default_value=.112 if glossy else .29
        link(film.outputs["Fac"],rough.inputs["Value"])
        link(rough.outputs["Result"],inputs["Roughness"])
        tex=nodes.new("ShaderNodeTexImage")
        tex.image=bpy.data.images.load(str(ROOT/"rooms/output/textures"/(style+".png")),check_existing=True)
        tex.image.pack()
        link(tex.outputs["Color"],inputs["Emission Color"])
        if not backlit:
            inputs["Emission Strength"].default_value=1.33 if glossy else 1.7
        return mat
    if style=="glass" and finish.transmission>.80:
        # With refractive caustics disabled, let direct illumination pass
        # through thin clear carriers. Camera rays still refract at each wall.
        path=nodes.new("ShaderNodeLightPath")
        clear=nodes.new("ShaderNodeBsdfTransparent")
        clear.inputs["Color"].default_value=(*(c**.25*.955 for c in rgb),1.)
        mix=nodes.new("ShaderNodeMixShader")
        link(path.outputs["Is Shadow Ray"],mix.inputs[0])
        link(bsdf.outputs[0],mix.inputs[1])
        link(clear.outputs[0],mix.inputs[2])
        link(mix.outputs[0],nodes["Material Output"].inputs["Surface"])
        return mat
    printed = style.startswith("decal_")
    twill = style == "decal_entrance_twill"
    if printed:
        style="cloth" if twill else "paper"
    if style not in SURFACES:
        return mat
    scale,distance,variance,scatter=SURFACES[style]
    if name=="vinyl":
        # Wax smooths the aggregate on the cream room floors.
        distance, variance, scatter = .000037, .21, .066
    coords=nodes.new("ShaderNodeTexCoord")
    coords.location=(-1150,0)
    attr=coords.outputs["Object"]
    if twill:
        # Sample grain in the sewn panel's rest frame so it travels with
        # the folds as the fabric bends. The grazing lobe is dyed yarn.
        mapping=nodes.new("ShaderNodeVectorMath")
        mapping.operation="MULTIPLY"
        mapping.location=(-940,300)
        link(coords.outputs["UV"],mapping.inputs[0])
        mapping.inputs[1].default_value=(.67,2.397,1.)
        attr=mapping.outputs[0]
        inputs["Sheen Weight"].default_value=.34
        inputs["Sheen Roughness"].default_value=.40
        inputs["Sheen Tint"].default_value=(.28,.38,.57,1.)
        inputs["Specular IOR Level"].default_value=.23
    if style in ("wood","brushed"):
        mapping=nodes.new("ShaderNodeVectorMath")
        mapping.location=(-940,300)
        mapping.operation="MULTIPLY"
        link(attr,mapping.inputs[0])
        mapping.inputs[1].default_value=(1.,1.,.018) if style=="wood" else (.017,1.86,1.7)
        attr=mapping.outputs[0]
        if style=="brushed":
            inputs["Anisotropic"].default_value=.36
    fine=nodes.new("ShaderNodeTexNoise")
    fine.location=(-720,260)
    fine.inputs["Scale"].default_value=scale
    fine.inputs["Roughness"].default_value=.595
    fine.inputs["Detail"].default_value=2.4
    if style=="wood":
        fine.inputs["Distortion"].default_value=2.1
    link(attr,fine.inputs["Vector"])
    micro=fine.outputs["Fac"]
    # A second frequency creates faint patches in the specular lobe.
    patches=nodes.new("ShaderNodeTexNoise")
    patches.location=(-720,-20)
    patches.inputs["Scale"].default_value=86 if style=="brushed" else 29
    patches.inputs["Detail"].default_value=5.
    link(attr if twill else coords.outputs["Object"],patches.inputs["Vector"])
    mix=nodes.new("ShaderNodeMixRGB")
    mix.location=(-528,18)
    mix.inputs[0].default_value=.58
    link(micro,mix.inputs[1])
    link(patches.outputs[0],mix.inputs[2])
    ramp=nodes.new("ShaderNodeValToRGB")
    ramp.location=(-285,360)
    for element,sign in zip(ramp.color_ramp.elements,(-1,1)):
        element.position=.5+sign*.295
        element.color=(*(min(1.,c*(1+sign*variance)) for c in rgb),1)
    source=micro if style in ("vinyl","acoustic","wood") else mix.outputs[0]
    link(source,ramp.inputs[0])
    link(ramp.outputs[0],inputs["Base Color"])
    rough=nodes.new("ShaderNodeMapRange")
    rough.location=(-260,66)
    rough.inputs["From Min"].default_value=.24
    rough.inputs["From Max"].default_value=.76
    rough.inputs["To Min"].default_value=max(.046,finish.rough-scatter)
    rough.inputs["To Max"].default_value=min(1.,finish.rough+scatter)
    link(mix.outputs[0],rough.inputs[0])
    link(rough.outputs[0],inputs["Roughness"])
    bump=nodes.new("ShaderNodeBump")
    bump.location=(-240,-214)
    bump.inputs["Strength"].default_value=.42
    bump.inputs["Distance"].default_value=distance
    if style=="foil":
        crease=nodes.new("ShaderNodeTexVoronoi")
        crease.location=(-507,-241)
        crease.feature="DISTANCE_TO_EDGE"
        crease.inputs["Scale"].default_value=scale*.44
        link(attr,crease.inputs["Vector"])
        micro=crease.outputs[0]
        bump.inputs["Strength"].default_value=.96
    link(micro,bump.inputs["Height"])
    link(bump.outputs["Normal"],inputs["Normal"])
    if style=="cardboard":
        from .cartons import corrugation
        mix.inputs[0].default_value=.33
        corrugation(mat,coords,patches)
    if printed:
        tex=nodes.new("ShaderNodeTexImage")
        tex.location=(-530,680)
        tex.image=bpy.data.images.load(str(ROOT/"rooms/output/textures"/(finish.style+".png")),
                                       check_existing=True)
        tex.image.pack()
        tex.extension="REPEAT" if twill else "EXTEND"
        if twill:
            # Raised stitching and the twill slubs share the albedo map.
            yarn=nodes.new("ShaderNodeBump")
            yarn.location=(14,-250)
            yarn.inputs["Distance"].default_value=.0011
            yarn.inputs["Strength"].default_value=.68
            link(tex.outputs["Color"],yarn.inputs["Height"])
            link(bump.outputs["Normal"],yarn.inputs["Normal"])
            link(yarn.outputs["Normal"],inputs["Normal"])
        ink=nodes.new("ShaderNodeMixRGB")
        ink.location=(6,523)
        ink.blend_type="MULTIPLY"
        ink.inputs[0].default_value=1.
        link(tex.outputs["Color"],ink.inputs[1])
        link(ramp.outputs[0],ink.inputs[2])
        link(ink.outputs[0],inputs["Base Color"])
    return mat


def panda_fingers(shells):
    """Satin alloy and molded pads. Round the shading across the CAD edges."""
    alloy = shade("Panda alloy", Material("c2c6ca", .79, .31, "brushed"))
    nodes = alloy.node_tree.nodes
    nodes["Bump"].inputs["Distance"].default_value = .000008
    nodes["Map Range"].inputs["To Min"].default_value = .27
    nodes["Map Range"].inputs["To Max"].default_value = .42
    pad = shade("Panda elastomer", Material("303135", 0., .46, "rubber"))
    pad.node_tree.nodes["Bump"].inputs["Distance"].default_value = .00014
    pad.node_tree.nodes["Principled BSDF"].inputs["Sheen Weight"].default_value = .115
    for mat in (alloy, pad):
        nodes, link = mat.node_tree.nodes, mat.node_tree.links.new
        bevel = nodes.new("ShaderNodeBevel")
        bevel.inputs["Radius"].default_value = .00028
        link(bevel.outputs[0], nodes["Bump"].inputs["Normal"])
        # Allow a little edge wear where the surface normal turns sharply.
        edge = nodes.new("ShaderNodeVectorMath")
        edge.operation = "DISTANCE"
        link(bevel.outputs[0], edge.inputs[0])
        link(nodes.new("ShaderNodeNewGeometry").outputs["Normal"], edge.inputs[1])
        color = nodes["Principled BSDF"].inputs["Base Color"]
        wear = nodes.new("ShaderNodeMixRGB")
        wear.blend_type = "ADD"
        link(edge.outputs["Value"], wear.inputs[0])
        link(color.links[0].from_socket, wear.inputs[1])
        wear.inputs[2].default_value = (.15, .145, .14, 1.)
        link(wear.outputs[0], color)
    for obj in shells:
        for slot, mat in zip(obj.material_slots, (alloy, pad)):
            slot.link = "OBJECT"
            slot.material = mat


def horizontal_mask(mat, bounds, name):
    """Project a generated mask onto the physical XY extent of one surface."""
    nodes, link = mat.node_tree.nodes, mat.node_tree.links.new
    x0, x1, y0, y1 = bounds
    width, depth = x1-x0, y1-y0
    coords = nodes.new("ShaderNodeTexCoord")
    coords.location = (-1185,-480)
    mapping = nodes.new("ShaderNodeVectorMath")
    mapping.operation = "MULTIPLY_ADD"
    mapping.location = (-980,-480)
    link(coords.outputs["Object"],mapping.inputs[0])
    mapping.inputs[1].default_value = (1/width,1/depth,0.)
    mapping.inputs[2].default_value = (-x0/width,-y0/depth,0.)
    tex = nodes.new("ShaderNodeTexImage")
    tex.location = (-775,-480)
    file = ROOT/"rooms/output/textures"/(name+".png")
    tex.image = bpy.data.images.load(str(file),check_existing=True)
    tex.image.colorspace_settings.name = "Non-Color"
    tex.image.pack()
    tex.extension = "CLIP"
    link(mapping.outputs["Vector"],tex.inputs["Vector"])
    return tex


def worktop(room, mat):
    """Layer scored lines, adhesive and exposed substrate into the laminate."""
    from .laminate import PALETTE

    nodes, link = mat.node_tree.nodes, mat.node_tree.links.new
    inputs = nodes["Principled BSDF"].inputs
    tex = horizontal_mask(mat,room.desk,"wear_"+room.name)
    channels = nodes.new("ShaderNodeSeparateColor")
    channels.location = (-460,-480)
    link(tex.outputs["Color"],channels.inputs["Color"])
    for i, rgb in enumerate(PALETTE[room.name]):
        mix = nodes.new("ShaderNodeMixRGB")
        mix.label = ("Undercoat","Adhesive residue","Tool marks")[i]
        mix.location = (i*196,330)
        link(channels.outputs[i],mix.inputs[0])
        link(inputs["Base Color"].links[0].from_socket, mix.inputs[1])
        mix.inputs[2].default_value = (*rgb,1)
        link(mix.outputs[0],inputs["Base Color"])
    # Grooves and chips are recessed. Old adhesive stands slightly proud.
    height = nodes.new("ShaderNodeVectorMath")
    height.operation = "DOT_PRODUCT"
    height.location = (35,-400)
    height.inputs[1].default_value = (-.94,.19,-.21)
    link(tex.outputs[0],height.inputs[0])
    bump = nodes.new("ShaderNodeBump")
    bump.location = (410,-130)
    bump.inputs["Distance"].default_value = .00031
    link(height.outputs["Value"],bump.inputs["Height"])
    link(inputs["Normal"].links[0].from_socket,bump.inputs["Normal"])
    link(bump.outputs[0],inputs["Normal"])
    rough = nodes.new("ShaderNodeMath")
    rough.operation = "MULTIPLY_ADD"
    rough.location = (410,100)
    link(height.outputs["Value"],rough.inputs[0])
    rough.inputs[1].default_value = -.34
    link(inputs["Roughness"].links[0].from_socket,rough.inputs[2])
    link(rough.outputs[0],inputs["Roughness"])
    nodes["Principled BSDF"].location = (656,325)
    nodes["Material Output"].location = (990,325)


def tiles(room,mat):
    """Vinyl composition tile joints and slight batch-to-batch value changes."""
    nodes,link = mat.node_tree.nodes,mat.node_tree.links.new
    inputs = nodes["Principled BSDF"].inputs
    grid = nodes.new("ShaderNodeTexBrick")
    grid.location = (-505,-512)
    grid.offset = 0.
    vals = {"Scale":1.,"Brick Width":.3048,"Row Height":.3048,
            "Mortar Size":.00062,"Mortar Smooth":.48,
            "Color1":(.87,.86,.85,1.),"Color2":(1.015,1.02,1.018,1.),
            "Mortar":(.44,.43,.42,1.)}
    if room.desk:
        vals.update({"Mortar Size":.00089,"Mortar":(.27,.259,.24,1.)})
    for name,val in vals.items():
        grid.inputs[name].default_value=val
    coords=nodes.new("ShaderNodeTexCoord")
    coords.location = (-753,-512)
    link(coords.outputs["Object"],grid.inputs["Vector"])
    mix=nodes.new("ShaderNodeMixRGB")
    mix.location = (23,318)
    mix.blend_type="MULTIPLY"
    mix.inputs[0].default_value=1.
    link(inputs["Base Color"].links[0].from_socket,mix.inputs[1])
    link(grid.outputs["Color"],mix.inputs[2])
    link(mix.outputs[0],inputs["Base Color"])
    bump=nodes.new("ShaderNodeBump")
    bump.location = (34,-146)
    bump.invert = True
    bump.inputs["Distance"].default_value=.00042
    link(inputs["Normal"].links[0].from_socket, bump.inputs["Normal"])
    link(grid.outputs["Fac"],bump.inputs["Height"])
    link(bump.outputs["Normal"],inputs["Normal"])
    nodes["Principled BSDF"].location = (288,322)
    nodes["Material Output"].location = (602,322)
    if room.desk:
        # The optical rooms use a continuous abrasion layer across floor tape.
        tex = horizontal_mask(mat,room.bounds,"traffic_"+room.name)
        marks = nodes.new("ShaderNodeMixRGB")
        marks.label = "Shoe and castor residue"
        marks.location = (254,320)
        link(tex.outputs[0],marks.inputs[0])
        link(mix.outputs[0],marks.inputs[1])
        marks.inputs[2].default_value = (.012,.009,.006,1.)
        link(marks.outputs[0],inputs["Base Color"])
        dull = nodes.new("ShaderNodeMath")
        dull.operation = "MULTIPLY_ADD"
        dull.location = (254,55)
        link(tex.outputs[0],dull.inputs[0])
        dull.inputs[1].default_value = .89
        link(inputs["Roughness"].links[0].from_socket,dull.inputs[2])
        link(dull.outputs[0], inputs["Roughness"])
        nodes["Principled BSDF"].location = (474,322)
        nodes["Material Output"].location = (789,322)
