import {names, title, side, el, scores, hardware, revised} from './report.js';
import {fetchAsset, loadMotion} from './motion.js?v=2';

const $ = id => document.getElementById(id);
const DATA = './mobile/data/';
const tabs = {
  wafer:['Wafer processing','XETCH · MSINK18','instrument'],
  chip:['Photolithography','MLA150 · MSINK1','instrument'],
  tweezer:['Sample handling','Wafer · chip','rack'],
  screw:['Optical table','Holders · post','post']
};
const imagePath = (entry,id,thumb=false) => './mobile/img/'+entry+'/'+id+(thumb?'.webp':'.jpg');
const pressed = (button,active) => button.setAttribute('aria-pressed',String(active));

let catalog,results,key,recording,task,group,trial,attempt;
let mode,three,views,step,limit,cursor,previousTime=0,playing=false;
let version=0, inspector, document3d, roomLoaded, tracks, items;
let shared, initializing, busy=false;
let cameraURL, lastYaw;

async function json(path) {
  const response = await fetchAsset(path);
  if (!response.ok) throw new Error(path+' · HTTP '+response.status);
  if (!path.endsWith('.gz')) return response.json();
  const bytes = new Uint8Array(await response.arrayBuffer());
  if (bytes[0] !== 31) return JSON.parse(new TextDecoder().decode(bytes));
  const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));
  return new Response(stream).json();
}

function options(node,entries,value) {
  node.replaceChildren(...entries.map(([k,label])=>new Option(label,k)));
  if (value != null) node.value=value;
}

function status(message='') {
  $('status').hidden=!message;
  $('status').textContent=message;
}

function syncURL() {
  const url = new URL(location.href);
  url.searchParams.set('trial',key);
  if (revised(task) && key===recording) url.searchParams.set('run','original');
  else url.searchParams.delete('run');
  if (mode==='views') url.searchParams.delete('view');
  else url.searchParams.set('view',mode);
  if (mode==='robot' && attempt) url.searchParams.set('attempt',attempt.n);
  else url.searchParams.delete('attempt');
  history.replaceState(null,'',url);
}

function open(id,which='views',series='checked',number) {
  key=id;
  task=catalog.cases[id];
  group=task.room.split('-')[0];
  $('solver').hidden=!revised(task);
  $('series').value=series;
  recording=key;
  if (revised(task) && series==='checked') {
    recording+='-checked';
    task={...task, stills:null, film:null, ...task.checked};
  }
  trial=results[recording];
  attempt=trial?.attempts[number-1] ?? trial?.attempts[trial.top-1];
  tracks=items=null;
  for (const button of $('rooms').children) pressed(button,button.dataset.room===group);
  const possible = Object.values(catalog.cases).filter(t=>t.room===task.room);
  options($('task'),possible.map(t=>[t.task,names[t.task]]),task.task);
  $('shuffle').hidden=!catalog.cases[task.task+'-1'];
  $('seed').value=task.seed;
  side(recording,task,trial,attempt);
  const available=Boolean(task.stills?.length);
  document.querySelector('[data-mode="highlights"]').hidden=!available;
  setMode(which==='highlights' && !available?'views':which);
}

function tabsNav() {
  for (const [kind,[label,second,cover]] of Object.entries(tabs)) {
    const id=Object.keys(catalog.cases).find(k=>catalog.cases[k].room===kind+'-0');
    const button=el('button');
    button.dataset.room=kind;
    const img=el('img');
    img.src=imagePath(kind+'-0',cover,true);
    img.alt='';
    const text=el('span',label);
    text.append(el('small',second));
    button.append(img,text);
    button.onclick=()=>open(id);
    $('rooms').append(button);
  }
}

function folder() {
  if (mode==='items') return key;
  if (mode==='highlights') return recording+'-robot';
  return task.room;
}

