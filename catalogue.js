import {emRooms, sections} from './nav.js?v=3';
import {probe, continuousTitle, continuousProtocol, trialURL, recovery, failureLabel, faultCount} from './assets/repeats/continuous.js?v=2';

const params = new URLSearchParams(location.search);
const gallery = document.getElementById('gallery');
const filters = make('div', '', 'filters');
const content = make('div', '', 'entries');
const search = make('input');
const versions = {
  furnished: 'Furnished lab',
  checked: 'Mobile lab · corrected',
  original: 'Mobile lab · original'
};

function make(tag, text = '', style = '') {
  const item = document.createElement(tag);
  if (text) item.textContent = text;
  if (style) item.className = style;
  return item;
}

function link(text, url, style) {
  const anchor = make('a', text, style);
  anchor.href = url;
  return anchor;
}

function watch(url, task) {
  const anchor = link('Replay', url, 'watch');
  anchor.setAttribute('aria-label', 'Replay ' + task);
  return anchor;
}

async function json(path) {
  const response = await fetch(path);
  if (!response.ok) throw new Error(path + ' · HTTP ' + response.status);
  return response.json();
}

// The original viewers also load these catalogues as classic scripts.
function loadRooms() {
  return Promise.all(['scenes', 'prior', 'labels'].map(file => new Promise((resolve, reject) => {
    const script = document.createElement('script');
    script.src = './assets/rooms/' + file + '.js';
    script.onload = resolve;
    script.onerror = () => reject(new Error('Unable to read ' + file + '.js'));
    document.head.append(script);
  })));
}

async function loadGen2() {
  const [rooms, furnished, mobile, repeats, continuous] = await Promise.all([
    json('./assets/furnished/catalog.json'),
    json('./assets/furnished/results.json'),
    json('./assets/mobile/results.json'),
    json('./assets/repeats/scores.json').catch(() => null),
    json('./assets/repeats/continuous.json').catch(() => null)
  ]);
  return {rooms, furnished, mobile, repeats, continuous};
}

function save(key, value) {
  if (value) params.set(key, value);
  else params.delete(key);
  history.replaceState(null, '', params.size ? '?' + params : location.pathname);
}

function select(label, name, values) {
  const field = make('label', label);
  const input = make('select');
  input.name = name;
  for (const [value, text] of Object.entries(values)) input.add(new Option(text, value));
  if (params.has(name) && Object.hasOwn(values, params.get(name))) input.value = params.get(name);
  field.append(input);
  filters.append(field);
  return input;
}

function matches(...fields) {
  const text = fields.join(' ').toLowerCase();
  return search.value.trim().toLowerCase().split(/\s+/).every(word => text.includes(word));
}

function scores(task = '', study = '') {
  const query = new URLSearchParams({tab:'evaluations'});
  if (task) query.set('q', task);
  if (study) query.set('study', study);
  return './?' + query;
}

function earlier(id, view = 'overview') {
  return './assets/rooms.html#' + id + '/' + view;
}

function cover(title, image, url, action) {
  const card = make('article', '', 'entry');
  const actionLink = link('', url, 'cover');
  actionLink.setAttribute('aria-label', action + ' · ' + title);
  const picture = make('img');
  picture.alt = '';
  picture.loading = 'lazy';
  picture.decoding = 'async';
  picture.src = './assets/' + image;
  const caption = make('div');
  caption.append(make('h2', title), make('span', action + ' →'));
  actionLink.append(picture, caption);
  card.append(actionLink);
  return card;
}

function taskRow(task, name, url, hint) {
  const row = make('li', '', 'goal');
  const title = link(name, url, 'task-link');
  title.title = hint;
  title.append(make('code', task));
  row.append(title);
  return row;
}

function taskList(card, tasks, liveCount) {
  const details = make('details');
  const list = make('ul');
  details.open = Boolean(search.value.trim());
  let text = tasks.length + (tasks.length === 1 ? ' task' : ' tasks') + ' & results';
  if (liveCount && liveCount < tasks.length) text += ' · ' + liveCount + ' live';
  details.append(make('summary', text), list);
  card.append(details);
  return list;
}

function resultsLink(url, status, task) {
  const block = make('div', '', 'result');
  if (url) block.append(watch(url, task));
  block.append(outcome(status));
  return block;
}

function outcome(status) {
  return make('span', status.charAt(0).toUpperCase() + status.slice(1), status.replace(' ', '-'));
}

const fpgaURL = './assets/fpga.html';
const fpgaName = 'iCEBreaker FPGA bench';
const fpgaPolicy = 'XYZ reference policy';

async function loadFPGA() {
  const [bench, results] = await Promise.all([
    json('./assets/fpga/bench.json'), json('./assets/fpga/validation.json')
  ]);
  return bench.tasks.map(task => {
    const episodes = results.policies[task.id].episodes;
    return {
      task:task.id, name:task.title, agent:fpgaPolicy, room:fpgaName,
      keywords:['V1.0e Saleae Logic 8', ...task.sequence].join(' '),
      url:fpgaURL + '?task=' + task.id,
      score:episodes.filter(e => e.is_success).length + '/' + episodes.length
    };
  });
}

