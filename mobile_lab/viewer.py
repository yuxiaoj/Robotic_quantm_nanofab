"""Explore a graded mobile workcell with MuJoCo's Control sliders."""
import argparse
from collections import deque
from copy import copy
import json
import math
import time

import glfw
import mujoco as mj
import mujoco.viewer

from .cell import Cell, MODULES, author, build
from .handling.forces import HandLoads


BASE = {
    glfw.KEY_UP: (0, 180, 0), glfw.KEY_DOWN: (0, -180, 0),
    glfw.KEY_LEFT: (-180, 0, 0), glfw.KEY_RIGHT: (180, 0, 0),
    glfw.KEY_MINUS: (0, 0, 15), glfw.KEY_EQUAL: (0, 0, -15),
    glfw.KEY_PERIOD: (0, 0, 0),
}


def viewer_cell(task, seed):
    """Shorten labels so each slider fits MuJoCo's Control panel."""
    scene = build(task, seed)
    root, _, hardware = scene
    for side, meta in hardware.items():
        for group in ("arm_actuators", "hand_actuators"):
            for i, name in enumerate(meta[group]):
                if group == "arm_actuators":
                    label = f"joint{i+1}"
                else:
                    digit, joint = name.split("_", 1)
                    label = digit[0].upper() + "_" + joint.replace("_FE", "f").replace("_AA", "a")
                node = root.find(f"actuator/*[@name='{side}_{name}']")
                node.set("name", f"{side}_{label}")
                meta[group][i] = label
    return Cell(task, seed, scene=scene)


def controls(cell):
    # The simulator adds gravity compensation to its controls. Give the
    # viewer its own slider ranges so it edits the angle targets directly.
    model = copy(cell.m)
    model.jnt_group[:] = 5
    model.actuator_group[:] = 5
    for arm in cell.arms.values():
        ids = arm.drives
        model.actuator_group[ids] = 0
        model.actuator_ctrllimited[ids] = 1
        model.actuator_ctrlrange[ids] = arm.limits[arm.map]
    data = mj.MjData(model)
    sync_pose(cell, model, data)
    for arm in cell.arms.values():
        data.ctrl[arm.drives] = arm.target[arm.map]
    return model, data


def sync_pose(cell, model, data):
    model.body("gimbal").quat[:] = cell.m.body("gimbal").quat
    model.cam_fovy[:] = cell.m.cam_fovy
    model.geom_pos[:] = cell.m.geom_pos
    model.geom_size[:] = cell.m.geom_size
    model.geom_rgba[:] = cell.m.geom_rgba
    model.mat_rgba[:] = cell.m.mat_rgba
    data.time = cell.d.time
    data.qpos[:] = cell.d.qpos
    data.qvel[:] = cell.d.qvel
    mj.mj_kinematics(model, data)
    mj.mj_camlight(model, data)


def advance(cell, data):
    # The passive viewer writes mouse perturbations into its display copy.
    # Apply the force to the actual solver before synchronizing the pose.
    cell.d.xfrc_applied[:] = data.xfrc_applied
    commands = {}
    for side, arm in cell.arms.items():
        target = arm.target.copy()
        target[arm.map] = data.ctrl[arm.drives]
        commands[side] = target
    cell.step(commands)
    cell.refresh()


def overview(cell):
    """Place the eye towards the centre of the room, inside the walls."""
    x, y, yaw = cell.base.pose()
    center = (x-.26*math.sin(yaw), y+.26*math.cos(yaw), .85)
    azimuth = 90 + math.degrees(yaw) + (42 if x*math.cos(yaw)<0 else -42)
    return center, azimuth, -26, 2.75


def camera(viewer, cell, name):
    with viewer.lock():
        cam = viewer.cam
        if name:
            cam.type = mj.mjtCamera.mjCAMERA_FIXED
            cam.fixedcamid = cell.m.camera(name).id
        else:
            cam.type = mj.mjtCamera.mjCAMERA_FREE
            cam.lookat[:], cam.azimuth, cam.elevation, cam.distance = overview(cell)


def show(task, seed):
    while True:
        cell = viewer_cell(task, seed)
        tool_loads = HandLoads(cell)
        model, data = controls(cell)
        print(author(task).GOALS[task], flush=True)
        cameras = [None, "overhead"] + [
            model.camera(i).name for i in range(model.ncam)
            if model.camera(i).name.startswith(("left", "right", "scope/"))
        ]
        keys = deque()
        reset = running = False
        current = 0
        with mj.viewer.launch_passive(model, data, key_callback=keys.append,
                                      show_left_ui=False, show_right_ui=True) as view:
            with view.lock():
                view.opt.sitegroup[:] = 0
                view.opt.geomgroup[3:] = 0
                view.opt.actuatorgroup[5] = 0
            camera(view, cell, None)
            # Repeated set_texts calls can block the key callback with the
            # Python lock held when the graphics thread falls behind (3.3.7).
            view.set_texts((mj.mjtFont.mjFONT_NORMAL, mj.mjtGridPos.mjGRID_TOPLEFT,
                            f"{task}    Seed {seed}\n"
                            "Space play/pause    Control panel for joints\n"
                            "Arrows move    - / = turn    Period brakes\n"
                            "Home camera    Enter grade and forces    Backspace reset", ""))
            print("Paused. Press Space to start.", flush=True)
            while view.is_running() and not reset:
                start = time.monotonic()
                while keys:
                    key = keys.popleft()
                    if key == glfw.KEY_BACKSPACE:
                        reset = True
                    elif key == glfw.KEY_HOME:
                        current = (current+1) % len(cameras)
                        camera(view, cell, cameras[current])
                    elif key == glfw.KEY_ENTER:
                        tool_loads.sample()
                        print(json.dumps(dict(grade=cell.score(), instruments=cell.display(),
                                              tweezers=tool_loads.read()), indent=2))
                    elif key == glfw.KEY_SPACE and not cell.done:
                        running = not running
                        print("Running" if running else "Paused", f"at {cell.d.time:.2f} s", flush=True)
                    elif key in BASE:
                        cell.base.command(*BASE[key])
                if running and not reset:
                    advance(cell, data)
                    if cell.done:
                        running = False
                        print(json.dumps(cell.score(), indent=2))
                sync_pose(cell, model, data)
                view.sync()
                time.sleep(max(0., .02 - (time.monotonic()-start)))
        if not reset:
            return


if __name__ == "__main__":
    from physical_em import FAMILIES
    goals = sorted({task for key in (*MODULES, *FAMILIES) for task in author(key).GOALS})
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=goals, nargs="?", default="tweezer.transfer")
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    show(args.task, args.seed)
