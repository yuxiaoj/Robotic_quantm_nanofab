// The reduced model has 29 right-side servos and three floating joints.
import loadMuJoCo from '../../../vendor/mujoco/mujoco.js';

const library = loadMuJoCo();
const clamp = (value, limit) => Math.min(limit, Math.max(-limit, value));
const fingers = ['right_pad_thumb', 'right_pad_index', 'right_pad_middle'];

function names(model, kind, count) {
  return Array.from({length: count}, (_, i) => {
    const handle = model[kind](i);
    const name = handle.name;
    handle.delete();
    return name;
  });
}

class Bench {
  constructor(mj, spec) {
    this.mj = mj;
    const m = this.m = mj.MjModel.from_xml_string(spec.xml);
    this.d = new mj.MjData(m);
    this.force = new mj.DoubleBuffer(6);
    this.dt = m.opt.timestep;
    this.deck = spec.deck;
    this.programs = spec.programs;
    this.home = spec.home;
    this.bodies = names(m, 'body', m.nbody);
    const geoms = names(m, 'geom', m.ngeom);
    this.robot = geoms.map(name => name.startsWith('right_'));
    this.pad = geoms.map(name => fingers.indexOf(name));
    this.contactDimensions = m.geom_condim.slice();
    this.bench = geoms.map(name => ['base__Work_deck', 'base__Deck_in_front_of_sink'].includes(name));

    const joints = names(m, 'jnt', m.njnt);
    const drives = Array.from({length: m.nu}, (_, i) => m.actuator_trnid[2*i]);
    this.servos = spec.joints.map((name, i) => {
      const joint = joints.indexOf(name);
      const drive = drives.indexOf(joint);
      if (drive < 0) throw Error('Missing drive for ' + name);
      const index = drive * m.actuator_gainprm.length / m.nu;
      const v = m.jnt_dofadr[joint];
      return {q: m.jnt_qposadr[joint], v, drive, index, kp: m.actuator_gainprm[index],
              friction: m.dof_frictionloss[v], limit: spec.rates[i] * this.dt,
              alpha: -Math.expm1(-this.dt / (i < 7 ? .160 : .025))};
    });
  }

  reset(name) {
    const {mj, m, d} = this;
    m.geom_condim.set(this.contactDimensions);
    this.slip = false;
    this.drop = null;
    this.name = name;
    this.program = this.programs[name];
    this.duration = this.program.reduce((sum, phase) => sum + phase.ticks + phase.pause, 0);
    this.body = this.bodies.indexOf('room/' + name);
    this.geoms = Array.from({length: m.body_geomnum[this.body]}, (_, i) => m.body_geomadr[this.body]+i);
    this.mode = 'ready';
    this.tick = this.phaseIndex = this.phaseTick = 0;
    this.heldTicks = this.currentHold = 0;
    this.minGap = Infinity;
    this.error = this.replaced = null;
    this.loads = [0, 0, 0];
    this.forceSum = [0, 0, 0];
    this.forceSamples = 0;
    this.adjusted = false;
    this.deckBeforeRelease = false;
    this.otherContact = false;
    this.settle = 280;
    this.drag = null;
    this.contactTime = -Infinity;
    this.target = this.home.slice();
    this.ramp = this.home.slice();
    this.stage = this.home.slice();
    this.reference = this.home.slice();
    mj.mj_resetData(m, d);
    this.servos.forEach(({q,index}, i) => {
      d.qpos[q] = this.home[i];
      m.actuator_biasprm[index] = 0;
    });
    mj.mj_forward(m, d);
    this.origin = d.xpos.slice(3*this.body, 3*this.body+3);
    this.clearance = this.gap();
  }

  start(slip) {
    this.origin = this.d.xpos.slice(3*this.body, 3*this.body+3);
    this.drag = null;
    this.otherContact = false;
    this.slip = slip;
    if (slip) {
      const end = this.program.findIndex(p => p.phase==='hold')+1;
      this.program = this.program.slice(0, end);
      this.program.push({phase:'slip', ticks:240, pause:0});
      this.duration = this.program.reduce((sum, p) => sum+p.ticks+p.pause, 0);
    }
  }