function fpgaInstrument(records) {
  const tasks = records.filter(r => matches(r.room, r.task, r.name, r.keywords));
  if (!tasks.length) return;
  const card = cover(fpgaName, 'fpga/detail.webp', fpgaURL, 'Live 3D');
  const info = make('div', '', 'card-info');
  info.append(make('p', 'Press switches with an XYZ test head and diagnose a broken lead with a Saleae Logic 8.'),
    link('Models', fpgaURL + '#models'), link('Reference results', scores('', 'fpga')));
  card.append(info);
  const list = taskList(card, tasks, tasks.length);
  for (const r of tasks) {
    const row = taskRow(r.task, r.name, r.url, 'Open live FPGA test');
    const actions = make('div', '', 'result');
    actions.append(link('Live 3D', r.url), watch(r.url + '&play=1', r.task), link('Scores', scores(r.task, 'fpga')));
    row.append(actions);
    list.append(row);
  }
  content.append(card);
}

function fpgaTrials(records) {
  content.append(make('h2', fpgaName + ' · ' + fpgaPolicy));
  for (const r of records) {
    const row = make('div', '', 'assisted');
    row.append(make('strong', r.name), make('code', r.task), make('small', r.score + ' passed'),
      link('Results', r.url + '#results'), watch(r.url + '&play=1', r.task), link('Run in MuJoCo →', r.url));
    content.append(row);
  }
}

function instruments(catalogue, fpga) {
  fpgaInstrument(fpga);
  const stations = Object.entries(catalogue);
  for (const tool of ['soft', 'steel']) {
    stations.push([tool, {title:tool === 'soft' ? 'Soft-tip tweezers' : 'Steel tweezers', tasks:[]}]);
  }
  for (const [id, station] of stations) {
    const live = station.tasks.length > 0;
    const goals = new Map(station.tasks.map(t => [t.id, t.title]));
    const room = scenes.find(r => r.id === id);
    for (const task of Object.keys(prior.results)) {
      if (task.startsWith(id + '.') && !goals.has(task)) {
        goals.set(task, names[task] || prior.extras[task].title);
      }
    }
    const tasks = [...goals.keys()].filter(task =>
      matches(station.title, room?.title, prior.extras[task]?.station, task, goals.get(task)));
    if (!tasks.length) continue;
    const url = live ? './?scene=' + id : './assets/tasks.html#results/' + tasks[0];
    const pic = live ? id + '/card.jpg' : 'rooms/' + id + '.webp';
    const card = cover(station.title, pic, url, live ? 'Live 3D' : 'Model');
    const info = make('div', '', 'card-info');
    info.append(make('p', station.summary || descriptions[id]));
    if (live) {
      info.append(link('Rendered stills', url + '&still=overview'),
                  link('Dual arms', './robot/?task=stand.yam7-sharpa.' + station.tasks[0].id));
    } else {
      info.append(link('Model downloads', url));
    }
    if (room) info.append(link('Gen 1 room', './?tab=gen1&q=' + id + '.'));
    card.append(info);
    const liveCount = station.tasks.filter(t => tasks.includes(t.id)).length;
    const list = taskList(card, tasks, liveCount);
    for (const task of tasks) {
      const available = station.tasks.some(t => t.id === task);
      const record = prior.results[task]?.find(r => r.url);
      const href = available ? url + '&task=' + task : record?.url || scores(task);
      const row = taskRow(task, goals.get(task), href, available ? 'Open live task' : 'Open earlier trial');
      const actions = make('div', '', 'result');
      if (available) actions.append(link('Live 3D', href));
      if (record) actions.append(watch(record.url, task));
      actions.append(link('Scores', scores(task)));
      row.append(actions);
      list.append(row);
    }
    content.append(card);
  }
  if (matches('022 assisted SCARA tool choice chip wafer hex screw cross-head slotted')) {
    const card = cover('Tool choice', 'rooms/tool-choice.webp', './assets/tasks.html#tool-choice', 'Study');
    const info = make('div', '', 'card-info');
    info.append(make('p', 'Choose a tool for a chip, wafer or screw. A SCARA arm handles approach and alignment.'),
                link('60 assisted trials', './assets/tasks.html#tool-choice'));
    card.append(info);
    content.append(card);
  }
}

