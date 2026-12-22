import * as THREE from 'three';
import { OrbitControls } from '../../vendor/three/OrbitControls.js';
import { mergeGeometries, toCreasedNormals } from '../../vendor/three/BufferGeometryUtils.js';
import {roomLight, lightSurface, lightVolume, contactShading, ceilingPanels, reflectPanels, panelShadows} from './lighting.js';
import {tappedSurface} from './worktop.js';
import {box, cylinder, grainTexture, coat} from './surface.js';
import {ruler} from './ruler.js';
import {liquidMesh, liquidStream, vertical} from './liquid.js';
import {vessel, streamMaterial} from './glass.js';
import {chuckCenter, polishedFace} from './benchReflection.js';
import {resistMesh} from './resist.js';
import {jacketGeometry} from './jacket.js';

const up = new THREE.Vector3(0, 0, 1);
const panelDirection = new THREE.Vector3(-0.20, -0.18, 1).normalize();

function exportedMesh(data, sharp) {
  const geometry = new THREE.BufferGeometry();
  const {verts: points, faces} = data;
  geometry.setAttribute('position', new THREE.BufferAttribute(points, 3));
  geometry.setIndex(new THREE.BufferAttribute(faces, 1));
  if (data.uv) geometry.setAttribute('uv', new THREE.BufferAttribute(data.uv, 2));
  if (data.normals) {
    geometry.setAttribute('normal', new THREE.BufferAttribute(data.normals, 3));
    return geometry;
  }
  if (sharp && faces.length < 30000) {
    // The crease helper hashes positions at a fixed precision. Working in mm
    // keeps it from joining opposite walls of a miniature screw socket.
    // Other meshes may share the input vertex buffer.
    geometry.setAttribute('position', new THREE.BufferAttribute(points.slice(), 3));
    geometry.scale(1000, 1000, 1000);
    const result = toCreasedNormals(geometry, Math.PI / 5);
    result.scale(.001, .001, .001);
    geometry.dispose();
    return result;
  }
  geometry.computeVertexNormals();
  return geometry;
}

function primitive(g, material) {
  const [a, b, c] = g.size;
  switch (g.shape) {
    case 'plane': return new THREE.PlaneGeometry(2*a, 2*b);
    case 'box': return material.map ? new THREE.BoxGeometry(2*a, 2*b, 2*c) : box(a,b,c);
    case 'cylinder': return material.map || material.transparent
      ? new THREE.CylinderGeometry(a, a, 2*b, 48).rotateX(Math.PI / 2) : cylinder(a,b);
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
    alphaTest: spec.decal ? .01 : 0,
    side: spec.decal ? THREE.DoubleSide : THREE.FrontSide,
    transparent: glass || (!spec.decal && spec.color[3] < 1),
    opacity: glass ? Math.max(.17, 1-spec.transmit) : spec.color[3],
    envMapIntensity: 1,
  });
  if (spec.decal) {
    // Preserve partial coverage of small lettering as the atlas shrinks.
    // Draw ink after the opaque surfaces and before glass and liquid.
    material.blending = THREE.CustomBlending;
    material.blendSrc = THREE.SrcAlphaFactor;
    material.blendDst = THREE.OneMinusSrcAlphaFactor;
    material.polygonOffset = true;
    material.polygonOffsetUnits = -1;
  }
  if (material.transparent) {
    material.depthWrite = false;
    material.side = THREE.DoubleSide;
    if (glass) {
      // Attenuation per air/glass interface. Close beakers are composited
      // over the refracted image of the shelf, liquid and equipment.
      material.roughness = Math.max(.032, spec.rough);
      material.opacity = Math.max(.042, 1-spec.transmit);
      if (key.includes('amber')) material.opacity = key.includes('amberglass') ? .77 : .49;
      // Scatter light across the two faces of the etched viewport insert.
      if (key.includes('x3_diffuser')) material.opacity = .61;
      if (key.includes('amber_pc') || key.startsWith('scene/sash/') || key==='resistDrop') {
        // Filter the background separately at each tinted interface.
        material.blending = THREE.CustomBlending;
        material.blendSrc = THREE.SrcAlphaFactor;
        material.blendDst = THREE.ConstantColorFactor;
        material.blendColor.copy(color).multiplyScalar(.94);
        material.opacity = .12;
      }
      // Dense amber glass occludes the shelf it sits on. Include the
      // bottle wall in the depth and shadow maps after drawing the fill.
      if (key.includes('amberglass')) material.depthWrite = true;
      // A vessel's underside and the supporting shelf share a plane.
      // Keep the shelf in front of the glass underside at contact.
      material.polygonOffset = true;
      material.polygonOffsetUnits = 2;
      material.polygonOffsetFactor = .5;
      material.onBeforeCompile = shader => {
        shader.fragmentShader = shader.fragmentShader.replace('#include <opaque_fragment>', `
          float edge = 1. - abs(dot(normalize(vViewPosition), normal));
          float fresnel = mix(.036, 1., pow(edge, 5.));
          float loss = mix(opacity, .99, pow(edge, 4.5));
          outgoingLight = (reflectedLight.indirectSpecular +
                           .16 * reflectedLight.directSpecular) / loss;
          outgoingLight += max(0., opacity - .13) * totalDiffuse;
          diffuseColor.a = loss;
          #include <opaque_fragment>
        `);
      };
    }
  }
  if (spec.glow || key.startsWith('luminaire')) {
    material.emissive.copy(color);
    material.emissiveMap = map;
    material.emissiveIntensity = map ? 1.34 : spec.glow || 2;
    if (map) material.color.setRGB(.004, .004, .004);
  }
  return material;
}