function setMode(name, still=null) {
  $('film').pause();
  $('film').hidden=true;
  mode=name;
  syncURL();
  const robot=mode==='robot';
  for (const button of $('modes').children) pressed(button,button.dataset.mode===mode);
  const shots=catalog.rooms[task.room].shots;
  if (mode==='items') {
    views=task.steps.map(({view},i)=>[String(i).padStart(4,'0'),view]);
  } else if (mode==='highlights') {
    views=task.stills.map((row,i)=>[String(i).padStart(4,'0'),row.view]);
    if (task.film) views.unshift([task.film.poster,{title:'Video highlights'}]);
  } else {
    const main = {wafer:'robot',chip:'robot',screw:task.task.split('.')[1],tweezer:'rack'}[group];
    const order = [main, 'plan', 'room','overview','robot', ...Object.keys(shots)];
    views=[...new Set(order)].filter(k=>shots[k]).map(k=>[k,shots[k]]);
  }
  options($('angle'),views.map(([,v],i)=>[i,v.title]));
  const album=$('album');
  album.hidden=robot;
  album.replaceChildren();
  if (!robot) views.forEach(([id,v],i)=>{
    const b=el('button');
    b.title=v.title;
    b.append(Object.assign(el('img'),{src:imagePath(folder(),id,true),alt:v.title,loading:'lazy'}));
    b.onclick=()=>jump(i);
    album.append(b);
  });
  if (trial && robot) {
    options($('attempt'),trial.attempts.map(a=>[
      a.n,'Attempt '+a.n+(a.n===trial.top?' ★':'')+' · '+title(a.why)
    ]),attempt.n);
    const tracked=[['chassis','Follow base'],['left_index_DP','Left hand'],['right_index_DP','Right hand']];
    if (group==='tweezer') tracked.push(['wafer','Wafer'],['chip','Chip']);
    else if (group==='screw') {
      const key=task.task.split('.')[1];
      tracked.push(['screw/'+key,'Screw'],['driver/'+key,'Driver']);
    } else tracked.push(['sample',group==='wafer'?'Wafer':'Chip']);
    const angles=Object.entries(shots).map(([k,s])=>['station:'+k,s.title]);
    options($('target'),[...tracked,['fixed','Free camera'],...angles]);
  }
  step=-1;
  cursor=0;
  show(robot && !!trial,still?.time,still?.view);
}

async function loadScene(id) {
  if (!inspector) {
    initializing ??= import('./inspector.js').then(({createInspector})=>createInspector($('canvas')));
    inspector=await initializing;
  }
  if (version!==id || roomLoaded===task.room) return;
  const room=task.room;
  shared ??= json(DATA+'shared.gz');
  const [doc,geometry]=await Promise.all([json(DATA+room+'.gz'),shared]);
  if (version!==id) return;
  for (const [index,mesh] of Object.entries(doc.meshes)) {
    if (typeof mesh==='string') doc.meshes[index]=geometry[mesh];
  }
  roomLoaded=null;
  await inspector.load(doc);
  if (version!==id) return;
  document3d=doc;
  roomLoaded=room;
}

function readyControls(robot,waiting) {
  $('as3d').textContent=three?(robot?'Agent cameras':'Rendered views'):(robot?'3D replay':'Inspect in 3D');
  pressed($('as3d'),three);
  $('as3d').hidden=waiting;
  $('angle').hidden=robot;
  $('target').hidden=!robot || !three;
  $('attempt').hidden=!robot || waiting;
  $('toggle').hidden=!three || mode!=='views';
  $('full').hidden=three || robot;
  $('events').hidden=!robot || waiting;
  $('timeline').hidden=mode==='views' || mode==='highlights' || waiting;
  $('from-pose').hidden=true;
  $('cameras').hidden=three || !robot || waiting;
  $('photo').hidden=three || (robot && !waiting);
  $('canvas').hidden=!three;
  const help='Drag to orbit, scroll or pinch to zoom and double-click to focus.';
  if (robot) {
    $('hint').textContent=waiting?'':three?'Measured poses with interpolation. '+help:
      'Mast view above the two wrist cameras. The player advances by observation. The clock shows simulation seconds.';
  } else if (mode==='items') {
    $('hint').textContent=(task.smooth?'Handle fixtures guide the tools.':'Transfers are staged between measured process states.')+
      (three?' '+help:'');
  } else $('hint').textContent=three?help:'';
}

