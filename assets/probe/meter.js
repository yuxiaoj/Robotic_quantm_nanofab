// Two-wire source meter. The only drive in this module is the temporary
// grip on a coupling nut. MuJoCo resolves the cable, studs, spring and seat.
const terminals = ['HI', 'LO'];
const states = ['open', 'short', 'turn', 'valid'];
const glyphs = [63, 6, 91, 79, 102, 109, 125, 7, 127, 111];
const length = .00134;
const area = .0001 * 100e-9;
const strip = 1.09e-6 * length / area;
const compliance = .100;
const current = .0001;
const seat = .00935;
const lock = .00985;
const quarter = Math.PI/2;

const round = value => Number(value.toFixed(3));
const pathOhms = i => (i%2 ? .150 : .195) + .003;
const tipOhms = force => .1 * Math.cbrt(.003/force);
const xyz = (arr, index) => Array.from(arr.subarray(3*index,3*index+3));
const distance = (p, q) => Math.hypot(p[0]-q[0],p[1]-q[1],p[2]-q[2]);
const offsetZ = (p, z) => [p[0],p[1],p[2]+z];

function masks(value) {
  if (value == null) return Array(6).fill(64);
  const text = value.toFixed(3).replace('.','').padStart(6);
  const bits = [...text].map(c => c === ' ' ? 0 : glyphs[Number(c)]);
  bits[2] |= 128;
  return bits;
}

function circuit(pins, latches, contacts, touched) {
  const {HI:hi, LO:lo} = pins;
  const reading = {
    success:false, status:'open', hi:latches.HI ?? null, lo:latches.LO ?? null,
    voltage_v:compliance, current_a:0, resistance_ohm:null,
    leads_ohm:null, contacts_ohm:null, strip_ohm:null,
    apparent_resistivity_ohm_m:null, resistivity_ohm_m:null
  };
  if (!hi || !lo || hi === lo) return reading;
  const a = contacts[hi], b = contacts[lo];
  let short = touched, tips = 0;
  if (!touched) {
    if (!a || !b || ![1,2].includes(a[0]) || ![1,2].includes(b[0])) return reading;
    if (a[1] < .0001 || b[1] < .0001) return reading;
    short = a[0] === b[0];
    tips = tipOhms(a[1]) + tipOhms(b[1]);
  }
  const leads = pathOhms(hi) + pathOhms(lo);
  const load = leads + tips + (short ? 0 : strip);
  const amps = Math.min(current, compliance/load);
  const volts = amps*load;
  const measured = volts/amps;
  const valid = !short && hi === reading.hi && lo === reading.lo;
  Object.assign(reading, {
    status:short ? 'short' : valid ? 'valid' : 'turn',
    success:valid, voltage_v:volts, current_a:amps,
    resistance_ohm:measured, leads_ohm:leads, contacts_ohm:tips
  });
  if (valid) {
    reading.strip_ohm = measured - leads - tips;
    reading.apparent_resistivity_ohm_m = measured*area/length;
    reading.resistivity_ohm_m = reading.strip_ohm*area/length;
  }
  return reading;
}

// Position-controlled item fixture, following mobile_lab/probe/mating.py.
class Move {
  constructor(smu, plug, target, occupied) {
    this.plug = plug;
    this.target = target;
    this.time = 0;
    const d = this.d = smu.d;
    const p = xyz(d.xpos,plug.nut);
    const q = Array.from(d.xquat.subarray(4*plug.nut,4*plug.nut+4));
    this.stops = [{time:0,p,q}];
    if (occupied) this.withdraw(smu.mouth[occupied]);
    if (target) {
      const at = smu.mouth[target];
      this.transfer(at);
      this.add(.25, offsetZ(at,-.00855));
      this.add(.12, offsetZ(at,-.00915), .46);
      this.add(.28, offsetZ(at,-.01049), 1.34);
      this.add(.16, offsetZ(at,-.01045), quarter);
      this.add(.12, offsetZ(at,-lock), quarter);
    } else {
      this.transfer(offsetZ(plug.rest,.012));
      this.add(.22, plug.rest);
    }
    this.advance(0);
    d.eq_active[plug.fixture] = 1;
  }

  add(seconds, p, turn = 0) {
    const before = this.stops.at(-1);
    let q = [Math.cos(turn/2), 0, 0, -Math.sin(turn/2)];
    if (before.q[0]*q[0]+before.q[3]*q[3] < 0) q = q.map(v => -v);
    this.stops.push({time:before.time+seconds,p,q});
  }

  transfer(end) {
    const p = this.stops.at(-1).p;
    const high = 1.101;
    const detour = this.plug.i%2 === 0 || p[0]*end[0] < 0;
    const y = detour ? -.012 : .031;
    this.add(.22, [p[0],p[1],high]);
    if (detour) this.add(.18, [p[0],y,high]);
    this.add(Math.max(.35,3*Math.abs(p[0]-end[0])), [end[0],y,high]);
    this.add(.22, offsetZ(end,.004));
  }

  withdraw(at) {
    const k = this.plug.nut*9;
    const yaw = -Math.atan2(this.d.xmat[k+3],this.d.xmat[k]);
    const base = Math.floor((yaw+.25)/Math.PI)*Math.PI;
    if (yaw-base >= 1.34) {
      this.add(.16, offsetZ(at,-.01055), base+quarter);
      this.add(.15, offsetZ(at,-.01049), base+1.34);
    }
    if (yaw-base > .08) this.add(.35, offsetZ(at,-.00855), base);
    this.add(.22, offsetZ(at,.005), base);
  }

