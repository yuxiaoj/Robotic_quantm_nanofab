import {el, link, wall, title, measurements} from '../furnished/report.js?v=2';
import {asset, json, readScene} from '../furnished/loader.js';
import {loadMotion} from '../furnished/motion.js';
import {forcePanel, graspPoint} from './readings.js';
import {probe, continuousTitle, continuousProtocol, trialURL, recovery} from './continuous.js';
import {chipChecks} from './chip.js';

const $ = id => document.getElementById(id);
const video = $('video');
const seek = $('seek');
const clock = new Intl.NumberFormat('en', {maximumFractionDigits:3});
const search = new URLSearchParams(location.search);
const continuous = search.get('study')==='continuous';
const rates = continuous ? [['clean','Clean pass'],['success','Goal in 4 h']] :
                           [['first','First attempt'],['success','Within 4 h']];
const probeKey = probe.task+'-0';
let catalog, lab, scores, release, task, key, run, attempt, mode, timeline;
let inspector, scene, motion, sceneID, motionID, frame, yaw;
let token = 0, animation, seconds = 0;
let film, inspectFrame, drops;
const readings = forcePanel($('forces-now'), ({tool,time_s}) => {
  open(key, run.run, {attempt:attempt.n, follow:tool, t:time_s});
});

function address(key, run, extras) {
  const params = new URLSearchParams({trial:key});
  if (continuous) params.set('study','continuous');
  if (run) params.set('run',run);
  for (const [name,value] of Object.entries(extras || {})) {
    if (value != null) params.set(name,value);
  }
  return '?' + params;
}

function trialID() {
  return key+'-'+(continuous?'continuous':run.run);
}

function bookmark(time = seconds, sample = seek.value) {
  const options = {attempt:attempt.n, t:Number(time.toFixed(4))};
  if ($('speed').value!=='1') options.speed=$('speed').value;
  if (mode === 'cameras') Object.assign(options, {view:'cameras', sample});
  else if (mode === 'film') Object.assign(options, {view:'film', frame:sample});
  else {
    options.angle = $('angle').value;
    options.follow = $('follow').value;
    if (!$('robot').checked) options.robot = 'hide';
    if (inspectFrame != null) options.frame = inspectFrame;
  }
  return address(key, run.run, options);
}

function save(url) {
  if (location.hash==='#forces') {
    const model = $('model-choice').value || new URLSearchParams(location.search).get('tool');
    const query = new URLSearchParams(url);
    if (model) query.set('tool',model);
    url = '?' + query;
  }
  history.replaceState(null, '', url + location.hash);
}

function name(task) {
  return task.name + (task.layout ? ' · Layout ' + task.layout : '');
}

function status(run) {
  if (!run?.complete) return 'Pending';
  if (run.recovered) return 'Recovered';
  if (run.success) return 'Passed';
  return run.reason === 'wall_limit' ? 'Timed out' : 'Failed';
}

function continuousPage() {
  document.body.classList.add('continuous');
  $('study-title').textContent = continuousTitle;
  $('protocol').textContent = continuousProtocol;
  $('all-runs').textContent = 'All 14 trials ↓';
  $('other-study').textContent = 'Five-run results →';
  $('other-study').href = './repeats.html#results';
  $('numbers').querySelector('summary').textContent = 'Trial measurements';
  $('score-title').textContent = 'All 14 trials';
  $('score-protocol').textContent = 'Fractions use completed trials. The goal count includes recoveries. ' +
    'Faults include contact and force violations and numerical interruptions. Select a trial to inspect the events in 3D.';
  $('score-table').setAttribute('aria-label','Clean passes and physical goals reached within four hours');
  const columns = ['Task and layout', ...rates.map(([,label])=>label), 'Recording and faults'];
  $('score-table').tHead.rows[0].replaceChildren(...columns.map(text=>el('th',text)));
}

function fraction(runs, result) {
  const done = runs.filter(run => run.complete);
  return done.length ? done.filter(run => run[result]).length + '/' + done.length : '—';
}

function localClick(anchor, callback) {
  anchor.onclick = event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    callback();
  };
}

