"""Metric wear and machining in the local coordinates of instrument parts."""
from .fabrication_finishes import grain, scratches


def finish(material, rough, spread, height, contrast=None, clear=0):
    """Retain smaller variation on enamel and satin metal than rubber."""
    inputs = material.node_tree.nodes["Principled BSDF"].inputs
    inputs["Coat Weight"].default_value = clear
    inputs["Coat Roughness"].default_value = rough*.55
    ramp = inputs["Roughness"].links[0].from_node.inputs
    ramp["To Min"].default_value = rough-spread
    ramp["To Max"].default_value = rough+spread
    bump = inputs["Normal"].links[0].from_node.inputs
    bump["Distance"].default_value = height
    if contrast is not None:
        ramp = inputs["Base Color"].links[0].from_node.color_ramp
        for i,stop in enumerate(ramp.elements):
            factor = 1+contrast*(2*i-1)
            stop.color = (*(v*factor for v in material.diffuse_color[:3]),1)


def turned(material, base, amplitude, pitch, depth):
    """Tool path follows a lathe in radius and height, even as a part moves."""
    nodes = material.node_tree.nodes
    link = material.node_tree.links.new
    inputs = nodes["Principled BSDF"].inputs
    coords = nodes.new("ShaderNodeTexCoord")
    radial = nodes.new("ShaderNodeVectorMath")
    radial.operation = "MULTIPLY"
    link(coords.outputs["Object"],radial.inputs[0])
    radial.inputs[1].default_value = (1.,1.,0.)
    length = nodes.new("ShaderNodeVectorMath")
    length.operation = "LENGTH"
    link(radial.outputs[0],length.inputs[0])
    axes = nodes.new("ShaderNodeSeparateXYZ")
    link(coords.outputs["Object"],axes.inputs[0])
    cross = nodes.new("ShaderNodeCombineXYZ")
    link(length.outputs["Value"],cross.inputs["X"])
    link(axes.outputs["Z"],cross.inputs["Y"])
    noise = nodes.new("ShaderNodeTexNoise")
    noise.noise_dimensions = "2D"
    link(cross.outputs[0],noise.inputs["Vector"])
    noise.inputs["Scale"].default_value = 1/pitch
    noise.inputs["Detail"].default_value = 1.4
    rough = nodes.new("ShaderNodeMapRange")
    rough.inputs["To Min"].default_value = base-amplitude
    rough.inputs["To Max"].default_value = base+amplitude
    link(noise.outputs[0],rough.inputs["Value"])
    link(rough.outputs[0],inputs["Roughness"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = depth
    link(noise.outputs[0],bump.inputs["Height"])
    link(inputs["Normal"].links[0].from_socket,bump.inputs["Normal"])
    link(bump.outputs["Normal"],inputs["Normal"])
    tangent = nodes.new("ShaderNodeTangent")
    tangent.direction_type = "RADIAL"
    tangent.axis = "Z"
    link(tangent.outputs[0],inputs["Tangent"])
    inputs["Anisotropic"].default_value = .32


def customize(room, state, originals, materials):
    for key,rough,spread,depth in [
            ("silver",.223,.046,.000004), ("steel",.264,.042,.000006),
            ("chrome",.127,.024,.000003), ("aluminum",.259,.047,.000005),
            ("pe_bellows",.187,.033,.000003), ("pe_oxide",.206,.066,.000016),
            ("pe_turned",.173,.031,.000004), ("pe_etched",.22,.041,.000004),
            ("pe_stainless",.277,.049,.000009), ("pe_baffle",.361,.032,.000007)]:
        finish(materials[key],rough,spread,depth,.031)
    finish(materials["pe_face"],.166,.038,.000009,.04,.22)
    finish(materials["pe_mask"],.593,.043,.000036,.16)
    finish(materials["pe_cabinet"],.264,.036,.000018,.054,.142)
    finish(materials["pe_shell"],.279,.038,.000022,.026,.13)
    finish(materials["pe_coater"],.275,.037,.000047,.095,.08)
    finish(materials["pe_relay"],.354,.047,.000044,.087)
    finish(materials["pe_epoxy"],.313,.059,.000024,.06,.07)
    grain(materials["pe_hammer"],.40,.000117)
    finish(materials["pe_hammer"],.281,.038,.000086,.298,.22)
    # The bowl, motor and flange are surfaces of revolution. The similarly
    # finished but planar worktop keeps directional instead of radial grain.
    if room.name=="spin":
        turned(materials["pe_turned"],.117,.049,.00021,.0000011)
        turned(materials["pe_etched"],.205,.142,.000105,.0000027)
    elif room.name=="lid":
        turned(materials["pe_turned"],.237,.081,.00013,.0000021)
    else:
        grain(materials["pe_liner"],.016,.000004)
        finish(materials["pe_liner"],.304,.036,.000004)
    for key,scale in (("pe_epoxy",1.15),("pe_stainless",1.82),("pe_oxide",2.6)):
        scratches(materials[key],scale)

