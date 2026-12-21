import * as THREE from 'three';
import {cupHeights} from './liquid.js';

// Outer radii of the six Griffin beakers in wet/vessels.py. In a
// close-up keep the glass reflections separate from the image seen
// through the walls. Printing and opaque objects stay in the depth map.
const radii = [.017,.025,.034,.034,.0525,.075];

export function vessel(object, index) {
  // Mesh coordinates are centred and rotated onto MuJoCo's inertia axes.
  // Measure height in the beaker frame to follow the spout and rolled lip.
  const shape = object.geometry;
  if (!shape.hasAttribute('rimDepth')) {
    object.updateMatrix();
    const position = shape.getAttribute('position');
    const p = new THREE.Vector3();
    const rim = new Float32Array(position.count);
    for (let i=0; i<position.count; i++) {
      p.fromBufferAttribute(position,i).applyMatrix4(object.matrix);
      rim[i] = cupHeights[index] - p.z;
    }
    shape.setAttribute('rimDepth', new THREE.BufferAttribute(rim,1));
  }
  return {object,index};
}

// A thin falling stream acts as a cylindrical lens. At the centre the
// transmitted ray sees the current scene. Near the sides it can leave
// the screen entirely, so sample the captured light inside the hood.
export function streamMaterial(water) {
  const material = water.clone();
  material.side = THREE.FrontSide;
  // Focus on the stream and let the beaker refract up to its surface.
  // The background alone would give a transparent jet the wall's blur.
  material.depthWrite = true;
  material.polygonOffset = false;
  material.opacity = .06;
  material.customProgramCacheKey = () => water.customProgramCacheKey()+'stream';
  material.onBeforeCompile = (shader,renderer) => {
    water.onBeforeCompile(shader,renderer);
    if (!shader.uniforms.specularAtlas) return;
    shader.fragmentShader = shader.fragmentShader.replace('#include <opaque_fragment>', `
      vec3 incident = normalize(metalPoint-cameraPosition);
      vec3 inside = refract(incident,panelNormal,1./1.333);
      if (abs(panelNormal.z)<.4 && length(inside.xy)>.01) {
        vec2 chord = normalize(inside.xy);
        vec3 rear = vec3(panelNormal.xy-2.*dot(chord,panelNormal.xy)*chord,panelNormal.z);
        vec3 ray = refract(inside,-rear,1.333);
        if (dot(ray,ray)>.1) {
          vec3 transmitted = localRadiance(ray,.06,vec3(0.));
          float bend = smoothstep(.02,.23,length(ray-incident));
          float portion = .84*localWeight*bend*(1.-diffuseColor.a);
          outgoingLight = mix(outgoingLight,transmitted,portion/(diffuseColor.a+portion));
          diffuseColor.a += portion;
        }
      }
      #include <opaque_fragment>
    `);
  };
  return material;
}

