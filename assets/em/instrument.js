import {asset, json} from '../furnished/loader.js';
import {el, link} from '../furnished/report.js';
import {difference, imagesPath, instrumentPath, jointTitle, modelName, replayPath, thumbnail} from './results.js?v=5';

const $ = id => document.getElementById(id);
const params = new URLSearchParams(location.search);
const human = text => text.replaceAll('_',' ');
const number = new Intl.NumberFormat('en',{maximumFractionDigits:5});

function storePosition(name,value) {
  params.set(name,value);
  history.replaceState(null,'','?'+params+location.hash);
}

function download(label,url) {
  const item = el('li');
  item.append(link(label,url));
  $('downloads').append(item);
}

function measurements(grade) {
  $('grading').hidden = $('state').hidden = false;
  const results = Object.values(grade.checks);
  $('grading').querySelector('summary').textContent =
    'Final checks · '+results.filter(Boolean).length+' of '+results.length+' met';
  for (const [name,passed] of Object.entries(grade.checks)) {
    $('checks').append(el('dt',human(name)),el('dd',passed?'Pass':'Fail',passed?'pass':'fail'));
  }
  for (const [name,value] of Object.entries(grade.state)) {
    if (value==null) continue;
    const reading = typeof value==='number' ? number.format(value) : human(String(value));
    $('metrics').append(el('dt',human(name)),el('dd',reading));
  }
}

function settings(start, units) {
  $('initial').textContent = start.summary;
  const controls = new Map(start.controls.map(c=>[c.name,c]));
  const position = value => Number(value.toFixed(6));
  for (const [key,value] of Object.entries(start.positions)) {
    const control = controls.get(key);
    const unit = units[key];
    const reading = el('dd',position(value)+' '+unit);
    reading.title = value+' '+unit;
    if (control) {
      const range = el('small',position(control.min)+' to '+position(control.max)+' '+unit);
      range.title = control.min+' to '+control.max+' '+unit;
      reading.append(range);
    }
    $('positions').append(el('dt',key),reading);
  }
}

function modelScores(task, entry, model) {
  const passed = entry.trials.filter(r=>r.success).length;
  $('score-count').textContent = 'Model replays · '+passed+' of '+entry.trials.length+' passed';
  $('score-list').open = !model;
  for (const trial of entry.trials) {
    const item = el('li');
    const action = link(trial.model, instrumentPath(task,trial.model));
    const result = trial.success ? 'Pass' : 'Fail';
    action.append(el('span',result,trial.success?'pass':'fail'), el('span','Replay →'));
    if (trial.model===model) action.setAttribute('aria-current','page');
    item.append(action);
    $('recordings').append(item);
  }
}

function browse(index, selected) {
  const gallery = $('task-gallery');
  for (const [key, entry] of Object.entries(index)) {
    const item = link('',imagesPath(key));
    const cover = el('img');
    cover.loading = 'lazy';
    cover.alt = '';
    cover.src = thumbnail(key);
    const wins = entry.trials.filter(t=>t.success).length;
    item.append(cover, el('strong',jointTitle(key)),
      el('small',wins+' of '+entry.trials.length+' passed'));
    if (key===selected) item.setAttribute('aria-current','page');
    gallery.append(item);
  }
  $('browse').hidden = false;
}

function robotLink(task, model, records) {
  const robot = records.find(t=>t.counted && t.task===task && modelName(t)===model);
  if (!difference[task]) return;
  const info = $('comparison');
  info.hidden = false;
  info.append(el('p',difference[task]));
  const destination = robot ? replayPath(robot) : '#results';
  const label = robot ? 'Room robot replay · '+model+' →' : 'All room robot trials →';
  info.append(link(label,'./em-rooms.html'+destination));
}

function commandLabel(frame,units) {
  const [key,target] = frame.label.split(' -> ');
  if (target==null) return key+' s';
  return key+' → '+target+' '+units[key];
}

// Control descriptions come from the instrument manual the agent received.
function describeControls(prompt) {
  const names = {};
  for (const line of prompt.split('\n')) {
    const match = line.match(/^\s+(\w+): (.*?)\. Unit /);
    if (match) names[match[1]] = match[2].replaceAll(': ',' · ');
  }
  return names;
}

