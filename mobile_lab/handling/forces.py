"""Passive measurement of hand-to-tweezer and jaw-to-workpiece contact loads."""
from collections import deque

import mujoco as mj
import numpy as np

from robotics.workcells.tactile import DIGITS
from . import layout
from .tools import TOOLS


def inventory(cell):
    task = cell.task
    if task.startswith("tweezer."):
        slots, _ = layout(cell.seed)
        return {name:data[0] for name, data in slots.items()}, {"chip":"chip", "wafer":"wafer"}
    if task.startswith("screw."):
        from ..assembly.bench import JAW_KINDS, SCREWS
        return ({"tweezer/" + k:k for k in JAW_KINDS},
                {"screw/" + k:"screw/" + k for k in SCREWS})
    if task == "probe.measure":
        return {"probe/pick":"soft"}, {"probe/chip":"chip"}
    if task.startswith("fab."):
        wafer = cell.monitor.wafer
        return {"pick":"paddle" if wafer else "soft"}, {"sample":"wafer" if wafer else "chip"}
    return {}, {}


def pair(values):
    return [round(float(x),6) for x in values]


def jaw_forces(contacts, threshold):
    """Sum each surface's normal loads and test opposing pairs on this piece."""
    land = [0.,0.]
    taper = [0.,0.]
    normals = ([],[])
    for jaw, force, direction, surface in contacts:
        tip = surface == "tip"
        loads = land if tip else taper
        loads[jaw] += force
        if force > threshold:
            normals[jaw].append((direction,tip))
    total = [a+b for a,b in zip(land,taper)]
    opposed = land_opposed = False
    for a,tip_a in normals[0]:
        for b,tip_b in normals[1]:
            if a@b < -.4:
                opposed = True
                if tip_a and tip_b:
                    land_opposed = True
                    break
        if land_opposed:
            break
    return dict(tip_N=pair(total), land_N=pair(land), taper_N=pair(taper),
                opposed_N=round(min(total),6) if opposed else 0.,
                land_opposed_N=round(min(land),6) if land_opposed else 0.)


class ToolLoads:
    def __init__(self, m, d, name, kind, screw):
        self.root = m.body(name).id
        self.home = float(d.subtree_com[self.root,2])
        self.threshold = .0005 if screw else 0.
        self.pivot = 115. if kind == "paddle" else TOOLS[kind].length - 20.
        self.bends = [mj.mj_name2id(m,mj.mjtObj.mjOBJ_JOINT,name+"/bend_"+s) for s in "LR"]
        self.report = dict(kind=kind, model="PELCO 6WF" if kind=="paddle" else TOOLS[kind].model,
                           pickup=None, sample_pickup={}, peak_normal=None, peak_pinch=None,
                           peak_tip=None, timeline=[])
        self.window = deque(maxlen=6)
        self.current = None
        self.active = False
        self.best = dict(normal_N=0.,pinch_N=0.,opposed_N=0.)

    def measure(self, m, d, hand, work, supported):
        axes = d.xmat[self.root].reshape(3,3)
        normal = heel = 0.
        leaf = [0.,0.]
        inward = [0.,0.]
        centroids = [0.,0.]
        weights = [0.,0.]
        parts, hands = set(), set()
        # Local X goes from the L leaf to R. Sum signed components before
        # clipping so pressure from inside an open jaw opposes a squeeze.
        for side, part, jaw, force, direction, pos in hand:
            hands.add(side)
            parts.add(side+"_"+part)
            normal += force
            if jaw is None:
                heel += force
                continue
            component = force * (direction @ axes[:,0]) * (1 - 2*jaw)
            leaf[jaw] += force
            inward[jaw] += component
            z = 1000 * ((pos - d.xpos[self.root]) @ axes[:,2])
            weight = max(0.,component)
            centroids[jaw] += weight*z
            weights[jaw] += weight
        grip = [round(float(z/w),3) if w>1e-8 else None for z,w in zip(centroids,weights)]
        lever = [round(self.pivot-z,3) if z is not None else None for z in grip]
        inward = [max(x,0.) for x in inward]
        bend = [d.qpos[m.jnt_qposadr[j]] if j>=0 else 0. for j in self.bends]
        row = dict(time_s=round(d.time,3), hands=sorted(hands), parts=sorted(parts),
                   normal_N=round(float(normal),6), heel_N=round(float(heel),6), leaf_N=pair(leaf),
                   inward_N=pair(inward), pinch_N=round(float(min(inward)),6),
                   grip_mm=grip,lever_mm=lever,bend_rad=pair(bend),
                   lift_mm=round(float(d.subtree_com[self.root,2]-self.home)*1000,3),
                   supported=supported, target=None, target_lift_mm=None,
                   tip_N=[0.,0.],land_N=[0.,0.],taper_N=[0.,0.],opposed_N=0.,land_opposed_N=0.)
        # Opposed loads belong to the same workpiece. Keep the strongest pair
        # when two pieces contact the jaws. A single-sided scrape is visible.
        best = (-1.,-1.)
        for target,(lift,contacts) in work.items():
            loads = jaw_forces(contacts,self.threshold)
            strength = loads["opposed_N"],sum(loads["tip_N"])
            if strength > best:
                best = strength
                row.update(loads,target=target,target_lift_mm=round(float(lift),3))
        return row

    def average(self):
        """Trailing 100 ms mean forces, with posture at the end of the window."""
        rows = self.window
        event = dict(rows[-1],start_s=rows[0]["time_s"])
        for field in ("normal_N","heel_N","pinch_N","opposed_N","land_opposed_N"):
            event[field] = round(sum(r[field] for r in rows)/len(rows),6)
        for field in ("leaf_N","inward_N","tip_N","land_N","taper_N"):
            event[field] = pair(sum(r[field][i] for r in rows)/len(rows) for i in (0,1))
        if not all(r["target"] == event["target"] for r in rows):
            event.update(tip_N=[0.,0.],land_N=[0.,0.],taper_N=[0.,0.],
                         opposed_N=0.,land_opposed_N=0.,target=None,target_lift_mm=None)
        return event

    def record(self, row, tick):
        active = bool(row["hands"] or row["target"])
        if active != self.active or tick%5 == 0:
            self.report["timeline"].append(row)
        self.current = row
        self.active = active
        if not active:
            self.window.clear()
            return
        self.window.append(row)
        if row["time_s"] - self.window[0]["time_s"] < .1-1e-8:
            return
        events = []
        if self.report["pickup"] is None and all(
                r["normal_N"]>.001 and r["lift_mm"]>=12 and not r["supported"] for r in self.window):
            events.append("pickup")
        target = row["target"]
        holding = target and all(r["target"]==target and r["opposed_N"]>0 for r in self.window)
        sample = holding and target not in self.report["sample_pickup"] and all(
            r["target_lift_mm"]>=10 and r["normal_N"]>.001 for r in self.window)
        for field, label in (("normal_N","peak_normal"), ("pinch_N","peak_pinch"),
                             ("opposed_N","peak_tip")):
            if field=="opposed_N" and not holding:
                continue
            if not all(r[field]>0 for r in self.window):
                continue
            mean = sum(r[field] for r in self.window)/len(self.window)
            if mean > self.best[field]:
                self.best[field] = mean
                events.append(label)
        if events or sample:
            event = self.average()
            for label in events:
                self.report[label] = event
            if sample:
                self.report["sample_pickup"][target] = event


