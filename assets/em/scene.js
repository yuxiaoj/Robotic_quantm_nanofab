import * as THREE from 'three';
import {GLTFLoader} from '../../vendor/three/GLTFLoader.js';
import {OrbitControls} from '../../vendor/three/OrbitControls.js';
import {setupStudio} from '../../studio.js?v=20';

// A few source previews share an identical camera for different poses.
const labels = {
  overview:'Full instrument', door_open:'Door', port:'Holder and airlock',
  front:'Front', cable_plug:'Tilt connector', tips:'Both holders',
  st_closed:'Grid and clamp', st_socket:'Tool socket', st_top:'Grid from above',
  dt_exploded:'Grid, spacer and clip', dt_loaded:'Clip from above',
  stage:'Chamber stage', stand:'Preparation stand', holder:'Sample holder',
  stub_up:'Specimen stub', set_screw:'Driver and set screw',
  sleeve_on:'Mounting sleeve', base_on:'Mounting base',
  gauge_over:'Height gauge', gauge_ok:'Height clearance', height_nuts:'Adjusting wheel'
};

function cameraFor(station, task, command) {
  if (command === 'door' || task === 'open') return 'door_open';
  if (station === 'tem_bench') return task.startsWith('dt') ? 'dt_exploded' : 'st_closed';
  if (station.startsWith('tem')) return command === 'plug' ? 'cable_plug' : 'port';
  if (command.startsWith('driver')) return 'set_screw';
  if (command.startsWith('sleeve')) return 'sleeve_on';
  if (command.startsWith('base')) return 'base_on';
  if (command.startsWith('gauge')) return 'gauge_over';
  if (command === 'wheel_turn') return 'height_nuts';
  if (command === 'height_turn') return 'gauge_ok';
  return command === 'stub' || task === 'clamp' ? 'stub_up' : 'holder';
}

export async function createScene(container, glbURL, metadata, taskID) {
  const [station, task] = taskID.split('.');
  const presets = new Map();
  const views = {task:'Follow task'};
  const insets = {port:.58, holder:.58, stage:.4, front:station.startsWith('tem') ? .5 : 1};
  for (const preset of metadata.views) {
    const key = preset.name;
    if (!labels[key]) continue;
    if (station === 'tem_bench' && /^(st|dt)_/.test(key) && key.slice(0,2) !== task.slice(0,2)) continue;
    // Keep the lens inside the enclosure for interior views. The door
    // can be closed during playback, unlike the static source previews.
    const inset = insets[key] || 1;
    const offset = new THREE.Vector3(...preset.eye)
      .sub(new THREE.Vector3(...preset.target)).multiplyScalar(inset);
    const angle = ['dt_exploded','st_closed','stub_up'].includes(key) ? 26 : preset.vfov;
    const slope = Math.tan(angle * Math.PI / 360) / inset;
    presets.set(key, {target:preset.target, offset, slope});
    views[key] = labels[key];
  }

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(30, 1, .001, 60);
  camera.up.set(0, 0, 1);
  const renderer = new THREE.WebGLRenderer({antialias:false});
  let model, studio;
  try {
    [model, studio] = await Promise.all([
      new GLTFLoader().loadAsync(glbURL), setupStudio(renderer, scene, camera)
    ]);
  } catch (error) {
    renderer.dispose();
    renderer.forceContextLoss();
    throw error;
  }
  scene.add(model.scene);
  studio.configure(model.scene, metadata.floor, {key:station});
  const bodies = new Map(model.scene.children.map(body => [body.name, body]));
  const canvas = renderer.domElement;
  canvas.style.cssText = 'display:block;width:100%;height:100%';
  canvas.setAttribute('aria-label', taskID + ' · 3D instrument');
  container.append(canvas);
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  const controls = new OrbitControls(camera, canvas);
  controls.zoomToCursor = true;
  controls.minDistance = .003;
  controls.maxDistance = 13;

  // Bench presets are relative to the worktop. The other cameras use
  // world coordinates, with close-ups anchored to the moving component.
  const target = new THREE.Vector3();
  const previous = new THREE.Vector3();
  const shift = new THREE.Vector3();
  function focus(key, preset) {
    target.fromArray(preset.target);
    if (station === 'tem_bench') {
      target.z += bodies.get('base').position.z;
      if (key.startsWith('st_') || key.startsWith('dt_')) {
        target.x += bodies.get(key.slice(0,2) + '_holder').position.x;
      }
      if (key === 'st_closed') target.x += .006;
    } else if (key === 'stage' || key === 'height_nuts' || key === 'gauge_ok') {
      target.x += .32 + bodies.get('door').position.x;
    } else if (key === 'holder') {
      target.copy(bodies.get('post').position);
      target.z += .034;
    } else if (key === 'stub_up') {
      target.z += .008;
    } else if (key === 'sleeve_on' || key === 'base_on') {
      target.copy(bodies.get(key === 'sleeve_on' ? 'tube' : 'foot').position);
      target.z += .016;
    } else if (key === 'gauge_over') {
      target.copy(bodies.get('gauge').position);
      target.z += .029;
    }
  }

  let selected, shown, command = '';
  let changed = true, moving = true;
  controls.addEventListener('change', () => { moving = true; });
  function project() {
    const factor = Math.max(1, 1.35 / camera.aspect);
    camera.fov = 2 * Math.atan(factor * presets.get(shown).slope) * 180 / Math.PI;
    camera.updateProjectionMatrix();
    moving = true;
  }
  function place(reset) {
    const key = selected === 'task' ? cameraFor(station, task, command) : selected;
    const preset = presets.get(key);
    focus(key, preset);
    if (reset || key !== shown) {
      shown = key;
      controls.target.copy(target);
      camera.position.copy(preset.offset).add(target);
      project();
    } else {
      // Keep the user's orbit, pan and zoom while the part travels.
      shift.subVectors(target, previous);
      camera.position.add(shift);
      controls.target.add(shift);
    }
    previous.copy(target);
    controls.update();
  }
  function view(key) {
    selected = presets.has(key) ? key : 'task';
    place(true);
  }
  function pose(frame) {
    // The GLB bodies are siblings. Recorded poses are world positions and
    // scalar-first quaternions in the same Z-up coordinates as the meshes.
    for (const [name, {p, q}] of Object.entries(frame.poses)) {
      const body = bodies.get(name);
      body.position.fromArray(p);
      body.quaternion.set(q[1], q[2], q[3], q[0]).normalize();
    }
    command = frame.label.split(' ')[0];
    place(false);
    changed = true;
  }

  view('task');
  const resize = new ResizeObserver(() => {
    const width = container.clientWidth, height = container.clientHeight;
    if (!width || !height) return;
    renderer.setSize(width, height, false);
    camera.aspect = width / height;
    project();
  });
  resize.observe(container);
  renderer.setAnimationLoop(() => {
    if (moving) {
      camera.near = Math.max(.00001, .012 * camera.position.distanceTo(controls.target));
      camera.updateProjectionMatrix();
    }
    studio.draw(changed, moving, controls.target);
    moving = changed = false;
  });
  function close() {
    renderer.setAnimationLoop(null);
    resize.disconnect();
    controls.dispose();
    canvas.remove();
    scene.traverse(o => {
      o.geometry?.dispose();
      o.material?.dispose();
    });
    renderer.dispose();
    renderer.forceContextLoss();
  }
  return {views, view, pose, close};
}
