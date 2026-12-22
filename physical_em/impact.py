"""Time-resolved impacts for loose pieces in the TEM and SEM rooms."""
import math

import mujoco as mj
import numpy as np


TIME_CONSTANT = .00005
MAX_TRAVEL = .00004
WORKTOP_SPEED = .30


class FloorStep:
    """Resolve a loose part's impact while retaining the 1 ms control clock.

    Use both translation and spin to bound travel near the floor. On the
    preparation table require a free fall and a fast first strike. Substeps
    run the full MuJoCo model under the current actuator commands.
    """

    def __init__(self, m, d, step):
        self.enabled = True
        self.step = step
        self.floor = m.geom("epoxy_floor").id
        free = m.jnt_bodyid[m.jnt_type == mj.mjtJoint.mjJNT_FREE]
        pieces = [b for b in free if m.body(int(b)).name.startswith(("st/", "dt/", "prep/", "driver/"))]
        roots = m.body_rootid[m.geom_bodyid]
        floor_mask = ((m.geom_contype[self.floor] & m.geom_conaffinity) |
                      (m.geom_conaffinity[self.floor] & m.geom_contype))
        self.part = np.isin(roots, pieces) & (floor_mask != 0)
        self.geoms = np.flatnonzero(self.part)
        self.body = m.geom_bodyid[self.geoms]
        self.root = roots[self.geoms]
        self.radius = m.geom_rbound[self.geoms]
        # Reject distant parts by body, before examining their collision shapes.
        self.bodies = np.unique(self.body)
        reach = np.linalg.norm(m.geom_pos[self.geoms], axis=1) + self.radius
        self.reach = np.array([reach[self.body == b].max() for b in self.bodies])
        self.worktop = mj.mj_name2id(m, mj.mjtObj.mjOBJ_GEOM, "prep/worktop")
        self.pieces = np.unique(self.root)
        self.owners = roots
        self.struck = set()
        self.incoming = set()

    @property
    def retries(self):
        return self.step.retries

    def travel(self, m, d):
        """Upper bound on vertical motion of points on each collision shape."""
        p = d.geom_xpos[self.geoms]
        com = d.subtree_com[self.root]
        wx, wy, _, _, _, vz = d.cvel[self.body].T
        vz = vz + wx * (p[:, 1] - com[:, 1]) - wy * (p[:, 0] - com[:, 0])
        return m.opt.timestep * (abs(vz) + self.radius * np.hypot(wx, wy))

    def floor_travel(self, m, d):
        height = d.geom_xpos[self.floor, 2]
        if np.all(d.xpos[self.bodies, 2] > self.reach + height + .10):
            return -1.
        clearance = d.geom_xpos[self.geoms, 2] - self.radius - height
        travel = self.travel(m, d)
        # Transforms may lag one integration step. Include a gravity margin.
        near = clearance < 2 * travel + .0002
        return travel[near].max(initial=-1.)

    def point_speed(self, m, d, geom, point):
        """Downward speed of a point in world coordinates on a moving geom."""
        body = m.geom_bodyid[geom]
        dx, dy, _ = point - d.subtree_com[self.owners[geom]]
        wx, wy, _, _, _, vz = d.cvel[body]
        return -(vz + wx * dy - wy * dx)

    def worktop_travel(self, m, d):
        """Look ahead for a freely falling part landing on the top surface."""
        self.incoming.clear()
        table = self.worktop
        if table < 0:
            return -1.
        falling = self.pieces[d.cvel[self.pieces, 5] < -WORKTOP_SPEED]
        if not len(falling) and not self.struck:
            return -1.
        travel = self.travel(m, d)
        height = d.geom_xpos[table, 2] + m.geom_size[table, 2]
        geom_pos = d.geom_xpos[self.geoms]
        gaps = np.abs(geom_pos[:, 2] - height) - self.radius
        contacts = d.contact.geom[d.contact.dist <= 0]
        owners = self.owners[contacts]
        segment = np.empty(6)
        maximum = -1.
        for root in self.struck.union(falling):
            # Let the part rebound from a fixed tool rest during a strike.
            # Contact with a moving body can constrain the part during handling.
            other = contacts[(owners == root).sum(axis=1) == 1]
            touched = other[self.owners[other] != root]
            held = (m.body_weldid[m.geom_bodyid[touched]] != 0).any()
            mask = self.root == root
            motion = travel[mask].max()
            # Follow subsequent rebounds until the part settles or another
            # body takes it up. A loaded worktop contact below 5 mm/s is quiet.
            if held or (len(touched) and motion <= .005 * m.opt.timestep):
                self.struck.discard(root)
                continue
            if root not in self.struck and len(touched):
                continue
            limit = 2 * motion + .0002
            candidates = self.geoms[mask & (gaps < limit)]
            for geom in candidates:
                gap = mj.mj_geomDistance(m, d, table, int(geom), limit, segment)
                if gap >= limit or abs(segment[2] - height) > .0002:
                    continue
                if root in self.struck or self.point_speed(m, d, geom, segment[3:]) > WORKTOP_SPEED:
                    self.incoming.add(root)
                    maximum = max(maximum, motion)
                    break
        return maximum

    def count(self, m, d):
        travel = max(self.floor_travel(m, d), self.worktop_travel(m, d))
        if travel < 0:
            return 0
        return min(1000, max(1, math.ceil(travel / MAX_TRAVEL)))

    def respond(self, m, d):
        c = d.contact
        a, b = c.geom.T
        hit = (a == self.floor) & self.part[b]
        if self.incoming:
            indices = np.flatnonzero(((a == self.worktop) | (b == self.worktop)) & (c.dist <= 0))
            g = np.where(a[indices] == self.worktop, b[indices], a[indices])
            roots = self.owners[g]
            for i, geom, root in zip(indices, g, roots):
                if (root in self.incoming and root not in self.struck and
                        self.point_speed(m, d, geom, c.pos[i]) > WORKTOP_SPEED):
                    self.struck.add(root)
            hit[indices] = np.isin(roots, list(self.struck))
        if not hit.any():
            return
        # Preserve the elliptic cone, impedance and friction relaxation time.
        default = hit & np.all(c.solreffriction == 0, axis=1)
        c.solreffriction[default] = c.solref[default]
        c.solref[hit] = TIME_CONSTANT, 1.
        # Rebuild the contact coefficients and reference accelerations before
        # mj_step2. MuJoCo's refsafe limit still applies at low speed.
        mj.mj_makeConstraint(m, d)
        mj.mj_island(m, d)
        mj.mj_projectConstraint(m, d)
        mj.mj_referenceConstraint(m, d)

    def substep(self, m, d):
        if self.step is mj.mj_step:
            mj.mj_step1(m, d)
            self.respond(m, d)
            mj.mj_step2(m, d)
        else:
            return self.step(m, d, before_solve=self.respond)

    def __call__(self, m, d):
        if not self.enabled:
            return self.step(m, d)
        active = self.struck.copy()
        n = self.count(m, d)
        if not n:
            failure = self.step(m, d)
            if active and (failure or d.warning.number.any()):
                self.struck = active
            return failure
        dt, start = m.opt.timestep, d.time
        try:
            m.opt.timestep = dt / n
            for _ in range(n):
                failure = self.substep(m, d)
                if failure or d.warning.number.any():
                    self.struck = active
                    return failure or "numerical_interruption"
            d.time = start + dt
        finally:
            m.opt.timestep = dt