function gen1() {
  for (const room of scenes) {
    const tasks = Object.keys(room.tasks).filter(id => matches(room.title, id, names[id]));
    if (!tasks.length) continue;
    const title = room.title.replace(/^\d+ · /, '');
    const card = cover(title, 'benches/' + room.id + '-working.webp',
                       './assets/benches.html#' + room.id, 'Revised room');
    const info = make('div', '', 'card-info');
    info.append(make('p', descriptions[room.id]), link('Earlier room', earlier(room.id)));
    if (room.instrument) info.append(link('Standalone instrument', './?scene=' + room.id));
    card.append(info);
    const list = taskList(card, tasks);
    for (const task of tasks) {
      const row = taskRow(task, names[task], earlier(room.id, 'tasks/' + task), 'Earlier room · prompt and attempts');
      const run = room.results[task].find(r => r.agent === 'EOS-alpha' && r.status !== 'interrupted');
      if (run) row.append(resultsLink(earlier(room.id, run.film), run.status, task));
      row.append(link('All trials →', scores(task), 'history'));
      list.append(row);
    }
    content.append(card);
  }
}

function viewer(study, key, mode = 'photos') {
  if (study === 'probe') {
    const sources = {photos:'photos&at=probe_bench', items:'demo', trial:'trial'};
    return './assets/probe.html?view=' + sources[mode];
  }
  if (study === 'furnished') return './assets/furnished.html?trial=' + key + '&mode=' + mode;
  const view = {photos:'views', trial:'robot', items:'items'}[mode];
  return './assets/mobile.html?trial=' + key + '&view=' + view +
         (study === 'original' ? '&run=original' : '');
}

function timedTrial(record) {
  const attempts = record?.attempts?.length ?? record?.attempts;
  if (!record?.complete) return {attempts, status:'pending'};
  const expired = record.reason === 'wall_limit' || record.elapsed_s >= 14400;
  const status = record.success ? 'passed' : expired ? 'timed out' : 'failed';
  return {attempts, status, first:record.first, calls:record.calls};
}

function forces(run, url, panel) {
  const measured = run?.grips || run?.loads;
  return run?.complete && measured?.length ? url+'&at=pickup#'+panel : null;
}

function roomName(data, study, group) {
  const mobile = {wafer:'Wafer processing', chip:'Photolithography', tweezer:'Sample handling'};
  if (study !== 'furnished' && mobile[group]) return mobile[group];
  return data.rooms.groups[group];
}

function robotTrial(data, task, study) {
  const key = task.task + '-' + task.seed;
  let record;
  if (study === 'probe') record = data.repeats?.[key]?.[0];
  else if (study === 'furnished') record = data.furnished[key];
  else if (study === 'checked' && task.task !== 'tweezer.transfer') record = data.mobile[key+'-checked'];
  else record = data.mobile[key];
  const group = task.room.split('-')[0];
  return {
    task:task.task, name:task.name, key, layout:task.layout, agent:'EOS-alpha',
    room:study === 'probe' ? 'Probe station' : roomName(data, study, group),
    goal:viewer(study, key, 'items'),
    replay:record?.complete ? viewer(study, key, 'trial') : null,
    loads:study === 'probe' ? forces(record, viewer(study,key,'trial'), 'station') : null,
    ...timedTrial(record)
  };
}

function robotRow(trial, experience, single) {
  const row = taskRow(trial.task, trial.name, trial.goal, 'Open task and demonstration');
  row.append(resultsLink(trial.replay, trial.status, trial.key));
  const history = make('div', '', 'history');
  history.append(link('All trials', scores(trial.task)));
  if (trial.loads) history.append(link('Tweezer forces →',trial.loads));
  if (single?.complete) history.append(link('Continuous trial →','./assets/'+trialURL(trial.key,true)));
  if (experience?.length) {
    const completed = experience.filter(r => r.complete);
    const score = completed.length === 5 ? completed.filter(r => r.success).length + '/5 passed' :
                                          completed.length + '/5 scored';
    const condition = trial.task === 'tweezer.transfer' ? '5 repeats with open boxes' : '5 repeats';
    const result = link(condition + ' · ', './assets/repeats.html?trial=' + trial.key);
    result.append(make('span', score + ' →'));
    history.append(result);
  }
  row.append(history);
  return row;
}

