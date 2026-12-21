"""Cycles finishes for the photographic benches. Distances are in metres."""
import bpy
import numpy as np


# Roughness, metal fraction, manufacturing process, amount of handling.
FINISH = {
    "silver": (.198, .97, "turned", .54),
    "nickel": (.17, .98, "turned", .51),
    "brass": (.241, .94, "turned", .63),
    "chrome": (.132, 1., "polished", .34),
    "steel": (.271, .91, "turned", .61),
    "aluminum": (.311, .87, "brushed", .8),
    "brushed": (.293, .94, "brushed", .83),
    "copper": (.283, .93, "milled", .91),
    "anodized": (.293, .61, "turned", .69),
    "charcoal": (.39, .12, "powder", .26),
    "panel": (.36, .12, "powder", .68),
    "oxide": (.36, .28, "powder", .83),
    "rack_red": (.342, .26, "powder", 1.08),
    "rack_blue": (.422, .29, "powder", .87),
    "rail": (.248, .57, "polished", 1.16),
    "pump_paint": (.307, .08, "powder", .67),
    "bezel_silver": (.281, .52, "powder", .65),
    "cabinet": (.306, .56, "powder", .46),
    "cooler": (.309, .23, "powder", .58),
    "afm_plate": (.342, .97, "ground", 1.14),
    "afm_chamfer": (.217, .96, "polished", .51),
    "afm_head": (.372, .97, "cross_brushed", .63),
    "arc3_coat": (.317, .16, "powder", .29),
    "cypher_pan": (.294, .22, "powder", .41),
    "herzan": (.196, .17, "powder", .37),
    "network_coat": (.346, .22, "powder", .39),
    "switchgear": (.391, .23, "powder", .46),
    "zinc_passivated": (.359, .74, "brushed", .81),
    "#617083": (.329, .36, "powder", .54),  # InSight lid
    "#384250": (.371, .25, "powder", .46),
    "#606873": (.296, .41, "powder", .54),
}
# Frequencies along the three local axes, peak grain relief, anisotropy.
PROCESS = {
    "turned": ((351, 5230, 4920), .000002, .281),
    "brushed": ((4760, 94, 4920), .000003, .47),
    "cross_brushed": ((189, 1355, 1293), .000123, .913),
    "ground": ((946, 240, 1840), .000203, .715),
    "milled": ((2210, 48, 2960), .000007, .481),
    "polished": ((1760, 1980, 1640), .000002, .09),
    "powder": ((1730, 1730, 1730), .000012, 0.),
    "table": ((2710, 3516, 2980), .000002, .413),
}


def _marks():
    """A 250 mm swatch. RGB holds scratches, oil and clamp witness arcs."""
    size = 2048
    pitch = size / 250
    rng = np.random.default_rng(652)
    pixels = np.zeros((size, size, 4), dtype=np.float32)
    pixels[:, :, 3] = 1.
    for j in range(800):
        clamp = j < 48
        if clamp:
            center = rng.integers(0, 10, 2)*25 + rng.normal(0, .19, 2)
            radius = rng.choice((4.4, 5.1, 6.3, 10.2, 12.7))
            length = rng.uniform(.3, 4.1)*radius
        else:
            center = rng.uniform(0, 250, 2)
            radius = rng.uniform(48, 329)
            length = .4 + rng.exponential(5.7)
        t = np.linspace(0, 1, int(3*pitch*length)+1)
        angle = rng.uniform(0, 2*np.pi) + (length/radius)*t
        radial = np.stack((np.cos(angle), np.sin(angle)), axis=1)
        # Small bunched lines are left when a clamp or driver skids.
        for i in range(1+rng.poisson(.29)):
            xy = center + (radius+i*.241)*radial
            x, y = np.round(xy*pitch).astype(int).T % size
            depth = (np.sin(np.pi*t)**.4)*rng.uniform(.12, .95)
            pixels[y, x, 2 if clamp else 0] = depth

    # Broken, eccentric ridge lines inside partially transferred finger pads.
    span = np.arange(-149, 150)
    x, y = np.meshgrid(span/pitch, span/pitch)
    for _ in range(19):
        cx, cy = rng.integers(0, size, 2)
        a = rng.uniform(0, 2*np.pi)
        u, v = x*np.cos(a)-y*np.sin(a), y*np.cos(a)+x*np.sin(a)
        r = (u/rng.uniform(4, 9))**2 + (v/rng.uniform(8, 17))**2
        whorl = np.hypot(u+.029*v*v, .62*v-rng.uniform(0, 6))
        film = (.66 + .34*np.cos(whorl*rng.uniform(10, 14))) * rng.uniform(.19, .94)
        patch = np.ix_((cy+span) % size, (cx+span) % size, [1])
        pixels[patch] += (film*np.maximum(1-r, 0))[:, :, None]

    image = bpy.data.images.new("Handling marks · 250 mm", size, size, alpha=False)
    image.colorspace_settings.name = "Non-Color"
    image.pixels.foreach_set(pixels.ravel())
    image.pack()
    return image


