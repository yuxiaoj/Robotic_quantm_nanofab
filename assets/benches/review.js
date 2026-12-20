const el = id => document.getElementById(id);
const files = 'https://github.com/yuxiaoj/Robotic_quantm_nanofab/releases/download/lab-benches-2/';
const source = './benches/';
const labels = {
  lab_pen: 'Lab pen', sample_box: 'Sample box', hex_driver: 'Hex driver',
  inspection_loupe: 'Loupe', quartz_stock: 'Quartz jar'
};
const sideTest = {door: 'inspection_loupe', etcher_2: 'quartz_stock'};
const descriptions = {
  beaker: 'A vial rack, covered flask and syringe sit behind the working area. The pen, box and driver at the front are the three objects used for the Sharpa grasp tests.',
  mirror: 'A sliding caliper, lens mount, alignment card and two filter paddles share the drilled plate. Scuff marks interrupt the reflections from the mounting surface.',
  wafer: 'Individual wafer carriers, a loupe and a sliding caliper surround the loading station.',
  squeeze: 'The syringe plunger can slide. Each vial sits separately in the rack, beside the covered flask, timer and spare filters.',
  door: 'Sample carriers, a sliding caliper, an inspection loupe and swabs sit beside the chamber.',
  lid: 'The vial rack has open walls. Its three sample bottles move independently of the rack and the nearby caliper.',
  spin: 'The coater has a rack of vials, spare filters, a syringe with a sliding plunger and a timer.',
  mla: 'The wafer, shipper and lid move separately. A loading guide, stop, chip case and target jar fill out the work area.',
  etcher_2: 'The wafer and carrier lid lift off separately. A loading pick, witness slips and quartz jar sit by the chamber.',
  sink_1: 'The utility tote holds two loose packs. Open cups, stock jars, a dispenser and a timer occupy the rinse area.',
  sink_2: 'Open cups, foil-covered pots and sample jars flank the waste funnels. The steel rinse tray follows the taller profile in the MSINK18 photos.',
  multi_hotplate: 'A sample lifter, separable coupon and carrier, stock jars and bake cards occupy the utility worktop.',
  table: 'Loose filter paddles, a lens mount, a caliper and an alignment card sit among the optics. The cryostat and bolted hardware stay in place.'
};

function node(tag, text) {
  const n = document.createElement(tag);
  n.textContent = text;
  return n;
}
function link(label, href) {
  const a = node('a', label);
  a.href = href;
  return a;
}
function mark(a, selected) {
  if (selected) a.setAttribute('aria-current', 'true');
  else a.removeAttribute('aria-current');
}
function fact(label, value) {
  el('facts').append(node('dt', label), node('dd', String(value)));
}
function detail(summary, text) {
  const box = document.createElement('details');
  box.append(node('summary', summary), node('p', text));
  el('details').append(box);
  return box;
}
function table(box, titles, rows) {
  const grid = document.createElement('table');
  const first = grid.createTHead().insertRow();
  first.append(...titles.map(v => node('th', v)));
  const body = grid.createTBody();
  for (const row of rows) {
    const tr = body.insertRow();
    for (const value of row) tr.insertCell().append(value);
  }
  box.append(grid);
}
function download(model) {
  el('files').append(link('Blender', files + model + '.blend'),
    link('MuJoCo', files + model + '.zip'), link('Python runner', files + 'room-runner.zip'));
}
function tabs(prefix, options, selected) {
  for (const [id, title] of Object.entries(options)) {
    const a = link(title, '#' + prefix + '/' + id);
    mark(a, id === selected);
    el('views').append(a);
  }
}
function image(path, name) {
  el('current').alt = name;
  el('current').src = path;
  el('full').href = path;
}
function readable(name) {
  return name[0].toUpperCase() + name.slice(1).replaceAll('_', ' ');
}
function split() {
  const pct = el('divide').value;
  el('comparison').style.setProperty('--cut', pct + '%');
  document.querySelector('.old').hidden = pct < 16;
  document.querySelector('.new').hidden = pct > 84;
}
el('divide').oninput = split;
el('station').onchange = event => { location.hash = event.target.value; };

