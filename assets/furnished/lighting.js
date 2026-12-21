import * as THREE from 'three';
import { RGBELoader } from '../../vendor/three/RGBELoader.js';
import {glassLayer,refraction} from './glass.js';
import {benchReflection} from './benchReflection.js';

// The live shadow camera spans twice the focus radius and has depth
// 3.2 times that radius. Project the panel's angular size onto the
// receiver using the distance to the bodies above it. Subtract the
// slope of the receiver so a tilted surface cannot shadow itself.
const softShadow = `
  float lampVisibility = 1.;
  #include <shadowmap_pars_fragment>
  #ifdef USE_SHADOWMAP
  float clearance(sampler2D map, vec3 receiver, vec2 slope, vec2 size, vec2 offset) {
    vec2 uv = (floor((receiver.xy+offset)*size)+.5)/size;
    float z = receiver.z + dot(slope,uv-receiver.xy);
    return z - unpackRGBAToDepth(texture2D(map,uv));
  }
  float lampShadow(sampler2D map,vec2 size,float bias,float radius,vec4 coord) {
    vec3 p = coord.xyz/coord.w;
    vec3 normal = cross(dFdx(p),dFdy(p));
    vec2 slope = -normal.xy*sign(normal.z) / max(abs(normal.z),1.e-12);
    slope = clamp(slope,vec2(-1.8),vec2(1.8));
    if (any(lessThan(p,vec3(0.))) || any(greaterThan(p,vec3(1.)))) return 1.;
    p.z += bias;
    // Rotate a golden-angle disk for each pixel to break up bands.
    float turn = 6.28318 * fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711,.005837))));
    vec2 axis = vec2(cos(turn),sin(turn));
    mat2 rotate = mat2(-.73737,.67549,-.67549,-.73737);
    float sum = 0., count = 0.;
    for (int i=0;i<10;++i) {
      float r = .00039 * float(i*i);
      float h = clearance(map,p,slope,size,axis*r);
      if (h > 0. && .48*h+.0015>r) {
        sum += h;
        count += 1.;
      }
      axis = rotate * axis;
    }
    if (count==0.) return 1.;
    float spread = clamp(.42*sum/count,.0012,.043);
    float covered = 0.;
    for (int i=0;i<16;++i) {
      float r = spread * sqrt((float(i)+.5)/16.);
      float h = clearance(map,p,slope,size,axis*r);
      covered += step(0.,h);
      axis = rotate * axis;
    }
    lampVisibility = 1. - covered/16.;
    return lampVisibility;
  }
  #define getShadow lampShadow
  #endif
`;

