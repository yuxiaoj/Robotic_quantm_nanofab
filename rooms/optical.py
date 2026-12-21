"""Occupied optical labs based on photos 293–308.

The two attoDRY installations share the room seen in photos 293–300.
Keep the measured mechanisms and ray paths in spectroscopy coordinates.
Room coordinates are metres, optical description coordinates millimetres.
"""
import gzip
import json
from pathlib import Path

import numpy as np

SOURCE = Path(__file__).resolve().parents[1] / "007_spectroscopy" / "src"


def original_spec(name):
    with gzip.open(SOURCE / "data" / (name + ".json.gz"), "rt") as source:
        spec = json.load(source)
    if name in ("atto-free", "atto-fiber"):
        from .atto_cooling import open_shield
        open_shield(spec)
    elif name == "montana":
        from .optical_equipment import free_drawer
        free_drawer(spec)
    return spec


def is_jumper(body, shape):
    """Exposed hoses and patch leads in the native model (dimensions in mm)."""
    if shape[0] != "cable":
        return False
    if body["comp"] in ("x3", "tisa", "ms", "green"):
        return True
    if body["id"].endswith((".direct_detector",".aux_detector",".distribution")):
        return True
    return body["id"] in ("cryo.cover", "cryo.root") and shape[2] in (2.25, 2.5, 2.6, 5.4)


def _replaced(body, shape, setup):
    """Native graphics replaced with independently moving room objects."""
    if body["id"] == "cryo.readout" or is_jumper(body, shape):
        return True
    if body["id"] == "services.root" and setup == "montana":
        return True  # old routing clips on the two removed APD fibre paths
    if setup != "montana" and body["id"] == "flir.post" and shape[:4]==["box",11.,14.,8.]:
        return True  # replaced by a detachable USB plug
    if body["id"].endswith(".controller") and shape[:2]==["label","ON"]:
        return True  # replaced by the measured source status
    if body["comp"]=="ms" and shape[0]=="label":
        return True
    if body["id"]=="ms.root" and shape==["cyl",6.,11.,6.,6]:
        return True  # hose fittings are part of the new copper block
    if body["id"]=="ms.root" and shape[0]=="box" and shape[3]<.2:
        return True  # printed stock below the raised access lid
    if body["comp"] == "cryo":
        if shape[0] == "cable":
            if body["id"] == "cryo.cover" and shape[2] in (2.3, 3.2):
                return True  # attoDRY remote and both of its detachable leads
            return shape[2] >= 10
        if shape[0] == "cyl":
            return shape[1] in (11.65, 14.65) and shape[2] == 1.5
    return shape[0] == "cable" and body["comp"] in ("services", "meter", "flir")


def instrument_spec(name):
    """Common instrument appearance for the room MJCF and Cycles assemblies."""
    spec = original_spec(name)
    spec["blockers"] = [b for b in spec["blockers"] if b.get("body") != "cryo.readout"]
    for body in spec["bodies"]:
        body["draw"] = [part for part in body["draw"]
                        if not _replaced(body, spec["shapes"][part[0]], name)]
        if body["comp"] == "hood":
            for part in body["draw"]:
                if part[3] == "rubber":
                    part[3] = "#151315" if name == "montana" else "#292428"
        if body["id"]=="ms.controller":
            for part in body["draw"]:
                shape=spec["shapes"][part[0]]
                if shape[0]=="box" and shape[1]>=136.:
                    part[3]="aluminum"
        if body["id"]=="x3.root":
            for idx,pos,_,_ in body["draw"]:
                if spec["shapes"][idx][:2]==["label","Spectra-Physics"]:
                    pos[0]=-158.  # printed along the inner edge, photo 294
    for shape in spec["shapes"]:
        if shape[:3] == ["label", "THORLABS", 232] and name.startswith("atto"):
            # The blue TMC mark is at the short end of the real table.
            shape[1:] = ["TMC", 127, 34, "#2873a9", None]
        if shape[:2] == ["label", "SPECTROMETER"]:
            shape[1] = "SpectraPro  HR"
    return spec


