"""Surface wear for the bonding and transfer benches, in object coordinates."""
from math import tau

from .fabrication_wear import apply_marks, handling_map


def grain(material, contrast, relief):
    """Let the original steel grain scatter highlights on bare surfaces."""
    inputs = material.node_tree.nodes['Principled BSDF'].inputs
    ramp = inputs['Base Color'].links[0].from_node
    noise = ramp.inputs[0].links[0].from_node
    noise.inputs[0].default_value = .24
    for color, sign in zip(ramp.color_ramp.elements, (-1, 1)):
        color.color = (*(v*(1.+contrast*sign) for v in material.diffuse_color[:3]), 1.)
    inputs['Normal'].links[0].from_node.inputs['Distance'].default_value = relief
    finish = inputs['Roughness']
    spread = finish.links[0].from_node.inputs
    spread['To Min'].default_value = finish.default_value - .101
    spread['To Max'].default_value = finish.default_value + .098


def patina(material, scale, threshold, tint):
    """Cluster fine pits into patches, retaining the substrate finish beneath."""
    nodes = material.node_tree.nodes
    link = material.node_tree.links.new
    inputs = nodes.get("Principled BSDF").inputs
    coords = nodes.new("ShaderNodeTexCoord")
    coords.location = (-940, 690)
    mask = nodes.new("ShaderNodeMath")
    mask.operation = "MULTIPLY"
    mask.location = (-492, 690)
    for i, rate in enumerate(scale):
        noise = nodes.new("ShaderNodeTexNoise")
        noise.location = (-728, 660+310*i)
        noise.inputs['Scale'].default_value = rate
        noise.inputs['Detail'].default_value = 7
        noise.inputs['Roughness'].default_value = .65
        noise.inputs['Distortion'].default_value = .28
        link(coords.outputs['Object'], noise.inputs['Vector'])
        link(noise.outputs['Fac'], mask.inputs[i])
    tone = nodes.new("ShaderNodeMapRange")
    tone.location = (-268, 720)
    tone.inputs['From Min'].default_value = threshold[0]
    tone.inputs['From Max'].default_value = threshold[1]
    link(mask.outputs[0], tone.inputs['Value'])
    mix = nodes.new("ShaderNodeMixRGB")
    mix.location = (18, 740)
    mix.inputs[2].default_value = (*tint, 1)
    link(tone.outputs[0], mix.inputs[0])
    link(inputs['Base Color'].links[0].from_socket, mix.inputs[1])
    link(mix.outputs[0], inputs['Base Color'])


def scratches(material, scale=1.):
    """Sparse narrow scratches across the direction of the original brushing."""
    nodes = material.node_tree.nodes
    link = material.node_tree.links.new
    inputs = nodes.get('Principled BSDF').inputs
    coords = nodes.new('ShaderNodeTexCoord')
    coords.location = (-1140, -550)
    for i, angle in enumerate((-.47, 1.23)):
        y = -620 - 380*i
        orient = nodes.new('ShaderNodeVectorRotate')
        orient.rotation_type = 'Z_AXIS'
        orient.inputs['Angle'].default_value = angle
        orient.location = (-910, y)
        link(coords.outputs['Object'], orient.inputs['Vector'])
        stretch = nodes.new('ShaderNodeVectorMath')
        stretch.location = (-680, y)
        stretch.operation = 'MULTIPLY'
        stretch.inputs[1].default_value = (1490, 13+14*i, 770)
        link(orient.outputs[0], stretch.inputs[0])
        abrasion = nodes.new('ShaderNodeTexNoise')
        abrasion.location = (-454, y)
        abrasion.inputs['Scale'].default_value = scale
        abrasion.inputs['Detail'].default_value = 1.6
        link(stretch.outputs[0], abrasion.inputs['Vector'])
        peaks = nodes.new('ShaderNodeMapRange')
        peaks.location = (-246, y)
        peaks.inputs['From Min'].default_value = .694
        peaks.inputs['From Max'].default_value = .795
        link(abrasion.outputs[0], peaks.inputs['Value'])
        bump = nodes.new('ShaderNodeBump')
        bump.location = (-35, y)
        bump.invert = True
        bump.inputs['Distance'].default_value = .000085/scale
        link(inputs['Normal'].links[0].from_socket, bump.inputs['Normal'])
        link(peaks.outputs[0], bump.inputs['Height'])
        link(bump.outputs['Normal'], inputs['Normal'])