export function glassLayer() {
  const count = radii.length;
  const bases = Array.from({length:count},()=>new THREE.Vector4());
  const axes = Array.from({length:count},()=>new THREE.Vector4());
  const meridians = Array.from({length:count},()=>new THREE.Vector4());
  const bore = new Float32Array(count);
  const up = new THREE.Vector3();
  const uniforms = {
    glassImage:{value:null}, cupCount:{value:0},
    bases:{value:bases}, axes:{value:axes}, bore:{value:bore},
    meridians:{value:meridians}, vertical:{value:up},
  };
  const stage = new THREE.Scene();
  const frustum = new THREE.Frustum();
  const vp = new THREE.Matrix4();
  const origin = new THREE.Vector3();
  const axis = new THREE.Vector3();
  const active = [];
  let target, coating, source;

  function prepare(original, depth) {
    if (source === original) return;
    coating?.dispose();
    source = original;
    coating = original.clone();
    coating.customProgramCacheKey = () => original.customProgramCacheKey()+'beaker';
    coating.onBeforeCompile = (shader,renderer) => {
      original.onBeforeCompile(shader,renderer);
      shader.uniforms.sceneDepth = {value:depth};
      shader.vertexShader = 'attribute float rimDepth; varying float lip;\n'+shader.vertexShader
        .replace('#include <begin_vertex>','#include <begin_vertex>\nlip = rimDepth;');
      shader.fragmentShader = 'uniform sampler2D sceneDepth; varying float lip;\n'+shader.fragmentShader
        .replace('#include <clipping_planes_fragment>',`
          #include <clipping_planes_fragment>
          float opaque = texelFetch(sceneDepth,ivec2(gl_FragCoord.xy),0).x;
          // Bias the contact face behind the shelf across the resolved samples.
          float bias = .65*fwidth(gl_FragCoord.z)+.00000024;
          if (gl_FragCoord.z>opaque-bias) discard;
        `)
        .replace('#include <opaque_fragment>',`
          // Internal reflections in the rolled edge cut the transmitted
          // light without dimming highlights at the first interface.
          float rim = 1.-smoothstep(.00018,.00096,lip);
          diffuseColor.a = mix(loss,.95,rim);
          outgoingLight *= loss/diffuseColor.a;
          #include <opaque_fragment>
        `);
    };
  }

  function draw(renderer, scene, camera, hdr, cups) {
    camera.updateMatrixWorld();
    frustum.setFromProjectionMatrix(vp.multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse));
    up.set(0,0,1).transformDirection(camera.matrixWorldInverse);
    up.z *= -1;
    for (const cup of cups) {
      const {object,index,fluid} = cup;
      object.updateWorldMatrix(true,false);
      if (!frustum.intersectsObject(object)) continue;
      origin.setFromMatrixPosition(object.parent.matrixWorld).applyMatrix4(camera.matrixWorldInverse);
      const radius = radii[index];
      if (origin.length()>2.8 || radius*hdr.height*camera.projectionMatrix.elements[5]<24*origin.length()) continue;
      axis.set(0,0,1).transformDirection(object.parent.matrixWorld).transformDirection(camera.matrixWorldInverse);
      const i = active.length;
      bases[i].set(origin.x,origin.y,-origin.z,radius);
      axes[i].set(axis.x,axis.y,-axis.z,cupHeights[index]);
      axis.set(1,0,0).transformDirection(object.parent.matrixWorld).transformDirection(camera.matrixWorldInverse);
      meridians[i].set(axis.x,axis.y,-axis.z,fluid.object.visible ? fluid.level : -1);
      bore[i] = fluid.g.size[0]+.0001;
      prepare(object.material,hdr.depthTexture);
      const pane = cup.pane ??= new THREE.Mesh(object.geometry,coating);
      pane.matrixAutoUpdate = false;
      pane.matrix.copy(object.matrixWorld);
      pane.matrixWorldNeedsUpdate = true;
      stage.add(pane);
      object.visible = false;
      active.push(object);
    }
    uniforms.cupCount.value = active.length;
    const alpha = renderer.getClearAlpha();
    try {
      renderer.setRenderTarget(hdr);
      renderer.render(scene,camera);
      if (!active.length) return;
      target ??= new THREE.WebGLRenderTarget(1,1,{
        samples:hdr.samples,type:THREE.HalfFloatType,depthBuffer:false
      });
      target.setSize(hdr.width,hdr.height);
      stage.environment = scene.environment;
      renderer.setClearAlpha(0);
      renderer.setRenderTarget(target);
      renderer.render(stage,camera);
      uniforms.glassImage.value = target.texture;
    } finally {
      renderer.setClearAlpha(alpha);
      stage.clear();
      stage.environment = null;
      for (const object of active) object.visible=true;
      active.length=0;
    }
  }
  function dispose() {
    coating?.dispose();
    target?.dispose();
    source = coating = target = null;
    uniforms.glassImage.value=null;
  }
  return {uniforms,draw,dispose};
}

