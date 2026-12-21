"""Bake rack, SETCAS spinner and cassette station opposite the wet benches."""
from math import pi

from PIL import ImageDraw

from mobile_lab.stations import PLATES, SPIN, TRANSFER
from rooms import (
    artwork, fabrication_props as stock, handling_screen, handling_wafer,
    nanolab_machines, process_equipment, process_equipment_tools,
)
from rooms import process_equipment_art  # registers SETCAS artwork
from rooms.decals import decal
from rooms.fabrication_stock import tissues
from rooms.nanolab import strip
from rooms.props import FRONT
from rooms.whole.litho_coater import sharps
from rooms.whole.litho_props import bend, print_label
from .fittings import cord, install, room
from .machines import keep
from .meters import SPIN_TILT


def plate_wiring(r):
    # A low row of sockets keeps the leads for the lower heaters beneath
    # the raised shelf.
    upper, u = strip(r, "upper_outlets", (-.039, .441, .425), 8)
    lower, v = strip(r, "lower_outlets", (-.013, .443, .106), 7)
    for i, x in enumerate((-.314, -.046)):
        high = r.body(f"heater_socket{i+1}", (x, .342, .252))
        cord(r, f"lead{i+1}", high, (0,0,0), upper, u[1+3*i],
             [(x+.049, .407, .236), (x+.119, .405, .260),
              (x+.127, .372, .315), (x+.090, .340, .387)])
        low = r.body(f"heater_socket{i+3}", (x, -.011 if i == 0 else -.092, .100))
        cord(r, f"lead{i+3}", low, (0,0,0), lower, v[1+3*i],
             [(x-.038, .113, .078), (x-.053, .223, .033),
              (x+.001, .291, .023), (x+.093, .321, .061)])
    cord(r, "lead5", r.bodies["auxiliary_rear"], (0, .151, .037), upper, u[7],
         [(.304, .406, .229), (.395, .403, .272), (.400, .358, .360),
          (.354, .339, .419)])
    cord(r, "lead6", r.bodies["auxiliary_front"], (0, .095, .037), lower, v[6],
         [(.290, .106, .081), (.328, .219, .029), (.331, .299, .021),
          (.302, .357, .068)])


def hotplates(root):
    r = room("multi_hotplate")
    # The lower shelf on the mobile bench stands 195 mm from the floor.
    r.floor = .19512-.19259-PLATES[2]
    nanolab_machines.multi_hotplate(r)
    keep(r, ("vented_splashback", "auxiliary_rear", "auxiliary_rear_panel",
             "auxiliary_rear_dial", "auxiliary_front", "auxiliary_front_panel",
             "auxiliary_front_dial", "calibration_tag", "used_ceramic",
             "laminator", "optical_tissue", "dispensing_pan", "masking_tape",
             "scribe", "sample_vial", "die_box"))
    splash = r.bodies["vented_splashback"]
    splash.pos = (.11, -.074, 0)
    print_label(r, splash, "caution", (-.677, .54175, .468), .148, .080)
    print_label(r, splash, "barcode", (.448, .54175, .459), .084, .038)
    plate_wiring(r)
    root.find("asset/material[@name='plate/ivory']").set("rgba", ".984 .746 .287 1")
    install(root, r, "plate/", PLATES)