def thread(material):
    """A thread glint on each of the board's 391 recessed mounting bores."""
    nodes = material.node_tree.nodes
    link = material.node_tree.links.new
    inputs = nodes.get('Principled BSDF').inputs
    coords = nodes.new('ShaderNodeTexCoord')
    coords.location = (-960, -1400)
    split = nodes.new('ShaderNodeSeparateXYZ')
    split.location = (-761, -1400)
    link(coords.outputs['Object'], split.inputs[0])
    pitch = nodes.new('ShaderNodeMath')
    pitch.location = (-540, -1400)
    pitch.operation = 'MULTIPLY'
    pitch.inputs[1].default_value = tau/.00127
    link(split.outputs['Z'], pitch.inputs[0])
    wave = nodes.new('ShaderNodeMath')
    wave.location = (-338, -1400)
    wave.operation = 'SINE'
    link(pitch.outputs[0], wave.inputs[0])
    bump = nodes.new('ShaderNodeBump')
    bump.location = (-106, -1400)
    bump.inputs['Distance'].default_value = .00018
    link(wave.outputs[0], bump.inputs['Height'])
    link(inputs['Normal'].links[0].from_socket, bump.inputs['Normal'])
    link(bump.outputs[0], inputs['Normal'])


def drill_rims(surface, materials, lift=False):
    """Threaded barrels and shadowed seats on the breadboard and Z lift."""
    import numpy as np

    mesh = surface.data
    top = .016 if lift else .024
    surface.active_material = materials['fb_ground' if lift else 'fb_board']
    for name in ('chrome', 'fb_bore', 'anodized'):
        mesh.materials.append(materials[name])
    # Cut flank, threaded barrel and shadowed seat.
    for face in mesh.polygons:
        if face.center.z < top-.0057:
            face.material_index = 3
        elif face.center.z < top-.00065:
            face.material_index = 2
        elif face.center.z < top-.00002:
            face.material_index = 1
    if lift:
        return
    # Widen the breadboard chamfer to match photo 230.
    co = np.empty((len(mesh.vertices), 3), dtype=np.float32)
    mesh.vertices.foreach_get("co", co.ravel())
    delta = co[:, :2] - np.rint(co[:, :2]/.0254)*.0254
    mouth = (co[:, 2]>.02399) & (np.linalg.norm(delta, axis=1)<.00312)
    co[mouth, :2] += .27*delta[mouth]
    mesh.vertices.foreach_set("co", co.ravel())
    mesh.update()


def faded_marker(material):
    """Break up the old marker strokes where the operator handles the lift."""
    nodes = material.node_tree.nodes
    link = material.node_tree.links.new
    noise = nodes.new('ShaderNodeTexNoise')
    noise.location = (-636, 668)
    noise.inputs['Scale'].default_value = 581
    noise.inputs['Detail'].default_value = 4.8
    link(nodes['Texture Coordinate'].outputs['Object'], noise.inputs['Vector'])
    fade = nodes.new('ShaderNodeMapRange')
    fade.location = (-327, 668)
    fade.inputs['From Min'].default_value = .337
    fade.inputs['From Max'].default_value = .693
    link(noise.outputs[0], fade.inputs[0])
    link(fade.outputs[0], nodes['Principled BSDF'].inputs['Alpha'])


