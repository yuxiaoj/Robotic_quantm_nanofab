"""Corrugated shipping cartons with folded lids and crushed corners."""
import math
import random

import numpy as np

from .fabrication_pen import handwrite


def skin(body, size, material, rng, along_x):
    """Deform the actual silhouette while keeping the centres of the panels flat."""
    half = np.array(size)*.5
    bevel = .00082
    pinch = min(.052, min(size)*.26)
    axes = []
    for length in half:
        # Concentrate the grid on scored seams, edge radii and bruised corners.
        levels = [0., .0006, .0015, .0023, .0038, .007, .011, .019, .029, .043, .059]
        side = [length-d for d in levels if d<length*.84]
        axes.append(np.unique([*side, *(-np.array(side)), -.0018, -.0006, 0, .0006, .0018]))
    vertices, faces = [], []
    count = 0
    for fixed in range(3):
        u, v = (fixed+1)%3, (fixed+2)%3
        width, height = np.meshgrid(axes[u], axes[v], indexing='ij')
        for sign in (-1, 1):
            co = np.empty((width.size, 3))
            co[:, u], co[:, v] = width.ravel()*sign, height.ravel()
            co[:, fixed] = half[fixed]*sign
            indices = np.arange(count, count+width.size).reshape(width.shape)
            count += width.size
            vertices.append(co)
            faces.extend(zip(indices[:-1, :-1].ravel(), indices[1:, :-1].ravel(),
                             indices[1:, 1:].ravel(), indices[:-1, 1:].ravel()))
    flat = np.vstack(vertices)
    inside = np.clip(flat, -half+bevel, half-bevel)
    normal = flat-inside
    normal /= np.linalg.norm(normal, axis=1)[:, None]
    shell = inside + normal*bevel
    inset = half - abs(flat)
    # Long slit between the two flaps, recessed score at each short edge.
    seam = np.clip(1-abs(flat[:, int(along_x)])/.0014, 0, 1)
    fold = np.clip(1-abs(.00237-inset[:, int(not along_x)])/.00116, 0, 1)
    shell[:, 2] -= normal[:, 2]*(.0027*seam+.00098*fold)
    # Dents on adjacent faces meet at the same point. A box can be stood
    # on any side without showing a split between unmatched edge profiles.
    strain = np.array([rng.uniform(.011, .20) for _ in range(8)])
    corner = (flat>0) @ [1, 2, 4]
    dent = np.clip(1-np.linalg.norm(inset/pinch, axis=1), 0, 1)
    wrinkle = 1.+.37*np.sin(inset @ [541, 466, 206] + 7*strain[corner])
    dent *= pinch*strain[corner]*wrinkle
    shell -= np.sign(flat)*dent[:, None]*[.97, .83, .54]
    shell[:, 2] += half[2]
    body.mesh(shell, faces, material, smooth=True)


def packing_tape(body, size, material, rng, along_x):
    """A single textured strip folds from the front across the seam to the rear."""
    w, d, h = size
    if along_x:
        w, d = d, w
    width = min(.043, w*.24)
    lengths = [min(.186, h*rng.uniform(.39, .82)) for _ in range(2)]
    corners = [
        (-d/2-.00016, h-lengths[0]), (-d/2-.00016, h-.00083),
        (-d/2+.00008, h-.00008), (-d/2+.00084, h+.00016),
        (d/2-.00084, h+.00016), (d/2-.00008, h-.00008),
        (d/2+.00016, h-.00084), (d/2+.00016, h-lengths[1]),
    ]
    path = [corners[0]]
    for a, b in zip(corners, corners[1:]):
        count = 1+int(math.dist(a,b)/.018)
        path.extend(np.linspace(a, b, count+1)[1:])
    vertices, faces = [], []
    across = 15
    slant = rng.uniform(-.16, .16)
    for i, (y, z) in enumerate(path):
        for j in range(across):
            u = j/(across-1)-.5
            x = u*width+.002*math.sin(i*.144) + rng.random()*.00012
            lift = .00009*math.sin(i*.873+j*1.371)
            dz = lift if z>h else 0.
            if i in (0, len(path)-1):
                dz += rng.uniform(0, .003) + x*slant
            vertices.append((x, y + (lift if z<h else 0.), z+dz))
            if i and j:
                k = len(vertices)-1
                faces.append((k-across-1, k-across, k, k-1))
    body.mesh(vertices, faces, material, smooth=True)
    if along_x:
        body.parts[-1].rot = (0.,0.,math.pi/2)


def bar_spans(serial, width):
    """Code 39 bar positions about the centre of a stock label."""
    chars = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ-. $/+%*'
    patterns = (0x034,0x121,0x061,0x160,0x031,0x130,0x070,0x025,0x124,0x064,
                0x109,0x049,0x148,0x019,0x118,0x058,0x00D,0x10C,0x04C,0x01C,
                0x103,0x043,0x142,0x013,0x112,0x052,0x007,0x106,0x046,0x016,
                0x181,0x0C1,0x1C0,0x091,0x190,0x0D0,0x085,0x184,0x0C4,
                0x02A,0x08A,0x0A2,0x0A8,0x094)
    # Each symbol alternates bars and spaces. A set bit widens its element.
    bits = '0'.join(f'{patterns[chars.index(c)]:09b}' for c in '*'+serial.upper()+'*')
    pitch = width/(len(bits)+2*bits.count('1'))
    x = -width*.5
    for i, wide in enumerate(bits):
        right = x+pitch*(3 if wide=='1' else 1)
        if i%2 == 0:
            yield x, right
        x = right