  advance(dt) {
    const {stops, d, plug} = this;
    this.time += dt;
    if (this.time >= stops.at(-1).time+.10) {
      d.eq_active[plug.fixture] = 0;
      return true;
    }
    let i = 1;
    while (i+1 < stops.length && stops[i].time < this.time) i++;
    const a = stops[i-1], b = stops[i];
    const u = Math.min((this.time-a.time)/(b.time-a.time),1);
    const weight = u*u*(3-2*u);
    const blend = (start,end) => start.map((v,j) => v+weight*(end[j]-v));
    const q = blend(a.q,b.q);
    const norm = Math.hypot(...q);
    d.mocap_pos.set(blend(a.p,b.p),3*plug.grip);
    d.mocap_quat.set(q.map(v => v/norm),4*plug.grip);
    return false;
  }
}

export class Meter {
  constructor(mj, m, d) {
    this.d = d;
    const id = (kind, name) => {
      const n = mj.mj_name2id(m, mj.mjtObj['mjOBJ_'+kind].value, name);
      if (n < 0) throw Error('Source meter model is missing '+name);
      return n;
    };
    this.mouth = {};
    for (const name of terminals) this.mouth[name] = xyz(d.xpos, id('BODY','smu/'+name));
    this.plugs = [1,2,3,4].map(i => {
      const tag = 'probe/'+i+'/';
      const point = id('GEOM',tag+'point');
      const hand = id('BODY',tag+'fixture');
      const cable = 'scene/'+tag+'lead/';
      return {
        i, point, radius:m.geom_size[3*point],
        nut:id('BODY',tag+'bayonet'), body:id('BODY',tag+'plug'),
        slide:m.jnt_qposadr[id('JOINT',tag+'push')],
        fixture:id('EQUALITY',tag+'fixture'), grip:m.body_mocapid[hand],
        rest:xyz(m.body_pos,hand),
        start:id('EQUALITY',cable+'start'), end:id('EQUALITY',cable+'end')
      };
    });
    this.reset();
  }

  reset(frame) {
    this.drive = null;
    for (const plug of this.plugs) this.d.eq_active[plug.fixture] = 0;
    this.message = '';
    this.update(0, {});
    if (frame) this.reading = {...frame};
  }

  get busy() { return !!this.drive; }

  connect(i, target = i <= 2 ? 'HI' : 'LO') {
    if (this.busy || !this.plugs[i-1] || !terminals.includes(target)) return;
    const occupied = terminals.find(name => this.pins[name] === i);
    if ((this.pins[target] && this.pins[target] !== i) || (occupied && occupied !== target)) {
      this.message = 'Release the occupied terminal first.';
      return;
    }
    if (this.reading[target.toLowerCase()] === i) return;
    this.drive = new Move(this,this.plugs[i-1],target,occupied);
    this.message = 'Connecting lead '+i+' to '+target+'…';
  }

  disconnect(i) {
    if (this.busy || !this.plugs[i-1]) return;
    const occupied = terminals.find(name => this.pins[name] === i);
    this.drive = new Move(this,this.plugs[i-1],null,occupied);
    this.message = 'Returning lead '+i+' to its cradle…';
  }

  update(dt, contacts) {
    const {d} = this;
    const pins = this.pins = {};
    const latches = {};
    for (const name of terminals) {
      const [x,y,z] = this.mouth[name];
      for (const plug of this.plugs) {
        if (!d.eq_active[plug.start] || !d.eq_active[plug.end]) continue;
        const n = plug.nut*3, k = plug.nut*9;
        if (Math.hypot(d.xpos[n]-x,d.xpos[n+1]-y) >= .0003) continue;
        if (d.xmat[k+8] <= Math.cos(Math.PI/60)) continue;
        const pinDepth = z-d.xpos[3*plug.body+2];
        if (pinDepth < .005 || pinDepth > seat+.00025) continue;
        pins[name] = plug.i;
        const yaw = -Math.atan2(d.xmat[k+3],d.xmat[k])*180/Math.PI;
        const angle = (yaw+180)%180;
        if (Math.abs(z-d.xpos[n+2]-lock) < .00025 &&
            Math.abs(angle-90) < 8 && d.qpos[plug.slide] > .0003) latches[name] = plug.i;
      }
    }
    let touched = false;
    if (pins.HI && pins.LO) {
      const a = this.plugs[pins.HI-1], b = this.plugs[pins.LO-1];
      touched = distance(xyz(d.geom_xpos,a.point),xyz(d.geom_xpos,b.point)) <= a.radius+b.radius;
    }
    this.reading = circuit(pins,latches,contacts,touched);
    if (this.drive?.advance(dt)) {
      const {plug,target} = this.drive;
      this.message = '';
      if (target && latches[target] !== plug.i) {
        this.message = 'Lead '+plug.i+' failed to latch on '+target+'.';
      }
      if (!target && distance(xyz(d.xpos,plug.nut),plug.rest) > .001) {
        this.message = 'Lead '+plug.i+' missed its cradle.';
      }
      this.drive = null;
    }
  }

  score() { return {...this.reading}; }
  frame() { return this.score(); }

  display() {
    const row = this.reading;
    return {
      status:row.status, voltage_mV:round(1e3*row.voltage_v), current_uA:round(1e6*row.current_a),
      resistance_ohm:row.resistance_ohm == null ? null : round(row.resistance_ohm),
      resistivity_ohm_m:row.resistivity_ohm_m
    };
  }

  panels() {
    const row = this.display();
    return [...masks(row.voltage_mV), ...masks(row.current_uA),
            ...masks(row.resistance_ohm), 1 << states.indexOf(row.status)];
  }
}
