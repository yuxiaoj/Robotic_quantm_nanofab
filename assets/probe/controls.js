// Dials drive the mounted screw or pinion. Values exposed to the UI are
// in the labeled units. An idle slider applies no holding torque.
const pi = Math.PI;
const tau = 2*pi;
const feed = .000254/tau;
const config = (label, min, max, step, unit, scale, gear=1, zero=0) =>
  ({label, min, max, step, unit, scale, gear, zero});

export const CONTROLS = {
  'probe/lid': config('Box lid',0,116,1,'°',pi/180),
  'chuck/x': config('X',-38,38,.01,'mm',.001,.015),
  'chuck/y': config('Y',-95,34,.01,'mm',.001,.015),
  'chuck/z': config('Z',-3000,3000,1,'µm',1e-6,.001/tau),
  'chuck/lock': config('XY brake',0,100,1,'%',pi/200),
  'chuck/vacuum': config('Vacuum',0,1,1,'',1),
  'scope/light': config('Light',0,100,1,'%',pi/200),
  'scope/focus': config('Focus',-6000,6000,1,'µm',1e-6,.002/tau),
  'scope/zoom': config('Zoom',1,1.20,.01,'×',pi/.4,1,1)
};
for (let i = 1; i <= 4; ++i) {
  const prefix = 'probe/'+i+'/';
  for (const axis of ['x','y','z']) {
    CONTROLS[prefix+axis] = config(axis.toUpperCase(),-6000,6000,1,'µm',1e-6,feed);
  }
  CONTROLS[prefix+'tilt'] = config('Arm lift',-1.71,6,.01,'°',pi/180,feed/.016);
}

export class Dials {
  constructor(m, d, joint) {
    this.d = d;
    this.active = new Map();
    this.dials = {};
    for (const [key, def] of Object.entries(CONTROLS)) {
      const i = joint(key);
      const j = def.gear === 1 ? i : joint(key+'_dial');
      const v = m.jnt_dofadr[j];
      let mass = m.dof_M0[v];
      if (i !== j) mass += def.gear**2 * m.dof_M0[m.jnt_dofadr[i]];
      const k = Math.max(.085,6400*mass);
      this.dials[key] = {
        ...def, v, q:m.jnt_qposadr[i], dial:m.jnt_qposadr[j],
        friction:m.dof_frictionloss[v], drag:m.dof_damping[v],
        stiffness:k, damping:Math.min(2*Math.sqrt(k*mass),800*mass)
      };
    }
  }

  command(key, value, valve) {
    const s = this.dials[key];
    if (!s || !Number.isFinite(value)) return;
    const target = Math.max(s.min,Math.min(value,s.max));
    const start = this.d.qpos[s.dial];
    const change = (target-s.zero)*s.scale/s.gear - start;
    const fast = key.startsWith('probe/') && key !== 'probe/lid';
    const pinion = key === 'chuck/x' || key === 'chuck/y';
    const rate = fast ? 18 : pinion ? 2.5 : 5;
    let span = Math.max(.12,Math.abs(change)/rate);
    if (key === 'chuck/vacuum') {
      if (!!target === valve || this.active.has(key)) return;
      span = .14;
    }
    this.active.set(key,{start, target, change, span, begin:this.d.time});
  }

  apply() {
    if (!this.active.size) return;
    const {qpos, qvel, qfrc_applied, time} = this.d;
    for (const [key,cmd] of this.active) {
      const s = this.dials[key], elapsed = time-cmd.begin;
      if (elapsed > cmd.span+.18) {
        this.active.delete(key);
        qfrc_applied[s.v] = 0;
        continue;
      }
      if (key === 'chuck/vacuum') {
        qfrc_applied[s.v] = elapsed < .14 ? 1.4 : 0;
        continue;
      }
      const t = Math.min(1,elapsed/cmd.span);
      const speed = 6*t*(1-t)*cmd.change/cmd.span;
      const error = cmd.start + t*t*(3-2*t)*cmd.change - qpos[s.dial];
      const torque = s.stiffness*error + s.damping*(speed-qvel[s.v]) +
                     s.friction*Math.tanh(1000*error) + s.drag*speed;
      qfrc_applied[s.v] = Math.max(-.038,Math.min(.038,torque));
    }
  }

  reset() {
    for (const key of this.active.keys()) this.d.qfrc_applied[this.dials[key].v] = 0;
    this.active.clear();
  }

  values(valve) {
    const {qpos} = this.d;
    const values = {};
    for (const [key,def] of Object.entries(this.dials)) {
      const value = key === 'chuck/vacuum' ? Number(valve) : qpos[def.q]/def.scale+def.zero;
      values[key] = {value, target:this.active.get(key)?.target ?? value};
    }
    return values;
  }
}
