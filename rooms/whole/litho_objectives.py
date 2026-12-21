"""Optiphot revolver, machined objective seats and long-working-distance lenses."""
from functools import partial
from math import cos, pi, sin, tan, tau

import numpy as np

from ..decals import decal
from ..geometry import loft
from ..scene import rotation
from .litho_art import DESIGNS, surface, text


LENSES = ((10, "yellow"), (20, "green"), (40, "ultramarine"), (5, "red"))
INDEX_TOLERANCE = .037  # Fraction of the slot pitch.
# Apertures and parfocal offsets used by the reflected-light sensor.
LENS_DATA = {5: (.11, -.000051), 10: (.25, 0.), 20: (.36, .000027), 40: (.55, .000014)}
PIVOT = (0., -.049, .280)
TILT = .386
PITCH_RADIUS = .0316
DATUM_Z = -.005

# Axial distance to the retaining lip, clear radius, and sleeve clocking.
# Dimensions are estimates. The clear radius admits the modeled NA at focus.
FRONTS = {5: (.0335, .0049, -1.24), 10: (.0370, .0072, 2.71),
          20: (.0396, .0090, 1.55), 40: (.0425, .0118, -.56)}
SEAT = .0065
SLEEVE = .0185
SLEEVE_RADIUS = .01295
END_CAP = .0039


def datum(slot):
    """Optical datum in the rotating frame. The indexed axis is vertical."""
    angle = slot*pi/2
    return np.array((-PITCH_RADIUS*sin(angle), PITCH_RADIUS*cos(angle), DATUM_Z))


def saddle(body):
    """Sloping bearing shoe beneath the horizontal head casting."""
    theta = np.arange(96)*tau/96
    rings = []
    for radius, level in ((.001, 0), (.034, 0), (.035, .0006),
                          (.035, None), (.001, None)):
        x, y = radius*np.cos(theta), -.022 + radius*np.sin(theta)
        z = PIVOT[2] + .00395/cos(TILT) - (y-PIVOT[1])*tan(TILT)
        z = np.full(len(x), .292) if level is None else z + level
        rings.append(np.column_stack((x, y, z)))
    loft(body, rings, "nikon_bone")


def revolver(t):
    """Four inclined flats meet the objective collars at right angles."""
    seat_r = PITCH_RADIUS + SEAT*sin(TILT)
    seat_z = DATUM_Z - SEAT*cos(TILT)
    theta = np.arange(160)*tau/160
    flat = np.maximum(abs(np.cos(theta)), abs(np.sin(theta)))
    # Round the four corners between seats, outside the collars' footprints.
    delta = abs(abs(np.cos(theta)) - abs(np.sin(theta)))
    flat += np.maximum(0, .14 - delta)**2 / (.14*4)

    def section(radius, z):
        return np.column_stack((radius*np.cos(theta), radius*np.sin(theta),
                                np.broadcast_to(z, theta.shape)))

    rings = []
    for radius in (.006, .013, .016, .018, .020, .021, .0456, .0460):
        z = seat_z + tan(TILT)*(np.maximum(.014, radius*flat) - seat_r)
        rings.append(section(radius, z))
    rings.extend((section(.04625, z+.00023), section(.04625, -.00465),
                  section(.04618, -.0045), section(.006, -.0045)))
    loft(t, rings, "optiphot_enamel")
    t.cyl((0,0,-.01805), .006, .0022, "optiphot_gunmetal", .00024, collide=False, n=72)
    t.cyl((0,0,-.0192), .0018, .00015, "black", collide=False, n=6)
    # The grip stays above the objective seats. Its ribs end in smooth lips.
    knurl(t, (0,0,0), (0,0,0), -.0045, .0023, .047, 156, .00036, "optiphot_enamel")
    t.cyl((0,0,.0031), .0158, .0016, "optiphot_gunmetal", .00025, collide=False, n=96)
    t.cyl((0,0,-.0018), .047, .0082, None)
    t.cyl((0,0,-.011), .020, .015, None)


def knurl(body, origin, rot, start, end, radius, teeth, depth, mat):
    theta = np.arange(6*teeth)*tau/(6*teeth)
    groove = depth*(.5-.5*np.cos(teeth*theta))**1.8
    axes = rotation(rot)
    rings = []
    for z, r in ((start, radius-.0005), (start+.00023, radius-.00009),
                 (start+.00039, radius), (start+.00066, radius-groove),
                 (end-.00066, radius-groove), (end-.00039, radius),
                 (end-.00023, radius-.00009), (end, radius-.0005),
                 (end, radius-.0012), (start, radius-.0012)):
        points = np.column_stack((r*np.cos(theta), r*np.sin(theta), np.full(len(theta), z)))
        rings.append(origin + points @ axes.T)
    loft(body, rings, mat)
    # Solid end faces follow the flat lips. The inner disk is also the
    # roof of the revolver when used for the main grip.
    body.cyl(origin + axes[:, 2]*(start+end)/2, radius-.00119, end-start,
             mat, rot=rot, collide=False, n=120)


