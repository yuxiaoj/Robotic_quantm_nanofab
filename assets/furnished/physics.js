// Mechanical inspection in MuJoCo 4.0.1 WASM. Native tasks use 3.5 and
// run instrument clocks, contact checks and robot control in Python.
import loadMuJoCo from '../../vendor/mujoco/mujoco.js';

async function readModel(url, signal) {
  const response = await fetch(url, {signal});
  if (!response.ok) throw Error(`Room model download failed (${response.status}).`);
  const bytes = new Uint8Array(await response.arrayBuffer());
  // Some hosts apply Content-Encoding and the browser has already inflated it.
  if (bytes[0] !== 31 || bytes[1] !== 139) return JSON.parse(new TextDecoder().decode(bytes));
  const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));
  return new Response(stream).json();
}

function compile(mj, spec) {
  const files = [];
  try {
    for (const [name, contents] of Object.entries(spec.files)) {
      mj.FS.writeFile(name, Uint8Array.from(atob(contents), char => char.charCodeAt(0)));
      files.push(name);
    }
    return mj.MjModel.from_xml_string(spec.xml);
  } finally {
    for (const file of files) mj.FS.unlink(file);
  }
}

function cross(a, b) {
  return [a[1]*b[2] - a[2]*b[1], a[2]*b[0] - a[0]*b[2], a[0]*b[1] - a[1]*b[0]];
}

function limit(vector, maximum) {
  const magnitude = Math.hypot(...vector);
  return magnitude > maximum ? vector.map(x => x * maximum / magnitude) : vector;
}

class Room {
  constructor(mj, spec, probeClass, preset) {
    this.mj = mj;
    this.spec = spec;
    const m = this.m = compile(mj, spec);
    try {
      if (m.nbody !== spec.bodies.length || m.nq !== spec.qpos.length ||
          m.neq !== spec.active.length || m.nu !== spec.ctrl.length) {
        throw Error('Room dimensions differ from the exported model.');
      }
      this.movable = new Set();
      spec.bodies.forEach((name, i) => {
        const handle = m.body(i);
        const actual = handle.name;
        handle.delete();
        if (name !== actual) throw Error(`Body order mismatch at ${name}.`);
        if (m.body_weldid[i] !== 0) this.movable.add(i);
      });
      this.opt = m.opt;
      this.dt = this.opt.timestep;
      this.d = new mj.MjData(m);
      this.wrench = new mj.DoubleBuffer(6);
      this.reset(preset);
      if (probeClass) {
        this.probe = new probeClass(mj, m, this.d);
        this.probe.reset(spec.presets[preset]?.probe);
      }
    } catch (error) {
      this.dispose();
      throw error;
    }
  }

  dispose() {
    this.probe?.dispose();
    this.wrench?.delete();
    this.d?.delete();
    this.m.delete();
  }

  reset(preset) {
    const {mj, m, d, spec} = this;
    const initial = spec.presets?.[preset] ?? spec;
    mj.mj_resetData(m, d);
    d.qpos.set(initial.qpos);
    d.ctrl.set(initial.ctrl);
    d.eq_active.set(initial.active);
    if (initial.qvel) d.qvel.set(initial.qvel);
    this.steps = 0;
    this.release();
    this.picked = null;
    mj.mj_forward(m, d);
    this.probe?.reset(initial.probe);
  }

  grab(body, local, target) {
    this.release();
    const {m} = this;
    if (!this.movable.has(body)) return;
    // Effective inverse masses include the attached links of a hinge or cord.
    // Reduce the damping mass when the pull has leverage about the COM.
    const inverse = m.body_invweight0[2*body];
    const mass = inverse > 0 ? 1 / inverse : m.body_mass[body];
    const arm = Math.hypot(...local.map((x, i) => x - m.body_ipos[3*body+i]));
    const pointMass = 1 / (1/mass + arm*arm*m.body_invweight0[2*body+1]);
    const wire = this.spec.bodies[body].includes('/wire/');
    const stiffness = Math.min(5500, 1800*mass + (wire ? 3 : 0));
    const damping = 2*Math.sqrt(stiffness * Math.min(pointMass, 35));
    const maximum = Math.min(150, 32*mass + (wire ? .42 : 0));
    this.grip = {body, local, target, stiffness, damping, maximum};
    // A pull on a strain relief or an intermediate hinge belongs to
    // the whole cable. A lid or drawer has its own moving subtree.
    const root = m.body_rootid[body];
    const lead = this.spec.bodies[root].includes('/wire/');
    const anchor = lead ? root : m.body_weldid[body];
    const ids = new Set([anchor]);
    for (let id=anchor+1; id<m.nbody; ++id) {
      if (ids.has(m.body_parentid[id])) ids.add(id);
    }
    this.picked = {body, local, origin: this.gripPoint(this.grip),
                   lead: lead ? this.cable(root, ids) : null,
                   ids, mass: m.body_subtreemass[anchor]};
  }

