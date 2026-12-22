// The live solver and the Python replay produce identical optical coordinates.
// Positions are micrometres relative to the centre and plane of best focus.
const contexts = new WeakMap();

const vertex = `#version 300 es
void main() {
  vec2 corner = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2);
  gl_Position = vec4(corner*2.0-1.0,0.0,1.0);
}`;

const fragment = `#version 300 es
precision highp float;
uniform vec3 chip, ax, ay, stage;
uniform vec3 tip[4], direction[4];
uniform float light, width, size;
out vec4 color;

float blur(float z) {
  return length(vec3(1.54, .037606*z, .35*width/size));
}
float band(float x, float radius, float spread) {
  float a = tanh(clamp(.80*(radius-abs(x))/spread,-8.,8.));
  float b = tanh(clamp(.80*(radius+abs(x))/spread,-8.,8.));
  return .5*(a+b);
}
float rect(vec2 p, vec2 halfSize, float spread) {
  return band(p.x,halfSize.x,spread)*band(p.y,halfSize.y,spread);
}
float stroke(vec2 p, vec2 a, vec2 b) {
  vec2 v = b-a;
  return length(p-a-v*clamp(dot(p-a,v)/dot(v,v),0.,1.));
}
float letter(vec2 p) {
  vec2 q = vec2(p.x-sign(p.x)*850.,p.y+310.);
  if (p.x<0.) {
    float leg = stroke(vec2(abs(q.x),q.y),vec2(37.,-54.),vec2(0.,54.));
    return min(leg,stroke(q,vec2(-25.,-17.),vec2(25.,-17.)));
  }
  float stem = stroke(q,vec2(-35.,-54.),vec2(-35.,54.));
  q.y = abs(q.y)-27.;
  float loop = q.x>6. ? abs(length(q-vec2(6.,0.))-27.) :
               stroke(vec2(q.x,abs(q.y)),vec2(-35.,27.),vec2(6.,27.));
  return min(stem,loop);
}
float hash(vec2 p) {
  vec3 v = fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));
  v += dot(v,v.yzx+33.33);
  return fract((v.x+v.y)*v.z)-.5;
}
float grain(vec2 p) {
  vec2 t = smoothstep(vec2(0.),vec2(1.),fract(p));
  vec2 a = floor(p);
  return mix(mix(hash(a),hash(a+vec2(1.,0.)),t.x),
             mix(hash(a+vec2(0.,1.)),hash(a+1.),t.x),t.y);
}
vec3 specimen(vec2 p) {
  float r = length(p-stage.xy);
  float s = blur(stage.z);
  vec3 rgb = mix(vec3(15.,16.,19.), vec3(106.,101.,92.),band(r,87000.,s));
  float ring = min(abs(r-58000.),min(abs(r-37000.),abs(r-19000.)));
  rgb = mix(rgb,vec3(17.,17.,21.),band(ring,300.,s));
  rgb = mix(rgb,vec3(2.,2.,3.),band(r,800.,s));
  mat2 plane = mat2(ax.xy,ay.xy);
  float normal = determinant(plane);
  if (abs(normal)>.0001 && length(chip.xy)<9000. && chip.z>stage.z-738.) {
    vec2 q = inverse(plane)*(p-chip.xy);
    s = blur(chip.z+ax.z*q.x+ay.z*q.y);
    vec3 dye = vec3(38.,22.,71.);
    if (normal>0.) {
      dye = mix(dye,vec3(83.,108.,119.),rect(q,vec2(850.,50.),s));
      vec2 pad = vec2(abs(q.x)-850.,q.y);
      vec2 plus = abs(q)-vec2(1230.,550.);
      float marks = max(rect(plus,vec2(47.5,4.5),s),rect(plus,vec2(4.5,47.5),s));
      float ink = max(marks,band(letter(q),8.5,s)*min(1.,60./s));
      float coverage = max(ink,rect(pad,vec2(180.),s));
      dye = mix(dye,vec3(222.,165.,58.),coverage);
    }
    dye *= 1.+grain(q/63.)*.11/(1.+s/32.) + grain(q/7.)*.13/(1.+s/4.);
    rgb = mix(rgb,dye,rect(q,vec2(5000.),s));
  }
  return rgb/255.;
}
void main() {
  if (light < .002) { color = vec4(0.,0.,0.,1.); return; }
  vec2 uv = gl_FragCoord.xy/size-.5;
  vec2 p = width*uv;
  vec3 rgb = specimen(p);
  for (int i=0; i<4; i++) {
    vec2 delta = p-tip[i].xy;
    vec3 dir = direction[i];
    float lead = max(0.,dot(delta,dir.xy)/dot(dir.xy,dir.xy));
    float radius = mix(10.,254.,min(1.,lead/2500.));
    float depth = tip[i].z+lead*dir.z;
    float distance = length(delta-lead*dir.xy);
    float s = blur(depth);
    float normalized = distance/length(vec2(radius*.64,s));
    float shine = .26*exp(-3.*normalized*normalized);
    rgb = mix(rgb,vec3(.84,.92,1.)*(.04+shine),band(distance,radius,s));
  }
  rgb *= light*(1.-.24*dot(uv,uv));
  rgb = max(vec3(0.),rgb+3.46*hash(gl_FragCoord.xy)*sqrt(1e-7+rgb/22000.));
  rgb = mix(12.92*rgb,1.055*pow(rgb,vec3(1./2.4))-.055,step(.0031308,rgb));
  color = vec4(rgb,1.);
}`;