function gen2(data, study) {
  const modern = study === 'furnished';
  for (const group of ['tweezer', 'chip', 'wafer', 'screw']) {
    const name = roomName(data, study, group);
    const items = Object.values(data.rooms.tasks).filter(t =>
      t.room.startsWith(group+'-') && matches(name, t.name, t.task));
    const showProbe = group === 'tweezer' && modern &&
                      matches(name, probe.name, probe.task, 'four-needle chip');
    if (!items.length && !showProbe) continue;
    const layout = items.some(t => t.layout);
    const seed = layout && params.get(group) === 'B' ? 1 : 0;
    const room = group + '-' + seed;
    const first = items.find(t => t.seed === seed);
    const url = first && viewer(study, first.task+'-'+seed);
    const mobileShot = {wafer:'robot', chip:'robot', tweezer:'rack', screw:first?.task.split('.')[1]}[group];
    const image = modern ? 'furnished/img/photo/' + room + '/room.webp' :
                           'mobile/img/' + room + '/' + mobileShot + '.jpg';
    const card = showProbe ? cover(name, 'probe/img/probe_bench.webp', viewer('probe'), 'Open station') :
                             cover(name, image, url, 'Open room');
    if (showProbe) {
      const bar = make('div', '', 'model');
      bar.append(make('span', 'Four-needle station'), make('span', 'Fixed layout'));
      const tasks = make('ul');
      tasks.append(robotRow(robotTrial(data, probe, 'probe'),null,data.continuous?.['probe.measure-0']));
      card.append(bar, tasks);
    }
    if (items.length) {
      const bar = make('div', '', 'model');
      const list = make('ul');
      const description = {wafer:'XETCH X3 · MSINK18', chip:'MLA150 · MSINK1',
                           tweezer:'Wafer and chip pickup', screw:'Post and sample holders'};
      bar.append(showProbe ? link('Earlier pickup station →', url) : make('span', description[group]));
      if (layout) {
        const control = make('select');
        control.name = group;
        control.setAttribute('aria-label', name+' layout');
        control.add(new Option('Layout A', 'A'));
        control.add(new Option('Layout B', 'B'));
        control.value = seed ? 'B' : 'A';
        control.onchange = () => {
          save(group, control.value);
          content.replaceChildren();
          gen2(data, study);
          content.querySelector('[name="' + group + '"]').focus({preventScroll:true});
        };
        bar.append(control);
      }
      card.append(bar, list);
      for (const task of items.filter(t => t.seed === seed)) {
        const trial = robotTrial(data, task, study);
        list.append(robotRow(trial, modern && data.repeats?.[trial.key], modern && data.continuous?.[trial.key]));
      }
    }
    content.append(card);
  }
}

const protocols = {
  furnished:'Each task and layout had a fresh session with unlimited requests and four hours including resets. The furnished lab changed the room models, physics engine and grading.',
  checked:'Eleven trials used updated physics and grading. Both pickup trials carry over from the original mobile lab. Each session had four hours including resets.',
  original:'These trials used the original mobile lab physics and grading. Each session had four hours including resets. The two pickup trials are also in the corrected series.',
  experience:'EOS-alpha repeated the six task and layout combinations it passed in the furnished lab. For each combination, five independent sessions received the same feedback from the earlier trial. Each had unlimited requests and four hours including resets. Raised rims formed open sample boxes for tweezer pickup.',
  probe:'In a fresh session, the agent had four hours including resets to unpack the chip and measure NiCr resistivity with any two of the four needles.',
  gen1:'The fixed YAM-7 Duo used the earlier model of each room. Each goal had 60 minutes including retries. A reset restored the scene and kept the conversation.'
};

function studies(data) {
  const results = {};
  const add = (id, title, section, records, protocol = protocols[id]) => {
    results[id] = {title, section, records, protocol};
  };
  const tasks = Object.values(data.rooms.tasks);
  if (data.continuous) {
    const records = [probe,...tasks].map(task => {
      const key = task.task+'-'+task.seed;
      const result = data.continuous[key];
      const replay = result?.complete ? './assets/'+trialURL(key,true) : null;
      const room = task===probe ? 'Probe station' : roomName(data,'furnished',task.room.split('-')[0]);
      return {
        task:task.task, name:task.name, layout:task.layout, key, room, agent:'EOS-alpha',
        goal:'./assets/'+trialURL(key), replay, ...timedTrial(result),
        loads:forces(result,replay,task===probe?'station':'panel'),
        first:result?.clean, continuous:true, result
      };
    });
    add('continuous', continuousTitle, 'gen2', records, continuousProtocol);
  }
  add('probe', 'Four-needle probe station', 'gen2', [robotTrial(data, probe, 'probe')]);
  const repeats = [];
  for (const [key, runs] of Object.entries(data.repeats || {})) {
    const task = data.rooms.tasks[key];
    if (!task) continue;
    for (const run of runs) {
      const url = './assets/repeats.html?trial=' + key + '&run=' + run.run;
      repeats.push({
        task:task.task, name:task.name, key, layout:task.layout, agent:'EOS-alpha', run:run.run,
        room:data.rooms.groups[task.room.split('-')[0]], goal:url, replay:run.complete ? url : null,
        loads:forces(run,url,'panel'),
        observations:data.furnished[key].attempts.at(-1).samples.length,
        ...timedTrial(run)
      });
    }
  }
  add('experience', 'Furnished lab · five repeats with prior feedback', 'gen2', repeats);
  for (const [id, title] of Object.entries(versions)) {
    add(id, title, 'gen2', tasks.map(task => robotTrial(data, task, id)));
  }

  const gen1Trials = [];
  for (const room of scenes) {
    for (const [task, runs] of Object.entries(room.results)) {
      for (const r of runs) {
        if (!r.agent) continue; // Fixtures and earlier commands are demonstrations.
        gen1Trials.push({
          task, name:names[task], room:room.title, agent:r.agent,
          first:r.status === 'passed' && r.attempts === 1, status:r.status, attempts:r.attempts,
          goal:earlier(room.id, 'tasks/' + task),
          replay:earlier(room.id, r.film || r.cameras)
        });
      }
    }
  }
  add('gen1', 'Earlier Gen 1 rooms', 'gen1', gen1Trials);
  for (const [id, group] of Object.entries(prior.cohorts)) {
    add(id, group.title, 'instruments', [], group.protocol);
  }
  for (const [task, runs] of Object.entries(prior.results)) {
    const room = scenes.find(r => task in r.tasks);
    const extra = prior.extras[task];
    for (const r of runs) {
      const query = new URLSearchParams({agent:r.agent, round:r.cohort});
      results[r.cohort].records.push({
        task, name:names[task] || extra.title, room:room?.title || extra.station, agent:r.agent,
        first:r.status === 'passed' && r.attempts === 1, status:r.status, attempts:r.attempts,
        goal:'./assets/tasks.html?' + query + '#results/' + task, replay:r.url
      });
    }
  }
  return results;
}