def prepare_contacts(root, name):
    """Seat pressure hoses on the units that carry their bulkhead unions.

    The native model stores the collision cylinders in a common frame.
    Move each to the corresponding socket body so only the mated end
    link is exempt from contact with the collar. The rigid frames share
    an orientation and differ only by the target unit's translation.
    """
    if name == "montana":
        from .optical_equipment import drawer_contacts
        drawer_contacts(root)
        source = "cryo.root"
        collars = {"cryo.distribution": (27, 29)}
    else:
        from .atto_cooling import open_colliders
        open_colliders(root)
        source = "cryo.cover"
        collars = {"cryo.shell_DRY": (0, 2), "cryo.shell_SU": (1, 3)}
    frame = root.find(f".//body[@name='{source}']")
    if frame is None:
        return
    for unit, indices in collars.items():
        body = root.find(f".//body[@name='{unit}']")
        offset = np.fromstring(body.get("pos"), sep=" ")
        for i in indices:
            geom = frame.find(f"geom[@name='{source}.{i}']")
            pos = np.fromstring(geom.get("pos"), sep=" ")-offset
            geom.set("pos", " ".join(map(str, pos)))
            frame.remove(geom)
            body.append(geom)


def _materials(r):
    r.material("brown_tile", "#cebba0", rough=.37, style="vinyl")
    r.material("dark_tile", "#565557", rough=.45, style="vinyl")
    r.material("worn_tape", "#5274ac", rough=.49, style="paper")
    r.material("old_gum", "#675c50", rough=.59, style="rubber")
    r.material("marker_ink", "#363549", rough=.41, style="paper")
    r.material("boundary", "#e9c539", rough=.35, style="rubber")
    r.material("stock", "#e3dcce", rough=.47, style="paper")
    r.material("thermal", "#c4bda7", rough=.56, style="paper")
    r.material("warning", "#daae34", rough=.53, style="paper")
    r.assign["#f1bb32"] = "warning"
    r.material("security", "#d96761", rough=.48, style="paper")
    r.material("gum", "#928977", rough=.62, style="rubber")
    r.material("carbon", "#262325", rough=.41, style="paper")
    r.material("maroon", "#992135", metal=.21, rough=.23, style="plastic")
    r.material("pump_paint", "#a92b35", metal=.08, rough=.438, style="paint")
    r.material("bezel_silver", "#b7b9c1", metal=.35, rough=.325, style="flat")
    r.material("meter_lcd", "#b8cad4", rough=.19, style="flat", emission=.31)
    r.material("meter_face", "#18191a", rough=.34, style="plastic")
    r.material("meter_key", "#c0beb8", rough=.52, style="rubber")
    r.material("bezel_lens", "#fcfdfa", rough=.081, style="glass", transmission=.991)
    r.material("digit", "#ff1825", rough=.13, emission=3.1, style="flat")
    r.material("digit_off", "#511319", rough=.37, style="flat")
    r.material("red_window", "#ffe0e2", rough=.075, style="glass", transmission=.992)
    r.material("violet", "#4d5089", rough=.43)
    r.material("shroud", "#151315", rough=.116, style="flat")
    r.assign["#151315"] = "shroud"
    r.assign["#292428"] = r.material("abs_screen", "#1f1b1e", rough=.228, style="flat")
    r.material("flock", "#272529", rough=.85, style="cloth")
    r.material("curtain", "#28427b", rough=.52, style="cloth")
    r.material("navy", "#163459", rough=.47, style="paper")
    r.material("lcdbg", "#8fbb52", rough=.15, emission=.85)
    r.material("icy", "#68cced", rough=.18, emission=1.5)
    r.material("backlight", "#c2d2e6", rough=.18, style="flat", emission=1.3)
    r.material("ink", "#17212d", rough=.23, style="flat", emission=.72)
    r.material("slate", "#2b394c", rough=.23, style="flat", emission=.76)
    r.material("ld_enable", "#44ed39", rough=.076, emission=22.)
    r.material("ld_ready", "#fe3920", rough=.076, emission=17.5)
    r.material("laser_red", "#a9272b", metal=.18, rough=.29, style="paint")
    r.material("oxide", "#3d4247", metal=.4, rough=.35, style="powder")
    r.material("rail", "#27292d", metal=.59, rough=.32, style="flat")
    r.material("rail_bare", "#bbb8ac", metal=.83, rough=.32, style="flat")
    r.assign["#414653"] = r.material("cooler", "#4a4c54", metal=.29, rough=.285, style="flat")
    r.assign["#a8abb0"] = r.material("cabinet", "#9fa1ad", metal=.29, rough=.325, style="flat")
    r.material("gasket", "#212222", rough=.83, style="rubber")
    r.material("coolant", "#64b9a8", rough=.128, style="flat",transmission=.511)
    r.material("panel", "#bdb8aa", metal=.34, rough=.37, style="powder")
    r.material("optic", "#625891", metal=.66, rough=.095)
    r.material("orange", "#e97a3d", rough=.40)
    r.material("screwhandle", "#d7b021", rough=.11, style="glass", transmission=.63)