function playback(frames, units, scene, trial, labels) {
  const end = frames.length-1;
  const last = frames[end].time;
  const cue = $('cue');
  const seek = $('seek');
  seek.max = end;
  const positions = {};
  for (const name of Object.keys(frames[0].joints)) {
    const value = el('dd');
    positions[name] = value;
    $('joints').querySelector('dl').append(el('dt',name),value);
  }
  for (const [key,name] of Object.entries(scene.views)) $('view').add(new Option(name,key));
  if (Object.hasOwn(scene.views,params.get('angle'))) $('view').value = params.get('angle');
  $('restore').onclick = () => scene.view($('view').value);
  $('view').onchange = () => {
    scene.view($('view').value);
    storePosition('angle',$('view').value);
  };
  $('restore').disabled = $('view').disabled = false;
  $('hint').textContent = 'Drag to orbit. Scroll or pinch to zoom. Select a command to see its first recorded pose.';

  trial.commandFrames.forEach((i,n)=>{
    const label = (n+1)+' · '+trial.commandStarts[n]+' s · '+commandLabel(frames[i],units);
    cue.add(new Option(label,i));
  });
  let index, time, request, previous;
  function show(i) {
    index = i;
    const frame = frames[index];
    scene.pose(frame);
    cue.selectedIndex = trial.commandFrames.findLastIndex(start=>start<=i);
    seek.value = i;
    $('time').textContent = frame.time+' / '+last+' s';
    const key = frame.label.split(' ')[0];
    const value = frame.joints[key];
    $('measurement').hidden = value==null;
    if (value!=null) {
      const measured = units[key]==='m' ? number.format(value*1000)+' mm' : number.format(value)+' rad';
      $('measurement').textContent = (labels[key]||human(key))+' · Joint reading '+measured;
    }
    if ($('joints').open) {
      for (const [key,value] of Object.entries(frame.joints)) {
        positions[key].textContent = number.format(value)+' '+units[key];
      }
    }
  }
  function pause() {
    cancelAnimationFrame(request);
    request = null;
    $('play').textContent = 'Play';
    storePosition('frame',index);
  }
  function advance(now) {
    time += (now-previous)*Number($('speed').value)/1000;
    previous = now;
    let i = index;
    while (i<end && frames[i+1].time<=time) i++;
    if (i!==index) show(i);
    if (index===end) pause();
    else request = requestAnimationFrame(advance);
  }
  $('play').onclick = () => {
    if (request!=null) return pause();
    if (index===end) show(0);
    time = frames[index].time;
    previous = performance.now();
    $('play').textContent = 'Pause';
    request = requestAnimationFrame(advance);
  };
  seek.oninput = () => {
    show(Number(seek.value));
    pause();
  };
  cue.onchange = () => {
    show(Number(cue.value));
    pause();
  };
  $('joints').ontoggle = () => show(index);
  $('controls').hidden = $('actions').hidden = false;
  document.addEventListener('visibilitychange',()=>{
    if (document.hidden && request!=null) pause();
  });
  const start = Number(params.get('frame'));
  scene.view($('view').value);
  show(Number.isInteger(start) ? Math.min(end,Math.max(0,start)) : 0);
}

function imageTitle(task, shot) {
  // The source caption repeats the loading text after the grid was removed.
  if (task==='tem_bench.st_unload' && shot.step===10) return 'Push the lever down';
  return shot.title;
}

