"""Non-repeating contact marks anchored to the instrument and its worktop."""
import math

import numpy as np

STAIN = (.050, .035, .029)
STAIN_WEIGHTS = (.84, .27, .59)
DESK_STRENGTH = .89


def handling_pixels(room):
    """Tool trails, grease and scuffs around the work areas visible in 226/265."""
    left, right, front, back = room.desk
    width = 3072
    density = width / (right-left)
    height = round((back-front)*density)
    X = (np.arange(width)+.5)/density+left
    Y = (np.arange(height)+.5)/density+front
    rgba = np.zeros((height, width, 4), dtype=np.float32)
    rgba[:, :, 3] = 1.
    rng = np.random.default_rng(226 if room.name == 'transfer' else 265)

    def stamp(x, y, angle, length, breadth, channel, weight, ring=False):
        # Work in a narrow local window so even a long scratch costs only
        # the bounding rectangle. Texture rows in Blender start at the front.
        ca, sa = math.cos(angle), math.sin(angle)
        rx = abs(ca)*length + abs(sa)*breadth
        ry = abs(sa)*length + abs(ca)*breadth
        i, j = X.searchsorted((x-rx, x+rx))
        k, l = Y.searchsorted((y-ry, y+ry))
        dx, dy = X[None, i:j]-x, Y[k:l, None]-y
        u = (dx*ca+dy*sa)/length
        v = (dy*ca-dx*sa)/breadth
        radius = u*u+v*v
        if ring:
            ink = np.clip(1-abs(radius-.89)*16, 0, 1) * np.clip(.73+.78*v, 0, 1)
        else:
            ink = np.clip(1.-radius, 0, 1)
            # Slight directional grooves break up the wide smears.
            ink *= .80 + .20*np.sin(38*v + 7*u*u)
        marks = rgba[k:l, i:j, channel]
        marks += ink * rng.uniform(.2, 1., ink.shape) * weight

    if room.name == 'transfer':
        zones = [
            (-.194,-.138,.10,-.8), (-.012,-.151,.094,.46),
            (.259,-.041,.11,1.62), (-.041,-.189,.022,1.4),
            (-.405,-.242,.071,.19), (-.104,-.294,.096,.45),
            (.336,-.238,.074,-.26), (.572,-.351,.097,1.47),
        ]
        rings = [(-.058,-.109,.014), (.012,-.171,.028),
                 (-.384,-.248,.018), (.391,-.104,.046)]
    else:
        zones = [
            (-.103,-.181,.083,.27), (.069,-.162,.046,1.34),
            (.265,-.315,.098,-1.46), (.224,-.280,.056,.68),
            (-.231,-.328,.090,1.17), (-.396,-.179,.028,.53),
            (.372,-.252,.064,.49), (-.205,-.240,.020,.05),
        ]
        rings = [(-.216,-.212,.015), (.109,-.116,.016),
                 (.374,-.147,.048), (.308,-.249,.041)]
        # Adhesive staining beneath the old patch at the corner of the deck.
        stamp(-.202, -.237, .17, .014, .009, 0, 2.3)
    for x, y, spread, angle in zones:
        for _ in range(17):
            dx, dy = rng.normal(size=2)*spread*.46
            turn = angle + rng.normal()*.54
            length = spread*rng.uniform(.14,.69)
            stamp(x+dx, y+dy, turn, length, length*rng.uniform(.15,.59),
                  rng.integers(2), rng.uniform(.19,.64))
            for _ in range(rng.integers(2, 8)):
                ox, oy = rng.normal(size=2)*spread*.077
                stamp(x+dx+ox, y+dy+oy, turn+rng.normal()*.08,
                      length*rng.uniform(.09,.84), rng.uniform(.00026,.00067),
                      2, rng.uniform(.19,.64))
    for x, y, radius in rings:
        stamp(x, y, rng.uniform(-3, 3), radius, radius, 0, .74, ring=True)
    rgba.clip(0., 1., out=rgba)
    return rgba


def handling_map(room):
    import bpy

    rgba = handling_pixels(room)
    height, width, _ = rgba.shape
    image = bpy.data.images.new('Bench contact marks', width=width, height=height)
    image.colorspace_settings.name = 'Non-Color'
    image.pixels.foreach_set(rgba.ravel())
    image.pack()
    return image


def apply_marks(material, image, desk, body, strength=DESK_STRENGTH):
    """Vary colour, polish and roughness where tools and fingers have passed."""
    nodes = material.node_tree.nodes
    link = material.node_tree.links.new
    inputs = nodes['Principled BSDF'].inputs
    coords = nodes.new('ShaderNodeTexCoord')
    coords.location = (-1310, 1450)
    coords.object = body
    uv = nodes.new('ShaderNodeVectorMath')
    uv.location = (-1070, 1450)
    uv.operation = 'MULTIPLY_ADD'
    left, right, front, back = desk
    w, h = right-left, back-front
    uv.inputs[1].default_value = (1/w, 1/h, 0)
    uv.inputs[2].default_value = (-left/w, -front/h, 0)
    link(coords.outputs['Object'], uv.inputs[0])
    tex = nodes.new('ShaderNodeTexImage')
    tex.location = (-853, 1450)
    tex.image = image
    tex.extension = 'CLIP'
    link(uv.outputs[0], tex.inputs[0])

    def amount(weights, y):
        dot = nodes.new('ShaderNodeVectorMath')
        dot.location = (-449, y)
        dot.operation = 'DOT_PRODUCT'
        dot.inputs[1].default_value = tuple(v*strength for v in weights)
        link(tex.outputs[0], dot.inputs[0])
        return dot.outputs['Value']

    stain = nodes.new('ShaderNodeMixRGB')
    stain.location = (-120, 1440)
    stain.inputs[2].default_value = (*STAIN, 1.)
    link(amount(STAIN_WEIGHTS, 1450), stain.inputs[0])
    link(inputs['Base Color'].links[0].from_socket, stain.inputs[1])
    link(stain.outputs[0], inputs['Base Color'])
    finish = nodes.new('ShaderNodeMath')
    finish.location = (-113, 1140)
    finish.operation = 'ADD'
    link(amount((.22, -.19, .32), 1130), finish.inputs[0])
    link(inputs['Roughness'].links[0].from_socket, finish.inputs[1])
    link(finish.outputs[0], inputs['Roughness'])