function runLinks(container, trial, active) {
  container.replaceChildren();
  if (continuous) {
    const record = scores[trial]?.[0];
    if (!record?.complete || active) return;
    const item = link('Replay trial',trialURL(trial,true));
    if (container.id === 'runs') localClick(item, () => open(trial,1));
    else {
      const count = record.faults.length;
      container.append(el('span',count+' fault'+(count===1?'':'s')+' · '));
    }
    container.append(item);
    return;
  }
  for (let i=1; i<=5; i++) {
    const record = scores[trial]?.find(r => r.run === i);
    const text = 'Run ' + i;
    const item = record?.complete ? link(text, address(trial,i)) : el('div',text);
    item.className = record?.complete ? 'run' : 'run pending';
    if (record?.complete) {
      item.setAttribute('aria-label', name(lab.tasks[trial]) + ' · Replay ' + text + ' · ' + status(record));
      if (i === active) item.setAttribute('aria-current','true');
      if (container.id === 'runs') localClick(item, () => open(trial,i,mode==='photos' ? {} : {view:mode}));
    }
    const badge = el('span',status(record));
    if (record?.complete) badge.className = record.success ? 'pass' : 'fail';
    item.append(badge);
    container.append(item);
  }
}

function summary(row, runs, individual = false) {
  for (const [result,label] of rates) {
    const cell = row.insertCell();
    cell.dataset.label = label;
    if (continuous && individual) {
      const trial = runs[0];
      if (result==='success') cell.textContent = status(trial);
      else cell.textContent = trial?.complete ? (trial.clean ? 'Yes' : 'No') : '—';
      if (trial?.complete) cell.className = trial[result] ? 'pass' : 'fail';
      if (result==='success' && trial?.recovered) cell.className = 'recovered';
      continue;
    }
    cell.textContent = fraction(runs,result);
  }
}

function report(keys) {
  const all = [];
  const original = [], boxes = [];
  for (const key of keys) {
    const task = key===probeKey ? probe : lab.tasks[key];
    const runs = scores[key] || [];
    all.push(...runs);
    (task.task === 'tweezer.transfer' ? boxes : original).push(...runs);
    $('trial').add(new Option(name(task), key));
    const row = $('scores').insertRow();
    row.dataset.trial = key;
    const heading = el('th');
    heading.scope = 'row';
    heading.append(link(name(task),continuous ? trialURL(key) : address(key)), el('code',task.task));
    row.append(heading);
    summary(row,runs,true);
    const cell = row.insertCell();
    cell.className = 'records';
    if (continuous) runLinks(cell,key);
    else {
      const items = el('div','','run-list');
      runLinks(items,key);
      cell.append(items);
    }
  }
  const groups = continuous ? [['All 14 trials', all, recovery(all)]] : [
    ['Retained layouts', original, 'Bake and etch, both sample holders and the optical post'],
    ['Open sample boxes', boxes, 'Wafer and chip pickup on layouts A and B'],
    ['All six cases', all, '']
  ];
  for (const [name, runs, note] of groups) {
    const row = $('total').insertRow();
    row.append(el('th',name));
    summary(row,runs);
    const cell = row.insertCell();
    cell.className = 'records';
    cell.textContent = note;
  }
  $('results').hidden = false;
}

function downloads() {
  const files = $('downloads');
  files.replaceChildren();
  const add = (text,url) => {
    const item = el('li');
    item.append(link(text,url));
    files.append(item);
  };
  const prefix = task.room.startsWith('tweezer') ? catalog.release : lab.release;
  add('Room model · MuJoCo', prefix + task.room + '.zip');
  add('Python simulator and task runner', release + (continuous ? 'continuous-lab.zip' : 'measurement-lab.zip'));
  if (run) {
    const size = run.bytes ? ' (' + (run.bytes/1e6).toFixed(1) + ' MB)' : '';
    const label = continuous ? '' : 'Run ' + run.run + ' · ';
    add(label+'Controls, observations and motion'+size,release+trialID()+'.zip');
  }
}

