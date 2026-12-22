import {json} from '../furnished/loader.js';

const $ = id => document.getElementById(id);
const input = $('model-choice');
const preferred = new URLSearchParams(location.search).get('tool');
const colors = ['#11705c','#315eb3','#a3490e'];
const symbols = {steel:'P-891',sharp:'P-655',soft:'P-640-J',flat:'P-645-S',
  polymer:'P-640-P',narrow:'709.CF',broad:'710.CF',paddle:'6WF'};

function plot(canvas, cases) {
  const {width,height} = canvas.getBoundingClientRect();
  const ratio = window.devicePixelRatio || 1;
  canvas.width = width*ratio;
  canvas.height = height*ratio;
  const ctx = canvas.getContext('2d');
  ctx.scale(ratio,ratio);
  const dx = Math.ceil(cases.at(-1).close_N * 2) / 8;
  const dy = Math.ceil(cases[0].opening_mm / 4);
  const x = f => 51 + f/(4*dx)*(width-84);
  const y = gap => height-55 - gap/(4*dy)*(height-97);
  function rule(c,gap) {
    ctx.strokeStyle = c;
    ctx.beginPath();
    ctx.moveTo(46,y(gap));
    ctx.lineTo(width-25,y(gap));
    ctx.stroke();
  }
  ctx.fillStyle = '#344840';
  ctx.font = '13px "Instrument Sans", system-ui, sans-serif';
  ctx.fillText('Jaw gap (mm)',14,24);
  ctx.textAlign = 'center';
  ctx.fillText('Force per finger (N)',width/2,height-12);
  for (let i=0;i<=4;i++) {
    rule('#d9dfdc',i*dy);
    ctx.fillText(i*dy,30,y(i*dy)+4);
    ctx.fillText(Number((i*dx).toFixed(3)),x(i*dx),height-33);
  }
  for (const [i, test] of cases.entries()) {
    ctx.strokeStyle = ctx.fillStyle = colors[i];
    ctx.lineWidth = 2.5;
    ctx.beginPath();
    for (const [force,gap] of test.curve) ctx.lineTo(x(force),y(gap));
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(x(test.touch_N),y(test.gauge_mm),4.5,0,2*Math.PI);
    ctx.fill();
  }
}

async function main() {
  const [data, catalog, slip] = await Promise.all([
    json('./repeats/squeeze.json'), json('./mobile/catalog.json'), json('./repeats/slip.json')
  ]);
  const canvas = $('force-curve');
  const definitions = new Map();
  for (const name of Object.keys(data.samples)) {
    const kind = name==='probe' ? 'soft' : name.replace('screw_','');
    const tool = catalog.hardware.tools.tools.find(t=>t.model.includes(symbols[kind]));
    const suffix = name==='probe' ? ' · probe station' : name.startsWith('screw_') ? ' · screws' : '';
    const label = tool.model+suffix;
    definitions.set(name,{tool,kind});
    input.add(new Option(label,name));
  }
  function update() {
    const name = input.value;
    const cases = data.samples[name];
    const {kind,tool} = definitions.get(name);
    const test = cases[0];
    $('product').href = tool.url;
    $('tool-shot').src = './furnished/img/photo/tweezer-0/tip-'+kind+'.webp';
    $('tool-shot').alt = 'Tip design of '+tool.model;
    const type = test.spring_arms===2 ? 'Two sprung leaves' : 'One sprung leaf and a fixed lower paddle';
    $('spring-spec').textContent = tool.material+'. '+type+', '+test.stiffness_Nm_rad+
      ' N·m/rad per spring. Pivot '+test.pivot_mm+' mm from the tips.'+
      (name==='probe' ? ' The station uses a widened 16 mm opening.' : '');
    $('gauge-description').textContent = 'Dots mark contact with a '+test.gauge_mm+
      ' mm gauge. *Jaw load is the force on the weaker side after adding 0.50 N per finger.';
    const bracket = slip.samples[name];
    $('slip-setup').textContent = 'The centered '+bracket.mass_g+' g tool hangs tips down with the grip '+
      slip.grip_mm+' mm from the tips. The handle friction coefficient is '+bracket.mu+
      '. Forces are per finger in a '+(slip.ramp_s+slip.hold_s).toFixed(2)+' s slip test.';
    $('slips').textContent = bracket.slip_N.toFixed(4)+' N';
    $('holds').textContent = bracket.hold_N.toFixed(4)+' N';
    $('static').textContent = bracket.expected_N.toFixed(4)+' N';
    $('slip').hidden = false;
    const body = $('grip-sites');
    body.replaceChildren();
    for (const [i,row] of cases.entries()) {
      const tr = body.insertRow();
      const key = document.createElement('th');
      key.style.setProperty('--series',colors[i]);
      key.textContent = '● '+row.grip_mm+' mm';
      tr.append(key);
      for (const load of [row.touch_N,row.close_N,Math.min(...row.tip_N)]) {
        tr.insertCell().textContent = load.toFixed(2)+' N';
      }
    }
    plot(canvas,cases);
  }
  input.onchange = update;
  input.value = definitions.has(preferred) ? preferred : 'soft';
  update();
  new ResizeObserver(()=>plot(canvas,data.samples[input.value])).observe(canvas);
}

main().catch(err=>{$('spring-spec').textContent = err.message});
