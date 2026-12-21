"""Pressure, brake and spring-point contacts of the manual probe station."""
from math import exp, hypot, pi

import mujoco as mj
import numpy as np

from .station import APERTURE, CHIP_SIZE, NUMBERS, PAD_OFFSET, PAD_WIDTH, THICKNESS, TIP_RADIUS


class Chuck:
    """The XY brake adds static friction. Vacuum increases the die's normal load."""

    def __init__(self, m, d):
        self.m, self.d = m,d
        self.xy = [m.joint("chuck/"+axis).dofadr[0] for axis in "xy"]
        self.load = [m.actuator(k+"/pressure").id for k in ("chuck","probe")]
        self.substrate = m.geom("probe/silicon").id
        self.stage = m.body("chuck/z").id
        self.points = {m.geom(f"probe/{i}/point").id:i for i in NUMBERS}
        self.tip_mask = np.zeros(m.ngeom, bool)
        self.tip_mask[list(self.points)] = True
        self.valve = self.down = self.sealed = False
        self.pressure_pa = self.clamp = 0.
        self.contacts = {i:None for i in NUMBERS}
        self.force = np.zeros(4)
        self.on = [""]*4

    def update(self, dt):
        m, d = self.m, self.d
        angle = d.joint("chuck/lock").qpos[0]
        self.clamp = min(1., max(0., float(angle)/(pi/2)))
        # Initial lost motion then progressive engagement of the pressure shoe.
        m.dof_frictionloss[self.xy] = .0008 + 20*max(0., (self.clamp-.1)/.9)
        button = d.joint("chuck/vacuum").qpos[0]
        if button>.002 and not self.down:
            self.valve = not self.valve
            self.down = True
        if button<.0008:
            self.down = False
        chip = d.body("probe/chip")
        port = d.body(self.stage).xpos
        local = chip.xmat.reshape(3,3).T @ (port-chip.xpos)
        self.center_error = hypot(local[0],local[1])
        self.seated = abs(local[2]+THICKNESS/2)<12e-6 and chip.xmat[8]>.99998
        covers = abs(local[0])+APERTURE<=CHIP_SIZE/2 and abs(local[1])+APERTURE<=CHIP_SIZE/2
        self.sealed = bool(covers and self.seated)
        target = -60000. if self.valve and self.sealed else 0.
        self.pressure_pa = target + (self.pressure_pa-target)*exp(-dt/.065)
        # Model the force distributed across the die. Both bodies remain free.
        d.ctrl[self.load] = -self.pressure_pa*pi*APERTURE**2 if self.sealed else 0.
        self.measure()

    def measure(self):
        m,d = self.m,self.d
        self.contacts = dict.fromkeys(NUMBERS)
        self.force[:] = 0.
        self.on = [""]*4
        indices = np.flatnonzero(self.tip_mask[d.contact.geom].any(axis=1))
        if not len(indices):
            return
        chip = d.body("probe/chip")
        matrix = chip.xmat.reshape(3,3)
        force = np.empty(6)
        for k in indices:
            contact = d.contact[k]
            a,b = contact.geom
            if b in self.points:
                a,b = b,a
            i = self.points[a]
            mj.mj_contactForce(m,d,k,force)
            if force[0]<=self.force[i-1]:
                continue
            self.force[i-1] = force[0]
            self.contacts[i] = None
            if b!=self.substrate:
                self.on[i-1] = "chuck" if m.geom_bodyid[b]==self.stage else "other"
                continue
            self.on[i-1] = "chip"
            # Electrical contact requires the rounded point on the patterned
            # top surface, fully within a gold pad. An XY overlap alone fails.
            x,y,z = matrix.T @ (contact.pos-chip.xpos)
            pad = 1 if x<0 else 2
            if (abs(z-THICKNESS/2)<TIP_RADIUS and
                    max(abs(abs(x)-PAD_OFFSET),abs(y))<PAD_WIDTH/2-TIP_RADIUS):
                self.on[i-1] = "AB"[pad-1]
                self.contacts[i] = (pad,float(force[0]))
