"""Surface maps in material coordinates for the flexible Cycles leads.

Curve U runs along the splines, V around the bevel. Keep the number of
repeats and the phase fixed across frames, including when a plug is pulled.
"""
from hashlib import sha256
from pathlib import Path

import numpy as np

from .geometry import cable_path
from .scene import ROOT

CACHE = ROOT / "rooms/output/textures"
# Length and unrolled circumference of each reference swatch, in millimetres.
SWATCHES = {
    "cord": (180., 14.),
    "fiber": (220., 10.),
    "coax": (265., 20.),
    "clear": (268., 28.3),
    "air": (216., 23.6),
    "water": (336., 57.8),
    "pressure": (480., 125.7),
    "bellows": (144., 65.),
}
AIR_LINES = {"coater_vacuum", "coater_purge", "purge_hose", "stage_supply", "stage_return"}
RIBS = 24
LEGENDS = {
    "fiber": ("OPTICAL FIBER", .84),
    "coax": ("COAXIAL   50 Ω", 1.15),
    "clear": ("PU   6 x 9 mm", 1.28),
    "water": ("EPDM   •   WATER   •   18 mm OD", 2.55),
}


def kind_of(cable):
    if cable.name in AIR_LINES:
        return "air"
    if cable.ribbed and cable.mat == "silver":
        return "bellows"
    if cable.name in ("coolant_0", "coolant_1") and cable.mat in ("coolant", "water_hose_in", "water_hose_out"):
        return "clear" if cable.mat == "coolant" else "water"
    if cable.name.startswith("compressor_line_"):
        return "pressure"
    if cable.name.endswith("_fibre") or cable.name in ("collect", "excite", "return_jumper"):
        return "fiber"
    if cable.name.startswith("patch_") or cable.name == "spare_coax":
        return "coax"
    return "cord"


def hose_mark(cable):
    """Longitudinal offset of the stock print, as a fraction of a swatch."""
    if cable.name == "coolant_0":
        return .07
    return .617 if cable.mat == "coolant" else .76


