import * as THREE from 'three';
import { GLTFLoader } from './vendor/three/GLTFLoader.js';
import { OrbitControls } from './vendor/three/OrbitControls.js';
import { RoomEnvironment } from './vendor/three/RoomEnvironment.js';
import { RGBELoader } from './vendor/three/RGBELoader.js';

const $ = id => document.getElementById(id);
const h = (tag, props = {}, ...kids) => { const e = Object.assign(document.createElement(tag), props); e.append(...kids.filter(k => k != null)); return e; };
const fmt = (x, d = 1) => x == null || !Number.isFinite(x) ? '–' : x.toFixed(d);
const V = 6;
// Studio of the offline stills, in scene units (metres, Z up). Light intensities are matched to the stills by eye.
const STUDIO = { exposure: .8, room: [.16, .172, .184], floor: [.205, .215, .22], env: .35, hdriTurn: 120 * Math.PI / 180, aim: [0, -.02, .24],
  lights: [[[-.62, -.48, 1.18], [1, .965, .925], 9, true], [[.68, -.12, 1.12], [.91, .95, 1], 3, false], [[.18, .62, .88], [1, 1, 1], .6, false]] };

// Tuning knobs for the studio, e.g. ?key=10&fill=4&rear=1&env=.4&exp=.9&tm=aces (defaults are the values above).
{ const q = new URLSearchParams(location.search), num = (k, d) => q.has(k) ? +q.get(k) : d;
  STUDIO.exposure = num('exp', STUDIO.exposure); STUDIO.env = num('env', STUDIO.env); STUDIO.tm = q.get('tm') || 'aces';
  ['key', 'fill', 'rear'].forEach((k, i) => { STUDIO.lights[i][2] = num(k, STUDIO.lights[i][2]); }); }

// ------------------------------------------------------------------ worker RPC
const worker = new Worker(`./worker.js?v=${V}`, { type: 'module' });
let nextId = 0, latest = null, info = null, current = null, busy = 0;
const pending = new Map();
worker.onmessage = ({ data: d }) => {
  if (d.type === 'state') latest = d.state;
  if (d.type === 'status') $('engine').textContent = d.message;
  if (d.type === 'error' && d.reply == null) showError(d.message);
  if (d.reply != null && pending.has(d.reply)) { pending.get(d.reply)(d); pending.delete(d.reply); }
};
const rpc = (op, p = {}) => new Promise((res, rej) => { const id = ++nextId; pending.set(id, d => d.type === 'error' ? rej(Error(d.message)) : res(d)); worker.postMessage({ op, id, ...p }); });
const send = action => rpc('command', { action }).catch(e => showError(e.message));
function showError(m) { $('runtext').innerHTML = `<span class="bad">${m}</span>`; $('run').hidden = false; }