function photos(angle) {
  const group = lab.models[task.room].group;
  let labels = lab.models[task.room].shots;
  let views;
  if (group === 'tweezer') {
    labels = {chip:'Open chip box',wafer:'Wafer carrier',chip_macro:'Chip pickup ridge',wafer_macro:'Wafer pickup notch'};
    views = Object.keys(labels);
  } else if (group === 'screw') {
    views = [task.task.split('.')[1], 'rack', 'screws', 'bits'];
  } else if (group === 'chip') {
    views = ['room', 'wet_deck', 'writer', 'spin_station', 'bake_rack'];
  } else if (task.task==='fab.etch_rinse') views = ['room','carrier','chamber','wet_deck','hood'];
  else views = ['room', 'carrier', 'bake_rack', 'chamber'];
  const base = (group === 'tweezer' ? './repeats/img/' : './furnished/img/photo/') + task.room + '/';
  const strip = $('strip');
  let current;
  function display(i) {
    current = (i + views.length) % views.length;
    const view = views[current];
    $('photo').src = base + view + '.webp';
    $('photo').alt = labels[view];
    $('hint').textContent = labels[view];
    for (const item of strip.children) item.removeAttribute('aria-current');
    strip.children[current].setAttribute('aria-current','true');
    save(address(key,null,current ? {angle:view} : {}));
  }
  for (const [i,view] of views.entries()) {
    const button = el('button');
    const picture = el('img');
    picture.src = base + view + '.webp';
    button.title = picture.alt = labels[view];
    button.append(picture);
    button.onclick = () => display(i);
    strip.append(button);
  }
  $('prev').onclick = () => display(current-1);
  $('next').onclick = () => display(current+1);
  display(Math.max(0,views.indexOf(angle)));
}

function faultTarget(fault) {
  if (fault.side) return fault.side+'_'+(fault.link || 'link7');
  if (task.task==='tweezer.transfer') return ['chip','wafer'].find(name=>fault.name.includes(name));
  if (task.task.startsWith('fab.')) return 'sample';
  if (task.task.startsWith('screw.')) return 'screw/'+task.task.split('.')[1];
}

function continuousVerdict() {
  const heading = el('h3','Continuous trial');
  const label = run.clean ? 'Clean pass' : status(run);
  heading.append(el('span',label,run.recovered?'recovered':run.success?'pass':'fail'));
  const reason = title(attempt.why);
  const used = clock.format(run.calls)+' requests · '+wall(run.elapsed_s)+' of wall time';
  const count = run.faults.length;
  const text = count+' recorded fault'+(count===1?'':'s');
  $('verdict').replaceChildren(heading,el('p',used),el('p',reason+' · '+text));
  if (attempt.grade.failure) $('verdict').append(el('p','Failure · '+title(attempt.grade.failure)));
  const restored = run.reconnected;
  if (restored) {
    const details = el('details');
    details.append(el('summary','Client reconnected at '+clock.format(restored.scene_s)+' s in simulation'));
    if (restored.captures_matched) {
      const requests = restored.calls+' request'+(restored.calls===1?'':'s');
      const checks = restored.frames+' observation'+(restored.frames===1?'':'s');
      details.append(el('p','Replaying '+requests+' reproduced the position and velocity hashes at '+checks+
        '. A fresh client resumed from the verified state.'));
    }
    details.append(el('p','The four-hour clock kept running from '+wall(restored.stopped_wall_s)+
      ' to '+wall(restored.resumed_wall_s)+' during the interruption. EOS-alpha lost its conversation context. '+
      'It received the recent controls and the current view.'));
    $('verdict').append(details);
  }
  if (count && run.windows_after_first_fault!=null) {
    const n = run.windows_after_first_fault;
    const time = attempt.grade.time_s-run.faults[0].time_s;
    const note = 'After the first fault, simulation time advanced by '+clock.format(time)+
      ' s. The recording includes '+clock.format(n)+' further observation'+(n===1?'':'s')+
      ' at later simulation times.';
    $('verdict').append(el('p',note));
  }
  $('faults').hidden = count===0;
  $('fault-count').textContent = 'Inspect faults in 3D · '+count;
  $('fault-list').replaceChildren();
  for (const fault of run.faults) {
    const when = fault.time_s;
    const item = el('li');
    const options = {t:when,follow:faultTarget(fault)};
    const jump = link(title(fault.name)+' · '+clock.format(when)+' s',address(key,run.run,options));
    localClick(jump,() => {
      open(key,run.run,options);
      $('viewer').scrollIntoView();
    });
    item.append(jump);
    const body = [fault.side,fault.link?.replaceAll('_',' ')].filter(Boolean).join(' ');
    const force = fault.load_N==null ? '' : clock.format(fault.load_N)+' N';
    const type = fault.recoverable===false ? 'Irreversible' : '';
    if (body || force || type) item.append(el('div',[body,force,type].filter(Boolean).join(' · ')));
    $('fault-list').append(item);
  }
}

