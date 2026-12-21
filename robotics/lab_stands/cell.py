"""Robot environment for fabrication and electronics tasks on a floor stand.

    from robotics.lab_stands import LabCell
    env = LabCell('spin.chuck_mount', profile='yam7-sharpa', seed=0)
    obs = env.observe()
    while not env.done:
        obs, reward, terminated, truncated, info = env.step({'left': q_left, 'right': q_right})

Same interface as robotics.workcells.dual.DualCell (50 Hz absolute joint targets by
side; a missing side holds its target). The instrument, its seeded start and its
grader are the ones of benchmarks/tasks.py. The bench fixtures are off: nothing
moves unless a robot moves it.

Grading rules that differ from the bench-fixture benchmark
  * 'Holding' an object means a robot part touches it. It counts as let go when no robot
    part has touched it for 30 ms. 'Hand withdrawn' means no surface of either hand is nearer
    than 50 mm (layout.CLEAR_M) to any surface of the object.
  * Wrist camera housings and brackets use the same force limit as other links.
  * The episode fails with 'excess_force' (unless LabCell(force_limit_N=None)) when the summed
    normal force on any one robot link, averaged over the last 50 ms, exceeds 35 N. (The Cypher
    floor-stand tasks use the same 35 N on a single 1 ms physics step; force_window_s=0 gives that.)
  * Time limit: 20 x the fixture limit, in simulated seconds.
"""
import mujoco as mj
import numpy as np

from ..workcells import mounts as mounting
from ..workcells.dual import DualCell, Side
from ..workcells.dual_scene import SIDES, assignments
from ..workcells.runtime import ArmSimulation, STEP
from ..workcells.tactile import ForceMonitor
from .layout import CLEANROOM, CLEAR_M, DEFAULT_PROFILE, FORCE_LIMIT_N, FORCE_WINDOW_S, RELEASE_GRACE_S, placement
from .relocate import relocate
from .scene import compose, stand_spec
from tasks import InstrumentTask


class LabSimulation(ArmSimulation):
    """Instrument physics with the robots' drives; task monitors run between the hold update and the force check."""
    _task_monitors = ()

    release_grace_s = RELEASE_GRACE_S

    @property
    def monitors(self):
        cell = self.cell
        if cell is None or getattr(cell, 'hold', None) is None:
            return list(self._task_monitors)
        return [cell.hold.update, *self._task_monitors, cell.measure]

    @monitors.setter
    def monitors(self, value):
        self._task_monitors = tuple(value)

    def sync_sample_reset(self):
        """No tweezers-and-chip sample here; only refresh the kinematics after the arms were posed."""
        self.sample_fault = None
        if self.cell and self.cell.room and hasattr(self.cell.room.author, 'reset_props'):
            self.cell.room.author.reset_props(self.cell.room, self)
        mj.mj_forward(self.m, self.d)
        if self.cell:
            self.cell.aim_camera()


def _within(m, body, roots):
    """Is the body one of roots or below one of them?"""
    while body > 0:
        if body in roots:
            return True
        body = int(m.body_parentid[body])
    return False