def shelf(r, origin, wafer):
    """Portable moulded transport case, clean container and spare supplies."""
    # Both tables have the same shelf. The spinner is installed off-centre.
    cx = origin[0]-2.01
    z = .19512-origin[2]
    base = r.body("transport_case", (cx-.375, -.052, z), .074, mass=2.12)
    shell = "mould_blue" if wafer else "charcoal"
    base.box((0, 0, .103), (.407, .354, .206), shell, .016)
    base.box((0, 0, .201), (.422, .363, .012), shell, .004, collide=False)
    base.box((0, 0, .210), (.413, .352, .012), "navy_pp", .004, collide=False)
    for s in (-1, 1):
        for x in (-.16, -.091, .091, .16):
            base.box((x, s*.176, .104), (.009, .016, .187), shell, .004, collide=False)
        base.box((s*.134, -.181, .18), (.029, .013, .052), "steel", .002, collide=False)
        base.cyl((s*.134, -.191, .203), .005, .034, "chrome", .0005,
                 (0,pi/2,0), False)
    bend(base, [(-.069,-.174,.155), (-.069,-.199,.146), (-.062,-.217,.109),
                (-.043,-.218,.102), (.043,-.218,.102), (.062,-.217,.109),
                (.069,-.199,.146), (.069,-.174,.155)], .006, "plastic", collide=True)
    print_label(r, base, "barcode", (0,-.1772,.061), .091,.042)
    lid = r.body("case_cover", (0,.17,.211), parent=base.name, mass=.63,
                 joint=dict(type="hinge",axis=(-1,0,0),range=(0,1.65),damping=.21,frictionloss=.1))
    lid.box((0,-.17,.027), (.412,.351,.054), shell,.013)
    lid.box((0,-.17,.006), (.421,.364,.013), shell,.004,collide=False)
    for x in (-.134,.134):
        lid.box((x,-.361,-.011), (.031,.012,.061), "black",.003)
        lid.box((x,-.367,.002), (.020,.003,.013), "steel",.001,collide=False)
        lid.box((x,-.17,.053), (.015,.320,.013), shell,.005,collide=False)
    tote = r.body("sealed_tote", (cx+.349,.041,z), -.074, mass=1.58)
    tote.box((0,0,.137), (.339,.399,.274), "polymer", .022)
    tote.box((0,0,.275), (.357,.414,.026), "mould_blue", .008)
    tote.box((0,0,.294), (.313,.366,.013), "mould_blue", .005, collide=False)
    for s in (-1, 1):
        tote.box((0,s*.207,.251), (.091,.014,.064), "navy_pp", .008)
    tote.box((0,-.1997,.128), (.184,.0008,.074), "wall_label", .00035, collide=False)
    tote.text("CARRIERS" if wafer else "LINERS", (0,-.2002,.128), .017, "navy_pp",
              FRONT, font="bold")
    paper = r.body("refill_pack", (cx,-.113,z), .071, mass=.683)
    paper.box((0,0,.0925), (.212,.224,.185), "paper", .003)
    print_label(r, paper, "wipes", (0,-.1122,.093), .208,.181)
    print_label(r, paper, "wipes", (.1062,0,.093), .220,.181, (pi/2,0,pi/2))


@artwork.design
def loader_setup():
    """Static equipment configuration beside a plan of the two cassettes."""
    panel = handling_screen.screen("wafer")
    d = ImageDraw.Draw(panel)
    entries = (("Carriers", "2"), ("Stations", "2"), ("Slots", "25"),
               ("Cassette", "150 mm"), ("Insert", "100 mm"),
               ("Substrate", "Silicon"), ("Load mode", "Manual"))
    d.rectangle((0, 0, 600, 49), fill="#283448")
    d.text((24, 25), "Cassette transfer   /   Configuration", font=artwork.face(25),
           fill="#f3f3eb", anchor="lm")
    d.rectangle((970, 145, 1880, 198), fill="#536273")
    d.text((1012, 172), "System configuration", font=artwork.face(26), anchor="lm")
    for i, (name, value) in enumerate(entries):
        y = 264+92*i
        d.rectangle((1042, y-28, 1286, y+28), fill="#303946")
        d.text((1052, y), name, fill="#ced4d2", font=artwork.face(26), anchor="lm")
        d.text((1555, y), value, fill="#9ce6f2", font=artwork.face(29, "mono"), anchor="mm")
    return panel


def transfer(root):
    r = room("wafer")
    case = handling_wafer.enclosure(r)
    handling_wafer.pump(r, case)
    handling_wafer.moldings(r)
    handling_wafer.shipping_case(r)
    # The original loading port has an emergency stop and status row.
    # Retain its clearance. Covers and hardware follow the native carriers.
    del r.bodies["stop_button"]
    del r.bodies["stop_guard"]
    case.parts = [p for p in case.parts if p.pos[1] != -.195]
    case.text("DO NOT REMOVE WAFER CASSETTE UNTIL SYSTEM GOES IDLE",
              (-.192, -.195, .03031), .0057, "black")
    # Inset the right post against the port to clear the adjacent keyboard.
    for part in case.parts:
        x, y, z = part.pos
        if x > .48 and z < .53:
            part.pos = (x-.021, y, z)
    r.bodies["wafer_case"].pos = (-.635, .241, .00008)
    r.bodies["lot_scanner"].pos = (-.583, -.080, .00008)
    r.bodies["label_cartridge"].pos = (-.526, .053, .00008)
    panel = r.body("setup_monitor", (.036, .082, .832))
    panel.box((0, 0, 0), (.601, .043, .349), "plastic", .007)
    panel.box((0, -.021, .004), (.578, .005, .326), "anodized", .002, collide=False)
    decal(r, panel, "loader_setup",
          lambda u,v: (.574*u, -.02363, .003+.323*v), emission=.40)
    panel.text("DELL", (0, -.02162, -.166), .0052, "silver", FRONT, font="bold")
    panel.cyl((0,0,-.188), .009, .030, "rubber", .001, collide=False)
    case.cyl((.482,.133,.339), .012, .039, "steel", .001, FRONT, False, n=6)
    case.cyl((.482,.106,.339), .009, .020, "plastic", .001, FRONT, False)
    r.cable("control_link", [(.036,.082,.629), (.070,.081,.547),
                             (.190,.080,.486), (.328,.076,.446),
                             (.418,.072,.415), (.468,.062,.365), (.482,.095,.339)],
            .0052, "charcoal", start=panel.name, end=case.name, stiffness=1.74)
    shelf(r, TRANSFER, True)
    # The photographed carriers are injection-moulded blue polypropylene.
    pp = root.find("asset/material[@name='transfer/polypropylene']")
    pp.attrib.update(rgba=".269 .524 .796 1", roughness=".276", specular=".32")
    install(root, r, "transfer/", TRANSFER)


