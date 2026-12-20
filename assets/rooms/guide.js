const element = id => document.getElementById(id);
function make(tag, text, className) {
  const item = document.createElement(tag);
  if (text) item.textContent = text;
  if (className) item.className = className;
  return item;
}
function link(label, href) {
  const a = make('a', label);
  a.href = href;
  return a;
}

const descriptions = {
  beaker: 'Place a full beaker or empty it slowly into a second vessel. Sink 1 has a separate partial-pour goal.',
  mirror: 'Two adjusters steer the laser spot on a target card. The Newport table below has its own optical path.',
  wafer: 'Move a 150 mm wafer with tweezers or a vacuum wand, or seat a loaded cassette.',
  squeeze: 'Deliver one drop with a bottle or pipette, or squeeze 25 mL from a wash bottle.',
  door: 'Release the latch and open the cabinet door. Instrument 011 also has a clamshell model.',
  lid: 'Lift the sealed clamshell lid and control its speed at the stop.',
  spin: 'Two mechanical goals cover the lid and keyed chuck. The coating workflow adds chip handling, a vacuum button and resist dosing.',
  fridge: 'Fasten the sample box on the dilution insert and connect its coaxial line.',
  lockin: 'Engage and release a BNC bayonet on the amplifier.',
  sma: 'Thread the connector onto the patch panel and tighten it with a torque wrench.',
  mla: 'Four control goals carry over. The rebuilt station adds loading, unloading and reseating a loose chip with tweezers.',
  etcher_2: 'Operate the chamber hood and lid, cycle the vacuum and focus the sample microscope.',
  sink_1: 'Four bench controls plus two liquid goals. Fill to the blue line with the DI nozzle, or pour between beakers leaving 100 ± 5 mL.',
  sink_2: 'Four bench controls plus DI filling, wet etching and development. The chip workflows use a pull cap, two dippers, a rinse, nitrogen drying and waste collection.',
  multi_hotplate: 'Two temperature goals. The original pickup used a sliding stage. The rebuilt pickup requires lifting and returning a chip with tweezers.',
  steel: 'Lift and return a chip using a loose pair of steel tweezers.',
  soft: 'Repeat the chip pickup with soft tips.',
  table: 'New photo-based Newport table with an OptiCool cryostat. Adjust the 532 nm beam at the camera and sample, or balance detector power.'
};
const names = {
  'beaker.place': 'Place a filled beaker', 'beaker.pour': 'Pour the full volume',
  'mirror.center': 'Center the laser spot', 'mirror.steer': 'Steer to the target',
  'wafer.tweezer_transfer': 'Transfer with tweezers', 'wafer.wand_transfer': 'Transfer with the vacuum wand',
  'wafer.cassette_load': 'Seat the loaded cassette',
  'squeeze.eyedrop_place': 'Dispense one drop from the bottle', 'squeeze.pipette_place': 'Dispense one drop from the pipette',
  'squeeze.wash_aim': 'Measure 25 mL from the wash bottle',
  'door.open': 'Unlatch and open the door', 'lid.open': 'Open the chamber lid',
  'spin.lid_open': 'Remove the lid', 'spin.chuck_mount': 'Seat the keyed chuck',
  'spin.coat': 'Spin-coat with 25 µL of resist at 3,000 rpm for 30 s',
  'mla.load': 'Load the chip for writing', 'mla.unload': 'Unload the chip', 'mla.recover': 'Reseat a loose chip',
  'mla.position': 'Move to the write position', 'mla.access': 'Open the loading bay',
  'mla.vacuum': 'Secure the chip under vacuum', 'mla.stop': 'Test the emergency stop',
  'etcher_2.open': 'Open the chamber', 'etcher_2.close': 'Close the chamber',
  'etcher_2.inspect': 'Focus and center the sample', 'etcher_2.pump': 'Cycle the vacuum',
  'sink_1.uncover': 'Uncover the bath', 'sink_2.open': 'Open the left waste funnel',
  'sink_1.partial_pour': 'Pour until 100 ± 5 mL remains',
  'sink_2.etch': 'Etch in 10% phosphoric acid for 60 s',
  'sink_2.develop': 'Develop in 1× solution for 60 s',
  'multi_hotplate.adjust': 'Set one hotplate', 'multi_hotplate.pair': 'Set two hotplates',
  'multi_hotplate.pickup': 'Lift and return the chip',
  'table.center': 'Center the beam at both planes', 'table.balance': 'Balance the two powers at 50:50'
};
for (const sink of ['sink_1','sink_2']) {
  names[sink + '.fill'] = 'Fill the beaker to the blue line';
  names[sink + '.swivel'] = 'Align the rinse spout';
  names[sink + '.water'] = 'Rinse the basin';
  names[sink + '.gas'] = 'Use the nitrogen nozzle';
}

