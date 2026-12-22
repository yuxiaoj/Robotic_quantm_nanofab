import {json} from '../furnished/loader.js';
import {el, link} from '../furnished/report.js?v=2';

const force = new Intl.NumberFormat('en', {maximumSignificantDigits:3});
const measure = new Intl.NumberFormat('en', {maximumFractionDigits:2});
const loads = [
  ['pickup', 'Tool pickup · hand load', 'normal_N'],
  ['peak_normal', 'Peak hand load', 'normal_N'],
  ['peak_pinch', 'Peak pinch', 'pinch_N'],
  ['peak_tip', 'Peak jaw grip', 'opposed_N']
];
const samples = {'screw/small':'M2 screw', 'screw/large':'M3 screw', 'screw/post':'¼-20 screw'};
const joints = {DP:'distal', MP:'middle', PP:'proximal'};

function newtons(value) {
  if (value == null) return '—';
  if (value && Math.abs(value)<.001) return force.format(value*1000)+' mN';
  return force.format(value)+' N';
}

// The contact trace omits unloaded intervals. Never carry the final loaded
// reading across a gap. Peaks may fall between the regular 100 ms samples.
function nearest(rows, time) {
  let lo = 0, hi = rows.length;
  while (lo < hi) {
    const mid = Math.floor((lo+hi)/2);
    if (rows[mid].time_s < time) lo = mid+1;
    else hi = mid;
  }
  let row = rows[lo];
  const prev = rows[lo-1];
  if (prev && (!row || time-prev.time_s < row.time_s-time)) row=prev;
  return row && Math.abs(row.time_s-time) <= .05001 ? row : null;
}

function update(node, value) {
  if (node.textContent !== value) node.textContent = value;
}

function pair(values, formatter) {
  if (!values) return '—';
  return values.map(v => v==null ? '—' : formatter(v)).join(' / ');
}

// The body origin is at the tips. Aim halfway along the tool toward
// the joint, along the local Z axis of its recorded WXYZ quaternion.
export function graspPoint(pose) {
  const [a,b,c,w,x,y,z] = pose;
  return [a+.12*(x*z+w*y), b+.12*(y*z-w*x), c+.06*(1-2*(x*x+y*y))];
}

function contactCard(tool, screw) {
  const card = el('div','','contact');
  const stamp = el('span');
  const head = el('div','','contact-head');
  head.append(el('strong',tool.model), stamp);
  const touches = el('div','','touches');
  const values = el('dl','','force-values');
  const readings = {};
  for (const [field,label] of [['normal_N','Hand load'],['pinch_N','Pinch'],['opposed_N','Jaw grip']]) {
    readings[field] = el('dd');
    const group = el('div');
    group.append(el('dt',label),readings[field]);
    values.append(group);
  }
  const extra = el('details');
  const detail = el('dl');
  extra.append(el('summary','Contact details'),detail);
  card.append(head,touches,values,extra);
  let last;
  function describe() {
    if (!extra.open || !last) return;
    const mm = value => measure.format(value)+' mm';
    const angle = value => measure.format(value*180/Math.PI)+'°';
    const fields = [
      ['Touching links', last.parts.map(name =>
        name.split('_').map(term=>joints[term] || term).join(' ')).join(', ') || '—'],
      ['Tool rise', mm(last.lift_mm)],
      ['Object rise', last.target_lift_mm==null ? '—' : mm(last.target_lift_mm)],
      ['Heel load', newtons(last.heel_N)],
      ['Leaf load L / R', pair(last.leaf_N, newtons)],
      ['Inward force L / R', pair(last.inward_N, newtons)],
      [screw ? 'Jaw to screw L / R' : 'Jaw force L / R', pair(last.tip_N, newtons)],
      ...(last.land_N ? [['Tip face L / R',pair(last.land_N,newtons)],['Tip grip',newtons(last.land_opposed_N)]] : []),
      ...(last.taper_N ? [['Taper L / R',pair(last.taper_N,newtons)]] : []),
      ['Grip from tip L / R', pair(last.grip_mm, mm)],
      ['Arm from hinge L / R', pair(last.lever_mm, mm)],
      ['Bend L / R', pair(last.bend_rad, angle)]
    ];
    detail.replaceChildren(...fields.flatMap(([label,value]) => [el('dt',label),el('dd',value)]));
  }
  extra.ontoggle = describe;
  function show(row) {
    if (last === row) return !card.hidden;
    last = row;
    card.hidden = !row || !(row.normal_N || row.tip_N.some(value=>value>0));
    if (card.hidden) return false;
    const hands = {left:'Left hand',right:'Right hand'};
    const hand = row.hands.map(name=>hands[name]||name).join(' + ');
    const target = samples[row.target] || row.target;
    update(touches,[hand,target && 'Contact with '+target].filter(Boolean).join(' · '));
    const when = measure.format(row.time_s)+' s';
    update(stamp, row.start_s==null ? when : measure.format(row.start_s)+'–'+when+' mean');
    for (const field of Object.keys(readings)) update(readings[field], newtons(row[field]));
    describe();
    return true;
  }
  card.hidden = true;
  return {card,show};
}

