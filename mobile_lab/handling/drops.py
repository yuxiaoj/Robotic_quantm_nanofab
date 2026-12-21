"""Inspect chip motion and contact at solver resolution during a robot replay."""
import argparse
from collections import defaultdict
import json

import mujoco as mj
import numpy as np

from rooms.recording import output_file


class ChipContacts:
    """Record reactions from every solid, including tweezer tapers and the seat."""
    def __init__(self, cell):
        if cell.task != "tweezer.transfer":
            raise ValueError("Chip contact inspection requires a tweezer.transfer trial")
        model = cell.m
        self.advance = cell._physics_step
        self.chip = model.geom("chip/sample").id
        self.home = cell.d.geom_xpos[self.chip].copy()
        self.names = [model.geom(i).name or model.body(model.geom_bodyid[i]).name
                      for i in range(model.ngeom)]
        self.wrench = np.empty(6)
        self.positions = []
        self.contacts = []

    def step(self, model, data):
        status = self.advance(model, data)
        tick = len(self.positions)
        # mj_step leaves geom_xpos at the same instant as the contact solution.
        self.positions.append(data.geom_xpos[self.chip].copy())
        pairs = data.contact.geom
        total = {}
        for i in np.flatnonzero((pairs[:,0]==self.chip) | (pairs[:,1]==self.chip)):
            other = int(pairs[i,0] if pairs[i,1]==self.chip else pairs[i,1])
            mj.mj_contactForce(model, data, i, self.wrench)
            if self.wrench[0]>1e-8:
                total[other] = total.get(other,0.) + self.wrench[0]
        for geom, normal in total.items():
            self.contacts.append((tick,geom,normal))
        return status

    def save(self, destination):
        samples = np.asarray(self.contacts,dtype=[("tick","<i4"),("geom","<i4"),("normal_N","<f4")])
        xyz = np.asarray(self.positions).reshape(-1,3)
        displacement = (xyz-self.home)*1e3
        with output_file(destination) as path, path.open("wb") as output:
            np.savez_compressed(output, displacement_mm=displacement.astype("<f4"),
                                contacts=samples, geom_names=self.names, home_m=self.home)


def spans(mask):
    """Start and exclusive end of each contiguous true region."""
    edges = np.flatnonzero(np.diff(np.r_[False, mask, False]))
    return edges.reshape(-1, 2)


def classify(path, *, min_fall_mm=1.):
    """Count raised two-jaw excursions and unsupported descents separately.

    All times use the 1 ms physics clock. An excursion starts 1 mm above
    the original seat. A lift needs 20 ms of bilateral grip on the same
    tweezer during that excursion. A fall needs no normal contact with
    any solid during the measured descent. A falling chip can bounce.
    """
    with np.load(path) as data:
        z = data["displacement_mm"][:,2]
        contacts, names = data["contacts"], data["geom_names"]
    touched = np.zeros(len(z), dtype=bool)
    touched[contacts["tick"]] = True
    # Separate each tool and both sides. A chip raised on tapered faces
    # counts here even if it did not satisfy the benchmark's tip-only rule.
    jaws = defaultdict(lambda: np.zeros((len(z),2),dtype=np.float32))
    tips = defaultdict(lambda: np.zeros((len(z),2),dtype=np.float32))
    for geom in np.unique(contacts["geom"]):
        name = str(names[geom])
        if not name.startswith("tool"):
            continue
        tool, face = name.split("/",1)
        if not face.startswith(("tip_", "taper_", "neck_")):
            continue
        side = int("_R" in face)
        rows = contacts[contacts["geom"]==geom]
        jaws[tool][rows["tick"],side] += rows["normal_N"]
        if face.startswith("tip_"):
            tips[tool][rows["tick"],side] += rows["normal_N"]

    lifts = []
    for a,b in spans(z>=1.):
        for tool, pair in jaws.items():
            grip = pair[a:b].min(axis=1)
            held = spans(grip>=.00005)
            if not any(last-first>=20 for first,last in held):
                continue
            tip = tips[tool][a:b].min(axis=1)
            lifts.append(dict(start_s=int(a)/1000, end_s=int(b)/1000, tool=tool,
                              peak_gripped_mm=round(float(z[a:b][grip>=.00005].max()),3),
                              peak_jaw_N=round(float(grip.max()),6),
                              peak_tip_N=round(float(tip.max()),6), lost=False))
            break

    falls = []
    for a,b in spans(~touched):
        peak = float(z[a:b].max())
        distance = peak-float(z[b-1])
        if distance<min_fall_mm:
            continue
        start, end = int(a)/1000, int(b)/1000
        # Several unsupported spans separated by brief impacts can represent
        # one loss. Keep the largest continuous descent in each group.
        if falls and start-falls[-1]["end_s"]<=.10:
            falls[-1]["end_s"] = end
            falls[-1]["max_free_descent_mm"] = max(falls[-1]["max_free_descent_mm"],round(distance,3))
            continue
        lift = next((row for row in lifts if row["start_s"]<=start<row["end_s"]),None)
        if lift is not None:
            lift["lost"] = True
        falls.append(dict(start_s=start,end_s=end,initial_mm=round(float(z[a]),3),
                          peak_mm=round(peak,3),max_free_descent_mm=round(distance,3),
                          while_raised=lift is not None))
    return dict(lifts=lifts,falls=falls)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("chip_trace",help="NPZ recorded by replay_trial.py --chip")
    args = parser.parse_args()
    print(json.dumps(classify(args.chip_trace),indent=2,allow_nan=False))