async function show(enabled, position=null, view=null) {
  const id=++version;
  stop();
  three=enabled;
  busy=true;
  const robot=mode==='robot';
  const waiting=robot && !trial;
  status('');
  readyControls(robot,waiting);
  if (waiting) {
    $('photo').src=imagePath(task.room,'robot');
    $('photo').alt='YAM-7 Duo at the starting position';
    status('The replay will appear when the trial finishes.');
    busy=false;
    return;
  }
  try {
    if (three) {
      status('Loading 3D model…');
      await loadScene(id);
      if (version!==id) return;
      inspector.pose(document3d.start);
      if ((robot || mode==='highlights') && !tracks) {
        const motion=await loadMotion(DATA+recording+'.motion.gz');
        if (version!==id) return;
        tracks=motion;
      }
      if (mode==='items' && !items) {
        const series=await json(DATA+key+'.items.gz');
        if (version!==id) return;
        items=series;
      }
    }
    if (robot && !three && $('cameras').dataset.key!==recording) {
      // A Blob supports frame seeking even if a static server ignores Range requests.
      status('Loading camera observations…');
      const response=await fetchAsset(DATA+recording+'.mp4');
      if (!response.ok) throw new Error('Camera observations unavailable');
      const clip=await response.blob();
      if (version!==id) return;
      if (cameraURL) URL.revokeObjectURL(cameraURL);
      cameraURL=URL.createObjectURL(clip);
      $('cameras').dataset.key=recording;
      $('cameras').src=cameraURL;
    }
    busy=false;
    status('');
    if (robot) {
      setAttempt(position);
      if (view && three) {
        $('target').value='fixed';
        inspector.view(view);
      }
    } else {
      limit=continuous()?items.at(-1).time:views.length-1;
      $('seek').max=limit;
      if (step<0 && continuous()) positionTo(0,true);
      else jump(Math.max(0,step));
    }
  } catch (error) {
    if (id!==version) return;
    busy=false;
    if (enabled) {
      initializing=shared=null;
      await show(false,position);
      status('3D could not load. '+error.message);
    } else status(error.message);
  }
}

function continuous() {
  return mode==='items' && task.smooth && three;
}

function mark(i) {
  if (i===step) return;
  step=i;
  $('angle').value=step;
  const album=$('album');
  [...album.children].forEach((item,n)=>pressed(item,i===n));
  const button=album.children[i];
  if (button) album.scrollLeft=button.offsetLeft-(album.clientWidth-button.offsetWidth)/2;
}

function jump(i) {
  if (busy) return;
  stop();
  if (mode==='highlights' && task.film && i===0 && three) {
    mark(i);
    show(false);
    return;
  }
  positionTo(continuous()?task.steps[i].time:i,true);
}

function highlight(i) {
  const film=Boolean(task.film && i===0);
  const screen=$('film');
  screen.hidden=!film;
  $('photo').hidden=film || three;
  $('as3d').hidden=film || !trial;
  $('from-pose').hidden=film || !trial;
  if (film) {
    screen.poster=imagePath(folder(),task.film.poster);
    const file=task.film.file || recording;
    if (screen.dataset.key!==file) {
      screen.dataset.key=file;
      screen.src=DATA+file+'.film.mp4';
    }
    if (trial) {
      attempt=trial.attempts[task.film.attempt-1];
      side(recording,task,trial,attempt);
    }
    $('full').href=screen.src;
    filmCaption(screen,task.film);
    return true;
  }
  screen.pause();
  const info=task.stills[Number(views[i][0])];
  if (trial) {
    attempt=trial.attempts[info.attempt-1];
    side(recording,task,trial,attempt);
    $('from-pose').onclick=()=>setMode('robot',info);
    if (three) inspector.pose(tracks.at(attempt.n,info.time,info.source_move));
  }
  $('hint').textContent='Recorded robot pose · Attempt '+info.attempt+' · '+info.time+' s';
  return false;
}

async function filmCaption(video, film) {
  const cuts=el('a','Cut list');
  const caption=el('span');
  const outcome=trial?title(attempt.why):'Trial in progress';
  cuts.href=DATA+(film.file || recording)+'.cuts.json';
  $('hint').replaceChildren('Attempt '+film.attempt+' · '+outcome+' · Time-compressed recording · ',caption,' ',cuts);
  try {
    const {cuts:timing}=await json(cuts.href);
    if (!caption.isConnected) return;
    video.ontimeupdate=()=>{
      const cut=timing.findLast(v=>v.clip_start<=video.currentTime) || timing[0];
      const [from,to]=cut.scene_time_s;
      caption.textContent=cut.title+' ('+from+'–'+to+' s).';
    };
    video.ontimeupdate();
  } catch {
    caption.textContent='Camera times unavailable.';
  }
}

