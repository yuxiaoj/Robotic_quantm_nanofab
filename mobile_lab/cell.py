"""Single physics world for tools, samples, arms and mobile base."""
from importlib import import_module
import xml.etree.ElementTree as ET

import mujoco as mj
import numpy as np

from . import base
import furnished_lab
from furnished_lab import architecture, cart_trim
from .native import document
from robotics.lab_stands.cell import LinkLoad, SmoothSide
from robotics.workcells.tactile import ForceMonitor

MODULES = dict(fab="process", screw="assembly", tweezer="handling", probe="probe")


def author(task):
    return import_module("mobile_lab."+MODULES[task.split(".")[0]])


def build(task, seed=0, *, robot=True, visual=True):
    root = document()
    with furnished_lab.visible(visual):
        architecture.shell(root,task)
    with furnished_lab.visible(visual):
        pose = author(task).build(root,task,seed)
        furnished_lab.decorate(root,task,seed)
    spec,meta = base.install(root,pose) if robot else (None,None)
    if robot and visual:
        cart_trim.trim(root)
    furnished_lab.configure_dynamics(root)
    if not visual:
        for parent in root.find("worldbody").iter():
            for g in parent.findall("geom"):
                if g.get("mesh") and (g.get("class","").endswith("visual") or g.get("contype")=="0"):
                    parent.remove(g)
        used = {g.get("mesh") for g in root.iter("geom")}
        for mesh in root.find("asset").findall("mesh"):
            if mesh.get("name") not in used:
                root.find("asset").remove(mesh)
    return root,spec,meta


class Cell:
    """20 ms commands, 1 ms contact and force sampling, 10 ms instrument clocks."""

    def __init__(self, task, seed=0, *, robot=True, visual=True, scene=None):
        self.task, self.seed = task,seed
        self.asset = "mobile"
        self.root,self.spec,self.hardware = scene or build(task,seed,robot=robot,visual=visual)
        self.m = mj.MjModel.from_xml_string(ET.tostring(self.root,encoding="unicode"))
        self.d = mj.MjData(self.m)
        self.arms = {}
        self.done = False
        self.failure = None
        self.drive_gains = self.m.actuator_gainprm.copy()
        self.drive_bias = self.m.actuator_biasprm.copy()
        self.base = None
        if robot:
            self.install_controls()
        mj.mj_forward(self.m,self.d)
        self.monitor = author(task).Monitor(self.m,self.d,task,seed)
        self._physics_step = mj.mj_step
        if task.startswith("screw."):
            from .assembly import ScrewStep
            self._physics_step = ScrewStep(self.m, self.d, self.monitor.key)
        elif task == "fab.coat_bake":
            from .devices import CoaterStep
            self._physics_step = CoaterStep(self.m)
        elif task in ("fab.bake_etch", "fab.etch_rinse"):
            from .devices import WaferStep
            self._physics_step = WaferStep(self.m)
        self.protected = np.isin(self.m.geom_bodyid,[self.m.body(n).id for n in self.monitor.samples])
        if robot:
            self.base = base.Drive(self.m,self.d)
            assembly = self.m.body_rootid[self.m.geom_bodyid]
            self.chassis = assembly == self.m.body("chassis").id
        self.refresh()

    def install_controls(self):
        for side, cfg in base.assignments(self.spec).items():
            arm = SmoothSide(self,side,cfg,self.hardware[side])
            # Same loaded joint damping and synchronised ramp as the furnished bench.
            self.m.actuator_biasprm[arm.drives[:4],2] *= 1.8
            q = np.array(cfg["home"])
            self.d.qpos[arm.arm] = q
            arm.target, arm.setpoint = q.copy(), q.copy()
            arm.reset_audit()
            self.d.ctrl[arm.drives] = q[arm.map]
            self.arms[side] = arm
        self.tcp_ids = {s:a.tcp for s,a in self.arms.items()}
        self.tactile = ForceMonitor(self)
        self.load = LinkLoad(self,.050)

    def refresh(self):
        mj.mj_kinematics(self.m,self.d)
        mj.mj_camlight(self.m,self.d)
        self.panels()

    def panels(self):
        if self.task == "probe.measure":
            return self.monitor.panels()
        if self.task.startswith("fab."):
            from furnished_lab.cleanrooms import readouts
            return readouts(self.m,self.monitor)
        return []

    def step(self, commands):
        if self.done:
            raise RuntimeError("This attempt has ended")
        for s, q in commands.items():
            if s=="base":
                self.base.command(*q)
            elif s=="mast":
                self.base.aim(q)
            else:
                self.arms[s].target[:] = self.arms[s].expand(q)
        for _ in range(2):
            if self.base:
                self.base.update(.01)
            for _ in range(round(.01/self.m.opt.timestep)):
                for arm in self.arms.values():
                    arm.drive()
                failure = self._physics_step(self.m,self.d)
                if failure:
                    self.failure = failure
                    self.done = True
                    return
                if self.base:
                    self.tactile.measure()
                    self.load.measure()
                    g = self.d.contact.geom
                    sample = self.protected[g].any(axis=1)
                    if sample.any() and np.any(self.chassis[g[sample]].any(axis=1) &
                                               (self.d.contact.dist[sample] <= 0)):
                        self.failure = "robot_contact_with_sample"
                    if max(self.load.peak_N.values())>35:
                        self.failure = "force_limit"
                    if self.failure:
                        self.done = True
                        return
            if self.d.warning.number.any():
                raise ArithmeticError(f"MuJoCo warning {self.d.warning.number}")
            self.monitor.update(.01)
            result = self.monitor.score()
            self.failure = result.get("failure")
            self.done = bool(result["success"] or self.failure)
            if self.done:
                break

    def score(self):
        result = dict(self.monitor.score(),time_s=round(self.d.time,3))
        if hasattr(self._physics_step, "retries"):
            result["ccd_retries"] = self._physics_step.retries
        if self.base:
            result.update(distance_m=round(self.base.traveled,3),
                          peak_mean_N=self.load.peak_N.copy(),peak_link=self.load.peak_part.copy())
        if self.failure:
            result.update(success=False, failure=self.failure)
        return result

    def display(self):
        return self.monitor.display()

    def frame(self):
        state = dict(time=round(self.d.time,4), qpos=self.d.qpos.round(10).tolist())
        if self.base:
            state["mast"] = self.base.lens
        if hasattr(self.monitor, "frame"):
            state["instruments"] = self.monitor.frame()
            state["digits"] = self.panels()
        return state
