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

export function liquidMesh(name, fill, up) {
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
    surface(points,()=>up);
  }
  return {vertices,normals,triangles,height};
}