class RobotHold:
    """Replaces the bench hand fixture's state by what the robot hands actually do.

    The graders read three things from the fixture: sim.gripped, sim.grip_target and the fixture
    position d.mocap_pos[0] (to test that the hand has withdrawn). Each physics step this sets
    gripped / grip_target from robot contacts on the grip targets, and puts the (inert, invisible)
    fixture body straight above the task's grip point at the distance of the nearest hand point.
    """
    def __init__(self, cell):
        self.cell = cell; sim = cell.sim; m = cell.m
        self.sim = sim; self.dt = float(m.opt.timestep)
        self.targets = {}                      # geom id -> body name of a grip target
        self.active = bool(sim.grip_fixture)
        if not self.active:
            return
        for t in sim.grip_targets:
            root = m.body(t['body']).id; name = m.body(root).name
            if not any(int(m.geom_bodyid[g]) == root for g in range(m.ngeom)) and m.body_parentid[root] > 0:
                # A sprung grip collar (013 screwdriver, 015 coupling nut) has no shape of its own:
                # the robot holds the tool the collar rides on.
                root = int(m.body_parentid[root])
            bodies = {root}
            for b in range(root + 1, m.nbody):
                if m.body_parentid[b] in bodies:
                    bodies.add(b)
            for g in range(m.ngeom):
                if int(m.geom_bodyid[g]) in bodies:
                    self.targets[g] = name
        self.robot = set().union(*(a.robot_ids for a in cell.arms.values()))
        # Points of each hand: the tool point, the palm origin and every pad.
        self.sites = [a.tcp for a in cell.arms.values()]
        self.bodies = [m.body(side + '_hand').id for side in cell.arms]
        self.pads = [g for a in cell.arms.values() for g in a.pad_ids]
        clear = placement(sim.asset)['clear'].get(cell.spec['workflow']) or sim.grip_fixture['grip_site']
        self.clear_site = m.site(clear).id
        self.force = np.zeros(6)
        # Surface test of 'hand withdrawn': the solid shapes of the object the clear site belongs to, and of both hands.
        self.clear_m = getattr(cell, 'clear_m', None)
        solid = lambda g: bool(m.geom_contype[g] or m.geom_conaffinity[g])
        under = lambda roots: [g for g in range(m.ngeom) if solid(g) and _within(m, int(m.geom_bodyid[g]), roots)]
        self.object_geoms = np.array(under({int(m.site_bodyid[self.clear_site])}), int)
        self.hand_geoms = np.array(under(set(self.bodies)), int)
        self.reset()

    def reset(self):
        if not self.active:
            return
        self.off = 0.; self.loads = {}; self.gap = float('inf')
        self.sim.gripped = False; self.sim.grip_target = None
        self.place()

    def place(self):
        d = self.sim.d; p = d.site_xpos[self.clear_site]
        if self.clear_m is None or not len(self.object_geoms):           # the test of the runs before 2026-12-03
            points = np.vstack([d.site_xpos[self.sites], d.xpos[self.bodies], d.geom_xpos[self.pads]])
            self.gap = float(np.linalg.norm(points - p, axis=1).min())
            d.mocap_pos[0] = p + [0., 0., self.gap]
            return
        self.gap = 0. if self.loads else self.surface_gap()
        # The graders compare the fixture's distance from the grip point with their own 30-50 mm: show them a fixture
        # that is far once the hands are clear by CLEAR_M, and near until then.
        d.mocap_pos[0] = p + [0., 0., self.gap + .001 if self.gap >= self.clear_m else min(self.gap, .02)]

    def surface_gap(self):
        """Smallest distance between a hand surface and an object surface, exact below CLEAR_M (larger values are a
        lower bound from the shapes' bounding spheres)."""
        m, d = self.cell.m, self.sim.d; a, b = self.hand_geoms, self.object_geoms
        bound = (np.linalg.norm(d.geom_xpos[a][:, None] - d.geom_xpos[b][None], axis=2)
                 - m.geom_rbound[a][:, None] - m.geom_rbound[b][None])
        best = max(self.clear_m, float(bound.min()))
        near = np.argwhere(bound < self.clear_m)
        if not len(near):
            return best
        best = self.clear_m
        for i, j in near[np.argsort(bound[near[:, 0], near[:, 1]])]:
            if bound[i, j] >= best:
                break
            best = min(best, max(0., mj.mj_geomDistance(m, d, int(a[i]), int(b[j]), best, None)))
        return best if best < self.clear_m else max(self.clear_m, float(bound.min()))

    def update(self):
        if not self.active:
            return
        sim = self.sim; d = sim.d; loads = {}
        for i, c in enumerate(d.contact):
            if c.dist > 0:
                continue
            a, b = int(c.geom1), int(c.geom2)
            if a in self.robot and b in self.targets:
                name = self.targets[b]
            elif b in self.robot and a in self.targets:
                name = self.targets[a]
            else:
                continue
            mj.mj_contactForce(self.cell.m, d, i, self.force)
            loads[name] = loads.get(name, 0.) + max(0., float(self.force[0]))
        self.loads = loads
        if loads:
            sim.gripped = True; sim.grip_target = max(loads, key=loads.get); self.off = 0.
        else:
            self.off += self.dt
            if self.off > RELEASE_GRACE_S:
                sim.gripped = False; sim.grip_target = None
        self.place()

    def state(self):
        if not self.active:
            return {}
        return dict(holding=self.sim.grip_target, touch_N={k: round(v, 3) for k, v in self.loads.items()}, hand_gap_m=self.gap)