  cable(root, ids) {
    const {m, mj, spec} = this;
    const prefix = spec.bodies[root].split('/wire/')[0];
    const find = (type, name) => mj.mj_name2id(m, type.value, name);
    let length = 0;
    for (const body of ids) {
      if (!spec.bodies[body].startsWith(prefix + '/wire/')) continue;
      const geom = find(mj.mjtObj.mjOBJ_GEOM, spec.bodies[body]);
      // The capsule caps overlap at the joints. Count the centreline only.
      length += 2*m.geom_size[3*geom+1];
    }
    const ends = ['start', 'end'].map(side => {
      const name = prefix + '/' + side;
      const site = find(mj.mjtObj.mjOBJ_SITE, name);
      const eq = find(mj.mjtObj.mjOBJ_EQUALITY, name);
      const first = m.eq_obj1id[eq];
      const socket = ids.has(first) ? m.eq_obj2id[eq] : first;
      return {site, eq, name:spec.bodies[socket]?.split('/').at(-1)};
    });
    return {length, ends};
  }

  cableForces({length, ends}) {
    const {d} = this;
    const [a,b] = ends.map(e => 3*e.site);
    const p = d.site_xpos;
    const span = Math.hypot(p[a]-p[b], p[a+1]-p[b+1], p[a+2]-p[b+2]);
    // The first ne rows are equality constraints. Both connect and weld
    // put the three translational reactions before any rotational terms.
    const ids = d.efc_id.subarray(0, d.ne);
    const sockets = ends.map(({eq, name}) => {
      const i = ids.indexOf(eq);
      return {name, load:i < 0 ? null : Math.hypot(...d.efc_force.subarray(i,i+3))};
    });
    return {length, slack:Math.max(0,length-span), sockets};
  }

  release() {
    this.d.xfrc_applied.fill(0);
    this.grip = null;
    this.force = 0;
    this.released = this.d.time;
  }

  gripPoint({body, local}) {
    const {xpos,xmat}=this.d;
    return local.map((_, i) => {
      const row = 9*body + 3*i;
      return xpos[3*body+i] + xmat[row]*local[0] + xmat[row+1]*local[1] + xmat[row+2]*local[2];
    });
  }

  pull() {
    const {m, d, grip} = this;
    const {body, target, stiffness, damping, maximum} = grip;
    const {xipos, cvel, subtree_com} = d;
    const root = m.body_rootid[body];
    const point = this.gripPoint(grip);
    // cvel is a world-aligned twist at the tree COM. Shift it to the grip.
    const omega = cvel.subarray(6*body, 6*body+3);
    const offset = point.map((x, i) => x - subtree_com[3*root+i]);
    const spin = cross(omega, offset);
    const spring = limit(point.map((x, i) => stiffness*(target[i]-x)), maximum);
    const force = limit(spring.map((x, i) => x - damping*(cvel[6*body+3+i]+spin[i])), maximum);
    const torque = cross(point.map((x, i) => x - xipos[3*body+i]), force);
    d.xfrc_applied.set(force, 6*body);
    d.xfrc_applied.set(torque, 6*body+3);
    this.force = Math.hypot(...force);
  }

  step() {
    // A falling instrument can jerk a millimetre-scale cord taut. Shorten
    // the integration interval when a hinge turns more than ~5° in 1 ms.
    let fastest = 0;
    for (const speed of this.d.qvel) fastest = Math.max(fastest, Math.abs(speed));
    const count = Math.max(1, Math.min(8, Math.ceil(fastest*this.dt/.09)));
    this.opt.timestep = this.dt/count;
    this.probe?.beforeStep();
    for (let i = 0; i < count; ++i) {
      if (this.grip) this.pull();
      this.mj.mj_step(this.m, this.d);
    }
    this.opt.timestep = this.dt;
    if (this.probe && ++this.steps % 10 === 0) this.probe.update(10*this.dt);
  }

  idle() {
    const {m, d} = this;
    const elapsed = d.time - this.released;
    if (this.grip || this.probe?.busy || elapsed < 1) return false;
    // Cable hinges can drift long after a visible movement has settled.
    // Park a quiet room, or pause after five seconds until the next grip.
    if (elapsed > 5) return true;
    const scale = m.dof_length;
    return d.qvel.every((v, i) => Math.abs(v*scale[i]) < .003);
  }

