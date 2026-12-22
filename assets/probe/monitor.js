// Instrument clock for the browser station. Lengths are metres internally.
import { Meter } from './meter.js';
import { Dials } from './controls.js';
import { Transport } from './transport.js';

const numbers = [1, 2, 3, 4];
const halfThickness = .000525 / 2;
const portRadius = .0008;
const round = (x, places) => +x.toFixed(places);
const fraction = x => Math.max(0, Math.min(1, x * 2 / Math.PI));

function local(point, center, axes) {
  const x = point[0] - center[0], y = point[1] - center[1], z = point[2] - center[2];
  return [0, 1, 2].map(j => x * axes[j] + y * axes[3+j] + z * axes[6+j]);
}

function vector(values, index) {
  return Array.from(values.subarray(3*index, 3*index+3));
}

export class Probe {
  constructor(mj, m, d) {
    this.mj = mj;
    this.m = m;
    this.d = d;
    const id = (kind, name) => {
      const type = mj.mjtObj['mjOBJ_' + kind];
      const index = mj.mj_name2id(m, type.value, name);
      if (index < 0) throw Error('Probe model is missing ' + name);
      return index;
    };
    const body = name => id('BODY', name);
    const joint = name => id('JOINT', name);
    const position = name => m.jnt_qposadr[joint(name)];
    this.chip = body('probe/chip');
    this.stage = body('chuck/z');
    this.head = body('scope/focus');
    this.lid = position('probe/lid');
    this.lock = position('chuck/lock');
    this.button = position('chuck/vacuum');
    this.zoom = position('scope/zoom');
    this.light = position('scope/light');
    this.silicon = id('GEOM', 'probe/silicon');
    this.points = numbers.map(i => id('GEOM', 'probe/' + i + '/point'));
    this.shoulders = numbers.map(i => body('probe/' + i + '/needle'));
    this.xy = ['x', 'y'].map(k => m.jnt_dofadr[joint('chuck/' + k)]);
    this.load = ['probe', 'chuck'].map(k => id('ACTUATOR', k + '/pressure'));
    this.smu = new Meter(mj, m, d);
    this.dials = new Dials(m, d, joint);
    this.transport = new Transport(m, d, joint);
    this.wrench = new mj.DoubleBuffer(6);
    this.reset();
  }

  dispose() {
    this.wrench.delete();
  }

  // Call after restoring qpos, qvel and the equality states and running mj_forward.
  reset(frame = {}) {
    this.valve = frame.valve ?? false;
    this.down = frame.down ?? false;
    this.pressurePa = frame.pressure_pa ?? 0;
    this.hold = frame.hold ?? 0;
    this.events = {...frame.events};
    this.smu.reset(frame.meter);
    this.dials.reset();
    this.transport.reset();
    this.update(0);
  }

  get busy() {
    return this.dials.active.size > 0 || this.transport.active || this.smu.busy ||
           (this.hold>0 && this.hold<.2);
  }

  command(name, value) {
    if (name === 'load') {
      this.transport.start(this);
    } else if (name.startsWith('jack/')) {
      const i = Number(name.slice(5));
      if (value === 0) this.smu.disconnect(i);
      else this.smu.connect(i,value === 1 ? 'HI' : 'LO');
    } else if (!this.transport.active || name === 'chuck/vacuum') {
      this.dials.command(name,value,this.valve);
    }
  }

  beforeStep() {
    this.dials.apply();
    this.transport.apply(this);
  }

  chuck(dt, center, axes) {
    const {m, d} = this;
    const clamp = fraction(d.qpos[this.lock]);
    for (const i of this.xy) m.dof_frictionloss[i] = .0008 + 20*Math.max(0, (clamp-.1)/.9);
    this.locked = clamp >= .65;
    const stroke = d.qpos[this.button];
    if (stroke > .002 && !this.down) {
      this.valve = !this.valve;
      this.down = true;
    }
    if (stroke < .0008) this.down = false;
    this.port = vector(d.xpos, this.stage);
    const [x, y, z] = local(this.port, center, axes);
    this.offset = Math.hypot(x, y);
    const seated = Math.abs(z+halfThickness) < 12e-6 && axes[8] > .99998;
    this.loaded = seated && this.offset <= .00035;
    const sealed = seated && Math.max(Math.abs(x), Math.abs(y))+portRadius <= .005;
    const target = this.valve && sealed ? -60000 : 0;
    this.pressurePa = target + (this.pressurePa - target)*Math.exp(-dt/.065);
    for (const i of this.load) d.ctrl[i] = sealed ? -this.pressurePa*Math.PI*portRadius**2 : 0;
    this.vacuum = this.valve && sealed && this.pressurePa < -25000;
  }

