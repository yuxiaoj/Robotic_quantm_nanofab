"""Scuffs, wiped dust and finger polish in the local frame of each peripheral."""
from pathlib import Path

import numpy as np

from .scene import ROOT

SIZES = {"keys": (.445,.148), "foot": (.24,.19), "mouse": (.07,.11),
         "case": (.38,.40), "grip": (.059,.134), "meter": (.121,.139)}
MAPS = {
    "keycap": ("keys", .36),
    "key_shine": ("keys", .33),
    "keyboard_case": ("keys", 1.),
    "monitor_foot": ("foot", 1.),
    "mouse_palm": ("mouse", .42),
    "mouse_key": ("mouse", .32),
    "case_enamel": ("case", .44),
    "vinyl_blue": ("grip", .30),
    "meter_face": ("meter", .57),
    "meter_key": ("meter", .22),
}


def pattern(kind):
    """Red is dust coverage, green is cut depth and blue is skin oil."""
    from PIL import Image, ImageDraw
    w,h = np.array(SIZES[kind])*1000
    scale = 5.5 if kind == "case" else 8.
    size = (round(w*scale),round(h*scale))
    rng = np.random.default_rng(round(w+h))

    def patch(pitch):
        field = rng.random((round(h/pitch)+2,round(w/pitch)+2),dtype=np.float32)
        return np.asarray(Image.fromarray(field).resize(size,Image.Resampling.BICUBIC))

    # Fine islands and a sparse powder of larger particles are left behind
    # in speaker grilles, along the rails and between the keys.
    cloud = patch(18) + .72*patch(3) + .41*patch(.85)
    scatter = rng.random((size[1],size[0]),dtype=np.float32)
    dust = (np.maximum(.0,cloud-.94)*.21 + .033) * (scatter**3+.071)
    dust += .43*np.maximum(0.,1.-234*(1-scatter))
    oil = np.zeros_like(scatter)
    n = {"foot":27,"keys":133,"mouse":28,"case":39,"grip":18,"meter":29}[kind]
    u,v = np.linspace(-w/2,w/2,size[0]),np.linspace(h/2,-h/2,size[1])
    for i in range(n):
        x,y = rng.uniform((-w/2,-h/2),(w/2,h/2))
        if kind == "mouse":
            x = rng.normal(12 if i%2 else -11,4.)
        elif kind == "case":
            y = rng.normal(h*.35,h*.08)
        elif kind == "grip":
            x = rng.normal(17 if i%2 else -18, 2.3)
            y = rng.uniform(-59,4)
        elif kind == "meter":
            # A thumb polishes the dial and the buttons below the LCD.
            x, y = rng.normal((29.,-32.),4.) if i%3 == 0 else rng.normal((-23.,-28.),14.)
        rx,ry = rng.uniform((4.,7.),(12.,17.))
        width = 1.25*max(rx,ry)
        cols, rows = np.flatnonzero(abs(u-x)<width),np.flatnonzero(abs(v-y)<width)
        if not len(rows) or not len(cols):
            continue
        area = np.s_[rows[0]:rows[-1]+1,cols[0]:cols[-1]+1]
        a = rng.uniform(-1,1)
        s,t = u[cols][None,:]-x,v[rows,None]-y
        dx,dy = np.cos(a)*s+np.sin(a)*t,np.cos(a)*t-np.sin(a)*s
        oval = np.maximum(0.,1.02-(dx/rx)**2-(dy/ry)**2)
        ridge = .70+.26*np.sin(14.*np.hypot(dx+.22*dy,dy*.84+4.)+.22*dx)
        oil[area] += rng.uniform(.30,.84)*ridge*oval*(1.43-.61*cloud[area])
        dust[area] *= 1-.74*oval

    if kind == "meter":
        # Wiping leaves a fine collar of residue at the foot of the dial.
        radius = np.hypot(u[None,:]-29.,v[:,None]+32.)
        dust += np.exp(-((radius-13.9)/.68)**2) * scatter * .19

    scratches = Image.new("L",size)
    pen = ImageDraw.Draw(scratches)
    for i in range(int(w*.71)):
        x = rng.uniform(-w/2,w/2)
        y = rng.uniform(-h/2,h/2)
        a = rng.uniform(-np.pi,np.pi)
        for j in range(1+rng.integers(1,11)):
            start = (.50*w+x,.50*h-y)+rng.normal(size=2)*2.
            length = rng.exponential(1.3 if kind=="mouse" else 4.3)
            end = start + np.array((np.cos(a),np.sin(a)))*length
            pen.line((tuple(start*scale),tuple(end*scale)),int(rng.integers(13,151)))
            a += rng.normal(0,.035)
    def gray(values):
        return Image.fromarray((255*np.clip(values,0.,1.)).astype("uint8"))
    return Image.merge("RGB",(gray(dust),scratches,gray(oil)))


