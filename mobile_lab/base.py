"""Odometry and a four-module swerve drive. Only the hub and steering motors are driven."""
from itertools import product
import math
import xml.etree.ElementTree as ET

import numpy as np
from scipy.spatial.transform import Rotation

from robotics.lab_stands.scene import assignments, attach_arms, stand_spec
from robotics.workcells import d415, floor, overhead
from .native import numbers

WHEELS = list(product((-.236, .236), (-.207, .207)))
RADIUS = .078
DARK = ".114 .143 .16 1"
SILVER = ".76 .8 .83 1"


def box(body, pos, size, color, *, collide=True, **kw):
    """Dimensions of boxes here are full edge lengths in metres."""
    return ET.SubElement(body, "geom", type="box", pos=numbers(pos), size=numbers(np.asarray(size)/2),
                         rgba=color, contype=str(int(collide)), conaffinity=str(int(collide)), **kw)


def install(root, pose):
    x, y, yaw = pose
    spec = stand_spec("wafer.wand_transfer", "yam7-sharpa")
    hardware = attach_arms(root, spec, visual=True)
    world = root.find("worldbody")
    cart = ET.SubElement(world, "body", name="chassis", pos=numbers((x,y,0)), euler=numbers((0,0,yaw)))
    ET.SubElement(cart, "freejoint", name="chassis_pose")
    ET.SubElement(cart, "inertial", pos="0 -.015 .445", mass="107", diaginertia="11.2 11.6 6.4")
    box(cart,(0,0,.239),(.60,.57,.14), DARK, name="base_shell")
    box(cart,(0,0,.268),(.606,.576,.075), SILVER, collide=False)
    box(cart,(0,0,.192),(.617,.594,.032), ".06 .07 .08 1", name="bumper")
    for side in (-1,1):
        box(cart,(0,side*.29,.246),(.465,.003,.006), ".04 .75 .88 1", collide=False)
        for i in range(14):
            box(cart,(side*.304, .012*i-.078, .268),(.002,.004,.048),DARK,collide=False)
    box(cart,(0, -.012,.338),(.234,.207,.059), DARK)
    box(cart,(0,0,.788),(.095,.095,.864), SILVER)
    for sign in (-1,1):
        for offset in (-.022,.022):
            box(cart,(offset,sign*.048,.788),(.007,.001,.855),DARK,collide=False)
            box(cart,(sign*.048,offset,.788),(.001,.007,.855),DARK,collide=False)
    # The original chest and adapters share the I2RT mounting axes.
    floor.install(root, dict(file="duo-head", body="shoulders", pose=(0,0,1.3,0)), visual=True)
    hub = world.find("body[@name='shoulders']")
    world.remove(hub)
    cart.append(hub)
    for g in list(hub):
        if g.get("name") not in ("chest","left_riser","right_riser"):
            hub.remove(g)
    for side, sign in (("left",-1),("right",1)):
        arm = world.find(f"body[@name='{side}_link0']")
        world.remove(arm)
        arm.set("pos", f"{sign*.07} 0 1.3")
        cart.append(arm)
    # Independent camera gimbal on the column. Re-aiming cannot move an object.
    box(cart,(0,0,1.56),(.027,.027,.354),DARK)
    eye = ET.SubElement(cart,"body",name="gimbal",pos="0 0 1.766",euler=".75 0 0")
    overhead.attach_module(eye,"mast",(0,0,-.037),0.,visual=True)
    ET.SubElement(eye,"camera",name="overhead",pos="0 0 -.037",fovy=str(d415.FOV))
    for el in eye.findall("geom"):
        el.attrib.update(contype="0", conaffinity="0")
    # Cover the inspection head's swept space with a fixed proxy.
    ET.SubElement(cart,"geom",type="sphere",size=".094",pos="0 0 1.766",group="3")
    for i, (dx, dy) in enumerate(WHEELS):
        fork = ET.SubElement(cart, "body", name=f"fork{i}",pos=numbers((dx,dy,RADIUS)))
        ET.SubElement(fork,"inertial",mass="1.35",pos="0 0 .05",diaginertia=".004 .004 .004")
        ET.SubElement(fork,"joint",name=f"steer{i}",axis="0 0 1",armature=".015")
        box(fork,(0,0,.083),(.10,.085,.012),SILVER,collide=False)
        for s in (-1,1):
            box(fork,(s*.041,0,.04),(.008,.044,.094),SILVER,collide=False)
        wheel = ET.SubElement(fork,"body",name=f"wheel{i}")
        ET.SubElement(wheel,"joint",name=f"roll{i}",axis="-1 0 0",armature=".012")
        ET.SubElement(wheel,"inertial",mass="1.4",pos="0 0 0",diaginertia=".0043 .0026 .0026")
        # A rounded tread gives a single contact patch centred under the axle.
        ET.SubElement(wheel,"geom",type="sphere",size=str(RADIUS),group="3",
                      friction=".87 .001 .00005",priority="1",solref=".004 1",
                      solimp=".995 .999 .0002",condim="3")
        for k,(r,half,color) in enumerate(((RADIUS,.028,".09 .103 .112 1"),(.052,.029,DARK),(.043,.030,SILVER))):
            ET.SubElement(wheel,"geom",name=f"rim{i}_{k}",type="cylinder",size=numbers((r,half)),
                          zaxis="1 0 0",rgba=color,contype="0",conaffinity="0")
        for joint, attrs, kind in (("steer",dict(kp="36",kv="2.0",forcerange="-7 7"),"position"),
                                   ("roll",dict(kv="5",forcerange="-9 9"),"velocity")):
            key = joint + str(i)
            ET.SubElement(root.find("actuator"),kind,joint=key,name=key,**attrs)
    return spec,hardware