export function forcePanel(container, jumpTo3D) {
  const title = el('summary','Tweezer forces');
  const state = el('p');
  const contacts = el('div');
  const events = el('select');
  events.setAttribute('aria-label','Jump to a pickup or peak load in 3D');
  const legend = el('p');
  const links = el('div','','trace-links');
  const tests = link('Squeeze tests →', location.pathname.endsWith('/repeats.html') ?
                     '#forces' : './repeats.html?tool=probe#forces');
  const download = link('Contact data','');
  links.append(tests, download);
  container.classList.add('force-panel');
  container.append(title,events,contacts,state,legend,links);

  let path, cached, current;
  let moments = [], tools = [], toolLabels = {};
  events.onchange = () => {
    const row = moments[events.value];
    events.selectedIndex = 0;
    if (row) jumpTo3D(row);
  };
  tests.onclick = () => {
    const choice = document.getElementById('model-choice');
    if (!choice) return;
    const picked = firstGrab()?.tool;
    const tool = tools.find(tool=>!tool.card.hidden) || tools.find(tool=>tool.id===picked);
    if (tool && Array.from(choice.options).some(option=>option.value===tool.variant)) {
      choice.value = tool.variant;
      choice.dispatchEvent(new Event('change'));
    }
    if (document.fullscreenElement) document.exitFullscreen();
  };

  function fill(data) {
    const screw = data.task.startsWith('screw.');
    moments = [];
    tools = [];
    toolLabels = {};
    events.replaceChildren(new Option('Jump to pickup or peak load in 3D…',''));
    events.options[0].disabled = true;
    contacts.replaceChildren();
    for (const [id, tool] of Object.entries(data.tools)) {
      const rows = new Map(tool.timeline.map(row => [row.time_s, row]));
      const group = el('optgroup');
      group.label = tool.model;
      function addEvent(type, label, row, value) {
        if (!row || !value) return;
        rows.set(row.time_s,row);
        const text = label+' · '+newtons(value)+' · '+measure.format(row.time_s)+' s';
        group.append(new Option(text,moments.length));
        moments.push({type, tool:id, time_s:row.time_s, value});
      }
      for (const [type,label,property] of loads) {
        addEvent(type, label, tool[type], tool[type]?.[property]);
      }
      for (const [part,row] of Object.entries(tool.sample_pickup || {})) {
        const name = samples[part] || part;
        addEvent('lift', 'Jaw grip · '+name+' up ≥10 mm', row, row.opposed_N);
      }
      if (!rows.size) continue;
      if (group.children.length) events.append(group);
      toolLabels[id] = tool.model;
      const {card,show} = contactCard(tool,screw);
      const variant = (screw ? 'screw_' : '') + tool.kind;
      tools.push({id,variant,card,show,rows:[...rows.values()].sort((a,b)=>a.time_s-b.time_s)});
      contacts.append(card);
    }
    events.selectedIndex = 0;
    events.hidden = !moments.length;
    legend.hidden = !tools.length;
    const tapers = tools.some(tool=>tool.rows[0]?.taper_N);
    legend.textContent = 'Hand load sums contact normal forces. Pinch is the weaker inward force on the two leaves. ' +
      'Jaw grip is the weaker opposing force on one object. Timed events show 100 ms means.' +
      (tapers ? ' Jaw forces include the tip and tapered faces.' : '') +
      (tapers && data.task==='tweezer.transfer' ? ' The pickup goal requires both tips.' : '');
    state.hidden = false;
    state.textContent = tools.length ? 'No hand or sample load at this time.' :
                                       'No hand or sample load on tweezers during this attempt.';
    download.hidden = false;
    download.href = path;
  }

  function firstGrab() {
    if (!current) return null;
    const pickups = moments.filter(row=>row.type==='pickup');
    return pickups.sort((a,b)=>a.time_s-b.time_s)[0] ||
      moments.filter(row=>row.type==='peak_normal').sort((a,b)=>b.value-a.value)[0] || null;
  }

  function show(time) {
    if (container.hidden || !tools.length) return;
    let active = false;
    for (const tool of tools) {
      if (tool.show(nearest(tool.rows,time))) active=true;
    }
    state.hidden = active;
  }

  async function load(url) {
    current = url;
    container.hidden = !url;
    if (!url || url === path) return;
    path = null;
    moments = [];
    tools = [];
    toolLabels = {};
    events.hidden = legend.hidden = download.hidden = true;
    contacts.replaceChildren();
    state.hidden = false;
    state.textContent = 'Loading simulated contact forces…';
    try {
      if (cached?.url !== url) cached = {url, result:json(url)};
      const data = await cached.result;
      if (current !== url) return;
      path = url;
      fill(data);
    } catch (error) {
      if (current !== url) return;
      cached = path = null;
      state.textContent = 'Could not load contact measurements. ' + error.message;
    }
  }
  return {load, show, firstGrab, get toolLabels() {return current ? toolLabels : {};}};
}