def pattern(kind):
    """A seamless swatch. RGB holds pigment or ink, roughness and relief."""
    from PIL import Image, ImageDraw, ImageFont

    length, girth = SWATCHES[kind]
    width = 3072
    height = round(width * girth / length)
    rng = np.random.default_rng(round(length))
    u = (np.arange(width, dtype=np.float32)[None, :] + .5) / width
    v = (np.arange(height, dtype=np.float32)[:, None] + .5) / height

    def noise(along, around):
        # Interpolate a periodic field in both directions, in millimetres.
        a = max(2, round(length / along))
        b = max(2, round(girth / around))
        patch = rng.standard_normal((b, a), dtype=np.float32)
        field = Image.fromarray(np.pad(patch, 2, mode="wrap"))
        return np.asarray(field.resize((width, height), Image.Resampling.BICUBIC,
                                        box=(2, 2, a+2, b+2)))

    rubbed = noise(13., 4.8)
    bloom = noise(2.5, 1.3)
    drag = noise(6.5, .18)
    grain = rng.standard_normal((height, width), dtype=np.float32)
    # Light, dragged streaks cluster in the areas where the jacket has
    # rubbed against equipment. Leave long, relatively glossy spans.
    scuff = np.clip((drag+.60*rubbed+.29*grain-1.15)*.68, 0., 1.)
    dust = np.clip((grain+.38*bloom-1.83)*.70, 0., 1.)
    pigment = .40 + .022*bloom + .029*rubbed + .036*grain + .20*scuff + .17*dust
    rough = .395 + .054*rubbed + .025*bloom + .026*grain + .17*scuff
    relief = .50 + .082*grain + .057*drag - .23*scuff + .15*dust
    if kind in ("water", "pressure"):
        # Fabric impression and the biased overlap of the curing tape.
        warp = np.cos(2*np.pi*(540*u + 53*v + .05*bloom))
        weft = np.cos(2*np.pi*(248*u - 96*v + .04*bloom))
        textile = .60*warp + .40*weft
        seam = ((12*u + v + .006*rubbed) % 1. - .5) * length / 12
        edge = np.exp(-(seam/.42)**2)
        relief += .125*textile + .32*edge
        pigment += .068*textile + .113*edge + .052*bloom + .055*scuff
        rough += .051 + .067*textile - .115*edge
    elif kind in ("clear", "air"):
        # Die lines become hazy where the gloss has worn off.
        rough = .106 + .023*drag + .037*rubbed + .14*scuff + .22*dust
        relief = .5 + .15*drag + .023*grain - .16*scuff + .063*bloom
    elif kind == "bellows":
        valley = np.sin(RIBS*np.pi*u)**6
        tooling = noise(.15, 9.)
        pigment -= valley*(.152 + .032*bloom)
        rough += -.095 + .158*valley + .067*tooling
        relief += .162*tooling
    if kind in LEGENDS:
        # Pad-printed stock marks break up where the jacket is abraded.
        legend, cap_height = LEGENDS[kind]
        scale = width / length
        ink = Image.new("L", (width, height))
        font = ImageFont.truetype(str(ROOT/"assets/fonts/DejaVuSans-Bold.ttf"),
                                 round(cap_height*scale/.73))
        ImageDraw.Draw(ink).text((width//2, height//2), legend, fill=255, anchor="mm", font=font)
        mask = np.asarray(ink, dtype=np.float32) / 255.
        mask *= np.clip(1.01 - scuff*.82 - .15*np.abs(grain), 0., 1.)
        pigment = np.minimum(pigment, .72)*(1.-mask) + mask
        rough += .13*mask
        relief += .047*mask
    channels = np.stack((pigment, rough, relief), axis=-1)
    return Image.fromarray(np.round(np.clip(channels, .025, 1.)*255).astype(np.uint8))


def prepare(kinds):
    from .screens import save_texture
    CACHE.mkdir(parents=True, exist_ok=True)
    for kind in kinds:
        save_texture(pattern(kind), CACHE / ("jacket_"+kind+".png"))


def missing_maps(cables):
    stamp = Path(__file__).stat().st_mtime
    for kind in sorted({kind_of(c) for c in cables}):
        path = CACHE / ("jacket_"+kind+".png")
        if not path.exists() or path.stat().st_mtime < stamp:
            yield kind


def ensure_maps(cables):
    """Recover missing maps when replaying an older recording in Blender."""
    import subprocess

    missing = list(missing_maps(cables))
    if missing:
        # Room Python has Pillow and the stock fonts. Blender bundles NumPy.
        subprocess.run([str(ROOT/"python.sh"), "-m", "rooms.jacket_finish", *missing],
                       cwd=ROOT, check=True)


def shader(kind, finish):
    import bpy
    from .finishes import linear

    mat = bpy.data.materials.new("Jacket · "+kind+" "+finish.hexcolor)
    mat.use_nodes = True
    base = np.array([linear(c) for c in finish.rgb])
    mat.diffuse_color = (*base, 1.)
    nodes, link = mat.node_tree.nodes, mat.node_tree.links.new
    bsdf = nodes["Principled BSDF"]
    bsdf.location = (240, 240)
    bsdf.inputs["Metallic"].default_value = finish.metal
    nodes["Material Output"].location = (750, 240)

    uv = nodes.new("ShaderNodeTexCoord")
    uv.location = (-1050, 380)
    place = nodes.new("ShaderNodeVectorMath")
    place.location = (-800, 210)
    place.operation = "MULTIPLY_ADD"
    link(uv.outputs["UV"], place.inputs[0])
    for i, name in enumerate(("jacket_scale", "jacket_offset"), start=1):
        attr = nodes.new("ShaderNodeAttribute")
        attr.attribute_type = "OBJECT"
        attr.attribute_name = name
        attr.location = (-1050, 380-250*i)
        link(attr.outputs["Vector"], place.inputs[i])
    tex = nodes.new("ShaderNodeTexImage")
    tex.location = (-610, 200)
    tex.image = bpy.data.images.load(str(CACHE/("jacket_"+kind+".png")), check_existing=True)
    tex.image.colorspace_settings.name = "Non-Color"
    if not tex.image.packed_file:
        tex.image.pack()
    link(place.outputs[0], tex.inputs[0])
    channels = nodes.new("ShaderNodeSeparateColor")
    channels.location = (-310, 260)
    link(tex.outputs[0], channels.inputs[0])
    roughness = channels.outputs[1]
    if kind == "air":
        # Retain the haze of each line over the shared die marks and scuffs.
        haze = nodes.new("ShaderNodeMath")
        haze.operation = "ADD"
        haze.location = (-62, 160)
        haze.inputs[1].default_value = finish.rough - .106
        link(roughness, haze.inputs[0])
        roughness = haze.outputs[0]
    link(roughness, bsdf.inputs["Roughness"])
    bump = nodes.new("ShaderNodeBump")
    bump.location = (-62, -30)
    microns = {"clear": 28, "air": 28, "bellows": 37, "water": 185, "pressure": 205}
    bump.inputs["Distance"].default_value = microns.get(kind, 44) * 1e-6
    link(channels.outputs[2], bump.inputs["Height"])
    link(bump.outputs[0], bsdf.inputs["Normal"])

    if kind in ("clear", "air"):
        # The tube wall surrounds a core with a lower refractive index.
        if kind == "clear":
            base = np.array((.54, .84, .77))
        bsdf.inputs["IOR"].default_value = 1.47
        transmit = nodes.new("ShaderNodeMapRange")
        transmit.location = (-65, -235)
        transmit.inputs["From Min"].default_value = .46
        transmit.inputs["From Max"].default_value = .90
        transmit.inputs["To Min"].default_value = finish.transmission if kind == "air" else .956
        transmit.inputs["To Max"].default_value = .04
        link(channels.outputs[0], transmit.inputs[0])
        link(transmit.outputs[0], bsdf.inputs["Transmission Weight"])
        # Admit direct light to the bore with refractive caustics disabled.
        path = nodes.new("ShaderNodeLightPath")
        path.location = (250, -500)
        shadow = nodes.new("ShaderNodeBsdfTransparent")
        shadow.location = (260, -315)
        shadow.inputs[0].default_value = (*base**.25, 1.) if kind == "air" else (.79, .90, .86, 1.)
        mix = nodes.new("ShaderNodeMixShader")
        mix.location = (560, 240)
        link(path.outputs["Is Shadow Ray"], mix.inputs[0])
        link(bsdf.outputs[0], mix.inputs[1])
        link(shadow.outputs[0], mix.inputs[2])
        link(mix.outputs[0], nodes["Material Output"].inputs[0])

    worn = base*.80 + (.086, .075, .058)
    ink = (.012, .018, .018) if base.max() > .32 else (.56, .49, .37)
    colors = [(0., base*.25), (.40, base), (.69, worn)]
    if kind in LEGENDS:
        colors.append((.91, ink))
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.location = (-75, 375)
    elements = ramp.color_ramp.elements
    elements.remove(elements[1])
    for position, color in colors:
        stop = elements[0] if position == 0 else elements.new(position)
        stop.color = (*color, 1.)
    link(channels.outputs[0], ramp.inputs[0])
    link(ramp.outputs[0], bsdf.inputs["Base Color"])
    return mat


def dress(obj, cable, finish, materials):
    """Set up a dimensioned swatch on each curve, sharing stock materials."""
    import bpy

    kind = kind_of(cable)
    key = (kind, finish)
    if key not in materials:
        materials[key] = shader(kind, finish)
    curve = obj.data
    curve.materials.append(materials[key])
    length = np.linalg.norm(np.diff(cable_path(cable), axis=0), axis=1).sum()
    repeat = length * 1000 / SWATCHES[kind][0]
    seed = sha256(cable.name.encode()).digest()
    offset, twist = seed[0]/256, seed[1]/256
    if kind == "bellows":
        pitch = cable.radius*.75 if cable.ribbed is True else cable.ribbed
        curve["convolutions"] = max(1, round(length/pitch))
        repeat = curve["convolutions"]/RIBS
        offset = round(offset*RIBS)/RIBS
    elif kind == "fiber":
        curve.bevel_resolution = 9
        if cable.name == "collect":
            offset, twist = .82, .21
        elif cable.name == "excite":
            offset, twist = .943, .105
    if kind in ("clear", "water", "air"):
        curve.bevel_resolution = 14
        curve["hose_length"] = float(length)
    if kind in ("clear", "water"):
        # The return hose has a short length of stock print near the union.
        offset = hose_mark(cable)
        twist = .72 if cable.name == "coolant_0" else .448
    if kind in ("clear", "air"):
        core = "Air" if kind == "air" else "Water"
        if core not in materials:
            fluid = bpy.data.materials.new(core + " · inside hose")
            fluid.use_nodes = True
            bsdf = fluid.node_tree.nodes["Principled BSDF"]
            if kind == "air":
                bsdf.inputs["Base Color"].default_value = (1., 1., 1., 1.)
                bsdf.inputs["Transmission Weight"].default_value = 1.
                bsdf.inputs["IOR"].default_value = 1. / 1.47
            else:
                bsdf.inputs["Base Color"].default_value = (.29, .74, .70, 1.)
                bsdf.inputs["Transmission Weight"].default_value = .92
                bsdf.inputs["IOR"].default_value = 1.333 / 1.47
            bsdf.inputs["Roughness"].default_value = .058
            materials[core] = fluid
        curve.materials.append(materials[core])
        curve["bore_fraction"] = 2/3
    # Bevel UVs are left-handed when seen from outside the tube.
    obj["jacket_scale"] = [-float(repeat), 1., 0.]
    obj["jacket_offset"] = [offset, twist, 0.]


if __name__ == "__main__":
    import sys
    prepare(sys.argv[1:])
