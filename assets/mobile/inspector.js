import * as THREE from 'three';
import { OrbitControls } from '../../vendor/three/OrbitControls.js';
import { RoomEnvironment } from '../../vendor/three/RoomEnvironment.js';
import { mergeGeometries, toCreasedNormals } from '../../vendor/three/BufferGeometryUtils.js';

const up = new THREE.Vector3(0, 0, 1);
const sunlight = new THREE.Vector3(-0.45, -0.34, 1).normalize();

function unpack(encoded, Type) {
  const bytes = atob(encoded);
  const buffer = new Uint8Array(bytes.length);
  for (let i = 0; i < bytes.length; ++i) buffer[i] = bytes.charCodeAt(i);
  return new Type(buffer.buffer);
}

function exportedMesh(data, sharp) {
  const geometry = new THREE.BufferGeometry();
  const points = unpack(data.verts, Float32Array);
  const faces = unpack(data.faces, Uint32Array);
  geometry.setAttribute('position', new THREE.BufferAttribute(points, 3));
  geometry.setIndex(new THREE.BufferAttribute(faces, 1));
  if (sharp && faces.length < 30000) {
    // The crease helper hashes positions at a fixed precision. Working in mm
    // keeps it from joining opposite walls of a miniature screw socket.
    geometry.scale(1000, 1000, 1000);
    const result = toCreasedNormals(geometry, Math.PI / 5);
    result.scale(.001, .001, .001);
    geometry.dispose();
    return result;
  }
  geometry.computeVertexNormals();
  return geometry;
}

function primitive(g) {
  const [a, b, c] = g.size;
  switch (g.shape) {
    case 'plane': return new THREE.PlaneGeometry(2*a, 2*b);
    case 'box': return new THREE.BoxGeometry(2*a, 2*b, 2*c);
    case 'cylinder': return new THREE.CylinderGeometry(a, a, 2*b, 48).rotateX(Math.PI / 2);
    case 'capsule': return new THREE.CapsuleGeometry(a, 2*b, 5, 16).rotateX(Math.PI / 2);
    case 'sphere': return new THREE.SphereGeometry(a, 24, 12);
    case 'ellipsoid': return new THREE.SphereGeometry(1, 24, 12).scale(a, b, c);
    default: throw new Error('Unknown shape ' + g.shape);
  }
}

function rgb(values) {
  return new THREE.Color(...values.slice(0, 3).map(x => Math.max(0, x) ** 2.04));
}

function finish(key, spec, textures) {
  const map = textures.get(spec.base) || null;
  const glass = spec.transmit > .6;
  const color = map ? new THREE.Color(0xffffff) : rgb(spec.color);
  const material = new THREE.MeshStandardMaterial({
    color, map, metalness: spec.metal, roughness: Math.max(.07, spec.rough),
    transparent: glass || spec.color[3] < 1,
    opacity: glass ? Math.max(.17, 1-spec.transmit) : spec.color[3],
    envMapIntensity: .8,
  });
  if (material.transparent) {
    material.depthWrite = false;
    material.side = THREE.DoubleSide;
    if (glass) {
      // Keep silhouettes readable without a full-scene refraction pass.
      material.onBeforeCompile = shader => {
        shader.fragmentShader = shader.fragmentShader.replace('#include <opaque_fragment>',
          'diffuseColor.a += 0.48 * pow(1.0 - abs(dot(normalize(vViewPosition), normal)), 3.0);\n' +
          '#include <opaque_fragment>');
      };
    }
  }
  if (spec.glow || key.startsWith('luminaire')) {
    material.emissive.copy(color);
    material.emissiveMap = map;
    material.emissiveIntensity = spec.glow || 2;
  }
  return material;
}

function setRotation(object, quaternion, first = 0) {
  // The snapshots use world poses and scalar-first quaternions.
  object.quaternion.set(quaternion[first+1], quaternion[first+2],
                        quaternion[first+3], quaternion[first]);
}