  // Match the native 50 Hz joint targets and two stages of servo filtering.
  updateTarget() {
    const phase = this.program[this.phaseIndex];
    const previous = this.program[this.phaseIndex-1]?.target || this.home;
    const t = Math.min(1, (this.phaseTick + 20) / phase.ticks);
    const fraction = t*t*(3-2*t);
    for (let i = 0; i < previous.length; i++) {
      this.target[i] = previous[i] + fraction*(phase.target[i]-previous[i]);
    }
  }

  drive() {
    const {target, ramp, stage, reference, servos, m, d} = this;
    const {qpos, ctrl, qfrc_bias, qfrc_gravcomp} = d;
    const affine = m.actuator_biasprm;
    let ratio = 1;
    for (let i=0; i<7; i++) ratio = Math.max(ratio, Math.abs(target[i]-ramp[i])/servos[i].limit);
    const trim = Math.min(1, Math.max(0, (d.time-this.contactTime-.050)/.050));
    for (let i=0; i<servos.length; i++) {
      const {q,v,drive,index,kp,friction,limit,alpha} = servos[i];
      ramp[i] += clamp((target[i]-ramp[i])/(i<7 ? ratio : 1), limit);
      stage[i] += alpha*(ramp[i]-stage[i]);
      reference[i] += clamp(alpha*(stage[i]-reference[i]), limit);
      affine[index] = qfrc_bias[v]-qfrc_gravcomp[v] + trim*clamp(19*kp*(reference[i]-qpos[q]), friction);
      ctrl[drive] = reference[i];
    }
  }

  // A bounded horizontal spring operates only before a trial, at the COM.
  moveProp() {
    const {m, d, drag} = this;
    d.xfrc_applied.fill(0);
    if (!drag || this.mode !== 'ready') return;
    const b = this.bodies.indexOf('room/' + drag.name);
    const v = m.jnt_dofadr[m.body_jntadr[b]];
    for (let i = 0; i < 2; i++) {
      const error = drag.point[i] - d.xpos[3*b+i];
      d.xfrc_applied[6*b+i] = m.body_mass[b]*clamp(6000*error-155*d.qvel[v+i], 32);
    }
  }

  gap() {
    const {geom_xpos, geom_xmat} = this.d;
    const bounds = this.m.geom_aabb;
    let bottom = Infinity;
    for (const g of this.geoms) {
      let z = geom_xpos[3*g+2];
      for (let j=0; j<3; j++) z -= Math.abs(geom_xmat[9*g+6+j])*bounds[6*g+3+j];
      bottom = Math.min(bottom, z);
    }
    return bottom - this.deck;
  }

  readContacts() {
    const {m, d, body, mj, force} = this;
    this.loads.fill(0);
    this.onDeck = this.external = false;
    const bodies = m.geom_bodyid;
    const contacts = d.contact;
    try {
      for (let i=0; i<contacts.size(); i++) {
        const c = contacts.get(i);
        const a = c.geom1, b = c.geom2;
        c.delete();
        const robot = this.robot[a] || this.robot[b];
        const other = bodies[a]===body ? b : bodies[b]===body ? a : -1;
        if (!robot && other<0) continue;
        mj.mj_contactForce(m, d, i, force);
        const n = force.GetView()[0];
        if (n<=1e-5) continue;
        if (robot) {
          this.contactTime = d.time;
          if (other<0 || this.pad[other]<0) this.otherContact = true;
        }
        if (other<0) continue;
        if (this.pad[other]>=0) this.loads[this.pad[other]] += n;
        else if (this.bench[other]) this.onDeck = true;
        else this.external = true;
      }
    } finally {
      contacts.delete();
    }
  }

