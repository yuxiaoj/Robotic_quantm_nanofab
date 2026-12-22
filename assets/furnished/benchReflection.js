import * as THREE from 'three';

export function chuckCenter(g) {
  if (g.name === 'scene/station/surface/aluminum') return [0,-.018,.158];
  if (g.name === 'chuck/z/surface/aluminum') return [0,0,0];
}

// The upper faces of the tapped Newport table and the probe chuck.
// The planes follow the MuJoCo body, including during a recorded move.
export function polishedFace(doc, bodies) {
  const table = doc.solids.find(g => g.name === 'newport_surface');
  if (table) return {
    body:bodies[table.body], center:[0,0,0], halfSize:table.size.slice(0,2), rough:.35,
  };
  const chuck = doc.solids.find(chuckCenter);
  if (chuck) return {
    body:bodies[chuck.body], center:chuckCenter(chuck), halfSize:[.086,.086], rough:.32,
  };
}

// Split the reflected light by the angle subtended by the source at the
// worktop. Filter those contributions separately. Blurring by depth at the
// receiver alone would give a sharp, dark edge to a defocused reflection.
const footprint = `
varying vec2 coordinate;
uniform sampler2D radiance, sceneDepth;
uniform vec4 inverseZ;
uniform float radius;
void main() {
  vec2 tile = floor(coordinate*2.);
  vec2 uv = fract(coordinate*2.);
  float depth = texture2D(sceneDepth,uv).r;
  vec4 ndc = vec4(2.*vec3(uv,depth)-1.,1.);
  float objectInvZ = dot(inverseZ,ndc);
  ndc.z = -1.;
  float faceInvZ = dot(inverseZ,ndc);
  float travel = clamp(1.-objectInvZ/max(faceInvZ,1.e-5),0.,1.);
  float blur = max(1.,radius*travel);
  float band = tile.x + tile.y*2.;
  float mixWeight = max(0.,1.-abs(.5*log2(blur)-band));
  mixWeight *= (1.-smoothstep(.12,.86,travel)) * (1.-step(1.,depth));
  gl_FragColor = mixWeight*vec4(texture2D(radiance,uv).rgb,1.);
}`;

