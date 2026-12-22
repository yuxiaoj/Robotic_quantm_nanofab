import {el, link, wall} from '../furnished/report.js';
import {asset, json} from '../furnished/loader.js';
import {best, description, imagesPath, jointResults, modelName, physicsChecks, robotResults, trialID, trialLink} from './results.js?v=5';

const $ = id => document.getElementById(id);
const video = $('video');
const cameras = {overhead:'Overhead', left_wrist:'Left wrist', right_wrist:'Right wrist'};
const names = {
  door_open:'Door open', holder_taken:'Holder removed', at_port:'Holder at port',
  pin_in_slot:'Guide pin in slot', airlock_stop:'Airlock stop', airlock_pumped:'Airlock pumped',
  turned:'Holder rotated', inserted:'Holder inserted', door_closed:'Door closed',
  sleeve_on_stage:'Sleeve on stage', thread_caught:'Thread engaged', holder_seated:'Holder seated',
  height_checked:'Height checked', gauge_removed:'Gauge removed',
  no_tool_call:'Model ended its turn without a tool call', direct_reset:'Model requested a reset',
  part_dropped:'Part dropped', robot_contact_with_sample:'Robot touched sample',
  specimen_end_touched:'Holder tip touched its storage tube', force_limit:'Force limit exceeded',
  cost_cap:'Spending limit', infrastructure:'Gateway rejected request'
};
const wording = key => names[key] || key.replaceAll('_',' ');
const number = new Intl.NumberFormat('en',{maximumFractionDigits:3});
const locationQuery = () => new URLSearchParams(location.search);
const source = path => data.media + path;
let data, room, trial, attempt, index, mode, camera, selected;
let pending = 0;
let playing = false;
let movieURL;
let trajectoryFile, trajectories;

function save(changes) {
  const p = locationQuery();
  for (const [key,value] of Object.entries(changes)) {
    if (value==null) p.delete(key);
    else p.set(key,value);
  }
  history.replaceState(null,'','?'+p+location.hash);
}

function options(id, items, choice) {
  const select = $(id);
  select.replaceChildren(...items.map(([key,label])=>new Option(label,key)));
  if (choice!=null) select.value = choice;
  select.hidden = false;
}

function loading(message, retry) {
  const overlay = $('load');
  overlay.hidden = !message;
  overlay.replaceChildren();
  if (!message) return;
  const area = el('div');
  area.append(el('p',message));
  if (retry) {
    const button = el('button','Try again');
    button.onclick = retry;
    area.append(button);
    area.setAttribute('role','alert');
  }
  overlay.append(area);
}

function pause() {
  playing = false;
  $('play').textContent = 'Play';
}

function clearViewer() {
  pending++;
  pause();
  video.onloadedmetadata = video.ontimeupdate = video.onseeked = video.onpause = video.onerror = null;
  video.pause();
  if (movieURL) {
    video.removeAttribute('src');
    video.load();
    URL.revokeObjectURL(movieURL);
    movieURL = null;
  }
  for (const id of ['photo','triptych','video','prev','next','angle','chapter','attempt','match','controls','command']) {
    $(id).hidden = true;
  }
  $('events').replaceChildren();
  $('strip').replaceChildren();
  $('triptych').replaceChildren();
  $('robot-controls').hidden = mode!=='trial';
  $('original').hidden = true;
  $('hint').textContent = '';
  loading('');
}

function setOriginal(path, label) {
  const a = $('original');
  a.href = source(path);
  a.textContent = label;
  a.hidden = false;
}

function metrics(grade,title) {
  $('numbers').querySelector('summary').textContent = title;
  $('metrics').replaceChildren();
  function add(label,value) {
    if (value==null || Array.isArray(value)) return;
    if (typeof value==='object') {
      for (const [key,reading] of Object.entries(value)) add(key+' '+label,reading);
      return;
    }
    const name = wording(label).replace(/ (deg|mm|N|m|s)$/, ' ($1)');
    let reading = typeof value==='number' ? number.format(value) : wording(String(value));
    if (typeof value==='boolean') reading = value ? 'Yes' : 'No';
    $('metrics').append(el('dt',name[0].toUpperCase()+name.slice(1)),el('dd',reading));
  }
  for (const [key,value] of Object.entries(grade)) add(key,value);
}