function pictures(task, shots, base, referenceLink) {
  const selector = $('picture');
  const photo = $('photo');
  const strip = $('strip');
  let selected;
  function show(i) {
    selected = i;
    const shot = shots[i];
    const path = base+i+'.jpg';
    photo.alt = imageTitle(task,shot);
    photo.onerror = () => {
      photo.onerror = null;
      photo.src = thumbnail(task,i);
      $('hint').textContent = 'Showing the preview. Select Full image to retry.';
    };
    photo.src = path;
    $('original').href = path;
    $('watch-step').href = referenceLink+'&step='+i+'&t='+shot.t;
    selector.value = i;
    $('hint').textContent = 'Scripted reference · Image '+(i+1)+' of '+shots.length+' · '+photo.alt;
    strip.querySelector('[aria-current]')?.removeAttribute('aria-current');
    const active = strip.children[i];
    active.setAttribute('aria-current','true');
    strip.scrollLeft = active.offsetLeft-strip.offsetLeft-(strip.clientWidth-active.offsetWidth)/2;
    storePosition('step',i);
  }
  shots.forEach((shot,i)=>{
    const caption = imageTitle(task,shot);
    selector.add(new Option(shot.step ? 'Step '+shot.step+' · '+caption : caption,i));
    const button = el('button');
    button.title = caption;
    const image = el('img');
    image.src = thumbnail(task,i);
    image.alt = caption;
    button.append(image);
    button.onclick = () => show(i);
    strip.append(button);
  });
  selector.onchange = () => show(Number(selector.value));
  $('prev').onclick = () => show((selected+shots.length-1)%shots.length);
  $('next').onclick = () => show((selected+1)%shots.length);
  $('viewer').addEventListener('keydown', e=>{
    if (e.target.matches('select')) return;
    if (e.key==='ArrowLeft') $('prev').click();
    if (e.key==='ArrowRight') $('next').click();
  });
  $('picture-options').hidden = $('prev').hidden = $('next').hidden = photo.hidden = false;
  const start = Number(params.get('step'));
  show(Number.isInteger(start) && shots[start] ? start : 0);
}

async function reference(url, grade, task, shots, imagesLink) {
  const video = $('video');
  measurements(grade);
  $('verdict').append(el('h3','Scripted reference · '+(grade.success?'Passed':'Goal missed'),grade.success?'pass':'fail'),
    el('p',grade.seconds+' s of simulated time'));
  $('hint').textContent = 'Scripted reference. Model replay shows the evaluated run in 3D.';
  const selector = $('picture');
  shots.forEach((shot,i)=>{
    const label = (shot.step ? 'Step '+shot.step+' · ' : '')+imageTitle(task,shot);
    selector.add(new Option(label,i));
  });
  selector.onchange = () => {
    storePosition('step',selector.value);
    video.currentTime = shots[Number(selector.value)].match;
  };
  $('picture-options').hidden = false;
  $('original').hidden = true;
  $('watch-step').textContent = 'View still →';
  video.ontimeupdate = () => {
    const start = !video.currentTime && Number(params.get('step'))!==1;
    const i = start ? 0 : shots.findLastIndex(shot=>shot.t<=video.currentTime+.001);
    selector.value = i;
    $('watch-step').href = imagesLink+'&step='+i;
  };
  video.ontimeupdate();
  const blob = await (await asset(url)).blob();
  video.hidden = false;
  video.src = URL.createObjectURL(new Blob([blob],{type:'video/mp4'}));
  video.onerror = () => unavailable(new Error('The reference film could not be decoded.'));
  video.onloadedmetadata = () => {
    const time = Number(params.get('t'));
    if (time>0) video.currentTime = Math.min(video.duration,time);
  };
  video.onseeked = video.onpause = () => storePosition('t',video.currentTime.toFixed(3));
}

function unavailable(error) {
  const element = $('panel').hidden ? $('status') : $('load');
  element.hidden = false;
  const message = el('div');
  message.append(el('p','Unable to open the recording. '+error.message));
  const button = el('button','Try again');
  button.onclick = ()=>location.reload();
  message.append(button);
  element.replaceChildren(message);
}