def barcode(body, serial, project, width, height, ink='black'):
    vertices, faces = [], []
    for x,right in bar_spans(serial, width):
        k = len(vertices)
        vertices += [project(x, -height/2), project(right, -height/2),
                     project(right, height/2), project(x, height/2)]
        faces.append((k, k+1, k+2, k+3))
    body.mesh(vertices, faces, ink)


def label(body, size, marking, rng):
    """Stock label with a batch number, machine-readable bars and a lifted corner."""
    w, d, h = size
    width = min(.118, .344*w)
    height = min(width*rng.uniform(.44, .87), .393*h)
    center = (-.269*w, -.5*d-.0003, h*rng.uniform(.47, .71))
    angle = rng.uniform(-.085, .085)
    ca, sa = math.cos(angle), math.sin(angle)

    def project(x, z, lift=.00017):
        return (center[0]+ca*x+sa*z, center[1]-lift, center[2]+ca*z-sa*x)

    def text(line, x, z, sz, font='mono', ink='black'):
        body.text(line, project(x*width, z*height), sz, ink, (math.pi/2, angle, 0),
                  font=font, align='LEFT')

    # A small raised diagonal catches the light like a partly peeled corner.
    body.mesh([project(width*x, height*z, lift) for x,z,lift in (
        (-.5, -.5, 0), (.405, -.5, 0), (.5, -.365, 0), (.5, .5, 0), (-.5, .5, 0),
        (.5, -.5, .0019))], [(0,1,2,3,4),(1,5,2)], 'parcel_label')
    serial = str(rng.randrange(100000, 999999))
    head = min(.14*height, .728*width/len(marking))
    color = rng.choice(('black', 'black', 'fb_navy', 'fb_oxblood'))
    text(marking, -.454, .324, head, 'bold', color)
    text('P/N  '+serial, -.446, .107, min(.077*height, .038*width))
    text(f'{body.mass:.2f} kg', .136, .107, min(.067*height, .032*width))
    body.box(project(0, height*.197), (.906*width, .000035, .014*height),
             color, rot=(0,angle,0), collide=False)
    barcode(body, serial, lambda x,z: project(x, z-height*.162), width*.837, height*.29)
    text('*  '+' '.join(serial)+'  *', -.318, -.404, min(.084*height, .038*width))


def handling_print(body, size, rng, along_x):
    w, d, h = size
    ink = rng.choice(('fb_navy', 'black'))
    x, y = .25*w, -.5*d-.00028
    height = min(.045, h*.22, w*.165)
    # Opposite the stock label are shipping marks or a shelf code in pen.
    variant = rng.randrange(4)
    if variant == 0:
        handwrite(body, rng.choice(('A-2', 'B / 20', '25', 'WH-5')), .48*height,
                  ink, lambda u, v: (x+u,y,.52*h+v), tilt=rng.uniform(-.16,.21))
    elif variant == 1:
        body.box((x,y,.346*h), (2*height,.0001,.53*height), 'fb_oxblood',
                 rot=(0,.042,0), collide=False)
        body.text('FRAGILE', (x,y-.00011,.345*h), .273*height, 'paper',
                  rot=(math.pi/2,.042,0), font='bold')
    elif variant == 2:
        body.text('↑ ↑', (x,y,h*.39), .915*height, ink, (math.pi/2,0,0), font='bold')
        body.text('THIS SIDE UP', (x,y,.39*h-height*.77), .175*height, ink,
                  (math.pi/2,0,0), font='bold')
    if along_x:
        # The folded, wide sides of RSC boxes show the carton maker's stamp.
        body.text('ECT 32', (0,y,.168*h), .128*height, ink, (math.pi/2,0,0), font='bold')
        pattern = [(.39, 0.), (.47, 0.), (.47,.02), (.39,.02)]
        body.lathe((0,y,.168*h), [(a*height,b*.003) for a,b in pattern],
                   ink, rot=(math.pi/2,0,0))
        body.text('SINGLE WALL', (0,y,.168*h-height*.206), .076*height, ink,
                  (math.pi/2,0,0), font='mono')
    # Print the blank dimensions on the short end.
    for side in (-1,1):
        pose = (math.pi/2, 0, side*math.pi/2)
        p = (side*(w/2+.00012), .212*d, h*.184)
        line = ' × '.join(str(round(span*1000)) for span in size)
        body.text(line, p, min(.006, height*.182), ink, pose, font='mono')


