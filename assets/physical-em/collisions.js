import * as THREE from 'three';

function geometry(g,meshes) {
  const [a,b,c]=g.size;
  switch (g.shape) {
    case 'box': return new THREE.BoxGeometry(2*a,2*b,2*c);
    case 'sphere': return new THREE.SphereGeometry(a,32,16);
    case 'ellipsoid': return new THREE.SphereGeometry(1,32,16).scale(a,b,c);
    case 'cylinder': return new THREE.CylinderGeometry(a,a,2*b,64).rotateX(Math.PI/2);
    case 'capsule': return new THREE.CapsuleGeometry(a,2*b,8,32).rotateX(Math.PI/2);
    case 'mesh': {
      const {verts,faces}=meshes[g.mesh];
      const shape=new THREE.BufferGeometry();
      shape.setAttribute('position',new THREE.BufferAttribute(verts,3));
      shape.setIndex(new THREE.BufferAttribute(faces,1));
      shape.computeVertexNormals();
      return shape;
    }
    default: throw new Error('Unsupported collision surface '+g.shape);
  }
}

function color(body) {
  if (/^prep\/(grid|stub|spacer|clip|set)(\/|$)/.test(body)) return 0xd68130;
  if (/^(driver\/|prep\/(tweezers|pin|gauge|jaw_))/.test(body)) return 0x358ec5;
  if (/(holder|carrier|door|clamp|cross|disk|stage|sleeve|ejector|latch|plug|tip)/.test(body)) return 0x2b9680;
  return 0x94a1ae;
}

// Attach contact surfaces in the body's local frame. They then follow every
// pose in the same hierarchy as the rendered parts, including the tool tips.
export function layer(inspector,doc) {
  const materials=new Map();
  const artwork=[];
  const meshes=[];
  inspector.updateBodies((bodies,root)=>{
    const which=new Set(doc.collisions.map(g=>g.body));
    for (const [i,body] of bodies.entries()) {
      if (which.has(i) || /^(prep|sem|tem|st|dt|bench|scene\/sem)\//.test(body.name)) {
        artwork.push(...body.children.filter(child=>child.visible));
      }
    }
    for (const object of root.children) {
      if (object.userData.lead?.parts.some(g=>which.has(g.body))) artwork.push(object);
    }
    for (const g of doc.collisions) {
      const body=bodies[g.body], shade=color(body.name);
      if (!materials.has(shade)) {
        materials.set(shade,new THREE.MeshStandardMaterial({color:shade,roughness:.59,flatShading:true}));
      }
      const mesh=new THREE.Mesh(geometry(g,doc.meshes),materials.get(shade));
      mesh.position.fromArray(g.position);
      const [w,x,y,z]=g.quaternion;
      mesh.quaternion.set(x,y,z,w);
      mesh.userData={body:g.body,collision:g};
      mesh.receiveShadow=mesh.castShadow=true;
      mesh.visible=false;
      meshes.push(mesh);
      body.add(mesh);
    }
  });
  return {
    toggle(on) {
      inspector.measure.clear();
      inspector.updateBodies(()=>{
        for (const object of artwork) object.visible=!on;
        for (const mesh of meshes) mesh.visible=on;
      });
    },
    picked(event) {
      const g=inspector.hitAt(event)?.object.userData.collision;
      if (!g) return '';
      const [mu,spin,roll]=g.friction;
      const labels=[doc.bodies[g.body],g.name,g.shape==='mesh'?'Convex hull':g.shape].filter(Boolean);
      const values=['Sliding µ '+mu,'Priority '+g.priority,'Contact dimensions '+g.condim];
      if (g.condim>=4) values.push('Spin '+(1000*spin).toPrecision(3)+' mm');
      if (g.condim===6) values.push('Rolling '+(1000*roll).toPrecision(3)+' mm');
      return labels.join(' · ')+'\n'+values.join(' · ');
    },
    dispose() {
      this.toggle(false);
      for (const mesh of meshes) {
        mesh.removeFromParent();
        mesh.geometry.dispose();
      }
      for (const material of materials.values()) material.dispose();
    }
  };
}
