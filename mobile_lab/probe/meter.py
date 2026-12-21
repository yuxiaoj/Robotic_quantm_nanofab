"""Two-terminal DC source meter with individually wired BNC contacts."""
from math import acos, atan2, cos, degrees, hypot, pi
from xml.etree.ElementTree import SubElement

import numpy as np

from furnished_lab.cleanrooms.meters import BARS, Meter as Field, _indices
from furnished_lab.workstations import add_body
from mobile_lab.native import numbers
from mobile_lab.process_demo import shot
from rooms.scene import Room

from . import bnc
from .station import BAR_WIDTH, PAD_OFFSET, PAD_WIDTH


LENGTH = 2 * PAD_OFFSET - PAD_WIDTH
THICKNESS = 100e-9
AREA = BAR_WIDTH * THICKNESS
RHO = 1.09e-6                   # Assumed NiCr film at 20 °C, in ohm metres.
STRIP = RHO * LENGTH / AREA
CURRENT = .0001                 # Constant current source, with voltage compliance.
COMPLIANCE = .100
MIN_FORCE = .0001
FIELDS = [Field("smu/display", (0, y, 0), .021, 6, 0., 3)
          for y in (.025, -.002, -.029)]
STATES = ("open", "short", "turn", "valid")
PANEL_ORIGIN = (.507, .085, 1.013)


def panel(root, room):
    case = room.body("smu/case", (.507, .175, .982))
    case.box((0, 0, 0), (.230, .134, .145), "charcoal", .006)
    for x in (-.085, .085):
        case.box((x, 0, -.077), (.030, .118, .010), "rubber", .002)
    for i in range(14):
        case.box((0, .048-i*.005, .0725), (.175, .0014, .00025), "black",
                 .00005, collide=False)
    add_body(root, case, room.materials)
    face = room.body("smu/display", PANEL_ORIGIN, (pi*.37, 0, 0))
    face.box((0, 0, -.0326), (.220, .142, .065), "anodized", .004)
    face.box((0, -.0015, -.00012), (.202, .088, .00022), "black", collide=False)
    face.text("DC SOURCE  |  2 WIRE", (-.097, .056, .00003), .009,
              "label", align="LEFT", font="bold")
    face.text("100 μA   ·   100 mV", (.097, .056, .00003), .008,
              "label", align="RIGHT")
    for field, name, unit in zip(FIELDS, ("V", "I", "R"), ("mV", "µA", "Ω")):
        y = field.pos[1]
        face.text(name, (-.079, y, .00003), .015, "white", font="bold")
        face.text(unit, (.077, y, .00003), .014, "white")
    for bit, state in enumerate(STATES):
        face.text(state.upper(), (-.079 + .05*bit, -.056, .00003),
                  .0075, "white", align="LEFT", font="bold")
        face.cyl((-.087 + .05*bit, -.056, 0), .0026, .0002, "black", collide=False)
    node = add_body(root, face, room.materials)
    for ink, color in (("ice", ".48 .94 1"), ("amber", "1 .46 .04"),
                       ("green", ".16 .94 .43")):
        SubElement(root.find("asset"), "material", name="smu/"+ink,
                   rgba=color+" 1", emission=".88")

    def led(digit, bit, ink, pos, **attrs):
        SubElement(node, "geom", name=f"indicator/{digit}/{bit}", material="smu/"+ink,
                   pos=numbers(pos), mass="0", contype="0", conaffinity="0",
                   group="2", **attrs)

    for k, field in enumerate(FIELDS):
        h = field.height
        for j in range(field.count):
            for bit, (u, v, w, length) in enumerate(BARS):
                if bit == 7 and j != 2:
                    continue
                pos = (h*(.675*(j-2.5)+u), field.pos[1]+h*v, .00006)
                led(k*6+j, bit, "ice", pos, type="box", size=numbers((h*w/2, h*length/2, .00003)))
    for bit in range(4):
        led(18, bit, "green" if bit == 3 else "amber",
            (-.087 + .05*bit, -.056, .00012), type="cylinder", size=".0022 .00008")