function stage(i) {
  mark(i);
  const [name,shot]=views[i];
  const item=mode==='items';
  if (mode==='highlights' && highlight(i)) return;
  if (three) {
    if (item) inspector.pose(items[task.picks[i]]);
    inspector.view(shot);
    $('visible').checked=!shot.hide_robot;
  } else {
    const path=imagePath(folder(),name);
    $('photo').alt=shot.title;
    $('photo').src=path;
    $('full').href=path;
  }
  if (item) $('stamp').textContent=(i+1)+' / '+views.length+' · '+task.steps[i].time+' s';
}

function setAttempt(position) {
  const {n,events,samples,why}=attempt;
  $('events').replaceChildren();
  limit=three?tracks.duration(n):samples.length-1;
  $('seek').max=limit;
  const moments=[{name:'start',time:0,i:attempt.first},...events,
                 {name:why,time:attempt.grade.time_s,i:attempt.first+samples.length-1}];
  for (const moment of moments) {
    const label=title(moment.name);
    const b=el('button',label);
    b.title=label+' · '+moment.time+' s';
    b.dataset.at=three?moment.time:moment.i-attempt.first;
    b.onclick=()=>{
      stop();
      positionTo(+b.dataset.at);
    };
    $('events').append(b);
  }
  let start=position??0;
  if (!three && position!=null) {
    start=samples.findIndex(time=>time>=position);
    if (start<0) start=limit;
  }
  positionTo(start,true);
}

function yaw([,,,w,x,y,z]) {
  return Math.atan2(2*(w*z+x*y),1-2*(y*y+z*z));
}

function robotView(frame,reset) {
  const id=$('target').value;
  if (id==='fixed') return;
  if (id.startsWith('station:')) {
    if (reset) {
      inspector.view(document3d.shots[id.slice(8)]);
      inspector.showRobot(true);
    }
    return;
  }
  const index=document3d.bodies.indexOf(id);
  const target=frame.pose[index].slice(0,3);
  let turn=0;
  if (id==='chassis') {
    target[2]+=.85;
    const bearing=yaw(frame.pose[index]);
    turn=bearing-(reset?yaw(document3d.start.pose[index]):lastYaw);
    lastYaw=bearing;
  }
  if (!reset) {
    inspector.focus(target,turn);
    return;
  }
  let offset, lens;
  if (id==='chassis') {
    const s=document3d.shots.robot;
    offset=s.eye.map((v,j)=>v-s.target[j]);
    lens=s.lens;
  } else {
    let size=.22;
    if (id.includes('_index_')) size=.34;
    if (id.startsWith('screw/')) size=.04;
    if (id==='chip' || (id==='sample' && group==='chip')) size=.05;
    offset=[size,.52*size,.95*size];
    lens=42;
  }
  inspector.view({eye:target.map((v,j)=>v+offset[j]),target,lens});
  if (turn) inspector.focus(target,turn);
}

function cameraSeek(index) {
  const video=$('cameras');
  if (video.readyState>=1) video.currentTime=(index+.25)/3;
}

function robotFrame(pos,reset) {
  let t=pos;
  if (three) {
    const frame=tracks.at(attempt.n,pos);
    inspector.pose(frame);
    robotView(frame,reset);
  } else {
    const i=Math.floor(pos);
    t=attempt.samples[i];
    if (reset || i!==Math.floor(cursor)) cameraSeek(attempt.first+i);
  }
  $('stamp').textContent=t.toFixed(1)+' / '+attempt.grade.time_s+' s';
  for (const b of $('events').children) b.classList.toggle('active',+b.dataset.at<=pos);
}

function positionTo(position,reset=false) {
  const pos=Math.min(limit,Math.max(position,0));
  if (mode==='robot') robotFrame(pos,reset);
  else if (continuous()) {
    // Tool references have regular 20 or 50 ms sampling intervals.
    const index=Math.round((pos-items[0].time)/(items[1].time-items[0].time));
    const f=items[Math.max(0,Math.min(items.length-1,index))];
    inspector.pose(f);
    if (reset || playing || step<0) inspector.view(f.view);
    mark(Math.max(0,task.steps.findLastIndex(row=>row.time<=pos)));
    $('stamp').textContent=pos.toFixed(1)+' / '+limit+' s';
  } else if (reset || step!==Math.floor(pos)) stage(Math.floor(pos));
  cursor=pos;
  $('seek').value=pos;
}

