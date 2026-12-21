"""Seven-segment panels and lamps driven by the mobile process monitor."""
from dataclasses import dataclass
from functools import lru_cache
from math import atan2, degrees, pi
from weakref import WeakKeyDictionary
import xml.etree.ElementTree as ET

import numpy as np

from mobile_lab.native import numbers
from mobile_lab.stations import SPIN, point


# Clockwise from the top, then the centre bar and the decimal point.
FONT = dict(zip("0123456789- ", (63, 6, 91, 79, 102, 109, 125, 7, 127, 111, 64, 0)))
BARS = [(0, .46, .34, .064), (.22, .23, .063, .37), (.22, -.23, .063, .37),
        (0, -.46, .34, .064), (-.22, -.23, .063, .37), (-.22, .23, .063, .37),
        (0, 0, .34, .064), (.337, -.455, .067, .067)]
COLORS = dict(ice=".67 .89 1", red="1 .074 .027", green=".09 .93 .45")
SPIN_TILT = atan2(.066, .020)
_slots = WeakKeyDictionary()

# Initial dial settings of the portable heaters in rooms.nanolab.values.
# Their panels say SET °C. The four fixed stations measure surface heat.
PORTABLES = (("scene/plate/auxiliary_rear", 24),
             ("scene/plate/auxiliary_front", 100), ("scene/wet/stirrer", 24))


@dataclass(frozen=True)
class Meter:
    body: str
    pos: tuple
    height: float
    count: int
    default: float
    decimals: int = 1
    ink: str = "ice"

    def masks(self, value):
        # The sign occupies a digit. The decimal fits between two digits.
        text = f"{value:.{self.decimals}f}".replace(".", "").rjust(self.count)
        if len(text) > self.count or not all(c in FONT for c in text):
            return [FONT["-"]]*self.count
        bits = [FONT[c] for c in text]
        if self.decimals:
            bits[-1-self.decimals] |= 128
        return bits


@lru_cache(maxsize=2)
def meters(wafer):
    plates = [Meter(f"plate/panel{i}", (-.016, .008, .00682), .0152, 4, 24)
              for i in range(1, 5)]
    if wafer:
        fields = [Meter("x/base", (.280, -.100, 1.09776), .0148, 4, 101.3)]
        # The four monitor rows show cycle time, kPa, hood travel and lid angle.
        for i, initial in enumerate((0, 101.3, 0, 0)):
            v = .5 - (322 + 117*i)/1080
            fields.append(Meter("x/screen", (.354*.370, .273*v, .0002),
                                .0124, 4, initial))
    else:
        fields = [Meter("mla/base", (.341, -.419, .89167), .0178, 4, 0, ink="red"),
                  Meter("spin/screen", (-.0110, -.0175, .00277), .0053, 4, 0),
                  Meter("spin/screen", (.0244, -.0092, .00277), .0068, 4, 0, 0)]
    for tag, setting in PORTABLES if wafer else PORTABLES[:2]:
        fields.append(Meter(tag+"_panel", (-.039, .018, .0091), .0081, 3, setting, 0))
    return plates + fields


def build(root, wafer):
    world = root.find("worldbody")
    asset = root.find("asset")
    parent = {b.get("name"): b for b in world.iter("body")}
    for key, color in COLORS.items():
        ET.SubElement(asset, "material", name="readout/"+key, rgba=color+" 1",
                      specular=".02", emission=".92")
    if wafer:
        parent["x/screen"] = ET.SubElement(parent["x/base"], "frame", pos=".475 .1061 1.608",
                                            euler=f"{pi/2} 0 0")
        lamps = [("x/base", (.261, -.141, 1.09836), .00465, "green", True),
                 ("x/base", (.299, -.141, 1.09836), .00465, "green", False)]
    else:
        parent["spin/screen"] = ET.SubElement(parent["spin/base"], "frame", pos=".022 -.116 .091",
                                               euler=f"{SPIN_TILT} 0 0")
        lamps = [("mla/base", (.416, -.388, .88936), .00535, "green", False),
                 ("spin/screen", (-.0220, -.0067, .0028), .00103, "red", False),
                 ("spin/screen", (-.0052, -.0067, .0028), .00103, "green", True)]

    def indicator(node, idx, bit, ink, state, **geometry):
        ET.SubElement(node, "geom", name=f"indicator/{idx}/{bit}", group="2", mass="0",
                      contype="0", conaffinity="0", material="readout/"+ink,
                      rgba=COLORS[ink]+(" 1" if state else " 0"), **geometry)

    idx = 0
    for meter in meters(wafer):
        x, y, z = meter.pos
        h = meter.height
        for j, mask in enumerate(meter.masks(meter.default)):
            cx = x + (j - .5*(meter.count-1))*.675*h
            for bit, (u, v, w, d) in enumerate(BARS):
                if bit == 7 and (not meter.decimals or j != meter.count-meter.decimals-1):
                    continue
                indicator(parent[meter.body], idx, bit, meter.ink, mask & (1 << bit),
                          type="box", pos=numbers((cx+u*h, y+v*h, z)),
                          size=numbers((w*h/2, d*h/2, .000025)))
            idx += 1
    for bit, (body, pos, radius, ink, state) in enumerate(lamps):
        indicator(parent[body], idx, bit, ink, state, type="cylinder",
                  pos=numbers(pos), size=numbers((radius, .00004)))


def _indices(model):
    if model not in _slots:
        ids, indices, bits = [], [], []
        for i in range(model.ngeom):
            tag = model.geom(i).name
            if tag.startswith("indicator/"):
                _, digit, bit = tag.split("/")
                ids.append(i)
                indices.append(int(digit))
                bits.append(1 << int(bit))
        _slots[model] = np.array([ids, indices, bits], dtype=int)
    return _slots[model]


def readouts(m, monitor):
    """Update the visible indicators and return the same masks for film replay."""
    ids, indices, bits = _indices(m)
    if not ids.size:
        return []
    values = list(monitor.plates.surface)
    if monitor.wafer:
        x = monitor.etcher
        values.extend([x.pressure, x.progress, x.pressure, 1000*x.q("x/hood"),
                       degrees(x.q("x/viewport"))])
        lamps = 2 if x.pump else 1
    else:
        values.extend([monitor.mla.pressure, monitor.spin.pressure, abs(monitor.spin.rpm)])
        lid = monitor.d.body("spin/lid")
        shut = np.linalg.norm(lid.xpos-point(SPIN, .07, .03, .19002)) < .002 and lid.xmat[8] > .999
        lamps = int(monitor.mla.hold) | (4 if shut else 2)
    for tag, setting in PORTABLES if monitor.wafer else PORTABLES[:2]:
        angle = monitor.d.joint(tag+"_dial").qpos[0]
        values.append(max(24, setting + 80*angle))
    masks = []
    for meter, value in zip(meters(monitor.wafer), values, strict=True):
        masks.extend(meter.masks(round(value, meter.decimals) or 0))
    masks.append(lamps)
    m.geom_rgba[ids, 3] = (np.asarray(masks)[indices] & bits) != 0
    return masks
