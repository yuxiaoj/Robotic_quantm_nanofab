// Assist only the tool heel, the squeeze on both leaves and the box lid.
// Contacts determine whether the loose chip follows the tool.
export class Transport {
  constructor(m, d, joint) {
    this.m = m;
    this.d = d;
    const tool = joint('probe/pick/pose');
    this.q = m.jnt_qposadr[tool];
    this.v = m.jnt_dofadr[tool];
    this.jaws = ['L','R'].map(k => m.jnt_dofadr[joint('probe/pick/bend_'+k)]);
    this.home = m.jnt_qposadr[joint('probe/chip')];
    this.inertia = Array.from(m.dof_armature.slice(this.v,this.v+6));
    this.reset();
  }

  reset() {
    this.active = false;
    this.status = '';
    this.path = null;
    this.m.dof_armature.set(this.inertia,this.v);
    for (const i of this.jaws) this.d.qfrc_applied[i] = 0;
  }

  start(rig) {
    if (this.active) return;
    const [x,y,z] = this.d.qpos.subarray(this.home,this.home+3);
    if (Math.hypot(x+.555,y-.176,z-.91626)>.012 || rig.port[1]>.200) {
      this.status = 'Return to the boxed setup to use the loading fixture.';
      return;
    }
    rig.dials.command('probe/lid',110);
    this.active = true;
    this.status = 'Opening the box';
    this.begin = this.d.time;
  }

  route(rig) {
    const q = this.d.qpos;
    const stand = Array.from(q.subarray(this.q,this.q+3));
    const home = Array.from(q.subarray(this.home,this.home+3));
    home[2] -= .00016;
    const stage = rig.port;
    const above = (p,dz) => [p[0],p[1],p[2]+dz];
    const via = [home[0],-.108,stage[2]+.084];
    const front = [stage[0],via[1],via[2]];
    const target = above(stage,.00022);
    const quat = Array.from(q.subarray(this.q+3,this.q+7));
    if (quat[0]<0) for (let i=0;i<4;i++) quat[i] = -quat[i];
    const norm = Math.hypot(...quat.slice(1));
    this.axis = quat.slice(1).map(v => v/(norm || 1));
    const rest = 2*Math.atan2(norm,quat[0]), grip = .075;
    this.path = [
      [0,stand,rest,0],
      [.45,above(stand,.18),rest,0,'Choosing the tweezers'],
      [.80,above(home,.065),0,0],
      [.52,home,0,0],
      [.40,home,0,grip,'Squeezing the edges'],
      [.72,above(home,.16),0,grip,'Lifting the chip'],
      [.84,via,0,grip],
      [1.60,front,0,grip,'Moving to the chuck'],
      [1.13,above(target,.046),0,grip],
      [.66,target,0,grip,'Lowering the chip'],
      [.48,target,0,0,'Releasing the chip'],
      [.60,above(target,.046),0,0],
      [1.00,front,0,0,'Returning the tool'],
      [1.20,via,0,0],
      [.74,above(stand,.17),rest,0],
      [.51,stand,rest,0]
    ];
    this.m.dof_armature.set(this.inertia.map((v,j)=>v+(j<3 ? 15 : .03)),this.v);
    this.segment = 1;
    this.begin = this.d.time;
  }

  apply(rig) {
    if (!this.active) return;
    if (!this.path) {
      if (this.d.time-this.begin < 1.1) return;
      this.route(rig);
    }
    const {time, qpos, qvel, qfrc_applied} = this.d;
    if (time-this.begin >= this.path[this.segment][0]-1e-9) {
      this.begin += this.path[this.segment++][0];
      if (this.segment===this.path.length) {
        this.reset();
        this.status = rig.loaded ? 'Chip loaded' : 'The chip missed the centre port.';
        return;
      }
    }
    const [,start,a0,f0] = this.path[this.segment-1];
    const [seconds,end,a1,f1,status] = this.path[this.segment];
    if (status) this.status = status;
    const t = Math.max(0,(time-this.begin)/seconds);
    const s = t*t*(3-2*t), speed = 6*t*(1-t)/seconds;
    const angle = .5*(a0+s*(a1-a0));
    qpos[this.q+3] = Math.cos(angle);
    for (let j = 0; j < 3; ++j) {
      qpos[this.q+j] = start[j]+s*(end[j]-start[j]);
      qvel[this.v+j] = speed*(end[j]-start[j]);
      qpos[this.q+4+j] = this.axis[j]*Math.sin(angle);
      qvel[this.v+3+j] = this.axis[j]*speed*(a1-a0);
    }
    for (const j of this.jaws) qfrc_applied[j] = f0+s*(f1-f0);
  }
}