function verdict() {
  measurements($('metrics'),task,attempt.grade);
  const chip = drops?.[trialID()+'-'+attempt.n];
  $('chip-count').hidden = !chip;
  if (chip) {
    const text = 'Chip lifts · '+chip.lifts.length+' / Drops · '+chip.falls.length;
    $('chip-count').replaceChildren(link(text+' ↓','#chip-tests'));
  }
  $('verdict').hidden = $('numbers').hidden = false;
  if (continuous) return continuousVerdict();
  const panel = $('verdict');
  const heading = el('h3','Run ' + run.run);
  const count = timeline.attempts.length;
  heading.append(el('span',run.success ? 'Passed on attempt ' + count : status(run),run.success ? 'pass' : 'fail'));
  const usage = count + (count===1?' attempt':' attempts') + ' · ' +
    clock.format(run.calls) + ' requests · ' + wall(run.elapsed_s);
  const reason = 'Attempt ' + attempt.n + ' · ' + title(attempt.why);
  panel.replaceChildren(heading,el('p',usage),el('p',reason));
  if (attempt.elapsed_s != null) panel.append(el('p','Time used on this attempt · ' + wall(attempt.elapsed_s)));
  if (attempt.why === 'force_limit' && attempt.grade.peak_link) {
    const g = attempt.grade;
    const side = g.peak_mean_N.left > g.peak_mean_N.right ? 'left' : 'right';
    panel.append(el('p',side + ' ' + g.peak_link[side] + ' · ' +
      clock.format(g.peak_mean_N[side]) + ' N averaged over 50 ms'));
  }
}

function message(text) {
  $('load').textContent = text;
  $('load').hidden = !text;
}

function failed(error) {
  pause();
  message('');
  const panel = el('div');
  panel.setAttribute('role','alert');
  const again = el('button','Try again');
  again.onclick = () => open(key,run.run,{attempt:attempt?.n,view:mode});
  panel.append(el('p',error.message),again);
  $('load').hidden = false;
  $('load').append(panel);
}

async function loadScene(room, active) {
  if (sceneID === room) return;
  const [module,doc,patch,response] = await Promise.all([
    import('../furnished/inspector.js'), readScene(room,lab.models[room],lab.media),
    room.startsWith('tweezer') ? json(catalog.media+'scene/'+room+'.gz') : null,
    inspector ? null : asset('./furnished/light/response.gz').then(r=>r.arrayBuffer())
  ]);
  if (!active()) return;
  if (patch) {
    doc.solids = doc.solids.filter(g=>!patch.ids.includes(g.body)).concat(patch.solids);
    Object.assign(doc.materials,patch.materials);
    Object.assign(doc.shots,patch.shots);
  }
  if (!inspector) inspector = await module.createInspector($('orbit'),response);
  await inspector.load(doc,active);
  if (!active()) return;
  scene = {shots:doc.shots, bodies:doc.bodies};
  sceneID = room;
}

function cameraOptions(options) {
  const angles = $('angle');
  angles.replaceChildren();
  for (const [id,shot] of Object.entries(scene.shots)) angles.add(new Option(shot.title,id));
  angles.value = Object.hasOwn(scene.shots,options.angle) ? options.angle : 'robot';
  if (inspectFrame != null) {
    angles.add(new Option('Film camera · ' + film.cameras[inspectFrame].title,'film'));
    if (!options.angle || options.angle==='film') angles.value='film';
  }
  const follow = $('follow');
  const size = task.task.split('.')[1];
  const tracks = {
    chassis:'Mobile base', left_link7:'Left wrist', right_link7:'Right wrist',
    wafer:'Wafer', chip:'Chip', sample:'Sample', pick:'Pickup tool',
    ['screw/'+size]:'Screw', ['driver/'+size]:'Driver',
    ...readings.toolLabels
  };
  for (const fault of run.faults || []) {
    const target = faultTarget(fault);
    if (target && !tracks[target]) tracks[target] = target.replaceAll('_',' ');
  }
  follow.replaceChildren(new Option('Free camera',''));
  for (const [id,label] of Object.entries(tracks)) {
    const target = readings.toolLabels[id] || label.toLowerCase();
    if (scene.bodies.includes(id)) follow.add(new Option('Follow ' + target,id));
  }
  follow.value = options.follow ?? (angles.value === 'robot' ? 'chassis' : '');
  if (follow.selectedIndex<0) follow.value = '';
  $('robot').checked = options.robot !== 'hide';
}