function showOutcome(trials) {
  const outcome = $('verdict');
  outcome.replaceChildren();
  const total = room.milestones.length;
  const reference = room.reference;
  if (mode==='photos') {
    const valid = trials.filter(t=>t.counted);
    const top = valid.reduce((a,b)=>best(a).done.length>=best(b).done.length ? a:b);
    const stats = el('div',null,'counts');
    const achieved = best(top).done.length;
    for (const [count,label] of [
      [valid.filter(t=>t.success).length+' / '+valid.length,'Robot trials passed'],
      [achieved+' / '+total,'Best robot milestones']
    ]) {
      const item = el('span');
      item.append(el('strong',count),label);
      stats.append(item);
    }
    const opened = valid.filter(t=>best(t).done.includes('door_open')).length;
    const progress = selected==='tem' ? ' opened the enclosure.' :
      ' opened the chamber. GPT-6.3 Astra also placed the sleeve on the stage.';
    const actions = el('div',null,'links');
    const demo = link('Watch reference →','?room='+selected+'&mode=reference#panel');
    demo.dataset.open = 'reference';
    actions.append(trialLink(top,'Watch best attempt →'),demo);
    outcome.append(stats,el('p',opened+' of '+valid.length+' models'+progress),actions);
  } else if (mode==='reference') {
    outcome.append(el('h3','Scripted reference · '+reference.grade.milestones.length+' / '+total,'pass'));
    const steps = el('ul');
    for (const milestone of room.milestones) {
      steps.append(el('li',wording(milestone)+' · '+reference.times[milestone]+' s'));
    }
    outcome.append(steps);
  } else {
    const verdict = trial.counted ? 'Goal missed · Cost cap reached' : 'Excluded pilot · HTTP 413';
    outcome.append(el('h3',verdict,'fail'),el('p',trial.model));
    const count = trial.attempts.length;
    const tallies = trial.calls+' requests · '+trial.moves+' moves · '+count+' attempt'+(count===1?'':'s');
    outcome.append(el('p',tallies+' · '+wall(trial.elapsed_s)+' · $'+trial.usd.toFixed(2)));
    const ending = el('div');
    ending.id = 'ending';
    outcome.append(ending);
    attemptOutcome();
  }
  if (mode!=='trial') metrics(reference.grade,'Reference measurements');
  const files = mode==='trial' ? [...trial.files,...room.files] : room.files;
  $('downloads').replaceChildren();
  for (const entry of files) {
    const item = el('li');
    const a = link(entry.label,source(entry.href));
    a.target = '_blank';
    a.rel = 'noopener';
    item.append(a);
    $('downloads').append(item);
  }
}

function attemptOutcome() {
  const ending = $('ending');
  const label = 'Attempt '+attempt.n+' · '+attempt.done.length+' / '+room.milestones.length+' milestones';
  ending.replaceChildren(el('p',label,'progress'));
  if (attempt.done.length) ending.append(el('p',attempt.done.map(wording).join(' · ')));
  const end = attempt===trial.attempts.at(-1) ? 'Trial ended' : 'Scene reset';
  ending.append(el('p',end+' · '+wording(attempt.end)));
  if (attempt.failure==='force_limit') {
    const grade = attempt.grade;
    const side = grade.peak_mean_N.left > grade.peak_mean_N.right ? 'left' : 'right';
    const part = side+' '+wording(grade.peak_link[side]).replace('link','arm link ');
    ending.append(el('p','Peak over 50 ms · '+number.format(grade.peak_mean_N[side])+' N on '+part+' (35 N limit)'));
  }
  if (attempt.failure==='specimen_end_touched') {
    ending.append(el('p','The rule used during this trial penalized contact with the holder’s own tube. The current TEM rule allows it.'));
  }
  if (attempt.failure) {
    const button = el('button','Inspect fault');
    button.onclick = () => {
      const fault = attempt.frames.find(f=>f.failure);
      change({cam:'all',attempt:attempt.n,observation:fault.k,t:null});
      $('panel').scrollIntoView();
    };
    ending.append(button);
  }
  metrics(attempt.grade,'Attempt '+attempt.n+' · final measurements');
}

async function picture(url,label) {
  const photo = $('photo');
  photo.hidden = false;
  photo.alt = label;
  photo.src = source(url);
  setOriginal(url,'Full image');
  await photo.decode();
}

async function photoView(key) {
  const token = ++pending;
  const view = room.views.find(w=>w.key===key) || room.views[0];
  for (const btn of $('strip').children) {
    current(btn,btn.dataset.angle===view.key);
  }
  const strip = $('strip');
  const active = strip.querySelector('[aria-current]');
  strip.scrollLeft = active.offsetLeft-strip.offsetLeft-(strip.clientWidth-active.offsetWidth)/2;
  $('angle').value = view.key;
  loading('Loading room view…');
  try {
    await picture(view.img,view.title);
    if (token===pending) loading('');
  } catch {
    if (token===pending) loading('Unable to load this image.',()=>photoView(view.key));
  }
}