def inscription(mag):
    """Blackened engraving, lathe marks and small handling scratches on nickel."""
    from PIL import Image

    width = 1536
    scale = width/(tau*SLEEVE_RADIUS)
    rows = round((FRONTS[mag][0]-END_CAP-SLEEVE)*scale)
    image, d = surface(width, rows, "#c9c8c2")
    rng = np.random.default_rng(mag)
    for _ in range(62):
        x, y = rng.uniform((0, 0), (width, rows))
        dx, dy = rng.normal((0, 0), (24, 9))
        d.line((x, y, x+dx, y+dy), fill="#afb0ac" if dx < 0 else "#dbd9d4")
    na = LENS_DATA[mag][0]
    for dy, label, size, font in ((-.00335, "Nikon", .0037, "italic"),
                                  (.0002, f"{mag} / {na:.2f}", .0032, "bold"),
                                  (.00328, "ELWD   160 / –", .00223, "sans")):
        text(d, width*.5, rows*.5+dy*scale, label, round(size*scale), "#191919", font)
    text(d, width*.86, rows*.54, "JAPAN", round(.002*scale), "#282827", "sans")
    grain = rng.normal(0, 3.2, (rows, 1, 1)) + rng.normal(0, 2.0, (rows, width, 1))
    return Image.fromarray(np.clip(np.asarray(image)+grain, 0, 255).astype(np.uint8))


for mag, _ in LENSES:
    DESIGNS[f"decal_litho_objective_{mag}"] = partial(inscription, mag)


def objective(t, room, slot, mag, color):
    tip, aperture, clock = FRONTS[mag]
    rot = (pi+TILT, 0., slot*pi/2)
    axes = rotation(rot)
    origin = datum(slot)
    axis = axes[:, 2]
    alloy, dark = "optiphot_nickel", "optiphot_gunmetal"

    def turned(profile, mat):
        t.lathe(origin, profile, mat, rot, n=96)

    # The faces meet at a shoulder. Separate lips catch light at the
    # black socket, locking nut and recessed enamel magnification band.
    turned([(.009,SEAT), (.012,SEAT), (.01215,SEAT+.00015), (.01215,.00863),
            (.01185,.00893), (.0117,.00893), (.0117,.0094), (.009,.0094)], dark)
    turned([(.010,.0094), (.01275,.0094), (.01303,.00968), (.01303,.01142),
            (.01285,.0116), (.01272,.0116), (.01272,.0129), (.01285,.0129),
            (.01303,.01308), (.01303,.01396), (.01351,.01455),
            (.01351,.01475), (.010,.01475)], alloy)
    turned([(.01272,.0116), (.01296,.0116), (.01296,.0129), (.01272,.0129)], color)
    knurl(t, origin, rot, .01475, SLEEVE, .0141, 90, .000195, alloy)

    end = tip-END_CAP
    height = end - SLEEVE

    def project(u, v):
        angle = u*tau + clock
        return origin + axes @ (-SLEEVE_RADIUS*sin(angle), -SLEEVE_RADIUS*cos(angle),
                                SLEEVE + (.5-v)*height)

    name = f"litho_objective_{mag}"
    # The engraved jacket itself forms the wall. A plane in front of a
    # curved barrel would lift the characters off the surface at both ends.
    decal(room, t, name, project, cols=192, rough=.38, metal=.92)
    lip = max(.00825, aperture+.00081)
    turned([(.01265,end), (SLEEVE_RADIUS,end), (SLEEVE_RADIUS,end+.00027),
            (.01277,end+.00045), (.01265,end+.00045)], alloy)
    turned([(.01245,end+.00045), (.01276,end+.00045), (.01276,end+.00075),
            (.01245,end+.00075)], dark)
    turned([(.01248,end+.00075), (.01291,end+.00075), (.01308,end+.00092),
            (.01308,end+.00145), (.01299,end+.0016), (lip,tip-.00023),
            (lip-.00015,tip), (aperture+.00038,tip), (aperture+.00026,tip-.00012),
            (aperture+.00026,tip-.00195)], alloy)
    turned([(aperture,tip-.00195), (aperture+.00026,tip-.00195),
            (aperture+.00026,tip-.0002), (aperture,tip-.00043)], dark)
    dome = [(aperture*u, tip-.00018-.00065*u*u) for u in np.linspace(1.,0.,10)]
    turned([(0,tip-.00138), (aperture,tip-.00138), *dome], "optiphot_front_lens")
    pupil = room.material(f"objective_{mag}", "665d4e", .52, .137, style="flat")
    t.cyl(origin+(tip-.00156)*axis, .0024, .00017, pupil, .00004, rot, False, 64)
    t.cyl(origin+(tip-.00179)*axis, aperture, .00026, dark, rot=rot, collide=False, n=96)

    # Stepped collision envelopes cover the milled grip and the retaining lip.
    for low, high, radius in ((SEAT,.01475,.01351), (.01475,SLEEVE,.0141),
                              (SLEEVE,tip-.001,.01308), (tip-.001,tip,lip)):
        t.cyl(origin+(low+high)*.5*axis, radius, high-low, None, rot=rot)


