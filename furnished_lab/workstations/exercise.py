"""Force-driven equipment inspection, independent of the robot's task score."""
import math

import mujoco as mj
import numpy as np

from mobile_lab.process_demo import shot
from rooms.scene import rotation
from .console import FAB, LAB


def load(data, equality):
    """Magnitude of the socket's three linear constraint forces, in N."""
    active = (data.efc_type == mj.mjtConstraint.mjCNSTR_EQUALITY) & (data.efc_id == equality)
    linear = data.efc_force[active][:3]
    # Sleeping islands omit their constraints from the solve.
    return round(float(np.linalg.norm(linear)), 4) if len(linear) else None


def exercise(cell):
    """Pull the keyboard, then lift and drop its lead. Sample at 50 Hz.

    The virtual grip applies a spring-damper force at the chosen body's
    centre of mass. Keyboard travel is COM displacement. Slack is the
    difference between the jacket length and the distance between boots.
    """
    pos,yaw = FAB if cell.task.startswith("fab.") else LAB
    axes = rotation(yaw)
    m,d = cell.m,cell.d
    cord = "scene/computer/usb/"
    keyboard = m.body("scene/computer/keyboard").id
    loop = m.body(cord+"wire/5").id
    socket = m.equality(cord+"end").id
    jacket = sum(2*m.geom_size[i,1] for i in range(m.ngeom)
                 if m.geom(i).name.startswith(cord+"wire/"))
    cell.refresh()
    key_start = d.xipos[keyboard].copy()
    loop_z = d.xipos[loop,2]

    def frame(phase, force, camera):
        cell.refresh()
        span = np.linalg.norm(d.site(cord+"end").xpos-d.site(cord+"start").xpos)
        travel = np.linalg.norm(d.xipos[keyboard]-key_start)
        metrics = dict(phase=phase, force_N=round(float(np.linalg.norm(force)), 4),
                       keyboard_travel_mm=round(float(1000*travel), 2),
                       lift_mm=round(float(1000*(d.xipos[loop,2]-loop_z)), 2),
                       plug_load_N=load(d,socket), slack_mm=round(float(1000*(jacket-span)), 2))
        return dict(cell.frame(), metrics=metrics, view=dict(camera,hide_robot=True))

    desk = shot("Slide the keyboard", axes@(.034,-.602,.464)+pos, axes@(-.021,-.143,.017)+pos,34)
    lift = shot("Lift and release the USB lead", axes@(-.141,-.410,.214)+pos,
                axes@(-.055,-.064,.055)+pos,29)
    yield frame("At rest", 0, desk)
    for body, motion, travel, stiffness, damping, ramp, hold, pause, camera in (
            (keyboard, "keyboard", -.095*axes[:,1], 327.,18.,35,12,8,desk),
            (loop, "USB lead", np.array([0,0,.132]), 4.,.12,30,14,32,lift)):
        home = d.xipos[body].copy()
        previous = home
        for i in range(ramp+hold):
            fraction = min(1., (i+1)/ramp)
            target = home + travel*(.5-.5*math.cos(math.pi*fraction))
            here = d.xipos[body].copy()
            force = stiffness*(target-here) - damping*(here-previous)/.02
            previous = here
            if body == keyboard:
                force[2] = 0.
            d.xfrc_applied[body,:3] += force
            try:
                cell.step({})
            finally:
                d.xfrc_applied[body,:3] -= force
            verb = "Hold " if i >= ramp else ("Pull " if body == keyboard else "Lift ")
            yield frame(verb+motion, force, camera)
        for i in range(pause):
            cell.step({})
            yield frame("Release "+motion, 0, camera)
