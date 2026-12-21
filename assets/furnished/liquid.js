// Rebuild the liquid volume from a recorded vessel pose and fill level.
// This is a hydrostatic surface for the viewer. Outflow and impacts come
// from the recorded parcel simulation.
const circle = Array.from({length:72}, (_, i) =>
  [Math.cos(i*Math.PI/36), Math.sin(i*Math.PI/36)]);
export const cupHeights = [.0508, .06985, .09525, .09525, .14478, .21082];
const dot = (a,b) => a[0]*b[0] + a[1]*b[1] + a[2]*b[2];
const diff = (a,b) => [a[0]-b[0],a[1]-b[1],a[2]-b[2]];
const cross = (a,b) => [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]];

export function vertical(w, x, y, z) {
  const scale = 2/(w*w+x*x+y*y+z*z);
  return [scale*(x*z-w*y), scale*(y*z+w*x), 1-scale*(x*x+y*y)];
}

function flowPath(liquid) {
  const first = liquid?.['wet/fluid/drop0'];
  if (!first) return;
  const names = [];
  // Slots 44–47 are beads on a wet sample. Stages.stream uses slots
  // 0–43, at opacity .57, to trace a continuous pour from the outlet.
  for (let i=0; i<44; i++) {
    const name = 'wet/fluid/drop'+i;
    if (!liquid[name]) break;
    names.push(name);
  }
  const guide = first[9]===.57 && names.length===44;
  if (!guide) {
    if (first[9]!==.65 || names.length<4) return;
    // Robot recordings put the oldest airborne parcel first.
    names.reverse();
  }
  const points = names.map(name => liquid[name].slice(0,3));
  if (!guide) {
    // Join a falling train only when successive spacings agree with
    // gravity and one parcel every 10 ms. A skipped tick, spray or
    // abrupt change in direction leaves the individual parcels visible.
    for (let i=2; i<points.length; i++) {
      const before=diff(points[i-1],points[i-2]), after=diff(points[i],points[i-1]);
      const [x,y,z]=diff(after,before);
      if (before[2]>=0 || Math.hypot(x,y,z+.000981)>.0002) return;
    }
  }
  return {names, points, guide, nozzle:first[3]>=.00225};
}

function nozzleSpeed(frame, bodies, points) {
  const pose=frame.pose[bodies.indexOf('wet/water')];
  if (!pose) return;
  // Position of the DI outlet in the nozzle body. Rotate it into the room.
  const local=[0,.06904,.06934444715], axis=pose.slice(4);
  const first=cross(axis,local), second=cross(axis,first);
  const exit=local.map((v,i)=>pose[i]+v+2*(pose[3]*first[i]+second[i]));
  const firstStep=diff(points[0],exit);
  const nextStep=diff(points[1],points[0]);
  const [x,y,z]=diff(nextStep,firstStep);
  // The application can interpolate the hand between two recorded poses.
  // Leave the drops separate if they no longer lead back to the outlet.
  if (firstStep[2]>=0 || Math.hypot(x,y,z+.000981)>.001) return;
  points.unshift(exit);
  return Math.hypot(firstStep[0],firstStep[1],firstStep[2]+.0004905)/.01;
}