def turret(b, room):
    t = room.body("optiphot_nosepiece", PIVOT, (-TILT,0.,0.), mass=.612, parent=b.name,
                  joint=dict(type="hinge", axis=(0,0,1), limited="false",
                             damping=.022, frictionloss=.00021))
    room.material("optiphot_enamel", "27282c", .48, .32, "paint")
    room.material("optiphot_nickel", "bfc1c2", .95, .26, "steel")
    room.material("optiphot_gunmetal", "393638", .89, .32, "brushed")
    room.material("optiphot_front_lens", "7589b5", .23, .082, "glass", transmission=.85)
    revolver(t)
    for slot, (mag, color) in enumerate(LENSES):
        objective(t, room, slot, mag, color)


def finish(materials):
    """Keep instrument-sized machining marks and recessed matte legends."""
    for name in ("optiphot_enamel", "optiphot_nickel", "optiphot_gunmetal"):
        mat = materials[name]
        mat["local_wear"] = True
        mat.node_tree.nodes["Bump"].inputs["Distance"].default_value = .000003
    nodes = materials["optiphot_nickel"].node_tree.nodes
    nodes["Noise Texture"].inputs["Scale"].default_value = 7100.
    nodes["Bump"].inputs["Distance"].default_value = .0000009
    nodes["Map Range"].inputs["To Min"].default_value = .235
    nodes["Map Range"].inputs["To Max"].default_value = .365
    for mag, _ in LENSES:
        mat = materials[f"decal_litho_objective_{mag}"]
        mat["local_wear"] = True
        nodes, link = mat.node_tree.nodes, mat.node_tree.links.new
        inputs = nodes["Principled BSDF"].inputs
        color = nodes["Image Texture"].outputs["Color"]
        for key, ink, metal in (("Metallic", .09, .94), ("Roughness", .74, .358)):
            ramp = nodes.new("ShaderNodeMapRange")
            ramp.inputs["From Min"].default_value = .035
            ramp.inputs["From Max"].default_value = .61
            ramp.inputs["To Min"].default_value = ink
            ramp.inputs["To Max"].default_value = metal
            link(color, ramp.inputs[0])
            link(ramp.outputs[0], inputs[key])
        bump = nodes["Bump"]
        bump.inputs["Distance"].default_value = .000038
        link(color, bump.inputs["Height"])
    # A thin low-index coating on the front crown glass changes the hue
    # of grazing reflections. The calibration slide is uncoated.
    front = materials["optiphot_front_lens"].node_tree.nodes["Principled BSDF"].inputs
    front["IOR"].default_value = 1.62
    if "Thin Film Thickness" in front:
        front["Thin Film Thickness"].default_value = 109.
        front["Thin Film IOR"].default_value = 1.38
    slide = materials["optiphot_slide_glass"]
    slide["local_wear"] = True
    nodes, link = slide.node_tree.nodes, slide.node_tree.links.new
    shader = nodes["Principled BSDF"].inputs
    shader["IOR"].default_value = 1.52
    coords = nodes.new("ShaderNodeTexCoord")
    film = nodes.new("ShaderNodeTexNoise")
    film.inputs["Scale"].default_value = 148.
    film.inputs["Detail"].default_value = 5.6
    film.inputs["Distortion"].default_value = .57
    link(coords.outputs["Object"], film.inputs["Vector"])
    for key, clean, residue in (("Roughness", .009, .20), ("Transmission Weight", 1., .975)):
        finish = nodes.new("ShaderNodeMapRange")
        finish.inputs["From Min"].default_value = .49
        finish.inputs["From Max"].default_value = .72
        finish.inputs["To Min"].default_value = clean
        finish.inputs["To Max"].default_value = residue
        link(film.outputs["Fac"], finish.inputs[0])
        link(finish.outputs[0], shader[key])
