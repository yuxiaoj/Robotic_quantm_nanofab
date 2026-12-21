"""YAM-7 Duo: position servos and RGB-D. IK is opt-in for legacy replays."""
import math

import mujoco as mj
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

from robotics.workcells.sensors import RGBD
from robotics.workcells import d415


SIDES = ("left", "right")
DIGITS = ("thumb", "index", "middle", "ring", "pinky")
POINTS = ("tcp", "wrist", *DIGITS, "pinch")
WIDTH, HEIGHT = 960, 540
STEP = .02

_vector = {"type": "array", "items": {"type": "number"}, "minItems": 3, "maxItems": 3}
_arm_schema = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "joints": {
            "type": "array", "maxItems": 29,
            "description": "Pairs [joint index 0..28, absolute angle in radians].",
            "items": {"type": "array", "items": {"type": "number"}, "minItems": 2, "maxItems": 2},
        },
        "point": {"type": "string", "enum": list(POINTS)},
        "delta_mm": _vector,
        "rot_deg": _vector,
        "free": {"type": "boolean", "description": "Let wrist orientation vary for position IK."},
    },
}
action_schema = {
    "type": "object", "additionalProperties": False, "required": ["seconds"],
    "properties": {
        "seconds": {"type": "number", "minimum": STEP, "maximum": 5},
        "left": _arm_schema, "right": _arm_schema,
    },
}


class InvalidMove(ValueError):
    """Public input error based only on the robot request or its kinematics."""

def number(x, lo, hi):
    if type(x) not in (float, int) or not lo <= x <= hi:
        raise InvalidMove(f"Expected a number between {lo} and {hi}")
    return float(x)


def vector(commands, key, limit):
    value = commands.get(key, [0, 0, 0])
    if not isinstance(value, list) or len(value) != 3:
        raise InvalidMove(f"{key} needs three numbers")
    return np.array([number(x, -limit, limit) for x in value])


def rounded(data, places=5):
    return (np.round(data, places) + 0.).tolist()


