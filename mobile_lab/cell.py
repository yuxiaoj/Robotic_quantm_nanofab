"""Single physics world for tools, samples, arms and mobile base."""
from importlib import import_module
import xml.etree.ElementTree as ET

import mujoco as mj
import numpy as np

from . import base
import furnished_lab
import physical_em
from furnished_lab import architecture, cart_trim
from .native import document
from robotics.lab_stands.cell import LinkLoad, SmoothSide
from robotics.workcells.tactile import ForceMonitor

MODULES = dict(fab="process", screw="assembly", tweezer="handling", probe="probe")


def author(task):
    family = task.split(".")[0]
    if family in physical_em.FAMILIES:
        return import_module("physical_em."+physical_em.FAMILIES[family])
    return import_module("mobile_lab."+MODULES[family])


def build(task, seed=0, *, robot=True, visual=True):
    root = document()
    with furnished_lab.visible(visual):
        architecture.shell(root,task)
    with furnished_lab.visible(visual):
        station = author(task)
        if task.split(".")[0] in physical_em.FAMILIES:
            from physical_em.room import decorate
            physical_em.register_models()
            pose = station.build(root,task,seed)
            station.decorate(root,task,seed)
            decorate(root,task,seed)
        else:
            pose = station.build(root,task,seed)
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
        self.faults = []
        self.active_limits = set()
        self.m.opt.disableflags |= int(mj.mjtDisableBit.mjDSBL_AUTORESET)
        self.state_kind = mj.mjtState.mjSTATE_INTEGRATION
        self.last_valid = np.empty(mj.mj_stateSize(self.m,self.state_kind))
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
        elif task.split(".")[0] in physical_em.FAMILIES and hasattr(author(task), "Step"):
            self._physics_step = author(task).Step(self.m, self.d, self.monitor)
        # The standalone SEM used for fixture measurements has no room floor.
        family = physical_em.FAMILIES.get(task.split(".")[0])
        self.rigid_impacts = (family in ("tem", "sem")
                              and mj.mj_name2id(self.m, mj.mjtObj.mjOBJ_GEOM, "epoxy_floor") >= 0)
        if self.rigid_impacts:
            from physical_em.impact import FloorStep
            self._physics_step = FloorStep(self.m, self.d, self._physics_step)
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

    @property
    def failure(self):
        return self.monitor.failure

    def fault(self, name, recoverable=True, **details):
        self.faults.append(dict(name=name, time_s=round(self.d.time,3),
                                recoverable=recoverable, **details))

    def integrate(self):
        """Commit one millisecond, or reject only the invalid integration.

        MuJoCo's automatic initial-pose reset is disabled. A warning or
        impossible contact must leave the last valid physical state intact.
        """
        m,d = self.m,self.d
        mj.mj_getState(m,d,self.last_valid,self.state_kind)
        reason = self._physics_step(m,d)
        if not reason and not d.warning.number.any():
            return True
        mj.mj_setState(m,d,self.last_valid,self.state_kind)
        mj.mj_forward(m,d)
        d.warning.number[:] = 0
        self.fault(reason or "numerical_interruption")
        return False

    def check_limits(self):
        self.tactile.measure()
        self.load.measure()
        g = self.d.contact.geom
        sample = self.protected[g].any(axis=1)
        contact = sample.any() and np.any(self.chassis[g[sample]].any(axis=1) &
                                          (self.d.contact.dist[sample] <= 0))
        limits = set()
        if contact:
            limits.add("robot_contact_with_sample")
            if "robot_contact_with_sample" not in self.active_limits:
                self.fault("robot_contact_with_sample")
        peak = int(self.load.mean.argmax())
        if self.load.mean[peak] > 35:
            limits.add("force_limit")
            if "force_limit" not in self.active_limits:
                side, link = self.load.keys[peak]
                self.fault("force_limit", side=side, link=link,
                           load_N=round(float(self.load.mean[peak]),3))
        self.active_limits = limits

    def brake(self):
        """Stop future targets without repositioning bodies or zeroing velocities."""
        for arm in self.arms.values():
            arm.target[:] = arm.setpoint
            arm.still()
        if self.base:
            self.base.command(0,0,0)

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
        before = len(self.faults)
        for _ in range(2):
            start = self.d.time
            if self.base:
                self.base.update(.01)
            for _ in range(round(.01/self.m.opt.timestep)):
                for arm in self.arms.values():
                    arm.drive()
                if not self.integrate():
                    break
                if self.base:
                    self.check_limits()
            elapsed = round(self.d.time-start,6)
            if elapsed:
                self.monitor.update(elapsed)
            if self.monitor.pending_faults:
                for code,recoverable in self.monitor.pending_faults.items():
                    self.fault(code,recoverable)
                self.monitor.acknowledge()
            self.done = bool(self.monitor.score()["success"] and not self.active_limits)
            if len(self.faults)>before:
                self.brake()
                break
            if self.done:
                break

    def score(self):
        result = dict(self.monitor.score(),time_s=round(self.d.time,3))
        result["success"] = bool(result["success"] and not self.active_limits)
        if hasattr(self._physics_step, "retries"):
            result["ccd_retries"] = self._physics_step.retries
        if self.base:
            result.update(distance_m=round(self.base.traveled,3),
                          peak_mean_N=self.load.peak_N.copy(),peak_link=self.load.peak_part.copy())
        result.update(faults=self.faults.copy(),
                      clean=bool(result["success"] and not self.faults),
                      recovered=bool(result["success"] and self.faults))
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
