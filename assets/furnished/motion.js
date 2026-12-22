// Playback of the joint tracks written by mobile_lab.motion. Geometry stays
// in model coordinates. All returned body frames are world-space WXYZ poses.
function multiply([a, b, c, d], [w, x, y, z]) {
  return [
    a*w - b*x - c*y - d*z, a*x + b*w + c*z - d*y,
    a*y - b*z + c*w + d*x, a*z + b*y - c*x + d*w
  ];
}

function rotate([w, x, y, z], [a, b, c]) {
  const u = 2*(y*c - z*b), v = 2*(z*a - x*c), t = 2*(x*b - y*a);
  return [a + w*u + y*t - z*v, b + w*v + z*u - x*t, c + w*t + x*v - y*u];
}

function axisAngle(axis, angle) {
  const half = angle / 2, s = Math.sin(half);
  return [Math.cos(half), s*axis[0], s*axis[1], s*axis[2]];
}

function quaternion(values, index) {
  const q = values.slice(index, index + 4);
  const norm = Math.hypot(...q);
  return q.map(v => v / norm);
}

function rotation(a, b, index, fraction) {
  const start = quaternion(a, index);
  if (!fraction) return start;
  const end = quaternion(b, index);
  const dot = start.reduce((sum, v, i) => sum + v*end[i], 0);
  const angle = Math.acos(Math.min(1, Math.abs(dot)));
  if (angle < 1e-8) return start;
  const divisor = Math.sin(angle);
  const first = Math.sin((1-fraction)*angle) / divisor;
  const last = Math.sin(fraction*angle) / divisor * (dot < 0 ? -1 : 1);
  return start.map((v, i) => first*v + last*end[i]);
}

function worldFrames(model, a, b, fraction, mast) {
  const scalar = i => a[i] + fraction*(b[i]-a[i]);
  const pose = {0: [0, 0, 0, 1, 0, 0, 0]};
  for (let i = 1; i < model.bodies.length; i++) {
    const body = model.bodies[i];
    const parent = pose[body.parent];
    const parentQ = parent.slice(3);
    let xyz = rotate(parentQ, body.pos).map((v, k) => v + parent[k]);
    let local = body.quat;
    if (i === model.gimbal) {
      const radians = Math.PI / 180;
      local = multiply(axisAngle([0, 0, 1], mast[0]*radians),
                       axisAngle([1, 0, 0], (90-mast[1])*radians));
    }
    let q = multiply(parentQ, local);
    for (const {kind, at, ref, axis, pivot} of body.joints) {
      if (kind === 'free') {
        xyz = [scalar(at), scalar(at+1), scalar(at+2)];
        q = rotation(a, b, at+3, fraction);
      } else if (kind === 'slide') {
        const shift = rotate(q, axis);
        const distance = scalar(at) - ref;
        xyz = xyz.map((v, k) => v + shift[k]*distance);
      } else {
        // A hinge's pivot can be offset from the body origin. A subsequent
        // joint on the same body acts in the already transformed frame.
        const turn = kind === 'ball' ? rotation(a, b, at, fraction)
                                     : axisAngle(axis, scalar(at) - ref);
        const origin = rotate(q, pivot);
        q = multiply(q, turn);
        const shifted = rotate(q, pivot);
        xyz = xyz.map((v, k) => v + origin[k] - shifted[k]);
      }
    }
    pose[i] = [...xyz, ...q];
  }
  return pose;
}

function decodeTracks(model, bytes, offset) {
  const count = model.clock.length - 1;
  const tracks = model.tracks.map(([initial, width]) => {
    const values = new Float64Array(width ? count+1 : 1);
    let value = initial;
    values[0] = value / model.scale;
    if (!width) return values;
    for (let i = 0; i < count; i++) {
      let code = 0;
      for (let plane = width-1; plane >= 0; plane--) {
        code = 256*code + bytes[offset + plane*count + i];
      }
      // Arithmetic, not 32-bit bitwise operators, preserves long rotations.
      value += code % 2 ? -(code+1)/2 : code/2;
      values[i+1] = value / model.scale;
    }
    offset += width*count;
    return values;
  });
  if (offset !== bytes.length) throw new Error('Incomplete motion data.');
  return index => tracks.map(track => track.length === 1 ? track[0] : track[index]);
}

function localPoint(point, coords, index) {
  const offset = point.slice(0, 3).map((v, i) => v - coords[index+i]);
  const [w, x, y, z] = quaternion(coords, index+3);
  return rotate([w, -x, -y, -z], offset);
}

function liquidFrame(start, end, fraction, film, pose, a, b) {
  if (!fraction || start === end) return start;
  const frame = {};
  for (const [name, values] of Object.entries(start)) {
    const next = end[name];
    const attached = film?.names.includes(name);
    // Airborne particles occupy reusable drawing slots. Their indices do
    // not identify individual droplets between frames.
    if (name.includes('/drop') && !attached) {
      frame[name] = values;
      continue;
    }
    const mixed = next ? values.map((v, k) => v + fraction*(next[k]-v)) : [...values];
    if (attached) {
      // Surface beads follow the sample as it turns. Blend their offsets
      // in its local frame to avoid cutting across the silicon surface.
      const sample = pose[film.sample];
      const u = localPoint(values, a, film.at);
      const v = next ? localPoint(next, b, film.at) : u;
      const offset = rotate(sample.slice(3), u.map((x, k) => x + fraction*(v[k]-x)));
      for (let k = 0; k < 3; k++) mixed[k] = sample[k] + offset[k];
    }
    frame[name] = mixed;
  }
  return frame;
}

