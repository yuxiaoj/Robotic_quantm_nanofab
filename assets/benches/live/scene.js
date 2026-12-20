import * as THREE from 'three';
import { GLTFLoader } from '../../../vendor/three/GLTFLoader.js';
import { OrbitControls } from '../../../vendor/three/OrbitControls.js';
import { RoomEnvironment } from '../../../vendor/three/RoomEnvironment.js';
import { MeshoptDecoder } from '../../../robot/vendor/meshoptimizer/meshopt_decoder.module.js';

const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
const read = path => loader.loadAsync(new URL(path, import.meta.url).href).then(asset => asset.scene);

function printLabel(spec) {
  const canvas = document.createElement('canvas');
  const ctx = canvas.getContext('2d');
  const font = (spec.bold ? 'bold ' : '') + '80px Arial';
  ctx.font = font;
  canvas.width = Math.ceil(ctx.measureText(spec.label).width + 4);
  canvas.height = 100;
  ctx.font = font;
  ctx.fillStyle = spec.color;
  ctx.textBaseline = 'middle';
  ctx.fillText(spec.label, 2, 50);
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.anisotropy = 4;
  const mesh = new THREE.Mesh(
    new THREE.PlaneGeometry(canvas.width*spec.size/100, spec.size),
    new THREE.MeshBasicMaterial({map:texture, transparent:true, depthWrite:false, toneMapped:false})
  );
  mesh.position.fromArray(spec.pos);
  mesh.rotation.set(...spec.rot, 'ZYX');
  return mesh;
}

export function prop(name, parts) {
  const group = new THREE.Group();
  for (const part of parts) {
    if (part.label) {
      group.add(printLabel(part));
      continue;
    }
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute('position', new THREE.Float32BufferAttribute(part.positions, 3));
    geometry.setIndex(part.tris);
    if (part.normals) geometry.setAttribute('normal', new THREE.Float32BufferAttribute(part.normals, 3));
    else geometry.computeVertexNormals();
    const material = new THREE.MeshStandardMaterial({
      color: part.color, roughness: part.rough, metalness: part.metal, side: THREE.DoubleSide
    });
    group.add(new THREE.Mesh(geometry, material));
  }
  group.name = name;
  return group;
}

function studio(renderer, scene) {
  scene.background = new THREE.Color('#d4dedc');
  scene.fog = new THREE.FogExp2('#e9f0ed', .42);
  const room = new RoomEnvironment();
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(room, .028).texture;
  scene.environmentIntensity = .64;
  room.dispose();
  pmrem.dispose();
  const fill = new THREE.DirectionalLight(0xeef6ff, .95);
  fill.position.set(.15,-1,.38);
  scene.add(new THREE.HemisphereLight(0xf8fcff, 0xd4e2f0, .48), fill);
  const key = new THREE.DirectionalLight(0xfff4e3, 1.45);
  key.position.set(-.35,-.58,1.4);
  key.target.position.set(.05,-.18,.2);
  key.castShadow = true;
  Object.assign(key.shadow.camera, {left:-.48, right:.48, top:.48, bottom:-.48, near:.12, far:2.5});
  key.shadow.mapSize.set(1024,1024);
  key.shadow.bias = -.00016;
  key.shadow.normalBias = .00027;
  scene.add(key, key.target);
}