class SmoothSide(Side):
    """An arm whose commanded joint angles move together and start and stop smoothly.

    workcells.dual.Side advances every joint's commanded angle toward its target at its own fixed rate and stops it
    dead on arrival: the joints finish at different times (the hand leaves the straight line) and the abrupt stop
    rings the servos. Here the seven arm commands follow one critically damped second-order filter toward the target
    (rate ARM_MOTION['omega']); the commanded velocity and acceleration vectors are scaled as a whole to stay inside
    the per-joint speed limit and ARM_MOTION['accel'], so all joints keep the same fraction of their way to go.
    A new target mid-move bends the motion without a jump. Finger commands keep the rate limit of workcells.
    The servo gains are untouched: this changes what is commanded, not how it is tracked.
    """
    def still(self):
        """Commanded joint velocity back to zero (start of an episode)."""
        self.command_rate = np.zeros(7)

    def drive(self):
        from .layout import ARM_MOTION
        if self.setpoint.shape[0] < 7 or not ARM_MOTION:
            return super().drive()
        if not hasattr(self, 'command_rate'):
            self.still()
        dt = float(self.m.opt.timestep); w = ARM_MOTION['omega']; top = self.maxstep[:7] / dt
        acc = w * w * (self.target[:7] - self.setpoint[:7]) - 2. * w * self.command_rate
        acc *= min(1., ARM_MOTION['accel'] / max(float(np.abs(acc).max()), 1e-12))
        self.command_rate = self.command_rate + acc * dt
        self.command_rate *= min(1., 1. / max(float(np.abs(self.command_rate / top).max()), 1e-12))
        self.setpoint[:7] += self.command_rate * dt
        rest = slice(7, None)
        self.setpoint[rest] += np.minimum(self.maxstep[rest], np.maximum(-self.maxstep[rest], self.target[rest] - self.setpoint[rest]))
        bias = self.d.qfrc_bias[self.v] - self.d.qfrc_gravcomp[self.v]
        if self.parallel and len(self.drives) < len(self.arm):
            bias[-2:] = bias[-2:].sum()
        self.d.ctrl[self.drives] = self.setpoint[self.map] + bias[self.map] / self.kp


class LinkLoad:
    """Mean load of every robot link over the last window_s: the quantity the 35 N limit is judged on.

    Each physics step the positive normal forces of all contacts on a link are summed (as workcells.tactile does);
    the sums of the last window are averaged, counting steps without contact as zero. window_s = 0 keeps one step.
    """
    def __init__(self, cell, window_s):
        self.m, self.d = cell.m, cell.d
        self.window_s = float(window_s or 0.)
        self.steps = max(1, round(self.window_s / float(self.m.opt.timestep)))
        self.keys = sorted(set(cell.tactile.links.values()))            # (side, part)
        index = {k: i for i, k in enumerate(self.keys)}
        self.link = np.full(self.m.ngeom, -1)
        for g, key in cell.tactile.links.items():
            self.link[g] = index[key]
        self.sides = list(cell.arms)
        self.of_side = {s: np.array([k[0] == s for k in self.keys]) for s in self.sides}
        self.buffer = np.zeros((self.steps, len(self.keys))); self.wrench = np.zeros(6)
        self.reset()

    def reset(self):
        self.buffer[:] = 0.; self.at = 0
        self.mean = np.zeros(len(self.keys))
        self.peak_N = dict.fromkeys(self.sides, 0.); self.peak_part = dict.fromkeys(self.sides, None)

    def measure(self):
        d = self.d; now = np.zeros(len(self.keys)); n = d.ncon
        if n:
            geoms = d.contact.geom[:n]; links = self.link[geoms]
            for i in np.nonzero(((links >= 0).any(axis=1)) & (d.contact.dist[:n] <= 0))[0]:
                mj.mj_contactForce(self.m, d, int(i), self.wrench)
                f = float(self.wrench[0])
                if f > 0:
                    for k in links[i]:
                        if k >= 0:
                            now[k] += f
        self.buffer[self.at] = now; self.at = (self.at + 1) % self.steps
        self.mean = self.buffer.mean(axis=0)
        for s in self.sides:
            k = int(np.argmax(np.where(self.of_side[s], self.mean, -1.)))
            if self.mean[k] > self.peak_N[s]:
                self.peak_N[s] = float(self.mean[k]); self.peak_part[s] = self.keys[k][1]