def _world(points, pose):
    """Rotate with the native wxyz quaternion, preserving point array shape."""
    w, *v = pose["q"]
    cross = 2 * np.cross(v, points)
    return (np.asarray(points) + w * cross + np.cross(v, cross) + pose["p"]) * .001


def _cabinet_bellows(start, end, rest_z, inner):
    """Form a semicircle at the sample unit and a rising elbow at the supply."""
    x, y, z = start
    supply_x, supply_y, supply_z = end
    run = supply_x - (.136 if inner else .183)  # X of the straight floor run
    turn = np.linspace(0, np.pi, 21)
    drop = (1 - np.cos(turn)) / 2
    front = np.column_stack((x + (run-x)*drop,
                             y - .028 - (x-run)*.5*np.sin(turn),
                             z + (rest_z-z)*drop))

    # Roll up from the floor over the last 32–34 cm of the straight and
    # curved sections. Finish with a short axial run into the ferrule.
    radius = supply_x - .022 - run
    climb = .32 if inner else .34
    quarter = radius*np.pi/2
    lead = np.linspace(quarter-climb, 0, 9, endpoint=False)
    turn = np.linspace(-np.pi/2, 0, 12)
    remaining = np.r_[quarter-lead, -turn*radius]
    rise = (1 + np.cos(np.pi*remaining/climb)) / 2
    rear = np.column_stack((np.r_[np.full_like(lead, run), supply_x - .022 + radius*np.sin(turn)],
                            supply_y - radius + np.r_[lead, radius*np.cos(turn)],
                            rest_z + (supply_z-rest_z)*rise))
    return np.vstack((start, front, rear, end))


def _pressure_lines(r, spec):
    """Form the pressure hoses between the original bulkhead fittings."""
    count = 0
    for body in spec["bodies"]:
        if body["comp"] != "cryo":
            continue
        for index, _, _, material in body["draw"]:
            shape = spec["shapes"][index]
            if shape[0] != "cable" or shape[2] < 10:
                continue
            guide = np.array(shape[1])
            pose = spec["start"]["poses"][body["id"]]
            radius = .001 * shape[2]
            if material == "rubber":
                # Start the semicircular bends above the two vertical cuffs.
                start, end = "@cryo.top", "@cryo.shell_SU"
                guide[1,:2] = guide[0,:2]
                guide[-2,:2] = guide[-1,:2]
                guide[1:-1,2] += 24.
                points = _world(guide, pose)
                step = pitch = .048
            elif r.name == "montana":
                start, end = "@cryo.root", "@cryo.distribution"
                # Ease the lines down to the table and back up to the
                # distribution manifold. Both couplings lie along local X.
                x = guide[:,0]
                guide[-2,1] = guide[-1,1]
                left = np.clip((x-x[0]-22.)/282., 0., 1.)
                right = np.clip((x[-1]-x-20.)/143., 0., 1.)
                height = guide[:,2].min()
                guide[:,2] = (height + (guide[0,2]-height)*.5*(1 + np.cos(np.pi*left))
                              + (guide[-1,2]-height)*.5*(1 + np.cos(np.pi*right)))
                points = _world(guide, pose)
                step, pitch = .035, .032
            else:
                # The drawing uses a common frame. Seat each end on the
                # cabinet that carries the corresponding bellows union.
                start, end = "@cryo.shell_DRY", "@cryo.shell_SU"
                tips = _world(guide[[0,-1]], pose)
                points = _cabinet_bellows(*tips, r.floor + radius + .003, inner=(count == 2))
                step, pitch = .052, .036
            r.cable("compressor_line_" + str(count), points, radius=radius,
                    mat="silver" if material == "aluminum" else "rubber",
                    start=start, end=end, step=step, stiffness=2.,
                    boot_step=pitch, lock_start=True, lock_end=True,
                    ribbed=.008 if material == "aluminum" else False)
            count += 1