  contacts() {
    if (!this.picked) return null;
    const {ids, body, mass, lead} = this.picked;
    const {mj, m, d, wrench} = this;
    const sleeping = d.tree_asleep[m.body_treeid[body]] >= 0;
    const reading = {mass, lead:lead && this.cableForces(lead), sleeping,
                     count:0, normal:0, shear:0, friction:null};
    if (sleeping) return reading;
    const contacts = d.contact;
    const owners = m.geom_bodyid;
    for (let i=0; i<d.ncon; i++) {
      const c = contacts.get(i);
      const [a,b] = c.geom;
      if (c.efc_address >= 0 && ids.has(owners[a]) !== ids.has(owners[b])) {
        mj.mj_contactForce(m, d, i, wrench);
        const load = wrench.GetView();
        if (load[0]>0) reading.count++;
        if (load[0]>reading.normal) {
          reading.normal = load[0];
          reading.shear = Math.hypot(load[1],load[2]);
          reading.friction = c.dim>1 ? c.friction[0] : 0;
        }
      }
      c.delete();
    }
    contacts.delete();
    return reading;
  }

  post() {
    const {mj, m, d} = this;
    const warnings = d.warning;
    for (let i = 0; i < warnings.size(); ++i) {
      const warning = warnings.get(i);
      const count = warning.number;
      warning.delete();
      if (count) throw Error('MuJoCo interrupted the physical preview. Reset the room to resume.');
    }
    mj.mj_kinematics(m, d);
    const poses = new Float32Array(7*m.nbody);
    const {xpos, xquat} = d;
    for (let i = 0; i < m.nbody; ++i) {
      poses.set(xpos.subarray(3*i, 3*i+3), 7*i);
      poses.set(xquat.subarray(4*i, 4*i+4), 7*i+3);
    }
    let travel = null;
    if (this.picked) {
      const point = this.gripPoint(this.picked);
      travel = 1000*Math.hypot(...point.map((v,i)=>v-this.picked.origin[i]));
    }
    const contact = this.inspect ? this.contacts() : null;
    postMessage({op:'pose', poses, force:this.force, time:d.time, travel, contact,
                 probe:this.probe?.read()}, [poses.buffer]);
  }
}

let library, request, room, timer, previous, published;

function stop() {
  clearTimeout(timer);
  timer = null;
}

function fail(error) {
  stop();
  room?.release();
  postMessage({op: 'error', message: error.message || String(error)});
}

// Keep the original 1 ms clock. On slower hardware let simulated time
// lag behind the clock so that move and release messages stay responsive.
function advance() {
  try {
    const start = performance.now();
    const dt = 1000*room.dt;
    previous = Math.max(previous, start - 24);
    while (previous + dt <= start && performance.now() - start < 16) {
      room.step();
      previous += dt;
    }
    if (start - published >= 30) {
      room.post();
      published = start;
      if (room.idle()) return stop();
    }
    timer = setTimeout(advance, Math.max(0, previous + 10 - performance.now()));
  } catch (error) { fail(error); }
}

function resume() {
  if (timer != null) return;
  previous = published = performance.now();
  timer = setTimeout(advance, 10);
}

async function load(url, preset) {
  stop();
  request?.abort();
  const {signal} = request = new AbortController();
  room?.dispose();
  room = null;
  try {
    library ??= loadMuJoCo();
    const [mj, spec] = await Promise.all([library, readModel(url, signal)]);
    const probe = spec.presets ? await import('../probe/monitor.js') : null;
    if (signal.aborted) return;
    room = new Room(mj, spec, probe?.Probe, preset);
    postMessage({op: 'ready', movable: [...room.movable]});
    room.post();
    resume();
  } catch (error) {
    if (!signal.aborted) fail(error);
  }
}

function point(value) {
  return value?.length === 3 && value.every(Number.isFinite);
}

self.onmessage = ({data}) => {
  try {
    if (data.op === 'load') return load(data.url, data.preset);
    if (!room) return;
    if (data.op === 'reset') {
      room.reset(data.preset);
      room.post();
      resume();
    } else if (data.op === 'command' && room.probe) {
      room.probe.command(data.name, data.value);
      room.released = room.d.time;
      room.post();
      resume();
    } else if (data.op === 'inspect') {
      room.inspect = data.open;
      room.post();
    } else if (data.op === 'grab' && point(data.local) && point(data.target)) {
      room.grab(data.body, data.local, data.target);
      resume();
    } else if (data.op === 'move' && room.grip && point(data.target)) {
      room.grip.target = data.target;
    } else if (data.op === 'release') {
      room.release();
      room.post();
    }
  } catch (error) { fail(error); }
};