function identifyItems(room, view, highlighted) {
  const toggle = el('identify');
  const select = el('item');
  const overlay = el('overlay');
  const context = overlay.getContext('2d');
  const mask = new Image();
  if (highlighted) toggle.checked = true;
  function paint(ids) {
    const choice = Number(select.value);
    const w = overlay.width;
    const buffer = context.createImageData(w,overlay.height);
    const rgba = buffer.data;
    for (let i = 0; i < ids.length; i++) {
      const id = ids[i];
      if (!id) continue;
      const selected = choice === id;
      const edge = ids[i-2]!==id || ids[i+2]!==id || ids[i-2*w]!==id || ids[i+2*w]!==id;
      const k = i*4;
      rgba[k] = selected ? 253 : 8;
      rgba[k+1] = selected ? 188 : 182;
      rgba[k+2] = selected ? 30 : 171;
      rgba[k+3] = edge ? 248 : selected ? 112 : 62;
    }
    context.putImageData(buffer,0,0);
    const body = room.bodies[choice-1];
    el('item-measurement').textContent = body
      ? body.mass_g + ' g · ' + body.rise_mm.toFixed(2) + ' mm rise under ' + body.applied_N.toFixed(2) + ' N'
      : 'Select a highlighted object to see its measured response.';
    const contact = el('item-contact');
    contact.hidden = !body;
    if (body) {
      const gripTested = (room.scene === 'beaker' && Object.hasOwn(labels, body.name))
        || body.name === sideTest[room.scene];
      contact.replaceChildren();
      if (body.docks_in_range.length) {
        contact.append('Closer stand ', node('code', '--dock ' + body.docks_in_range[0]), ' · ');
      }
      contact.append(gripTested ? link('Watch this grasp', '#grasps/' + body.name) : 'Grasp untested');
    }
  }
  function toggleOverlay() {
    const active = toggle.checked;
    el('caption').hidden = active;
    overlay.hidden = !active || !mask.complete || !mask.naturalWidth;
    select.parentElement.hidden = overlay.hidden;
    if (active && !mask.src) mask.src = source + room.scene + '-' + view + '-mask.png';
  }
  toggle.onchange = toggleOverlay;
  mask.onload = () => {
    if (toggle.onchange !== toggleOverlay) return;
    overlay.width = mask.naturalWidth;
    overlay.height = mask.naturalHeight;
    context.drawImage(mask,0,0);
    const rgba = context.getImageData(0,0,overlay.width,overlay.height).data;
    const ids = new Uint8Array(rgba.length/4);
    for (let i=0; i<ids.length; i++) ids[i] = rgba[i*4];
    const visible = new Set(ids);
    select.replaceChildren(new Option('All visible additions','0'));
    room.bodies.forEach((body,i) => {
      if (visible.has(i+1)) {
        select.append(new Option(readable(body.name), i+1, false, body.name === highlighted));
      }
    });
    select.onchange = () => paint(ids);
    overlay.onclick = event => {
      const rect = overlay.getBoundingClientRect();
      const x = Math.floor((event.clientX-rect.left)*overlay.width/rect.width);
      const y = Math.floor((event.clientY-rect.top)*overlay.height/rect.height);
      select.value = ids[y*overlay.width+x] || 0;
      paint(ids);
    };
    paint(ids);
    toggleOverlay();
  };
  mask.onerror = () => {
    if (toggle.onchange !== toggleOverlay) return;
    toggle.checked = false;
    el('notice').textContent = 'Object highlights could not load. All items are listed in Object measurements.';
    mask.removeAttribute('src');
    toggleOverlay();
  };
  toggleOverlay();
}

function equipmentList(room) {
  const panel = detail('Other movable equipment · ' + room.equipment.length,
    'Choose an existing item to see its mass and stand options. These are distance checks. Obstacles, cables and joint limits can prevent a grasp.');
  const select = node('select', '');
  select.setAttribute('aria-label', 'Other movable equipment');
  const result = node('p', '');
  result.setAttribute('aria-live', 'polite');
  const groups = [node('optgroup', ''), node('optgroup', '')];
  groups[0].label = 'Loose';
  groups[1].label = 'Cable attached';
  const byName = [...room.equipment].sort((a,b) => a.name.localeCompare(b.name, 'en', {numeric:true}));
  byName.forEach((item, i) => {
    groups[Number(item.cabled)].append(new Option(readable(item.name), i));
  });
  select.append(...groups);
  select.onchange = () => {
    const item = byName[select.value];
    const mass = item.mass_g < 1000 ? item.mass_g + ' g' : Number((item.mass_g/1000).toFixed(3)) + ' kg';
    const support = item.cabled ? 'Cable attached' : 'Loose';
    const options = item.stands.length
      ? 'Inside the reach bound at ' + item.stands.join(', ') + '.'
      : 'Beyond both arms at every tested stand.';
    result.replaceChildren(mass + ' · ' + support, document.createElement('br'), options);
  };
  panel.append(select, result);
  select.onchange();
}