def pump(r):
    """A portable diaphragm pump connected behind the coater's service gland."""
    b = r.body("diaphragm", (-.086, .440, .00008), -.067, mass=5.35)
    for x in (-.089, .089):
        for y in (-.058, .058):
            b.cyl((x, y, .007), .012, .014, "rubber", .002, n=20)
    b.box((0, 0, .02), (.238, .153, .013), "anodized", .004)
    b.cyl((-.025, 0, .090), .066, .166, "silver", .006, (0, pi/2, 0))
    for i in range(13):
        stock.ring(b, (-.099+.009*i, 0, .090), .068, .064, .0016,
                   "steel", (0, pi/2, 0), segments=32)
    b.box((.071, 0, .091), (.078, .150, .13), "charcoal", .009)
    b.box((.071, 0, .164), (.091, .145, .016), "steel", .004)
    b.box((-.068, 0, .158), (.070, .078, .030), "nl_slate", .005)
    b.box((-.068, -.017, .175), (.022, .027, .0065), "stop_red", .001, collide=False)
    b.rod((-.091, .007, .176), (.034, .007, .176), .009, "plastic")
    print_label(r, b, "barcode", (.078, -.07514, .078), .052, .022)
    for y in (-.032, .032):
        b.cyl((.08, y, .176), .010, .009, "brass", .00072, n=6)
        b.cyl((.08, y, .188), .0074, .014, "mould_blue", .0012)
    for y in (-.058, .058):
        for x in (.034, .106):
            stock.bolt(b, (x, y, .172), .0032)
    outlet, holes = strip(r, "service_rail", (.237, .573, .107), 3)
    outlet.box((0, 0, -.068), (.29, .033, .077), "steel", .002)
    panel = r.body("service_glands")
    panel.box((.145, .256, .018), (.175, .012, .023), "steel", .002, collide=False)
    panel.cyl((.204, .272, .019), .008, .018, "brass", .001, FRONT, False, n=6)
    cord(r, "coater_power", panel, (.079, .262, .017), outlet, holes[1],
         [(.109, .345, .020), (.142, .418, .009), (.184, .460, .031),
          (.246, .479, .076)])
    cord(r, "pump_power", b, (-.066, .035, .157), outlet, holes[0],
         [(-.154, .558, .114), (-.067, .578, .064), (.033, .565, .033),
          (.082, .507, .061), (.132, .471, .094)])
    r.cable("vacuum_hose", [(.204, .281, .019), (.216, .362, .038),
                           (.191, .442, .128), (.138, .441, .232),
                           (.061, .405, .269), (.012, .400, .244),
                           b.point((.080, -.032, .196))],
            .004, "cable_blue", start=panel.name, end=b.name, stiffness=2.6)


def coater(root):
    r = room("spin")
    process_equipment.finishes(r)
    panel = r.body("hmi", (.022, -.116, .091), (SPIN_TILT, 0, 0), parent="@base")
    decal(r, panel, "spin_hmi", lambda u,v: (.0768*u, .0468*v, .00259), emission=.43)
    for word, x in (("OPEN", -.0144), ("SHUT", .0021)):
        panel.text(word, (x, -.0067, .00277), .0030, "paper", font="bold")
    panel.text("kPa", (.0038, -.0175, .00277), .0030, "paper", font="bold")
    b = r.body("nameplate", parent="@base")
    process_equipment.calibration(r, b, (.135, .139, .1381), .012, .78)
    stock.label(b, "SETCAS", (.143, -.10016, .064), .0069, "paper", "hand")
    # The installed lid pad, plunger, switches and tweezers remain in the
    # front plane. Refills and tip box occupy the left strip beside the pad.
    sharps(r, (-.449, .442, .00008), yaw=.057)
    process_equipment_tools.tips(r, (-.485, .111, .00008), -.147)
    process_equipment_tools.resist_bottle(r, "stock", (-.518, .267, .00008), -.302)
    process_equipment_tools.resist_bottle(r, "reserve", (-.419, .221, .00008), .418)
    process_equipment_tools.pipette(r, (-.493, -.083, .00008), 1.412)
    tissues(r, (.475, .438, .00008), .065)
    pump(r)
    shelf(r, SPIN, False)
    install(root, r, "spin/", SPIN)
