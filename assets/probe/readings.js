import {drawOptics} from './optics.js';
import {CONTROLS} from './controls.js';

const $ = id => document.getElementById(id);
const words = {open:'Open circuit', short:'Short circuit', turn:'BNC unlatched', valid:'Conducting'};
const contactNames = {A:'Pad A', B:'Pad B', chip:'Die', chuck:'Chuck', other:'Other'};
const leadColors = ['#edac20','#e4d8ae','#e18c1b','#f4c650'];
const inputFields = new Map();
let last, pump, transfer, jackButtons = [];

const detail = value => Number(value).toFixed(3);
function text(id, value) {
  const el = $(id);
  if (el.textContent !== value) el.textContent = value;
}

export function readings(state) {
  const field = state.optics;
  drawOptics($('scope'), field);
  text('fov', (field.width/1000).toFixed(2)+' mm wide');
  const {meter, display} = state;
  text('status', words[meter.status]);
  $('status').className = meter.status;
  text('volts', detail(meter.voltage_v*1e3));
  text('amps', detail(meter.current_a*1e6));
  text('resistance', meter.resistance_ohm == null ? 'OL' : detail(meter.resistance_ohm));
  const rho = meter.resistivity_ohm_m;
  $('resistivity').hidden = rho == null;
  if (rho != null) text('resistivity', 'Corrected ρ   '+(rho*1e6).toFixed(3)+' µΩ·m');
  text('brake', display.locked ? 'Stage locked' : 'Stage free');
  $('brake').classList.toggle('on', display.locked);
  text('seal',display.vacuum ? 'Vacuum sealed' : state.valve ? 'Pump on · no seal' : 'Pump off');
  $('seal').classList.toggle('on',display.vacuum);
  $('satisfied').hidden = state.hold < .2-1e-9;
  const table = $('needles').tBodies[0];
  for (let i=1; i<=4; ++i) {
    let row = table.rows[i-1];
    if (!row) {
      row = table.insertRow();
      row.style.setProperty('--lead', leadColors[i-1]);
      for (let j=0; j<4; ++j) row.insertCell();
      row.cells[0].textContent = i;
    }
    row.cells[1].textContent = meter.hi === i ? 'HI' : meter.lo === i ? 'LO' : '—';
    row.cells[2].textContent = contactNames[state.contact[i-1]] || 'Clear';
    row.cells[3].textContent = detail(state.force_mN[i-1]);
  }
  last = state;
  diagnosis();
  updateDials();
}

function diagnosis() {
  if (!last || !$('diagnostics').open) return;
  const {meter, optics} = last;
  const delta = optics.chip.map((v,i)=>v-optics.stage[i]);
  const along = axis => axis.reduce((sum,v,i)=>sum+v*delta[i],0);
  const offset = Math.hypot(along(optics.x),along(optics.y));
  text('die-offset', (offset/1000).toFixed(3)+' mm');
  text('defocus', optics.chip[2].toFixed(1)+' µm');
  text('pressure', (last.pressure_pa/1000).toFixed(1)+' kPa');
  text('series-leads', meter.leads_ohm == null ? '—' : detail(meter.leads_ohm)+' Ω');
  text('series-contacts', meter.contacts_ohm == null ? '—' : detail(meter.contacts_ohm)+' Ω');
  text('apparent', meter.apparent_resistivity_ohm_m == null ? '—' :
                    detail(meter.apparent_resistivity_ohm_m*1e6)+' µΩ·m');
}
$('diagnostics').ontoggle = diagnosis;

function button(label, run) {
  const btn = document.createElement('button');
  btn.textContent = label;
  btn.onclick = run;
  return btn;
}

function updateDials() {
  if (!last?.controls) return;
  for (const [key, {input, actual, precision}] of inputFields) {
    const {value, target} = last.controls[key];
    if (document.activeElement !== input) input.value = Number(target.toFixed(precision));
    actual.textContent = 'At '+Number(value.toFixed(precision+1))+' '+CONTROLS[key].unit;
  }
  if (pump) {
    pump.textContent = last.valve ? 'Vent vacuum' : 'Apply vacuum';
    pump.setAttribute('aria-pressed',last.valve);
    transfer.disabled = last.loading || last.score.loaded;
  }
  for (const {btn,i,port} of jackButtons) {
    const occupied = last.meter[port];
    const other = port==='hi' ? last.meter.lo : last.meter.hi;
    const action = occupied === i ? 'Release' : 'Connect';
    btn.textContent = action+' '+port.toUpperCase();
    btn.setAttribute('aria-label',action+' lead '+i+' · '+port.toUpperCase());
    btn.disabled = Boolean(last.mating || (occupied && occupied !== i) || other === i);
    btn.setAttribute('aria-pressed',occupied === i);
  }
  text('fixture',last.matingMessage || last.loadMessage || '');
}