function setCamera() {
  yaw = null;
  const id = $('follow').value;
  const pose = frame.pose[scene.bodies.indexOf(id)];
  if (id === 'chassis') $('angle').value = 'robot';
  if (id && id !== 'chassis' && pose) {
    const tool = readings.toolLabels[id];
    const target = tool ? graspPoint(pose) : pose.slice(0,3);
    const hand = /^(left|right)_/.test(id);
    const reach = tool || hand ? .19 : id === 'chip' || id.startsWith('screw/') ? .095 : .31;
    const direction = task.room.startsWith('wafer') ? [1,1,1] : [1,-1,1];
    if (tool || hand) direction[1] *= -1;
    inspector.view({target,eye:target.map((value,i)=>value+direction[i]*reach),lens:52});
    if (!$('angle').querySelector('[value="tracking"]')) {
      const option = new Option('Tracking view','tracking');
      option.disabled = true;
      $('angle').add(option);
    }
    $('angle').value='tracking';
  } else if ($('angle').value==='film') inspector.view(film.cameras[inspectFrame]);
  else inspector.view($('angle').value);
  inspector.showRobot($('robot').checked);
  track();
}

function track() {
  const id = $('follow').value;
  const pose = frame.pose[scene.bodies.indexOf(id)];
  if (!id || !pose) return;
  const point = readings.toolLabels[id] ? graspPoint(pose) : pose.slice(0,3);
  if (id !== 'chassis') return inspector.focus(point);
  point[2] += .92;
  const [w,x,y,z] = pose.slice(3);
  const next = Math.atan2(2*(w*z+x*y),1-2*(y*y+z*z));
  inspector.focus(point,yaw == null ? 0 : next-yaw);
  yaw = next;
}

// Camera frames are uniformly spaced in the video, but a run can contain
// several observations at the same instant in simulation.
function sampleIndex(time) {
  const index = attempt.samples.findIndex(s => s>=time);
  return index < 0 ? attempt.samples.length-1 : index;
}

function inspectOptions(index) {
  return {attempt:attempt.n, frame:index, angle:'film', t:film.film.times[index]};
}

function show(position, moveVideo = true) {
  const value = Math.max(0,Math.min(Number(seek.max),Number(position) || 0));
  seek.value = value;
  if (mode === 'film') {
    const index = Math.round(value);
    const {times,fps,cuts} = film.film;
    seconds = times[index];
    if (moveVideo) video.currentTime = (index+.02)/fps;
    const cut = cuts.findLast(c => c.at*fps <= index+.001);
    $('hint').textContent = cut.name + ' · Frame ' + (index+1) + ' of ' + times.length +
                            ' · Times are simulation seconds.';
    $('inspect').href = address(key,run.run,inspectOptions(index));
  } else if (mode === 'cameras') {
    const index = Math.round(value);
    seconds = attempt.samples[index];
    if (moveVideo) video.currentTime = (attempt.first + index + .02)/3;
    $('hint').textContent = 'Observation ' + (index+1) + ' of ' + attempt.samples.length +
      ' · Mast above, left and right wrists below. Normal playback shows three observations per second.';
  } else {
    seconds = value;
    const move = inspectFrame != null && seconds === film.film.times[inspectFrame] ?
                 film.source_moves[inspectFrame] : null;
    frame = motion.at(attempt.n,seconds,move);
    inspector.pose(frame);
    track();
  }
  $('time').value = clock.format(seconds) + ' / ' + clock.format(attempt.grade.time_s) + ' s';
  readings.show(seconds);
}

