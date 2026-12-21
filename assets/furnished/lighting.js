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

// Irradiance sampled in Cycles just above the fixed surfaces of the room.
// Coordinates in metres let a single atlas cover individual ceiling tiles,
// panel seams and the floor without wrapping across the corners.
const roomDiffuse = `
  varying vec3 roomPoint;
  uniform sampler2D roomAtlas;
  uniform vec4 roomSize;

  vec4 enclosureLight(vec3 n) {
    vec3 p = roomPoint - vec3(roomSize.xy,0.);
    float span = 2.*roomSize.z+.08;
    float weight;
    vec2 local, tile;
    if (p.z < .005 && n.z > .96) {
      tile = vec2(0.,0.);
      local = p.xy;
      weight = .95;
    } else if (p.z > 2.94 && n.z < -.8) {
      tile = vec2(1.,0.);
      local = vec2(p.x,-p.y);
      weight = .87;
    } else if (abs(abs(p.y)-roomSize.w)<.015 && n.y*sign(p.y)<-.95) {
      tile = vec2(p.y>0. ? 0. : 1.,1.);
      local = vec2(sign(p.y)*p.x,p.z-1.5);
      weight = .88;
    } else if (abs(abs(p.x)-roomSize.z)<.015 && n.x*sign(p.x)<-.95) {
      tile = vec2(p.x<0. ? 0. : 1.,2.);
      local = vec2(-sign(p.x)*p.y,p.z-1.5);
      weight = .88;
    } else {
      return vec4(0.);
    }
    vec2 uv = (tile+.5+local/span)/vec2(2.,3.);
    vec3 field = texture2D(roomAtlas,uv).rgb;
    return vec4(4.*field*field,weight);
  }
`;

// Six samples at each probe encode illumination along +X,+Y,+Z,-X,-Y,-Z.
// Interpolate in space and combine the three faces towards the normal.
const mobileDiffuse = `
  varying vec3 roomPoint;
  uniform highp sampler3D roomAtlas;
  uniform vec4 roomSize;
  vec3 faceLight(vec3 uvw, float direction) {
    uvw.z = (uvw.z + direction) / 6.;
    vec3 level = texture(roomAtlas,uvw).rgb;
    return 8.*level*level;
  }
  vec4 enclosureLight(vec3 n) {
    vec3 pos = roomPoint + .052*n;
    vec3 coord = vec3((pos.xy - roomSize.xy) / (2.*roomSize.zw-.06) + .5,
                      (pos.z-.035) / 2.845);
    vec3 dims = vec3(textureSize(roomAtlas,0));
    dims.z /= 6.;
    vec3 uvw = (.5+clamp(coord,0.,1.)*(dims-1.))/dims;
    vec3 weights = n*n;
    vec3 diffuse = weights.x * faceLight(uvw,n.x < 0. ? 3. : 0.)
                 + weights.y * faceLight(uvw,n.y < 0. ? 4. : 1.)
                 + weights.z * faceLight(uvw,n.z < 0. ? 5. : 2.);
    return vec4(diffuse,.78);
  }
`;

export function lightVolume(buffer) {
  const size = Math.round(Math.cbrt(buffer.byteLength/12));
  if (size%2 || buffer.byteLength !== size**3*12) throw Error('Incomplete room lighting data.');
  const texture = new THREE.Data3DTexture(new Uint8Array(buffer), size, size, 3*size);
  texture.magFilter = texture.minFilter = THREE.LinearFilter;
  texture.needsUpdate = true;
  return texture;
}

// An HDR panorama seen from the aisle lacks the area sources above the
// working surfaces. Project the reflection lobe onto the actual ceiling.
// The integrated GGX marginals approximate each rectangular emitter.
const reflection = `
  varying vec3 metalPoint;
  uniform vec3 lampColor;
  uniform vec2 lampCenters[6];
  vec2 edgeFraction(vec2 distance, vec2 width2) {
    return .5 * distance * inversesqrt(distance*distance + width2);
  }
  vec3 panelReflection(vec3 n,float rough) {
    vec3 v = normalize(cameraPosition-metalPoint);
    vec3 ray = reflect(-v,n);
    if (ray.z<.08 || metalPoint.z>=2.888) return vec3(0.);
    float d = (2.888-metalPoint.z) / ray.z;
    vec2 hit = metalPoint.xy + d*ray.xy;
    vec2 width2 = 1.+ray.xy*ray.xy/(ray.z*ray.z);
    float radius = d * (2.*rough*rough);
    width2 *= max(.0004,radius*radius);
    vec2 halfPanel = vec2(.5715,.141);
    float fraction=0.;
    for (int i=0;i<6;i++) {
      vec2 p = lampCenters[i] - hit;
      vec2 share = edgeFraction(p+halfPanel,width2) - edgeFraction(p-halfPanel,width2);
      fraction += share.x*share.y;
    }
    return fraction * smoothstep(.08,.35,ray.z) * lampColor;
  }
`;