function shadeSocket(geometry, g) {
  // Light from the environment is occluded deep inside a blind hex socket.
  // The source transform puts Z=0 at the underside of the screw head.
  const source = new THREE.Object3D();
  source.position.fromArray(g.position);
  setRotation(source, g.quaternion);
  source.updateMatrix();
  const points = geometry.getAttribute('position');
  const colors = new Float32Array(points.count * 3);
  const v = new THREE.Vector3();
  const height = 2*g.position[2];
  const radius = Math.max(...g.size);
  for (let i = 0; i < points.count; ++i) {
    v.fromBufferAttribute(points, i).applyMatrix4(source.matrix);
    const inside = Math.hypot(v.x, v.y) < radius*.82 && v.z > height*.2;
    const light = inside ? 1 - .82*THREE.MathUtils.smoothstep(1-v.z/height, .05, .4) : 1;
    colors.fill(light, i*3, i*3+3);
  }
  geometry.setAttribute('color', new THREE.BufferAttribute(colors, 3));
}

function createModel(doc) {
  const root = new THREE.Group();
  const robot = new THREE.Group();
  root.add(robot);
  const robots = new Set(doc.robots);
  const bodies = doc.bodies.map((name, id) => {
    const body = new THREE.Group();
    body.name = name;
    (robots.has(id) ? robot : root).add(body);
    return body;
  });
  const walls = new Map();
  const fluids = new Map();
  const resources = new Set();
  const floor = doc.solids.find(g => g.name === 'epoxy_floor');
  const materials = new Map();
  const socketMaterials = new Map();
  const meshes = new Map();
  const textures = new Map();
  function retain(resource) {
    resources.add(resource);
    return resource;
  }

  function attach(g, geometry, material, localTransform) {
    const object = new THREE.Mesh(retain(geometry), material);
    if (localTransform) {
      object.position.fromArray(g.position);
      setRotation(object, g.quaternion);
    }
    object.castShadow = !g.shell && !material.transparent && g.name !== 'epoxy_floor';
    object.receiveShadow = !g.shell;
    bodies[g.body].add(object);
    if (g.shell) {
      if (!walls.has(g.shell)) walls.set(g.shell, []);
      walls.get(g.shell).push(object);
    }
    return object;
  }

  async function prepare(renderer) {
    const loader = new THREE.TextureLoader();
    for (const [name, info] of Object.entries(doc.textures)) {
      const texture = retain(await loader.loadAsync('data:image/png;base64,' + info.file));
      texture.colorSpace = THREE.SRGBColorSpace;
      texture.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy());
      texture.wrapS = texture.wrapT = THREE.RepeatWrapping;
      texture.repeat.fromArray(info.repeat);
      // MuJoCo repeats the tap grid about the middle of the table.
      if (name === 'newport') texture.offset.set(.25, .25);
      textures.set(name, texture);
    }
    for (const [name, spec] of Object.entries(doc.materials)) {
      materials.set(name, retain(finish(name, spec, textures)));
    }
    const batches = new Map();
    const placement = new THREE.Object3D();
    for (const g of doc.solids) {
      let material = materials.get(g.material);
      if (g.shape === 'mesh') {
        if (!meshes.has(g.mesh)) {
          const part = exportedMesh(doc.meshes[g.mesh], !robots.has(g.body));
          if (doc.bodies[g.body].startsWith('screw/') && g.position[2] > 0) shadeSocket(part, g);
          meshes.set(g.mesh, part);
        }
        const part = meshes.get(g.mesh);
        if (part.hasAttribute('color')) {
          if (!socketMaterials.has(g.material)) {
            const socket = retain(material.clone());
            socket.vertexColors = true;
            socketMaterials.set(g.material, socket);
          }
          material = socketMaterials.get(g.material);
        }
        attach(g, part, material, true);
        continue;
      }
      const geometry = primitive(g);
      if (g.name.startsWith('wet/fluid')) {
        const fluid = retain(material.clone());
        fluid.transparent = true;
        fluid.depthWrite = false;
        const object = attach(g, geometry, fluid, true);
        fluids.set(g.name, {object, g});
        continue;
      }
      if (material.transparent) {
        // Independent transparent objects are sorted against the current eye.
        attach(g, geometry, material, true);
        continue;
      }
      placement.position.fromArray(g.position);
      setRotation(placement, g.quaternion);
      placement.updateMatrix();
      geometry.applyMatrix4(placement.matrix);
      const key = [g.body, g.shell || '', g.material].join('/');
      if (!batches.has(key)) batches.set(key, {g, material, pieces: []});
      batches.get(key).pieces.push(geometry);
    }
    for (const {g, material, pieces} of batches.values()) {
      const merged = pieces.length === 1 ? pieces[0] : mergeGeometries(pieces);
      attach(g, merged, material, false);
      if (pieces.length > 1) pieces.forEach(part => part.dispose());
    }
  }

  function pose(frame) {
    for (const [i, values] of Object.entries(frame.pose)) {
      const body = bodies[i];
      body.position.fromArray(values);
      setRotation(body, values, 3);
    }
    for (const [name, {object, g}] of fluids) {
      const values = frame.liquid?.[name];
      object.visible = frame.liquid ? Boolean(values) : name.includes('bottle');
      if (!values) continue;
      object.position.fromArray(values);
      const radius = values[3] / g.size[0];
      object.scale.set(radius, radius, g.shape === 'cylinder' ? values[4] / g.size[1] : radius);
      if (values.length >= 10) {
        object.material.color.copy(rgb(values.slice(6, 9)));
        object.material.opacity = values[9];
      }
    }
  }

  function cutaway(position) {
    if (!floor) return;
    const x = position.x - floor.position[0];
    const y = position.y - floor.position[1];
    const [w, h] = floor.size;
    const cut = {
      west: x < -w+.06, east: x > w-.06,
      south: y < -h+.06, north: y > h-.06, roof: position.z > 2.905,
    };
    for (const [side, objects] of walls) {
      for (const object of objects) object.visible = !cut[side];
    }
  }

  return {root, robot, prepare, pose, cutaway, shots: doc.shots,
    dispose() {
      root.removeFromParent();
      resources.forEach(resource => resource.dispose());
    },
  };
}