def _cameras(r):
    def close(view, name, eye, target, lens, stop):
        obj = r.bodies[name]
        r.camera(view,obj.point(eye),obj.point(target),lens,fstop=stop)

    x0,x1,y0,_ = r.bounds
    door_x = .5*(x0+x1)
    r.camera("entrance", (door_x+2.83,y0+1.24,.442), (door_x+.46,y0+.94,.307),
             15.5, fstop=10, aspect=1.25)
    # Keep both the stills and the tour's dolly on the bench side of the curtains.
    if r.name == "montana":
        r.camera("overview", (1.68,-.685,.625), (1.46,.56,.315), 13.7)
        r.camera("front", (1.84,-.778,.566), (1.783,.548,.334), 15.45, fstop=9)
        r.camera("dark", (1.91,-.706,.832), (1.424,.48,.327), 17.58)
        r.camera("detail", (1.381, -.119, .557), (.966, .649, .242), 30)
        r.camera("room", (4.29,-.404,1.072), (1.654,1.342,.102), 24.1)
        r.camera("rack", (1.180,-.469,1.112), (1.543,.398,.942), 32, fstop=5.6)
        r.camera("patch_panel",(1.079,-.026,1.011),(.983,.286,.863),48,fstop=11.)
        r.camera("relay", (1.8, -.26, .64), (2.14, .64, .13), 23)
        r.camera("windows", (.681,.216,.353), (1.062,.586,.13), 42, fstop=8)
        r.camera("usb", (.811,.055,.325), (.942,.608,.287), 43, fstop=5.6)
        r.camera("collection", (2.91, 1.005, .445), (2.19, .916, .111), 38, fstop=4.5)
        r.camera("acquisition", (2.005,2.668,.55), (2.528,3.658,.142), 49, fstop=8)
        # Look along the short edge to see the entire water circuit.
        r.camera("coolant", (-.933,-1.166,-.032), (.243,.099,-.347), 32.8, fstop=8)
        r.camera("coolant_ports", (-.368,.375,.219), (-.045,.629,.101), 45, fstop=14)
        r.camera("lens_tube", (1.086,.010,.100), (1.135,.189,.028), 58, fstop=19., focus=.182)
        r.camera("camera_links", (2.971,.155,.549), (2.646,.639,.454), 14, fstop=9)
    else:
        r.camera("overview", (3.861,-.792,.799), (3.113,.766,.172), 13.5)
        r.camera("cabinet", (4.54,-1.634,.568), (4.016,.652,-.190), 29.67, fstop=8)
        r.camera("services", (3.516,-.49,-.061), (3.718,.367,-.752), 36., fstop=8)
        if r.profile:
            # Look between the shoulders at the board and controller.
            r.camera("detail", (4.020, -.23, .619), (4.011, .550, .407), 22, fstop=9)
        else:
            r.camera("detail", (3.53, -.74, .86), (4.02, .49, .371), 32)
        r.camera("room", (5.314,-.582,1.144), (2.736,1.361,.132), 23)
        r.camera("rack", (1.093,-.315,.959), (.658,.328,.879), 36, fstop=5.6)
        r.camera("lasers", (1.05, -.40, .51), (2.20, .68, .30), 24)
        r.camera("solstis", (1.218,-.077,.554), (1.519,.234,.131), 48, fstop=10)
        r.camera("coolant", (.975,-.945,-.018), (1.922,-.104,-.368), 25.22, fstop=8)
        r.camera("coolant_ports", (1.416,-.154,.295), (1.555,.152,.104), 58, focus=.363, fstop=20)
        r.camera("lens_tube", (1.802,.135,.099), (1.744,.316,.025), 49., fstop=22., focus=.193)
        r.camera("camera_links", (2.390,.911,.420), (2.134,1.451,.411), 18.6, fstop=10)
        r.camera("chopper", (3.82,-.57,.83), (2.783,.241,.362), 27.3, fstop=8)
        r.camera("insight", (1.138,-.339,.536), (.643,.282,.134), 39, fstop=8)
        if r.name == "atto-fiber":
            # Keep both FC boots and their descending arcs in frame even
            # at the end of the dolly in the filter-wheel sequence.
            r.camera("board", (3.51, -.215, .814), (4.10, .335, .484), 37, fstop=7.1)
            r.camera("fiber_ports", (3.916, -.388, .704), (4.195, .174, .454), 57, fstop=13)
        else:
            r.camera("board", (3.47, -.13, .82), (4.06, .42, .49), 40, fstop=5.6)
        close("controller","sample_remote",(.114,-.30,.230),(0,0,.023),62,15)
        close("tec","temperature_driver",(-.198,-.388,.178),(0,-.054,.064),42,9)
        close("vacuum","vacuum_gauge",(.475,-.815,.330),(.042,0,.222),28,5.6)
        r.camera("acquisition", (4.177,2.016,.504), (3.638,3.077,.117), 53, fstop=8)
    close("meter","diode_meter",(.094,-.222,.311),(.005,-.006,.039),46,11)


