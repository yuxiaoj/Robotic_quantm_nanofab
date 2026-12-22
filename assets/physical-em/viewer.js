import {asset, json, readScene} from '../furnished/loader.js?em=1';
import {loadMotion} from '../furnished/motion.js';
import {el} from '../furnished/report.js';
import {events, forces, outcome, scores, trialName} from './report.js';

const $ = id => document.getElementById(id);
const video=$('video');
const modes=['images','motion','cameras','film'];
const seconds=t=>Number(t).toFixed(3)+' s';
const clip=(v,max)=>Math.max(0,Math.min(max,Number(v) || 0));
const captureTime=row=>row?.grade?.time_s ?? row?.obs.time_s ?? 0;
let catalog,task,trial,mode,cache,rows,motion,times;
let inspector,scene,geometry,makeLayer,ambient,follow;
let revision=0,clock=0,sampleIndex=-1,position=0,animation,movie;

function selectIn(root,query,key) {
  for (const node of $(root).querySelectorAll('[data-'+query+']')) {
    if (node.dataset[query]===String(key)) node.setAttribute('aria-current','true');
    else node.removeAttribute('aria-current');
  }
}

function address() {
  const p=new URLSearchParams({task:task.id,mode});
  if (trial.kind) p.set('trial',trial.kind);
  if (mode==='images' || mode==='motion') p.set('angle',$('angle').value);
  if (mode==='motion') {
    if ($('collision').checked) p.set('collision','1');
    p.set('robot',$('robot').checked?'1':'0');
    if (trial.result) p.set('t',String(clock));
  }
  if (mode==='film') p.set('frame',String(position));
  if (sampleIndex>=0 && mode!=='images') p.set('i',String(sampleIndex));
  history.replaceState(null,'','?'+p+location.hash);
}

function notice(message,retry) {
  const box=$('load');
  box.hidden=!message;
  box.replaceChildren();
  if (!message) return;
  const content=el('div');
  content.append(el('p',message));
  if (retry) {
    content.setAttribute('role','alert');
    const button=el('button','Try again');
    button.onclick=retry;
    content.append(button);
  }
  box.append(content);
}

function choose(key,requested,params={},push=true) {
  const defaults=catalog.tasks.find(t=>t.workflow && t.group==='tem') || catalog.tasks[0];
  const next=catalog.tasks.find(t=>t.id===key) || defaults;
  const choices=Object.values(next.otherTrials || {});
  const selected=choices.find(v=>v.kind===params.trial) || next;
  stop();
  if (selected!==trial) {
    if (task && push) history.pushState(null,'','?task='+next.id+(selected.kind?'&trial='+selected.kind:''));
    task=next;
    trial=selected;
    cache={prefix:catalog.media+'trials/'+trialName(task,trial)};
    rows=motion=times=null;
    clock=0;
    sampleIndex=-1;
    $('trial').replaceChildren(new Option('Scored trial','scored'));
    const titles={drop:'Drop follow-up',grid:'Grid follow-up · 5 µm',development:'Earlier diagnostic'};
    for (const {kind} of choices) $('trial').add(new Option(titles[kind],kind));
    $('trial').value=trial.kind || 'scored';
    $('trial-label').hidden=$('trial').hidden=!choices.length;
    $('collision').checked=false;
    const list=$('task');
    list.replaceChildren();
    for (const workflow of [true,false]) {
      const group=el('optgroup');
      group.label=workflow?'Room workflow':'Instrument tasks';
      for (const t of catalog.tasks) {
        if (t.group===task.group && !!t.workflow===workflow) group.append(new Option(t.title,t.id));
      }
      list.append(group);
    }
    list.value=task.id;
    selectIn('rooms','group',task.group);
    selectIn('scores','task',trialName(task,trial));
    $('tabs').querySelector('[data-mode=images]').disabled=!trial.images.length;
    $('tabs').querySelector('[data-mode=motion]').textContent=trial.result?'3D replay':'3D scene';
    $('tabs').querySelector('[data-mode=cameras]').disabled=!trial.result;
    $('tabs').querySelector('[data-mode=film]').hidden=!trial.film;
    outcome(catalog,task,trial,params=>{
      render('motion',params);
      $('viewer').scrollIntoView({block:'nearest'});
    });
  }
  render(requested,params);
}

