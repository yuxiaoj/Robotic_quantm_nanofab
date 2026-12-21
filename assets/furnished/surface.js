import * as THREE from 'three';

// A narrow edge radius catches the ceiling light at instrument and tool scale.
// Match the maximum radii used by the packed Cycles scenes.
export function box(a, b, c) {
  const radius = Math.min(.002, Math.min(a, b, c) * .125);
  const inner = new THREE.Vector3(a-radius, b-radius, c-radius);
  const shape = new THREE.BoxGeometry(2, 2, 2, 3, 3, 3);
  const {position, normal} = shape.attributes;
  const corner = new THREE.Vector3();
  const direction = new THREE.Vector3();
  for (let i=0; i<position.count; ++i) {
    direction.fromBufferAttribute(position, i);
    corner.set(Math.sign(direction.x), Math.sign(direction.y), Math.sign(direction.z));
    corner.multiply(inner);
    // The two middle vertices of each row delimit the flat face.
    direction.round().normalize();
    corner.addScaledVector(direction, radius);
    position.setXYZ(i, corner.x, corner.y, corner.z);
    normal.setXYZ(i, direction.x, direction.y, direction.z);
  }
  return shape;
}

export function cylinder(radius, half) {
  const rim = Math.min(.0015, .108 * Math.min(radius, half));
  const shape = new THREE.CylinderGeometry(1, 1, 2, 48, 5);
  const {position, normal} = shape.attributes;
  // Three rings at each end form a quarter circle. The disc shares its
  // units and normals with the last ring so the highlight wraps smoothly.
  for (let i=0; i<position.count; ++i) {
    const x = position.getX(i), y = position.getY(i), z = position.getZ(i);
    const side = Math.sign(y);
    const ring = Math.round((1 - Math.abs(y)) * 2.5);
    const radial = Math.sin(ring * Math.PI/4);
    const axial = Math.cos(ring * Math.PI/4);
    const r = radius - rim * (1-radial);
    position.setXYZ(i, r*x, side * (half - rim*(1-axial)), r*z);
    normal.setXYZ(i, x*radial, side*axial, z*radial);
  }
  return shape.rotateX(Math.PI/2);
}

// The shared, mipmapped field filters out the grain as its scale shrinks
// below a screen pixel. Keeping coordinates local makes it move with an item.
export function grainTexture(renderer) {
  const size = 256;
  const pixels = new Uint8Array(size*size);
  let seed = 2093;
  for (let i=0; i<pixels.length; ++i) {
    seed = (Math.imul(1664525,seed) + 1013904223) >>> 0;
    pixels[i] = seed >>> 24;
  }
  const field = new THREE.DataTexture(pixels, size, size, THREE.RedFormat);
  field.wrapS = field.wrapT = THREE.RepeatWrapping;
  field.minFilter = THREE.LinearMipmapLinearFilter;
  field.magFilter = THREE.LinearFilter;
  field.generateMipmaps = true;
  field.anisotropy = Math.min(4,renderer.capabilities.getMaxAnisotropy());
  field.needsUpdate = true;
  return field;
}

// Spatial frequency (per metre), colour spread and roughness spread.
// The physical model supplies the mean metalness and finish.
const styles = {
  brushed: [6000,.027,.031], cardboard: [1460,.34,.155],
  cloth: [2360,.210,.147], foil: [224,.050,.168],
  paint: [964,.068,.104], paper: [2100,.105,.11],
  plastic: [2450,.064,.11], powder: [1250,.105,.164],
  rubber: [1720,.139,.12], steel: [5300,.032,.042],
  floor: [580,.185,.09], machined: [7800,.028,.058],
  generic: [4800,.034,.064],
};

export function coat(material, key, spec, texture) {
  if (spec.decal || spec.glow || spec.transmit || spec.rough < .2 || key.startsWith('luminaire')) return;
  let style = spec.base.startsWith('scene/') ? spec.base.split('/').at(-3) : null;
  if (key === 'epoxy_floor') style = 'floor';
  if (spec.base === 'newport') style = 'brushed';
  style ??= spec.metal > .72 ? 'machined' : 'generic';
  if (!styles[style]) return;
  const [scale, tint, spread] = spec.base === 'newport' ? [4200,.010,.012] : styles[style];
  const axes = new THREE.Vector3(1,1,1);
  if (style === 'brushed') axes.set(.017,1.86,1.7);
  if (style === 'machined') axes.set(1,.9,.013);
  const patches = style === 'floor' ? 0 : style === 'brushed' ? 86 : 29;
  const params = new THREE.Vector4(scale, tint, spread, patches);
  material.onBeforeCompile = shader => {
    shader.uniforms.grain = {value:texture};
    shader.uniforms.grainAxes = {value:axes};
    shader.uniforms.finishParams = {value:params};
    shader.vertexShader = 'varying vec3 grainPoint;\n' + shader.vertexShader.replace(
      '#include <begin_vertex>', '#include <begin_vertex>\ngrainPoint = position;');
    shader.fragmentShader = `
      varying vec3 grainPoint;
      uniform sampler2D grain;
      uniform vec3 grainAxes;
      uniform vec4 finishParams;
      float variation(vec3 p) {
        vec2 uv = (p.xy + p.z*vec2(.616,.787)) / 256.;
        return 2.*texture2D(grain,uv).r - 1.;
      }
    ` + shader.fragmentShader.replace('#include <roughnessmap_fragment>', `
      #include <roughnessmap_fragment>
      float fine = variation(grainPoint*grainAxes*finishParams.x);
      float broad = variation(grainPoint*finishParams.w);
      float finishGrain = finishParams.w > 0. ? .78*fine + .28*broad : fine;
      diffuseColor.rgb *= 1. + finishParams.y*finishGrain;
      roughnessFactor = clamp(roughnessFactor + .56*finishParams.z*finishGrain, .05, 1.);
    `);
  };
}