function create(canvas) {
  const gl = canvas.getContext('webgl2',{alpha:false,antialias:false,depth:false});
  if (!gl) return null;
  const program = gl.createProgram();
  for (const [type,source] of [[gl.VERTEX_SHADER,vertex],[gl.FRAGMENT_SHADER,fragment]]) {
    const shader = gl.createShader(type);
    gl.shaderSource(shader,source);
    gl.compileShader(shader);
    gl.attachShader(program,shader);
    gl.deleteShader(shader);
  }
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program,gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(program));
  const names = ['chip','ax','ay','stage','width','size','light','tip','direction'];
  const uniforms = Object.fromEntries(names.map(k => [k, gl.getUniformLocation(program,k)]));
  canvas.addEventListener('webglcontextlost',e => e.preventDefault());
  canvas.addEventListener('webglcontextrestored',() => contexts.delete(canvas),{once:true});
  return {gl,program,uniforms};
}

// Older clients use the same projection and a single depth per tip.
function draw2D(canvas, s, tips) {
  const c = canvas.getContext('2d');
  const n = canvas.width, scale = n/s.width;
  c.fillStyle = '#000';
  c.fillRect(0,0,n,n);
  if (s.light<.002) return;
  c.save();
  c.setTransform(scale,0,0,-scale,n/2,n/2);
  const defocus = z => {
    const radius = Math.min(90,scale*Math.hypot(1.54,.037606*z));
    c.filter = 'brightness('+Math.sqrt(s.light)+') blur('+radius+'px)';
  };
  defocus(s.stage[2]);
  c.fillStyle = '#ada69d';
  c.beginPath();
  c.arc(s.stage[0],s.stage[1],87000,0,2*Math.PI);
  c.fill();
  c.strokeStyle = '#313136';
  for (const r of [400,19000,37000,58000]) {
    c.lineWidth = r === 400 ? 800 : 600;
    c.beginPath();
    c.arc(s.stage[0],s.stage[1],r,0,2*Math.PI);
    c.stroke();
  }
  if (Math.hypot(...s.chip.slice(0,2))<9000 && s.chip[2]>s.stage[2]-738) {
    c.save();
    defocus(s.chip[2]);
    c.transform(s.x[0],s.x[1],s.y[0],s.y[1],s.chip[0],s.chip[1]);
    c.fillStyle = '#6b5190';
    c.fillRect(-5000,-5000,10000,10000);
    if (s.x[0]*s.y[1]-s.x[1]*s.y[0]>0) {
      c.fillStyle='#9cadb3';
      c.fillRect(-850,-50,1700,100);
      c.fillStyle='#f0d47e';
      c.scale(1,-1);
      c.font = 'bold 145px sans-serif';
      c.textAlign = 'center';
      for (const x of [-850,850]) {
        c.fillRect(x-180,-180,360,360);
        c.fillText(x<0?'A':'B',x,365);
      }
    }
    c.restore();
  }
  for (const [p,dir] of tips) {
    c.save();
    defocus(p[2]);
    c.translate(p[0],p[1]);
    c.rotate(Math.atan2(dir[1],dir[0]));
    c.beginPath();
    c.moveTo(-10,0);
    const x = 2500*Math.hypot(dir[0],dir[1]);
    c.lineTo(x,-254);
    c.lineTo(18000,-254);
    c.lineTo(18000,254);
    c.lineTo(x,254);
    c.closePath();
    c.fillStyle = '#464a54';
    c.fill();
    c.restore();
  }
  c.restore();
}

export function drawOptics(canvas, state) {
  if (!state) return;
  if (canvas.height!==canvas.width) canvas.height=canvas.width;
  if (!contexts.has(canvas)) contexts.set(canvas,create(canvas));
  const context = contexts.get(canvas);
  const tips = [...state.tips].sort((a,b)=>a[0][2]-b[0][2]);
  if (!context) return draw2D(canvas,state,tips);
  const {gl,program,uniforms:u} = context;
  gl.viewport(0,0,canvas.width,canvas.height);
  gl.useProgram(program);
  gl.uniform1f(u.size,canvas.width);
  gl.uniform1f(u.width,state.width);
  gl.uniform1f(u.light,state.light);
  gl.uniform3fv(u.chip,state.chip);
  gl.uniform3fv(u.ax,state.x);
  gl.uniform3fv(u.ay,state.y);
  gl.uniform3fv(u.stage,state.stage);
  gl.uniform3fv(u.tip,tips.flatMap(t=>t[0]));
  gl.uniform3fv(u.direction,tips.flatMap(t=>t[1]));
  gl.drawArrays(gl.TRIANGLES,0,3);
}