// The chuck makes five turns between 100 ms frames at 3,000 rpm.
// Move both bounding chip poses into the measured spindle phase before
// interpolating. This preserves small seal movements and off-centre orbit.
function spinSample(record, time, a, b) {
  const {angles, center, sample, spindle} = record.encoder;
  const tick = (time-record.spin)*100;
  if (tick<0 || tick>=angles.length-1) return;
  const i = Math.floor(tick);
  const angle = angles[i] + (tick-i)*(angles[i+1]-angles[i]);
  for (const coordinates of [a,b]) {
    const turn = axisAngle([0,0,1],angle-coordinates[spindle]);
    const offset = center.map((x,k)=>coordinates[sample+k]-x);
    const position = rotate(turn,offset).map((v,k)=>v+center[k]);
    const orientation = multiply(turn,quaternion(coordinates,sample+3));
    coordinates[spindle] = angle;
    coordinates.splice(sample,7,...position,...orientation);
  }
}

function playback(model, coordinates) {
  const {clock, attempts, masts, liquids} = model;
  function range(attempt) {
    const span = attempts[attempt];
    if (!span) throw new RangeError('Unknown attempt ' + attempt);
    return span;
  }
  function duration(attempt) {
    return clock[range(attempt)[1]-1][0];
  }
  function bracket(attempt, seconds, move) {
    const [begin, end] = range(attempt);
    const time = Math.min(duration(attempt), Math.max(clock[begin][0], seconds));
    let low = begin, high = end;
    while (low < high) {
      const mid = Math.floor((low + high) / 2);
      if (clock[mid][0] <= time) low = mid+1;
      else high = mid;
    }
    let left = low-1;
    // Multiple camera commands or observations can have the same timestamp.
    // Keep them all and optionally select an exact observation by move ID.
    if (move != null && clock[left][0] === time) {
      for (let i = left; i >= begin && clock[i][0] === time; i--) {
        if (clock[i][1] === move) {
          left = i;
          break;
        }
      }
    }
    const right = clock[left][0] === time ? left : low;
    return {time,left,right};
  }
  function sampleAtOrAfter(attempt, seconds) {
    return clock[bracket(attempt,seconds).right][0];
  }
  function at(attempt, seconds, move, coater) {
    const {time,left,right} = bracket(attempt,seconds,move);
    const fraction = right === left ? 0 : (time-clock[left][0]) / (clock[right][0]-clock[left][0]);
    // Mast angles change instantly when the command for this interval starts.
    const mast = masts[clock[right][2]];
    const a = coordinates(left), b = fraction ? coordinates(right) : a;
    if (fraction && coater?.encoder) spinSample(coater,time,a,b);
    // A press and release can fit entirely between two poses. During
    // dispenser contact, use the finer steps from control re-execution.
    const press = fraction && coater?.presses?.find(({ticks}) =>
      ticks[0] <= time && time < ticks.at(-1));
    let pose;
    if (press) {
      const {ticks,qpos}=press;
      const j=ticks.findIndex(t=>t>time);
      const blend=(time-ticks[j-1])/(ticks[j]-ticks[j-1]);
      pose=worldFrames(model,qpos[j-1],qpos[j],blend,mast);
    } else pose=worldFrames(model,a,b,fraction,mast);
    const state = {time, move:clock[right][1], mast, pose, digits:model.digits?.[clock[left][4]]};
    if (model.probe) {
      // A meter reading belongs to one contact state at an actual physics tick.
      state.probe = model.probe[clock[left][3]];
    } else {
      state.liquid = liquidFrame(liquids[clock[left][3]], liquids[clock[right][3]],
                                 fraction, model.film, pose, a, b);
    }
    return state;
  }
  return {attempts: Object.keys(attempts).map(Number), duration, sampleAtOrAfter, at};
}

export async function fetchAsset(url) {
  const response = await fetch(url);
  if (![502,503,504].includes(response.status)) return response;
  await new Promise(resolve=>setTimeout(resolve,750));
  return fetch(url,{cache:'reload'});
}

export async function loadMotion(url) {
  const response = await fetchAsset(url);
  if (!response.ok) throw new Error('Motion download failed (' + response.status + ').');
  let bytes = new Uint8Array(await response.arrayBuffer());
  // Some servers send Content-Encoding and the browser decodes it for us.
  if (bytes[0] === 0x1f && bytes[1] === 0x8b) {
    const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));
    bytes = new Uint8Array(await new Response(stream).arrayBuffer());
  }
  const end = bytes.indexOf(10);
  if (end < 0) throw new Error('Missing motion header.');
  const model = JSON.parse(new TextDecoder().decode(bytes.subarray(0, end)));
  if (model.version !== 1) throw new Error('Unsupported motion format.');
  return playback(model, decodeTracks(model, bytes, end+1));
}
