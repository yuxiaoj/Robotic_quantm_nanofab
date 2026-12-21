"""XETCH X3 and Heidelberg MLA150 instrument details in their local frames."""
from dataclasses import replace
from math import pi

from PIL import ImageDraw

from mobile_lab.stations import ETCHER, MLA
from rooms import artwork, nanolab_art, nanolab_machines
from rooms.decals import decal
from rooms.fabrication_props import bolt, ring
from rooms.nanolab import strip
from rooms.props import FRONT
from .fittings import cord, install, room


@artwork.design
def mobile_x3():
    """Keep the X3 menu and reserve four dark cells for live measurements."""
    panel = nanolab_art.screen("etcher_2")
    d = ImageDraw.Draw(panel)
    labels = ("Cycle  (s)", "Pressure  (kPa)", "Hood  (mm)", "Viewport  (°)")
    for i, label in enumerate(labels):
        y = 322+117*i
        d.rectangle((802, y-38, 1066, y+38), fill="#c1d4e8")
        d.text((829, y), label, fill="#1b274b", font=artwork.face(26), anchor="lm")
    return panel


def keep(r, names):
    """Use the selected fittings without importing adjacent standalone benches."""
    r.bodies = {name: r.bodies[name] for name in names}
    r.cables.clear()
    for b in r.bodies.values():
        b.parts = [p for p in b.parts if p.kind != "readout"]


def microscope(r):
    """Bolt the scope outrigger to a flanged side shelf with two knee braces."""
    b = r.body("microscope_bench")
    b.box((-.466, .054, 1.059), (.272, .408, .024), "charcoal", .004)
    b.box((-.464, -.147, 1.054), (.269, .005, .014), "steel", .001, collide=False)
    b.box((-.341, .054, .914), (.022, .349, .262), "anodized", .002)
    for y in (-.080, .184):
        # End shoes welded to the inward and upward faces of the brace.
        b.box((-.465, y, .931), (.033, .033, .314), "silver", .002, rot=(0,-.785,0))
        b.box((-.359, y, .852), (.017, .047, .104), "steel", .0016, collide=False)
        b.box((-.536, y, 1.038), (.109, .047, .019), "steel", .0016, collide=False)
        for z in (.816, .889):
            bolt(b, (-.362, y-.024, z), .004, front=True)
    b.cyl((-.375, .076, 1.103), .032, .035, "anodized", .002)
    ring(b, (-.375, .076, 1.122), .029, .017, .004, "steel")
    for x in (-.406, -.345):
        for y in (.045, .106):
            bolt(b, (x, y, 1.086), .004)
    # The photo shows a loose wipe on the sliding roof. Keep it nearby
    # without sweeping it into the open chamber as the hood retracts.
    wipe = r.bodies["folded_wipe"]
    wipe.pos = (-.522, .050, 1.07112)
    wipe.rot = (0, 0, 1.49)
    clamp = r.body("swivel_lock", parent="@boom")
    for z in (-.044, .044):
        ring(clamp, (0,0,z), .0312, .0171, .004, "steel")
    clamp.cyl((-.039, .004, 0), .0063, .027, "chrome", .001, (0,pi/2,0), False)
    clamp.cyl((-.061, .004, 0), .0175, .020, "black", .0022, (0,pi/2,0), False, n=7)
    # Compression sleeves on the twin sliding bars and black lens cells.
    for y in (-.040, -.308):
        for z in (-.020, .020):
            ring(clamp, (0,y,z), .014, .011, .021, "anodized", FRONT)
    scope = r.body("lens_cells", parent="@focus")
    for x in (-.031, .031):
        ring(scope, (x,-.045,.214), .0201, .013, .008, "rubber", (.6435,0,0))
        ring(scope, (x,-.025,.186), .0197, .018, .0016, "silver", (.6435,0,0))
    ring(scope, (0,0,.038), .033, .028, .0019, "silver")
    scope.text("5×", (0,-.0411,.088), .0043, "black", FRONT)