def build(root, seed):
    room = Room("sample")
    bnc.install(root, room)
    for port, sign, pair in (("HI", -1, (1,2)), ("LO", 1, (3,4))):
        b = room.body("smu/" + port + "_pod")
        x = .237*sign
        b.box((x, .031, .9775), (.163, .058, .155), "charcoal", .003)
        b.box((x, .031, 1.0565), (.162, .057, .003), "aluminum", .0007)
        b.text(port+"    ·    DC OUTPUT", (x, .0018, 1.024), .011,
               "white", rot=(pi/2, 0, 0), font="bold")
        for i in pair:
            px, py, _ = bnc.parked(i)
            bnc.cradle(b, px, py, bnc.PARK_Z)
            b.text(str(i), (px, .0115, 1.05805), .0075, "black", font="bold")
        jx, jy, jz = bnc.jack_at(port)
        collar = room.material("positive", "B62720") if port == "HI" else "black"
        b.cyl((jx, jy, 1.0598), .009, .0036, collar, .0005)
        b.text(port, (jx, .0115, 1.05805), .0075, collar, font="bold")
        for dx in (-.013, .013):
            b.box((jx+dx, jy, 1.05803), (.006, .0008, .00008), "black", collide=False)
        add_body(root, b, room.materials)
        bnc.jack(root, room, "smu/"+port, None, (jx, jy, jz))
    # Shielded front-panel extensions are fixed to the bench below the
    # stage controls. The four flexible patch leads remain independent.
    bus = room.body("smu/harness")
    bus.box((0, .048, .9035), (.319, .016, .007), "anodized", .001)
    bus.box((.372, .046, .9035), (.122, .016, .007), "anodized", .001)
    bus.box((.427, .088, .9045), (.016, .096, .009), "anodized", .001)
    add_body(root, bus, room.materials)
    panel(root, room)


def connection(nut, plug, mouth, compression):
    """Electrical pin engagement precedes the mechanical detent."""
    x, y, z = nut.xpos - mouth
    angle = -degrees(atan2(nut.xmat[3], nut.xmat[0])) % 180.
    pin_depth = mouth[2] - plug.xpos[2]
    radial = hypot(x, y)
    aligned = radial < .0003 and nut.xmat[8] > cos(pi/60)
    connected = bool(aligned and .005 <= pin_depth <= bnc.SEAT+.00025)
    locked = bool(connected and abs(z+bnc.LOCK) < .00025 and
                  abs(angle-90) < 8 and compression > .0003)
    return dict(connected=connected, locked=locked, angle_deg=angle, depth_m=-float(z),
                offset_m=radial, tilt_deg=degrees(acos(max(-1., min(1., nut.xmat[8])))),
                spring_m=float(compression))


def path_ohms(i):
    """Estimated total series path including two 1.5 mΩ BNC centre contacts."""
    return (.15 if i%2 else .195) + .003


def contact_ohms(force):
    # Elastic constriction at a fixed tip radius. Assume 0.1 ohm at 3 mN.
    return .1*(.003/force)**(1/3)


def circuit(pins, latches, contacts, touched=False):
    hi, lo = pins.get("HI"), pins.get("LO")
    reading = dict(success=False, status="open", hi=latches.get("HI"), lo=latches.get("LO"),
                   voltage_v=COMPLIANCE, current_a=0., resistance_ohm=None,
                   leads_ohm=None, contacts_ohm=None, strip_ohm=None,
                   apparent_resistivity_ohm_m=None, resistivity_ohm_m=None)
    if not hi or not lo or hi == lo:
        return reading
    left, right = contacts.get(hi), contacts.get(lo)
    if touched:
        short = True
        tips = 0.
    else:
        if not left or not right or left[0] not in (1, 2) or right[0] not in (1, 2):
            return reading
        if left[1] < MIN_FORCE or right[1] < MIN_FORCE:
            return reading
        short = left[0] == right[0]
        tips = contact_ohms(left[1]) + contact_ohms(right[1])
    leads = path_ohms(hi) + path_ohms(lo)
    load = leads + tips + (0. if short else STRIP)
    current = min(CURRENT, COMPLIANCE/load)
    voltage = current*load
    measured = voltage/current
    valid = not short and hi == reading["hi"] and lo == reading["lo"]
    reading.update(status="short" if short else "valid" if valid else "turn",
                   success=valid, voltage_v=voltage, current_a=current,
                   resistance_ohm=measured, leads_ohm=leads, contacts_ohm=tips)
    if valid:
        strip = measured - leads - tips
        reading.update(strip_ohm=strip, apparent_resistivity_ohm_m=measured*AREA/LENGTH,
                       resistivity_ohm_m=strip*AREA/LENGTH)
    return reading