function events() {
  const items = mode==='film' ? film.film.cuts : [
    {name:'start',time:0,i:attempt.first}, ...attempt.events,
    {name:attempt.why,time:attempt.grade.time_s,i:attempt.first+attempt.samples.length-1}
  ];
  $('events').replaceChildren();
  for (const event of items) {
    const index = mode==='film' ? Math.round(event.at*film.film.fps) : event.i - attempt.first;
    const item = link(title(event.name),bookmark(event.time,index));
    item.append(el('span',clock.format(event.time)+' s'));
    localClick(item,() => {
      pause();
      show(mode==='motion' ? event.time : index);
      save(bookmark());
    });
    $('events').append(item);
  }
}

function pause() {
  cancelAnimationFrame(animation);
  animation = 0;
  video.pause();
  $('play').textContent = 'Play';
}

function togglePlay() {
  if (animation) {
    pause();
    save(bookmark());
    return;
  }
  if (+seek.value >= +seek.max) show(0);
  $('play').textContent = 'Pause';
  let previous = performance.now();
  if (mode !== 'motion') {
    const active = token;
    video.playbackRate = +$('speed').value;
    video.play().catch(error => {if (active===token && animation) failed(error);});
  }
  function tick(now) {
    if (mode === 'film') show(Math.floor(video.currentTime*film.film.fps+1e-5),false);
    else if (mode === 'cameras') show(Math.floor(video.currentTime*3+1e-5)-attempt.first,false);
    else show(seconds + Math.min(.2,(now-previous)/1000)*Number($('speed').value));
    previous = now;
    if (+seek.value >= +seek.max) {
      pause();
      show(+seek.max);
      save(bookmark());
    } else animation = requestAnimationFrame(tick);
  }
  animation = requestAnimationFrame(tick);
}

async function replay(options, active) {
  if (Array.from($('speed').options).some(item=>item.value===options.speed)) $('speed').value=options.speed;
  const id = trialID();
  const url = catalog.media + 'trials/' + id;
  if (timeline?.id !== id) {
    message('Loading attempt history…');
    const data = await json(url + '.json');
    if (!active()) return;
    timeline = {...data, id};
  }
  const useFilm = run.film && (mode === 'film' || options.frame != null);
  if (useFilm && film?.id !== id) {
    message('Loading highlight camera positions…');
    const data = await json(url + '.film.json');
    if (!active()) return;
    film = {...data, id};
  }
  inspectFrame = null;
  if (useFilm && mode==='motion' && film.cameras[Number(options.frame)]) {
    inspectFrame = Number(options.frame);
  }
  const attempts = timeline.attempts;
  const chosen = useFilm ? film.film.attempt : Number(options.attempt);
  attempt = attempts.find(a => a.n === chosen) ||
            attempts.find(a => a.n === timeline.top) || attempts.at(-1);
  const measured = run.grips || run.loads;
  if (options.at==='pickup' && !measured?.includes(attempt.n)) {
    attempt = attempts.find(a => measured?.includes(a.n)) || attempt;
  }
  $('attempt').replaceChildren(...attempts.map(a => new Option('Attempt ' + a.n + ' · ' + title(a.why), a.n)));
  $('attempt').value = attempt.n;
  $('run-label').textContent = 'Run ' + run.run;
  $('which').hidden = continuous;
  verdict();
  const loadForces = readings.load(run.loads?.includes(attempt.n) ?
    catalog.media + 'loads/' + id + '-' + attempt.n + '.json.gz' : null);

  function ready(position) {
    show(position);
    if (mode === 'motion') setCamera();
    events();
    message('');
    $('controls').hidden = false;
    $('play').disabled = !(Number(seek.max)>0);
    save(bookmark());
  }

  if (mode !== 'motion') {
    const highlights = mode === 'film';
    message(highlights ? 'Opening highlights…' : 'Opening robot cameras…');
    video.hidden = false;
    seek.max = (highlights ? film.film.times : attempt.samples).length-1;
    seek.step = 1;
    const sample = highlights ? options.frame || 0 : options.sample ?? sampleIndex(Number(options.t) || 0);
    const path = url + (highlights ? '.film.mp4' : '.mp4');
    if (highlights) {
      $('inspect').hidden = false;
      localClick($('inspect'), () => open(key,run.run,inspectOptions(Number(seek.value))));
    }
    video.onerror = () => {if (active()) failed(Error('The video could not load.'));};
    if (video.dataset.url === path && video.readyState>=1) {
      await loadForces;
      if (active()) ready(sample);
    }
    else {
      // Some media hosts ignore Range. A local URL supports exact seeking
      // to a cut or a later attempt even on those hosts.
      const [clip] = await Promise.all([asset(path).then(r=>r.blob()), loadForces]);
      if (!active()) return;
      if (video.dataset.url) URL.revokeObjectURL(video.src);
      video.onloadedmetadata = () => {if (active()) ready(sample);};
      video.dataset.url = path;
      video.src = URL.createObjectURL(clip);
      video.load();
    }
    return;
  }
  message('Loading the 3D room and robot motion…');
  $('orbit').hidden = false;
  const [tracks] = await Promise.all([
    motionID === id ? motion : loadMotion(url+'.gz'),
    loadScene(task.room,active),
    loadForces
  ]);
  if (!active()) return;
  motionID = id;
  motion = tracks;
  seek.max = motion.duration(attempt.n);
  seek.step = 'any';
  if (options.at==='pickup') {
    const grab = readings.firstGrab();
    if (grab) Object.assign(options,{follow:grab.tool,t:grab.time_s});
  }
  cameraOptions(options);
  $('actions').hidden = false;
  $('hint').textContent = 'Drag to orbit, scroll or pinch to zoom, double-click to focus. The replay follows simulation time.';
  const instant = inspectFrame == null ? 0 : film.film.times[inspectFrame];
  ready(options.t != null ? Number(options.t) : instant);
}