function roomView(r, view, highlighted) {
  const id = r.scene;
  const views = {working: 'Bench', worktop: 'Detail'};
  if (id === 'sink_1') views.wet_tools = 'Rinse area';
  if (['beaker','wafer'].includes(id)) views.tools = 'Side bench';
  if (id === 'multi_hotplate') views.room = 'Shelves';
  if (['door','spin','sink_2'].includes(id)) views.overview = 'Wide';
  views.compare = 'Compare';
  if (!Object.hasOwn(views, view)) view = 'working';
  el('name').textContent = r.title;
  el('station').value = id;
  el('room-link').href = '#' + id;
  for (const a of el('rooms').children) mark(a, a.hash === '#' + id);
  tabs(id, views, view);
  const compare = view === 'compare';
  el('highlight').hidden = compare;
  if (!compare) identifyItems(r,view,highlighted);
  if (compare) {
    el('comparison').hidden = false;
    el('before').src = source + id + '-earlier.webp';
    el('divide').value = 50;
    split();
  }
  image(source + id + '-' + (compare ? 'overview' : view) + '.webp', r.title + ' · ' + views[view]);
  el('caption').textContent = compare ? 'Drag the divider to compare the same camera angle.' :
    'Blender Cycles · settled MuJoCo poses';
  el('section-title').textContent = 'On the bench';
  el('description').textContent = descriptions[id];
  fact('New loose objects', r.bodies.length);
  if (r.joints.length) fact('New sliding joint', readable(r.joints[0]));
  fact('Flexible leads in room', r.cables);
  fact('Reference checks passed', r.tasks.filter(t => t.success).length + ' / ' + r.tasks.length);
  download(id);
  const box = detail('Object measurements',
    'Select an item to find it in the best view. Rise is the change in height under an upward force of three times its weight for 25 ms. A loaded rack carries its contents.');
  table(box, ['Item', 'Mass (g)', 'Rise (mm)'], r.bodies.map(b => {
    const name = link(readable(b.name), '#' + id + '/' + b.best_view + '/' + b.name);
    name.onclick = () => {
      if (name.hash === location.hash) identifyItems(r, view, b.name);
      el('views').scrollIntoView({block:'start'});
    };
    return [name, String(b.mass_g), b.rise_mm.toFixed(2)];
  }));
  for (const slide of r.slide_checks) {
    box.append(node('p', readable(slide.name) + ' moved ' + slide.travel_mm.toFixed(2) +
      ' mm under an axial force of ' + slide.force_N + ' N for ' + slide.duration_s * 1000 + ' ms.'));
  }
  const results = detail('Task checks',
    'Seed 0. Fixtures exercise instrument controls. Item references use scripted handling. The Sink 1 pour replays earlier EOS-alpha commands. Agent scores on the results page use the first furnished rooms.');
  table(results, ['Task ID', 'Controller', 'Result'], r.tasks.map(t =>
    [t.task, t.kind, t.success ? 'Pass' : 'Fail']));
  if (r.replays.length) {
    const passes = r.replays.filter(row => row.success).length;
    const replay = detail('Robot command replays · ' + passes + ' / ' + r.replays.length,
      'These commands come from the passing attempt of each successful trial in the earlier room. The revised simulation runs them once, without new observations or replanning.');
    table(replay, ['Task ID', 'Source', 'Result'], r.replays.map(row => [
      row.task, row.model === 'eos-alpha' ? 'EOS-alpha' : 'Fable 5.2', row.success ? 'Pass' : 'Fail']));
    if (r.wand_comparison) {
      const {earlier, revised, difference_mm} = r.wand_comparison;
      replay.append(node('p', 'The vacuum wand missed the wafer. At ' + revised.time_s +
        ' s, the button was pressed in both models. The cup face was ' + difference_mm.toFixed(1) +
        ' mm from its earlier position, and cup contact force fell from ' +
        earlier.cup_contact_N.toFixed(2) + ' N to ' + revised.cup_contact_N + ' N.'));
      replay.open = true;
    }
  }
  const reach = detail('Robot contact and reach',
    'In separate copies of the scene, every new collision shape registered contact with each of the ten Sharpa pads. The sliding friction coefficient at the pads was 1.0.');
  const outside = r.bodies.filter(b => b.outside_both).length;
  reach.append(node('p', outside + ' of ' + r.bodies.length +
    ' new items start farther than 868 mm from both shoulders. This distance bounds the reach of either arm. Joint limits and obstacles can also prevent a grasp at shorter distances.'));
  if (r.docks.length) {
    const closer = r.bodies.filter(b => b.docks_in_range.length).length;
    reach.append(node('p', 'Alternate stands bring ' + closer +
      ' of those items inside the distance bound. Select an item to find a closer stand. To open a stand in free play, run'));
    reach.append(node('code', 'python -m rooms view ' + id + ' --profile yam7-sharpa --dock ' + r.docks[0]));
    if (r.docks.length > 1) reach.append(node('p', 'Available stands · ' + r.docks.join(', ')));
  }
  if (sideTest[id]) {
    const item = sideTest[id];
    reach.append(link('Watch the ' + labels[item].toLowerCase() + ' pickup', '#grasps/' + item));
  }
  equipmentList(r);
  const limits = detail('Physics and model limits',
    'Loose items have collision shapes, gravity and friction. Cables bend and can constrain connected devices. Bolted hardware stays fixed. Labels, surface marks and timer readings are visual details.');
  limits.append(node('p', 'Dimensions, masses, friction and off-camera arrangements are estimates. Simple shapes approximate the contact surfaces. Capped supply jars move as units. Loose optics can block the beam.'));
  limits.append(node('p', 'In MuJoCo, load the room/snapshot keyframe. The Python runner adds the task logic and dual arms. Use --scatter --seed 11 to vary the placement of loose tools.'));
  el('details').append(link('Measurements for this room (JSON)', source + id + '.json'));
  el('related').textContent = id === 'beaker' ? 'Inspect the three robot grasps' : 'Earlier room and robot recordings';
  el('related').href = id === 'beaker' ? '#grasps' : './rooms.html#' + id + '/overview';
}

