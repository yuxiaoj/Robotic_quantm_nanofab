// Replay the coater's discrete dispense events (s, m, µL). Flight and
// credited volume come from Coater.update. The shape after impact is
// illustrative: a spherical cap at a 32 degree contact angle.
const angle = 32*Math.PI/180;
const height = Math.tan(angle/2);     // height divided by base radius
const volume = Math.PI*height*(3+height**2)/6;

export function resistPose(record, time) {
  if (!record) return null;
  const drops=[];
  let received=0, missed=0, x=0, y=0;
  for (const drop of record.drops) {
    if (time<drop.start) break;
    if (time<drop.end) {
      const [a,b,z]=drop.pos;
      const radius=.001*Math.cbrt(3*drop.volume/(4*Math.PI));
      drops.push([a,b,z-4.905*(time-drop.start)**2,radius]);
    } else if (drop.hit) {
      received+=drop.volume;
      x+=drop.hit[0]*drop.volume;
      y+=drop.hit[1]*drop.volume;
    } else missed+=drop.volume;
  }
  if (!received && !missed && !drops.length) return null;
  let cap=null;
  if (received && (record.spin==null || time<record.spin)) {
    // A microlitre occupies a cubic millimetre. Keep the merged
    // footprint inside the 10 mm chip as the wetting front expands.
    const r=Math.cbrt(received/volume);
    const limit=5-r;
    const centre=sum=>.001*Math.max(-limit,Math.min(limit,sum/received));
    cap=[centre(x),centre(y),.000272,r*.001];
  }
  const angles=record.encoder?.angles;
  const tick=Math.floor((time-record.spin)*100);
  const rpm=angles && tick>=0 && tick+1<angles.length
    ? (angles[tick+1]-angles[tick])*3000/Math.PI : null;
  return {received,missed,drops,cap,rpm};
}

export function coaterEvents(record) {
  if (!record) return [];
  const events=[];
  const misses=record.drops.filter(d=>!d.hit);
  if (record.rackView && misses.length) {
    events.push({id:'rack',name:'Press in the rack',time:misses.at(-1).start,shot:record.rackView});
  }
  const hits=record.drops.filter(d=>d.hit);
  if (hits.length) {
    const drop=hits[Math.floor((hits.length-1)/2)];
    const [x,y,z]=drop.pos;
    const shot={target:[x,y,z-.003],eye:[x+.048,y-.132,z+.047],lens:115};
    const time=Math.round(50*(drop.start+drop.end))/100;
    events.push({id:'drop',name:'Resist in flight',time,shot});
  }
  if (record.encoder) {
    // Place a virtual inspection camera between the closed lid and chuck.
    const [x,y,z]=record.encoder.center;
    const shot={target:[x,y,z+.028],eye:[x+.011,y+.005,z+.0395],lens:18};
    events.push({id:'spin',name:'Inside the coater',time:record.spin+3,shot});
  }
  return events;
}

// Closed mesh with unit base radius. Cycles and the 3D viewer scale
// this geometry to the received dose and attach it to the sample.
export function resistMesh() {
  const rings=24, sides=96;
  const vertices=[0,0,height], normals=[0,0,1], triangles=[];
  const radius=1/Math.sin(angle);
  for (let layer=1;layer<=rings;layer++) {
    const lat=angle*layer/rings;
    const z=radius*(Math.cos(lat)-Math.cos(angle));
    const start=vertices.length/3;
    for (let i=0;i<sides;i++) {
      const theta=i*2*Math.PI/sides;
      const nx=Math.sin(lat)*Math.cos(theta), ny=Math.sin(lat)*Math.sin(theta);
      vertices.push(radius*nx,radius*ny,z);
      normals.push(nx,ny,Math.cos(lat));
      const a=start+i, b=start+(i+1)%sides;
      if (layer===1) triangles.push(0,a,b);
      else triangles.push(a-sides,a,b,a-sides,b,b-sides);
    }
  }
  const base=vertices.length/3;
  vertices.push(...vertices.slice(-sides*3));
  for (let i=0;i<sides;i++) normals.push(0,0,-1);
  for (let i=2;i<sides;i++) triangles.push(base,base+i,base+i-1);
  return {vertices,normals,triangles};
}