def etcher(root):
    r = room("etcher_2")
    nanolab_machines.etcher_2(r)
    keep(r, ("xetch_state", "viewport_disc", "emergency_stop_guard", "folded_wipe",
             "xetch_services", "extinguisher", "display_bracket", "keyboard", "mouse", "computer"))
    microscope(r)
    # Preserve the installed display mount and its contact volume. The keys
    # and mouse sit separately on the cantilever seen in IMG_2069.
    panel = r.body("operator_panel", parent="@base")
    panel.box((.475, .108, 1.608), (.377, .0035, .280), "black", .0015, collide=False)
    decal(r, panel, "mobile_x3",
          lambda u,v: (.475+.370*u, .1061, 1.608+.273*v), emission=.5)
    for j in range(5):
        panel.cyl((.588+.016*j, .1097, 1.460), .0031, .002,
                  "ledgreen" if j == 4 else "charcoal", .00065, FRONT, False)
    panel.text("DELL", (.475, .1096, 1.460), .0066, "silver", FRONT, font="bold")
    for x in (.261, .299):
        panel.cyl((x, -.141, 1.0982), .00471, .0002, "nl_unlit", collide=False)
    # Keep the clear wings of the stop guard within the original escutcheon.
    guard = r.bodies["emergency_stop_guard"]
    guard.parts = [replace(p, collide=False) for p in guard.parts]
    pc = r.bodies["computer"]
    power, outlets = strip(r, "pc_power_strip", (.548, .872, .451), 3)
    cord(r, "pc_power", pc, (.028, .191, .351), power, outlets[1],
         [(.608, .347, .170), (.702, .407, .036), (.721, .594, .026),
          (.656, .733, .148), (.585, .796, .337)])
    # Cable boots on the rear of both the keyboard and the tower.
    keys = r.bodies["keyboard"]
    seat = (.035, .071, .012)
    keys.box(seat, (.015, .007, .011), "plastic", .001, collide=False)
    keys.cyl((.035, .080, .012), .004, .020, "rubber", .0007, FRONT, False)
    pc.box((.038, .202, .271), (.015, .027, .009), "black", .0018, collide=False)
    pc.cyl((.038, .217, .271), .004, .014, "rubber", .00065, FRONT, False)
    r.cable("keyboard_usb", [keys.point((.035, .090, .012)), (.687, .067, 1.083),
                             (.696, .159, .998), (.670, .236, .744),
                             (.665, .283, .452), (.585, .304, .244),
                             pc.point((.038, .224, .271))],
            .0025, start=keys.name, end=pc.name)
    # Thin grey lead drops from the VESA post and rejoins the tower.
    bracket = r.bodies["display_bracket"]
    # The mobile machine has its own LCD, closer to the mounting pole.
    bracket.parts = [p for p in bracket.parts if p.pos[2] < 1.4]
    bracket.box((.579, .161, 1.522), (.035, .024, .017), "charcoal", .002, collide=False)
    bracket.cyl((.579, .18, 1.522), .006, .026, "rubber", .001, FRONT, False)
    pc.box((-.055, .204, .22), (.024, .030, .014), "plastic", .002, collide=False)
    pc.cyl((-.055, .221, .22), .0048, .016, "rubber", .00065, FRONT, False)
    r.cable("display_data", [(.579, .193, 1.522), (.551, .280, 1.452),
                             (.448, .324, 1.215), (.409, .341, .914),
                             (.404, .332, .571), (.403, .385, .294),
                             (.437, .351, .174), pc.point((-.055, .229, .22))],
            .0032, "charcoal", start=bracket.name, end=pc.name)
    install(root, r, "x/", ETCHER)


def writer(root):
    r = room("mla")
    nanolab_machines.mla(r)
    keep(r, ("head_label", "stage_laser_label", "pressure_glands"))
    b = r.bodies["head_label"]
    b.cyl((.416, -.388, .88917), .00537, .0002, "nl_unlit", collide=False)
    # Between the gauge box and writing head, beyond the carriage travel.
    r.cable("vacuum_supply", [(.364, -.340, .849), (.341, -.288, .840),
                              (.314, -.281, .877), (.308, -.291, .945),
                              (.325, -.327, 1.026), (.349, -.303, 1.063),
                              (.353, -.266, 1.068)], .0031, "rubber",
            start="pressure_glands", end="pressure_glands")
    install(root, r, "mla/", MLA)
