"""Contact-operated WAFAB DI and nitrogen valves and substrate loads."""
import math

import mujoco as mj
import numpy as np

from .fluids import DENSITY, DI


class Nozzle:
    def __init__(self, m, d, name):
        name = 'wet/'+name
        self.m, self.d = m, d
        self.body = m.body(name).id
        self.joint = m.joint(name+'_valve').id
        self.dof = int(m.jnt_dofadr[self.joint])
        self.face = m.geom(name+'_valve__Push_face').id
        self.exit = d.site(name+'_exit')
        self.neck = d.site(name+'_neck').xpos
        self.pressure = np.empty(6)
        self.motion = np.empty(6)

    def valve(self):
        """Check the opening stroke and the positive axial load on the piston."""
        d = self.d
        stroke = d.qpos[self.m.jnt_qposadr[self.joint]]-.002
        if stroke <= 0.:
            return 0.
        # The item verification can apply an external load directly to a DOF.
        # The robot acts through collision forces on the button.
        load = d.qfrc_applied[self.dof]
        rows, sides = np.nonzero(d.contact.geom == self.face)
        for i,side in zip(rows,sides):
            if d.contact.dist[i] <= 0.:
                mj.mj_contactForce(self.m,d,i,self.pressure)
                normal = d.contact[i].frame[:3]*(2*side-1)
                load += self.pressure[0]*(normal@d.xaxis[self.joint])
        return min(1.,stroke/.0033) if load > .01 else 0.

    def aim(self):
        delta = self.exit.xpos-self.neck
        return delta/np.linalg.norm(delta)

    def water(self, fluid, dt):
        fraction = self.valve()
        if not fraction:
            return
        start = self.exit.xpos
        direction = self.aim()
        area = math.pi*.00225**2
        restriction = math.pi*.0009**2*.68*fraction
        head = 310264.-DENSITY[DI]*9.81*(start[2]-fluid.rinse[2])
        speed = math.sqrt(2*max(head,0)/DENSITY[DI])*restriction/math.hypot(area,restriction)
        flow = area*speed
        mj.mj_objectVelocity(self.m,self.d,mj.mjtObj.mjOBJ_SITE,self.exit.id,self.motion,0)
        fluid.water(self.body,start,self.motion[3:]+speed*direction,flow*dt*1e6,.00225)
        fluid.force(self.body,-DENSITY[DI]*flow*speed*direction,start)

    def gas(self, fluid, sample, area):
        """Return exposure and jet force. Occlusion blocks drying and lift."""
        fraction = self.valve()
        if not fraction:
            return 0., 0.
        start = self.exit.xpos
        direction = self.aim()
        # Choked throat, room temperature N2, 105 kPa gauge upstream.
        throat = .68*math.pi*.000625**2*fraction
        thrust = throat*206300.*(2/2.4)**3.5*1.4
        fluid.force(self.body,-thrust*direction,start)
        gap, hit = fluid.ray(start,direction,self.body)
        if 0 < gap < 1.2 and hit != sample.id:
            fluid.force(hit,thrust*direction/(1+(gap/.12)**2),start+gap*direction)
        rel = sample.xpos-start
        distance = rel@direction
        if not 0 < distance < .25:
            return 0., 0.
        off = rel-distance*direction
        width = .000625+.12*distance
        alignment = math.exp(-(off@off)/(width*width+area/4))
        if alignment < .005 or fluid.ray(start,rel/np.linalg.norm(rel),self.body)[1] != sample.id:
            return 0., 0.
        normal = sample.xmat[2::3]
        cosine = direction@normal
        outward = normal if cosine<0 else -normal
        fraction_hit = min(1.,area/(math.pi*width*width))
        momentum = thrust*fraction_hit*alignment
        edge_drag = .00054/math.sqrt(area)
        force = momentum*((abs(cosine)+edge_drag)*direction+.55*(1-cosine**2)*outward)
        offset = -off*min(.20,.3*math.sqrt(area)/max(1e-9,np.linalg.norm(off)))
        fluid.force(sample.id,force,sample.xpos+offset)
        exposure = fraction*alignment if .018 < distance < .16 and alignment > .35 else 0.
        return exposure, float(np.linalg.norm(force))