// ------------------------------------------------------------------ three.js scene (Z up, metres)
THREE.Object3D.DEFAULT_UP.set(0, 0, 1);
const low = new URLSearchParams(location.search).get('quality') === 'low';
const renderer = new THREE.WebGLRenderer({ antialias: !low });
renderer.setPixelRatio(low ? 1 : Math.min(devicePixelRatio, 2)); renderer.outputColorSpace = THREE.SRGBColorSpace;
// The live view copies the studio of the offline stills (tools/photographic_studio.py): filmic display transform, a plain
// dark-grey room, a large grey floor, the same studio HDRI for reflections and three lights in the same places.
renderer.toneMapping = STUDIO.tm === 'aces' ? THREE.ACESFilmicToneMapping : THREE.AgXToneMapping; renderer.toneMappingExposure = STUDIO.exposure;
renderer.shadowMap.enabled = !low; renderer.shadowMap.type = THREE.PCFSoftShadowMap; renderer.shadowMap.autoUpdate = false;
$('canvas').append(renderer.domElement);
const scene = new THREE.Scene();
scene.background = new THREE.Color().setRGB(...STUDIO.room, THREE.LinearSRGBColorSpace);
const pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(new RoomEnvironment(renderer), .04).texture;   // until the studio HDRI has loaded
if (!low) new RGBELoader().load(`./assets/lighting/studio_small_09_1k.hdr?v=${V}`, tex => {
  // The scene is Z up and the stills turn the HDRI 120 degrees about the vertical: bake that into the environment map.
  const dome = new THREE.Mesh(new THREE.SphereGeometry(10, 64, 32), new THREE.MeshBasicMaterial({ map: tex, side: THREE.BackSide }));
  dome.rotation.set(Math.PI / 2, 0, 0); const turn = new THREE.Group(); turn.rotation.z = STUDIO.hdriTurn; turn.add(dome);
  const s = new THREE.Scene(); s.add(turn);
  scene.environment = pmrem.fromScene(s, 0, .1, 100).texture; tex.dispose(); renderer.shadowMap.needsUpdate = true;
});
const floor = new THREE.Mesh(new THREE.CircleGeometry(60, 96), new THREE.MeshStandardMaterial({ roughness: .49, metalness: 0, envMapIntensity: STUDIO.env }));
floor.material.color.setRGB(...STUDIO.floor, THREE.LinearSRGBColorSpace); floor.position.z = -.001; floor.receiveShadow = true; scene.add(floor);
const lights = STUDIO.lights.map(([pos, color, intensity, shadow]) => {
  const l = new THREE.SpotLight(new THREE.Color().setRGB(...color, THREE.LinearSRGBColorSpace), intensity, 0, 1.0, 1, 2);
  l.position.set(...pos); l.target.position.set(...STUDIO.aim); l.castShadow = shadow && !low;
  if (l.castShadow) { l.shadow.mapSize.set(4096, 4096); l.shadow.bias = -.00008; l.shadow.normalBias = .0015; l.shadow.radius = 5; l.shadow.blurSamples = 16; }
  scene.add(l, l.target); return l;
});
const camera = new THREE.PerspectiveCamera(40, 1, .005, 50);
const controls = new OrbitControls(camera, renderer.domElement); controls.enableDamping = true;
function resize() {
  const r = $('stage').getBoundingClientRect(); renderer.setSize(r.width, r.height, false); camera.aspect = r.width / Math.max(1, r.height);
  // 60 mm lens on a 36 mm wide sensor (33.4 degrees across); on a tall window keep that across the height instead.
  camera.fov = 2 * Math.atan(.3 / Math.max(1, camera.aspect)) * 180 / Math.PI; camera.updateProjectionMatrix();
}
new ResizeObserver(resize).observe($('stage')); resize();

let model = null; // {root, nodes:[{node, id, offset}], water:[...], fx, beam, stream}
const tmpM = new THREE.Matrix4(), tmpQ = new THREE.Quaternion(), tmpP = new THREE.Vector3(), one = new THREE.Vector3(1, 1, 1);
const poseMatrix = (xpos, xquat, i, out = new THREE.Matrix4()) =>
  out.compose(tmpP.set(xpos[3 * i], xpos[3 * i + 1], xpos[3 * i + 2]), tmpQ.set(xquat[4 * i + 1], xquat[4 * i + 2], xquat[4 * i + 3], xquat[4 * i]), one);

function segment(mesh, a, b) {
  const A = new THREE.Vector3(...a), B = new THREE.Vector3(...b), d = B.clone().sub(A), L = d.length();
  mesh.visible = L > 1e-6; if (!mesh.visible) return;
  mesh.position.copy(A).addScaledVector(d, .5); mesh.scale.set(1, L, 1);
  mesh.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.normalize());
}
const rod = (color, r, opacity = 1) => new THREE.Mesh(new THREE.CylinderGeometry(r, r, 1, 10), new THREE.MeshBasicMaterial({ color, transparent: opacity < 1, opacity }));

async function fetchGLB(key, onProgress) {
  const r = await fetch(`./assets/${key}/model.glb?v=${V}`); if (!r.ok) throw Error('Could not load the 3D model');
  const total = +r.headers.get('content-length') || catalog[key].size_bytes, reader = r.body.getReader(), parts = []; let got = 0;
  for (;;) { const { done, value } = await reader.read(); if (done) break; parts.push(value); got += value.length; onProgress(got / total); }
  const buf = new Uint8Array(got); let o = 0; for (const p of parts) { buf.set(p, o); o += p.length; }
  return new Promise((res, rej) => new GLTFLoader().parse(buf.buffer, './', res, rej));
}