function feed(key, def, command) {
  const box = document.createElement('div');
  box.className = 'feed';
  const label = document.createElement('label');
  const input = document.createElement('input');
  label.htmlFor = input.id = key;
  label.textContent = def.label+' ('+def.unit+')';
  input.type = 'number';
  input.min = def.min;
  input.max = def.max;
  input.step = def.step;
  const precision = def.step < 1 ? 2 : 0;
  const actual = document.createElement('output');
  const edit = document.createElement('div');
  function move(value) {
    if (!Number.isFinite(value)) return;
    input.value = Math.max(def.min,Math.min(def.max,value)).toFixed(precision);
    command(key, input.valueAsNumber);
  }
  input.onchange = () => move(input.valueAsNumber);
  input.onkeydown = e => {if (e.key === 'Enter') input.blur()};
  const step = def.unit === 'µm' ? 10 : def.unit === '%' ? 10 : def.step;
  function adjust(direction, symbol) {
    const btn = button(symbol,()=>move(input.valueAsNumber+direction*step));
    btn.setAttribute('aria-label',(direction>0?'Increase ':'Decrease ')+def.label+' by '+step+' '+def.unit);
    return btn;
  }
  edit.append(adjust(-1,'−'),input,adjust(1,'+'));
  box.append(label, edit, actual);
  inputFields.set(key, {input, actual, precision});
  $('feeds').append(box);
}

export function controls(command) {
  const group = $('group').value;
  const extras = $('extras');
  extras.replaceChildren();
  $('feeds').replaceChildren();
  inputFields.clear();
  jackButtons = [];
  pump = transfer = null;
  for (const [key, def] of Object.entries(CONTROLS)) {
    const matches = key.startsWith(group+'/') || (key==='probe/lid' && group==='chuck');
    if (matches && key !== 'chuck/vacuum') feed(key,def,command);
  }
  if (group === 'chuck') {
    text('guidance','The box fixture moves the tweezers. XY targets drive the chuck knobs through a limited torque.');
    transfer = button('Load from box',()=>command('load',1));
    pump = button('Apply vacuum',()=>command('chuck/vacuum',last?.valve ? 0 : 1));
    extras.append(transfer,pump);
  } else if (group === 'leads') {
    text('guidance','The fixture turns the bayonet and lets go. Only a seated, locked plug counts.');
    for (let i=1; i<=4; ++i) {
      const row = document.createElement('div');
      row.className = 'lead';
      row.append('Lead '+i);
      for (const [port,target] of [['hi',1],['lo',2]]) {
        const btn = button('',()=>command('jack/'+i,last.meter[port]===i ? 0 : target));
        row.append(btn);
        jackButtons.push({btn,i,port});
      }
      extras.append(row);
    }
  } else if (group === 'scope') {
    text('guidance','Focus moves the optical head. Zoom crops the camera field.');
  } else {
    text('guidance','Lower Z to land. In the microscope, +X points right and +Y points up.');
  }
  updateDials();
}

export function checks(data, grade) {
  for (const key of ['chuck/z','probe/chip']) {
    const row = $('slip').tBodies[0].insertRow();
    row.insertCell().textContent = key==='chuck/z' ? 'Stage' : 'Die';
    for (const secured of [false,true]) {
      const test = data.slip.find(a=>a.part===key && a.secured===secured);
      row.insertCell().textContent = test.drag_um.toFixed(2)+' µm';
    }
  }
  const pairs = data.pads.map(a=>a.needles.join(' + ')).join(', ');
  text('pairs','These pairs maintained contact with both pads for one second each — '+pairs+'.');
  const optics = data.optics;
  text('optics-check','A 160 µm X shift and −80 µm Y shift moved the pad '+optics.shift_pixels[0]+
       ' pixels right and '+optics.shift_pixels[1]+' down at 256 × 256. Full field '+optics.field_mm+
       ' mm. At maximum crop '+optics.zoomed_mm+' mm.');
  text('nominal','The fixture read '+detail(grade.resistance_ohm)+' Ω. Subtracting '+
       detail(grade.leads_ohm)+' Ω of leads and '+detail(grade.contacts_ohm)+
       ' Ω of tip contacts recovers '+grade.strip_ohm.toFixed(2)+' Ω and the nominal '+
       (grade.resistivity_ohm_m*1e6).toFixed(2)+' µΩ·m at 20 °C. The correction uses the simulator’s known series resistances.');
}