def _process(image):
    """One editable group shared by the different alloys and coatings."""
    tree = bpy.data.node_groups.new("Machining and handling", "ShaderNodeTree")
    for direction in ("INPUT", "OUTPUT"):
        for name, kind in (("Base Color", "Color"), ("Roughness", "Float"),
                           ("Metallic", "Float"), ("Normal", "Vector")):
            tree.interface.new_socket(name=name, in_out=direction, socket_type="NodeSocket"+kind)
    for name in ("Grain", "Depth", "Wear", "Witness marks"):
        tree.interface.new_socket(name=name, in_out="INPUT",
                                  socket_type="NodeSocketVector" if name=="Grain" else "NodeSocketFloat")
    link = tree.links.new

    def node(kind, x, y):
        n = tree.nodes.new(kind)
        n.location = (200*x, 204*y)
        return n

    def value(socket, v):
        if isinstance(v, bpy.types.NodeSocket):
            link(v, socket)
        else:
            socket.default_value = v

    def op(x, y, operation, *args, vector=False):
        n = node("ShaderNodeVectorMath" if vector else "ShaderNodeMath", x, y)
        n.operation = operation
        for i, arg in enumerate(args):
            value(n.inputs[i], arg)
        return n.outputs["Value" if operation=="DISTANCE" else 0]

    def ramp(x, y, source, low, high):
        n = node("ShaderNodeMapRange", x, y)
        n.interpolation_type = "SMOOTHSTEP"
        link(source, n.inputs[0])
        n.inputs["From Min"].default_value = low
        n.inputs["From Max"].default_value = high
        return n.outputs[0]

    def noise(x, y, position, scale, label):
        n = node("ShaderNodeTexNoise", x, y)
        n.label = label
        link(position, n.inputs[0])
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = 1.26
        return n.outputs["Fac"]

    def mix(x, y, factor, surface, tint):
        n = node("ShaderNodeMixRGB", x, y)
        link(factor, n.inputs[0])
        link(surface, n.inputs[1])
        n.inputs[2].default_value = (*tint, 1)
        return n.outputs[0]

    param = node("NodeGroupInput", 0, 5).outputs
    out = node("NodeGroupOutput", 16, 4).inputs
    uv = node("ShaderNodeTexCoord", 0, 2)
    seed = node("ShaderNodeObjectInfo", 0, 0)
    pos = op(1, 2, "ADD", uv.outputs["Object"], seed.outputs["Random"], vector=True)
    scaled = op(2, 5, "MULTIPLY", pos, param["Grain"], vector=True)
    grain = noise(3, 5, scaled, 1., "Tooling or powder grain")
    haze = noise(2, 1, pos, 31., "Wiping and tarnish")
    freckle = noise(3, -2, pos, 1080., "Dust and pits")
    tile = node("ShaderNodeTexImage", 3, 3)
    tile.image = image
    tile.projection = "BOX"
    tile.projection_blend = .19
    link(op(2, 3, "MULTIPLY", pos, (4, 4, 4), vector=True), tile.inputs[0])
    masks = node("ShaderNodeSeparateXYZ", 5, 3)
    link(tile.outputs[0], masks.inputs[0])
    wear = op(5, 2, "MULTIPLY", param["Wear"], ramp(4, 1, haze, .26, .62))
    scuff = op(6, 3, "MULTIPLY_ADD", masks.outputs[0], wear, param["Witness marks"])
    oil = op(6, 2, "MULTIPLY", masks.outputs[1], wear)

    # Rounded edges catch brighter rubs. Dust favors upward-facing surfaces.
    geo = node("ShaderNodeNewGeometry", 2, -5)
    bend = op(3, -5, "DISTANCE", geo.outputs["Normal"], geo.outputs["True Normal"], vector=True)
    corners = op(5, -5, "MULTIPLY", ramp(4, -5, bend, .062, .163), wear)
    rub = op(6, -4, "MULTIPLY", corners, ramp(4, -3, freckle, .51, .74))
    xyz = node("ShaderNodeSeparateXYZ", 2, -1)
    link(uv.outputs["Normal"], xyz.inputs[0])
    upper = op(5, 0, "MULTIPLY_ADD", ramp(4, -1, xyz.outputs[2], .4, 1.), .57, .12)
    dust = op(6, 0, "MULTIPLY", upper, ramp(5, -2, freckle, .69, .79))

    texture = op(5, 5, "MULTIPLY_ADD", grain, .148, -.094)
    texture = op(6, 5, "MULTIPLY_ADD", haze, .04, texture)
    gloss = op(7, 4, "ADD", param["Roughness"], texture)
    gloss = op(8, 4, "MULTIPLY_ADD", oil, -.119, gloss)
    gloss = op(9, 4, "MULTIPLY_ADD", scuff, .352, gloss)
    gloss = op(10, 4, "MULTIPLY_ADD", rub, -.163, gloss)
    gloss = op(11, 4, "MULTIPLY_ADD", dust, .42, gloss)
    link(op(14, 4, "MAXIMUM", .073, gloss), out["Roughness"])

    tint = op(7, 6, "MULTIPLY_ADD", texture, 1.42, 1.)
    tint = op(8, 6, "MULTIPLY_ADD", oil, -.20, tint)
    color = op(9, 6, "MULTIPLY", param["Base Color"], tint, vector=True)
    bare = op(7, 1, "MULTIPLY", scuff, .34)
    bare = op(8, 1, "MULTIPLY_ADD", rub, .56, bare)
    color = mix(11, 6, bare, color, (.281, .262, .234))
    link(mix(13, 6, dust, color, (.23, .206, .171)), out["Base Color"])
    metal = op(10, 1, "ADD", param["Metallic"], bare)
    metal = op(11, 1, "MINIMUM", metal, 1.)
    clean = op(11, 0, "SUBTRACT", 1., dust)
    link(op(13, 1, "MULTIPLY", metal, clean), out["Metallic"])

    height = op(8, -2, "MULTIPLY", grain, param["Depth"])
    height = op(9, -2, "MULTIPLY_ADD", scuff, -.000011, height)
    bump = node("ShaderNodeBump", 13, -2)
    bump.inputs["Distance"].default_value = 1.
    link(height, bump.inputs["Height"])
    link(param["Normal"], bump.inputs["Normal"])
    link(bump.outputs[0], out["Normal"])
    return tree