export function ceilingPanels(doc) {
  const lamps=doc.solids.filter(g=>g.name.startsWith('luminaire'));
  if (lamps.length!==6) return null;
  const clean=doc.task.startsWith('fab.');
  const amber=['fab.coat_bake','fab.write_develop','fab.develop'].includes(doc.task);
  const color=amber ? new THREE.Vector3(1,.61,.07) : new THREE.Vector3(.964,.955,1);
  color.multiplyScalar((clean?64:37)/(Math.PI * 1.143 * .282));
  return {color, xy:lamps.map(lamp=>new THREE.Vector2(...lamp.position))};
}

export function reflectPanels(material,panels,glass=false) {
  const finish = material.onBeforeCompile;
  const key = material.customProgramCacheKey();
  material.customProgramCacheKey = () => key + (glass ? 'dielectricPanels' : 'metalPanels');
  material.onBeforeCompile = (shader,renderer) => {
    finish.call(material,shader,renderer);
    shader.uniforms.lampColor = {value:panels.color};
    shader.uniforms.lampCenters = {value:panels.xy};
    shader.vertexShader='varying vec3 metalPoint;\n'+shader.vertexShader.replace(
      '#include <begin_vertex>', `
        #include <begin_vertex>
        vec4 part=vec4(position,1.);
        #ifdef USE_INSTANCING
          part=instanceMatrix*part;
        #endif
        metalPoint=(modelMatrix*part).xyz;
      `
    );
    const reflectance = glass ? 'vec3(fresnel / loss)' : 'metalnessFactor * diffuseColor.rgb';
    shader.fragmentShader=reflection + shader.fragmentShader.replace('#include <opaque_fragment>',`
      vec3 panelNormal=inverseTransformDirection(normal,viewMatrix);
      vec3 ceilingRadiance=panelReflection(panelNormal,max(.095,roughnessFactor));
      outgoingLight += .87 * ceilingRadiance * ${reflectance};
      #include <opaque_fragment>
    `);
  };
}

export function lightSurface(material, atlas, floor) {
  const volume = atlas.isData3DTexture;
  const bounds = new THREE.Vector4(...floor.position.slice(0,2), ...floor.size.slice(0,2));
  const finish = material.onBeforeCompile;
  const cacheKey = material.customProgramCacheKey();
  material.customProgramCacheKey = () => cacheKey + (volume ? 'volume' : 'enclosure');
  material.onBeforeCompile = (shader,renderer) => {
    finish.call(material,shader,renderer);
    shader.uniforms.roomAtlas = {value:atlas};
    shader.uniforms.roomSize = {value:bounds};
    shader.vertexShader = 'varying vec3 roomPoint;\n' + shader.vertexShader.replace(
      '#include <begin_vertex>', '#include <begin_vertex>\nroomPoint=(modelMatrix*vec4(position,1.)).xyz;'
    );
    const diffuse = volume ? mobileDiffuse : roomDiffuse;
    shader.fragmentShader = diffuse + shader.fragmentShader.replace('#include <opaque_fragment>', `
      vec3 roomNormal = inverseTransformDirection(normal,viewMatrix);
      vec4 diffuseMap = enclosureLight(roomNormal);
      vec3 base = diffuseColor.rgb * (1.-metalnessFactor);
      // Dynamic bodies cast a second, live shadow. Their mesh was hidden
      // during the bake, so the shading follows a moved cart or chair.
      float incidence = dot(roomNormal,normalize(vec3(-.20,-.18,1.)));
      float direct = length(reflectedLight.directDiffuse)/max(.00001,length(base));
      float shadow = clamp(incidence-direct/.27,0.,1.);
      float visibility = 1. - (roomPoint.z<.005 ? .15 : .32)*shadow;
      vec3 lit = base * diffuseMap.rgb * visibility;
      outgoingLight += diffuseMap.a * (lit - totalDiffuse);
      #include <opaque_fragment>
    `);
  };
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
uniform highp sampler3D response;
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
  float radius = length((2.*screen-1.)*vec2(.79,.55));
  float gain = mix(.82,1.,smoothstep(0.,.67,1.-radius));
  linear *= gain * (1.-.87*obscurance());
  // The cube contains sRGB values from Blender's AgX Medium High
  // Contrast transform at the same exposure as the room photographs.
  vec3 curve = log2(1.+200.*max(linear,vec3(0.)))/14.;
  gl_FragColor = texture(response, (.5+63.*clamp(curve,0.,1.))/64.);
}`;

export function contactShading(renderer, buffer) {
  if (!renderer.capabilities.isWebGL2 || !renderer.extensions.has('EXT_color_buffer_float')) {
    return {render: (scene, camera) => renderer.render(scene,camera), dispose() {}};
  }
  if (buffer.byteLength!==4*64**3) throw Error('Incomplete colour profile.');
  const response = new THREE.Data3DTexture(new Uint8Array(buffer),64,64,64);
  response.magFilter = response.minFilter = THREE.LinearFilter;
  response.needsUpdate = true;
  const target = new THREE.WebGLRenderTarget(1,1,{
    samples: Math.min(4, renderer.capabilities.maxSamples),
    type: THREE.HalfFloatType,
    depthTexture: new THREE.DepthTexture(1,1,THREE.UnsignedIntType),
  });
  const uniforms = {
    colorMap: {value:target.texture},
    depthMap: {value:target.depthTexture},
    response: {value:response},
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
      response.dispose();
      target.dispose();
      quad.geometry.dispose();
      material.dispose();
    }
  };
}