export function panelShadows(material) {
  const finish = material.onBeforeCompile;
  const key = material.customProgramCacheKey();
  material.customProgramCacheKey = () => key+'penumbra';
  material.onBeforeCompile = (shader,renderer) => {
    finish.call(material,shader,renderer);
    shader.fragmentShader = shader.fragmentShader.replace('#include <shadowmap_pars_fragment>',softShadow);
  };
}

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
    } else if (abs(abs(p.y)-roomSize.w)<.058 && n.y*sign(p.y)<-.95) {
      tile = vec2(p.y>0. ? 0. : 1.,1.);
      local = vec2(sign(p.y)*p.x,p.z-1.5);
      weight = .88;
    } else if (abs(abs(p.x)-roomSize.z)<.058 && n.x*sign(p.x)<-.95) {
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
  #ifdef LOCAL_BAY
    uniform highp sampler3D bayAtlas;
    uniform vec3 bayLow, bayHigh;
    uniform vec4 apertures;
  #endif
  vec3 faceLight(highp sampler3D field, vec3 uvw, float direction) {
    uvw.z = (uvw.z + direction) / 6.;
    vec3 level = texture(field,uvw).rgb;
    return 8.*level*level;
  }
  vec3 incidentLight(highp sampler3D field, vec3 coord, vec3 n) {
    vec3 dims = vec3(textureSize(field,0));
    dims.z /= 6.;
    vec3 uvw = (.5+clamp(coord,0.,1.)*(dims-1.))/dims;
    vec3 weights = n*n;
    return weights.x * faceLight(field,uvw,n.x < 0. ? 3. : 0.)
         + weights.y * faceLight(field,uvw,n.y < 0. ? 4. : 1.)
         + weights.z * faceLight(field,uvw,n.z < 0. ? 5. : 2.);
  }
  vec4 enclosureLight(vec3 n) {
    vec3 pos = roomPoint + .052*n;
    vec3 coord = vec3((pos.xy - roomSize.xy) / (2.*roomSize.zw-.06) + .5,
                      (pos.z-.035) / 2.845);
    vec4 light = vec4(incidentLight(roomAtlas,coord,n),.78);
    #ifdef LOCAL_BAY
      // Sample on the illuminated side of each surface. Finer probes
      // inside the enclosure keep room light from bleeding through it.
      pos = roomPoint + .012*n;
      vec3 border = min(pos-bayLow,bayHigh-pos);
      float inside = min(min(border.x,border.y),border.z);
      if (inside>-.012) {
        vec3 size = bayHigh-bayLow;
        coord = (pos-bayLow)/size;
        vec3 transmission = vec3(1.);
        if (size.z > size.y) {
          // Cycles probes inside both glazed cabinets, relative to
          // unobstructed shelves, with doors shut and swung out by 90°.
          vec2 leaves = coord.z < .507 ? apertures.xy : apertures.zw;
          float opening = mix(leaves.x,leaves.y,smoothstep(.07,.93,coord.x));
          transmission = mix(vec3(.30,.29,.26),vec3(.68,.68,.67),opening);
          coord = coord.xzy;
        }
        vec4 local = vec4(transmission * incidentLight(bayAtlas,coord,n),.986);
        light = mix(light,local,smoothstep(-.012,.007,inside));
      }
    #endif
    return light;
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
  float localWeight = 0.;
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

// A narrow metal tip reflects the underside of a microscope, for example,
// while the aisle sees the ceiling. The local captures include both the
// fixed surroundings and the area lights, with GGX filtering by roughness.
const maxProbes = 16;
const workLight = `
  uniform highp sampler3D specularAtlas;
  uniform vec4 probeBounds[${maxProbes}];
  uniform vec2 probeDims;

  vec3 localRadiance(vec3 ray, float roughness, vec3 aisle) {
    vec2 uv = .5 + vec2(atan(ray.x,ray.y)*.15915494, asin(clamp(ray.z,-1.,1.))*.31830989);
    float level = clamp(1. + .25*log2(max(.0625,roughness)),0.,1.)*(probeDims.y-1.);
    float total = 0.;
    vec3 result = vec3(0.);
    for (int i=0; i<${maxProbes}; ++i) {
      if (float(i)>=probeDims.x) break;
      vec4 probe = probeBounds[i];
      vec3 d = (metalPoint-probe.xyz)/probe.w;
      float dist = dot(d,d);
      if (dist>=1.) continue;
      float weight = (1.-dist)*(1.-dist)/(.2+dist);
      // Give measurements inside the writer, transfer and wet enclosures
      // precedence over samples from outside the opening.
      if (i>=6) weight *= 1./probe.w;
      float z = (float(i) + (.5+level)/probeDims.y)/probeDims.x;
      vec3 field = 3.*texture(specularAtlas,vec3(uv,z)).rgb;
      field *= field;
      result += weight*field*field;
      total += weight;
    }
    localWeight = smoothstep(0.,.9,total);
    return mix(aisle,result/max(.00001,total),localWeight);
  }
`;

function workProbes(buffer) {
  const [count, width, height, levels] = new Int32Array(buffer,0,4);
  const start = 16*(1+count);
  if (count<1 || count>maxProbes || levels<2 || start+4*width*height*levels*count!==buffer.byteLength) {
    throw Error('Incomplete workstation reflections.');
  }
  const bounds = new Float32Array(4*maxProbes);
  bounds.set(new Float32Array(buffer,16,4*count));
  const atlas = new THREE.Data3DTexture(new Uint8Array(buffer,start),width,height,levels*count);
  atlas.magFilter = atlas.minFilter = THREE.LinearFilter;
  atlas.wrapS = THREE.RepeatWrapping;
  atlas.needsUpdate = true;
  return {bounds, atlas, dims:new THREE.Vector2(count,levels)};
}

export function ceilingPanels(doc, webgl2) {
  const lamps=doc.solids.filter(g=>g.name.startsWith('luminaire'));
  if (lamps.length!==6) return null;
  const clean=doc.task.startsWith('fab.');
  const amber=['fab.coat_bake','fab.write_develop','fab.develop'].includes(doc.task);
  const color=amber ? new THREE.Vector3(1,.61,.07) : new THREE.Vector3(.964,.955,1);
  color.multiplyScalar((clean?64:37)/(Math.PI * 1.143 * .282));
  const probes = webgl2 && doc.reflections ? workProbes(doc.reflections) : null;
  return {color, probes, xy:lamps.map(lamp=>new THREE.Vector2(...lamp.position))};
}

export function reflectPanels(material,panels,glass=false) {
  const finish = material.onBeforeCompile;
  const key = material.customProgramCacheKey();
  const probes = panels.probes;
  material.customProgramCacheKey = () => key + (glass ? 'dielectricPanels' : 'metalPanels') +
    (probes ? 'local' : '');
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
    const reflectance = glass ? 'vec3(fresnel / loss)' : 'mix(vec3(.037),diffuseColor.rgb,metalnessFactor)';
    if (probes) {
      shader.uniforms.specularAtlas = {value:probes.atlas};
      shader.uniforms.probeBounds = {value:probes.bounds};
      shader.uniforms.probeDims = {value:probes.dims};
      const lighting = THREE.ShaderChunk.envmap_physical_pars_fragment.replace(
        'return envMapColor.rgb * envMapIntensity;',
        'return localRadiance(reflectVec,roughness,envMapColor.rgb*envMapIntensity);');
      shader.fragmentShader = shader.fragmentShader.replace(
        '#include <envmap_physical_pars_fragment>', workLight + lighting);
    }
    shader.fragmentShader=reflection + shader.fragmentShader.replace('#include <opaque_fragment>',`
      vec3 panelNormal=inverseTransformDirection(normal,viewMatrix);
      vec3 ceilingRadiance=panelReflection(panelNormal,max(.095,roughnessFactor));
      outgoingLight += (1.-localWeight) * .87 * ceilingRadiance * ${reflectance};
      outgoingLight -= localWeight * ${glass ? '(.16/loss)' : '1.'} * reflectedLight.directSpecular;
      #include <opaque_fragment>
      #ifdef OPAQUE
        // The HDR target reserves alpha above one for machined metal.
        float silver = min(min(diffuseColor.r,diffuseColor.g),diffuseColor.b);
        gl_FragColor.a += metalnessFactor * silver * (1.-smoothstep(.4,.6,roughnessFactor));
      #endif
    `);
  };
}

export function lightSurface(material, atlas, floor, bay) {
  const volume = atlas.isData3DTexture;
  if (volume && bay) material.defines.LOCAL_BAY = '';
  const bounds = new THREE.Vector4(...floor.position.slice(0,2), ...floor.size.slice(0,2));
  const finish = material.onBeforeCompile;
  const cacheKey = material.customProgramCacheKey();
  material.customProgramCacheKey = () => cacheKey + (volume ? 'volume' : 'enclosure');
  material.onBeforeCompile = (shader,renderer) => {
    finish.call(material,shader,renderer);
    shader.uniforms.roomAtlas = {value:atlas};
    shader.uniforms.roomSize = {value:bounds};
    if (volume && bay) {
      shader.uniforms.bayAtlas = {value:bay.atlas};
      shader.uniforms.bayLow = {value:new THREE.Vector3(...bay.low)};
      shader.uniforms.bayHigh = {value:new THREE.Vector3(...bay.high)};
      shader.uniforms.apertures = {value:bay.apertures};
    }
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
      float incidence = max(0.,dot(roomNormal,normalize(vec3(-.20,-.18,1.))));
      float shadow = incidence * (1.-lampVisibility);
      float visibility = 1. - (roomPoint.z<.005 ? .19 : .39)*shadow;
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
uniform vec2 lens;

float invDepth(vec2 uv) {
  float depth = texture2D(depthMap, uv).r;
  return mix(range.x, range.y, depth);
}
${refraction}

float slope(vec2 delta, float center) {
  float a = center - invDepth(screen - delta);
  float b = invDepth(screen + delta) - center;
  return abs(a) < abs(b) ? a : b;
}

float obscurance(float center,vec2 grad) {
  float norm = inversesqrt(1. + dot(grad,grad) * focal*focal / (center*center));
  float sum = 0.;
  float jitter = fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711,.005837))));
  for (int i=0; i<8; i++) {
    float angle = (float(i)+jitter) * 0.78539816;
    vec2 dir = vec2(cos(angle),sin(angle));
    float rad = 1.1 + .8*jitter;
    float peak = 0.;
    for (int j=0; j<5; j++) {
      vec2 offset = floor(dir*rad+.5);
      vec2 hit = screen + pixel*offset;
      if (any(lessThan(hit,vec2(0.))) || any(greaterThan(hit,vec2(1.)))) break;
      float nearDepth = invDepth(hit);
      float height = nearDepth - center;
      float distance2 = dot(offset,offset)/(focal*focal) + pow(abs(height)/center,2.);
      float weight = max(0.,1.-distance2/(.38*nearDepth*.38*nearDepth));
      weight *= 1.-smoothstep(10.,74.,sqrt(distance2)*focal);
      float rise = (height-dot(offset,grad))*norm/center;
      peak = max(peak, rise * inversesqrt(distance2) * weight);
      rad *= 2.4;
    }
    sum += min(1.,peak*peak);
  }
  return sum*.125;
}