class LabTask(InstrumentTask):
    """The instrument task with contact grading and a load limit on each robot link."""

    def reset(self, seed=0):
        out = super().reset(seed)
        relocate(self, placement(self.spec['asset'], self.name)['relocate'])
        return out

    def measure(self, cell):
        if cell.arms['left'].settling:
            return
        cell.tactile.measure(); cell.load.measure()
        for side, arm in cell.arms.items():
            arm.measure()                      # keeps pair forces, penetration and pad loads for the report
            arm.audit['unexpected'].clear()
            arm.audit['peak_force_N'] = cell.tactile.peak_N[side]          # largest single-step load (information)
            arm.audit['peak_mean_force_N'] = cell.load.peak_N[side]        # largest windowed mean (graded)
            if cell.force_limit_N is not None and cell.load.peak_N[side] > cell.force_limit_N:
                arm.failure = cell.failure = 'excess_force'

    def step(self, action=None, *, observe=True):
        if action:
            raise ValueError('These tasks accept only robot joint targets')
        return super().step({}, observe=observe)

    def metrics(self, capture=False):
        result = super().metrics(capture)
        cell = getattr(self.sim, 'cell', None)
        if cell is None or cell.asset not in CLEANROOM:
            return result
        if result['success']:
            self.event('work_complete')
            result['phase'] = 'Return both hands to rest'
        home = cell.hands_home()
        result['hands_home'] = bool(home)
        result['success'] = bool(result['success'] and home)
        if result['success']:
            self.event('hands_returned')
            result['phase'] = 'At rest'
        return result

    def update_cell(self, cell):
        d = self.sim.d
        if d.warning.number.any() or not (np.isfinite(d.qpos).all() and np.isfinite(d.qvel).all()):
            cell.failure = cell.failure or 'simulation_warning'
        cell.failure = cell.failure or self.failure
        cell.success = bool(self.success and not cell.failure)
        limit = cell.spec['seconds']
        cell.done = bool(cell.success or cell.failure or d.time >= limit - 1e-8)
        cell.metrics = dict(time_s=float(d.time), success=cell.success, failure=cell.failure, limit_s=limit,
                            instrument=self.result, events=list(self.events), hold=cell.hold.state())
        for side, arm in cell.arms.items():
            arm.done = cell.done
            arm.metrics = dict(peak_force_N=arm.audit['peak_force_N'], peak_mean_force_N=arm.audit.get('peak_mean_force_N', 0.),
                               failure=arm.failure)
            cell.metrics[side] = arm.metrics.copy()