function photos(key) {
  $('stage').dataset.kind = 'photo';
  $('next').hidden = $('prev').hidden = false;
  const titles = {
    room:'Room overview', plan:'Cutaway from above', robot:'YAM-7 Duo at start',
    bench:'Holder loading bench', holders:'Single- and double-tilt holders',
    column:'Open TEM enclosure', port:'Holder port',
    prep:'Sample preparation bench', kit:'Holders, driver and MAX gauge',
    scope:'Helios 5 UX', stage:'Open chamber door', mount:'Stage and threaded mount'
  };
  options('angle',room.views.map(w=>[w.key,titles[w.key]||w.title]));
  for (const view of room.views) {
    const button = el('button');
    button.title = view.title;
    button.dataset.angle = view.key;
    const thumbnail = el('img');
    thumbnail.alt = view.title;
    thumbnail.src = source(view.thumb);
    button.append(thumbnail);
    button.onclick = () => choosePhoto(view.key);
    $('strip').append(button);
  }
  photoView(key);
}

function choosePhoto(key) {
  save({angle:key});
  photoView(key);
}

// Times in a room film span several attempts. Camera indices run across
// the entire trial, but observation numbers start at one after each reset.
function filmPosition(seconds) {
  const {fps,frames} = trial.film.timing;
  const movieFrame = Math.floor(seconds*fps+1e-6);
  const i = frames[Math.min(movieFrame,frames.length-1)];
  const active = trial.attempts.find(a=>a.frames.at(-1).i>=i);
  return {active, observation:i-active.frames[0].i+1};
}

function changeCamera(cam) {
  if (camera==='film') {
    const {active, observation} = filmPosition(video.currentTime);
    change({cam,attempt:active.n,observation,t:null});
  } else if (cam==='film') {
    const {observations,fps} = trial.film.timing;
    const movieFrame = observations[attempt.frames[index].i];
    const seconds = movieFrame==null ? 0 : (movieFrame+0.1)/fps;
    change({cam,t:seconds.toFixed(3),attempt:null,observation:null});
  } else {
    change({cam});
  }
}

async function film(record, at) {
  const token = pending;
  $('stage').dataset.kind = 'video';
  const path = record.video[0].src;
  setOriginal(path,'MP4');
  const chapters = record.steps || record.marks;
  options('chapter',chapters.map(c=>{
    let label = c.title || c.label;
    if (c.attempt && !label.startsWith('Attempt ')) {
      label = 'Attempt '+c.attempt+' · '+wording(c.label.replaceAll(' ','_'));
    }
    return [c.t,label+' · '+c.t+' s'];
  }));
  $('chapter').disabled = true;
  if (mode==='reference') {
    $('hint').textContent = 'Scripted object movements. The simulation checks each milestone.';
  } else {
    $('hint').textContent = 'External camera · '+record.speed+'× scene speed. Robot cameras show the nearest recorded observation.';
    if (record.timing.observations.includes(null)) {
      $('hint').append(' Some resets with no movement appear only in the robot cameras.');
    }
  }
  loading('Loading replay…');
  const fail = () => {
    if (pending===token) loading('Unable to load the video.',render);
  };
  try {
    const blob = await (await asset(source(path))).blob();
    if (pending!==token) return;
    movieURL = URL.createObjectURL(new Blob([blob],{type:'video/mp4'}));
    video.onerror = fail;
    video.ontimeupdate = () => {
      if (token!==pending) return;
      const chapter = chapters.findLastIndex(c=>c.t<=video.currentTime+.001);
      $('chapter').selectedIndex = Math.max(chapter,0);
      if (mode==='trial') {
        const {active} = filmPosition(video.currentTime);
        if (active!==attempt) {
          attempt = active;
          attemptOutcome();
        }
      }
    };
    video.onloadedmetadata = () => {
      if (at>0) video.currentTime = Math.min(video.duration,at);
      $('chapter').disabled = false;
      $('match').hidden = mode!=='trial';
      loading('');
    };
    video.onseeked = video.onpause = () => save({t:video.currentTime.toFixed(6)});
    video.hidden = false;
    video.src = movieURL;
  } catch {
    fail();
  }
}

function targets(action) {
  return Object.entries(action).map(([field,value])=>{
    if (value.joints) {
      const pairs = value.joints.map(([joint,radians])=>joint+' → '+radians);
      return field+' joint angles (rad)\n'+pairs.join('  ·  ');
    }
    return field+' '+JSON.stringify(value);
  }).join('\n');
}