const grouped = {
  shared: ['Shared goals', 'Twelve original stations gained workspaces, loose tools and flexible cables.', 'mirror-overview'],
  lab: ['Cleanroom additions', 'Load, unload or reseat an MLA chip. Fill a beaker at either sink.', 'mla-stage'],
  process: ['Process goals', 'Partial pour at Sink 1, etch and develop at MSINK18, and spin-coat at 012.', 'sink_2-sink_2.etch-treatment'],
  optics: ['New optics goals', 'Center the beam and balance detector power at the Newport table.', 'table-overview'],
  standalone: ['Standalone only']
};
function category(task) {
  if (task in prior.extras) return 'standalone';
  if (task.startsWith('table.')) return 'optics';
  if (prior.results[task]?.some(r => r.cohort === 'workflows')) return 'process';
  if (['mla.load','mla.unload','mla.recover','sink_1.fill','sink_2.fill'].includes(task)) return 'lab';
  return 'shared';
}
function viewer(station, selection='overview') {
  return './rooms.html#' + station.id + '/' + selection;
}
const runner = scenes[0].files.find(item => item.profile === 'tasks').file;
const modelRoot = new URL('./', runner);
element('runner').href = runner;
function modelLinks(row, key) {
  row.append(link('Blender ↓', new URL(key + '.blend', modelRoot)),
             link('MuJoCo ↓', new URL(key + '.zip', modelRoot)));
}
modelLinks(element('tool-links'), 'tool-choice');

const stations = scenes.map(room => ({
  id: room.id, title: room.title, room, live: room.instrument,
  image: room.images[0].thumb, tasks: Object.keys(room.tasks)
}));
for (const [task, extra] of Object.entries(prior.extras)) {
  names[task] = extra.title;
  const id = task.split('.')[0];
  let station = stations.find(s => s.id === id);
  if (!station) {
    const tool = id === 'soft' || id === 'steel';
    station = {id, title: extra.station, tasks: [],
               image: tool ? 'rooms/' + id + '.webp' : id + '/card.jpg'};
    if (tool) station.title = id === 'soft' ? '021 · Soft-tip tweezers' : '021 · Steel tweezers';
    else station.live = '../?scene=' + id;
    stations.push(station);
  }
  station.tasks.push(task);
}
stations.sort((a,b) => a.title.localeCompare(b.title));
const allTasks = stations.flatMap(s => s.tasks);