function scored(record) {
  return ['passed', 'failed', 'timed out'].includes(record.status);
}

function total(records, first) {
  const done = records.filter(scored);
  const passed = done.filter(r => first ? r.first : r.status === 'passed');
  return done.length ? passed.length + '/' + done.length : '—';
}

function table(records, title) {
  const grid = make('table');
  grid.setAttribute('aria-label', title);
  const repeated = records[0].run != null;
  const single = records[0].continuous;
  const titles = repeated ? ['Session', 'Requests'] : ['Task', 'Layout'];
  if (single) titles.push('Clean pass','Goal in 4 h','Faults','Recording');
  else titles.push('First attempt', 'Final', 'Attempts', 'Recording');
  const head = grid.createTHead().insertRow();
  for (const label of titles) head.append(make('th', label));
  const body = grid.createTBody();
  for (const r of records) {
    const row = body.insertRow();
    const heading = make('th');
    heading.scope = 'row';
    const subject = link(repeated ? 'Run ' + r.run : r.name, r.goal, 'task-link');
    if (!repeated) subject.append(make('code', r.task));
    heading.append(subject);
    row.append(heading);
    const first = scored(r) ? outcome(r.first ? 'passed' : 'failed') : '—';
    if (single && scored(r)) first.textContent = r.first ? 'Yes' : 'No';
    const identifier = (r.key || r.task) + (repeated ? ' run ' + r.run : '');
    const actions = r.replay ? watch(r.replay, identifier) : link('Details', r.goal);
    const info = repeated ? r.calls ?? '—' : r.layout || 'Fixed';
    const final = r.result?.recovered ? outcome('recovered') : outcome(r.status);
    const failure = failureLabel(r.result);
    if (failure) final.textContent = failure;
    const count = single ? faultCount(r.result) : r.attempts;
    const cells = [info, first, final, count ?? '—', actions];
    cells.forEach((value, i) => {
      const cell = row.insertCell();
      cell.dataset.label = titles[i+1];
      cell.append(value);
    });
    if (r.loads) {
      const forces = link('Tweezer forces', r.loads, 'trace');
      forces.setAttribute('aria-label', 'Tweezer forces · ' + identifier);
      row.lastElementChild.append(forces);
    }
  }
  return grid;
}

function scoreSummary(records, label, subtitle, limit, subset = false) {
  const summary = subset ? make('div','','subset') : make('summary');
  const heading = make('span');
  heading.append(make('strong', label), make('small', subtitle));
  summary.append(heading);
  for (const first of [true, false]) {
    const cell = make('span', '', 'stat');
    const metric = records[0].continuous ? 'Clean pass' : 'First attempt';
    cell.append(make('small', first ? metric : limit), make('strong', total(records, first)));
    summary.append(cell);
  }
  if (!subset) summary.append(make('span', 'Trials', 'toggle'));
  return summary;
}

function repeatTrials(panel, records, limit) {
  const cases = new Map();
  for (const run of records) {
    if (!cases.has(run.key)) cases.set(run.key,[]);
    cases.get(run.key).push(run);
  }
  const items = [...cases.values()];
  for (const modified of [false,true]) {
    const group = items.filter(runs => (runs[0].task === 'tweezer.transfer') === modified);
    if (!group.length) continue;
    const title = modified ? 'Open sample boxes' : 'Retained layouts';
    const count = group.reduce((total,runs) => total + runs[0].observations,0);
    const note = modified ? 'Replaying the original passing commands missed the pickup goal.' :
      'Replaying the original passing commands reproduced all ' + count + ' state hashes and the final grades.';
    panel.append(scoreSummary(group.flat(),title,note,limit,true));
    for (const runs of group) {
      const r = runs[0];
      const label = r.name + (r.layout ? ' · Layout ' + r.layout : '');
      const session = make('details', '', 'session');
      session.open = cases.size === 1;
      session.append(scoreSummary(runs,label,r.task,limit),table(runs,label));
      panel.append(session);
    }
  }
}