def ensure_maps(room, folder):
    from .screens import save_texture
    stamp = Path(__file__).stat().st_mtime
    for key in {MAPS[m][0] for m in room.materials if m in MAPS}:
        file = folder/("handling_"+key+".png")
        if not file.exists() or file.stat().st_mtime < stamp:
            save_texture(pattern(key),file)


def finish(name, mat):
    """Keep the patterns on the surface if the device moves or tips over."""
    import bpy

    kind,dust = MAPS[name]
    nodes,link = mat.node_tree.nodes,mat.node_tree.links.new
    inputs = nodes["Principled BSDF"].inputs
    coords = nodes.new("ShaderNodeTexCoord")
    coords.location = (-1180,-560)
    w,h = SIZES[kind]
    place = nodes.new("ShaderNodeVectorMath")
    place.operation = "MULTIPLY_ADD"
    place.location = (-945,-560)
    link(coords.outputs["Object"],place.inputs[0])
    place.inputs[1].default_value = (1/w,1/h,0.)
    place.inputs[2].default_value = (.5,.5,0.)
    texture = nodes.new("ShaderNodeTexImage")
    texture.location = (-720,-560)
    if kind == "case":
        # Project along the three local face normals of a tower.
        texture.projection = "BOX"
        texture.projection_blend = .12
        place.inputs[1].default_value = (1/w,1/w,1/h)
    path = ROOT/"rooms/output/textures"/("handling_"+kind+".png")
    texture.image = bpy.data.images.load(str(path),check_existing=True)
    texture.image.colorspace_settings.name = "Non-Color"
    if not texture.image.packed_file:
        texture.image.pack()
    link(place.outputs[0],texture.inputs[0])

    def weighted(label, weights, height):
        factor = nodes.new("ShaderNodeVectorMath")
        factor.operation = "DOT_PRODUCT"
        factor.label = label
        factor.location = (-380, height)
        link(texture.outputs[0],factor.inputs[0])
        factor.inputs[1].default_value = weights
        return factor.outputs["Value"]

    soil = nodes.new("ShaderNodeMixRGB")
    soil.location = (6,330)
    link(weighted("Settled dust and scratches",(dust,.35,0.),-471),soil.inputs[0])
    link(inputs["Base Color"].links[0].from_socket,soil.inputs[1])
    soil.inputs[2].default_value = (.295,.263,.229,1.)
    link(soil.outputs[0],inputs["Base Color"])
    gloss = nodes.new("ShaderNodeMath")
    gloss.location = (0,79)
    gloss.operation = "ADD"
    gloss.use_clamp = True
    link(weighted("Handling gloss",(.52,.29,-.172),-688),gloss.inputs[1])
    link(inputs["Roughness"].links[0].from_socket,gloss.inputs[0])
    link(gloss.outputs[0],inputs["Roughness"])
    bump = nodes.new("ShaderNodeBump")
    bump.location = (0,-210)
    bump.inputs["Distance"].default_value = .000046
    link(weighted("Abrasion",(.43,-.74,.024),-929),bump.inputs["Height"])
    link(inputs["Normal"].links[0].from_socket,bump.inputs["Normal"])
    link(bump.outputs[0],inputs["Normal"])
    nodes["Principled BSDF"].location = (302,327)
    nodes["Material Output"].location = (606,322)