function bind(gltf, inf) {
  if (model) { scene.remove(model.root); model.root.traverse(o => { o.geometry?.dispose(); }); }
  const root = new THREE.Group(), conv = new THREE.Group();
  conv.rotation.x = Math.PI / 2; conv.add(gltf.scene); root.add(conv); scene.add(root); root.updateMatrixWorld(true);
  const nodes = [], debug = [];
  inf.bodies.forEach((name, id) => {
    if (!id) return;
    const node = gltf.scene.getObjectByName(name) || gltf.scene.getObjectByName(name.replace(/[\[\].:\/ ]/g, '_'));
    if (!node) return;
    const rest = poseMatrix(inf.rest.xpos, inf.rest.xquat, id), offset = rest.clone().invert().multiply(node.matrixWorld);
    const t = new THREE.Vector3().setFromMatrixPosition(offset);
    if (t.length() > 1e-3) debug.push([name, +t.length().toFixed(4)]);
    // Mocap display markers are re-parented to the world by the runtime; place their origin at the body.
    if (inf.mocap[id] >= 0 && t.length() > 1e-3) offset.setPosition(0, 0, 0);
    nodes.push({ node, id, offset });
  });
  for (const n of nodes) { root.attach(n.node); n.node.matrixAutoUpdate = false; }
  root.traverse(o => { if (o.isMesh) { o.castShadow = o.receiveShadow = true; for (const m of [].concat(o.material)) if ('envMapIntensity' in m) m.envMapIntensity = STUDIO.env; } });
  window.debugOffsets = debug;
  // Liquid: hide the static water mesh and draw a level fill per container from the live volume.
  const water = [];
  for (const c of inf.meta.liquid?.containers || []) {
    const w = gltf.scene.getObjectByName(c.body + '__water'); if (w) w.visible = false;
    const g = new THREE.CylinderGeometry(c.inner_radius_m * .985, c.inner_radius_m * .985, 1, 48); g.rotateX(Math.PI / 2);
    const mesh = new THREE.Mesh(g, new THREE.MeshPhysicalMaterial({ color: 0x8fc6ff, transparent: true, opacity: .55, roughness: .05, transmission: .2 }));
    const frame = new THREE.Group(); frame.matrixAutoUpdate = false; frame.add(mesh); root.add(frame);
    water.push({ name: c.body, id: inf.bodies.indexOf(c.body), z0: c.inner_bottom_z_m, R: c.inner_radius_m, frame, mesh });
  }
  const fx = inf.meta.fixture ? new THREE.Group() : null;
  if (fx) { fx.add(new THREE.Mesh(new THREE.SphereGeometry(.004, 16, 12), new THREE.MeshBasicMaterial({ color: 0xff8c00, transparent: true, opacity: .8 })), new THREE.AxesHelper(.03)); root.add(fx); }
  const beam = inf.meta.beam ? { a: rod(0xff2020, .0005), b: rod(0xff2020, .0005), spot: new THREE.Mesh(new THREE.SphereGeometry(1, 16, 12), new THREE.MeshBasicMaterial({ color: 0xff3030 })) } : null;
  if (beam) root.add(beam.a, beam.b, beam.spot);
  const stream = inf.meta.liquid ? rod(0x6fb4ff, .0025, .7) : null; if (stream) { stream.visible = false; root.add(stream); }
  model = { root, nodes, water, fx, beam, stream };
  // Frame the instrument like its overview still: same direction and target, 60 mm lens on a 36 mm sensor.
  const box = new THREE.Box3().setFromObject(root), size = box.getSize(new THREE.Vector3()), mid = box.getCenter(new THREE.Vector3());
  const r = Math.max(size.x, size.y, size.z), ov = inf.meta.overview;
  if (ov) {
    const t = new THREE.Vector3(...ov.target), d = new THREE.Vector3(...ov.position).sub(t).normalize();
    controls.target.copy(t); camera.position.copy(t).addScaledVector(d, ov.scale * 60 / 36 * 1.2 * 1.06); camera.userData.lens = true;
  } else { controls.target.copy(mid); camera.position.copy(mid).add(new THREE.Vector3(.55 * r, -1.05 * r, .7 * r)); }
  camera.near = r / 200; camera.far = 150; resize(); controls.update();
  // The stills' light rig is laid out for a bench-top instrument about 0.75 m across. For a larger one move the lights
  // out in proportion and raise their intensity with the square of the distance, so the lighting looks the same.
  const f = Math.max(1, r / .75), aim = new THREE.Vector3(...STUDIO.aim).multiplyScalar(f);
  lights.forEach((l, i) => {
    const [pos, , intensity] = STUDIO.lights[i];
    l.position.set(...pos).sub(new THREE.Vector3(...STUDIO.aim)).multiplyScalar(f).add(aim); l.target.position.copy(aim);
    l.intensity = intensity * f * f; l.angle = 1.15;
  });
  // Far away the floor fades into the room colour, like a studio sweep, so there is no horizon line.
  const view = camera.position.distanceTo(controls.target); scene.fog = new THREE.Fog(scene.background, view * 2.5, view * 9);
  const key = lights[0], dist = key.position.distanceTo(mid);
  key.shadow.camera.near = Math.max(.05 * f, dist - r * 1.3); key.shadow.camera.far = dist + r * 2.5; key.shadow.camera.updateProjectionMatrix();
  renderer.shadowMap.needsUpdate = true;
}