// Fixed probes cannot reflect a driver being withdrawn, or a loose
// fork lying on the table. Follow a short reflected ray in screen
// space. Use the probe for missing surfaces and as the lobe widens.
vec3 contactReflection(vec3 source,float reflectance,float center,vec2 grad) {
  vec2 point = (screen-.5)/pixel;
  vec3 normal = normalize(vec3(grad*focal,center-dot(point,grad)));
  vec3 view = vec3(point/focal,1.);
  vec3 ray = reflect(normalize(view),normal);
  vec2 stepXY = focal*ray.xy-point*ray.z;
  float rate = length(stepXY);
  if (rate < .12*focal) return source;
  vec2 along = pixel*stepXY/rate;
  float away = -center*ray.z/rate;
  float t = 1.4, lower = 0.;
  for (int i=0;i<14;++i) {
    vec2 uv = screen + t*along;
    if (any(lessThan(uv,vec2(0.))) || any(greaterThan(uv,vec2(1.)))) break;
    if (invDepth(uv) > center + t*away) {
      for (int j=0;j<4;++j) {
        float mid = .5*(lower+t);
        if (invDepth(screen+mid*along)>center+mid*away) t=mid;
        else lower=mid;
      }
      uv = screen+t*along;
      float gap = focal*(invDepth(uv)-(center+t*away))/center;
      float distance = t*focal/rate;
      float weight = (1.-smoothstep(1.,12.,gap)) * exp(-.043*distance);
      float blur = log2(1.+.36*distance);
      vec3 nearby = textureLod(colorMap,uv,blur).rgb;
      return mix(source,nearby*reflectance,.72*weight);
    }
    lower=t;
    t=1.22*t+1.;
  }
  return source;
}