function showTrials(id, study, agent, records, open) {
  const panel = make('details', '', 'study');
  const unscored = records.filter(r => !scored(r)).length;
  const subtitle = unscored ? agent + ' · ' + unscored + ' unscored' : agent;
  const limit = id==='continuous' ? 'Goal in 4 h' : {gen2:'Within 4 h', gen1:'Within 1 h', instruments:'Final'}[study.section];
  panel.open = open;
  panel.append(scoreSummary(records, study.title, subtitle, limit));
  const description = make('p', study.protocol);
  if (id === 'gen1' && agent === 'Fable 5.2') {
    description.append(' Fable 5.2 completed three goals, hit the API credit limit on four and left 37 untested.');
  }
  if (id === 'experience') {
    description.append(' ', link('Open five-run report →', './assets/repeats.html'),
                       ' ', link('Tweezer squeeze tests →', './assets/repeats.html#forces'));
  }
  if (id === 'continuous') {
    description.append(' ',link('Open all 14 trials →','./assets/repeats.html?study=continuous#results'));
    if (records.some(scored)) description.append(make('br'),make('strong',recovery(records.map(r=>r.result))));
  }
  panel.append(description);
  if (id === 'experience') repeatTrials(panel,records,limit);
  else panel.append(table(records, study.title + ' · ' + agent));
  content.append(panel);
}

const microscopyTitle = 'Electron microscopy · Original 2 robot workflows';
const jointStudyTitle = 'Electron microscopy · Instrument and tool control';
const emRobotTitle = 'TEM & SEM · 20 robot tasks · EOS-alpha Ultra';

async function microscopyTrials() {
  const [data, {best, description, modelName, replayPath, jointTitle, instrumentPath, imagesPath, thumbnail}, physical] = await Promise.all([
    json('./assets/em/catalog.json'), import('./assets/em/results.js?v=5'),
    json('./assets/physical-em/catalog.json').catch(() => null)
  ]);
  const robot = [];
  for (const [id, room] of Object.entries(data.rooms)) {
    for (const t of data.trials.filter(t => t.counted && t.room === id)) {
      robot.push({
        task:t.task, name:description[id][0], room:room.name, agent:modelName(t),
        milestones:best(t).done.length,
        keywords:[microscopyTitle, 'robot', room.sub, t.model].join(' '), status:t.success ? 'passed' : 'failed',
        replay:new URL(replayPath(t), emRooms).href, goal:emRooms + '?room=' + id + '#results'
      });
    }
  }
  const joint = data.joint.rows.flatMap(({task, cells}) => {
    const name = jointTitle(task);
    const goal = new URL(imagesPath(task),emRooms).href;
    const image = new URL(thumbnail(task),emRooms).href;
    const preparesSample = /\.(st_load|dt_load|clamp|load)$/.test(task);
    return data.joint.models.map((agent, i) => ({
      task, name, agent, goal, image, keywords:jointStudyTitle + ' joint control' + (preparesSample ? ' sample preparation' : ''),
      replay:new URL(instrumentPath(task,agent),emRooms).href,
      status:cells[i].startsWith('Pass') ? 'passed' : 'failed'
    }));
  });
  const mobile = (physical?.tasks || []).map(t => ({
    task:t.id, name:t.title, agent:'EOS-alpha',
    keywords:'Ultra YAM-7 Duo Sharpa robot ' + t.goal,
    image:t.images[0] && './assets/' + t.images[0].thumb,
    replay:'./assets/physical-em.html?task=' + encodeURIComponent(t.id),
    result:t.result, hours:t.wall_s/3600,
    status:t.result?.success ? 'passed' : t.result?.reason === 'wall_limit' ? 'timed out' : 'pending'
  }));
  return {robot, joint, mobile, jointTasks:data.joint.rows.length};
}

function jointStudyLink(tasks, agent, query = '') {
  const filters = new URLSearchParams({tab:'evaluations', study:'em-joint'});
  if (agent) filters.set('agent', agent);
  if (query) filters.set('q', query);
  const row = make('p');
  row.append(link(tasks + ' tasks · Direct instrument and tool control →', './?' + filters));
  return row;
}

