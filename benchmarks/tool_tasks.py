"""Two contact-graded, ordered pickups on the blue work mat."""
from itertools import product
import math

import mujoco as mj
import numpy as np


TASKS = {}
for asset, material in [('steel','steel'),('soft','soft-tip')]:
    TASKS[asset+".lift"] = dict(
        asset=asset, title=f"Lift and replace a chip with {material} tweezers",
        description=f"You're at the chip-handling bench with {material} tweezers. "
                    "Hold the chip level above the blue mat and return it to the mat.",
        seconds=30, goals={}, initial={})


def corners(model, geom):
    """Collision vertices in geom coordinates, excluding display meshes."""
    if model.geom_type[geom] == mj.mjtGeom.mjGEOM_BOX:
        return np.array(list(product((-1, 1), repeat=3))) * model.geom_size[geom]
    mesh = model.geom_dataid[geom]
    start = model.mesh_vertadr[mesh]
    return model.mesh_vert[start:start+model.mesh_vertnum[mesh]]


class ToolContacts:
    """Grade every solver step, including brief contact and overloads."""
    def __init__(self, sim):
        self.sim = sim
        m = sim.m
        self.sample = m.geom("sample").id
        self.tips = [m.geom("tip_"+k).id for k in "LR"]
        self.pairs = {(g, self.sample): i for i, g in enumerate(self.tips)}
        self.pads = {m.geom("grip_"+k).id: i for i, k in enumerate("LR")}
        self.tool_ids = {g for g in range(m.ngeom) if m.geom_contype[g] and
                         m.body(m.geom_bodyid[g]).name in ("tool","leaf_L","leaf_R","insert_L","insert_R")}
        self.support_ids = {g for g in range(m.ngeom) if m.body(m.geom_bodyid[g]).name in ("world","stand")}
        vertices = {g: corners(m, g) for g in sorted(self.tool_ids)}
        self.ids = np.repeat(list(vertices), [len(v) for v in vertices.values()])
        self.vertices = np.concatenate(list(vertices.values()))
        self.mat_z = m.body("stand").pos[2] + m.geom("mat").pos[2] + m.geom("mat").size[2]
        prefixes = tuple(f"{side}_{part}_" for side in ("left","right")
                         for part in ("pad","index","middle","thumb","ring","pinky"))
        self.fingers = {i for i,name in enumerate(sim.geom_names) if name.startswith(prefixes)}
        self.normal = np.zeros(2)
        self.edge = np.zeros(2)
        self.peak = np.zeros(2)
        self.hand = np.zeros(2)
        self.force = np.zeros(6)
        self.qualified_s = 0.
        self.picked_at = None
        self.contact_at = None
        self.held = False
        self.unloaded_s = 0.
        self.sequence_fault = None
        self.complete_lift = False
        self.set_down = False
        self.peak_lift_mm = 0.
        self.parked = False

    def clearance(self):
        d = self.sim.d
        z = np.einsum("ij,ij->i", self.vertices, d.geom_xmat[self.ids,6:])
        return (z + d.geom_xpos[self.ids,2]).min() - self.mat_z

    def update(self):
        s = self.sim
        d = s.d
        self.normal.fill(0.)
        self.hand.fill(0.)
        self.edge.fill(0.)
        supported = touching = other_contact = False
        for j,(a,b) in enumerate(d.contact.geom):
            if d.contact[j].dist > 0:
                continue
            if a in self.tool_ids or b in self.tool_ids:
                other = b if a in self.tool_ids else a
                supported |= other in self.support_ids
                if other == self.sample:
                    touching = True
                    other_contact |= a not in self.tips and b not in self.tips
            index = self.pairs.get((a,b), self.pairs.get((b,a)))
            if index is not None:
                mj.mj_contactForce(s.m,d,j,self.force)
                self.normal[index] += self.force[0]
                # Check the contact location and force direction in chip coordinates.
                inward = 1 if index == 0 else -1
                axis = d.geom_xmat[self.sample,::3]
                x = (d.contact[j].pos - d.geom_xpos[self.sample]) @ axis
                direction = (1 if b == self.sample else -1) * inward
                if -inward*x > .0048 and direction*(axis @ d.contact[j].frame[:3]) > .94:
                    self.edge[index] += self.force[0]
            elif a in self.pads or b in self.pads:
                grip,other = (a,b) if a in self.pads else (b,a)
                if other in self.fingers:
                    mj.mj_contactForce(s.m,d,j,self.force)
                    self.hand[self.pads[grip]] += self.force[0]
        np.maximum(self.peak, self.normal, out=self.peak)
        active = s.fixtures or self.hand.min() > .0001
        # One solver step can move the contact patch between finger surfaces.
        # Use the workcell's release interval to detect a genuine lost grip.
        # The lift itself still requires loaded fingers and tips on *every* step.
        self.unloaded_s = 0. if active else self.unloaded_s + s.m.opt.timestep
        if not active and self.unloaded_s >= getattr(s, "release_grace_s", 0.):
            self.held = False
        if touching:
            if self.contact_at is None:
                self.contact_at = d.time
            if not self.held:
                self.sequence_fault = ("chip_touched_before_tool_pickup" if self.picked_at is None
                                       else "chip_touched_without_tool_grip")
        if active and not self.held and not supported and not touching and self.clearance() >= .002:
            self.held = True
            if self.picked_at is None:
                self.picked_at = d.time
        lifted = (self.held and active and not supported and not other_contact and self.edge.min() > .005
                  and self.lift() >= .01 and d.geom_xmat[self.sample,8] > math.cos(math.radians(15)))
        self.qualified_s = self.qualified_s + s.m.opt.timestep if lifted else 0.
        if lifted:
            self.peak_lift_mm = max(self.peak_lift_mm,self.lift()*1000)
        if self.qualified_s >= .30-1e-9:
            self.complete_lift = True
        if self.complete_lift:
            if self.lift() > .001:
                self.set_down = False
                if not touching:
                    self.sequence_fault = 'dropped_chip'
            elif touching and active and self.held:
                self.set_down = True
            stand = d.body('stand').xpos
            xy = d.geom_xpos[self.sample,:2]-stand[:2]
            nearby = np.linalg.norm(d.body('tool').xpos - d.geom_xpos[self.sample]) < .13
            level = abs(d.body('tool').xmat[8]) < .12
            self.parked = bool(nearby and level and not touching and self.set_down
                               and (supported and not self.held or s.fixtures)
                               and abs(xy[0]) < .141 and abs(xy[1]) < .151
                               and abs(self.lift()) < .0001 and d.geom_xmat[self.sample,8] > .99
                               and self.clearance() < .0005)

    def lift(self):
        s = self.sim
        extent = np.abs(s.d.geom_xmat[self.sample,6:]) @ s.m.geom_size[self.sample]
        return s.d.geom_xpos[self.sample,2] - extent - self.mat_z

    def state(self):
        s = self.sim
        d = s.d
        chip = d.geom_xpos[self.sample]
        tips = []
        for g, side in zip(self.tips,(1,-1)):
            front = s.m.geom_size[g] * (side,-1,-1)
            tips.append(d.geom_xpos[g] + d.geom_xmat[g].reshape(3,3) @ front)
        offset = (np.mean(tips,axis=0)-chip)*1000
        return dict(grip_N=self.hand.tolist(), normal_N=self.normal.tolist(), edge_N=self.edge.tolist(),
                    peak_N=self.peak.tolist(), peak_lift_mm=self.peak_lift_mm, hold_s=self.qualified_s, lift_mm=1000*self.lift(),
                    tool_clearance_mm=1000*self.clearance(), picked_up=int(self.held),
                    tip_offset_mm=offset.tolist(), tip_gap_mm=1000*np.linalg.norm(tips[1]-tips[0]),
                    tip_heights_mm=[1000*(tip[2]-self.mat_z) for tip in tips],
                    pitch_deg=math.degrees(math.asin(np.clip(d.body("tool").xmat[8],-1,1))))