  contacts(center, axes) {
    const {mj, m, d} = this;
    this.force = [0, 0, 0, 0];
    this.on = ['', '', '', ''];
    const landed = {1:null, 2:null, 3:null, 4:null};
    const contacts = d.contact;
    for (let j = 0; j < d.ncon; ++j) {
      const c = contacts.get(j);
      let [a, b] = c.geom;
      if (this.points.includes(b)) [a, b] = [b, a];
      const i = this.points.indexOf(a);
      if (i >= 0 && c.efc_address >= 0) {
        mj.mj_contactForce(m, d, j, this.wrench);
        const force = this.wrench.GetView()[0];
        if (force > this.force[i]) {
          this.force[i] = force;
          landed[i+1] = null;
          if (b === this.silicon) {
            this.on[i] = 'chip';
            const [x, y, z] = local(c.pos, center, axes);
            const pad = x < 0 ? 1 : 2;
            if (Math.abs(z-halfThickness) < 1e-5 &&
                Math.max(Math.abs(Math.abs(x)-.00085), Math.abs(y)) < .00017) {
              this.on[i] = pad === 1 ? 'A' : 'B';
              landed[i+1] = [pad, force];
            }
          } else {
            this.on[i] = m.geom_bodyid[b] === this.stage ? 'chuck' : 'other';
          }
        }
      }
      c.delete();
    }
    contacts.delete();
    return landed;
  }

  update(dt) {
    const d = this.d;
    const center = vector(d.xpos, this.chip);
    const axes = Array.from(d.xmat.subarray(9*this.chip,9*this.chip+9));
    this.chuck(dt, center, axes);
    this.smu.update(dt, this.contacts(center, axes));
    this.reading = this.smu.score();
    this.axis = vector(d.xpos, this.head);
    this.axis[2] += .236 - .115;
    this.face = center.map((q, i) => q+halfThickness*axes[i*3+2]);
    this.x = [axes[0], axes[3], axes[6]];
    this.y = [axes[1], axes[4], axes[7]];
    this.power = fraction(d.qpos[this.light]);
    this.crop = 1 + .20 * fraction(d.qpos[this.zoom]);
    this.width = .00256 / this.crop;
    this.dz = this.face[2] - this.axis[2];
    this.sharp = this.power >= .10 && Math.abs(this.dz) <= 65e-6;
    this.inView = [0, 1].every(i =>
      Math.abs(this.face[i]-this.axis[i])+.00085*Math.abs(this.x[i]) < this.width/2);
    const ready = this.loaded && this.vacuum && this.locked && this.sharp &&
                  this.inView && this.reading.success;
    this.hold = ready ? this.hold + dt : 0;
    const passed = {
      box:d.qpos[this.lid]>.95, load:this.loaded, vacuum:this.vacuum, lock:this.locked,
      microscope:this.sharp && this.inView && this.loaded,
      connection:!!(this.reading.hi && this.reading.lo),
      contact:this.on.includes('A') && this.on.includes('B')
    };
    for (const key in passed) {
      if (passed[key] && !(key in this.events)) this.events[key] = round(d.time, 3);
    }
  }

  optics() {
    const point = p => p.map((v, j) => (v - this.axis[j])*1e6);
    const tips = this.points.map((g, i) => {
      const p = vector(this.d.geom_xpos, g);
      const r = vector(this.d.xpos, this.shoulders[i]).map((v, j) => v - p[j]);
      const length = Math.hypot(...r);
      return [point(p), r.map(v => v / length)];
    });
    return {chip:point(this.face), x:this.x, y:this.y, stage:point(this.port),
            tips, light:this.power, width:this.width*1e6};
  }

  frame() {
    const display = {
      locked:this.locked, vacuum:this.vacuum, magnification:5, zoom:round(this.crop,3),
      field_width_mm:round(this.width*1e3,4), light_percent:Math.round(100*this.power),
      meter:this.smu.display()
    };
    return {display, optics:this.optics(), contact:[...this.on],
            force_mN:this.force.map(x => round(x*1000,4)), events:{...this.events},
            meter:this.smu.frame(), hold:this.hold, pressure_pa:this.pressurePa,
            down:this.down, valve:this.valve};
  }

  read() {
    const frame = this.frame();
    const digits = [...this.smu.panels(), Number(this.locked)+2*Number(this.vacuum),
                    this.power > .002 ? (1<<20)-1 : 0];
    const score = {
      ...this.reading, success:this.hold >= .2-1e-9, stable_s:round(this.hold,3),
      loaded:this.loaded, chip_offset_mm:round(this.offset*1e3,4), vacuum:this.vacuum,
      locked:this.locked, in_focus:this.sharp, in_view:this.inView, defocus_um:round(this.dz*1e6,2),
      contact:frame.contact, force_mN:frame.force_mN, failure:null,
      events_s:frame.events, milestones:Object.keys(frame.events)
    };
    return {...frame, digits, score, controls:this.dials.values(this.valve),
            loading:this.transport.active, loadMessage:this.transport.status,
            mating:this.smu.busy,matingMessage:this.transport.active ? '' : this.smu.message};
  }
}