// One dielectric surface avoids artificial refraction between adjacent
// parcels. Narrow it under free fall, keeping the modeled nozzle bore.
export function liquidStream(frame, bodies) {
  const stream=flowPath(frame.liquid);
  if (!stream) return null;
  const {names,points,guide,nozzle}=stream;
  const radius=nozzle ? .00225 : .0036;
  const flow=frame.view?.title==='Waste collection' ? 105e-6 : 32e-6;
  let speed=flow/(Math.PI*radius**2);
  if (nozzle) speed=guide ? 2.66 : nozzleSpeed(frame,bodies,points);
  if (!(speed>.01)) return null;
  const top=points[0], last=points.at(-1);
  const detached=!guide && !nozzle && top[2]-points[1][2]>.0035;
  let impact;
  for (const [key, fill] of Object.entries(frame.liquid)) {
    if (!key.startsWith('wet/fluid/cup')) continue;
    const pose = frame.pose[bodies.indexOf(key.replace('/fluid',''))];
    if (!pose || vertical(...pose.slice(3))[2]<.9999) continue;
    if (Math.hypot(pose[0]-last[0],pose[1]-last[1])+radius >= fill[3]) continue;
    // A settled receiving bath can sit up to one solver tick below
    // the last parcel. Continue to that surface, bounded by free fall.
    const surface = pose[2]+fill[2]+fill[4];
    const gap = last[2]-surface;
    const step = guide ? .01*Math.sqrt(speed**2+19.62*(top[2]-last[2]))
                       : points.at(-2)[2]-last[2]+.001;
    if (gap>0 && gap<step) {
      const [vx,vy,vz]=diff(last,points.at(-2));
      const fraction=nozzle && !guide ? gap/(-vz+.00049) : 0;
      const hit=[last[0]+fraction*vx,last[1]+fraction*vy,surface-.0001];
      const [dx,dy]=diff(hit,pose);
      if (Math.hypot(dx,dy)+radius>=fill[3]) continue;
      points.push(hit);
      const yaw=2*Math.atan2(pose[6],pose[3]);
      impact={name:key, radius, x:dx*Math.cos(yaw)+dy*Math.sin(yaw),
              y:dy*Math.cos(yaw)-dx*Math.sin(yaw)};
    }
    break;
  }
  if (!detached) points[0]=[top[0],top[1],top[2]+(guide || nozzle ? .0003 : .001)];
  const initialFall=detached ? ((top[2]-points[1][2])/.01)**2/19.62 : 0;
  // For a falling stream of constant volumetric flux, r² v is constant.
  const rings = points.map(([x,y,z])=>{
    const drop = Math.max(0,initialFall+top[2]-z);
    return [x,y,z,radius*(1+19.62*drop/speed**2)**(-.25)];
  });
  function roundedEnd([x,y,z,r], sign) {
    return [.4,.7,.9,.99].map(t=>[x,y,z+sign*r*t,r*Math.sqrt(1-t*t)]);
  }
  if (detached) rings.unshift(...roundedEnd(rings[0],1).reverse());
  if (!impact) rings.push(...roundedEnd(rings.at(-1),-1));
  return {names, impact, ...streamSurface(rings)};
}

function streamSurface(rings) {
  const vertices=[], normals=[], triangles=[];
  const sides=36;
  for (const [j,[x,y,z,r]] of rings.entries()) {
    const before=rings[Math.max(0,j-1)], after=rings[Math.min(j+1,rings.length-1)];
    const [dx,dy,dz]=diff(after,before);
    const dr=after[3]-before[3];
    for (let i=0; i<sides; i++) {
      const [u,v]=circle[2*i];
      vertices.push(x+r*u,y+r*v,z);
      const ripple=.022*Math.sin(258*z+3*u)+.018*Math.cos(386*z+2*v);
      const slope=(u*dx+v*dy+dr)/Math.max(-dz,1e-8)+ripple;
      const scale=1/Math.hypot(1,slope);
      normals.push(u*scale,v*scale,slope*scale);
      if (j===0) continue;
      const a=j*sides+i, b=j*sides+(i+1)%sides;
      triangles.push(a-sides,a,b, a-sides,b,b-sides);
    }
  }
  for (const j of [0,rings.length-1]) {
    const center=vertices.length/3;
    vertices.push(...rings[j].slice(0,3));
    normals.push(0,0,j===0 ? 1 : -1);
    for (let i=0; i<sides; i++) {
      const a=j*sides+i, b=j*sides+(i+1)%sides;
      triangles.push(center,j===0 ? a : b,j===0 ? b : a);
    }
  }
  return {vertices,normals,triangles};
}

function cavity(name, fill) {
  // Match the interior bevel, shoulder and neck in wet/vessels.py.
  // Leave a small clearance from the glass to separate optical interfaces.
  const r = fill[3], floor = fill[2]-fill[4]+.00002;
  if (name.includes('bottle')) {
    return [[floor,.0279],[.005,r],[.083,r],[.102,.0094],[.128,.0094]];
  }
  return [[floor,r-.001],[floor+.0012,r],[cupHeights[Number(name.at(-1))],r]];
}

// By the divergence theorem the volume below the free surface z=h is
// the integral of (z-h)*n.z over the wet walls. The surface itself
// contributes zero. Clipping a triangle removes or leaves a similar
// corner triangle whose area fraction is the product of two edge ratios.
function level(layers, volume, up) {
  let low = Infinity, high = -Infinity;
  const terms = [];
  for (const layer of layers) {
    for (const {polygon} of layer) {
      const a = polygon[0];
      for (let i=2; i<polygon.length; i++) {
        const b = polygon[i-1], c = polygon[i];
        const area = dot(up,cross(diff(b,a),diff(c,a)))/2;
        const heights = [dot(a,up),dot(b,up),dot(c,up)].sort((x,y)=>x-y);
        low = Math.min(low,heights[0]);
        high = Math.max(high,heights[2]);
        terms.push(...heights,area);
      }
    }
  }
  for (let iteration=0; iteration<26; iteration++) {
    const h = (low+high)/2;
    let below = 0;
    for (let i=0; i<terms.length; i+=4) {
      const a=terms[i]-h, b=terms[i+1]-h, c=terms[i+2]-h;
      if (a>=0) continue;
      let total = a+b+c;
      if (b>=0) total = a*a*a/((a-b)*(a-c));
      else if (c>0) total -= c*c*c/((c-a)*(c-b));
      below += total*terms[i+3]/3;
    }
    if (below<volume) low=h;
    else high=h;
  }
  return (low+high)/2;
}