async function open(trial, number, options = {}) {
  if (trial===probeKey) {
    location.href = trialURL(trial,Boolean(number));
    return;
  }
  const revision = ++token;
  const active = () => revision === token;
  pause();
  readings.load(null);
  message('');
  video.onloadedmetadata = video.onerror = null;
  $('hint').textContent = '';
  $('events').replaceChildren();
  $('strip').replaceChildren();
  for (const id of ['controls','actions','which','numbers','verdict','faults','video','orbit','inspect']) $(id).hidden = true;
  const previous = key;
  key = trial;
  task = lab.tasks[key];
  const available = (scores[key] || []).filter(r=>r.complete);
  run = available.find(r=>r.run === Number(number));
  const overview = !run;
  mode = overview ? 'photos' : options.view==='cameras' ? 'cameras' : 'motion';
  if (run?.film && (options.view==='film' || !Object.keys(options).length)) mode='film';
  attempt = null;
  inspectFrame = null;
  seconds = 0;
  $('photo').hidden = $('prev').hidden = $('next').hidden = !overview;
  for (const button of $('tabs').children) {
    if (button.dataset.view === mode) button.setAttribute('aria-current','true');
    else button.removeAttribute('aria-current');
    button.disabled = !available.length && button.dataset.view !== 'photos';
    if (button.dataset.view==='film') button.hidden = run ? !run.film : !available.some(r=>r.film);
  }
  if (trial !== previous || overview) {
    $('prompt').open = $('feedback').open = overview;
    $('numbers').open = !overview;
    $('files').open = false;
  } else if (!options.attempt) {
    $('numbers').open = true;
    $('feedback').open = $('prompt').open = false;
  }
  $('trial').value = key;
  $('id').textContent = task.task;
  $('rate').textContent = continuous ? status(available[0]) :
    'First attempt ' + fraction(available,'first') + ' · Within 4 h ' + fraction(available,'success');
  $('goal').textContent = task.goal;
  $('cases').hidden = task.task !== 'tweezer.transfer';
  if (continuous) {
    $('assignment').hidden = false;
    $('full-prompt').href = catalog.media+'assignments/'+key+'.txt';
    $('command-set').href = catalog.media+'assignments/'+key+'.json';
    $('cases').querySelector('a').href = '?trial='+key+'#pickup';
  } else $('notes').textContent = catalog.experience[key];
  $('baseline').href = './furnished.html?trial=' + key + '&mode=trial';
  runLinks($('runs'),key,run?.run);
  for (const row of $('scores').rows) row.toggleAttribute('data-selected',row.dataset.trial===key);
  downloads();
  document.title = name(task) + ' · ' + $('study-title').textContent + ' · Quantum Lab';
  if (overview) return photos(options.angle);
  try {
    await replay(options,active);
  } catch (error) {
    if (active()) failed(error);
  }
}

