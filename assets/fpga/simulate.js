// Browser implementation of fpga/task.py and fpga/policy.py. All distances are in metres.
const switches = ['SW1', 'SW2', 'SW3', 'SW4'];
const axes = ['x', 'y', 'z'];
const clamp = (x, min, max) => Math.min(max, Math.max(min, x));
const round = (value, digits) => Number(value.toFixed(digits));

function id(model, kind, name) {
  const object = model[kind](name);
  try { return object.id; }
  finally { object.delete(); }
}

function connected(site, pins) {
  function seated(a, b) {
    const p = site(a), q = site(b);
    return Math.hypot(...p.map((value, i) => value - q[i])) < .0001;
  }
  const lead = name => seated('logic/' + name, 'loom/port_' + name) &&
    seated('loom/tip_' + name, 'dut/J23_' + pins[name]);
  return seated('power/micro_b', 'dut/P1_usb') && seated('data/micro_b', 'logic/usb') &&
    (lead('GND0') || lead('GND1')) && ['CH0', 'CH1', 'CH2', 'CH3'].every(lead);
}

// Only contact between the spherical tip and the requested plunger is valid.
function contactForce(mj, model, data, head, tip, plunger, wrench) {
  if (!data.ncon) return 0;
  let force = 0;
  const contacts = data.contact;
  try {
    for (let i = 0; i < contacts.size(); i++) {
      const contact = contacts.get(i);
      try {
        const a = contact.geom1, b = contact.geom2;
        if (model.geom_bodyid[a] !== head && model.geom_bodyid[b] !== head) continue;
        mj.mj_contactForce(model, data, i, wrench);
        const normal = wrench.GetView()[0];
        if (normal <= 1e-6) continue;
        if (!((a === tip && b === plunger) || (a === plunger && b === tip))) return -1;
        force += normal;
      } finally { contact.delete(); }
    }
  } finally { contacts.delete(); }
  return force;
}

// The controller observes the target error and the lift request. It never reads the hidden fault.
function controller(key, home, target, lift, limits, increment) {
  const delta = key.map((v, i) => Math.fround((v - home[i] - target[i]) * 1000));
  const depth = -delta[2];
  if (lift || Math.hypot(delta[0], delta[1]) > .02) {
    if (depth < .5) delta[0] = delta[1] = 0;
    delta[2] = Math.fround(delta[2] + .9);
  } else {
    delta[2] = Math.fround(delta[2] - .34);
    if (depth < .28) delta[2] = Math.max(delta[2], Math.fround(-.035));
  }
  return delta.map((value, i) => {
    const action = Math.fround(clamp(value / increment[i], -1, 1));
    return clamp(target[i] + action * increment[i] * .001, limits[2*i], limits[2*i+1]);
  });
}