function reset() {
  stop();
  video.onloadedmetadata=video.ontimeupdate=video.onseeked=video.onended=video.onpause=video.onerror=null;
  if (movie) {
    video.removeAttribute('src');
    video.load();
    URL.revokeObjectURL(movie);
    movie=null;
  }
  for (const id of ['photo','orbit','video','prev','next','shape','angle','robot-control',
                    'collision-control','measure','to3d','tocameras','original','controls','reading']) {
    $(id).hidden=true;
  }
  $('strip').replaceChildren();
  $('speed').value='1';
  $('hint').textContent='';
  $('to3d').textContent='Inspect in 3D';
  $('measure').setAttribute('aria-pressed','false');
  inspector?.measure.toggle(false);
  notice('');
}

async function render(next,params={}) {
  const id=++revision;
  reset();
  mode=modes.includes(next)?next:'images';
  if ((mode==='cameras' && !trial.result) || (mode==='film' && !trial.film)) mode='images';
  if (mode==='images' && !trial.images.length) mode='motion';
  selectIn('tabs','mode',mode);
  $('stage').dataset.kind=mode;
  try {
    if (mode==='images') images(params);
    else if (mode==='motion') await orbit(id,params);
    else await recording(id,params);
    if (id===revision) address();
  } catch (error) {
    if (id===revision) notice(error.message || String(error),()=>render(mode,params));
  }
}

function views(entries,preferred,show) {
  const select=$('angle');
  select.replaceChildren(...entries.map(([key,title])=>new Option(title,key)));
  if (entries.some(([key])=>key===preferred)) select.value=preferred;
  select.hidden=false;
  select.onchange=()=>{show(select.value);address();};
  show(select.value);
}

function images(params) {
  const images=trial.images;
  const strip=$('strip');
  const select=$('angle');
  for (const image of images) {
    const button=el('button');
    const tile=el('img');
    tile.alt='';
    tile.loading='lazy';
    tile.src=image.thumb;
    button.title=image.title;
    button.setAttribute('aria-label',image.title);
    button.dataset.image=image.id;
    button.onclick=()=>{select.value=image.id;select.onchange();};
    button.append(tile);
    strip.append(button);
  }
  const step=delta=>{
    select.selectedIndex=(select.selectedIndex+images.length+delta)%images.length;
    select.onchange();
  };
  $('prev').onclick=()=>step(-1);
  $('next').onclick=()=>step(1);
  $('prev').hidden=$('next').hidden=images.length<2;
  $('original').hidden=$('photo').hidden=$('to3d').hidden=false;
  const preferred=params.angle || cache.image;
  views(images.map(im=>[im.id,im.title]),preferred,key=>{
    const image=images.find(im=>im.id===key);
    cache.image=key;
    const file=catalog.media+image.full;
    const photo=$('photo');
    photo.alt=image.title;
    photo.src=image.thumb;
    const update=revision;
    const full=new Image();
    full.onload=()=>{
      if (update===revision && cache.image===key) photo.src=file;
    };
    full.src=file;
    const pose=image.i!=null?{i:image.i}:{i:0};
    $('to3d').textContent=image.fixture?'Initial scene in 3D':'Inspect in 3D';
    $('to3d').onclick=()=>render('motion',{angle:image.shot || key,...pose});
    $('original').href=file;
    $('original').textContent=image.size?image.size.join(' × '):'Full image';
    $('original').setAttribute('aria-label','Open full image in a new tab');
    $('tocameras').hidden=image.i==null || !trial.result;
    $('tocameras').onclick=()=>render('cameras',pose);
    $('hint').textContent=image.fixture?'Guided mechanical test with the robot removed.':
      image.i!=null?'Robot trial · observation '+(image.i+1):'';
    selectIn('strip','image',key);
    const active=strip.children[select.selectedIndex];
    strip.scrollLeft=active.offsetLeft-strip.offsetLeft-(strip.clientWidth-active.offsetWidth)/2;
  });
}