class HandLoads:
    """Read solved contact normals every 20 ms without changing MuJoCo state.

    Pinch is the weaker inward load across the two leaves. Grip positions
    weight each contact by its inward component. Lever is the projected
    distance to the hinge, including the fixed lower blade of the paddle.
    tip_N sums the contact land and tapered jaw forces (land_N and taper_N).
    opposed_N reports the weaker jaw when two normals on the same part
    oppose one another. land_opposed_N applies this test to the lands alone.
    """
    def __init__(self, cell):
        m,d = self.m,self.d = cell.m,cell.d
        names, targets = inventory(cell)
        self.screw = cell.task.startswith("screw.")
        self.tools = {name:ToolLoads(m,d,name,kind,self.screw) for name,kind in names.items()}
        roots = {tool.root:name for name,tool in self.tools.items()}
        self.work = {m.body(body).id:(label,float(d.subtree_com[m.body(body).id,2]))
                     for body,label in targets.items()}
        self.geom_root = m.body_rootid[m.geom_bodyid]
        self.on_tool = np.isin(self.geom_root,list(roots))
        self.parts = {}
        for g in np.flatnonzero(self.on_tool):
            name = roots[self.geom_root[g]]
            part = m.geom(int(g)).name.rsplit("/",1)[-1]
            jaw = int(m.body(m.geom_bodyid[g]).name.endswith("/leaf_R"))
            if part == "heel":
                jaw = None
            surface = part.split("_",1)[0]
            if surface == "neck":
                surface = "taper"
            self.parts[g] = name, jaw, surface if surface in ("tip","taper") else None
        self.hands = {g:(side,part) for g,(side,part) in cell.tactile.links.items()
                      if part=="hand" or part.split("_",1)[0] in DIGITS}
        self.wrench = np.empty(6)
        self.tick = 0

    def sample(self):
        self.tick += 1
        d = self.d
        geom = d.contact.geom
        hand, work, supported = {}, {}, set()
        indices, sides = np.nonzero(self.on_tool[geom])
        for i,j in zip(indices,sides):
            a,b = geom[i,j],geom[i,1-j]
            tool,jaw,surface = self.parts[a]
            root = self.geom_root[b]
            if self.geom_root[a] == root:
                continue
            if b not in self.hands and root not in self.work:
                if d.contact.dist[i]<=0:
                    supported.add(tool)
                continue
            if b not in self.hands and not surface:
                continue
            mj.mj_contactForce(self.m,d,i,self.wrench)
            normal = float(self.wrench[0])
            if normal<=1e-8:
                continue
            contact = d.contact[i]
            direction = (2*j-1)*contact.frame[:3]
            if b in self.hands:
                hand.setdefault(tool,[]).append((*self.hands[b],jaw,normal,direction,contact.pos))
            else:
                target,home = self.work[root]
                lift = 1000*(d.subtree_com[root,2]-home)
                loads = work.setdefault(tool,{}).setdefault(target,(lift,[]))
                loads[1].append((jaw,normal,direction,surface))
        for name,tool in self.tools.items():
            if name in hand or name in work or tool.active:
                row = tool.measure(self.m,d,hand.get(name,()),work.get(name,{}),name in supported)
                tool.record(row,self.tick)

    def read(self):
        return {name:tool.current for name,tool in self.tools.items() if tool.active}

    def summary(self):
        return dict(sample_s=.02, timeline_s=.1, window_s=.1, jaw_surfaces=["tip","taper"],
                    tools={name:tool.report for name,tool in self.tools.items()})