class LabCell(DualCell):
    """Two arms on a floor stand. See the module text for the grading rules."""

    def __init__(self, task, seed=0, *, profile=DEFAULT_PROFILE, mounts=None, home=None, visual=False,
                 force_window_s=FORCE_WINDOW_S, servo_tuning=True, smooth=True, clear_m=CLEAR_M,
                 force_limit_N=FORCE_LIMIT_N, wrist_camera=None, room=None):
        if task.startswith('stand.'):
            _, profile, task = task.split('.', 2)
        self.spec = s = stand_spec(task, profile); self.asset = s['asset']
        self.room = room
        self.force_only = True                 # selects DualCell's 'grade by the workflow' branches
        self.user_home = home or {}
        self.clear_m = clear_m                 # None: the 'hand withdrawn' test of the runs before 2026-12-03
        self.force_limit_N = force_limit_N     # None: no limit on the load of a robot link (loads are still recorded)
        if set(self.user_home) - set(SIDES):
            raise ValueError('Unknown side')
        if room is None:
            locations = {k: mounting.parse_mount(v) for k, v in (mounts or {}).items()}
            xml, self.hardware = compose(s, locations, None, visual, servo_tuning=servo_tuning, wrist_camera=wrist_camera)
        else:
            from rooms.robot import at_station
            if room.name != self.asset:
                raise ValueError('Task and room instrument must match')
            _, xml, self.hardware, self.supports = at_station(
                room, profile, mounts or {}, visual, task_spec=s,
                wrist_camera=wrist_camera, servo_tuning=servo_tuning)
        from .scene import wrist_camera_choice
        self.wrist_camera = {hand: wrist_camera_choice(hand, wrist_camera) for hand in {h for _, h in s['robots'].values()}}
        self.xml = xml
        self.m = mj.MjModel.from_xml_string(xml)
        self.hold = None
        self.sim = LabSimulation(self.asset, fixtures=False, model=self.m)
        self.d = self.sim.d
        self.arms = {k: (SmoothSide if smooth else Side)(self.sim, k, v, self.hardware[k]) for k, v in assignments(s).items()}
        self.tcp_ids = {k: a.tcp for k, a in self.arms.items()}
        self.tcp = self.tcp_ids[s['primary']]
        for a in self.arms.values():
            a.target_geoms = set(range(self.m.ngeom))
        self.tactile = ForceMonitor(self)
        self.load = LinkLoad(self, force_window_s)
        self.workflow = LabTask(s['workflow'], fixtures=False, sim=self.sim)
        self.hold = RobotHold(self)
        self.sim.cell = self
        self.protected = np.array([self.m.body(b).name in ('chip','coupon','substrate','cassette_a','cassette_b')
                                   or self.m.body(b).name.startswith(('wafer_', 'tracer_'))
                                   for b in self.m.geom_bodyid])
        robot = set().union(*(a.robot_ids for a in self.arms.values()))
        self.robot_geoms = np.isin(np.arange(self.m.ngeom), list(robot))
        self.camera_geoms = np.zeros(self.m.ngeom, dtype=bool)
        if self.asset in CLEANROOM:
            self.camera_bodies = {self.m.body(side + '_wrist_camera').id: side for side in self.arms}
            self.camera_geoms = np.isin(self.m.geom_bodyid, list(self.camera_bodies))
        if self.protected.any():
            self.sim.solver_step = self.guarded_step
        self.reset(seed)
        if room is not None and profile == 'yam7-sharpa':
            from .task_camera import fit_furniture
            fit_furniture(self.m, self.d, {'items': self.supports})

    def guarded_step(self, m, d):
        # Contacts refer to the position before integration. Restore that
        # position and stop on this substep, even for the inactive hand.
        position = d.qpos.copy()
        mj.mj_step(m, d)
        contacts = d.contact
        a,b = contacts.geom.T
        touched = ((self.protected[a] & self.robot_geoms[b]) |
                   (self.protected[b] & self.robot_geoms[a])) & (contacts.dist <= 0)
        if touched.any():
            pair = contacts.geom[np.flatnonzero(touched)[0]]
            self.forbidden_pair = [m.geom(i).name for i in pair]
            self.failure = 'direct_sample_contact'
            d.qpos[:] = position
            d.qvel[:] = 0.
            mj.mj_forward(m,d)
            return False

    def reset(self, seed=0):
        self.shoulder_target = None
        self.forbidden_pair = None
        self.last_vacuum_reading = None
        self.hold.active and self.hold.reset()
        self.load.reset()
        for arm in self.arms.values():
            if isinstance(arm, SmoothSide):
                arm.still()
        self.rest_pose = {}
        obs = super().reset(seed)
        self.rest_pose = {side: self.d.qpos[a.arm].copy() for side,a in self.arms.items()}
        self.load.reset()                      # the settling half second does not count
        # The settling half second must not count as a grasp or a release.
        self.workflow.events.clear(); self.workflow.visited.clear()
        self.hold.active and self.hold.reset()
        self.update()
        return self.observe()

    def hands_home(self):
        """Compare measured arm and finger angles to this seed's settled pose."""
        if not self.rest_pose or self.sim.gripped:
            return False
        for side, arm in self.arms.items():
            error = np.abs(self.d.qpos[arm.arm]-self.rest_pose[side])
            if np.max(error[:7]) > .035 or np.max(error[7:],initial=0.) > .07:
                return False
            if np.max(np.abs(self.d.qvel[arm.v])) > .08:
                return False
        a,b = self.d.contact.geom.T
        external = self.robot_geoms[a] ^ self.robot_geoms[b]
        camera = self.camera_geoms[a] | self.camera_geoms[b]
        return not np.any(external & ~camera & (self.d.contact.dist <= 0))

    def read_vacuum(self):
        """Read the MLA panel without advancing the clock."""
        from mla_workflows import read_vacuum
        self.last_vacuum_reading = read_vacuum(self.workflow)
        return dict(self.last_vacuum_reading)

    def observe(self):
        obs = super().observe()
        if self.last_vacuum_reading is not None:
            obs['vacuum_gauge'] = dict(self.last_vacuum_reading)
        return obs

    def step(self, action):
        if isinstance(action, dict) and 'read_vacuum' in action:
            if self.done or len(action) != 1 or action['read_vacuum'] is not True:
                raise ValueError('Send read_vacuum alone during an active MLA episode')
            self.read_vacuum()
            action = {}
        return super().step(action)

    def update(self):
        super().update()
        self.aim_camera(self.shoulder_target)

    def aim_camera(self, label=None):
        """Select a shoulder target. None restores automatic task framing."""
        from .task_camera import aim, seeded_target
        active = aim(self.m, self.d, self.spec['workflow'], label or seeded_target(self.workflow))
        self.shoulder_target = label
        return active

    def camera(self, channel='camera', size=256):
        optics = self.sim.meta.get('microscope')
        if not optics:
            raise ValueError('No microscope here. Use robotics.workcells.sensors.RGBD for the robot cameras.')
        from imaging import MicroscopeCamera
        if size not in self._cameras:
            self._cameras[size] = MicroscopeCamera(
                self.asset, size=size, seed=self.seed,
                sensor_width_m=optics['field_m'] * optics['magnification'])
        return self._cameras[size].capture(self.sim, channel=channel)['rgb']

    def baseline(self):
        raise ValueError('No reference joint sequence: these tasks are for your policy.')