async function command(frame) {
  const token = pending;
  const lines = ['Frame '+frame.i+' in the joint targets file',targets(frame.action)];
  $('targets').textContent = lines.join('\n');
  $('points').hidden = true;
  if (!frame.waypoints || !$('command').open) return;
  const path = $('commands').href;
  if (trajectoryFile!==path) {
    trajectoryFile = path;
    trajectories = json(path);
  }
  $('targets').append('\nLoading trajectory…');
  try {
    const commands = await trajectories;
    if (token!==pending) return;
    const points = commands[frame.i].trajectory;
    const slider = $('waypoint');
    slider.max = points.length-1;
    slider.value = 0;
    slider.disabled = points.length===1;
    slider.oninput = () => {
      const i = Number(slider.value);
      const {at,...pose} = points[i];
      $('point').textContent = (i+1)+' / '+points.length+' · +'+at+' s';
      $('targets').textContent = [...lines,targets(pose)].join('\n');
    };
    slider.oninput();
    $('points').hidden = false;
  } catch {
    if (path===trajectoryFile) trajectoryFile = null;
    if (token===pending) $('targets').textContent = lines.join('\n')+'\nReopen this panel to retry the trajectory download.';
  }
}

async function observation(indexToShow) {
  const token = ++pending;
  index = Math.max(0,Math.min(attempt.frames.length-1,indexToShow));
  const frame = attempt.frames[index];
  const prefix = trial.folder+'/rgb/'+String(frame.i).padStart(4,'0')+'-';
  $('seek').value = index;
  $('time').textContent = 'Observation '+frame.k+' / '+attempt.total;
  const details = ['Scene '+frame.t+' s',frame.done.length+' / '+room.milestones.length+' milestones'];
  if (frame.wall!=null) details.push(wall(frame.wall)+' at model response');
  if (trial.film.timing.observations[frame.i]==null) details.push('Camera-only attempt');
  if (frame.failure) details.push(wording(frame.failure));
  $('hint').textContent = details.join(' · ');
  $('command').hidden = frame.action==null;
  if (frame.action) command(frame);
  if (frame.usd!=null) $('hint').append(' · $'+frame.usd.toFixed(2));
  save({attempt:attempt.n,observation:frame.k});
  try {
    if (camera==='all') {
      const imgs = [...$('triptych').querySelectorAll('img')];
      for (const im of imgs) im.src = source(prefix+im.dataset.camera+'.jpg');
      await Promise.all(imgs.map(im=>im.decode()));
    } else {
      await picture(prefix+camera+'.jpg',cameras[camera]+' camera · '+frame.t+' s');
    }
    if (pending!==token) return;
    loading('');
    if (index===attempt.frames.length-1) pause();
    if (playing) setTimeout(()=>{
      if (playing && pending===token) observation(index+1);
    },700);
  } catch {
    if (pending!==token) return;
    pause();
    loading('Unable to load this observation.',()=>observation(index));
  }
}

function robotCameras(frameNumber) {
  const all = camera==='all';
  $('stage').dataset.kind = all ? 'all' : 'camera';
  options('attempt',trial.attempts.map(a=>[a.n,'Attempt '+a.n+' · '+a.total+
    (a.total===1?' observation':' observations')+' · '+wording(a.end)]),attempt.n);
  $('controls').hidden = false;
  $('seek').max = attempt.frames.length-1;
  $('play').disabled = $('seek').disabled = attempt.frames.length<=1;
  $('commands').href = source(trial.folder+'/actions.json');
  if (all) {
    $('triptych').hidden = false;
    for (const [key,title] of Object.entries(cameras)) {
      const button = el('button');
      const img = el('img');
      img.dataset.camera = key;
      img.alt = '';
      button.append(img,el('span',title));
      button.onclick = () => change({cam:key});
      $('triptych').append(button);
    }
  }
  const seen = new Set();
  attempt.frames.forEach((frame,i)=>{
    for (const key of [...frame.done,frame.failure].filter(Boolean)) {
      if (seen.has(key)) continue;
      seen.add(key);
      const button = el('button',wording(key)+' · '+frame.t+' s');
      button.onclick = () => { pause(); observation(i); };
      $('events').append(button);
    }
  });
  observation(attempt.frames.findIndex(f=>f.k===frameNumber));
}

function current(tab, active) {
  if (active) tab.setAttribute('aria-current','true');
  else tab.removeAttribute('aria-current');
}