function bind() {
  window.addEventListener('hashchange', () => {
    if (animation && ['#forces','#pickup','#chip-tests','#results'].includes(location.hash)) {
      pause();
      save(bookmark());
    } else if (location.hash==='#forces') save(location.search);
  });
  $('model-choice').addEventListener('change', () => {
    if (location.hash==='#forces') save(location.search);
  });
  const narrow = window.matchMedia('(max-width:930px)');
  function placeReadings() {
    const slot = narrow.matches || document.fullscreenElement ? $('controls') : $('verdict');
    slot.after($('forces-now'));
  }
  narrow.addEventListener('change',placeReadings);
  document.addEventListener('fullscreenchange',placeReadings);
  placeReadings();
  $('trial').onchange = () => open($('trial').value);
  $('attempt').onchange = () => open(key,run.run,{
    view:mode==='film'?'motion':mode, attempt:$('attempt').value, angle:$('angle').value,
    follow:mode==='motion' && $('angle').value!=='film' ? $('follow').value : undefined,
    robot:$('robot').checked?'show':'hide'
  });
  for (const button of $('tabs').children) button.onclick = () => {
    const view = button.dataset.view;
    if (view === mode) return;
    if (view === 'photos') return open(key);
    const record = run || scores[key].find(r=>r.complete && (view!=='film' || r.film));
    const options = {view,attempt:attempt?.n,t:seconds};
    if (mode==='film' && view==='motion' && !$('controls').hidden) Object.assign(options, inspectOptions(+seek.value));
    if (view==='film' && inspectFrame != null) options.frame=inspectFrame;
    open(key,record.run,options);
  };
  $('angle').onchange = () => {
    $('follow').value = $('angle').value==='robot' ? 'chassis' : '';
    setCamera();
    events();
    save(bookmark());
  };
  $('follow').onchange = () => {
    if ($('follow').value) setCamera();
    events();
    save(bookmark());
  };
  $('robot').onchange = () => {
    inspector.showRobot($('robot').checked);
    events();
    save(bookmark());
  };
  $('play').onclick = togglePlay;
  $('speed').onchange = () => {
    if (mode!=='motion') video.playbackRate=+$('speed').value;
    save(bookmark());
  };
  seek.oninput = () => {pause();show(seek.value);};
  seek.onchange = () => save(bookmark());
  $('full-screen').hidden = !document.fullscreenEnabled;
  $('full-screen').onclick = () => document.fullscreenElement ?
    document.exitFullscreen() : $('viewer').requestFullscreen();
}

async function main() {
  if (continuous) continuousPage();
  let chip;
  [catalog,lab,scores,chip] = await Promise.all([
    json('./repeats/catalog.json'), json('./furnished/catalog.json'),
    json(continuous?'./repeats/continuous.json':'./repeats/scores.json'),
    json('./repeats/chip.json').catch(()=>null)
  ]);
  const keys = continuous ? [...Object.keys(lab.tasks),probeKey] : Object.keys(catalog.experience);
  if (continuous) {
    for (const key of keys) scores[key] = scores[key] ? [scores[key]] : [];
  }
  release = continuous ? new URL('../continuous-lab-v1/',catalog.release).href : catalog.release;
  report(keys);
  if (chip) drops=chipChecks(chip,continuous,scores,address,release);
  else $('drop-count').textContent='Could not load the chip contact checks.';
  bind();
  $('startup').hidden = true;
  $('panel').hidden = false;
  search.delete('study');
  const {trial:requested, run:number, ...options} = Object.fromEntries(search);
  const trial = keys.includes(requested) ? requested : 'tweezer.transfer-0';
  await open(trial,number,options);
  if (['#results','#pickup','#forces','#chip-tests','#panel'].includes(location.hash)) $(location.hash.slice(1))?.scrollIntoView();
}

main().catch(error => {
  $('startup').hidden = false;
  $('startup').textContent = 'Could not open the results. ' + error.message;
});