let timer;
function stop() {
  playing=false;
  cancelAnimationFrame(timer);
  $('play').textContent='Play';
}

function tick(now) {
  const dt=(now-previousTime)/1000;
  if (dt>=.035) {
    const units=mode==='robot'?(three?1:3):(continuous()?1:.44);
    positionTo(cursor+Math.min(dt,.5)*units*Number($('rate').value));
    previousTime=now;
  }
  if (cursor>=limit) stop();
  else timer=requestAnimationFrame(tick);
}

function bind() {
  // Retry each broken thumbnail or still once, only if it is still on screen.
  document.addEventListener('error',event=>{
    const image=event.target;
    if (!(image instanceof HTMLImageElement) || !image.src || image.dataset.retry===image.src) return;
    const src=image.src;
    image.dataset.retry=src;
    setTimeout(()=>{
      if (image.isConnected && image.src===src) image.src=src;
    },750);
  },true);
  $('task').onchange=$('seed').onchange=$('series').onchange=()=>{
    open($('task').value+'-'+$('seed').value,mode,$('series').value);
  };
  $('angle').onchange=()=>jump(Number($('angle').value));
  for (const b of $('modes').children) b.onclick=()=>setMode(b.dataset.mode);
  $('as3d').onclick=()=>{
    const pos=mode==='robot'?(three?cursor:attempt.samples[Math.floor(cursor)]):null;
    show(!three,pos);
  };
  $('visible').onchange=()=>inspector.showRobot($('visible').checked);
  $('target').onchange=()=>{if (!busy) positionTo(cursor,true)};
  $('attempt').onchange=()=>{
    stop();
    attempt=trial.attempts[Number($('attempt').value)-1];
    syncURL();
    if (!busy) setAttempt(null);
    side(recording,task,trial,attempt);
  };
  $('cameras').onloadedmetadata=()=>{
    if (mode==='robot' && !three && trial) cameraSeek(attempt.first+Math.floor(cursor));
  };
  $('cameras').onerror=()=>{
    if (!$('cameras').hidden) status('This video requires H.264 playback. The trial download includes the original RGB files.');
  };
  $('seek').oninput=()=>{
    stop();
    if (!busy) positionTo(+$('seek').value,continuous());
  };
  $('play').onclick=()=>{
    if (busy) return;
    if (playing) return stop();
    if (cursor>=limit) positionTo(0,true);
    playing=true;
    previousTime=performance.now();
    $('play').textContent='Pause';
    timer=requestAnimationFrame(tick);
  };
  $('expand').onclick=async()=>{
    const viewer=$('viewer');
    if (document.fullscreenElement) await document.exitFullscreen();
    else if (viewer.requestFullscreen) await viewer.requestFullscreen();
    else viewer.classList.toggle('expanded');
  };
  $('pickup-film').onclick=e=>{
    if (e.ctrlKey || e.metaKey) return;
    e.preventDefault();
    open('tweezer.transfer-0','highlights');
    $('film').play().catch(()=>{});
  };
}

async function main() {
  [catalog,results]=await Promise.all([json('./mobile/catalog.json'),json('./mobile/results.json')]);
  tabsNav();
  $('pickup-film').hidden=!catalog.cases['tweezer.transfer-0'].film;
  scores(catalog,results,(id,series,view='robot')=>open(id,view,series));
  hardware(catalog.hardware);
  bind();
  const query=new URLSearchParams(location.search);
  const id=query.get('trial');
  const tab=query.get('view');
  $('startup').hidden=true;
  document.querySelector('.layout').hidden=false;
  const entry=Object.hasOwn(catalog.cases,id)?id:'fab.etch_rinse-0';
  open(entry,['robot','items','highlights'].includes(tab)?tab:'views',
       query.get('run')==='original'?'original':'checked',
       tab==='robot'?Number(query.get('attempt')):undefined);
  if (['#scores','#equipment'].includes(location.hash)) $(location.hash.slice(1)).scrollIntoView();
}
main().catch(e=>{ $('startup').textContent='The room catalog could not load. '+e.message });