function applyState(s) {
  if (!model) return;
  for (const n of model.nodes) { poseMatrix(s.xpos, s.xquat, n.id, n.node.matrix).multiply(n.offset); n.node.matrixWorldNeedsUpdate = true; }
  for (const w of model.water) {
    const v = (s.liquid?.volumes_mL[w.name] || 0) * 1e-6, hgt = v / (Math.PI * w.R * w.R);
    poseMatrix(s.xpos, s.xquat, w.id, w.frame.matrix); w.frame.matrixWorldNeedsUpdate = true;
    w.mesh.visible = hgt > 2e-4; w.mesh.scale.set(1, 1, Math.max(hgt, 1e-4)); w.mesh.position.set(0, 0, w.z0 + hgt / 2);
  }
  if (model.fx && s.fixture) {
    model.fx.position.set(...s.fixture.position); model.fx.quaternion.set(s.fixture.quat[1], s.fixture.quat[2], s.fixture.quat[3], s.fixture.quat[0]);
    model.fx.children[0].material.color.set(s.fixture.gripped ? 0x22aa44 : 0xff8c00);
  }
  if (model.beam && s.beam) {
    const b = s.beam, end = b.spot || (b.reflected ? b.mirror_hit.map((x, i) => x + .4 * b.reflected[i]) : null);
    segment(model.beam.a, b.source, b.mirror_hit || b.source.map((x, i) => x + .5 * (inf_beam_dir()[i])));
    if (b.mirror_hit && end) segment(model.beam.b, b.mirror_hit, end); else model.beam.b.visible = false;
    model.beam.spot.visible = !!b.spot; if (b.spot) { model.beam.spot.position.set(...b.spot); model.beam.spot.scale.setScalar(Math.max(b.spot_radius_m, .0006)); }
  }
  if (model.stream) {
    const f = s.liquid?.flow; model.stream.visible = !!f;
    if (f) segment(model.stream, f.from, f.to || [f.from[0], f.from[1], info.meta.deck_height_m ?? 0]);
  }
  if (cameraView != null && s.cameras) {
    const c = s.cameras[cameraView], m = c.mat;
    camera.position.set(...c.pos); camera.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(new THREE.Vector3(m[0], m[3], m[6]), new THREE.Vector3(m[1], m[4], m[7]), new THREE.Vector3(m[2], m[5], m[8])));
    if (camera.fov !== c.fovy) { camera.fov = c.fovy; camera.updateProjectionMatrix(); }
  }
}
const inf_beam_dir = () => info.meta.beam.direction;

let lastApplied = null, lastPanel = 0, cameraView = null;
renderer.setAnimationLoop(() => {
  // A physics state can arrive before the 3D model has finished loading (info is still null then). An error thrown
  // here would stop the animation loop for good and leave the view blank, so wait for info and never let one escape.
  try {
    if (latest && info && latest !== lastApplied) {
      lastApplied = latest; applyState(latest); renderer.shadowMap.needsUpdate = true;
      if (performance.now() - lastPanel > 120) { lastPanel = performance.now(); updatePanel(latest); }
    }
    if (cameraView == null) controls.update();
    renderer.render(scene, camera);
  } catch (e) { console.error(e); }
});
$('view').onchange = e => {
  const v = e.target.value; cameraView = v === 'orbit' ? null : +v; controls.enabled = cameraView == null;
  if (cameraView == null) { camera.fov = 40; camera.updateProjectionMatrix(); if (model) bindView(); }
};
let savedView = null;
function bindView() { if (savedView) { camera.position.copy(savedView.p); controls.target.copy(savedView.t); controls.update(); } }