function render() {
  const p = locationQuery();
  selected = p.get('room')==='sem' ? 'sem':'tem';
  room = data.rooms[selected];
  mode = ['trial','reference'].includes(p.get('mode')) ? p.get('mode') : 'photos';
  clearViewer();
  for (const b of $('rooms').children) current(b,b.dataset.room===selected);
  for (const b of $('tabs').children) current(b,b.dataset.mode===mode);
  [$('task-title').textContent,$('objective').textContent] = description[selected];
  const task = p.get('task');
  const available = data.joint.rows.some(r=>r.task===task && task.startsWith(selected));
  $('instrument-viewer').href = imagesPath(available ? task : selected==='tem' ? 'tem_bench.st_load' : 'sem.clamp');
  $('robot-viewer').href = './physical-em.html?task=' + (selected==='tem' ? 'tem_room.insert' : 'sem_room.mount');
  $('task-id').textContent = room.task;
  $('goal').textContent = room.goal;
  const trials = data.trials.filter(t=>t.room===selected);
  trial = trials.find(t=>trialID(t)===p.get('trial')) || trials[0];
  attempt = trial.attempts.find(a=>a.n===Number(p.get('attempt'))) || best(trial);
  const at = Math.max(0,Number(p.get('t')) || 0);
  if (mode==='photos') photos(p.get('angle'));
  if (mode==='reference') film(room.reference,at);
  if (mode==='trial') {
    options('source',trials.map(t=>[trialID(t),modelName(t)+(t.counted?'':' · excluded pilot')]),trialID(trial));
    const views = {film:'Room film', ...cameras, all:'All three cameras'};
    camera = Object.hasOwn(views,p.get('cam')) ? p.get('cam'):'film';
    options('camera',Object.entries(views),camera);
    if (camera==='film') {
      attempt = filmPosition(at).active;
      film(trial.film,at);
    } else {
      robotCameras(Number(p.get('observation')));
    }
  }
  showOutcome(trials);
}

function change(fields) {
  save(fields);
  render();
}

function step(offset) {
  if (mode==='photos') {
    const n = room.views.length;
    choosePhoto(room.views[($('angle').selectedIndex+offset+n)%n].key);
  } else if (mode==='trial' && camera!=='film') {
    pause();
    observation(index+offset);
  }
}

function controls() {
  for (const btn of $('rooms').children) btn.onclick = () => {
    const room = btn.dataset.room;
    const peer = data.trials.find(t=>t.room===room && t.model===trial.model && t.counted);
    change({room, angle:null, t:null, trial:peer ? trialID(peer):null, attempt:null, observation:null});
  };
  for (const btn of $('tabs').children) btn.onclick = () => change({mode:btn.dataset.mode,t:null});
  $('angle').onchange = () => choosePhoto($('angle').value);
  $('source').onchange = () => change({trial:$('source').value, t:null, attempt:null, observation:null});
  $('camera').onchange = () => changeCamera($('camera').value);
  $('match').onclick = () => changeCamera('all');
  $('chapter').onchange = () => { video.currentTime = Number($('chapter').value); };
  $('attempt').onchange = () => change({attempt:$('attempt').value,observation:null});
  $('command').ontoggle = () => {
    if (!$('command').hidden && $('command').open) command(attempt.frames[index]);
  };
  $('seek').oninput = () => { pause(); observation(Number($('seek').value)); };
  $('play').onclick = () => {
    if (playing) return pause();
    playing = true;
    $('play').textContent = 'Pause';
    observation(index===attempt.frames.length-1 ? 0 : index+1);
  };
  $('prev').onclick = () => step(-1);
  $('next').onclick = () => step(1);
  $('full-screen').hidden = !document.fullscreenEnabled;
  $('full-screen').onclick = () => document.fullscreenElement ?
    document.exitFullscreen() : $('viewer').requestFullscreen();
  $('viewer').addEventListener('keydown',e=>{
    if (e.target.matches('select,input,video')) return;
    if (e.key==='ArrowLeft') step(-1);
    if (e.key==='ArrowRight') step(1);
  });
  $('report').addEventListener('click',e=>{
    const a = e.target.closest('a[data-open]');
    if (!a || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
    e.preventDefault();
    history.pushState(null,'',a.href);
    render();
    $('panel').scrollIntoView();
  });
  window.onpopstate = render;
}

try {
  data = await json('./em/catalog.json');
  robotResults(data);
  jointResults(data.joint,data.trials);
  physicsChecks(data.rooms);
  controls();
  $('status').hidden = true;
  $('report').hidden = false;
  render();
  if (location.hash) $(location.hash.slice(1))?.scrollIntoView();
} catch (err) {
  $('report').hidden = true;
  $('status').hidden = false;
  $('status').textContent = 'Could not open the results. '+err.message;
  $('status').append(' ',link('Reload the page',location.href));
}