function matches(station, task, search) {
  return [station.title, task, names[task]].join(' ').toLowerCase().includes(search.trim().toLowerCase());
}
function picture(path) {
  const image = make('img');
  image.alt = '';
  image.loading = 'lazy';
  image.decoding = 'async';
  image.src = path;
  return image;
}
const filter = element('filter');
const search = element('search');
for (const [key, [title, info, image]] of Object.entries(grouped)) {
  const count = allTasks.filter(task => category(task) === key).length;
  filter.append(new Option(title + ' (' + count + ')', key));
  if (!image) continue;
  const button = make('button', '', 'group');
  button.dataset.key = key;
  const cover = picture('./rooms/lab-scenes-1/' + image + '.webp');
  cover.loading = 'eager';
  button.append(cover, make('strong', count + ' ' + title.toLowerCase()), make('span', info));
  button.onclick = () => {
    filter.value = filter.value === key ? '' : key;
    search.value = '';
    directory();
    element('browse').scrollIntoView();
    filter.focus({preventScroll:true});
  };
  element('groups').append(button);
}
function stationCard(station, tasks, expanded) {
  const article = make('article', '', 'station');
  const info = make('div', '', 'description');
  const actions = make('div', '', 'links');
  if (station.room) {
    actions.append(link('Revised room', './benches.html#' + station.id),
                   link('Earlier room', viewer(station)), link('Earlier files', viewer(station,'files')));
  } else {
    modelLinks(actions, station.id);
  }
  if (station.live) actions.append(link('Live instrument', station.live));
  if (station.room && station.live) actions.append(link('Compare renders', viewer(station,'compare')));
  info.append(make('h3', station.title), make('p', descriptions[station.id]), actions);
  const toggle = make('button', tasks.length + (tasks.length === 1 ? ' goal' : ' goals'), 'expander');
  const list = make('ul', '', 'goals');
  list.id = 'goals-' + station.id;
  list.hidden = !expanded;
  toggle.setAttribute('aria-expanded', expanded);
  toggle.setAttribute('aria-controls', list.id);
  toggle.setAttribute('aria-label', toggle.textContent + ' for ' + station.title);
  toggle.onclick = () => {
    list.hidden = !list.hidden;
    toggle.setAttribute('aria-expanded', !list.hidden);
  };
  const row = make('div', '', 'station-row');
  row.append(picture(station.image), info, toggle);
  for (const task of tasks) {
    const item = make('li');
    const name = make('div', names[task]);
    const caption = make('small', grouped[category(task)][0] + ' · ');
    caption.append(make('code',task));
    name.append(caption);
    const links = make('div', '', 'links');
    if (station.room) {
      links.append(link('Prompt & trials', viewer(station, 'tasks/' + task)));
      if (station.room.films.some(film => film.id === task && film.title.startsWith('Item reference')))
        links.append(link('Item demo', viewer(station, task)));
    }
    links.append(link('Scores', '#results/' + task));
    item.append(name, links);
    list.append(item);
  }
  article.append(row, list);
  return article;
}
function directory() {
  const list = element('stations');
  list.replaceChildren();
  let total = 0;
  for (const button of element('groups').children)
    button.setAttribute('aria-pressed', button.dataset.key === filter.value);
  for (const station of stations) {
    const tasks = station.tasks.filter(t => (!filter.value || category(t) === filter.value) && matches(station,t,search.value));
    if (!tasks.length) continue;
    list.append(stationCard(station, tasks, Boolean(filter.value || search.value)));
    total += tasks.length;
  }
  element('count').textContent = total === allTasks.length
    ? '51 distinct YAM-7 Duo goals · 44 in furnished rooms and 7 on standalone benches only'
    : total + (total === 1 ? ' matching goal' : ' matching goals');
}
filter.onchange = search.oninput = directory;
directory();

const agent = element('agent');
const round = element('round');
const details = element('record');
for (const entry of Object.values(prior.cohorts)) {
  const paragraph = make('p', entry.protocol + ' ');
  if (entry.url) paragraph.append(link('Earlier recordings →', entry.url));
  element('protocols').append(make('h3', entry.title), paragraph);
}