class Meter:
    def __init__(self, m, d, seed):
        self.m, self.d = m, d
        self.nuts = {i:d.body(f"probe/{i}/bayonet") for i in bnc.LEADS}
        self.plugs = {i:d.body(f"probe/{i}/plug") for i in bnc.LEADS}
        self.ends = {i:[m.equality(f"scene/probe/{i}/lead/"+end).id for end in ("start","end")]
                     for i in bnc.LEADS}
        self.points = [m.geom(f"probe/{i}/point").id for i in bnc.LEADS]
        ids, digits, bits = _indices(m)
        select = digits < 19
        self.indicators = ids[select], digits[select], bits[select]
        self.drive = None
        self.message = ""
        self.update(0., {})

    @property
    def busy(self):
        return self.drive is not None

    def update(self, dt, contacts):
        self.pins = {}
        latches = {}
        for port in bnc.PORT_X:
            mouth = self.d.body("smu/"+port).xpos
            for i, nut in self.nuts.items():
                if abs(nut.xpos[0]-mouth[0]) > .0003 or not self.d.eq_active[self.ends[i]].all():
                    continue
                joint = self.d.joint(f"probe/{i}/push").qpos[0]
                state = connection(nut, self.plugs[i], mouth, joint)
                if state["connected"]:
                    self.pins[port] = i
                if state["locked"]:
                    latches[port] = i
        touched = False
        if len(self.pins) == 2:
            a, b = (self.points[i-1] for i in self.pins.values())
            centers = self.d.geom_xpos
            touched = np.linalg.norm(centers[a]-centers[b]) <= self.m.geom_size[a,0]+self.m.geom_size[b,0]
        self.reading = circuit(self.pins, latches, contacts, touched)
        if self.drive and self.drive.advance(dt):
            port = self.drive.target
            lead = self.drive.lead
            self.message = ""
            if port and latches.get(port) != lead:
                self.message = f"Lead {lead} failed to latch on {port}."
            if not port and np.linalg.norm(self.nuts[lead].xpos-bnc.parked(lead)) > .001:
                self.message = f"Lead {lead} missed its cradle."
            self.drive = None

    def score(self):
        return self.reading.copy()

    def display(self):
        row = self.reading
        return dict(status=row["status"], voltage_mV=round(1000*row["voltage_v"], 3),
                    current_uA=round(1e6*row["current_a"], 3),
                    resistivity_ohm_m=row["resistivity_ohm_m"],
                    resistance_ohm=None if row["resistance_ohm"] is None else round(row["resistance_ohm"], 3))

    def frame(self):
        return self.score()

    def panels(self):
        row = self.display()
        masks = []
        for field, key in zip(FIELDS, ("voltage_mV", "current_uA", "resistance_ohm")):
            masks.extend(field.masks(row[key]) if row[key] is not None else [64]*6)
        masks.append(1 << STATES.index(row["status"]))
        ids, digits, bits = self.indicators
        self.m.geom_rgba[ids, 3] = (np.asarray(masks)[digits] & bits) != 0
        return masks

    def connect(self, i, port=None):
        from .mating import Move
        self.drive = Move(self, i, port or ("HI" if i <= 2 else "LO"))
        self.message = f"Connecting lead {i} to {self.drive.target}…"

    def disconnect(self, i):
        from .mating import Move
        self.drive = Move(self, i, None)
        self.message = f"Returning lead {i} to its cradle…"


def shots(m, d):
    return {
        "hi": shot("HI bayonet and leads 1–2",(-.340,-.221,1.302),(-.228,.029,1.081),57),
        "lo": shot("LO bayonet and leads 3–4",(.177,-.222,1.302),(.233,.029,1.084),58),
        "reading": shot("Two-terminal source meter",(.48,-.271,1.190),PANEL_ORIGIN,54),
    }


def reference(smu, advance):
    views = shots(smu.m, smu.d)
    yield views["hi"]
    for i, port in ((1, "HI"), (3, "LO")):
        smu.connect(i, port)
        while smu.drive:
            advance(.01)
        advance(.12)
        if smu.reading[port.lower()] != i:
            raise ValueError(f"Lead {i} did not lock on {port}.")
        yield dict(views[port.lower()], title=f"Lead {i} locked on {port}")