  step() {
    const {mj, m, d, body} = this;
    const playing = this.mode==='running';
    const plan = this.program[this.phaseIndex];
    if (plan.phase==='slip') {
      // Preserve the actuator inputs at the end of the hold for 240 ms.
      // MuJoCo takes the greater contact dimension, so set both sides to
      // one normal constraint. The deck retains its own friction.
      if (this.phaseTick===0) {
        this.startHeight = d.xipos[3*body+2];
        this.pad.forEach((digit, i) => { if (digit>=0) m.geom_condim[i]=1; });
        for (const g of this.geoms) m.geom_condim[g]=1;
      }
    } else {
      if (playing && this.phaseTick%20===0) this.updateTarget();
      this.drive();
    }
    this.moveProp();
    mj.mj_step(m, d);
    this.readContacts();
    this.clearance = this.gap();
    if (!playing) {
      this.settle = Math.max(0, this.settle-1);
      return;
    }
    if (plan.phase==='hold') {
      this.forceSamples++;
      this.loads.forEach((n, i) => { this.forceSum[i] += n; });
      const held = this.clearance>.05 && Math.min(...this.loads)>.01 && !this.onDeck && !this.external;
      this.currentHold = held ? this.currentHold+1 : 0;
      this.heldTicks = Math.max(this.heldTicks, this.currentHold);
      this.minGap = Math.min(this.minGap, this.clearance);
    }
    this.tick++;
    if (++this.phaseTick < plan.ticks+plan.pause) return;
    if (plan.phase==='slip') {
      mj.mj_kinematics(m,d);
      this.drop = this.startHeight-d.xipos[3*body+2];
      m.geom_condim.set(this.contactDimensions);
      this.mode='done';
      return;
    }
    if (plan.phase==='replace') this.deckBeforeRelease = this.onDeck;
    if (++this.phaseIndex === this.program.length) {
      const v = m.jnt_dofadr[m.body_jntadr[body]];
      this.error = Math.hypot(...this.origin.map((x,i) => d.xpos[3*body+i]-x));
      this.replaced = this.deckBeforeRelease && this.onDeck && !this.external && !this.loads.some(Boolean)
        && this.error<=.005 && Math.hypot(...d.qvel.slice(v,v+3))<.003;
      this.mode = 'done';
    }
    this.phaseTick = 0;
  }

  post() {
    const {d, dt} = this;
    postMessage({type:'state', name:this.name, mode:this.mode, phase:this.program[this.phaseIndex]?.phase,
                 time:this.tick*dt, duration:this.duration*dt, clearance:this.clearance,
                 held:this.heldTicks*dt, minGap:this.minGap, error:this.error, replaced:this.replaced,
                 slip:this.slip, drop:this.drop,
                 otherContact:this.otherContact, adjusted:this.adjusted,
                 loads:this.mode==='done' ? this.forceSum.map(n=>n/this.forceSamples) : this.loads,
                 positions:d.xpos.slice(), rotations:d.xquat.slice()});
  }
}

let sim, previous, published, timer;
function fail(error) {
  clearInterval(timer);
  postMessage({type:'error', message:String(error.message || error)});
}

function advance() {
  try {
    const now = performance.now();
    const ticks = Math.min(50, Math.floor(now-previous));
    previous = Math.max(now-1, previous+ticks);
    if (sim.mode!=='running' && (sim.mode!=='ready' || (!sim.drag && !sim.settle))) return;
    for (let i=0; i<ticks && sim.mode!=='done'; i++) sim.step();
    if (now-published>=30 || sim.mode==='done' || (!sim.settle && sim.mode==='ready')) {
      sim.post();
      published = now;
    }
  } catch (error) { fail(error); }
}

self.onmessage = async ({data}) => {
  try {
    if (data.type==='load') {
      sim = new Bench(await library, data.spec);
      sim.reset(data.name);
      postMessage({type:'loaded', bodies:sim.bodies});
      previous = published = performance.now();
      timer = setInterval(advance, 16);
    } else if (data.type==='reset') sim.reset(data.name);
    else if (data.type==='pause' && sim.mode==='running') sim.mode = 'paused';
    else if (data.type==='drag' && sim.mode==='ready') {
      sim.drag = data.drag;
      if (sim.drag) sim.adjusted = true;
      sim.settle = 1300;
    } else if (data.type==='play') {
      if (sim.mode==='done') sim.reset(sim.name);
      if (sim.mode==='ready') sim.start(Boolean(data.slip));
      sim.mode = sim.mode==='running' ? 'paused' : 'running';
      previous = performance.now();
    }
    sim.post();
  } catch (error) { fail(error); }
};