function trials(station, task) {
  const bench = agent.value === 'EOS-alpha' ? round.value : 'r7';
  const earlier = prior.results[task]?.find(r => r.agent === agent.value &&
    [bench, 'cleanroom', 'workflows'].includes(r.cohort));
  const recordings = station.room?.results[task].filter(r => r.agent === agent.value) || [];
  const scored = recordings.find(r => r.status !== 'interrupted');
  return {station, task, earlier, scored, recordings};
}
const passed = result => result?.status === 'passed';
const firstPass = row => passed(row.scored) && row.scored.attempts === 1;
function label(result) {
  if (!result) return '—';
  return result.status[0].toUpperCase() + result.status.slice(1);
}
function trialDetails(row) {
  const {station, task, earlier, recordings} = row;
  element('goal-title').textContent = names[task];
  const area = element('goal-data');
  area.replaceChildren(make('code', task + ' · ' + agent.value));
  if (station.room) area.append(make('p', station.room.tasks[task]));
  if (earlier) {
    area.append(make('h3', 'Earlier · ' + earlier.source + ' · ' + label(earlier)),
                make('p', earlier.summary));
    if (earlier.url) area.append(link('Earlier recording →', earlier.url));
  } else {
    area.append(make('p', 'No earlier trial for this agent.'));
  }
  for (const item of recordings) {
    area.append(make('h3', 'Furnished room · ' + label(item)), make('p', item.summary));
    const actions = make('div', '', 'links');
    if (item.film) actions.append(link('Watch attempt', viewer(station, item.film)));
    if (item.cameras) actions.append(link('Robot views', viewer(station, item.cameras)));
    actions.append(link('Measured result', item.file));
    area.append(actions);
  }
  if (station.room) {
    if (!recordings.length) area.append(make('p', 'Untested in the furnished room.'));
    const footer = make('p');
    footer.append(link('Room goal, prompt & attempt history →', viewer(station, 'tasks/' + task)));
    area.append(footer);
  } else {
    area.append(make('p', 'Standalone bench only.'));
    const files = make('div', '', 'links');
    modelLinks(files, station.id);
    area.append(files);
  }
  details.showModal();
  details.scrollTop = 0;
}
function heading(row, text) {
  const th = make('th', text);
  th.scope = 'row';
  row.append(th);
  return th;
}
function totalsRow(title, goals) {
  const row = element('totals').insertRow();
  heading(row, title);
  for (const check of [g => passed(g.earlier), firstPass, g => passed(g.scored)]) {
    const n = goals.filter(check).length;
    const cell = row.insertCell();
    cell.textContent = n + '/' + goals.length;
    if (title === 'Total') cell.append(make('small', (100*n/goals.length).toFixed(1) + '%'));
  }
}
function summary(rows) {
  const current = rows.filter(row => row.scored);
  const matched = current.filter(row => row.earlier);
  const count = current.filter(row => passed(row.scored)).length;
  const coverage = element('coverage');
  coverage.textContent = agent.value + ' passed ' + count + ' of ' + current.length + ' scored room goals. ';
  if (agent.value === 'Fable 5.2') {
    coverage.append('Four more trials hit the API credit limit and 37 goals were untested. Only the Sink 1 partial pour was scored in both settings.');
  } else {
    coverage.append('Thirteen trials timed out. The two Newport goals and the MLA emergency stop have room scores only.');
  }
  element('totals').replaceChildren();
  for (const [ids,title] of [
    [['r10','r7'],'007–012 · Instrument goals'],
    [['cleanroom'],'016–020 · Nanolab goals'],
    [['workflows'],'Process goals']
  ]) {
    const goals = matched.filter(row => ids.includes(row.earlier.cohort));
    if (goals.length) totalsRow(title, goals);
  }
  totalsRow('Total', matched);
}
function statusCell(row, status) {
  const cell = row.insertCell();
  const types = {'Passed':'passed', 'Failed':'failed', 'Timed out':'timeout'};
  cell.className = types[status] || 'missing';
  cell.textContent = status;
}
function showScores(rows) {
  const table = element('scores');
  for (const body of Array.from(table.tBodies)) body.remove();
  let station, group;
  for (const score of rows) {
    if (!matches(score.station, score.task, element('score-search').value)) continue;
    if (station !== score.station) {
      station = score.station;
      group = table.createTBody();
      const title = heading(group.insertRow(), station.title);
      title.scope = 'rowgroup';
      title.colSpan = 4;
    }
    const row = group.insertRow();
    const cell = heading(row);
    const name = make('button', names[score.task]);
    name.title = score.task;
    name.onclick = () => trialDetails(score);
    cell.append(name);
    statusCell(row, label(score.earlier));
    const outcome = score.scored || score.recordings[0];
    const first = score.scored ? (firstPass(score) ? 'Passed' : 'Failed') : (outcome ? 'Unscored' : '—');
    statusCell(row, first);
    statusCell(row, label(outcome));
  }
  element('no-scores').hidden = Boolean(table.tBodies.length);
}
function comparison() {
  element('round-wrap').hidden = agent.value !== 'EOS-alpha';
  const rows = stations.flatMap(station => station.tasks.map(task => trials(station, task)));
  summary(rows);
  showScores(rows);
  element('score-search').oninput = () => showScores(rows);
}
agent.onchange = round.onchange = comparison;

function route() {
  const [tab, task] = location.hash.slice(1).split('/');
  const showResults = tab === 'results';
  element('catalog').hidden = showResults;
  element('comparison').hidden = !showResults;
  for (const id of ['catalog-tab','scores-tab']) element(id).removeAttribute('aria-current');
  element(showResults ? 'scores-tab' : 'catalog-tab').setAttribute('aria-current','page');
  if (details.open) details.close();
  if (tab === 'tool-choice') element('tool-choice').scrollIntoView();
  else window.scrollTo(0,0);
  if (showResults) {
    comparison();
    const station = stations.find(s => s.tasks.includes(task));
    if (station) trialDetails(trials(station, task));
  }
}
details.onclose = () => {
  if (location.hash.startsWith('#results/') && !details.open) history.replaceState(null, '', '#results');
};
window.addEventListener('hashchange', route);
route();
