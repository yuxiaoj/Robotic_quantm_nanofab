"""Closed wash bottles. The wet inner wall transmits more light than the dry wall."""
import numpy as np


WALL = .00115


def shell(room, bottle, profile, height, radius, neck, level, clarity, density):
    """Form a thin polyethylene wall, threaded mouth and a curved dip tube."""
    from .litho_props import bend
    mat = "polyethylene_" + bottle.name
    room.material(mat, "f5f3ed", rough=.228, style="glass", transmission=.516)
    outside = [(radius*u, height*v) for u,v in profile]
    # Interior cross-sections ordered by height, including the shoulder and neck.
    inside = [(radius*u-WALL, height*v) for u,v in (
        (.844,.035), (.977,.049), (1.,.067), (1.,.675), (.991,.713), (.959,.744),
        (.853,.774), (.896*neck,.818), (.842*neck,.859), (.756*neck,.931))]
    bottle.lathe((0,0,0), outside + inside[::-1] + [(0,inside[0][1])], mat, n=72)
    bend(bottle, [(0,0,.925*height), (-.021*radius,0,.63*height),
                   (.113*radius,.271*radius,.308*height), (.331*radius,.66*radius,.057*height)],
         .00263, "pp")
    level *= height
    bottle.mass, com, inertia = filled_inertia(inside, level, density)
    room.washes[bottle.name] = (inside, level, clarity, com, inertia)


def filled_inertia(profile, level, density):
    """Rigid load for manipulation, using the upright fill and approximate mould mass."""
    radii, heights = np.array(profile).T
    base, mouth = heights[0], heights[-1]
    # Stack fluid discs, wall annuli and two end discs (base and cap).
    edges = np.linspace(base, level, 50)
    fluid_z = (edges[:-1]+edges[1:])/2
    fluid_r = np.interp(fluid_z, heights, radii)
    fluid_mass = np.pi*density*fluid_r**2*np.diff(edges)
    wall_r = (radii[:-1]+radii[1:]+WALL)*.5
    wall_z = (heights[:-1]+heights[1:])*.5
    slope = np.hypot(np.diff(radii), np.diff(heights))
    wall_mass = 2*np.pi*919*WALL*wall_r*slope
    base_mass = np.pi*919*1.6*WALL*radii[0]**2
    cap_mass = .0087
    z = np.r_[fluid_z,wall_z,base-WALL,mouth+.0062]
    mass = np.r_[fluid_mass,wall_mass,base_mass,cap_mass]
    squared_radius = np.r_[fluid_r**2/2,wall_r**2,radii[0]**2/2,radii[-1]**2/2]
    # Include the extent of each long section along the bottle axis.
    length = np.r_[np.diff(edges),np.diff(heights),1.6*WALL,.027]
    center = mass@z/mass.sum()
    spin = mass@squared_radius
    pitch = spin/2 + mass@((z-center)**2+length**2/12)
    return mass.sum(), center, (pitch, pitch, spin)


def apply_inertia(room, bodies):
    from ..dynamics import numbers
    for name, (_, _, _, center, inertia) in room.washes.items():
        node = bodies[name].find("inertial")
        if node is not None:
            node.set("pos", numbers((0.,0.,center)))
            node.set("quat", "1 0 0 0")
            node.set("diaginertia", numbers(inertia))


def hydrostatic_curve(profile, level):
    """Plane offsets versus inclination for a constant volume in a body of revolution.

    The filled fraction of each horizontal slice is a circular segment.
    For each inclination bisect the plane height until the slices contain
    the same volume as the upright bottle. The result is in metres from
    the bottle origin along world up.
    """
    radius, height = np.array(profile).T
    z = np.linspace(height[0], height[-1], 201)
    dz = z[1] - z[0]
    mid = z[:-1] + dz/2
    r = np.interp(mid, height, radius)
    target = np.sum(r*r*np.clip((level-z[:-1])/dz, 0., 1.))
    # Sample uniformly in angle, so steep changes near vertical are resolved.
    projection = np.cos(np.linspace(np.pi, 0., 65))
    center = projection[:, None]*mid
    span = (1.-projection[:, None]**2)**.5*r
    low = (center-span).min(1)
    high = (center+span).max(1)
    for _ in range(21):
        guess = .5*(low+high)
        chord = np.clip((guess[:,None]-center)/np.maximum(span, .5*dz), -1., 1.)
        portion = .5 + (np.arcsin(chord)+chord*np.sqrt(1.-chord**2))/np.pi
        shallow = np.sum(portion*r*r, axis=1) < target
        low = np.where(shallow, guess, low)
        high = np.where(shallow, high, guess)
    result = .5*(low+high)
    result[-1] = level
    return projection, result