function liquidGeometry(surface) {
  const mesh = new THREE.BufferGeometry();
  mesh.setAttribute('position', new THREE.Float32BufferAttribute(surface.vertices,3));
  mesh.setAttribute('normal', new THREE.Float32BufferAttribute(surface.normals,3));
  mesh.setIndex(surface.triangles);
  return mesh;
}

// Fill the dispenser-to-chip gap from the recorded parcel locations.
// All parcels share a single sphere. The wet footprint moves with the chip.
function dispenseView(chip, root, material, retain) {
  const cap = new THREE.Mesh(retain(liquidGeometry(resistMesh())), material);
  const sphere = retain(new THREE.SphereGeometry(1,24,12));
  const drops = [];
  chip.add(cap);
  function place(mesh,values) {
    mesh.visible=Boolean(values);
    if (!values) return;
    mesh.position.fromArray(values);
    mesh.scale.setScalar(values[3]);
  }
  return dose => {
    place(cap,dose?.cap);
    const air=dose?.drops || [];
    while (drops.length<air.length) {
      const parcel = new THREE.Mesh(sphere,material);
      drops.push(parcel);
      root.add(parcel);
    }
    drops.forEach((parcel,i)=>place(parcel,air[i]));
  };
}

function setRotation(object, quaternion, first = 0) {
  // The snapshots use world poses and scalar-first quaternions.
  object.quaternion.set(quaternion[first+1], quaternion[first+2],
                        quaternion[first+3], quaternion[first]);
}

function shadeRecess(geometry, g) {
  // Work in body coordinates. The room probes do not resolve light
  // blocked inside a socket or a 0.7 mm chuck vacuum channel.
  const chuck = chuckCenter(g);
  const source = new THREE.Object3D();
  source.position.fromArray(g.position);
  setRotation(source, g.quaternion);
  source.updateMatrix();
  const points = geometry.getAttribute('position');
  const colors = new Float32Array(points.count * 3);
  const v = new THREE.Vector3();
  const n = new THREE.Vector3();
  const height = 2*g.position[2];
  const radius = Math.max(...g.size);
  for (let i = 0; i < points.count; ++i) {
    v.fromBufferAttribute(points, i).applyMatrix4(source.matrix);
    let light = 1;
    if (chuck) {
      n.fromBufferAttribute(geometry.attributes.normal,i).applyQuaternion(source.quaternion);
      const r = Math.hypot(v.x-chuck[0],v.y-chuck[1]);
      const z = v.z-chuck[2];
      if (r < .059 && z>-.002 && (n.z < .9 || z<-.0001)) {
        light = .09+.15*THREE.MathUtils.smoothstep(z,-.0018,0);
      }
    } else if (Math.hypot(v.x,v.y)<radius*.82 && v.z>height*.2) {
      light = 1 - .64*THREE.MathUtils.smoothstep(1-v.z/height, .05, .4);
    }
    colors.fill(light, i*3, i*3+3);
  }
  geometry.setAttribute('color', new THREE.BufferAttribute(colors, 3));
}

