"""Item-only gripping fixture for BNC nuts. The cable and studs stay dynamic."""
import math

import mujoco as mj
import numpy as np

from . import bnc


def orientation(turn):
    return np.array([math.cos(turn/2), 0., 0., -math.sin(turn/2)])


class Move:
    def __init__(self, smu, i, target):
        if mj.mj_name2id(smu.m, mj.mjtObj.mjOBJ_BODY, "chassis") >= 0:
            raise ValueError("The coupling fixture requires a robot-free bench.")
        if i not in bnc.LEADS or (target is not None and target not in bnc.PORT_X):
            raise ValueError("Unknown plug or terminal")
        if smu.drive:
            raise ValueError("The coupling fixture is busy")
        port = next((k for k, value in smu.pins.items() if value == i), None)
        if target and (target in smu.pins or port):
            raise ValueError("Disconnect the occupied terminal first")
        self.lead, self.target = i, target
        self.time = 0.
        self.nut = smu.nuts[i]
        self.d = smu.d
        name = f"probe/{i}/fixture"
        self.eq = smu.m.equality(name).id
        self.mocap = int(smu.m.body(name).mocapid[0])
        self.stops = [(0., self.nut.xpos.copy(), self.nut.xquat.copy())]
        if target:
            self.install(target)
        else:
            self.remove(port)
        self.advance(0.)
        self.d.eq_active[self.eq] = True

    def add(self, seconds, pos, turn=0.):
        time, _, before = self.stops[-1]
        q = orientation(turn)
        if before @ q < 0:
            q *= -1
        self.stops.append((time+seconds, np.asarray(pos), q))

    def transfer(self, end):
        p = self.stops[-1][1]
        high = bnc.MOUTH+.027
        self.add(.22, [p[0], p[1], high])
        # Bypass the parked inner plug or a lead already on the near port.
        detour = self.lead % 2 == 0 or p[0]*end[0] < 0
        y = -.012 if detour else bnc.PORT_Y
        if detour:
            self.add(.18, [p[0], y, high])
        self.add(max(.35, 3*abs(end[0]-p[0])), [end[0], y, high])
        self.add(.22, end+(0, 0, .004))

    def install(self, port):
        mouth = bnc.jack_at(port)
        self.transfer(mouth)
        self.add(.25, mouth-(0, 0, .00855))
        self.add(.12, mouth-(0, 0, .00915), .46)
        self.add(.28, mouth-(0, 0, .01049), 1.34)
        self.add(.16, mouth-(0, 0, .01045), bnc.QUARTER)
        self.add(.12, mouth-(0, 0, bnc.LOCK), bnc.QUARTER)

    def remove(self, port):
        if port:
            mouth = bnc.jack_at(port)
            # Either of the opposite grooves can be over the +X stud.
            yaw = -math.atan2(self.nut.xmat[3],self.nut.xmat[0])
            base = math.floor((yaw+.25)/math.pi)*math.pi
            if yaw-base >= 1.34:
                self.add(.16, mouth-(0,0,.01055), base+bnc.QUARTER)
                self.add(.15, mouth-(0,0,.01049), base+1.34)
            if yaw-base > .08:
                self.add(.35, mouth-(0,0,.00855), base)
            self.add(.22, mouth+(0,0,.005), base)
        rest = bnc.parked(self.lead)
        self.transfer(rest+(0, 0, .012))
        self.add(.22, rest)

    def advance(self, dt):
        self.time += dt
        if self.time >= self.stops[-1][0]+.10:
            self.d.eq_active[self.eq] = False
            return True
        i = 1
        while i < len(self.stops)-1 and self.stops[i][0] < self.time:
            i += 1
        t, p, q = self.stops[i-1]
        end, dest, rot = self.stops[i]
        u = min((self.time-t)/(end-t), 1.)
        u = u*u*(3-2*u)
        self.d.mocap_pos[self.mocap] = p+u*(dest-p)
        quat = q+u*(rot-q)
        self.d.mocap_quat[self.mocap] = quat/np.linalg.norm(quat)
        return False