def finish(room, materials):
    """Bake the level curve into each material so moving a bottle in Blender also works."""
    for name, wash in room.washes.items():
        profile, level, clarity = wash[:3]
        tree = materials["polyethylene_" + name].node_tree
        link = tree.links.new

        def node(kind, x, y):
            n = tree.nodes.new("ShaderNode"+kind)
            n.location = (x, y)
            return n

        # Project the local coordinates onto the gravity axis. Translations
        # cancel, so this works in mounted and free-play coordinate frames.
        transform = node("VectorTransform", -1248, 450)
        transform.vector_type = "VECTOR"
        transform.convert_from, transform.convert_to = "WORLD", "OBJECT"
        transform.inputs[0].default_value = (0.,0.,1.)
        up = transform.outputs[0]
        zaxis = node("SeparateXYZ", -1044, 443)
        link(up,zaxis.inputs[0])
        local = node("TexCoord", -1231, 96).outputs["Object"]
        vertical = node("VectorMath", -1008, 128)
        vertical.operation = "DOT_PRODUCT"
        link(local,vertical.inputs[0])
        link(up,vertical.inputs[1])

        level_curve = node("FloatCurve", -820, 525)
        mapping = level_curve.mapping
        mapping.use_clip = False
        mapping.clip_min_x, mapping.clip_max_x = -1., 1.
        mapping.clip_min_y, mapping.clip_max_y = -.29, .29
        points = mapping.curves[0].points
        x, z = hydrostatic_curve(profile,level)
        points[0].location = (x[0],z[0])
        points[1].location = (x[-1],z[-1])
        for u, v in zip(x[1:-1],z[1:-1]):
            points.new(u,v)
        mapping.update()
        link(zaxis.outputs["Z"],level_curve.inputs["Value"])
        depth = node("Math", -544, 356)
        depth.operation = "SUBTRACT"
        link(level_curve.outputs["Value"],depth.inputs[0])
        link(vertical.outputs["Value"],depth.inputs[1])

        bsdf = tree.nodes["Principled BSDF"]
        bsdf.location = (52,271)
        bsdf.inputs["IOR"].default_value = 1.461
        bsdf.inputs["Subsurface Weight"].default_value = .185
        bsdf.inputs["Subsurface Scale"].default_value = .0017
        for j, (input_name, dry, wet) in enumerate((
            ("Transmission Weight", .383, .383+.43*clarity),
            ("Roughness", .269, .269-.113*clarity),
        )):
            response = node("MapRange", -261, 535-j*354)
            response.interpolation_type = "SMOOTHSTEP"
            response.inputs["From Min"].default_value = -.00139
            response.inputs["From Max"].default_value = .00057
            response.inputs["To Min"].default_value = dry
            response.inputs["To Max"].default_value = wet
            link(depth.outputs[0],response.inputs["Value"])
            link(response.outputs[0],bsdf.inputs[input_name])
        skin = node("TexNoise", -770, -5)
        skin.inputs["Scale"].default_value = 131.
        skin.inputs["Detail"].default_value = 3.
        link(local,skin.inputs["Vector"])
        bump = node("Bump", -492, -74)
        bump.inputs["Distance"].default_value = .000037
        link(skin.outputs["Fac"],bump.inputs["Height"])
        link(bump.outputs[0],bsdf.inputs["Normal"])