// Keep only this task's large recordings in memory. An unsuccessful request
// can be retried, including when the user changes tabs during the download.
function data(key,load) {
  const current=cache;
  if (!current[key]) current[key]=load().catch(error=>{delete current[key];throw error;});
  return current[key];
}

function observations() {
  if (!trial.result) return null;
  return data('rows',()=>json(cache.prefix+'.json.gz').then(records=>{
    if (!records.length) throw Error('The observation file is empty.');
    return records;
  }));
}

async function loadScene() {
  const selected=task, active=cache;
  if (scene?.task===selected.id) return scene;
  return data('scene',async ()=>{
    const isCurrent=()=>active===cache;
    const [display,{layer},doc,light]=await Promise.all([
      import('../furnished/inspector.js?v=physical-em'),import('./collisions.js'),
      readScene(selected.id,{...selected,extraViews:null},catalog.media),
      ambient || asset('./furnished/light/response.gz').then(r=>r.arrayBuffer())
    ]);
    if (!isCurrent()) return null;
    ambient=light;
    if (!inspector) inspector=await display.createInspector($('orbit'),light);
    if (!isCurrent()) return null;
    await inspector.load(doc,isCurrent);
    if (!isCurrent()) return null;
    geometry?.dispose();
    geometry=null;
    makeLayer=()=>layer(inspector,doc);
    scene=doc;
    return doc;
  });
}

function orbitHint() {
  const hint=inspector.measure.active?
    'Select two points to measure the distance between them.':
    'Drag to orbit, scroll or pinch to zoom, and double-click to center a feature.';
  let contact='';
  if ($('collision').checked) {
    contact=' The colored surfaces show MuJoCo contact geometry.';
    if (!inspector.measure.active) contact+=' Select a surface to inspect its friction.';
    if (task.id.startsWith('tem_bench.')) contact+=' The copper grid has a solid contact face over the mesh cells.';
  }
  $('hint').textContent=hint+contact;
}

function collision() {
  if ($('collision').checked) geometry??=makeLayer();
  geometry?.toggle($('collision').checked);
  $('shape').hidden=true;
  orbitHint();
  address();
}

function replayViews(doc) {
  const shots={...doc.shots,...trial.extraViews};
  const cameras=Object.entries(shots).map(([key,shot])=>[key,shot.title || key]);
  if (!motion) return cameras;
  const robot=cameras.find(([key])=>key==='robot');
  if (robot) robot[1]='Follow · Mobile robot';
  const targets={
    left_index_DP:'Left hand', right_index_DP:'Right hand',
    'prep/grid':'Grid', 'prep/stub':'Stub', 'prep/tweezers':'Tweezer tips',
    'driver/sem':'Hex driver', 'st/holder':'Single-tilt holder',
    'dt/holder':'Double-tilt holder', 'connector/plug':'Cable plug'
  };
  for (const {side,link} of trial.result.grade.faults) {
    if (side && link) targets[side+'_'+link]??=side+' '+link;
  }
  for (const [key,name] of Object.entries(targets)) {
    if (doc.bodies.includes(key)) cameras.push(['track/'+key,'Follow · '+name]);
  }
  return cameras;
}