def evaluate(task, policy, *, seed=0, profile=DEFAULT_PROFILE, placement=None, rgbd=False, visual=False, record=None):
    """Run policy(obs) -> {'left': q, 'right': q} to the end of one episode and return the report.

    placement(task, seed) may return {'mounts': ..., 'home': ...} chosen before the episode,
    as in robotics.workcells.evaluate. Invalid setups count as failed trials.
    """
    from contextlib import nullcontext
    from pathlib import Path
    from ..workcells.sensors import RGBD
    try:
        setup = {} if placement is None else placement(task, seed)
        if not isinstance(setup, dict) or setup.keys() - {'mounts', 'home'}:
            raise ValueError('Placement may set mounts and home only')
        c = LabCell(task, seed, profile=profile, visual=visual, **setup)
    except (KeyError, TypeError, ValueError, OverflowError) as exc:
        if placement is None:
            raise
        return dict(task=task, seed=seed, success=False, failure='invalid_placement', reason=str(exc))
    report = dict(task=c.spec['id'], seed=seed, limit_s=c.spec['seconds'], mounts=c.mounts,
                  robots={k: [a.meta['arm'], a.meta['hand']] for k, a in c.arms.items()},
                  home={k: a.home.tolist() for k, a in c.arms.items()})
    data = []
    with RGBD(c) if rgbd else nullcontext() as sensor:
        while not c.done:
            obs = c.observe()
            if sensor:
                obs['rgbd'] = sensor.capture_all()
            action = policy(obs)
            if record:
                row = {'time_s': c.d.time, 'full_qpos': c.d.qpos.copy()}
                for k, a in c.arms.items():
                    row[k + '_action'] = np.array(action.get(k, a.target[:a.n]), copy=True)
                data.append(row)
            c.step(action)
    if record and data:
        folder = Path(record) / c.spec['id']; folder.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(folder / 'episode.npz', task=c.spec['id'], seed=seed, step_s=STEP,
                            **{key: np.array([r[key] for r in data]) for key in data[0]}, final_qpos=c.d.qpos, final_time_s=c.d.time)
    return dict(report, success=c.success, failure=c.failure, final=c.metrics, timeout=not (c.failure or c.success),
                audit={k: a.audit for k, a in c.arms.items()})