def reset(task, rng):
    task.start_time = task.sim.d.time


def baseline(task):
    """Manual calibration viewer only. Robot trials have no tool drives."""
    t = max(0.,task.sim.d.time-task.start_time)
    soft = task.sim.asset == "soft"
    bend = .056 if soft else .046
    low = -.00418 if soft else -.00442
    pitch = .22*min(1.,t/.7)
    lateral = -.023*np.clip((t-.5)/.7,0,1)
    z = np.interp(t,[0,.5,1.3,2.,3.,4.],[0,.008,.008,low,low,.015])
    angle = bend*np.clip((t-2.)/.8,0,1)
    if t>4.5:
        z = np.interp(t,[4.5,6.,6.8,7.5,8.6,9.5],[.015,low,low,.01,.01,0.])
        angle = bend*np.clip((6.8-t)/.6,0,1)
        fraction = np.clip((8.6-t)/1.1,0,1)
        lateral *= fraction
        pitch *= fraction
    return dict(travel=z,lateral=lateral,pitch=pitch,bend_L=angle,bend_R=angle)


def metrics(task, result, contacts):
    tool = task.sim.station.tool
    if tool.picked_at is not None:
        task.event("tweezers_picked_up")
    if tool.contact_at is not None:
        task.event("tool_touched_chip")
    if tool.sequence_fault:
        result["failure"] = tool.sequence_fault
    elif task.sim.asset == "soft" and max(tool.peak) > .8:
        result["failure"] = "tip_force_limit"
    if tool.complete_lift:
        task.event("chip_lifted")
    if tool.parked:
        task.event("tweezers_returned")
    result.update(success=tool.parked, phase=task.spec["title"],
                  pickup_s=tool.picked_at, first_chip_contact_s=tool.contact_at)