function camera(key) {
  cache.angle=key;
  const which=key==='robot'?'chassis':key.startsWith('track/')?key.slice(6):null;
  const body=scene.bodies.indexOf(which);
  follow=body>=0 && motion ? {body,at:scene.start.pose[body]} : null;
  let shot=trial.extraViews?.[key] || scene.shots[key];
  if (!shot && follow) {
    const target=follow.at.slice(0,3);
    let width=.24;
    if (which==='prep/grid') width=.01;
    else if (['prep/tweezers','prep/stub','connector/plug'].includes(which)) width=.055;
    // At the TEM port, positive X would put the camera inside the column.
    const direction=scene.shots.port?[-.48,-1.38,.8]:[1,-.85,.9];
    const eye=target.map((x,i)=>x+direction[i]*width);
    shot={target,eye,lens:54};
  }
  inspector.view(shot);
  $('robot').checked=!shot.hide_robot;
  $('shape').hidden=true;
  if (motion && rows?.[sampleIndex]) seekMotion(clock,sampleIndex);
}

async function orbit(id,params) {
  notice('Loading the 3D scene…');
  $('orbit').hidden=false;
  const [doc,track,log]=await Promise.all([
    loadScene(),trial.result?data('motion',()=>loadMotion(cache.prefix+'.gz')):null,observations()
  ]);
  if (id!==revision) return;
  notice('');
  motion=track;
  $('measure').hidden=$('robot-control').hidden=false;
  $('collision-control').hidden=!doc.collisions?.length;
  let preferred=params.angle || cache.angle || 'robot';
  let observation=params.i;
  const fault=trial.result?.grade.faults[params.fault];
  if (fault) {
    // A mast command can share a timestamp with the first exposure after
    // a fault. Keep the exposure that actually reported the fault.
    observation=log.findIndex(r=>r.grade.faults.length>params.fault);
    const segment=fault.side+'_'+fault.link;
    if (doc.bodies.includes(segment)) preferred='track/'+segment;
    $('forces').open=true;
  }
  views(replayViews(doc),preferred,camera);
  if (params.robot!=null) {
    $('robot').checked=params.robot==='1';
    inspector.showRobot($('robot').checked);
  }
  if (params.collision!=null) $('collision').checked=params.collision==='1';
  collision();
  if (track) {
    const max=track.duration(track.attempts[0]);
    controls(log,max,'.001');
    const index=Math.round(clip(observation ?? sampleIndex,log.length-1));
    const time=params.t ?? (params.i!=null?captureTime(log[index]):clock);
    seekMotion(clip(time,max),index);
    $('tocameras').hidden=false;
    $('tocameras').onclick=()=>render('cameras',{i:sampleIndex});
  } else inspector.pose(doc.start);
}

function controls(log,max,step) {
  if (log!==rows) events(log,trial.result);
  rows=log;
  $('reading').hidden=$('controls').hidden=false;
  $('previous-sample').disabled=$('next-sample').disabled=true;
  $('play').disabled=$('seek').disabled=$('speed').disabled=!max;
  $('seek').step=step;
  $('seek').max=max;
  $('event').value='';
}

function observationAt(time) {
  let low=0, high=rows.length;
  while (low<high) {
    const mid=Math.floor((low+high)/2);
    if (captureTime(rows[mid])<=time) low=mid+1;
    else high=mid;
  }
  return Math.max(0,low-1);
}

function showCapture(index) {
  const changed=sampleIndex!==index;
  sampleIndex=index;
  const row=rows[index];
  $('sample-number').textContent='Observation '+(index+1)+' / '+rows.length+' · '+seconds(captureTime(row));
  $('previous-sample').disabled=index===0;
  $('next-sample').disabled=index===rows.length-1;
  if (changed) {
    $('event').value='';
    details();
  }
}

function details() {
  const row=rows?.[sampleIndex];
  if (!row) return;
  if ($('forces').open) forces(row);
  if ($('capture').open) {
    const value=row[$('field').value];
    $('record').textContent=value==null?'Initial observation':JSON.stringify(value,null,2);
  }
}