def _board(tree, layer, image):
    """Keep the native recess shader and register clamp scars to its tap grid."""
    nodes, link = tree.nodes, tree.links.new
    bs = nodes["Principled BSDF"]
    for name in ("Normal", "Roughness", "Base Color"):
        link(bs.inputs[name].links[0].from_socket, layer.inputs[name])
    field = nodes.new("ShaderNodeTexImage")
    field.image = image
    units = nodes.new("ShaderNodeVectorMath")
    units.operation = "MULTIPLY"
    units.inputs[1].default_value = (4, 4, 0)
    link(nodes["Geometry"].outputs["Position"], units.inputs[0])
    link(units.outputs[0], field.inputs[0])
    channels = nodes.new("ShaderNodeSeparateXYZ")
    link(field.outputs[0], channels.inputs[0])
    link(channels.outputs[2], layer.inputs["Witness marks"])
    # Reveal the machined countersink at the edge of the 5 mm thread core.
    mask = nodes["Map Range"]
    mask.inputs["From Min"].default_value = .00222
    mask.inputs["From Max"].default_value = .00264


def _copper(tree, surface):
    """A shallow oxide film dulls the exposed coolant manifold."""
    node, link = tree.nodes.new, tree.links.new
    uv = node("ShaderNodeTexCoord")
    uv.location = (-628, 611)
    stain = node("ShaderNodeTexNoise")
    stain.location = (-393, 611)
    link(uv.outputs["Object"], stain.inputs[0])
    stain.inputs["Scale"].default_value = 67
    stain.inputs["Detail"].default_value = 4.1
    stain.inputs["Distortion"].default_value = .42
    tint = node("ShaderNodeValToRGB")
    tint.location = (-162, 611)
    clean, aged = tint.color_ramp.elements
    clean.position = .476
    clean.color = (.678, .296, .141, 1.)
    aged.position = .768
    aged.color = (.221, .075, .033, 1.)
    link(stain.outputs["Fac"], tint.inputs[0])
    link(tint.outputs[0], surface)


def apply(room, materials):
    """Postprocess the metallic surfaces after instrument-specific shaders."""
    if room.name not in ("montana", "atto-free", "atto-fiber", "transfer", "bonder", "nikon", "zeiss", "afm"):
        return
    image = _marks()
    group = _process(image)
    targets = [(key, mat) for key, mat in materials.items() if key in FINISH]
    if room.optical:
        targets += [(key, bpy.data.materials[key]) for key in (*FINISH, "holes", "blackholes")
                    if key in bpy.data.materials]
    for key, mat in targets:
        tree = mat.node_tree
        bs = tree.nodes["Principled BSDF"]
        layer = tree.nodes.new("ShaderNodeGroup")
        layer.node_tree = group
        layer.location = (220, 340)
        bs.location = (468, 340)
        tree.nodes["Material Output"].location = (824, 340)
        if key in ("holes", "blackholes"):
            _board(tree, layer, image)
            metal, process, wear = (.91 if key=="holes" else .54), "table", .94
        else:
            rough, metal, process, wear = FINISH[key]
            layer.inputs["Roughness"].default_value = rough
            layer.inputs["Base Color"].default_value = bs.inputs["Base Color"].default_value[:]
            if key == "copper":
                _copper(tree, layer.inputs["Base Color"])
            geo = tree.nodes.new("ShaderNodeNewGeometry")
            tree.links.new(geo.outputs["Normal"], layer.inputs["Normal"])
        grain, depth, anisotropy = PROCESS[process]
        layer.inputs["Wear"].default_value = wear
        layer.inputs["Metallic"].default_value = metal
        layer.inputs["Grain"].default_value = grain
        layer.inputs["Depth"].default_value = depth
        bs.inputs["Anisotropic"].default_value = anisotropy
        for output in layer.outputs:
            tree.links.new(output, bs.inputs[output.name])