// Trace the two interfaces of each cylindrical wall using Snell's law.
// The background is available only on screen. The rim, spout and base
// retain the reflections of the actual mesh when the ray misses a wall.
export const refraction = `
uniform sampler2D glassImage;
uniform int cupCount;
uniform vec4 bases[6], axes[6], meridians[6];
uniform vec3 vertical;
uniform float bore[6];

vec3 radial(vec3 p,vec3 axis) {
  return p-dot(p,axis)*axis;
}

float wallHit(vec3 p,vec3 ray,vec3 axis,float r,float side) {
  vec3 velocity = radial(ray,axis);
  float v2 = dot(velocity,velocity);
  if (v2<.00001) return -1.;
  float mid = -dot(p,velocity)/v2;
  vec3 closest = radial(p+mid*ray,axis);
  float chord = r*r-dot(closest,closest);
  return chord>0. ? mid+side*sqrt(chord/v2) : -1.;
}

// Gentle striations on the inside of drawn glass. A few microns of
// thickness variation over a millimetre affect the transmitted image.
vec3 innerNormal(vec3 p,vec3 axis,vec3 x) {
  vec3 n = normalize(radial(p,axis));
  vec3 tangent = cross(axis,n);
  float a = atan(dot(n,cross(axis,x)),dot(n,x));
  float h = dot(p,axis);
  float wave = .0035*cos(27.*a + 47.*h) + .002*sin(61.*a - 91.*h);
  return normalize(n + tangent*wave + axis*.001*sin(13.*a + 120.*h));
}

bool transmit(int i, inout vec3 p, inout vec3 ray, float limit) {
  vec3 axis = axes[i].xyz, x = meridians[i].xyz;
  float level = meridians[i].w;
  ray = refract(ray,normalize(radial(p,axis)),1./1.47);
  float travel = wallHit(p,ray,axis,bore[i],-1.);
  if (travel<=0.) return false;
  p += ray*travel;
  bool wet = dot(p,vertical)<level;
  float medium = wet ? 1.333 : 1.;
  ray = refract(ray,innerNormal(p,axis,x),1.47/medium);
  if (ray.z<.12) return false;
  float rear = wallHit(p,ray,axis,bore[i],1.);
  float incline = dot(ray,vertical);
  if (level > -.5 && abs(incline)>.0001) {
    float water = (level-dot(p,vertical))/incline;
    if (water>0. && water<rear && p.z+water*ray.z<limit) {
      p += water*ray;
      float next = wet ? 1. : 1.333;
      ray = refract(ray,wet ? -vertical : vertical,medium/next);
      if (ray.z<.12) return false;
      medium = next;
      rear = wallHit(p,ray,axis,bore[i],1.);
    }
  }
  // The ray can terminate at the chip or holder inside the vessel.
  vec3 back = p + ray*rear;
  float h = dot(back,axis);
  if (rear<0. || back.z>limit || h<.003 || h>axes[i].w-.001) return true;
  ray = refract(ray,-innerNormal(back,axis,x),medium/1.47);
  travel = wallHit(back,ray,axis,bases[i].w,1.);
  if (travel<0.) return false;
  p = back + travel*ray;
  ray = refract(ray,-normalize(radial(p,axis)),1.47);
  return ray.z>.12;
}

vec3 throughGlass(vec3 color, float center) {
  if (cupCount==0) return color;
  vec4 pane = texture2D(glassImage,screen);
  if (pane.a==0.) return color;
  vec3 sight = normalize(vec3((screen-.5)/pixel,focal));
  float z = 1./center, nearest = z;
  vec2 sampleUV = screen;
  for (int i=0;i<6;++i) {
    if (i>=cupCount) break;
    vec3 base = bases[i].xyz, axis = axes[i].xyz;
    float radius = bases[i].w, height = axes[i].w;
    float entry = wallHit(-base,sight,axis,radius,-1.);
    if (entry<=0. || sight.z*entry>=nearest) continue;
    vec3 p = entry*sight-base;
    float h = dot(p,axis);
    if (h<.003 || h>height-.001) continue;
    vec3 ray = sight;
    if (!transmit(i,p,ray,z-base.z)) continue;
    p += base;
    vec3 hit = p + max(0.,z-p.z)*ray/ray.z;
    vec2 uv = .5 + pixel*focal*hit.xy/hit.z;
    // A foreground tool or the near-side graduations must stay sharp.
    if (any(lessThan(uv,vec2(0.))) || any(greaterThan(uv,vec2(1.)))) continue;
    if (invDepth(uv)*entry*sight.z>1.) continue;
    nearest = entry*sight.z;
    sampleUV = uv;
  }
  float aperture = clamp((lens.x-center)*lens.y*focal,1.,4.);
  vec3 background = textureLod(colorMap,sampleUV,log2(aperture)).rgb;
  return pane.rgb + (1.-pane.a)*background;
}`;