function showMicroscopy(trials, joint, relatedRooms) {
  content.append(make('h2', sections.em + (joint ? ' · Direct instrument and tool control' : ' · Original robot workflows')));
  if (relatedRooms) {
    content.append(make('p', 'Models set the position of instrument parts and tools directly. ' +
      'For example, they can set the gap between tweezer tips.'));
    content.append(link('See these tasks with YAM-7 arms and Sharpa hands →','./?tab=evaluations&study=em-robot'));
  }
  for (const task of new Set(trials.map(t => t.task))) {
    const records = trials.filter(t => t.task === task);
    const first = records[0];
    const single = records.length === 1;
    const models = single ? first.agent : records.length + ' models';
    const grouping = joint ? 'Images, settings & replays →' : 'All trials →';
    const individual = joint ? 'Instrument replay →' : 'Replay →';
    const label = total(records) + ' passed · ' + (single ? individual : grouping);
    const action = link(label, single && first.replay ? first.replay : first.goal);
    action.setAttribute('aria-label', [task, models, joint ? 'Joint control' : 'Robot trials', label].join(' · '));
    const item = make('div', '', 'assisted');
    if (joint) {
      const visual = link('', first.goal, 'em-preview');
      const image = make('img');
      image.src = first.image;
      image.alt = 'Open task images and settings for ' + first.name;
      image.loading = 'lazy';
      visual.append(image);
      item.append(visual);
    }
    item.append(make('strong', first.name), make('code', task), make('small', models), action);
    const recording = relatedRooms?.robot
      .filter(r => r.task === task && records.some(t => t.agent === r.agent))
      .sort((a, b) => b.milestones - a.milestones)[0];
    if (recording) {
      const replay = link('Room robot replay · ' + recording.agent, recording.replay, 'watch');
      replay.setAttribute('aria-label', replay.textContent + ' · ' + task);
      item.append(replay);
    }
    content.append(item);
  }
}

function showRobotMicroscopy(trials, expand) {
  content.append(make('h2', emRobotTitle));
  const summary = make('p', total(trials) + ' goals reached. One continuous trial per task with no scene reset. ');
  if (!expand) summary.append(link('All scores and replays →', './?tab=evaluations&study=em-robot'));
  else summary.append(link('Detailed scores and physics follow-ups →', './assets/physical-em.html#results'));
  content.append(summary);
  if (!expand) return;
  for (const trial of trials) {
    const item = make('div', '', 'assisted');
    if (trial.image) {
      const preview = link('', trial.replay, 'em-preview');
      const image = make('img');
      image.src = trial.image;
      image.alt = trial.name;
      image.loading = 'lazy';
      preview.append(image);
      item.append(preview);
    }
    const result = trial.result;
    let outcome = 'Pending';
    if (result?.success) outcome = result.grade.clean ? 'Clean pass' : 'Recovered';
    else if (result?.grade.failure) outcome = 'Disqualified';
    else if (result) outcome = result.reason === 'wall_limit' ? 'Time limit' : 'Interrupted';
    item.append(make('strong', trial.name), make('code', trial.task),
      make('small', trial.hours + ' h · ' + outcome),
      link(result ? 'Robot replay →' : 'View setup →', result ? trial.replay + '&mode=motion' : trial.replay));
    content.append(item);
  }
}

function evaluations(data, microscopy, heading, fpga) {
  const groups = studies(data);
  groups.fpga = {title:fpgaName + ' · Reference policy', section:'instruments', records:fpga};
  groups['em-robot'] = {title:emRobotTitle, section:'em', records:microscopy?.mobile || []};
  groups.em = {title:microscopyTitle, section:'em', records:microscopy?.robot || []};
  groups['em-joint'] = {title:jointStudyTitle, section:'em', records:microscopy?.joint || []};
  const choices = {'':'All evaluations'};
  for (const [id, study] of Object.entries(groups)) choices[id] = study.title;
  choices.experience = 'Five repeats with prior feedback';
  const chosen = select('Evaluation', 'study', choices);
  const agents = {'':'All agents', 'EOS-alpha':'EOS-alpha', 'Fable 5.2':'Fable 5.2'};
  for (const trial of [...groups.em.records, ...groups['em-joint'].records]) agents[trial.agent] = trial.agent;
  agents[fpgaPolicy] = fpgaPolicy;
  const agent = select('Agent', 'agent', agents);
  const emResults = link('TEM & SEM robot results →', './?tab=evaluations&study=em-robot');
  heading.append(emResults, link('FPGA results →', scores('', 'fpga')));
  return () => {
    emResults.hidden = Boolean(chosen.value);
    if (chosen.value === 'fpga' && !fpga.length) {
      content.append(make('p', 'Unable to load FPGA results.'));
      return;
    }
    if (groups[chosen.value]?.section === 'em' && !microscopy) {
      emResults.hidden = false;
      content.append(make('p', 'Unable to load electron microscopy trials.'));
      return;
    }
    let section;
    for (const [id, study] of Object.entries(groups)) {
      if (chosen.value && chosen.value !== id) continue;
      const filtered = study.records.filter(r =>
        (!agent.value || agent.value === r.agent) &&
        matches(r.task, r.key, r.name, r.room, r.agent, r.keywords, r.layout && 'Layout ' + r.layout));
      if (!filtered.length) continue;
      if (id === 'fpga') {
        fpgaTrials(filtered);
        section = 'fpga';
        continue;
      }
      if (id === 'em-robot') {
        showRobotMicroscopy(filtered, Boolean(chosen.value || search.value.trim()));
        section = 'em';
        continue;
      }
      if (study.section === 'em') {
        const joint = id === 'em-joint';
        if (joint && !chosen.value && new Set(filtered.map(t => t.task)).size === microscopy.jointTasks) {
          if (section !== 'em') content.append(make('h2', sections.em));
          content.append(jointStudyLink(microscopy.jointTasks, agent.value, search.value.trim()));
        } else {
          showMicroscopy(filtered, joint, chosen.value === 'em-joint' ? microscopy : null);
          if (chosen.value === 'em' && microscopy.joint.some(r => !agent.value || r.agent === agent.value)) {
            content.append(jointStudyLink(microscopy.jointTasks, agent.value));
          }
        }
        section = 'em';
        continue;
      }
      if (section !== study.section) {
        section = study.section;
        content.append(make('h2', sections[section]));
      }
      for (const person of ['EOS-alpha', 'Fable 5.2']) {
        const records = filtered.filter(r => r.agent === person);
        if (records.length) showTrials(id, study, person, records, Boolean(chosen.value || search.value.trim()));
      }
    }
    if (agent.value && agent.value !== 'EOS-alpha') return;
    if ((!chosen.value || chosen.value === 'experience') && !groups.experience.records.length && !search.value.trim()) {
      content.append(make('p', 'Five-run results are pending.'));
    }
    if (!chosen.value) assisted();
  };
}

