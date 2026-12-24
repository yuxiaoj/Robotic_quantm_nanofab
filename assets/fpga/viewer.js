import * as T from 'three';
import {GLTFLoader} from '../../vendor/three/GLTFLoader.js';
import {OrbitControls} from '../../vendor/three/OrbitControls.js';
import {RGBELoader} from '../../vendor/three/RGBELoader.js';
import {MeshoptDecoder} from '../../robot/vendor/meshoptimizer/meshopt_decoder.module.js';

// The viewer uses millimetres and Y up. Physics and authored asset locations use metres and Z up.
function probe(parts) {
  const probe = new T.Group();
  for (const {name, kind, size, pos, rgba} of parts) {
    const radius = size[0] * 1000;
    const geometry = kind === 'sphere' ? new T.SphereGeometry(radius, 32, 24) :
      new T.CylinderGeometry(radius, radius, size[1] * 2000, 48);
    const material = new T.MeshStandardMaterial({color:new T.Color(...rgba.slice(0, 3)),
      metalness:name === 'tip' ? .05 : .79, roughness:.29});
    const mesh = new T.Mesh(geometry, material);
    mesh.position.set(pos[0] * 1000, pos[2] * 1000, -pos[1] * 1000);
    probe.add(mesh);
  }
  return probe;
}

function indicator(board, name, color) {
  const materials = [];
  board.getObjectByName(name).traverse(node => {
    if (!node.isMesh) return;
    node.material = node.material.clone();
    node.material.emissive.setHex(color);
    materials.push(node.material);
  });
  return on => {
    for (const material of materials) material.emissiveIntensity = on ? 5 : 0;
  };
}

export async function mount(container, bench) {
  const renderer = new T.WebGLRenderer({antialias:true});
  renderer.setPixelRatio(Math.min(2, devicePixelRatio));
  renderer.toneMapping = T.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.12;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.autoUpdate = false;
  renderer.shadowMap.type = T.PCFSoftShadowMap;
  const scene = new T.Scene();
  scene.background = new T.Color(0xdfe5e4);
  const camera = new T.PerspectiveCamera(31, 1, .2, 3600);
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.minDistance = 5;
  controls.maxDistance = 1350;
  controls.maxPolarAngle = Math.PI * .49;
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  const environment = new RGBELoader().loadAsync('./lighting/studio_small_09_1k.hdr').catch(() => null);
  const parts = await Promise.all(bench.instances.map(async instance => {
    const {scene:part} = await loader.loadAsync(`./fpga/${instance.asset}.glb`);
    part.scale.setScalar(1000);
    part.position.set(1000 * instance.xy_m[0], 0, -1000 * instance.xy_m[1]);
    part.rotation.y = instance.yaw_deg * Math.PI / 180;
    part.traverse(node => {
      if (!node.isMesh) return;
      node.castShadow = node.receiveShadow = true;
      if (node.material.map) node.material.map.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy());
    });
    scene.add(part);
    return [instance.name, part];
  }));
  const board = new Map(parts).get('dut');
  const head = probe(bench.head);
  scene.add(head);
  const caps = [1, 2, 3, 4].map(i => board.getObjectByName(`SW${i}_cap`));
  const rest = caps.map(node => node.position.y);
  const green = indicator(board, 'D4__lens', 0x18ff64);
  const red = indicator(board, 'D8__lens', 0xff1c0a);
  const hdr = await environment;
  if (hdr) {
    hdr.mapping = T.EquirectangularReflectionMapping;
    scene.environment = hdr;
    scene.environmentIntensity = .65;
  }
  scene.add(new T.HemisphereLight(0xf7fbff, 0xd4dce2, hdr ? .62 : 1.9));
  const key = new T.DirectionalLight(0xfff8f1, 2.1);
  key.position.set(-94, 235, 130);
  key.target.position.set(0, 0, 12);
  key.castShadow = true;
  Object.assign(key.shadow.camera, {left:-165, right:165, top:165, bottom:-165, near:10, far:650});
  key.shadow.mapSize.set(2048, 2048);
  key.shadow.normalBias = .03;
  key.shadow.bias = -.000045;
  scene.add(key, key.target);
  const desk = new T.Mesh(new T.PlaneGeometry(3200, 2400),
    new T.MeshStandardMaterial({color:0xbfc6c4, roughness:.91}));
  desk.rotation.x = -Math.PI / 2;
  desk.receiveShadow = true;
  scene.add(desk);
  renderer.shadowMap.needsUpdate = true;
  renderer.domElement.setAttribute('aria-label', '3D iCEBreaker fixture. Drag to orbit, scroll to zoom.');
  container.prepend(renderer.domElement);
  let view = 'board', first = 0, dirty = false;
  function draw() {
    if (dirty) return;
    dirty = true;
    requestAnimationFrame(() => {
      dirty = false;
      renderer.render(scene, camera);
    });
  }
  function focus(preset, index = first) {
    view = preset;
    first = index;
    let distance, direction;
    if (view === 'bench') {
      controls.target.set(0, 0, -8);
      direction = new T.Vector3(1, 1.72, .4);
      distance = Math.max(400, 580 / camera.aspect);
    } else if (view === 'switch') {
      caps[first].getWorldPosition(controls.target);
      controls.target.y = 6;
      direction = new T.Vector3(first ? .55 : -.6, .46, 1);
      distance = Math.max(29, 40 / camera.aspect);
    } else {
      controls.target.set(-1, 5, 90);
      direction = new T.Vector3(.18, 1.28, 1);
      distance = Math.max(103, 174 / camera.aspect);
    }
    camera.position.copy(controls.target).addScaledVector(direction.normalize(), distance);
    controls.update();
    draw();
  }
  function resize() {
    const {clientWidth:w, clientHeight:h} = container;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    focus(view);
  }
  controls.addEventListener('change', draw);
  new ResizeObserver(resize).observe(container);
  resize();
  return {focus, pose(frame, ledGreen, ledRed) {
    head.position.set(frame[1], frame[3], -frame[2]);
    caps.forEach((cap, i) => { cap.position.y = rest[i] - frame[4 + i] / 1000; });
    green(ledGreen);
    red(ledRed);
    draw();
  }};
}
