import * as THREE from 'three';
import { RGBELoader } from '../../vendor/three/RGBELoader.js';

// Incident radiance baked with Cycles in each furnished room. The map's
// axes match the world axes so reflections follow the room as the eye moves.
export async function roomLight(renderer, url) {
  const source = await new RGBELoader().loadAsync(url);
  const pmrem = new THREE.PMREMGenerator(renderer);
  try {
    return pmrem.fromEquirectangular(source);
  } finally {
    source.dispose();
    pmrem.dispose();
  }
}

const vertex = `
varying vec2 screen;
void main() {
  screen = uv;
  gl_Position = vec4(position.xy, 0., 1.);
}`;

// Inverse depth is affine across a projected plane. Measure how much of
// the local hemisphere is occluded above the tangent plane. Falloff in
// metres prevents a hand near the camera from shading the far wall.
const fragment = `
varying vec2 screen;
uniform sampler2D colorMap;
uniform sampler2D depthMap;
uniform vec2 pixel;
uniform vec2 range;
uniform float focal;

float invDepth(vec2 uv) {
  float depth = texture2D(depthMap, uv).r;
  return mix(range.x, range.y, depth);
}

float slope(vec2 delta, float center) {
  float a = center - invDepth(screen - delta);
  float b = invDepth(screen + delta) - center;
  return abs(a) < abs(b) ? a : b;
}

float obscurance() {
  float center = invDepth(screen);
  vec2 grad = vec2(slope(vec2(pixel.x, 0.), center), slope(vec2(0., pixel.y), center));
  float norm = inversesqrt(1. + dot(grad,grad) * focal*focal / (center*center));
  float sum = 0.;
  for (int i=0; i<8; i++) {
    float angle = float(i) * 0.78539816;
    vec2 dir = floor(vec2(cos(angle),sin(angle)) + 0.5);
    float rad = 1.;
    float peak = 0.;
    for (int j=0; j<5; j++) {
      vec2 offset = dir*floor(rad);
      vec2 hit = screen + pixel*offset;
      if (any(lessThan(hit,vec2(0.))) || any(greaterThan(hit,vec2(1.)))) break;
      float nearDepth = invDepth(hit);
      float height = nearDepth - center;
      float distance2 = dot(offset,offset)/(focal*focal) + pow(abs(height)/center,2.);
      float weight = max(0.,1.-distance2/(.38*nearDepth*.38*nearDepth));
      float rise = (height-dot(offset,grad))*norm/center;
      peak = max(peak, rise * inversesqrt(distance2) * weight);
      rad *= 2.4;
    }
    sum += min(1.,peak*peak);
  }
  return sum*.125;
}

void main() {
  vec3 linear = texture2D(colorMap,screen).rgb;
  gl_FragColor = vec4(linear*(1.-.87*obscurance()),1.);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
  // Match the mid-tone contrast of the AgX look used in the stills.
  vec3 c = clamp(gl_FragColor.rgb,0.,1.);
  gl_FragColor.rgb = mix(c, c*c*(3.-2.*c), .32);
}`;

export function contactShading(renderer) {
  if (!renderer.capabilities.isWebGL2 || !renderer.extensions.has('EXT_color_buffer_float')) {
    return {render: (scene, camera) => renderer.render(scene,camera), dispose() {}};
  }
  const target = new THREE.WebGLRenderTarget(1,1,{
    samples: Math.min(4, renderer.capabilities.maxSamples),
    type: THREE.HalfFloatType,
    depthTexture: new THREE.DepthTexture(1,1,THREE.UnsignedIntType),
  });
  const uniforms = {
    colorMap: {value:target.texture},
    depthMap: {value:target.depthTexture},
    pixel: {value:new THREE.Vector2()},
    range: {value:new THREE.Vector2()},
    focal: {value:0},
  };
  const material = new THREE.ShaderMaterial({
    uniforms, vertexShader:vertex, fragmentShader:fragment,
    depthWrite:false, depthTest:false
  });
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(2,2),material);
  const eye = new THREE.Camera();
  const size = new THREE.Vector2();

  return {
    render(scene, camera) {
      renderer.getDrawingBufferSize(size);
      target.setSize(size.x,size.y);
      uniforms.pixel.value.set(1/size.x,1/size.y);
      uniforms.range.value.set(1/camera.near,1/camera.far);
      uniforms.focal.value = size.y * camera.projectionMatrix.elements[5] / 2;
      renderer.setRenderTarget(target);
      renderer.render(scene,camera);
      renderer.setRenderTarget(null);
      renderer.render(quad,eye);
    },
    dispose() {
      target.dispose();
      quad.geometry.dispose();
      material.dispose();
    }
  };
}
