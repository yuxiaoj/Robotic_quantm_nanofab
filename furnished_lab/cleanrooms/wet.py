"""WAFAB hoods, drying bench and sliding chemical cabinet.

The deck layout follows IMG_2064–68 and IMG_2084–87. The task tray,
receivers, dipper handles and path of the two spray heads take priority
over the position of small supplies in the photographs.
"""
from math import pi

import numpy as np

from mobile_lab.wet.scene import DECK, RACK_X
from rooms import fabrication_props as stock, nanolab_sinks
from rooms.cleanroom_equipment import srd, wipe
from rooms.decals import decal
from rooms.fabrication_stock import tissues
from rooms.handling_lab import jar, sample_dish
from rooms.nanolab import strip
from rooms.nanolab_machines import auxiliary_plate
from rooms.props import FRONT, screw
from rooms.whole.litho_props import print_label
from .fittings import cord, install, room


def exhaust(b, x, y, bottom, radius, mat, seed):
    """A continuous spiral wire under a lightly creased sleeve and band clamps."""
    rng = np.random.default_rng(seed)
    cols = 48
    pitch = .021
    top = 2.986
    z = np.linspace(bottom, top, round(5*(top-bottom)/pitch))[:, None]
    a = np.arange(cols)*2*pi/cols
    seam = (.5 + .5*np.cos(z*2*pi/pitch - a))**3
    grain = rng.uniform(-.0005, .0005, size=seam.shape)
    folds = .00051*np.sin(14*a + .61*np.sin(90*z - 6*a))
    radii = radius + .002 + .0037*seam + (grain + folds)*(1 - .75*seam)
    coords = (x + radii*np.cos(a), y + radii*np.sin(a), np.broadcast_to(z, seam.shape))
    p = np.arange((len(z)-1)*cols).reshape(-1, cols)
    q = np.roll(p, -1, axis=1)
    b.mesh(np.stack(coords, axis=-1).reshape(-1, 3),
           np.stack((p, q, q+cols, p+cols), axis=-1).reshape(-1, 4), mat, smooth=True)
    for h in (bottom+.011, 2.59, 2.976):
        stock.ring(b, (x, y, h), radius+.009, radius+.004, .022, "chrome")
        b.box((x, y-radius-.010, h), (.033, .010, .017), "silver", .002, collide=False)
        b.cyl((x-.011, y-radius-.015, h), .0059, .028, "steel",
              .00085, (0, pi/2, 0), False, n=6)
    stock.ring(b, (x, y, 2.998), radius+.024, radius-.001, .024, "ivory")


def hood(r, metal):
    nanolab_sinks.canopy(r, metal)
    # Use the installed vertical services instead of the elbow ducts in the
    # standalone rooms. They differ only above the original collar.
    r.material("duct_jacket", "d2c6a6", .17, .38)
    ducts = r.body("duct_sleeves", parent="@base")
    for i, x in enumerate((-.772, .772)):
        del r.bodies[f"exhaust_{i+1}"]
        exhaust(ducts, x, .247, 1.854, .1029, "silver" if metal else "duct_jacket", 46+i)
    nanolab_sinks.fascia(r, metal)
    nanolab_sinks.trolleys(r)
    # Keep the shuttles under the skirt. The mobile chassis can approach
    # the original edge from any angle, including while carrying a sample.
    for b in r.bodies.values():
        if b.name.startswith(("jug_", "shuttle_")):
            x, y, z = b.pos
            b.pos = (x, y+.153, z)
    if metal:
        # The first room had a steel inset on the floor around a fixed arm.
        fascia = r.bodies["hood_labels"]
        fascia.parts = [p for p in fascia.parts if p.pos != (0, -.846, .00015)]
        for p in r.bodies["canopy_latches"].parts:
            x, y, z = p.pos
            if .84 < z < .85:
                p.pos = (x, y-.002, z+.003)
        for s in (-1, 1):
            srd(r, f"dryer{1 if s < 0 else 2}", s*2.897, -.093, s*.023, 2 if s < 0 else 1)
        for key in ("metal_clean", "short_soak"):
            b = r.body(key+"_trim", parent="@"+key)
            for x in (-.054, .054):
                stock.ring(b, (x, 0, .009), .0074, .005, .002, "brass")
                for j in range(5):
                    u = x*(.84-.056*j)
                    stock.ring(b, (u, 0, .043), .0082, .0079, .0012,
                               "rubber", (0, pi/2, 0), segments=24)