const mm = metres => (1000 * metres).toFixed(2) + ' mm';
function graspView(trials, item) {
  if (!Object.hasOwn(labels, item)) item = 'lab_pen';
  const test = trials[item], hold = test.hold, drop = hold.comparison.drop_m;
  const scene = test.scene || 'beaker';
  const stations = {beaker:'007', door:'011', etcher_2:'017'};
  el('name').textContent = stations[scene] + ' · Sharpa grasp tests';
  el('room-link').href = '#' + scene;
  el('grasp-link').href = '#grasps/' + item;
  tabs('grasps', labels, item);
  const poster = source + item + '.webp';
  const movie = el('movie');
  movie.poster = poster;
  movie.src = source + item + '.mp4';
  movie.setAttribute('aria-label', labels[item] + ' pickup and placement');
  el('full').href = poster;
  el('caption').textContent = 'YAM-7 Duo · scripted motions in the full room';
  el('section-title').textContent = labels[item];
  const movement = {
    beaker: 'The right hand lifts the object from the wet deck and sets it back in its starting spot.',
    door: 'From the side cart at the plasma chamber, the right hand lifts a 58 g inspection loupe and aims to set it down 30 mm farther back.',
    etcher_2: 'At the X3 loading bench, the right hand picks up a 76 g quartz sample jar and aims to set it down 30 mm farther back.'
  };
  el('description').textContent = movement[scene] + ' Only the thumb, index and middle pads support it during the hold.';
  fact('Minimum clearance', mm(hold.min_clearance_m));
  fact('Travel toward rear', mm(test.held_displacement_m[1]));
  fact('Hold', hold.duration_s.toFixed(2) + ' s');
  fact(test.dock ? 'Placement error' : 'Return error', mm(test.placement_error_m));
  if (test.dock) {
    const wide = link('View both arms', source + item + '-station.webp');
    wide.target = '_blank';
    wide.rel = 'noopener';
    wide.className = 'primary';
    el('files').append(wide);
    download(scene + '-' + test.dock);
  } else {
    const live = link('Try live physics', './benches/live/#' + item);
    live.className = 'primary';
    el('files').append(live);
    download('beaker-robot');
  }
  const control = drop.normal_grip >= 0 ? 'fell ' + mm(drop.normal_grip) : 'rose ' + mm(-drop.normal_grip);
  const grip = detail('What happens with less friction?',
    'Two copies of the held state kept the same actuator inputs for 0.24 s. The object ' +
    control + ' with ordinary grip and fell ' + mm(drop.frictionless_pads) +
    ' with only forces perpendicular to the contact surfaces.');
  if (test.impact_times_s) {
    const [rim, flush] = test.impact_times_s;
    grip.append(node('p', 'The cap overhangs the glass by 1 mm. The rim briefly caught on the pads. ' +
      'With friction off, the jar hit the bench after ' + rim.toFixed(3) + ' s. ' +
      'Making the cap flush with the glass reduced that delay to ' + flush.toFixed(3) + ' s.'));
  }
  grip.append(node('p', 'For three sliding friction coefficients (μ), we kept the same motor inputs for another 1.2 s from the end of the hold. Drop measures how far the center of mass sank. A negative value means it rose.'));
  table(grip, ['Sliding μ', 'Drop', 'Hit bench'], test.lower_friction.map(row =>
    [row.mu.toFixed(1), row.drop_mm.toFixed(2) + ' mm',
      row.deck_s === null ? 'No' : row.deck_s.toFixed(3) + ' s']));
  grip.append(link('Friction measurements (JSON)', source + 'friction.json'));
  const info = detail('Contact forces and assumptions',
    'The check sampled support every millisecond. The object has a free joint throughout. Mass and friction are estimates.');
  table(info, ['Pad', 'Mean force (N)', 'Sliding μ'], Object.entries(hold.mean_normal_N).map(([pad,value]) =>
    [readable(pad.slice(10)), value.toFixed(2), hold.comparison.sliding_friction[pad].toFixed(2)]));
  info.append(node('p', test.dock
    ? 'This object starts beyond both hands from the default position. The trial starts at the ' + test.dock +
      ' stand. The measurements come from a repeat of the motion in the recording.'
    : 'The pen and driver have flat sides. The box is rigid and closed. In the browser demo the right arm operates on a reduced bench with fixed beakers.'));
  info.append(node('p', 'Load room/snapshot to restore the robot pose. To reproduce this grasp with the Python runner, use'));
  info.append(node('code', 'python -m rooms.bench_grasps ' + item));
  info.append(link('Grasp measurements (JSON)', source + (test.dock ? item : 'grasps') + '.json'));
  if (test.shifted) {
    const offsets = detail('What if the object starts 5 mm away?',
      'The arm repeated the same motions from four shifted starts. Directions are from the robot’s viewpoint. A hold requires 1.2 s of three-pad support at least 50 mm above the deck. The object must be released within 5 mm of the shifted start.');
    table(offsets, ['Shift', 'Hold', 'Error', 'Result'], test.shifted.map(row => {
      const [x,y] = row.offset;
      const direction = x ? (x < 0 ? 'Left' : 'Right') : (y < 0 ? 'Near' : 'Far');
      return [direction, row.held ? 'Pass' : 'Fail',
        mm(row.error_m), row.success ? 'Pass' : 'Fail'];
    }));
    offsets.append(link('Shifted starts and results (JSON)', source + 'offsets.json'));
  }
  el('related').textContent = 'Inspect the whole room';
  el('related').href = '#' + scene;
}