void main() {
  vec4 surface = texture2D(colorMap,screen);
  float center = invDepth(screen);
  vec2 grad = vec2(slope(vec2(pixel.x, 0.), center), slope(vec2(0., pixel.y), center));
  vec3 linear = surface.rgb;
  if (surface.a>1.2) linear=contactReflection(linear,surface.a-1.,center,grad);
  // Depth of field behind the focal plane in macro views. Keep the
  // in-focus plane and closer contacts sharp for inspection.
  float coc = clamp((lens.x-center)*lens.y*focal,0.,7.);
  if (coc>1.) {
    // Prevent the bright edge of an in-focus part from spreading into
    // the background mip levels.
    vec2 r = pixel*coc;
    float near = max(invDepth(screen+r),invDepth(screen-r));
    near = max(near,max(invDepth(screen+vec2(r.x,-r.y)),invDepth(screen+vec2(-r.x,r.y))));
    coc = min(coc,max(1.,(lens.x-near)*lens.y*focal));
  }
  if (coc>1.) {
    vec3 distant = textureLod(colorMap, screen, log2(coc)).rgb;
    linear = mix(linear,distant,smoothstep(1.,3.,coc));
  }
  linear = throughGlass(linear,center);
  float radius = length((2.*screen-1.)*vec2(.79,.55));
  float gain = mix(.82,1.,smoothstep(0.,.67,1.-radius));
  linear *= gain * max(.13,1.-1.3*obscurance(center,grad)/(1.+.025*coc*coc));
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
    generateMipmaps: true,
    minFilter: THREE.LinearMipmapLinearFilter,
    depthTexture: new THREE.DepthTexture(1,1,THREE.UnsignedIntType),
  });
  const glass=glassLayer();
  const bench=benchReflection();
  const uniforms = {
    ...glass.uniforms,
    colorMap: {value:target.texture},
    depthMap: {value:target.depthTexture},
    response: {value:response},
    pixel: {value:new THREE.Vector2()},
    range: {value:new THREE.Vector2()},
    focal: {value:0},
    lens: {value:new THREE.Vector2()},
  };
  const material = new THREE.ShaderMaterial({
    uniforms, vertexShader:vertex, fragmentShader:fragment,
    depthWrite:false, depthTest:false
  });
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(2,2),material);
  const eye = new THREE.Camera();
  const size = new THREE.Vector2();

  return {
    bind:bench.bind,
    render(scene, camera, focus, focalLength, model) {
      renderer.getDrawingBufferSize(size);
      target.setSize(size.x,size.y);
      uniforms.pixel.value.set(1/size.x,1/size.y);
      uniforms.range.value.set(1/camera.near,1/camera.far);
      uniforms.focal.value = size.y * camera.projectionMatrix.elements[5] / 2;
      // Match the aperture of the Blender close-ups. Zero focal length
      // selects a pinhole for measurements across the depth of the room.
      const aperture = Math.min(focalLength/9000,focus/80);
      uniforms.lens.value.set(.995/focus,.46*aperture);
      const reflected = bench.draw(renderer,scene,camera,target,model.face,focus);
      const update = renderer.shadowMap.autoUpdate;
      try {
        // Both views use the same shadow camera and object poses.
        if (reflected) renderer.shadowMap.autoUpdate = false;
        glass.draw(renderer,scene,camera,target,focalLength ? model.cups : []);
      } finally {
        renderer.shadowMap.autoUpdate = update;
      }
      renderer.setRenderTarget(null);
      renderer.render(quad,eye);
    },
    dispose() {
      glass.dispose();
      bench.dispose();
      response.dispose();
      target.dispose();
      quad.geometry.dispose();
      material.dispose();
    }
  };
}