// Project the reduced lab_wet atlas at the native 0.94 m tile pitch.
// Keep the original GLB's fine surface normals, UVs and printed labels.
function wetFinish(material, marks) {
  marks.wrapS = marks.wrapT = THREE.RepeatWrapping;
  marks.anisotropy = 4;
  material.onBeforeCompile = shader => {
    shader.uniforms.wetMarks = {value:marks};
    shader.vertexShader = 'varying vec3 benchPoint;\n' + shader.vertexShader.replace(
      '#include <worldpos_vertex>', `#include <worldpos_vertex>
      benchPoint = (modelMatrix * vec4(transformed, 1.0)).xyz;`
    );
    shader.fragmentShader = 'uniform sampler2D wetMarks; varying vec3 benchPoint;\n' +
      shader.fragmentShader.replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
        float deck = 1.0 - smoothstep(0.0007, 0.002, abs(benchPoint.z - 0.180));
        vec2 coord = benchPoint.xy / 0.94 + vec2(0.46, 0.726);
        float wear = deck * (texture2D(wetMarks, coord).g - 0.502);
        diffuseColor.rgb *= 1.0 + 0.50 * wear;
        roughnessFactor = clamp(roughnessFactor - 0.25 * wear, 0.08, 1.0);`);
  };
}

// Add a soft, local occlusion shadow at the base of each small object.
function contactShadow(scene, object, width, depth, radius, offsetX=0, offsetZ=0) {
  const padding = .015, scale = 3200;
  const canvas = document.createElement('canvas');
  canvas.width = (width+2*padding)*scale;
  canvas.height = (depth+2*padding)*scale;
  const ctx = canvas.getContext('2d');
  ctx.fillStyle='#273441';
  ctx.filter = 'blur(12px)';
  ctx.beginPath();
  ctx.roundRect(padding*scale,padding*scale,width*scale,depth*scale,radius*scale);
  ctx.fill();
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  const material = new THREE.MeshBasicMaterial({map:texture,transparent:true,depthWrite:false});
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(canvas.width/scale,canvas.height/scale),material);
  scene.add(mesh);
  const point = new THREE.Vector3();
  const direction = new THREE.Vector3();
  return () => {
    point.set(offsetX,0,offsetZ).applyQuaternion(object.quaternion).add(object.position);
    const distance = point.z-.18;
    mesh.visible = distance>-.003 && distance<.060
      && Math.abs(point.x)<.5 && Math.abs(point.y)<.32
      && !(point.x>.18 && point.y>-.21 && point.y<.18);
    if (!mesh.visible) return;
    material.opacity = (offsetZ===0 ? .24 : .49)*Math.exp(-50*Math.abs(distance));
    mesh.position.set(point.x,point.y,.18018);
    mesh.scale.setScalar(1+Math.abs(distance)*3);
    direction.set(1,0,0).applyQuaternion(object.quaternion);
    mesh.rotation.z = Math.atan2(direction.y,direction.x);
  };
}

function ease(x) {
  x = Math.min(1, Math.max(0, x));
  return x*x*(3-2*x);
}

export async function createView(canvas, bodies, display, onView, onDrag) {
  const renderer = new THREE.WebGLRenderer({canvas, antialias:true, powerPreference:'high-performance'});
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = .91;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(42, 1, .0008, 7);
  camera.up.set(0,0,1);
  const controls = new OrbitControls(camera, canvas);
  controls.minDistance = .055;
  controls.maxDistance = 1.9;
  controls.maxPolarAngle = Math.PI*.50;
  const [deck, hand, wrist, marks] = await Promise.all([
    read('../../beaker/model.glb'),
    read('../../../robot/robotics/workcells/hardware/yam7_sharpa_right.glb'),
    read('../../../robot/robotics/workcells/sensors/d415-855593f2ea93.glb'),
    new THREE.TextureLoader().loadAsync(new URL('./deck.webp', import.meta.url).href),
  ]);
  studio(renderer, scene);
  const poses = new Map();
  function bind(name, group) {
    const id = bodies.indexOf(name);
    if (id<0) throw Error('Missing body ' + name);
    poses.set(id, group);
    scene.add(group);
  }
  deck.rotation.x = Math.PI/2;
  scene.add(deck);
  // Thin-walled vessels stay fixed. Alpha blending avoids a second full
  // transmission render of the moving robot on mobile devices.
  deck.traverse(node => {
    if (node.material?.name==='polypropylene') wetFinish(node.material, marks);
    if (!node.material?.transmission) return;
    const water = node.material.name==='water';
    node.material = new THREE.MeshStandardMaterial({
      color: water ? 0x85b9cb : 0x94c5cc, roughness:.105, metalness:.54,
      transparent:true, opacity:water ? .38 : .18, depthWrite:false
    });
  });
  wrist.name = 'wrist_camera';
  for (const node of [...hand.children, wrist]) {
    const group = new THREE.Group();
    // The exported links carry independent rest poses. Their meshes are
    // local Y-up. The wrapper supplies the live, Z-up MuJoCo body pose.
    node.position.set(0,0,0);
    node.rotation.set(Math.PI/2,0,0);
    group.add(node);
    bind('right_'+node.name, group);
  }
  const props = Object.entries(display).map(([name,parts]) => {
    const group = prop(name, parts);
    bind('room/'+name, group);
    return group;
  });
  for (const group of poses.values()) {
    group.traverse(node => {
      if (!node.isMesh || node.material.transparent) return;
      node.castShadow = true;
      if (node.material.name==='sharpa_silver') node.material.metalness=.34;
    });
  }
  deck.traverse(node => {
    if (node.isMesh && !node.material.transparent) node.receiveShadow=true;
  });
  const named = name => props.find(p=>p.name===name);
  const shadows = [
    contactShadow(scene,named('lab_pen'),.115,.013,.002,-.005,-.0065),
    contactShadow(scene,named('sample_box'),.054,.030,.002,0,-.015),
    contactShadow(scene,named('hex_driver'),.078,.021,.004,-.012,-.0105),
  ];
  for (const [name, size] of [['beaker',.067], ['receiver',.078]]) {
    const anchor = new THREE.Object3D();
    deck.getObjectByName(name).getWorldPosition(anchor.position);
    contactShadow(scene,anchor,size,size,size/2)();
  }
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(16,16),
    new THREE.MeshStandardMaterial({color:0xd3dcda, roughness:.63}));
  ground.position.z = -.90;
  ground.receiveShadow = true;
  scene.add(ground);

  let state, preset='focus', start, dragging, dirty=true;
  function aim() {
    if (!state || !preset) return;
    const aspect = Math.min(camera.aspect, 1.55);
    let span;
    if (preset==='bench') {
      controls.target.set(.014,-.192,.299);
      camera.position.set(-.54,-.695,.77);
      span = .82;
    } else {
      const t = state.time;
      const wide = 1-ease(t/4.64);
      const raised = ease((t-7.26)/1.48) * (1-ease((t-10.38)/1.78));
      camera.position.set(-.185-.04*wide, -.309, .149+.097*wide).add(start);
      const rise = state.slip ? .022 : .046;
      controls.target.set(-start.x*.45*wide, .033*raised+.018*wide, .032+rise*raised+.055*wide).add(start);
      const close = Math.max(.18*aspect, state.name==='sample_box' ? .219 : .262);
      span = close + (.5-close)*wide;
    }
    // On wide monitors retain the whole height of the hand and the air gap.
    const distance = camera.position.distanceTo(controls.target);
    camera.fov = THREE.MathUtils.radToDeg(2*Math.atan(span/(2*distance*aspect)));
    camera.updateProjectionMatrix();
    controls.update();
  }

  function select(view) {
    preset = view;
    onView(preset);
    aim();
    dirty = true;
  }
  controls.addEventListener('start', () => select(null));
  controls.addEventListener('change', () => { dirty = true; });
  new ResizeObserver(() => {
    renderer.setPixelRatio(Math.min(devicePixelRatio, 1.6));
    renderer.setSize(canvas.clientWidth, canvas.clientHeight, false);
    camera.aspect = canvas.clientWidth / canvas.clientHeight;
    camera.updateProjectionMatrix();
    aim();
    dirty = true;
  }).observe(canvas);

  const picker = new THREE.Raycaster();
  const point = new THREE.Vector3();
  const screen = new THREE.Vector2();
  function ray(event) {
    const rect = canvas.getBoundingClientRect();
    screen.set((event.clientX-rect.x)/rect.width*2-1, 1-(event.clientY-rect.y)/rect.height*2);
    picker.setFromCamera(screen, camera);
    return picker.ray;
  }
  canvas.addEventListener('pointerdown', event => {
    if (state?.mode!=='ready' || event.button!==0 || dragging) return;
    ray(event);
    const hit = picker.intersectObjects(props, true)[0];
    if (!hit) return;
    const item = hit.object.parent;
    dragging = {item, offset:item.position.clone().sub(hit.point),
                plane:new THREE.Plane(camera.up, -hit.point.z), id:event.pointerId};
    controls.enabled = false;
    canvas.setPointerCapture(event.pointerId);
    canvas.style.cursor='grabbing';
    event.stopImmediatePropagation();
  }, true);
  canvas.addEventListener('pointermove', event => {
    if (dragging && event.pointerId===dragging.id) {
      if (ray(event).intersectPlane(dragging.plane, point)) {
        onDrag({name:dragging.item.name, point:point.add(dragging.offset).toArray()});
      }
    } else if (state?.mode==='ready' && !event.buttons) {
      ray(event);
      canvas.style.cursor = picker.intersectObjects(props, true).length ? 'grab' : '';
    }
  });
  function endDrag() {
    if (dragging) {
      dragging = null;
      controls.enabled = true;
      canvas.style.cursor='';
      onDrag(null);
    }
  }
  canvas.addEventListener('lostpointercapture', event => {
    if (event.pointerId===dragging?.id) endDrag();
  });
  function update(next) {
    for (const [i, node] of poses) {
      node.position.fromArray(next.positions, i*3);
      const q = next.rotations;
      node.quaternion.set(q[4*i+1], q[4*i+2], q[4*i+3], q[4*i]);
    }
    if (!state || next.name!==state.name) {
      start = props.find(p=>p.name===next.name).position.clone();
    }
    state = next;
    for (const shadow of shadows) shadow();
    aim();
    dirty = true;
  }
  renderer.setAnimationLoop(() => {
    if (!dirty || !state) return;
    dirty = false;
    renderer.render(scene,camera);
  });
  return {update,select,endDrag};
}