def customize(room, state, originals, materials):
    handling = handling_map(room)
    plate = materials['fb_plate']
    patina(materials['fb_shelf_steel'], (28,357), (.347,.404), (.117,.091,.071))
    patina(materials['fb_powder'], (24, 958), (.342, .434), (.31, .265, .204))
    grain(materials['fb_film'], .077, .0001)
    film = materials['fb_torn_film']
    patina(film, (130, 668), (.226, .379), (.13, .115, .097))
    # A single peeled film surface has no refracting back face. Allow
    # a fraction of the rays to see the worktop directly.
    film.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = .54
    scratches(plate, 2.8 if room.name == 'transfer' else 1.)
    roughness = plate.node_tree.nodes['Principled BSDF'].inputs['Roughness']
    roughness.links[0].from_node.inputs['To Min'].default_value = .297
    roughness.links[0].from_node.inputs['To Max'].default_value = .496
    if room.name == 'bonder':
        deck = materials['fb_deck']
        grain(deck, .29, .000039)
        scratches(deck, 1.8)
        apply_marks(deck, handling, room.desk, originals['platform'], .83)
        originals['Continuous optical diffuser'].active_material = materials['ring_diffuser']
        for name, obj in originals.items():
            if name.startswith(('Gold pad ', 'Lithography ')):
                obj.active_material = materials['wire_gold']
            elif name.startswith(('Machined asymmetric tool-head frame', 'Rear pivot upright',
                                  'Shaped front pivot cheek', 'Front yoke stop lug')):
                obj.active_material = materials['fb_yoke']
            elif name.endswith('panel legend') or name in ('Tool heat legend', 'Ultrasonic test label'):
                obj.scale *= 1.56
                # Silk screen sits directly on the powder coat. A gap casts
                # a conspicuous second outline beneath each character.
                obj.location.y = -.01754 if name.startswith(('TAIL','CLAMP')) else -.01954
                obj.data.offset = .000046
            elif name.endswith(('conical mounting bezel','mounting hex nut','toggle lever')):
                obj.active_material = materials['fb_nickel']
            elif name.startswith(('Retaining strip screw','Top control-panel screw')) and obj.active_material.name == 'steel':
                obj.active_material = materials['fb_nickel']
            elif name.startswith('Heat regulator numeral'):
                obj.scale *= 1.95
                obj.location.y = -.02855
        logo = originals['West Bond name']
        logo.active_material = materials['fb_oxblood']
        logo.scale *= 1.54
        logo.scale.x *= 1.074
        logo.location.y = -.01956
        dial = originals['Tool heat knob']
        dial.scale.x *= .91
        dial.scale.y *= .91
        dial.active_material = materials['fb_dial']
        shader = materials['fb_dial'].node_tree
        inputs = shader.nodes['Principled BSDF'].inputs
        inputs['Anisotropic'].default_value = .67
        tangent = shader.nodes.new('ShaderNodeTangent')
        tangent.direction_type = 'RADIAL'
        tangent.axis = 'Z'
        shader.links.new(tangent.outputs['Tangent'],inputs['Tangent'])
        grain(materials['fb_nickel'],.121,.0000078)
        grain(materials['fb_dial'],.045,.0000058)
        scratches(materials['fb_collet'], 4.)
        originals['Angled front tool collet'].active_material = materials['fb_collet']
        patina(materials['fb_esd'], (12, 148), (.343, .408), (.081, .052, .029))
        patina(materials['fb_bottle'], (15, 102), (.307, .369), (.072, .025, .018))
        patina(materials['fb_old_patch'], (224, 840), (.177, .281), (.019, .012, .010))
        patina(materials['fb_panel'], (26, 947), (.339, .447), (.125, .121, .114))
        patina(plate, (47, 556), (.310, .389), (.113, .100, .090))
        patina(materials['fb_aged_ball'], (76, 960), (.32, .37), (.52, .31, .073))
        originals['Stainless working deck'].active_material = deck
        originals['Workholder metal platen'].active_material = plate
        originals['Manual ball handle'].active_material = materials['fb_aged_ball']
    else:
        board = materials['fb_board']
        bore = materials['fb_bore']
        ground = materials['fb_ground']
        casting = materials['fb_optical_cast']
        grain(board, .37, .000048)
        grain(ground, .36, .000047)
        scratches(materials['fb_black_aluminum'], 2.5)
        grain(materials[room.desk_mat], .51, .00009)
        patina(casting, (81, 648), (.353, .49), (.032, .032, .039))
        scratches(ground, 3.)
        patina(ground, (61, 957), (.342, .455), (.132, .109, .089))
        patina(plate, (24, 568), (.330, .405), (.126, .119, .107))
        thread(bore)
        scratches(board)
        patina(board, (29, 397), (.353, .46), (.148, .119, .11))
        apply_marks(board, handling, room.desk, originals['base'], .74)
        faded_marker(materials['fb_faded_ink'])
        for name, obj in originals.items():
            if name.startswith('Optical breadboard margin'):
                obj.active_material = board
            elif name.startswith('Kinematic polished support ball'):
                obj.active_material = materials['fb_hardened']
            elif name.startswith(('481-A rotating top', 'sample_y moving drilled plate',
                                  'sample_x moving drilled plate', 'Horizontal stamp support',
                                  'stamp_z drilled lift table', 'stamp_z front face land',
                                  'stamp_z lift skirt', 'Vertical face plate')):
                obj.active_material = ground
            elif name.startswith(('Motic lower optical casting', 'Motic upper prism',
                                  'Motic binocular bridge', 'Motic curved prism lobe')):
                obj.active_material = casting
            elif name.startswith('Objective front optical coating'):
                # Isolate each lens's reflected-light source from the rest
                # of the glass. Its power follows the selector and the lamp.
                lens = obj.active_material.copy()
                obj.active_material = lens
                shader = lens.node_tree.nodes['Principled BSDF']
                shader.inputs['Emission Color'].default_value = (1., .92, .76, 1.)
        originals['Optical breadboard substrate'].active_material = materials['anodized']
        drill_rims(originals['Optical breadboard drilled surface'], materials)
        drill_rims(originals['stamp_z drilled lift table drilled surface'], materials, lift=True)
        originals['Motic model'].scale *= 1.23
        originals['481-A manufacturer'].scale *= 1.27
        originals['Fiber-Lite formed upper housing'].active_material = materials['fb_powder']
        originals['Fiber-Lite lower chassis'].active_material = materials['fb_powder']
        originals['Vacuum valve body'].active_material = materials['fb_union']
        originals['Pump cover'].active_material = ground
        originals['Heated workholder'].active_material = plate
        originals['Glass stamp slide'].active_material = materials['glass']
        originals['Gold registration arrow'].active_material = materials['fb_gold']
        originals['Etched registration arrow'].active_material = materials['fb_etch']
    apply_marks(materials[room.desk_mat], handling, room.desk, originals['base'])