function initialize({rooms, trials}) {
  for (const room of rooms) {
    el('station').append(new Option(room.title, room.scene));
    const card = link('', '#' + room.scene);
    const thumb = document.createElement('img');
    thumb.alt = '';
    thumb.loading = 'lazy';
    thumb.src = source + room.scene + '-thumb.webp';
    card.append(thumb, node('span', room.title));
    card.onclick = () => window.scrollTo(0,0);
    el('rooms').append(card);
  }
  function show() {
    const [id, view, item] = location.hash.slice(1).split('/');
    const grasp = id === 'grasps';
    mark(el('room-link'), !grasp);
    mark(el('grasp-link'), grasp);
    for (const box of ['views','facts','files','details','notice']) el(box).replaceChildren();
    el('movie').pause();
    el('movie').hidden = !grasp;
    el('current').hidden = grasp;
    el('comparison').hidden = true;
    el('identify').onchange = null;
    el('overlay').hidden = true;
    el('item').parentElement.hidden = true;
    el('caption').hidden = false;
    el('highlight').hidden = true;
    el('station').hidden = grasp;
    el('rooms').hidden = grasp;
    if (grasp) graspView(trials, view);
    else roomView(rooms.find(r => r.scene === id) || rooms.find(r => r.scene === 'mirror'), view, item);
  }
  el('movie').onerror = () => el('notice').replaceChildren(link('Download recording', el('movie').src));
  addEventListener('hashchange', show);
  show();
}

try {
  const response = await fetch(source + 'catalog.json');
  if (!response.ok) throw Error(response.status);
  initialize(await response.json());
} catch (error) {
  el('notice').replaceChildren(link('Reload the room catalog', './benches.html'));
  console.error(error);
}