// Small waves at the entry point affect reflections only. Subdivide the
// planar top toward the jet and vary its shading normals, keeping the
// measured bath volume and the level beneath the rim.
function rippleSurface(points, up, height, impact, mesh) {
  const {x,y,radius}=impact;
  const center=[x,y,(height-x*up[0]-y*up[1])/up[2]];
  const {vertices,normals,triangles}=mesh;
  const start=vertices.length/3, steps=44, count=points.length;
  vertices.push(...center);
  normals.push(...up);
  for (let j=1; j<=steps; j++) {
    // More rings near the small impact point in the large wafer bath.
    const t=(j/steps)**1.5, base=vertices.length/3;
    for (const [i,point] of points.entries()) {
      vertices.push(...center.map((v,k)=>v+t*(point[k]-v)));
      const direction=diff(point,center), length=Math.hypot(...direction);
      const distance=t*length/radius;
      const slope=.24*Math.exp(-distance/7)*Math.sin(distance*1.55);
      const scale=1/Math.hypot(1,slope);
      normals.push(...up.map((v,k)=>scale*(v-slope*direction[k]/length)));
      const a=base+i, b=base+(i+1)%count;
      if (j===1) triangles.push(start,a,b);
      else triangles.push(a-count,a,b,a-count,b,b-count);
    }
  }
}

export function liquidMesh(name, fill, up, impact) {
  const profile = cavity(name, fill);
  const rings = profile.map(([z,r])=>circle.map(([x,y])=>[x*r,y*r,z]));
  const layers = [];
  for (let row=1; row<rings.length; row++) {
    const bottom=rings[row-1], top=rings[row];
    const dz=profile[row][0]-profile[row-1][0];
    const dr=profile[row][1]-profile[row-1][1];
    const length=Math.hypot(dz, dr);
    function wallNormal([x,y]) {
      const scale = dz/(length*Math.hypot(x,y));
      return [scale*x,scale*y,-dr/length];
    }
    const faces = bottom.map((point,i)=>{
      const next=(i+1)%bottom.length;
      return {polygon:[point,bottom[next],top[next],top[i]],normal:wallNormal};
    });
    if (row===1) faces.push({polygon:bottom.slice().reverse(),normal:()=>[0,0,-1]});
    if (row===rings.length-1) faces.push({polygon:top,normal:()=>[0,0,1]});
    layers.push(faces);
  }
  // The fill proxy uses the nominal inner area and a radius 0.1 mm
  // smaller than the bore. Undo that clearance to recover the volume.
  const volume = 2*fill[4]*Math.PI*(fill[3]+.0001)**2;
  const height = level(layers,volume,up);
  const xAxis = cross(Math.abs(up[2])>.8 ? [0,1,0] : [0,0,1],up);
  const yAxis = cross(up,xAxis);
  const vertices=[], normals=[], triangles=[];
  function surface(points, normal) {
    if (points.length < 3) return;
    const base = vertices.length/3;
    for (const point of points) {
      vertices.push(...point);
      normals.push(...normal(point));
    }
    for (let i=2; i<points.length; i++) triangles.push(base,base+i-1,base+i);
  }
  for (const layer of layers) {
    // The bottle need not be convex. Each frustum is convex, so its
    // portion of the free surface can be triangulated independently.
    const section = new Map();
    for (const {polygon,normal} of layer) {
      const wet=[];
      let a=polygon.at(-1), da=dot(a,up)-height;
      for (const b of polygon) {
        const db=dot(b,up)-height;
        if ((da<=0)!==(db<=0)) {
          const point=b.map((value,i)=>(da*value-db*a[i])/(da-db));
          section.set(point.join(','), point);
          wet.push(point);
        }
        if (db<=0) wet.push(b);
        a=b;
        da=db;
      }
      surface(wet,normal);
    }
    if (section.size<3) continue;
    const points = [...section.values()];
    const center = up.map((_,i)=>points.reduce((sum,p)=>sum+p[i],0)/points.length);
    const azimuth = p=>Math.atan2(dot(diff(p,center),yAxis),dot(diff(p,center),xAxis));
    points.sort((a,b)=>azimuth(a)-azimuth(b));
    if (impact?.name===name && center[2]>profile[1][0]+.001) {
      rippleSurface(points,up,height,impact,{vertices,normals,triangles});
    } else surface(points,()=>up);
  }
  return {vertices,normals,triangles,height,volume};
}