// A reflected camera sees the hidden sides of the post, clamp and probe
// tips. Render this small image only when the work surface is in view.
export function benchReflection() {
  const camera = new THREE.PerspectiveCamera();
  const center = new THREE.Vector3();
  const normal = new THREE.Vector3();
  const ray = new THREE.Vector3();
  const bounds = new THREE.Box3();
  const frustum = new THREE.Frustum();
  const projection = new THREE.Matrix4();
  const plane = new THREE.Plane();
  const clip = new THREE.Vector4();
  const corner = new THREE.Vector4();
  const uniforms = {
    reflector:{value:new THREE.Vector4()},
    benchSize:{value:new THREE.Vector2()}, benchColor:{value:null},
  };
  const input = {
    inverseZ:{value:new THREE.Vector4()}, radius:{value:1},
    radiance:{value:null},sceneDepth:{value:null},
  };
  const filter = new THREE.ShaderMaterial({
    uniforms:input, depthWrite:false,depthTest:false,
    vertexShader:`varying vec2 coordinate;
      void main(){coordinate=uv;gl_Position=vec4(position.xy,0.,1.);}`,
    fragmentShader:footprint,
  });
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(2,2),filter);
  const pass = new THREE.Camera();
  let target, atlas;

  function bind(material) {
    const finish = material.onBeforeCompile;
    const key = material.customProgramCacheKey();
    material.customProgramCacheKey = () => key+'bench';
    material.onBeforeCompile = (shader,renderer) => {
      finish.call(material,shader,renderer);
      Object.assign(shader.uniforms,uniforms);
      shader.fragmentShader = benchShader + shader.fragmentShader.replace(
        '#include <opaque_fragment>', `
          // Apply the reflection to the actual steel before the image is
          // defocused or viewed through another object such as a filter.
          float faceZ = reflector.w-dot(vViewPosition,reflector.xyz);
          if (benchSize.x>0. && dot(normal,reflector.xyz)>.98 && abs(faceZ)<.0001) {
            outgoingLight = reflectedTools(outgoingLight,metalnessFactor*diffuseColor.rgb);
          }
          #include <opaque_fragment>
        `);
    };
  }

  function draw(renderer,scene,eye,hdr,face,focus) {
    uniforms.benchSize.value.set(0,0);
    if (!face || focus>1.65) return;
    const {body,halfSize} = face;
    body.updateWorldMatrix(true,false);
    eye.updateMatrixWorld();
    const [w,h] = halfSize;
    center.fromArray(face.center);
    bounds.setFromCenterAndSize(center, ray.set(2*w,2*h,.001));
    bounds.applyMatrix4(body.matrixWorld);
    frustum.setFromProjectionMatrix(projection.multiplyMatrices(eye.projectionMatrix,eye.matrixWorldInverse));
    if (!frustum.intersectsBox(bounds)) return;
    center.applyMatrix4(body.matrixWorld);
    normal.set(0,0,1).transformDirection(body.matrixWorld);
    const distance = ray.copy(eye.position).sub(center).dot(normal);
    if (distance<=eye.near || bounds.distanceToPoint(eye.position)>focus*1.5) return;

    camera.position.copy(eye.position).addScaledVector(normal,-2*distance);
    camera.up.set(0,1,0).transformDirection(eye.matrixWorld).reflect(normal);
    eye.getWorldDirection(ray).reflect(normal);
    camera.lookAt(ray.add(camera.position));
    camera.updateMatrixWorld();
    camera.projectionMatrix.copy(eye.projectionMatrix);

    // Replace the near plane with the steel face. Geometry below the
    // deck, including the deck itself, cannot appear in its reflection.
    plane.setFromNormalAndCoplanarPoint(normal,center).applyMatrix4(camera.matrixWorldInverse);
    clip.set(plane.normal.x,plane.normal.y,plane.normal.z,plane.constant-.00005);
    corner.set(Math.sign(clip.x),Math.sign(clip.y),1,1).applyMatrix4(eye.projectionMatrixInverse);
    const dot = clip.dot(corner);
    if (dot<=.001) return;
    clip.multiplyScalar(2/dot);
    const p = camera.projectionMatrix.elements;
    p[2]=clip.x;
    p[6]=clip.y;
    p[10]=clip.z+1;
    p[14]=clip.w;
    const inverse = camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert().elements;
    input.inverseZ.value.set(inverse[3],inverse[7],inverse[11],inverse[15]);
    normal.transformDirection(eye.matrixWorldInverse);
    uniforms.reflector.value.set(normal.x,normal.y,normal.z,distance);

    target ??= new THREE.WebGLRenderTarget(1,1,{
      type:THREE.HalfFloatType,
      depthTexture:new THREE.DepthTexture(1,1,THREE.UnsignedIntType),
    });
    atlas ??= new THREE.WebGLRenderTarget(1,1,{
      type:THREE.HalfFloatType,generateMipmaps:true,depthBuffer:false,
      minFilter:THREE.LinearMipmapLinearFilter,
    });
    const ratio = Math.min(.38,512/Math.max(hdr.width,hdr.height));
    const length = side => 64*Math.max(1,Math.round(side*ratio/64));
    target.setSize(length(hdr.width),length(hdr.height));
    atlas.setSize(2*target.width,2*target.height);
    renderer.setRenderTarget(target);
    renderer.render(scene,camera);
    input.radiance.value = target.texture;
    input.sceneDepth.value = target.depthTexture;
    input.radius.value = 1.4*face.rough**2 * p[5]*target.height;
    renderer.setRenderTarget(atlas);
    renderer.render(quad,pass);
    uniforms.benchSize.value.set(hdr.width,hdr.height);
    uniforms.benchColor.value = atlas.texture;
    return true;
  }

  return {bind,draw,dispose() {
    target?.dispose();
    atlas?.dispose();
    quad.geometry.dispose();
    filter.dispose();
  }};
}

const benchShader = `
uniform sampler2D benchColor;
uniform vec4 reflector;
uniform vec2 benchSize;

vec3 reflectedTools(vec3 original, vec3 metal) {
  vec2 screen = gl_FragCoord.xy/benchSize;
  vec2 uv = vec2(1.-screen.x,screen.y);
  vec2 texel = 2./vec2(textureSize(benchColor,0));
  vec4 light = vec4(0.);
  for (int i=0;i<4;i++) {
    float level = 2.*float(i);
    vec2 pad = .5*texel*exp2(level);
    vec2 tile = vec2(i%2,i/2);
    vec2 v = .5*(tile+clamp(uv,pad,1.-pad));
    light += textureLod(benchColor,v,level);
  }
  vec3 value = light.rgb*metal/max(light.a,.00001);
  return mix(original,value,.94*min(1.,light.a));
}
`;