export function simulate(mj, model, bench, task, seed) {
  const data = new mj.MjData(model);
  const wrench = new mj.DoubleBuffer(6);
  try {
    const start = task.starts[seed];
    const sequence = task.sequence.map(name => switches.indexOf(name));
    const [minimum, maximum] = task.high_ms.map(ms => ms / 1000);
    const tip = id(model, 'geom', 'tip');
    const head = id(model, 'body', 'carriage');
    const plunger = switches.map(s => id(model, 'geom', `dut/${s}_cap__Plunger`));
    const qpos = name => model.jnt_qposadr[id(model, 'jnt', name)];
    const travel = switches.map(s => qpos('dut/' + s));
    const position = axes.map(qpos);
    const tcp = id(model, 'site', 'tcp') * 3;
    function site(name) {
      const at = id(model, 'site', name) * 3;
      return Array.from(data.site_xpos.slice(at, at + 3));
    }
    mj.mj_forward(model, data);
    if (!connected(site, bench.truth.j23)) throw Error('The fixture failed its wiring check.');
    const home = site('tcp');
    const keys = switches.map(s => site(`dut/${s}_top`));
    const target = keys[sequence[0]].map((value, i) => value - home[i] + start.offset[i]);
    position.forEach((index, i) => { data.qpos[index] = data.ctrl[i] = target[i]; });
    mj.mj_forward(model, data);
    const substeps = Math.round(.005 / model.opt.timestep);
    const seen = new Set();
    const edges = [], widths = [], frames = [];
    let stage = 0, lift = false, rise = null, force = 0, peak = 0, deepest = 0;
    let failure = null, reported = null, success = false;
    let signals = [0, 0, 0, 0], green = false;
    function logic(mask) {
      const [greenN, parity] = bench.truth.ledg_n_and_parity[mask];
      green = !greenN;
      const values = [parity, mask >> 1 & 1, mask >> 2 & 1, mask >> 3 & 1];
      if (start.open) values[start.open] = 0;
      values.forEach((value, channel) => {
        if (signals[channel] === value) return;
        edges.push([round(data.time, 7), channel, value]);
        if (channel && value) seen.add(channel);
      });
      signals = values;
    }
    // Time (ms), XYZ tip position and each button's travel (mm), force (N), completed presses.
    function snapshot() {
      const mm = v => round(v * 1000, 5);
      frames.push([round(data.time * 1000, 4), ...position.map((q, i) => mm(home[i] + data.qpos[q])),
        ...travel.map(q => mm(data.qpos[q])), round(force, 4), stage]);
    }
    function sample(key) {
      force = contactForce(mj, model, data, head, tip, plunger[key], wrench);
      const depth = data.qpos[travel[key]];
      peak = Math.max(peak, force);
      deepest = Math.max(deepest, depth);
      if (force < 0) return 'off_target_contact';
      if (force > 5.3) return 'excess_force';
      if (depth > .000225) return 'overtravel';
      if (rise === null && depth >= .0002 && force > 0) {
        if (lift) return 'repeated_pulse';
        logic(1 << key);
        if (!signals[0] || signals[key] !== Number(key !== start.open) || (key === 0 && !green)) return 'missing_signal';
        rise = data.time;
      }
      if (rise !== null) {
        const high = data.time - rise;
        if (high > maximum) return 'pulse_too_long';
        lift = high >= minimum;
        if (depth <= .00006) {
          logic(0);
          if (!lift) return 'pulse_too_short';
          widths.push(round(high * 1000, 4));
          rise = null;
        }
      }
      if (lift && rise === null && !force && depth < .00001 && data.site_xpos[tcp+2] >= keys[key][2] + .0004) {
        if (green || signals.some(Boolean)) return 'stuck_high';
        stage++;
        lift = false;
        success = !task.fault && stage === sequence.length;
      }
      return null;
    }
    snapshot();
    let steps = 0;
    while (!failure && !success && steps < Math.round(task.seconds / .005)) {
      steps++;
      const reporting = stage === sequence.length;
      const key = sequence[Math.min(stage, sequence.length - 1)];
      const desired = reporting ? target : controller(keys[key], home, target, lift, model.actuator_ctrlrange, task.increments_mm);
      const delta = desired.map((v, i) => (v - target[i]) / substeps);
      for (let k = 1; k <= substeps; k++) {
        for (let i = 0; i < 3; i++) data.ctrl[i] = target[i] += delta[i];
        mj.mj_step(model, data);
        const before = edges.length;
        failure = sample(key);
        if (k % 40 === 0 || edges.length !== before || success || failure) snapshot();
        if (success || failure) break;
      }
      if (reporting && !failure) {
        const missing = [1, 2, 3].filter(i => !seen.has(i));
        reported = missing.length === 1 ? missing[0] : null;
        success = reported === start.open;
        if (!success) failure = 'incorrect_channel';
      }
    }
    return {frames, edges, steps, reported, completed:stage, pulse_ms:widths, time_s:round(data.time, 7),
      peak_force_N:peak, peak_travel_m:deepest, is_success:success, failure:success ? null : failure || 'timeout'};
  } finally {
    wrench.delete();
    data.delete();
  }
}
