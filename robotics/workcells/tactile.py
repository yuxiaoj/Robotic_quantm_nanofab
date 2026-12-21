"""Ideal force sensors for a MuJoCo workcell, calibrated in N and pad-local mm.

The monitor reads contact constraints without querying the task or changing
the dynamics. These are virtual sensors, not a model of either hand's taxels.
"""
import mujoco as mj
import numpy as np

DIGITS = ("thumb", "index", "middle", "ring", "pinky")
_YAM = {"adapter", "hand", "wrist_camera", *(f"link{k}" for k in range(8))}
_PARTS = {
    "wuji": _YAM | {f"finger{d}_link{k}" for d in range(1,6) for k in range(1,5)},
    "sharpa": _YAM | {"thumb_CMC_VL","thumb_MC","thumb_MCP_VL","thumb_PP","thumb_DP","pinky_MC"}
                   | {f"{d}_{k}" for d in DIGITS[1:] for k in ("MCP_VL","PP","MP","DP")},
}


def valid_part(hand, name):
    """Offline check for YAM-7 robot labels. Live checks can use parts[side]."""
    return hand in _PARTS and (name is None or (isinstance(name,str) and name in _PARTS[hand]))


class ForceMonitor:
    """Read once per physics substep. peak_N is the episode maximum for scoring."""
    def __init__(self, cell):
        self.m, self.d = cell.m, cell.d
        self.parts, self.links, self.pads, self.hands = {}, {}, {}, {}
        for side,arm in cell.arms.items():
            parts = set()
            for g in arm.robot_ids:
                name = self.m.body(int(self.m.geom_bodyid[g])).name
                if not name.startswith(side+"_"):
                    raise ValueError("Expected a robot link belonging to "+side)
                part = name[len(side)+1:]
                self.links[g] = (side,part)
                parts.add(part)
            self.parts[side] = frozenset(parts)
            kind = arm.meta["hand"]
            if kind not in ("sharpa","wuji"):
                continue  # Other grippers still report per-link loads.
            self.hands[side] = self.m.body(side+"_hand").id
            # Use the distal link axes, not the principal inertia axes chosen
            # when MuJoCo compiles a mesh. +Z distal, +X flexion side, +Y
            # completes the right-handed frame. Origin = measured pad center.
            s = -1 if side=="right" else 1
            axes = np.array([[0,0,1],[s,0,0],[0,s,0]]) if kind=="sharpa" else np.eye(3)
            for digit in DIGITS:
                g = self.m.geom(side+"_pad_"+digit).id
                if g not in arm.pad_ids or g not in arm.robot_ids:
                    raise ValueError("Expected an instrumented robot pad")
                self.pads[g] = (side,digit,axes)
        self.is_robot = np.zeros(self.m.ngeom, dtype=bool)
        self.is_robot[list(self.links)] = True
        self.wrench = np.zeros(6)
        self.reset()

    def reset(self):
        """Call at episode start, after settling."""
        self.peak_N = dict.fromkeys(self.parts,0.)
        self.begin_move()

    def begin_move(self):
        """Start an accepted timed command. Read-only queries do not reset peaks."""
        self.current = dict.fromkeys(self.parts,0.)
        self.peak = self.current.copy()
        self.peak_part = dict.fromkeys(self.parts,None)
        self.pad_current = {}
        self.pad_peak = {}

    def measure(self):
        """Sum normal loads per link; share this tick's contacts with the arm audits."""
        loads, pads = {}, {}
        d = self.d
        contacts = d.contact
        indices = np.flatnonzero(self.is_robot[contacts.geom1] | self.is_robot[contacts.geom2])
        robot = [(int(i),contacts[i]) for i in indices]
        for i,c in robot:
            g1,g2 = c.geom1,c.geom2
            if c.dist>0:continue
            mj.mj_contactForce(self.m,d,i,self.wrench)
            n = float(self.wrench[0])
            if not np.isfinite(n):
                raise RuntimeError("Nonfinite robot contact force")
            if n <= 0:continue
            # Contact frame rows are directions in world coordinates.
            # MuJoCo's positive normal pushes geom2 away from geom1.
            for g,sign in ((g1,-1),(g2,1)):
                link = self.links.get(g)
                if link is None:continue
                loads[link] = loads.get(link,0.)+n
                if g not in self.pads:continue
                if g not in pads:pads[g] = np.zeros(10)
                p = pads[g]
                frame = c.frame.reshape(3,3)
                p[0] += n
                p[1:4] += sign * (self.wrench[:3] @ frame)
                p[4:7] += sign * (self.wrench[1:3] @ frame[1:])
                # pos is the midpoint. Project back to the robot-side surface.
                offset = (c.pos-d.geom_xpos[g]) + sign*.5*c.dist*frame[0]
                p[7:] += n*offset
        self.current = dict.fromkeys(self.parts,0.)
        for (side,part),load in loads.items():
            self.current[side] = max(self.current[side],load)
            if load > self.peak[side]:
                self.peak[side],self.peak_part[side] = load,part
                self.peak_N[side] = max(self.peak_N[side],load)
        self.pad_current = {}
        for g,p in pads.items():
            side,_,axes = self.pads[g]
            rot = d.xmat[self.m.geom_bodyid[g]].reshape(3,3) @ axes
            self.pad_current[g] = (float(p[0]),p[1:4] @ rot,p[4:7] @ rot,1000*p[7:] @ rot/p[0])
            self.pad_peak[g] = max(self.pad_peak.get(g,0.),float(p[0]))
        return robot

    def observe(self, side):
        """Only own loads and sensor-local readings. No counterpart or task state."""
        readings = {}
        for g,peak in self.pad_peak.items():
            owner,digit,axes = self.pads[g]
            if owner!=side:continue
            tip = self.d.xmat[self.m.geom_bodyid[g]].reshape(3,3)
            palm = self.d.xmat[self.hands[side]].reshape(3,3)
            normal,force,shear,center = self.pad_current.get(g,(0.,np.zeros(3),np.zeros(3),None))
            readings[digit] = dict(normal_N=normal,peak_N=peak,force_N=force.round(3).tolist(),
                                   shear_N=shear.round(3).tolist(),
                                   center_mm=None if center is None else center.round(2).tolist(),
                                   R_hand=(palm.T @ tip @ axes).round(5).tolist())
        return dict(normal_N=self.current[side],peak_N=self.peak[side],
                    peak_part=self.peak_part[side],pads=readings)

    @staticmethod
    def manual():
        return (
            "Simulated tactile readings per side: normal_N is the largest compressive load "
            "on any one robot link at the latest physics tick. Sum the normal forces of all "
            "contacts on that link (including self-contact); different fingers never add. "
            "peak_N is the maximum over the whole last timed command, sampled every 1 ms; "
            "peak_part names your link. This is the 35 N limit. "
            "pads lists only digits loaded during that command. Pad normal_N and peak_N "
            "cover just that pad. force_N = current net force on the pad, shear_N = net "
            "friction force, center_mm = normal-load weighted contact center relative to "
            "the pad center (null when unloaded). Vectors are in local pad axes (+Z distal, "
            "+X flexion side); R_hand maps them to the hand frame. These are simulated "
            "loads and centroids, not measured hardware pressure maps.\n"
        )