class Robot:
    def __init__(self, cell, renderer="native", *, legacy_ik=False):
        self.cell = cell
        m = cell.m
        self.cams = {"overhead": m.camera("overhead").id}
        self.hands, self.pads = {}, {}
        for side in SIDES:
            a = cell.arms[side]
            if a.meta["arm"] != "yam7" or a.n != {"sharpa":29, "wuji":27}.get(a.meta["hand"]):
                raise ValueError("Expected YAM-7 Duo with Sharpa or Wuji hands")
            self.cams[side + "_wrist"] = m.camera(side + "_wrist_cam").id
            self.hands[side] = m.body(side + "_hand").id
            self.pads[side] = {digit: m.geom(f"{side}_pad_{digit}").id for digit in DIGITS}
        if not np.any((m.geom_group == 2) & (m.geom_type == mj.mjtGeom.mjGEOM_MESH)):
            raise ValueError("Use visual=True for camera observations")
        if any(m.cam_fovy[i] != d415.FOV for i in self.cams.values()):
            raise ValueError("Expected calibrated D415 cameras")
        self.live = renderer != 'native'
        if renderer == 'deferred':
            self.renderer = None  # render frozen poses outside the clock process
        elif renderer == 'live':
            from webcam import WebCamera
            self.renderer = WebCamera(cell, WIDTH, HEIGHT)
        elif renderer == 'native':
            self.renderer = RGBD(cell, width=WIDTH, height=HEIGHT)
        else:
            raise ValueError("Select live, deferred or native")
        self.legacy_ik = legacy_ik
        self.scratch = mj.MjData(m) if legacy_ik else None

    def close(self):
        if self.renderer:
            self.renderer.close()

    def manual(self, *, live=False):
        a = self.cell.arms["right"]
        joints = "; ".join(f"{i} {name.removeprefix('right_')} [{lo:.3f},{hi:.3f}]"
                           for i, (name, (lo, hi)) in enumerate(zip(a.names, a.limits)))
        intro = (
            "World frame (mm): +x right, +y away from the robot, +z up. "
            "The shared overhead camera looks forward and down from above the shoulders. "
            "Each hand_R maps local vectors to world (columns = hand axes); "
            "+X out of palm, +Z along extended fingers. wrist is hand origin, tcp fixed "
            "at [45,0,145] in hand, digit points are pad centers, pinch is thumb/index "
            "midpoint. Camera R columns = image right, down, forward. Pixel (u,v) "
            "ray = p_mm + depth_mm * R @ [(u-cx)/f,(v-cy)/f,1]. "
            f"Images {WIDTH}x{HEIGHT}; (cx,cy)=({(WIDTH-1)/2},{(HEIGHT-1)/2}); f in pixels.\n"
        )
        limits = "Joint indices and limits in radians, both sides: " + joints
        if live:
            return (intro + "q_rad and v_rad_s are measured angles and velocities. "
                    "target_rad is the current joint command. Both sides can move together. "
                    "Use absolute joint angles in radians: indices 0–6 are the arm, "
                    "7 onward the hand. Omitted joints keep their targets; joint limits clip. "
                    "The controller ramps the arm and hand toward the targets.\n" + limits)
        intro += (
            "Each action advances seconds (0.02–5, rounded to 20 ms). Both sides can "
            "move together. q_rad and v_rad_s are measured. Servos approach target_rad "
            "at up to 1 rad/s; omissions hold previous targets, including unfinished "
            "moves. Set sparse absolute joints by [index,radians]. Limits clip.\n"
        )
        if not self.legacy_ik:
            return (intro + "Only joint targets are accepted. You must calculate any "
                    "inverse kinematics yourself. Indices 0–6 are the arm, 7 onward the hand.\n"
                    "The arm ramps joint speeds up and down together. Short moves can end "
                    "before the measured angles settle; check q_rad and v_rad_s. To continue "
                    'toward the same targets, send {"seconds":0.5} and optionally repeat speed.\n'
                    'Example: {"seconds":0.5,"left":{"joints":[[0,0.4]]},'
                    '"right":{"joints":[[14,0.3]]}}.\n' + limits)
        return intro + (
            "Alternatively use IK on either side: delta_mm shifts the named point "
            "(default tcp) from its measured position in world axes. rot_deg is a "
            "world rotation vector (axis times angle in degrees, right-hand rule), "
            "applied to the measured hand orientation. Omitted rotation holds orientation; "
            "free:true lets orientation vary instead. IK sets only arm joints 0–6; "
            "you can include finger targets 7–28, which IK assumes at the endpoint. "
            "IK approximates a joint-space endpoint, not a straight or collision-free path. "
            "Recheck measured pose after motion.\n"
            'Example: {"seconds":0.5,"left":{"point":"index","delta_mm":[0,0,15]},'
            '"right":{"joints":[[14,0.3]]}}.\n'
        ) + limits

    def _position(self, d, side, point):
        if point == "tcp":
            return d.site_xpos[self.cell.arms[side].tcp]
        if point == "wrist":
            return d.xpos[self.hands[side]]
        pads = self.pads[side]
        if point == "pinch":
            return (d.geom_xpos[pads["thumb"]] + d.geom_xpos[pads["index"]]) / 2
        return d.geom_xpos[pads[point]]

    def state(self):
        """Allowlisted proprioception and camera calibration, no instrument data."""
        m, d = self.cell.m, self.cell.d
        obs = {"time_s": round(float(d.time), 3), "cameras": {}}
        for side in SIDES:
            a = self.cell.arms[side]
            obs[side] = {
                "q_rad": rounded(d.qpos[a.arm]),
                "v_rad_s": rounded(d.qvel[a.v]),
                "target_rad": rounded(a.target),
                "hand_R": rounded(d.xmat[self.hands[side]].reshape(3, 3)),
                "points_mm": {p: rounded(1000 * self._position(d, side, p), 2) for p in POINTS},
            }
        for name, camera in self.cams.items():
            obs["cameras"][name] = {
                "p_mm": rounded(1000 * d.cam_xpos[camera], 2),
                "R": rounded(d.cam_xmat[camera].reshape(3, 3) * [1, -1, -1]),
                "f": round(.5 * HEIGHT / math.tan(math.radians(m.cam_fovy[camera]) / 2), 3),
            }
        return obs

    def observe(self):
        """Calibrated RGB, restricted D415 depth and robot FK from one tick."""
        obs = self.state()
        rgb, depth = {}, {}
        if self.live:
            rgb, depth = self.renderer.capture(obs)
        else:
            for name in self.cams:
                image = self.renderer.capture(name)
                rgb[name], depth[name] = image["rgb"], image["depth_m"]
        return obs, rgb, depth

    def _ik(self, side, commands, target):
        point = commands.get("point", "tcp")
        free = commands.get("free", False)
        if point not in POINTS or type(free) is not bool or (free and "rot_deg" in commands):
            raise InvalidMove("Choose a valid point; free:true cannot have rot_deg")
        delta = vector(commands, "delta_mm", 1500) * .001
        turn = Rotation.from_rotvec(vector(commands, "rot_deg", 360), degrees=True)
        m, d = self.cell.m, self.cell.d
        a, hand = self.cell.arms[side], self.hands[side]
        goal = self._position(d, side, point) + delta
        orient = turn.as_matrix() @ d.xmat[hand].reshape(3, 3)
        ids = a.arm[:7]
        initial = np.clip(d.qpos[ids], *a.limits[:7].T)
        # Only hand targets and arm angles enter the scratch kinematics.
        # Do not copy scene qpos, query contacts or roll out candidate actions.
        test = self.scratch
        test.qpos[a.arm[7:]] = target[7:]

        def residual(q):
            test.qpos[ids] = q
            mj.mj_kinematics(m, test)
            angular = Rotation.from_matrix(test.xmat[hand].reshape(3, 3) @ orient.T).as_rotvec()
            return np.concatenate((self._position(test, side, point) - goal,
                                   (.002 if free else .15) * angular, .002 * (q - initial)))

        fit = least_squares(residual, initial, bounds=a.limits[:7].T, max_nfev=85, gtol=1e-10)
        if np.linalg.norm(fit.fun[:3]) > .001 or (not free and np.linalg.norm(fit.fun[3:6]) > .003):
            raise InvalidMove(f"{side}: IK could not reach that pose. Try a smaller move or free:true.")
        target[:7] = fit.x

    def _targets(self, side, commands):
        allowed = _arm_schema["properties"].keys() if self.legacy_ik else {"joints"}
        if not isinstance(commands, dict) or set(commands) - allowed:
            raise InvalidMove(f"{side}: unknown command")
        arm = self.cell.arms[side]
        target = arm.target.copy()
        ik = "delta_mm" in commands or "rot_deg" in commands
        if not ik and ("point" in commands or "free" in commands):
            raise InvalidMove("point and free require delta_mm or rot_deg")
        pairs = commands.get("joints", [])
        if not isinstance(pairs, list) or len(pairs) > arm.n:
            raise InvalidMove("Expected a list of joint index/angle pairs")
        seen = set()
        for pair in pairs:
            if not isinstance(pair, list) or len(pair) != 2:
                raise InvalidMove("Expected [index, angle]")
            index, value = pair
            if type(index) is not int or not 0 <= index < arm.n or index in seen:
                raise InvalidMove(f"Use unique integer joint indices 0 to {arm.n-1}")
            if ik and index < 7:
                raise InvalidMove("Use IK or arm joint targets, not both")
            seen.add(index)
            target[index] = np.clip(number(value, -10., 10.), *arm.limits[index])
        if ik:
            self._ik(side, commands, target)
        return target

    def action(self, request, *, speed=1.):
        if not isinstance(request, dict) or set(request) - action_schema["properties"].keys():
            raise InvalidMove("Expected seconds and optional left and right commands")
        speed = number(speed, .001, 1.)
        ticks = round(number(request.get("seconds"), STEP, 5) / STEP)
        targets = {side: self._targets(side, request[side]) for side in SIDES if side in request}
        if getattr(self.cell, "tactile", None) is not None:
            self.cell.tactile.begin_move()
        done = 0
        rates = {s:a.maxstep for s,a in self.cell.arms.items()}
        try:
            for s, a in self.cell.arms.items():
                a.maxstep = rates[s]*speed
            while done < ticks and not self.cell.done:
                self.cell.step(targets if done == 0 else {})
                done += 1
        finally:
            for s, a in self.cell.arms.items():
                a.maxstep = rates[s]
        return done