function scaleBar(container) {
  const bar = document.createElement('div');
  bar.setAttribute('aria-label', 'Width at the focus point');
  bar.style.cssText = 'position:absolute;left:14px;bottom:14px;pointer-events:none;' +
    'text-align:center;padding:6px 10px 8px;color:white;background:rgba(13,23,29,.70);' +
    'border-radius:5px;font:500 12px/15px Inter,system-ui,sans-serif;font-variant-numeric:tabular-nums;';
  const label = document.createElement('span');
  const ticks = document.createElement('div');
  ticks.style.cssText = 'box-sizing:border-box;height:5px;border:solid currentColor;border-width:0 1px 1px;';
  bar.append(label, ticks);
  container.append(bar);
  return {
    element: bar,
    update(height, pixels) {
      const limit = 100*height/pixels;
      const decade = 10**Math.floor(Math.log10(limit));
      const length = [5, 2.5, 2, 1].find(f => f*decade <= limit*1.00001) * decade;
      const factor = length >= 1 ? 1 : length >= .001 ? 1000 : 1e6;
      const unit = factor === 1 ? 'm' : factor === 1000 ? 'mm' : 'µm';
      label.textContent = Number((length*factor).toPrecision(3)) + ' ' + unit;
      ticks.style.width = (length*pixels/height) + 'px';
    },
  };
}

