"""Optional Cypher grader with a normal-load limit and the robot–chip contact guard."""
import mujoco as mj
import numpy as np

from .runtime import STEP
from tasks import InstrumentTask


LIMIT_N = 35.


class ForceAFM(InstrumentTask):
    """Keep the instrument's reset, interlocks, grasp checks and milestones."""

    def reset(self, seed=0):
        # InstrumentTask initially points to a shared catalog entry.
        self.spec = dict(self.spec, seconds=None)
        self.incidents = {}
        return super().reset(seed)

    def measure(self, cell):
        """Called at solver frequency after sample and vertical-pinch checks."""
        sim = self.sim
        settling = cell.arms['left'].settling
        if sim.sample_fault:
            if not settling:
                self.incidents.setdefault(sim.sample_fault['reason'], sim.sample_fault)
            # Simulation.step stops immediately and skips future contact
            # measurements if the legacy sample guard remains latched.
            sim.sample_fault = sim.nikon_fault = None
        if settling:
            return
        contacts = cell.tactile.measure()
        for side, arm in cell.arms.items():
            arm.measure(contacts)  # retain pair forces, penetration and pad telemetry
            arm.audit['unexpected'].clear()
            peak = cell.tactile.peak_N[side]
            arm.audit['peak_force_N'] = peak
            if peak > LIMIT_N:
                arm.failure = cell.failure = 'excess_force'
        if cell.failure:
            # Use the solver's existing stop flag for this substep only.
            sim.sample_fault = dict(reason=cell.failure, time=float(sim.d.time))

    def accessible(self):
        q = self.sim.q
        return (q('door_angle') < -1.1 and q('approach_z') < -.00125
                and q('scanner_latch_angle') > .65 and q('drawer_travel') > .092)

    def event(self, name):
        # Don't infer access from a stale latch milestone. Closing after
        # access still counts: recorded events survive until reset.
        if name in ('drawer_out', 'chip_lifted', 'chip_on_puck', 'retrieved') and not self.accessible():
            return
        super().event(name)

    def metrics(self, capture=False):
        cell = self.sim.cell
        result = dict(peak_contact_N=max(cell.tactile.peak_N.values()),
                      failure=cell.failure, incidents=self.incidents.copy())
        result = self.chip_task.grade(result, self.sim.contact_info(self.sim.chip_geom), capture)
        if self.name == 'afm.access' and not self.accessible():
            result['success'] = False
        return result

    def step(self, action=None, *, observe=True):
        if action:
            raise ValueError('Cypher workflows accept only robot joint targets')
        self.sim.step(seconds=STEP, observe=False)
        self.sim.sample_fault = self.sim.nikon_fault = None
        if self.sim.cell.failure:
            # mj_step integrates qpos after computing contact forces. Refresh
            # the terminal poses and cameras without replacing those forces.
            mj.mj_kinematics(self.sim.m, self.sim.d)
            mj.mj_camlight(self.sim.m, self.sim.d)
        self.steps += 1
        self.result = self.metrics()
        self.failure = self.result['failure']
        self.hold = self.hold + 1 if self.result['success'] and not self.failure else 0
        self.success = self.hold >= 15
        if observe:
            return self.observe(), float(self.success), bool(self.success or self.failure), False, self.result

    def update_cell(self, cell):
        d = self.sim.d
        if d.warning.number.any() or not (np.isfinite(d.qpos).all() and np.isfinite(d.qvel).all()):
            raise RuntimeError('Invalid MuJoCo simulation; cannot grade this episode')
        cell.success = bool(self.success and not cell.failure)
        cell.done = bool(cell.success or cell.failure)
        cell.metrics = dict(time_s=float(d.time), success=cell.success,
                            failure=cell.failure, instrument=self.result)
        for side, arm in cell.arms.items():
            arm.done = cell.done
            arm.metrics = dict(peak_force_N=arm.audit['peak_force_N'], failure=arm.failure)
            cell.metrics[side] = arm.metrics.copy()