def build(r):
    from .optical_equipment import install_racks, install_workstations
    from .optical_bench import install_hardware
    from .optical_lasers import sources
    from .optical_cables import install_signals
    from .optical_auxiliary import add as install_auxiliary

    montana = r.name == "montana"
    r.bounds = (-1.47, 4.56, -1.97, 4.00) if montana else (-1.18, 5.6, -2.04, 3.46)
    r.floor_mat = "dark_tile" if montana else "brown_tile"
    _materials(r)
    spec = original_spec(r.name)
    # In both layouts the slab extends from (0, 0) to twice its centre.
    r.table_extent = .002 * np.asarray(spec["start"]["poses"]["table.root"]["p"][:2])
    _pressure_lines(r, spec)
    install_racks(r)
    install_workstations(r)
    install_hardware(r, spec)
    sources(r)
    install_auxiliary(r)
    install_signals(r, spec)
    if montana:
        from .optical_network import install
        from .optical_equipment import drawer_stand
        install(r)
        drawer_stand(r, spec)
    # A plug released from the rack can fall over a metre. Dissipate
    # bending waves in the jacket on impact, leaving static sag and the
    # motion of the free end to gravity. Harnesses have higher losses.
    for cable in r.cables.values():
        cable.bend_loss_s = max(cable.bend_loss_s, .022)
    _cameras(r)


def sync(room, state):
    """Follow the live harnesses, controls and detector readouts."""
    from .optical_blender import dress_looms, position_tags
    from .optical_display import sync as readout
    dress_looms(room)
    position_tags(room)
    readout(room,state)


def customize(room, state, originals, materials):
    """Additional finishes on the native optical library and its surrounds."""
    from .optical_blender import cable_tags, wear
    from .optical_display import acquisition
    acquisition(room)
    cable_tags(room)
    wear(materials)