// ------------------------------------------------------------------ catalog and selection
const catalog = await (await fetch(`./catalog.json?v=${V}`)).json();
for (const [key, c] of Object.entries(catalog)) {
  const b = h('button', { onclick: () => select(key), title: c.title }, h('img', { src: `./assets/${key}/preview.jpg?v=${V}`, alt: '', loading: 'lazy' }),
    h('span', {}, h('b', { textContent: c.title.split('·')[0].trim() }), h('small', { textContent: `${c.tasks.length} task${c.tasks.length > 1 ? 's' : ''} · ${(c.size_bytes / 2 ** 20).toFixed(0)} MB` })));
  b.dataset.key = key; $('instruments').append(b);
}

async function select(key) {
  if (key === current) return; current = key; const token = ++busy; info = null;
  for (const b of $('instruments').children) b.setAttribute('aria-current', b.dataset.key === key);
  const c = catalog[key]; $('title').textContent = c.title; $('identity').textContent = '';
  $('poster').src = `./assets/${key}/preview.jpg?v=${V}`; $('poster').classList.remove('hidden');
  $('tasks').replaceChildren(); $('manual').replaceChildren(); $('readings').replaceChildren(); $('run').hidden = true;
  $('loading').hidden = false; const bar = $('loading').querySelector('i'), label = $('loading').querySelector('span');
  label.textContent = 'Loading 3D model…'; bar.style.width = '0';
  history.replaceState(null, '', '#' + key);
  try {
    const [loaded, gltf] = await Promise.all([rpc('load', { key }), fetchGLB(key, f => { bar.style.width = (100 * f).toFixed(0) + '%'; })]);
    if (token !== busy) return;
    info = loaded.info; cameraView = null; controls.enabled = true;
    bind(gltf, info); savedView = { p: camera.position.clone(), t: controls.target.clone() };
    $('view').replaceChildren(h('option', { value: 'orbit', textContent: 'Free orbit' }), ...info.cameras.map((n, i) => h('option', { value: i, textContent: n.replace(/_/g, ' ') })));
    $('identity').textContent = info.meta.identity?.basis || info.meta.identity?.model || '';
    buildTasks(c); buildManual();
    $('poster').classList.add('hidden'); $('loading').hidden = true;
    $('engine').textContent = 'MuJoCo 4.0.1 · WebAssembly · running on this computer';
  } catch (e) { label.textContent = 'Failed: ' + e.message; }
}

function buildTasks(c) {
  $('tasks').replaceChildren(...c.tasks.map(t => h('div', { className: 'task' },
    h('div', {}, h('b', { textContent: t.title }), h('small', { textContent: `${t.id} · native baseline ${t.native.success ? 'succeeds' : 'fails'} in ${t.native.duration_s} s` })),
    h('button', { className: 'primary', textContent: 'Run baseline', onclick: () => { $('run').hidden = false; $('runtext').textContent = 'Starting…'; rpc('baseline', { task: t.id }).catch(e => showError(e.message)); } }))));
}

