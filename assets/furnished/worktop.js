import * as THREE from 'three';
import {reflectPanels} from './lighting.js';

// One full-resolution Cycles counterbore, repeated around the focus
// point when the thread is large enough to resolve. The far field uses
// the same tap pitch on the texture of the continuous work surface.
export function tappedSurface(parent, top, material, profile, panels) {
  material.roughness=.35;
  material.metalness=.97;
  const pitch=.0254;
  const radius=7;
  const halfX=Math.floor(top.size[0]/pitch);
  const halfY=Math.floor(top.size[1]/pitch);
  const field={value:new THREE.Vector3(0,0,-1)};
  const coating=material.onBeforeCompile;
  const key=material.customProgramCacheKey();
  material.customProgramCacheKey=()=>key+'counterbores';
  material.onBeforeCompile=shader=>{
    coating(shader);
    shader.uniforms.field=field;
    shader.vertexShader='varying vec3 surface;\n'+shader.vertexShader.replace(
      '#include <begin_vertex>', '#include <begin_vertex>\nsurface = position;');
    shader.fragmentShader='uniform vec3 field;\nvarying vec3 surface;\n'+
      shader.fragmentShader.replace('#include <clipping_planes_fragment>',`
        #include <clipping_planes_fragment>
        vec2 hole = floor(surface.xy/.0254 + .5);
        vec2 d = abs(hole-field.xy);
        if (surface.z > -0.00001 && max(d.x,d.y) <= field.z
            && length(surface.xy - hole*.0254) < .003372) discard;
      `).replace('#include <map_fragment>',`
        #include <map_fragment>
        // Use the same steel across the boundary between geometry and
        // texture. Resolve the inner shoulder while a bore spans pixels.
        vec2 cell = surface.xy - hole*.0254;
        float pitchPixel = max(length(dFdx(surface.xy)),length(dFdy(surface.xy)));
        float resolved = 1.-smoothstep(.0015,.007,pitchPixel);
        float steel = 1.;
        if (max(d.x,d.y)>field.z) {
          float rim = smoothstep(.0026-.5*pitchPixel,.00337+.5*pitchPixel,length(cell));
          steel = mix(.15,1.,rim);
        }
        diffuseColor.rgb = mix(diffuseColor.rgb,steel*vec3(.49,.50,.50),resolved);
      `);
  };
  // Approximate the falloff of indirect light inside the blind hole.
  const pos=profile.attributes.position;
  const light=new Float32Array(3*pos.count);
  for (let i=0;i<pos.count;i++) {
    const depth=-pos.getZ(i);
    light.fill(.025+.975*Math.exp(-depth/.0032),3*i,3*i+3);
  }
  profile.setAttribute('color',new THREE.BufferAttribute(light,3));
  const steel=new THREE.MeshStandardMaterial({
    color:new THREE.Color(.52,.54,.56), metalness:.97, roughness:.34, vertexColors:true
  });
  if (panels) reflectPanels(steel,panels);
  const holes=new THREE.InstancedMesh(profile,steel,(2*radius+1)**2);
  holes.visible=false;
  holes.receiveShadow=true;
  holes.userData.body=top.body;
  parent.add(holes);
  const transform=new THREE.Matrix4();
  const focus=new THREE.Vector3();

  function update(center, width) {
    parent.worldToLocal(focus.copy(center));
    const x=Math.round(focus.x/pitch), y=Math.round(focus.y/pitch);
    const active=width<.53 && Math.abs(focus.z)<.28 &&
      Math.abs(x)<=halfX+radius && Math.abs(y)<=halfY+radius;
    holes.visible=active;
    if (!active) {
      field.value.z=-1;
      return;
    }
    if (field.value.z>0 && x===field.value.x && y===field.value.y) return;
    field.value.set(x,y,radius);
    let count=0;
    for (let ix=Math.max(-halfX,x-radius); ix<=Math.min(x+radius,halfX); ix++) {
      for (let iy=Math.max(-halfY,y-radius); iy<=Math.min(y+radius,halfY); iy++) {
        holes.setMatrixAt(count++,transform.makeTranslation(ix*pitch,iy*pitch,0));
      }
    }
    holes.count=count;
    holes.instanceMatrix.needsUpdate=true;
    holes.computeBoundingSphere();
  }
  return {
    update,
    cut(hit) {
      if (hit.object.material !== material || !holes.visible) return false;
      // Raycasts see the original solid face. Follow the fragment cutout
      // so the measurement tool also sees the threaded inner shoulder.
      const p = parent.worldToLocal(hit.point.clone());
      const x = Math.round(p.x/pitch), y = Math.round(p.y/pitch);
      return p.z > -.00001 && Math.abs(x-field.value.x) <= radius &&
        Math.abs(y-field.value.y) <= radius && Math.hypot(p.x-x*pitch,p.y-y*pitch) < .003372;
    },
    dispose() {
      holes.dispose();
      steel.dispose();
      profile.dispose();
    }
  };
}