async function open() {
  const [catalogue, images, initial] = await Promise.all([
    json('./em/catalog.json?v=5'), json('./em/images.json'), json('./em/settings.json')
  ]);
  const base = catalogue.media+'joint/';
  const index = await json(base+'index.json');
  const task = params.get('task') || 'tem_bench.st_load';
  if (!Object.hasOwn(index,task)) throw Error('Unknown instrument task.');
  const entry = index[task];
  const requested = params.get('model');
  const mode = requested==='reference' ? 'reference' : requested ? 'model' : 'images';
  const model = mode==='model' ? requested : params.get('agent') || entry.trials[0].model;
  const trial = entry.trials.find(t=>t.model===model);
  if (!trial) throw Error('Unknown trial model.');
  const keepModel = model===entry.trials[0].model ? '' : '&agent='+encodeURIComponent(model);
  const views = {
    images:imagesPath(task)+keepModel,
    reference:instrumentPath(task,'reference')+keepModel,
    model:instrumentPath(task,model)
  };
  for (const tab of $('tabs').children) {
    tab.href = views[tab.dataset.mode];
    if (tab.dataset.mode===mode) tab.setAttribute('aria-current','page');
  }
  $('stage').dataset.kind = mode;
  const room = task.startsWith('tem')?'tem':'sem';
  const rooms = './em-rooms.html?'+new URLSearchParams({room,task});
  $('room-viewer').href = rooms;
  $('robot-viewer').href = $('robot-task').href = './physical-em.html?task=' + encodeURIComponent(task);
  $('back').href = rooms+'#joint';
  for (const key of Object.keys(index)) $('task').add(new Option(jointTitle(key),key));
  for (const r of entry.trials) $('record').add(new Option(r.model+' · '+(r.success?'Pass':'Fail'),r.model));
  $('task').value = task;
  $('record').value = model;
  $('model-label').hidden = mode!=='model';
  $('record').onchange = () => { location.href = instrumentPath(task,$('record').value); };
  $('task').onchange = () => {
    const key = $('task').value;
    if (mode==='images') location.href = imagesPath(key)+keepModel;
    else if (mode==='reference') location.href = instrumentPath(key,'reference')+keepModel;
    else location.href = instrumentPath(key,model);
  };
  $('task-title').textContent = jointTitle(task);
  $('task-id').textContent = task;
  $('objective').textContent = entry.goal;
  settings(initial[task],entry.units);
  modelScores(task,entry,mode==='model' ? model : null);
  browse(index,task);
  $('full-screen').hidden = !document.fullscreenEnabled;
  $('full-screen').onclick = () => document.fullscreenElement ?
    document.exitFullscreen() : $('viewer').requestFullscreen();
  $('status').hidden = true;
  $('panel').hidden = $('choose-motion').hidden = false;
  const glb = base+entry.instrument+'.glb';
  const video = base+task+'/reference.mp4';
  const manualURL = base+task+'/prompt.txt';
  download('Original prompt and controls (TXT)',manualURL);
  download('Instrument model (GLB, Z up)',glb);
  download('Scripted reference (MP4)',video);
  robotLink(task,mode==='model'?model:null,catalogue.trials);
  const prompt = asset(manualURL).then(r=>r.text()).then(text=>{
    $('manual').querySelector('pre').textContent = text;
    return text;
  }).catch(()=>{
    $('manual').append(link('Open the original prompt and controls →',manualURL));
    return '';
  });
  if (mode==='images') {
    $('verdict').hidden = true;
    pictures(task,images[task],catalogue.media+'stills/'+task+'/',views.reference);
  } else if (mode==='reference') {
    await reference(video,initial[task].reference,task,images[task],views.images);
  } else {
    $('joints').hidden = $('camera-options').hidden = $('canvas').hidden = false;
    const file = base+task+'/'+trial.id+'.json.gz';
    download('Body poses and joint readings (JSON.gz)',file);
    const timeout = trial.reason==='wall time' || trial.reason.includes('TimeoutError');
    const outcome = trial.success ? 'Passed' : timeout ? 'Time limit reached' : 'Goal missed';
    $('verdict').append(el('h3',model+' · '+outcome,trial.success?'pass':'fail'),
      el('p','Attempt '+trial.attempts+' (final) · '+trial.moves+' command'+(trial.moves===1?'':'s')));
    if (task==='tem_bench.st_load' || task==='tem_bench.st_unload') {
      $('verdict').append(el('p','The agent sets the jaw opening directly. A rule grips the grid when the gap closes to 0.3 mm or less and the tips are within 0.8 mm of the rim horizontally and vertically. Opening past 0.3 mm releases it.'));
    }
    measurements(trial);
    const [frames,{createScene},text] = await Promise.all([
      json(file),import('./scene.js'),prompt
    ]);
    const scene = await createScene($('canvas'),glb,entry,task);
    window.addEventListener('pagehide',e=>{if (!e.persisted) scene.close();});
    playback(frames,entry.units,scene,trial,describeControls(text));
  }
  $('load').hidden = true;
  if (location.hash==='#browse') $('browse').scrollIntoView();
}

open().catch(unavailable);