// ------------------------------------------------------------------ manual controls
const sliders = []; let fxPose = null;
function slider(label, min, max, step, value, toText, oninput) {
  const out = h('output'), input = h('input', { type: 'range', min, max, step, value });
  const show = () => { out.textContent = toText(+input.value); }; show();
  input.oninput = () => { show(); oninput(+input.value); };
  const el = h('div', { className: 'ctl' }, h('label', {}, h('span', { textContent: label }), out), input);
  return { el, input, show };
}
function buildManual() {
  sliders.length = 0; const box = $('manual'); box.replaceChildren();
  const meta = info.meta, ranges = info.ranges, controls = meta.controls || [];
  const names = Object.keys(info.drives), done = new Set();
  const drivesBox = h('div');
  for (const name of names) {
    if (done.has(name)) continue;
    const pair = name.includes('_left_') ? name.replace('_left_', '_right_') : null, group = pair && names.includes(pair) ? [name, pair] : [name];
    group.forEach(n => done.add(n));
    const ctl = controls.find(c => name.startsWith(c.link)), [lo, hi, jtype] = ranges[name];
    let label = ctl ? ctl.name : name.replace(/_/g, ' '); if (group.length > 1) label = label.replace(/ left$/i, '') + ' (both pads)';
    const hinge = jtype === 3, unit = ctl?.display_unit === 'rev' ? 'rev' : hinge ? '°' : 'mm', scale = unit === 'rev' ? 1 / (2 * Math.PI) : hinge ? 180 / Math.PI : 1000;
    const s = slider(label, lo, hi, (hi - lo) / 400, latest?.targets?.[name] ?? 0, v => fmt(v * scale, unit === 'mm' ? 2 : unit === 'rev' ? 3 : 1) + ' ' + unit,
      v => send(Object.fromEntries(group.map(n => [n, v]))));
    s.name = name; sliders.push(s); drivesBox.append(s.el);
  }
  if (names.length) box.append(h('div', { className: 'group' }, h('h3', { textContent: 'Bench actuators' }), drivesBox));
  if (meta.fixture) {
    const fx = meta.fixture, [lo, hi] = fx.workspace_m, g = h('div', { className: 'group' }, h('h3', { textContent: 'Hand fixture (invisible bench grip, orange marker)' }));
    const sites = latest?.fixture?.sites || [];
    g.append(h('div', { className: 'row' }, ...sites.map(st => h('button', { textContent: 'Go to ' + st.name.replace(/_/g, ' '), onclick: () => { const p = latest.fixture.sites.find(x => x.name === st.name).pos; fxPose.pos = p; sendPose(); } })),
      h('button', { id: 'gripbtn', textContent: 'Grip', onclick: () => send({ grip: !latest?.fixture?.gripped }) })));
    fxPose = { pos: latest?.fixture?.target || [0, 0, .3], rpy: [0, 0, 0] };
    const axes = ['X', 'Y', 'Z'];
    fxPose.sliders = axes.map((a, i) => slider(a, lo[i], hi[i], .0005, fxPose.pos[i], v => fmt(v * 1000, 1) + ' mm', v => { fxPose.pos[i] = v; sendPose(); }));
    fxPose.rot = ['Roll (x)', 'Pitch (y)', 'Yaw (z)'].map((a, i) => slider(a, -180, 180, 1, 0, v => fmt(v, 0) + '°', v => { fxPose.rpy[i] = v; sendPose(true); }));
    g.append(...fxPose.sliders.map(s => s.el), ...fxPose.rot.map(s => s.el), h('p', { className: 'note', textContent: 'Go to a grip site, press Grip, then move or tilt. The fixture moves at its rated speed; the gripped object follows through a weld, so contacts still act.' }));
    box.append(g);
  }
  if (!names.length && !meta.fixture) box.append(h('p', { className: 'note', textContent: 'No bench actuators on this instrument.' }));
}
function sendPose(withRot) {
  for (const [i, s] of fxPose.sliders.entries()) { s.input.value = fxPose.pos[i]; s.show(); }
  const action = { tool_position: fxPose.pos.slice() };
  if (withRot || fxPose.rpy.some(x => x)) {
    const [r, p, y] = fxPose.rpy.map(x => x * Math.PI / 180), q = new THREE.Quaternion().setFromEuler(new THREE.Euler(r, p, y, 'ZYX'));
    action.tool_quaternion = [q.w, q.x, q.y, q.z];
  }
  send(action);
}
$('reset').onclick = () => { rpc('reset').then(() => { if (info) { buildManual(); $('run').hidden = true; } }); };
$('pause').onclick = () => rpc('pause');