def wrap(angle):
    return (angle+math.pi)%(2*math.pi)-math.pi


class Drive:
    def __init__(self,m,d):
        self.m, self.d = m,d
        self.chassis = d.body("chassis")
        self.steer = [d.joint(f"steer{i}").qpos for i in range(4)]
        self.servo = [m.actuator(f"steer{i}").id for i in range(4)]
        self.drive = [m.actuator(f"roll{i}").id for i in range(4)]
        self.target = self.pose()
        self.prev = self.target.copy()
        self.traveled = 0.
        self.speed = np.zeros(3)
        self.aim([0,48,1])

    def pose(self):
        r = self.chassis.xmat
        return np.array([*self.chassis.xpos[:2], math.atan2(r[3],r[0])])

    def command(self, right_mm, forward_mm, turn_deg):
        r = self.chassis.xmat.reshape(3,3)
        self.target = self.pose()
        self.target[:2] += r[:2,:2] @ [right_mm*.001,forward_mm*.001]
        self.target[2] = wrap(self.target[2]+math.radians(turn_deg))

    def aim(self, params):
        pan, down, zoom = params
        self.lens = params
        rot = Rotation.from_euler("ZX", [pan,90-down], degrees=True)
        self.m.body("gimbal").quat[:] = np.roll(rot.as_quat(),1)
        fov = 2*math.atan(math.tan(math.radians(d415.FOV)/2)/zoom)
        self.m.camera("overhead").fovy[0] = math.degrees(fov)

    def update(self,dt):
        pose = self.pose()
        self.traveled += math.hypot(*(self.prev[:2]-pose[:2]))
        self.prev = pose
        error = self.target-pose
        error[2] = wrap(error[2])
        desired = 1.6*error
        desired /= max(1,math.hypot(*desired[:2])/.30,abs(desired[2])/.65)
        change = desired-self.speed
        change /= max(1, math.hypot(*change[:2])/(.42*dt),abs(change[2])/(.90*dt))
        self.speed += change
        sx, sy = self.chassis.xmat.reshape(3,3)[:2,:2].T @ self.speed[:2]
        yaw = self.speed[2]
        for i,(dx,dy) in enumerate(WHEELS):
            vx, vy = sx-dy*yaw, sy+dx*yaw
            angle = float(self.steer[i][0])
            if math.hypot(vx,vy)>.0014:
                # Reversing the motor avoids a 180-degree steering manoeuvre.
                delta = wrap(2*(math.atan2(-vx,vy)-angle))/2
                self.d.ctrl[self.servo[i]] = angle + min(.25,max(-.25,delta))
            self.d.ctrl[self.drive[i]] = (vy*math.cos(angle)-vx*math.sin(angle))/RADIUS

    def read(self):
        scale = (1000,1000,180/math.pi)
        return dict(xy_mm_yaw_deg=np.round(self.pose()*scale,2).tolist(),
                    target=np.round(self.target*scale,2).tolist(),mast=self.lens)