def supplies(r, metal):
    z = DECK+.00006
    if metal:
        nanolab_sinks.tote(r, "parts_bin", (-1.025, -.301, z), .235,
                           .201, .136, .09, "yellow", "")
        for i in range(3):
            stock.vial(r, f"vial_{i}", (-1.083+.055*i, -.314+.013*i, z+.0051), .23*i)
        sample_dish(r, "parts_pan", (-.803, -.299, z), .062)
        jar(r, "di_jar", (.082, .179, z), -.265, "DI")
        nanolab_sinks.squeeze_bottle(r, "rinse_bottle", (.629, .168, z), "yellow", "RINSE", .82)
        nanolab_sinks.squeeze_bottle(r, "wash_bottle", (1.116, .025, z), "nl_red", "IPA", -.61)
        wipe(r, "bench_wipe", (-.56, -.314, z), .07, .177, .121)
    else:
        b = auxiliary_plate(r, "stirrer", (.743, .039, z), .042)
        panel = r.bodies["stirrer_panel"]
        panel.parts = [p for p in panel.parts if p.kind != "readout"]
        sample_dish(r, "water_pan", (-.792, -.017, z+.105), .079)
        sample_dish(r, "warming_pan", (.742, .061, z+.098), .076)
        sample_dish(r, "parts_pan", (1.019, -.195, z), .123)
        nanolab_sinks.squeeze_bottle(r, "wash_bottle", (-1.105, -.201, z), "nl_red", "RINSE", .35)
        nanolab_sinks.squeeze_bottle(r, "solvent_bottle", (.539, .100, z), "green", "IPA", -.07)
        jar(r, "di_jar", (-.992, -.136, z), .183, "DI")
        for i in range(2):
            stock.vial(r, f"deck_vial_{i}", (-.611+.057*i, .110-.034*i, z), .367*i)
        wipe(r, "bench_wipe", (-.577, -.295, z), .09)
        outlet, ports = strip(r, "stirrer_outlet", (1.052, .304, 1.215), 2)
        cord(r, "stirrer_cord", b, (.014, .1135, .037), outlet, ports[1],
             [(.795, .238, .942), (.932, .239, .925), (1.088, .154, .945),
              (1.145, .129, 1.060), (1.123, .181, 1.179)])
    # The WAFAB plate is independent of the four-plate rack opposite.
    if metal:
        x, y, socket_x = .998, -.091, 1.052
        via = [(1.022, .106, .929), (1.102, .184, .945), (1.142, .167, 1.091),
               (1.123, .186, 1.192)]
    else:
        x, y, socket_x = -.792, .089, -1.037
        via = [(-.824, .211, .926), (-.952, .213, .923), (-1.093, .095, .968),
               (-1.105, .079, 1.088), (-1.067, .177, 1.190)]
    appliance = r.body("plate_inlet", (x, y, .952))
    outlet, ports = strip(r, "hood_outlet", (socket_x, .304, 1.215), 2)
    cord(r, "hood_plate_cord", appliance, (0, 0, 0), outlet, ports[int(metal)], via)