// ------------------------------------------------------------------ live readings
function updatePanel(s) {
  const rows = [['Simulated time', fmt(s.time, 2) + ' s'], ['Speed', s.paused ? 'paused' : fmt(100 * s.speed, 0) + '% of real time'], ['Contacts', s.ncon]];
  $('pause').textContent = s.paused ? 'Resume' : 'Pause';
  $('clock').textContent = `t = ${fmt(s.time, 2)} s${s.paused ? ' · paused' : ''}`;
  for (const [name, i] of Object.entries(info.drives)) {
    const hinge = info.ranges[name][2] === 3, q = s.q[name];
    if (q != null) rows.push([name.replace(/_/g, ' '), hinge ? fmt(q * 180 / Math.PI, 1) + '°' : fmt(q * 1000, 2) + ' mm']);
  }
  if (s.fixture) rows.push(['Fixture', s.fixture.gripped ? 'holding ' + s.fixture.holding : 'open']);
  if (s.liquid) { for (const [k, v] of Object.entries(s.liquid.volumes_mL)) rows.push([k + ' liquid', fmt(v, 1) + ' mL']); rows.push(['Spilled', fmt(s.liquid.spilled_mL, 2) + ' mL']); }
  if (s.beam) { const b = s.beam; rows.push(['Beam', b.on_target ? 'on target card' : b.on_mirror ? 'misses card' : 'misses mirror']); if (b.spot_uv_m) rows.push(['Spot (u, v)', `${fmt(b.spot_uv_m[0] * 1e3, 2)}, ${fmt(b.spot_uv_m[1] * 1e3, 2)} mm`]); }
  const op = info.meta.opening;
  if (op && s.drive_force && op.main_joint in s.drive_force) {
    // Effort the hand (the bench drive) is applying right now, and the largest so far since the last reset.
    const tq = s.drive_force[op.main_joint], arm = op.handle_arm_m;
    const peak = s.drive_peak?.[op.main_joint] ?? Math.abs(tq);
    const at = x => arm ? ` · ${fmt(x / arm, 0)} N at the handle` : '';
    const word = op.kind === 'hinged_lid' ? 'Lifting' : 'Opening';
    rows.push([word + ' effort now', `${fmt(tq, 1)} N·m${at(tq)}`], ['Largest effort so far', `${fmt(peak, 1)} N·m${at(peak)}`]);
  }
  if (s.seal) rows.push(['Lid seal', s.seal.stuck ? `stuck · resisting with ${fmt(-s.seal.seal_torque_N_m, 1)} of ${fmt(s.seal.breakaway_torque_N_m, 1)} N·m` : 'let go · the lid weight still has to be lifted']);
  if (s.vacuum) rows.push(['Vacuum', (s.vacuum.suction_on ? 'ON' : 'off') + ` · button ${fmt(s.vacuum.button_force_N, 2)} N · cup ${fmt(s.vacuum.cup_contact_N, 2)} N`]);
  if (s.dispense) {
    for (const [k, t] of Object.entries(s.dispense.tools)) if (t.force_N > .01 || t.pendant_uL > 0 || t.drops) rows.push([k, `${fmt(t.force_N, 1)}/${fmt(t.threshold_N, 1)} N${t.pendant_uL > 0 ? ' · drop ' + fmt(t.pendant_uL, 1) + ' µL' : ''}${t.drops ? ' · ' + t.drops + ' drops' : ''}`]);
    for (const [k, v] of Object.entries(s.dispense.received_mL)) if (v > 0) rows.push(['into ' + k, v < 1 ? fmt(v * 1000, 1) + ' µL' : fmt(v, 2) + ' mL']);
    rows.push(['Spilled', fmt(s.dispense.spilled_mL * 1000, 1) + ' µL']);
  }
  if (s.guard?.length) rows.push(['Refused', s.guard[s.guard.length - 1].reason]);
  $('readings').replaceChildren(...rows.flatMap(([k, v]) => [h('dt', { textContent: k }), h('dd', { textContent: v })]));
  if (s.run) {
    const r = s.run; $('run').hidden = false; $('run').querySelector('.progress i').style.width = (100 * r.step / r.steps) + '%';
    const drift = `drift from native ${fmt(r.drift_m * 1e3, 3)} mm (max ${fmt(r.max_drift_m * 1e3, 3)})`;
    $('runtext').innerHTML = r.done
      ? `<b>${r.task}</b> finished at ${fmt(s.time, 2)} s. Native run: <span class="${r.native.success ? 'ok' : 'bad'}">${r.native.success ? 'success' : 'failed: ' + r.native.failure}</span> in ${r.native.duration_s} s. Live ${drift}. Press Resume to keep simulating or Reset.`
      : `Replaying the native controller for <b>${r.task}</b> · ${drift}`;
  }
  if (s.fixture) {
    const b = document.getElementById('gripbtn'); if (b) b.textContent = s.fixture.gripped ? 'Release' : 'Grip';
    if (fxPose && !s.run && document.activeElement?.type !== 'range') fxPose.pos = s.fixture.target.slice();
  }
  if (s.run && !s.run.done && fxPose && s.fixture) fxPose.pos = s.fixture.target.slice();
  for (const sl of sliders) if (document.activeElement !== sl.input && s.targets[sl.name] != null) { sl.input.value = s.targets[sl.name]; sl.show(); }
}

const start = location.hash.slice(1);
select(catalog[start] ? start : Object.keys(catalog)[0]);