function seekMotion(time,index) {
  const attempt=motion.attempts[0];
  clock=motion.sampleAtOrAfter(attempt,time);
  const exact=index!=null && captureTime(rows[index])===clock;
  const i=exact?index:observationAt(clock);
  const frame=motion.at(attempt,clock,exact?rows[i].i:undefined);
  inspector.pose(frame);
  if (follow) {
    const next=frame.pose[follow.body];
    const target=inspector.viewpoint().target;
    inspector.focus(target.map((v,j)=>v+next[j]-follow.at[j]));
    follow.at=next;
  }
  showCapture(i);
  $('seek').value=clock;
  $('time').textContent=seconds(clock)+' / '+seconds($('seek').max);
}

function showFrame(index) {
  position=clip(index,$('seek').max);
  clock=times[position];
  $('seek').value=position;
  $('time').textContent=seconds(clock)+' simulated';
  showCapture(mode==='cameras'?position:observationAt(clock));
}

function seekVideo(index) {
  showFrame(index);
  const fps=mode==='cameras'?3:12;
  video.currentTime=(position+.1)/fps;
}

async function recording(id,params) {
  const film=mode==='film';
  const prefix=cache.prefix+(film?'.film':'');
  notice(film?'Loading highlights…':'Loading robot cameras…');
  const [log,frames,blob]=await Promise.all([
    observations(),film?data('film',()=>json(prefix+'.json')):null,
    data(mode+'Video',()=>asset(prefix+'.mp4').then(r=>r.blob()))
  ]);
  if (id!==revision) return;
  times=film?(frames.times || frames):log.map(captureTime);
  if (!times.length) throw Error('The clip has no timing data.');
  const index=film ? params.frame || 0 : params.i ?? sampleIndex;
  const initial=Math.round(clip(index,times.length-1));
  const fps=film?12:3;
  const update=()=>{
    if (id===revision) showFrame(Math.floor(video.currentTime*fps+.00001));
  };
  controls(log,times.length-1,'1');
  showFrame(initial);
  video.onloadedmetadata=()=>{
    if (id!==revision) return;
    seekVideo(initial);
    video.ontimeupdate=update;
    video.onseeked=update;
    notice('');
  };
  video.onerror=()=>{
    if (id===revision) notice('Unable to play this recording. The trial ZIP includes the camera images.',()=>render(mode,params));
  };
  video.onpause=()=>{if (id===revision) {stop();address();}};
  video.onended=()=>{if (id===revision) {stop();showFrame(times.length-1);address();}};
  video.hidden=false;
  movie=URL.createObjectURL(blob);
  video.src=movie;
  video.playbackRate=1;
  $('to3d').hidden=false;
  $('to3d').onclick=()=>render('motion',{i:sampleIndex,t:clock});
  $('tocameras').hidden=!film;
  $('tocameras').onclick=()=>render('cameras',{i:sampleIndex});
  $('hint').textContent=film?
    'Edited from the recorded robot motion. Readings come from the most recent camera observation.':
    'Mast camera above, left and right wrists below. Playback shows three observations per second.';
}

function jump(index,time=captureTime(rows[index])) {
  stop();
  if (mode==='film') return render('cameras',{i:index});
  if (mode==='cameras') seekVideo(index);
  else seekMotion(Number(time),index);
  address();
}

function stop() {
  cancelAnimationFrame(animation);
  animation=null;
  if (!video.paused) video.pause();
  $('play').textContent='Play';
}

async function play() {
  if (animation!=null || !video.paused) {
    stop();
    address();
    return;
  }
  const id=revision;
  if (mode!=='motion') {
    if (position>=Number($('seek').max)) seekVideo(0);
    try { await video.play(); }
    catch (error) {
      if (id===revision) notice(error.message,()=>render(mode));
      return;
    }
    if (id!==revision || video.paused) return;
  } else if (clock>=Number($('seek').max)) seekMotion(0,0);
  $('play').textContent='Pause';
  let last=performance.now(), cursor=clock;
  function tick(now) {
    if (id!==revision) return;
    if (mode==='motion') {
      cursor+=Math.min(.2,(now-last)/1000)*Number($('speed').value);
      if (cursor>=clock) seekMotion(cursor);
      if (clock>=Number($('seek').max)) {stop();address();return;}
    } else if (!video.seeking) {
      const frame=Math.floor(video.currentTime*(mode==='cameras'?3:12));
      if (frame!==position) showFrame(frame);
    }
    last=now;
    animation=requestAnimationFrame(tick);
  }
  animation=requestAnimationFrame(tick);
}