// A jacket follows the solver's articulated nodes. The hit point identifies
// the nearest rigid link so forces act at the same place as the pointer.
class Lead {
  constructor(parts, root, bodies, material) {
    this.parts = parts;
    this.nodes = parts.map(g => bodies[g.body]);
    this.radius = parts[0].size[0];
    this.tip = new THREE.Vector3().fromArray(parts.at(-1).position).multiplyScalar(2);
    this.tube = new THREE.Mesh(new THREE.BufferGeometry(), material);
    this.tube.userData.lead = this;
    this.tube.receiveShadow = this.tube.castShadow = true;
    root.add(this.tube);
  }

  update() {
    const last = this.nodes.at(-1);
    const end = this.tip.clone().applyQuaternion(last.quaternion).add(last.position);
    const points = this.nodes.map(node => node.position);
    points.push(end);
    if (this.points?.every((p, i) => p.distanceToSquared(points[i]) < 4e-12)) return;
    this.points = points.map(p => p.clone());
    this.tube.geometry.dispose();
    this.tube.geometry = jacketGeometry(this.points, this.radius);
  }

  bodyAt(point) {
    const test = new THREE.Vector3();
    let closest = Infinity, body;
    this.parts.forEach((part, i) => {
      const segment = new THREE.Line3(this.points[i], this.points[i+1]);
      const distance = segment.closestPointToPoint(point, true, test).distanceToSquared(point);
      if (distance < closest) {
        closest = distance;
        body = part.body;
      }
    });
    return body;
  }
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
  let stream, streamFinish;
  const cups = [];
  const lamps = [];
  const leads = [];
  const apertures = new THREE.Vector4(0,0,0,0);
  // Storage faces the aisle. The right-hand door is at the smaller world X.
  const leaves = ['lower_right','lower_left','upper_right','upper_left']
    .map(side => bodies[doc.bodies.indexOf('scene/aisle/storage_2_'+side)]);
  let worktop, doseView;
  const resources = new Set();
  const floor = doc.solids.find(g => g.name === 'epoxy_floor');
  const materials = new Map();
  const recessMaterials = new Map();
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
    object.castShadow = !g.shell && material.depthWrite && g.name !== 'epoxy_floor';
    if (g.name.startsWith('wet/fluid/bottle')) object.renderOrder = -1;
    if (doc.materials[g.material].decal) {
      object.castShadow = false;
      object.renderOrder = 1;
    }
    object.receiveShadow = !g.shell;
    object.userData.body = g.body;
    bodies[g.body].add(object);
    if (g.shell) {
      if (!walls.has(g.shell)) walls.set(g.shell, []);
      walls.get(g.shell).push(object);
    }
    return object;
  }

  async function prepare(renderer, ambient) {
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
    const grain = retain(grainTexture(renderer));
    const atlas = doc.light ? retain(await loader.loadAsync(doc.light)) : null;
    const probes = doc.bounce && renderer.capabilities.isWebGL2 ? retain(lightVolume(doc.bounce)) : null;
    const bay = probes && doc.bay && {
      ...doc.bay, apertures, atlas:retain(lightVolume(doc.bay.data))
    };
    const surfaces = new Set(doc.solids.filter(g => g.shell || g===floor).map(g=>g.material));
    const panels = ceilingPanels(doc,renderer.capabilities.isWebGL2);
    if (panels?.probes) retain(panels.probes.atlas);
    if (doc.bodies.includes('resist')) {
      const spec = {color:[.92,.66,.35,1],rough:.043,metal:0,transmit:.93};
      const material = retain(finish('resistDrop',spec,textures));
      // Focus on the transparent bead instead of the wall behind it.
      material.depthWrite = true;
      if (panels) reflectPanels(material,panels,true);
      doseView=dispenseView(bodies[doc.bodies.indexOf('sample')],root,material,retain);
    }
    for (const [name, spec] of Object.entries(doc.materials)) {
      const material = retain(finish(name, spec, textures));
      coat(material, name, spec, grain);
      const field = surfaces.has(name) ? atlas : probes;
      if (field && !material.transparent && !spec.glow && spec.metal < .82 &&
          !name.startsWith('luminaire') && spec.base!=='newport') {
        lightSurface(material,field,floor,bay);
      }
      const polished = spec.metal >= .48 || (spec.rough <= .69 && !spec.decal &&
                         !spec.glow && !surfaces.has(name) && !name.startsWith('luminaire'));
      if (panels && (spec.transmit > .6 || (polished && !material.transparent))) {
        reflectPanels(material,panels,spec.transmit > .6);
      }
      panelShadows(material);
      materials.set(name, material);
    }
    const batches = new Map();
    const cables = new Map();
    const placement = new THREE.Object3D();
    for (const g of doc.solids) {
      let material = materials.get(g.material);
      if (g.name==='newport_surface' && doc.tap) {
        worktop = tappedSurface(bodies[g.body],g,material,exportedMesh(doc.tap,false),panels);
        ambient.bind?.(material);
      }
      if (g.wire) {
        if (!cables.has(g.wire)) cables.set(g.wire, []);
        cables.get(g.wire).push(g);
        continue;
      }
      if (g.shape === 'mesh') {
        if (!meshes.has(g.mesh)) {
          const part = exportedMesh(doc.meshes[g.mesh], !robots.has(g.body));
          const socket = doc.bodies[g.body].startsWith('screw/') && g.position[2] > 0;
          if (socket || chuckCenter(g)) shadeRecess(part, g);
          meshes.set(g.mesh, part);
        }
        const part = meshes.get(g.mesh);
        if (part.hasAttribute('color')) {
          if (!recessMaterials.has(g.material)) {
            const shaded = retain(material.clone());
            shaded.onBeforeCompile = material.onBeforeCompile;
            shaded.customProgramCacheKey = material.customProgramCacheKey;
            shaded.vertexColors = true;
            recessMaterials.set(g.material, shaded);
          }
          material = recessMaterials.get(g.material);
        }
        if (chuckCenter(g)) ambient.bind?.(material);
        const object = attach(g, part, material, true);
        if (g.name.startsWith('wet/cup') && g.name.endsWith('/glass')) {
          const index = Number(doc.bodies[g.body].slice(-1));
          cups.push(vessel(object,index));
        }
        continue;
      }
      const geometry = primitive(g, material);
      if (g.name.startsWith('indicator/')) {
        const [, digit, bit] = g.name.split('/');
        lamps.push([attach(g, geometry, material, true), +digit, 1 << +bit]);
        continue;
      }
      if (g.name.startsWith('wet/fluid')) {
        const fluid = retain(material.clone());
        fluid.onBeforeCompile = material.onBeforeCompile;
        fluid.customProgramCacheKey = material.customProgramCacheKey;
        fluid.transparent = true;
        fluid.depthWrite = false;
        const object = attach(g, geometry, fluid, true);
        fluids.set(g.name, {object, g, initial:[...g.position, ...g.size]});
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
    for (const cup of cups) cup.fluid = fluids.get('wet/fluid/cup'+cup.index);
    for (const parts of cables.values()) {
      leads.push(new Lead(parts, root, bodies, materials.get(parts[0].material)));
    }
    for (const {g, material, pieces} of batches.values()) {
      const merged = pieces.length === 1 ? pieces[0] : mergeGeometries(pieces);
      attach(g, merged, material, false);
      if (pieces.length > 1) pieces.forEach(part => part.dispose());
    }
  }

  function pour(shape) {
    if (stream) {
      root.remove(stream);
      resources.delete(stream.geometry);
      stream.geometry.dispose();
      stream = null;
    }
    if (!shape) return;
    streamFinish ??= retain(streamMaterial(fluids.get(shape.names[0]).object.material));
    for (const name of shape.names) fluids.get(name).object.visible = false;
    stream = new THREE.Mesh(retain(liquidGeometry(shape)), streamFinish);
    root.add(stream);
  }

  function indicators(digits) {
    for (const [lamp, digit, mask] of lamps) lamp.visible = Boolean(digits?.[digit] & mask);
  }

  function pose(frame) {
    for (const [i, values] of Object.entries(frame.pose)) {
      const body = bodies[i];
      body.position.fromArray(values);
      setRotation(body, values, 3);
    }
    for (const lead of leads) lead.update();
    doseView?.(frame.resist);
    indicators(frame.digits || doc.start.digits);
    const jet = liquidStream(frame, doc.bodies);
    for (const [name, sample] of fluids) {
      const {object, g} = sample;
      const values = frame.liquid ? frame.liquid[name] : name.includes('bottle') && sample.initial;
      object.visible = Boolean(values);
      if (!object.visible) continue;
      if (g.shape === 'cylinder') {
        sample.fill = values;
        updateSurface(sample, jet?.impact?.name === name ? jet.impact : null);
      } else {
        object.position.fromArray(values);
        object.scale.setScalar(values[3] / g.size[0]);
      }
      if (values.length >= 10) {
        object.material.color.copy(rgb(values.slice(6, 9)));
        object.material.opacity = Math.min(values[9], .19);
      }
    }
    pour(jet);
    if (jet?.impact) return fluids.get(jet.impact.name).volume;
  }

  function updateSurface(sample, impact=null) {
    const {object, g, fill, last} = sample;
    const q = bodies[g.body].quaternion;
    const up = vertical(q.w,q.x,q.y,q.z);
    if (last && impact===last.impact && fill[4] === last.height &&
        up.every((x,i)=>Math.abs(x-last.up[i])<.00025)) return;
    const surface = liquidMesh(g.name,fill,up,impact);
    resources.delete(object.geometry);
    object.geometry.dispose();
    object.geometry = retain(liquidGeometry(surface));
    object.position.set(0,0,0);
    sample.last = {up,height:fill[4],impact};
    sample.level = surface.height;
    sample.volume = surface.volume;
  }

  function cutaway(position, target, width) {
    worktop?.update(target,width);
    leaves.forEach((door,i)=>{
      if (!door) return;
      // The closed leaves face +Y with a world yaw of 180 degrees.
      const {z,w} = door.quaternion;
      const opening = 2*Math.atan2(Math.abs(w),Math.abs(z));
      apertures.setComponent(i, Math.min(1, opening/(Math.PI/2)));
    });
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

  function physics(poses, digits) {
    if (digits) indicators(digits);
    for (let i = 0, offset = 0; offset < poses.length; ++i, offset += 7) {
      bodies[i].position.fromArray(poses, offset);
      setRotation(bodies[i], poses, offset+3);
    }
    for (const lead of leads) lead.update();
    for (const sample of fluids.values()) {
      if (sample.object.visible && sample.fill) updateSurface(sample);
    }
  }

  return {root, robot, prepare, pose, physics, cutaway, bodies, cups, shots: doc.shots,
    face:polishedFace(doc,bodies),
    surface(hit) { return !worktop?.cut(hit); },
    dispose() {
      root.removeFromParent();
      worktop?.dispose();
      for (const lead of leads) lead.tube.geometry.dispose();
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

export async function createInspector(container, response) {
  const renderer = new THREE.WebGLRenderer({antialias: true, powerPreference: 'high-performance'});
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.AgXToneMapping;
  renderer.toneMappingExposure = 1;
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
  scene.background = new THREE.Color(0x000000);
  const ambient = contactShading(renderer, response);
  let env;

  const key = new THREE.DirectionalLight(0xfff9ef, 1.28);
  key.castShadow = true;
  key.shadow.mapSize.set(1024, 1024);
  key.shadow.bias = -.00008;
  scene.add(key, key.target);
  const fill = new THREE.HemisphereLight(0xe5f1ff, 0xb1b3ba, .17);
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
  let gripMode;
  let dragging;
  let width = 0;
  let height = 0;
  const measure = ruler(container, canvas, firstHit, invalidate);

  function render() {
    request = 0;
    if (disposed || !model) return;
    const w = container.clientWidth, h = container.clientHeight;
    if (!w || !h) return;
    if (w !== width || h !== height) {
      width = w;
      height = h;
      // Resolve fine threads and lettering even on a narrow phone screen.
      // Limit supersampling as the area of the HDR render target grows.
      const ratio = Math.min(Math.max(1.4,window.devicePixelRatio || 1),
                             Math.max(1,Math.sqrt(1600000/(w*h))));
      renderer.setDrawingBufferSize(w,h,ratio);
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
    model.cutaway(camera.position,controls.target,field*camera.aspect);
    // Concentrate the shadow map on the work when inspecting small parts.
    const span = Math.max(.025, Math.min(6, field*Math.max(1,camera.aspect)));
    key.target.position.copy(controls.target);
    key.position.copy(controls.target).addScaledVector(panelDirection, 1.6*span);
    const shadow = key.shadow.camera;
    shadow.left = shadow.bottom = -span;
    shadow.right = shadow.top = span;
    shadow.near = .001;
    shadow.far = span*3.2;
    shadow.updateProjectionMatrix();
    key.shadow.normalBias = span*.0011;
    ambient.render(scene, camera, distance, measure.active ? 0 : lens, model);
    measure.draw(camera, width, height);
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

  function rayAt(event) {
    const bounds = canvas.getBoundingClientRect();
    const pointer = new THREE.Vector2(2*(event.clientX-bounds.left)/bounds.width-1,
                                     1-2*(event.clientY-bounds.top)/bounds.height);
    const ray = new THREE.Raycaster();
    ray.setFromCamera(pointer, camera);
    return ray;
  }

  function surfaceHit(ray) {
    const visible = [];
    model.root.traverseVisible(object => {
      if (object.isMesh) visible.push(object);
    });
    return ray.intersectObjects(visible, false).find(model.surface);
  }

  function firstHit(event) {
    return surfaceHit(rayAt(event));
  }

  function pointAt(event) {
    if (!model || measure.active) return;
    const hit = firstHit(event);
    if (!hit) return;
    const offset = camera.position.clone().sub(controls.target);
    offset.setLength(Math.max(controls.minDistance, Math.min(offset.length(),hit.distance)*.47));
    controls.target.copy(hit.point);
    camera.position.copy(hit.point).add(offset);
    controls.update();
    invalidate();
  }
  function grab(event) {
    if (dragging) {
      if (event.pointerType==='touch' && dragging.depthId==null) {
        event.stopImmediatePropagation();
        canvas.setPointerCapture(event.pointerId);
        dragging.depthId=event.pointerId;
        dragging.depthY=event.clientY;
      }
      return;
    }
    if (!gripMode || !model || !event.isPrimary || event.button !== 0 || event.shiftKey) return;
    const hit = firstHit(event);
    if (!hit) return;
    const data = hit.object.userData;
    const body = data.lead ? data.lead.bodyAt(hit.point) : data.body;
    if (!gripMode.movable.has(body)) return;
    const local = model.bodies[body].worldToLocal(hit.point.clone()).toArray();
    const normal = camera.getWorldDirection(new THREE.Vector3());
    dragging = {
      id: event.pointerId,
      pointer: event,
      plane: new THREE.Plane().setFromNormalAndCoplanarPoint(normal, hit.point)
    };
    event.stopImmediatePropagation();
    canvas.setPointerCapture(event.pointerId);
    canvas.style.cursor = 'grabbing';
    controls.enabled = false;
    gripMode.send({op:'grab', body, local, target:hit.point.toArray()});
  }

  function pull() {
    const point = rayAt(dragging.pointer).ray.intersectPlane(dragging.plane, new THREE.Vector3());
    if (point) gripMode.send({op:'move', target:point.toArray()});
  }

  // Move the grip plane along the view axis. The target stays on the
  // pointer ray and the solver applies the same force limit in all axes.
  function depth(pixels) {
    const plane = dragging.plane;
    const distance = -plane.distanceToPoint(camera.position);
    const scale = 2*Math.tan(THREE.MathUtils.degToRad(camera.fov*.5)) / canvas.clientHeight;
    const next = THREE.MathUtils.clamp(distance*Math.exp(pixels*scale),2*camera.near,camera.far);
    plane.constant += distance-next;
    pull();
  }

  function wheel(event) {
    if (!dragging) return;
    event.preventDefault();
    event.stopImmediatePropagation();
    const unit = [1,16,canvas.clientHeight][event.deltaMode];
    depth(event.deltaY*unit);
  }

  function move(event) {
    if (dragging?.id === event.pointerId) {
      dragging.pointer = event;
      pull();
    } else if (dragging?.depthId === event.pointerId) {
      depth(event.clientY - dragging.depthY);
      dragging.depthY = event.clientY;
    }
  }

  function release(event) {
    if (!dragging) return;
    if (event && event.pointerId !== dragging.id) {
      if (event.pointerId === dragging.depthId) dragging.depthId=null;
      return;
    }
    gripMode.send({op:'release'});
    const {id,depthId} = dragging;
    dragging = null;
    for (const pointer of [id,depthId]) {
      if (pointer!=null && canvas.hasPointerCapture(pointer)) canvas.releasePointerCapture(pointer);
    }
    canvas.style.cursor = 'grab';
    controls.enabled = true;
  }
  canvas.addEventListener('dblclick', pointAt);
  canvas.addEventListener('pointerdown', grab, true);
  canvas.addEventListener('pointermove', move);
  canvas.addEventListener('wheel', wheel, {capture:true,passive:false});
  canvas.addEventListener('lostpointercapture', release);

  function view(shot) {
    if (typeof shot === 'string') shot = model?.shots[shot];
    if (!shot) return;
    measure.clear();
    lens = shot.lens || 35;
    if (model) model.robot.visible = !shot.hide_robot;
    camera.position.fromArray(shot.eye);
    controls.target.fromArray(shot.target);
    if (shot.autoFocus) {
      model.root.updateMatrixWorld(true);
      const direction = controls.target.clone().sub(camera.position).normalize();
      const hit = surfaceHit(new THREE.Raycaster(camera.position,direction));
      if (hit) controls.target.copy(hit.point);
    }
    controls.update();
    invalidate();
  }

  return {
    async load(doc, isActive) {
      const token = ++generation;
      const next = createModel(doc);
      let illumination;
      try {
        illumination = await roomLight(renderer, doc.environment);
        await next.prepare(renderer,ambient);
        next.pose(doc.start);
      } catch (error) {
        illumination?.dispose();
        next.dispose();
        throw error;
      }
      if (token !== generation || disposed || !isActive()) {
        illumination.dispose();
        next.dispose();
        return;
      }
      env?.dispose();
      env = illumination;
      scene.environment = env.texture;
      model?.dispose();
      model = next;
      const litho = ['fab.coat_bake', 'fab.write_develop', 'fab.develop'].includes(doc.task);
      key.color.setHex(litho ? 0xffcd49 : 0xfff9ef);
      fill.color.setHex(litho ? 0xffb328 : 0xe5f1ff);
      fill.groundColor.setHex(litho ? 0xd3972b : 0xb1b3ba);
      scene.add(model.root);
      view(doc.shots.robot || Object.values(doc.shots)[0]);
    },
    pose(frame) {
      const receivingVolume = model?.pose(frame);
      invalidate();
      return receivingVolume;
    },
    showRobot(visible) {
      measure.clear();
      if (model) model.robot.visible = Boolean(visible);
      invalidate();
    },
    view, focus, measure,
    hitAt: firstHit,
    updateBodies(update) {
      if (!model) return;
      update(model.bodies, model.root);
      invalidate();
    },
    viewpoint() {
      return {eye:camera.position.toArray(), target:controls.target.toArray(), lens};
    },
    grips(mode) {
      release();
      gripMode = mode;
      canvas.style.cursor = mode ? 'grab' : '';
    },
    physics(poses, digits) {
      model?.physics(poses, digits);
      invalidate();
    },
    dispose() {
      if (disposed) return;
      disposed = true;
      cancelAnimationFrame(request);
      observer.disconnect();
      controls.dispose();
      measure.dispose();
      release();
      canvas.removeEventListener('dblclick', pointAt);
      canvas.removeEventListener('pointerdown', grab, true);
      canvas.removeEventListener('pointermove', move);
      canvas.removeEventListener('wheel', wheel, true);
      canvas.removeEventListener('lostpointercapture', release);
      canvas.remove();
      scale.element.remove();
      container.style.position = previousPosition;
      model?.dispose();
      model = null;
      key.shadow.dispose();
      env?.dispose();
      ambient.dispose();
      renderer.dispose();
    },
  };
}