def shelf_mark(body, size, text, rng):
    """Torn masking strip on a reused carton."""
    w, d, h = size
    length = min(.236, .47*w)
    width = min(.037, .21*h)
    tilt = rng.uniform(-.084,.084)

    def place(x,z,lift=.00029):
        return (.032*w+x, -.5*d-lift, .781*h+z+tilt*x)

    vertices, faces = [], []
    for i in range(18):
        f = i/17
        for x in (-.5*length, .5*length):
            x += .0044*f + rng.uniform(-.0024, .0024)
            vertices.append(place(x, width*(f-.5), .00014))
        if i:
            k = 2*i
            faces.append((k-2,k-1,k+1,k))
    body.mesh(vertices,faces,'fb_tape')
    handwrite(body, text, min(width*.617, length*.883/len(text)), 'fb_ink', place)


def shipping_box(r, name, pos, size, marking, yaw=0):
    w, d, h = size
    rng = random.Random(name)
    body = r.body(name, pos, rot=yaw, mass=max(.16, 75*w*d*h))
    r.material('parcel_buff', '#c0a47e', rough=.68, style='cardboard')
    r.material('parcel_kraft', '#927354', rough=.71, style='cardboard')
    r.material('parcel_white', '#dad7c6', rough=.70, style='cardboard')
    r.material('parcel_seal', '#83552d', rough=.33, style='foil')
    r.material('parcel_honey', '#b79361', rough=.27, style='foil')
    r.material('parcel_label', '#eeeae1', rough=.65, style='paper')
    microscope = r.name in ('nikon','zeiss')
    tints = ('parcel_buff', 'fb_kraft', 'parcel_kraft', 'cardboard', 'parcel_white')
    # The microscope rooms also apply their own brand colours to part zero.
    along_x = w>d and not microscope
    skin(body, size, 'fb_kraft' if microscope else rng.choice(tints), rng, along_x)
    body.box((0,0,h*.5), size, None)
    packing_tape(body, size, rng.choice(('parcel_seal','parcel_honey','fb_tape')), rng, along_x)
    if marking:
        label(body, size, marking, rng)
    if not microscope:
        handling_print(body, size, rng, along_x)
    return body


def corrugation(mat, coords, patches):
    """Faint flutes under the outer ply and exposed pulp along the fold edges."""
    nodes = mat.node_tree.nodes
    inputs = nodes['Principled BSDF'].inputs
    link = mat.node_tree.links.new
    # Pressure lines from the glued inner ply, spaced about 4 mm apart.
    phase = nodes.new('ShaderNodeVectorMath')
    phase.location = (-990,-668)
    phase.operation = 'DOT_PRODUCT'
    phase.inputs[1].default_value = (1524,1524,0)
    link(coords.outputs['Object'],phase.inputs[0])
    sine = nodes.new('ShaderNodeMath')
    sine.location = (-653,-668)
    sine.operation = 'SINE'
    link(phase.outputs['Value'],sine.inputs[0])
    emboss = nodes.new('ShaderNodeBump')
    emboss.location = (12,-581)
    emboss.inputs['Distance'].default_value = .000051
    link(sine.outputs[0],emboss.inputs['Height'])
    link(inputs['Normal'].links[0].from_socket,emboss.inputs['Normal'])
    link(emboss.outputs[0],inputs['Normal'])
    centre = nodes.new('ShaderNodeVectorMath')
    centre.operation = 'SUBTRACT'
    centre.location = (-1388,970)
    centre.inputs[1].default_value = (.5,.5,.5)
    link(coords.outputs['Generated'],centre.inputs[0])
    abspos = nodes.new('ShaderNodeVectorMath')
    abspos.operation = 'ABSOLUTE'
    abspos.location = (-1200,970)
    link(centre.outputs[0],abspos.inputs[0])
    split = nodes.new('ShaderNodeSeparateXYZ')
    split.location = (-1009,970)
    link(abspos.outputs[0],split.inputs[0])
    x,y,z = split.outputs

    def combine(op, a, b, pos):
        node = nodes.new('ShaderNodeMath')
        node.location = pos
        node.operation = op
        link(a,node.inputs[0])
        link(b,node.inputs[1])
        return node.outputs[0]

    # Two coordinates close to the boundary identify an edge.
    vertical = combine('MINIMUM', x, y, (-815,1095))
    side = combine('MAXIMUM', x, y, (-815,940))
    end = combine('MINIMUM', z, side, (-649,940))
    edge = combine('MAXIMUM', vertical, end, (-483,1090))
    vary = nodes.new('ShaderNodeMath')
    vary.operation = 'MULTIPLY_ADD'
    vary.location = (-310,1070)
    vary.inputs[1].default_value = .153
    link(patches.outputs[0],vary.inputs[0])
    link(edge,vary.inputs[2])
    weight = nodes.new('ShaderNodeMapRange')
    weight.location = (-113,1090)
    weight.inputs['From Min'].default_value = .565
    weight.inputs['From Max'].default_value = .597
    weight.inputs['To Max'].default_value = .76
    link(vary.outputs[0],weight.inputs['Value'])
    mix = nodes.new('ShaderNodeMixRGB')
    mix.location = (128,901)
    mix.inputs[2].default_value = (.565,.389,.222,1.)
    link(weight.outputs[0],mix.inputs[0])
    link(inputs['Base Color'].links[0].from_socket,mix.inputs[1])
    link(mix.outputs[0],inputs['Base Color'])