function bind() {
  for (const button of $('rooms').children) {
    button.onclick=()=>{
      const group=button.dataset.group;
      if (group===task.group) return;
      const tasks=catalog.tasks.filter(t=>t.group===group);
      choose((tasks.find(t=>t.workflow) || tasks[0]).id,mode);
    };
  }
  $('task').onchange=()=>choose($('task').value,mode);
  $('trial').onchange=()=>choose(task.id,mode,{trial:$('trial').value});
  for (const button of $('tabs').children) button.onclick=()=>render(button.dataset.mode);
  $('robot').onchange=()=>{inspector.showRobot($('robot').checked);address();};
  $('collision').onchange=collision;
  $('measure').onclick=()=>{
    const on=!inspector.measure.active;
    inspector.measure.toggle(on);
    $('measure').setAttribute('aria-pressed',String(on));
    $('shape').hidden=true;
    orbitHint();
  };
  let tap;
  $('orbit').onpointerdown=e=>{tap=e.isPrimary?e:null;};
  $('orbit').onpointerup=e=>{
    if (!tap || tap.pointerId!==e.pointerId || !geometry || !$('collision').checked || inspector.measure.active) return;
    if (Math.hypot(tap.clientX-e.clientX,tap.clientY-e.clientY)>4) return;
    const message=geometry.picked(e);
    $('shape').hidden=!message;
    $('shape').textContent=message;
  };
  $('full-screen').hidden=!document.fullscreenEnabled;
  $('full-screen').onclick=()=>document.fullscreenElement?document.exitFullscreen():$('viewer').requestFullscreen();
  $('forces').ontoggle=$('capture').ontoggle=$('field').onchange=details;
  $('event').onchange=()=>{
    const event=$('event').selectedOptions[0];
    if (event.value!=='') jump(Number(event.value),event.dataset.time);
  };
  $('previous-sample').onclick=()=>jump(sampleIndex-1);
  $('next-sample').onclick=()=>jump(sampleIndex+1);
  $('play').onclick=play;
  $('speed').onchange=()=>{if (mode!=='motion') video.playbackRate=Number($('speed').value);};
  $('seek').oninput=()=>{
    stop();
    if (mode==='motion') seekMotion(Number($('seek').value));
    else seekVideo(Number($('seek').value));
  };
  $('seek').onchange=address;
  document.addEventListener('visibilitychange',()=>{if (document.hidden) stop();});
  document.addEventListener('keydown',e=>{
    if (mode!=='images' || e.target.matches('input,select') || $('prev').hidden) return;
    if (e.key==='ArrowLeft') $('prev').click();
    if (e.key==='ArrowRight') $('next').click();
  });
  window.addEventListener('popstate',restore);
}

function restore() {
  const params=Object.fromEntries(new URLSearchParams(location.search));
  choose(params.task,params.mode,params,false);
  if (['#results','#grid-followups','#drop-followups'].includes(location.hash)) {
    $(location.hash.slice(1))?.scrollIntoView();
  }
}

try {
  catalog=await json('./physical-em/catalog.json');
  if (!catalog.tasks?.length) throw Error('No tasks found.');
  scores(catalog,restore);
  $('status').hidden=true;
  $('report').hidden=false;
  bind();
  restore();
} catch (error) {
  $('status').hidden=false;
  $('status').textContent='Could not load the task catalog. '+error.message;
}