def drying_bench(r):
    """Raised pegboard, rolled tray edge, fasteners and sealed supply stock."""
    b = r.body("drying_rack", (RACK_X, 0, DECK))
    b.box((0, .326, .43), (1.222, .036, .548), "cr_shell", .007)
    b.box((0, .302, .45), (1.167, .014, .454), "nl_pp", .004, collide=False)
    b.box((0, .235, .181), (1.18, .15, .013), "nl_pp", .003)
    b.box((0, .161, .19), (1.18, .008, .013), "nl_pp", .002, collide=False)
    for x in (-.535, .535):
        for z in (.238, .659):
            screw(b, (x, .294, z), .006, -1)
        b.box((x, .318, .097), (.023, .057, .19), "silver", .003, collide=False)
    # Slotted pegs fit at two heights and slope toward the drain tray.
    for row in range(2):
        for col in range(8):
            x, h = .134*(col-3.5), .328 + .171*row
            b.cyl((x, .294, h), .018, .005, "navy_pp", .0012, FRONT, False)
            if (row, col) in ((0, 3), (0, 6), (1, 1)):
                b.cyl((x, .290, h), .007, .006, "black", .0008, FRONT, False)
                continue
            b.rod((x, .292, h), (x, .172, h+.069), .0073, "cowl_pp")
            b.sphere((x, .172, h+.069), .0073, "cowl_pp", collide=False)
    # A continuous lip avoids marker positions corresponding to any choice.
    for y, h in ((-.48, -.012), (-.206, .063)):
        b.box((0, y, h), (1.234, .003, .009), "chrome", .0013, collide=False)
    for i in range(2):
        x = RACK_X-.307+i*.599
        tray = nanolab_sinks.tote(r, f"storage_bin{i}", (x, -.057, .1951), -.046+i*.068,
                                 .514, .576, .31, "nl_pp", "")
        for j in (-1, 1):
            tray.box((j*.25, -.014, .294), (.014, .115, .019), "mould_blue", .003, collide=False)
        tray.box((0, -.292, .168), (.192, .004, .023), "mould_blue", .0016, collide=False)
        tray.box((0, -.296, .147), (.192, .005, .024), "ivory", .0017, collide=False)
    for i, (x, kind) in enumerate(((-.416, "nitrile"), (-.108, "medpride"))):
        pack = r.body("gloves_"+str(i), (RACK_X+x, .211, DECK+.0001), .027-.069*i, mass=.372)
        pack.box((0, 0, .044), (.228, .123, .088), "paper", .002)
        print_label(r, pack, kind, (0, -.06162, .044), .224, .085)
        print_label(r, pack, kind, (0, 0, .0881), .222, .117, rot=0)
    tissues(r, (RACK_X+.374, .208, DECK+.0001), -.052)


def cabinet(r):
    b = r.body("cabinet_trim", parent="@cabinet")
    exhaust(b, 0, .14, 2.042, .125, "silver", 65)
    print_label(r, b, "fisher", (0, -.422, 1.633), .223, .062)
    print_label(r, b, "fire_age", (-.296, -.40067, .69), .313, .089)
    print_label(r, b, "warning_fire", (.293, -.40067, .665), .212, .151)
    print_label(r, b, "sash_strip", (.563, -.4617, 1.327), .026, .768)
    print_label(r, b, "inspection", (-.393, -.4212, 1.624), .078, .088)
    for side in (-1, 1):
        for z in (.197, .733):
            b.cyl((.573*side, -.396, z), .009, .082, "silver", .0018, collide=False)
        for z in (1.579, 2.02):
            screw(b, (.529*side, -.422, z), .004, -1)
        x = .0638*side
        for z in (.63, .768):
            b.cyl((x, -.407, z), .013, .014, "steel", .001, FRONT, False)
        for i in range(7):
            b.box((side*.294, -.40065, .208+i*.014), (.384, .002, .004),
                  "anodized", .0009, collide=False)
            b.box((side*.294, -.4033, .212+i*.014), (.384, .0065, .004),
                  "white", .001, rot=(.38, 0, 0), collide=False)
    x = -.561
    b.box((x, -.468, 1.488), (.085, .031, .216), "charcoal", .004, collide=False)
    print_label(r, b, "airflow", (x, -.4837, 1.488), .079, .199)
    b.cyl((x-.022, -.484, 1.501), .0018, .001, "ledgreen", rot=FRONT, collide=False)
    b.text("98", (x, -.4841, 1.54), .014, "cr_digits", FRONT, font="mono")
    for i in range(2):
        y = -.487
        z = 1.277-.108*i
        color = "mould_blue" if i else "cr_green"
        b.cyl((x, -.467, z), .022, .019, "steel", .001, FRONT, False)
        b.cyl((x, y, z), .021, .031, color, .0028, FRONT, False, n=8)
        b.text(("AIR", "VAC")[i], (x, y-.01572, z), .0068, "white", FRONT, font="bold")
    sash = r.body("sash_trim", parent="@sash")
    for x in (-.238, .238):
        screw(sash, (x, -.0989, .061), .0032, -1)
    for x in (-.505, .505):
        print_label(r, sash, "pinch", (x, -.0122, .015), .026, .023)
    print_label(r, sash, "service", (-.436, -.00372, .085), .057, .094)
    print_label(r, sash, "sash_mark", (.521, -.00372, .081), .035, .056)
    decal(r, b, "face_protection", lambda u,v: (.286+.121*u, .28627, 1.40+.091*v))


def build(root, wafer):
    r = room("sink_2" if wafer else "sink_1")
    r.floor = 0.
    hood(r, not wafer)
    supplies(r, not wafer)
    drying_bench(r)
    cabinet(r)
    install(root, r, "wet/")