export async function createInspector(container) {
  const renderer = new THREE.WebGLRenderer({antialias: true, powerPreference: 'high-performance'});
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = .88;
  renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  const canvas = renderer.domElement;
  canvas.style.cssText = 'display:block;width:100%;height:100%;touch-action:none;';
  canvas.setAttribute('aria-label', '3D laboratory. Drag to orbit, scroll to zoom, double-click to focus.');
  const previousPosition = container.style.position;
  if (getComputedStyle(container).position === 'static') container.style.position = 'relative';
  container.append(canvas);
  const scale = scaleBar(container);
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0xdfe7ea);
  const pmrem = new THREE.PMREMGenerator(renderer);
  const environment = new RoomEnvironment(renderer);
  environment.rotation.x = Math.PI / 2;
  const env = pmrem.fromScene(environment, .025);
  scene.environment = env.texture;
  pmrem.dispose();
  environment.dispose();

  const key = new THREE.DirectionalLight(0xfff9ef, 1.4);
  key.castShadow = true;
  key.shadow.mapSize.set(1024, 1024);
  key.shadow.bias = -.00008;
  scene.add(key, key.target);
  const fill = new THREE.HemisphereLight(0xe5f1ff, 0xb1b3ba, .40);
  fill.position.copy(up);
  scene.add(fill);
  const camera = new THREE.PerspectiveCamera(45, 1, .001, 36);
  camera.up.copy(up);
  camera.position.set(1, -2, 1.5);
  const controls = new OrbitControls(camera, canvas);
  controls.minDistance = .002;
  controls.maxDistance = 48;
  controls.zoomSpeed = .8;
  controls.screenSpacePanning = true;

  let model = null;
  let request = 0;
  let generation = 0;
  let disposed = false;
  let lens = 35;
  let width = 0;
  let height = 0;

  function render() {
    request = 0;
    if (disposed || !model) return;
    const w = container.clientWidth, h = container.clientHeight;
    if (!w || !h) return;
    if (w !== width || h !== height) {
      width = w;
      height = h;
      renderer.setSize(w, h, false);
      camera.aspect = w/h;
    }
    const distance = camera.position.distanceTo(controls.target);
    // Fit the full 36 × 24 mm reference frame even in a tall handset viewport.
    const slope = Math.max(12, 18/camera.aspect)/lens;
    camera.fov = THREE.MathUtils.radToDeg(2*Math.atan(slope));
    camera.near = Math.max(.00002, Math.min(.045, distance*.02));
    camera.far = distance+18;
    camera.updateProjectionMatrix();
    const field = 2*distance*slope;
    scale.update(field, height);
    model.cutaway(camera.position);
    // Concentrate the shadow map on the work when inspecting small parts.
    const span = Math.max(.025, Math.min(6, field*Math.max(1,camera.aspect)));
    key.target.position.copy(controls.target);
    key.position.copy(controls.target).addScaledVector(sunlight, 1.6*span);
    const shadow = key.shadow.camera;
    shadow.left = shadow.bottom = -span;
    shadow.right = shadow.top = span;
    shadow.near = .001;
    shadow.far = span*3.2;
    shadow.updateProjectionMatrix();
    key.shadow.normalBias = span*.0011;
    renderer.render(scene, camera);
  }

  function invalidate() {
    if (!request && !disposed) request = requestAnimationFrame(render);
  }
  controls.addEventListener('change', invalidate);
  const observer = new ResizeObserver(invalidate);
  observer.observe(container);

  function focus(position, turn=0) {
    const target = new THREE.Vector3().fromArray(position);
    camera.position.sub(controls.target);
    if (turn) camera.position.applyAxisAngle(camera.up, turn);
    camera.position.add(target);
    controls.target.copy(target);
    controls.update();
    invalidate();
  }

  function pointAt(event) {
    if (!model) return;
    const bounds = canvas.getBoundingClientRect();
    const pointer = new THREE.Vector2(2*(event.clientX-bounds.left)/bounds.width-1,
                                     1-2*(event.clientY-bounds.top)/bounds.height);
    const ray = new THREE.Raycaster();
    ray.setFromCamera(pointer, camera);
    const visible = [];
    model.root.traverseVisible(object => {
      if (object.isMesh) visible.push(object);
    });
    const hit = ray.intersectObjects(visible, false)[0];
    if (!hit) return;
    const offset = camera.position.clone().sub(controls.target);
    offset.setLength(Math.max(controls.minDistance, Math.min(offset.length(),hit.distance)*.47));
    controls.target.copy(hit.point);
    camera.position.copy(hit.point).add(offset);
    controls.update();
    invalidate();
  }
  canvas.addEventListener('dblclick', pointAt);

  function view(shot) {
    if (typeof shot === 'string') shot = model?.shots[shot];
    if (!shot) return;
    lens = shot.lens || 35;
    if (model) model.robot.visible = !shot.hide_robot;
    camera.position.fromArray(shot.eye);
    controls.target.fromArray(shot.target);
    controls.update();
    invalidate();
  }

  return {
    async load(doc) {
      const token = ++generation;
      const next = createModel(doc);
      try {
        await next.prepare(renderer);
        next.pose(doc.start);
      } catch (error) {
        next.dispose();
        throw error;
      }
      if (token !== generation || disposed) {
        next.dispose();
        return;
      }
      model?.dispose();
      model = next;
      scene.add(model.root);
      view(doc.shots.robot || Object.values(doc.shots)[0]);
    },
    pose(frame) {
      model?.pose(frame);
      invalidate();
    },
    showRobot(visible) {
      if (model) model.robot.visible = Boolean(visible);
      invalidate();
    },
    view, focus,
    dispose() {
      if (disposed) return;
      disposed = true;
      cancelAnimationFrame(request);
      observer.disconnect();
      controls.dispose();
      canvas.removeEventListener('dblclick', pointAt);
      canvas.remove();
      scale.element.remove();
      container.style.position = previousPosition;
      model?.dispose();
      model = null;
      key.shadow.dispose();
      env.dispose();
      renderer.dispose();
    },
  };
}