function assisted() {
  const extras = [
    ['022 · SCARA tool choice', '60/60', 'Chip, wafer and screw tool selection with automatic approach and alignment.', './assets/tasks.html#tool-choice'],
    ['018 · Sink 1 partial pour', '8/12', 'Lift, tilt and place commands for sink_1.partial_pour.',
     'https://yuxiaoj-cleanroom-robot-replays.smalleave1.chatgpt.site/sink-1']
  ].filter(([title, , description]) => matches(title, description));
  if (!extras.length) return;
  content.append(make('h2', 'Assisted studies'));
  for (const [title, count, text, url] of extras) {
    const item = make('div', '', 'assisted');
    item.append(make('strong', title), make('small', text), link(count + ' passed · View trials →', url));
    content.append(item);
  }
}

export async function browse(section) {
  gallery.className = section;
  const heading = make('div', '', 'heading');
  const note = make('p');
  heading.append(make('h1', sections[section]));
  const loading = make('p', 'Loading tasks…');
  loading.setAttribute('role', 'status');
  gallery.append(heading, note, filters, loading, content);
  const label = make('label', 'Search', 'search');
  search.type = 'search';
  search.name = 'q';
  search.placeholder = 'Station, task name or ID';
  search.value = params.get('q') || '';
  label.append(search);
  filters.append(label);
  let render;
  try {
    if (section === 'instruments') {
      const [catalogue, fpga] = await Promise.all([json('./catalog.json'), loadFPGA().catch(() => []), loadRooms()]);
      const tasks = Object.values(catalogue).reduce((n, station) => n + station.tasks.length, fpga.length);
      const stations = Object.keys(catalogue).length + (fpga.length ? 1 : 0);
      note.textContent = `Run ${tasks} live tasks on ${stations} instruments in MuJoCo. Earlier bench recordings cover 11 additional tasks.`;
      heading.append(link('FPGA bench →', fpgaURL));
      heading.append(link('Robot floor stands →', './robot/'));
      render = () => instruments(catalogue, fpga);
    } else if (section === 'gen1') {
      await loadRooms();
      note.textContent = 'The 44 task replays show EOS-alpha in the earlier rooms. The revised models add 125 loose objects.';
      heading.append(link('Task guide', './assets/tasks.html'), link('Grasp tests →', './assets/benches.html#grasps'));
      render = gen1;
    } else if (section === 'gen2') {
      const data = await loadGen2();
      const version = select('Simulation version', 'version', versions);
      if (data.continuous) heading.append(link('Continuous trials →','./assets/repeats.html?study=continuous#results'));
      heading.append(link('Five-run results →', './assets/repeats.html'));
      render = () => {
        note.textContent = version.value === 'furnished' ?
          'The wheeled YAM-7 Duo moves between instruments. Select a task for a demonstration or replay an EOS-alpha trial.' :
          protocols[version.value];
        gen2(data, version.value);
      };
    } else {
      const [data, microscopy, fpga] = await Promise.all([
        loadGen2(), microscopyTrials().catch(() => null), loadFPGA().catch(() => []), loadRooms()
      ]);
      search.placeholder = 'Station, task name, ID or model';
      note.textContent = 'Counts show how many graded trials passed. Final scores include any retries allowed by each study’s time and spending limits.';
      heading.append(link('Compare standalone with Gen 1 →', './assets/tasks.html#results'));
      render = evaluations(data, microscopy, heading, fpga);
    }
  } finally {
    loading.remove();
  }
  const clear = link('Clear filters', './?tab=' + section);
  filters.append(clear);
  function update() {
    clear.hidden = !search.value && [...filters.querySelectorAll('select')].every(input => !input.selectedIndex);
    content.replaceChildren();
    render();
    if (!content.children.length) content.append(make('p', 'No matching tasks.'));
  }
  filters.oninput = event => {
    save(event.target.name, event.target.value);
    update();
  };
  update();
}
