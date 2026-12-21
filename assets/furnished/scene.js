import {fetchAsset,loadMotion} from './motion.js';
import {checks,contactReadings,el,link,outcome,scoreTable,title} from './report.js';
import {coaterEvents,resistPose} from './resist.js';

const $ = id => document.getElementById(id);
const modes = ['photos','tour','physics','items','trial'];
const files = './furnished/';
const state = {};
let catalog,results,task,model,run,attempt,media;
let revision=0, sceneDoc,sceneID,inspector,tour,worker,motion,motionID,refs,refID;
let raf,playClock,tracking,pose,loadingScene,videoTask,gripFrame;
let videoTicket, doses;

async function asset(url) {
  const response = await fetchAsset(url);
  if (!response.ok) throw Error('Download failed ('+response.status+').');
  if (!url.endsWith('.gz')) return response;
  const blob = await response.blob();
  const magic = new Uint8Array(await blob.slice(0,2).arrayBuffer());
  const stream = magic[0]===31 && magic[1]===139 ?
    blob.stream().pipeThrough(new DecompressionStream('gzip')) : blob.stream();
  return new Response(stream);
}

async function json(url) {
  return (await asset(url)).json();
}

async function readScene(room) {
  const base = media+'scene/';
  const doc = await json(base+room+'.gz');
  // A shared buffer holds each distinct mesh field once, in its native
  // precision. Cache it across layouts using the browser's HTTP cache.
  const libraries = new Map();
  await Promise.all(doc.libraries.map(async name => {
    const buffer = await asset(base+name+'.bin.gz');
    libraries.set(name, await buffer.arrayBuffer());
  }));
  for (const mesh of Object.values(doc.meshes)) {
    for (const [key, [bank, offset, count]] of Object.entries(mesh)) {
      const Type = key === 'faces' ? Uint32Array : Float32Array;
      mesh[key] = new Type(libraries.get(bank), offset, count);
    }
  }
  Object.assign(doc.shots, catalog.models[room].extraViews);
  const group=catalog.models[room].group;
  doc.environment=media+'env/'+group+'.hdr';
  if (catalog.models[room].light) doc.light=files+'light/'+group+'.webp';
  if (catalog.models[room].bounce) {
    doc.bounce=await (await asset(files+'light/'+group+'.gz')).arrayBuffer();
  }
  if (catalog.models[room].bay) {
    const data=await (await asset(files+'light/'+group+'-bay.gz')).arrayBuffer();
    doc.bay={...catalog.models[room].bay, data};
  }
  const bank=catalog.models[room].reflections;
  if (bank) {
    doc.reflections=await (await asset(media+'env/'+bank+'.gz')).arrayBuffer();
  }
  if (group==='wafer') {
    // The XETCH panel already carries its pump legend.
    doc.solids=doc.solids.filter(g=>g.name!=='pump_legend');
  }
  if (group==='screw') {
    const machined=await json(base+'optical-detail.gz');
    for (const mesh of Object.values(machined)) {
      mesh.verts=Float32Array.from(mesh.verts);
      mesh.faces=Uint32Array.from(mesh.faces);
      if (mesh.normals) mesh.normals=Float32Array.from(mesh.normals);
    }
    // Use the drilled shaft and the tap profile from the Cycles model.
    const shaft=doc.solids.find(g=>g.name==='optical_post');
    doc.meshes[shaft.mesh]=machined.post;
    doc.solids=doc.solids.filter(g=>!g.name.startsWith('post_bore'));
    doc.tap=machined.tap;
  }
  return doc;
}

function options(id, entries, preferred) {
  const list=$(id);
  list.replaceChildren(...entries.map(([k,v])=>new Option(v,k)));
  const value=String(preferred);
  if (entries.some(([key])=>String(key)===value)) list.value=value;
  list.hidden=entries.length===0;
  return list.value;
}

function selected(id,query) {
  const list=$(id);
  for (const button of list.querySelectorAll('button')) {
    if (query(button)) button.setAttribute('aria-current','true');
    else button.removeAttribute('aria-current');
  }
}

function notice(text) {
  $('load').textContent=text;
  $('load').hidden=!text;
}

function showError(error) {
  const box=el('div');
  box.setAttribute('role','alert');
  box.append(el('p',error.message || String(error)));
  const retry=el('button','Try again');
  retry.onclick=()=>render();
  box.append(retry);
  $('load').hidden=false;
  $('load').replaceChildren(box);
}

function hint(text) {
  $('hint').textContent=text;
  $('hint').hidden=!text;
}

function surface(id) {
  for (const node of ['video','photo','pano','orbit']) $(node).hidden=node!==id;
}

function address() {
  const p=new URLSearchParams({trial:state.key,mode:state.mode});
  if (state.angle) p.set('angle',state.angle);
  if (state.mode==='trial' && attempt) p.set('attempt',attempt.n);
  if (state.cue && ((state.mode==='trial' && ['motion','basket'].includes(state.source)) ||
                    state.mode==='physics')) p.set('cue',state.cue);
  if (state.source && ['trial','physics'].includes(state.mode)) p.set('source',state.source);
  if (state.three) p.set('inspect','1');
  history.replaceState(null,'','?'+p.toString()+location.hash);
}

function selectTrial(key,opts={}) {
  if (!Object.hasOwn(catalog.tasks,key)) key=Object.keys(catalog.tasks)[0];
  task=catalog.tasks[key];
  model=catalog.models[task.room];
  run=results[key];
  attempt=run?.attempts.find(a=>a.n===Number(opts.attempt)) ||
          run?.attempts.find(a=>a.n===run.top);
  Object.assign(state,{key,mode:modes.includes(opts.mode)?opts.mode:'photos',
                       angle:opts.angle,source:opts.source,three:opts.inspect==='1',cue:opts.cue});
  const tourButton=$('tabs').querySelector('[data-mode="tour"]');
  tourButton.hidden=!model.orientations;
  if (state.mode==='tour' && tourButton.hidden) state.mode='photos';
  const replayButton=$('tabs').querySelector('[data-mode="trial"]');
  replayButton.disabled=!run?.complete;
  if (state.mode==='trial' && replayButton.disabled) state.mode='photos';
  selected('rooms',button=>button.dataset.group===model.group);
  const entries=Object.values(catalog.tasks).filter(t=>t.room===task.room);
  options('task',entries.map(t=>[t.task,t.name]),task.task);
  $('seed').value=String(task.seed);
  $('layout').hidden=!task.layout;
  $('goal').textContent=task.goal;
  $('prompt').href=files+'prompts/'+task.task+'.txt';
  const releases=[
    ['Python simulator and grading','furnished-lab.zip'],
    ['MuJoCo · '+catalog.groups[model.group]+(task.layout?' '+task.layout:''),task.room+'.zip']
  ];
  if (model.blend) releases.push(['Blender · editable room',task.room+'.blend']);
  if (run?.complete) releases.push(['Robot trial · observations and motion','trial-'+key+'.zip']);
  const downloads=$('downloads');
  downloads.replaceChildren();
  for (const [name,file] of releases) {
    const li=el('li');
    li.append(link(name,catalog.release+file));
    downloads.append(li);
  }
  return render();
}

function mode(next) {
  if (next===state.mode) return render();
  let angle, liveView;
  if (next==='physics' && $('load').hidden) {
    if (state.mode==='tour' && model.tourEye) {
      liveView = {...tour.viewpoint(model.tourEye),title:'From 360°',hide_robot:true};
    }
    if (state.mode==='photos') {
      if (state.angle!=='room') angle=state.angle;
      if (state.three) liveView={...inspector.viewpoint(),title:'From 3D view'};
    }
  }
  Object.assign(state,{mode:next,source:null,angle,three:false,cue:null});
  render(liveView);
}

function stopPlay() {
  cancelAnimationFrame(raf);
  raf=null;
  $('play').textContent='Play';
  $('video').pause();
}

function resetUI() {
  stopPlay();
  gripFrame=null;
  $('seek').min=0;
  $('seek').onkeydown=null;
  $('seek').onchange=null;
  tracking=null;
  inspector?.grips(null);
  inspector?.measure.toggle(false);
  $('measure').setAttribute('aria-pressed','false');
  worker?.terminate();
  worker=null;
  tour?.clear();
  const video=$('video');
  if (videoTicket!=null) video.cancelVideoFrameCallback(videoTicket);
  videoTicket=null;
  video.onerror=video.ontimeupdate=video.onloadedmetadata=video.onended=video.onseeked=video.onplay=null;
  for(const key of ['source','attempt','angle','friction','show','orbit-toggle','reset','original','controls',
                     'push','follow','prev','next','measure','squeeze','inspect-frame']) $(key).hidden=true;
  $('events').replaceChildren();
  $('strip').replaceChildren();
  $('angle').onchange=null;
  $('friction').onchange=null;
  $('numbers').ontoggle=null;
  $('numbers').querySelector('summary').textContent='Measurements';
  $('orbit-toggle').setAttribute('aria-pressed',String(state.three));
  hint('');
  notice('');
  surface(null);
}

async function render(liveView) {
  const id=++revision;
  resetUI();
  selected('tabs',button=>button.dataset.mode===state.mode);
  outcome(task,run,attempt,state.mode,()=>mode('trial'));
  try {
    if (state.mode==='photos' || state.mode==='items') await album(id);
    if (state.mode==='tour') await around(id);
    if (state.mode==='physics') await physics(id,liveView);
    if (state.mode==='trial') await replay(id);
    if (id===revision) address();
  } catch(error) {
    if (id===revision) showError(error);
  }
}

async function loadRoom(id) {
  surface('orbit');
  const room=task.room;
  if (sceneID!==room) {
    notice('Loading the 3D room…');
    // Reuse an in-flight model load when the controls change rapidly.
    if (loadingScene?.room!==room) {
      const pending = loadingScene = {room};
      const isActive = () => loadingScene===pending && task.room===room;
      pending.ready=(async ()=>{
        const [module,doc,response]=await Promise.all([
          import('./inspector.js'), readScene(room),
          inspector ? null : asset(files+'light/response.gz').then(r=>r.arrayBuffer())
        ]);
        if (!isActive()) return;
        if (!inspector) inspector=await module.createInspector($('orbit'),response);
        await inspector.load(doc,isActive);
        if (!isActive()) return;
        sceneID=room;
        // The geometry holds typed views. Let the staging metadata go.
        delete doc.meshes;
        delete doc.textures;
        sceneDoc=doc;
      })().finally(()=>{if(loadingScene===pending) loadingScene=null;});
    }
    await loadingScene.ready;
  }
  if (id!==revision || sceneID!==room) return false;
  inspector.pose(sceneDoc.start);
  inspector.showRobot(false);
  notice('');
  return true;
}

function camera(key,robot) {
  inspector.view(key);
  inspector.showRobot(robot);
  $('robot').checked=robot;
  tracking=null;
}

function angles(preferred,changed) {
  const values=Object.entries(model.shots);
  const selected=options('angle',values,preferred);
  $('angle').onchange=()=>{
    state.angle=$('angle').value;
    state.cue=null;
    changed(state.angle);
    address();
  };
  state.angle=selected;
  changed(selected);
}

const orbitHint='Drag to orbit. Scroll or pinch to zoom. Double-click a feature to center the view.';

async function album(id) {
  const items=state.mode==='items';
  const collection=items?'item/'+state.key:'photo/'+task.room;
  const available=key=>items?task.hasItemPhotos:model.photos.includes(key);
  const views=Object.entries(items?task.items:model.shots);
  const pictures=views.filter(([key])=>available(key));
  if (!pictures.length) state.three=true;
  const shots=state.three?views:pictures;
  const orbit=$('orbit-toggle');
  orbit.hidden=!pictures.length;
  orbit.textContent=state.three?'Show render':'Inspect in 3D';
  orbit.setAttribute('aria-pressed',String(state.three));
  if (state.three) {
    if (!await loadRoom(id)) return;
    if (items && refID!==state.key) {
      const key=state.key;
      notice('Loading item poses…');
      const rows=await json(files+'items/'+key+'.gz');
      if(id!==revision) return;
      refs=rows;
      refID=key;
      notice('');
    }
    $('show').hidden=items;
    $('measure').hidden=false;
    $('measure').onclick=()=>{
      const active=!inspector.measure.active;
      inspector.measure.toggle(active);
      $('measure').setAttribute('aria-pressed',String(active));
      hint(active ? 'Select two surface points for their straight-line distance. Drag to orbit. Select another point to start over.' : orbitHint);
    };
    hint(orbitHint);
  } else {
    surface('photo');
    $('original').hidden=false;
  }
  state.angle=options('angle',shots,state.angle);
  $('prev').hidden=$('next').hidden=shots.length<2;
  const path=angle=>collection+'/'+angle;
  const strip=$('strip');
  function choose(key) {
    state.angle=$('angle').value=key;
    selected('strip',button=>button.dataset.key===key);
    const thumb=strip.querySelector('[aria-current]');
    if (thumb) strip.scrollLeft=thumb.offsetLeft-strip.offsetLeft-(strip.clientWidth-thumb.clientWidth)/2;
    if (state.three) {
      if (items) {
        const frame=refs[+key];
        inspector.pose(frame);
        camera(frame.view,false);
      } else camera(key,!sceneDoc.shots[key].hide_robot);
    } else {
      const photo=$('photo');
      photo.alt=shots.find(v=>v[0]===key)[1];
      const preview=files+'img/'+path(key)+'.webp';
      const full=media+path(key)+'.webp';
      photo.sizes=Math.ceil($('stage').clientWidth)+'px';
      photo.srcset=preview+' 1536w, '+full+' 3840w';
      photo.src=preview;
      $('original').href=full;
    }
    address();
  }
  for (const [key,label] of pictures) {
    const button=el('button');
    button.dataset.key=key;
    button.title=label;
    const image=el('img');
    image.src=files+'thumb/'+path(key)+'.webp';
    image.alt=label;
    image.loading='lazy';
    button.append(image);
    button.onclick=()=>choose(key);
    strip.append(button);
  }
  $('angle').onchange=()=>choose($('angle').value);
  function relative(delta) {
    const index=($('angle').selectedIndex+shots.length+delta)%shots.length;
    choose(shots[index][0]);
  }
  $('prev').onclick=()=>relative(-1);
  $('next').onclick=()=>relative(1);
  choose(state.angle);
}

async function around(id) {
  surface('pano');
  notice('Opening panorama…');
  const module=await import('./panorama.js');
  if(id!==revision) return;
  tour ||= module.panorama($('pano'));
  const directions=model.orientations;
  state.angle=options('angle',Object.keys(directions).map(k=>[k,k]),state.angle);
  await tour.load(media+'tour/'+task.room+'/',directions[state.angle],model.tourColumns);
  if(id!==revision) return;
  notice('');
  hint('Drag to look around. Scroll or pinch to zoom. Select Move objects to reach into this view.');
  $('reset').hidden=false;
  $('reset').textContent='Recenter';
  $('reset').onclick=()=>tour.turn(directions[state.angle]);
  $('angle').onchange=()=>{
    state.angle=$('angle').value;
    tour.turn(directions[state.angle]);
    address();
  };
}

function video(url,id,onReady) {
  surface('video');
  const screen=$('video');
  screen.controls=true;
  screen.playbackRate=1;
  screen.onerror=()=>{ if (revision===id) showError(Error('The recording could not load.')); };
  if (videoTask===url && screen.readyState>=1) onReady(screen);
  else {
    videoTask=url;
    screen.onloadedmetadata=()=>{if (revision===id) onReady(screen);};
    screen.src=url;
    screen.load();
  }
}

function videoReadings(screen, fps, length, update) {
  function display(time) {
    update(Math.min(length-1,Math.floor(time*fps+1e-5)));
  }
  screen.onseeked=()=>display(screen.currentTime);
  if (screen.requestVideoFrameCallback) {
    const id=revision;
    const tick=(now, frame)=>{
      if (revision!==id) return;
      display(frame.mediaTime);
      videoTicket=screen.requestVideoFrameCallback(tick);
    };
    videoTicket=screen.requestVideoFrameCallback(tick);
  } else screen.ontimeupdate=screen.onseeked;
  display(screen.currentTime);
}

function contactCaption(source,row,phase) {
  const reading=$('push');
  if (source==='lead') {
    reading.title='Displacement relative to a second run with the hand held above the desk';
    reading.textContent='Lead '+row.lead_mm.toFixed(1)+' mm · Keyboard '+row.keyboard_travel_mm.toFixed(1)+' mm';
    hint('Scripted Sharpa contact · '+phase+' · '+row.time.toFixed(2)+
      ' s. Peak contact during this frame was '+row.lead_contact_N.toFixed(2)+' N on the cable and '+
      row.keyboard_contact_N.toFixed(2)+' N on the keyboard.');
  } else if (source==='pull') {
    reading.title='Force applied during the current phase';
    reading.textContent=phase+' · '+row.force_N.toFixed(2)+' N';
    hint('Force test at '+row.time.toFixed(2)+' s · Keyboard travel '+row.keyboard_travel_mm.toFixed(1)+
         ' mm · lead lift '+row.lift_mm.toFixed(1)+' mm. The recording plays at 0.4× speed.');
  } else if (source==='basket') {
    reading.title='Basket angle from vertical and peak normal forces on the chip';
    const force = value => value >= 1 ? value.toFixed(2)+' N' : (value*1000).toFixed(1)+' mN';
    reading.textContent='Tilt '+row.tilt.toFixed(1)+'° · Basket '+force(row.basket_N);
    if (row.pick_N>0) reading.textContent+=' · Tweezers '+force(row.pick_N);
    if (row.glass_N>0) reading.textContent+=' · Beaker '+force(row.glass_N);
    if (row.tray_N>0) reading.textContent+=' · Tray '+force(row.tray_N);
    hint('Attempt '+attempt.n+' · '+row.time.toFixed(2)+' s · '+phase+
         '. Playback is at 0.2× speed. Each force is the peak normal load from that object on the chip over the preceding 10 ms.');
  } else {
    reading.title='Motion relative to the dipper and highest jet force so far';
    reading.textContent='Motion '+row.travel_mm.toFixed(2)+' mm · Peak jet '+row.peak_mN.toFixed(1)+' mN';
    hint(phase+' · '+row.ms+' ms from the start of a 120 ms valve press. The item-only test continues after a grading failure. The recording plays at 0.04× speed.');
  }
}

// Poses and measurements share a film frame index, including the pauses
// on each end of the two slow-motion nitrogen comparisons.
async function contactFilm(id,source) {
  const path={lead:'contact/lead',jet:'contact/jet-'+model.group,
              pull:'pull/'+model.group+'-0',basket:'contact/'+state.key+'-slip'}[source];
  const fps=source==='lead' ? 50/3 : 20;
  const data=await json(files+path+'.json');
  if (id!==revision) return;
  const rows=data.rows || data;
  const cuts=data.cuts || rows.flatMap((row,i)=>
    row.phase===rows[i-1]?.phase ? [] : [{name:row.phase,at:i/fps}]);
  let current=Math.max(0,Math.min(rows.length-1,parseInt(state.cue,10)||0));
  const initial=current/fps;
  function display(index) {
    current=index;
    const phase=rows[index].phase || cuts.findLast(c=>c.at<=index/fps).name;
    contactCaption(source,rows[index],phase);
  }
  $('push').hidden=false;
  if (!state.three) {
    video(media+path+'.mp4',id,screen=>{
      screen.currentTime=initial;
      eventList(cuts,cut=>{screen.currentTime=cut.at+.005;});
      videoReadings(screen,fps,rows.length,display);
      $('inspect-frame').hidden=false;
      $('inspect-frame').onclick=()=>{
        state.cue=current;
        state.three=true;
        render();
      };
    });
    return;
  }
  if (!await loadRoom(id)) return;
  notice('Loading contact poses…');
  const frames=await json(media+path+'.gz');
  if (id!==revision) return;
  if (frames.length!==rows.length) throw Error('Incomplete contact recording.');
  const reset=$('reset');
  reset.hidden=false;
  reset.textContent='Recorded view';
  reset.onclick=()=>camera(frames[current].view,source==='lead'||source==='basket');
  $('orbit-toggle').hidden=false;
  $('orbit-toggle').textContent='Back to video';
  $('controls').hidden=false;
  $('play').disabled=false;
  $('speed').value='1';
  $('seek').max=(frames.length-1)/fps;
  // The jet moves for only a few dozen milliseconds. On a narrow
  // slider, one keyboard step should still select just one measured pose.
  $('seek').onkeydown=event=>{
    if (event.key!=='ArrowLeft' && event.key!=='ArrowRight') return;
    event.preventDefault();
    stopPlay();
    showAt((current+(event.key==='ArrowLeft' ? -1 : 1))/fps);
    address();
  };
  $('seek').onchange=address;
  gripFrame=time=>{
    const old=frames[current].view.title;
    display(Math.min(frames.length-1,Math.floor(time*fps+1e-5)));
    state.cue=current;
    if (frames[current].view.title!==old) reset.onclick();
    return frames[current];
  };
  eventList(cuts,cut=>{
    stopPlay();
    showAt(cut.at);
    reset.onclick();
    address();
  });
  showAt(initial);
  reset.onclick();
  notice('');
}

async function physics(id,liveView) {
  const sources=[['live','Interactive room']];
  if (model.pull) sources.push(['pull',task.layout ? 'Cable pull test · A' : 'Cable pull test']);
  if (model.lead) sources.push(['lead','Sharpa contact · USB lead']);
  if (model.jet) sources.push(['jet','Nitrogen jet test']);
  if (model.group==='screw') sources.push(['taper','Tweezer friction · M3 A']);
  if (task.room==='tweezer-0') {
    sources.push(['chip','Sharpa grip · chip'],['wafer','Sharpa grip · wafer'],['hold','Long wafer hold']);
  }
  state.source=options('source',sources,state.source);
  $('source').hidden=sources.length===1;
  if (state.source==='taper') {
    if (state.key!=='screw.large-0') {
      return selectTrial('screw.large-0',{mode:'physics',source:'taper'});
    }
    return screwRelease(id);
  }
  if (['chip','wafer','hold'].includes(state.source)) return carry(id,state.source);
  if (state.source==='pull' && state.three && task.seed===1) {
    return selectTrial(task.task+'-0',{mode:'physics',source:'pull',inspect:'1',cue:state.cue});
  }
  if (['lead','pull','jet'].includes(state.source)) return contactFilm(id,state.source);
  if (!await loadRoom(id)) return;
  angles(state.angle||'keys',key=>camera(key,false));
  if (liveView) {
    if (liveView.autoFocus) state.angle=null;
    recordedView(liveView,liveView.title,false);
  }
  notice('Starting MuJoCo…');
  const sim=new Worker(new URL('./physics.js',import.meta.url),{type:'module'});
  worker=sim;
  const send=request=>sim.postMessage(request);
  sim.onerror=()=>{if (id===revision) showError(Error('Could not start the physics worker.'));};
  sim.onmessage=({data})=>{
    if (id!==revision) return;
    if (data.op==='error') {
      inspector.grips(null);
      showError(Error(data.message));
    }
    if (data.op==='ready') {
      notice('');
      const grip={movable:new Set(data.movable),send};
      inspector.grips(grip);
      const details=$('numbers');
      details.querySelector('summary').textContent='Contact measurements';
      details.ontoggle=()=>send({op:'inspect',open:details.open});
      if (details.open) details.ontoggle();
      $('metrics').replaceChildren();
      $('reset').hidden=false;
      $('reset').textContent='Reset objects';
      $('reset').onclick=()=>{
        notice('');
        inspector.grips(grip);
        send({op:'reset'});
      };
      $('push').hidden=false;
      hint('Drag a loose item or cable. While holding it, scroll or slide a second finger up to pull closer, down to push away. Drag empty space or Shift-drag to orbit. Double-click to focus. Instrument cycles and pouring run in the Python simulator.');
    }
    if (data.op==='pose') {
      inspector.physics(data.poses);
      $('push').hidden=data.travel==null;
      $('numbers').hidden=data.travel==null;
      if (data.contact) contactReadings(data.contact);
      if (data.travel!=null) {
        $('push').textContent=data.force.toFixed(2)+' N · '+data.travel.toFixed(1)+' mm';
        $('push').title='Applied force and displacement of the selected point';
      }
    }
  };
  send({op:'load',url:new URL(files+'models/'+task.room+'.gz',location.href).href});
}

function eventList(events,seek) {
  $('events').replaceChildren();
  for (const event of events) {
    const button=el('button',title(event.name));
    if (event.time!=null) button.append(el('span',event.time.toFixed(event.shot?2:1)+' s'));
    button.onclick=()=>seek(event);
    $('events').append(button);
  }
}

function yaw([,,,w,x,y,z]) {
  return Math.atan2(2*(w*z+x*y),1-2*(y*y+z*z));
}

function follow(frame,which) {
  if (!which) return;
  const index=sceneDoc.bodies.indexOf(which);
  const point=frame.pose[index];
  if (!point) return;
  const focus=point.slice(0,3);
  const base=which==='chassis';
  if (base) focus[2]+=.92;
  if (gripFrame && which.startsWith('tool')) focus[2] += state.source==='chip' ? .075 : .02;
  const turn=base && tracking?.which===which ? yaw(point)-tracking.yaw:0;
  inspector.focus(focus,turn);
  tracking={which,yaw:yaw(point)};
}

function showAt(seconds, move) {
  const time=Math.min(+$('seek').max,Math.max(+$('seek').min,+seconds));
  const coater=!gripFrame && task.task==='fab.coat_bake' ? doses?.[attempt.n] : null;
  const frame=gripFrame ? gripFrame(time) : motion.at(attempt.n,time,move,coater);
  if (coater) {
    const dose=frame.resist=resistPose(coater,time);
    $('push').hidden=!dose;
    if (dose) {
      $('push').title='Cumulative dose and spindle speed averaged over a 10 ms interval';
      const amount=dose.received ? 'Received '+dose.received.toFixed(2) : 'Off chip '+dose.missed.toFixed(2);
      $('push').textContent=amount+' µL'+(dose.rpm==null ? '' : ' · '+Math.round(dose.rpm)+' rpm');
    }
  }
  const receivingVolume = inspector.pose(frame);
  if (!gripFrame && !coater) {
    $('push').hidden=receivingVolume==null;
    if (receivingVolume!=null) {
      $('push').title='Total liquid in the receiving beaker at this point in the replay';
      $('push').textContent='In beaker '+(receivingVolume*1e6).toFixed(1)+' mL';
    }
  }
  if (!$('follow').hidden) follow(frame,$('follow').value);
  pose=frame;
  $('seek').value=time;
  $('time').textContent=time.toFixed(2)+' / '+(+$('seek').max).toFixed(2)+' s';
}

function recordedView(shot,description,robot=true) {
  $('follow').value='';
  $('angle').querySelector('[value="recorded"]')?.remove();
  const label=new Option(description,'recorded',false,true);
  label.disabled=true;
  $('angle').prepend(label);
  camera(shot,robot);
}

function inspectRecording(frameIndex) {
  const button=$('inspect-frame');
  button.hidden=false;
  button.onclick=()=>{
    $('video').pause();
    state.cue=state.source+'-'+frameIndex();
    state.source='motion';
    render();
  };
}

function carryCameras(sample,tool) {
  const chip=sample==='chip';
  options('follow',[[sample,'Sample close-up'],[tool,'Tweezers and hand'],['chassis','Mobile base']],sample);
  $('follow').onchange=()=>{
    const key=$('follow').value;
    if (key==='chassis') camera('robot',true);
    else {
      const target=pose.pose[sceneDoc.bodies.indexOf(key)].slice(0,3);
      const distance=key===sample ? (chip ? .088 : .40) : .84;
      const direction=chip ? [-.29,.77,.57] : [.93,-.18,.31];
      camera({target,eye:target.map((x,i)=>x+direction[i]*distance),lens:60},true);
    }
    showAt($('seek').value);
  };
}

async function screwRelease(id) {
  if (!await loadRoom(id)) return;
  notice('Loading the two screw releases…');
  const prefix=media+'contact/taper';
  const [test,record]=await Promise.all([json(prefix+'.gz'),loadMotion(prefix+'.motion.gz')]);
  if (id!==revision) return;

  const shots=[
    {title:'Screw and fixture',target:[.5378,.16775,.924],eye:[.5688,.06975,1.012],lens:68},
    {title:'Mounting hole',target:[.5578,.16475,.928],eye:[.5688,.10775,.965],lens:90}
  ];
  options('angle',shots.map((shot,i)=>[i,shot.title]),state.angle);
  $('angle').onchange=()=>{
    state.angle=$('angle').value;
    camera(shots[state.angle],true);
    address();
  };
  options('friction',[[82,'Trial setting · µ 0.82'],[28,'Lower friction · µ 0.28']],28);
  $('friction').onchange=()=>{
    stopPlay();
    showAt($('seek').value);
    const result=$('friction').value==='82' ? 'The tweezers righted the screw.' :
      'The screw fell away from the hole.';
    hint('Recorded M3 A controls from attempt 2, replayed at two friction settings. '+
      'Switch settings to compare the same instant. '+result);
  };
  gripFrame=time=>{
    const key=$('friction').value;
    const rows=test.rows[key];
    const row=rows.findLast(r=>r.s<=time+.00001)||rows[0];
    $('push').textContent='Off axis '+row.radial_mm.toFixed(2)+' mm · Tilt '+row.tilt_deg.toFixed(1)+'°';
    return record.at(key,time);
  };
  $('controls').hidden=$('push').hidden=false;
  $('push').title='Screw head distance from the hole axis and shaft angle from vertical';
  $('play').disabled=false;
  $('speed').value='.25';
  $('seek').min=test.min_s;
  $('seek').max=test.max_s;
  $('seek').value=125.04;
  eventList([
    {name:'In the jaws',time:125.04}, {name:'Release',time:125.68},
    {name:'Screw tilts',time:126.62}, {name:'After release',time:130.62},
    {name:'Tweezers return',time:150.26}, {name:'After withdrawal',time:test.max_s},
  ],cue=>{ stopPlay(); showAt(cue.time); });
  $('angle').onchange();
  $('friction').onchange();
  notice('');
}

function longHold(trials,record) {
  options('angle',[[0,'Original grip'],[35,'35 mm closer to tip']],state.angle);
  gripFrame=time=>{
    const rows=trials[state.angle].rows;
    const row=rows.findLast(r=>r.s<=time+.0001)||rows[0];
    $('push').textContent='Jaw '+row.grip_N.toFixed(2)+' N · Tilt '+row.tilt_deg.toFixed(1)+
      '° · Slip '+row.sample_slip_mm.toFixed(2)+' mm';
    return record.at(state.angle,time);
  };
  $('angle').onchange=()=>{
    state.angle=$('angle').value;
    const test=trials[state.angle];
    const cues=[{name:'After travel',time:3}];
    if (test.tilt_deg_time) cues.push({name:'Tilt over 15°',time:test.tilt_deg_time});
    if (test.sample_slip_mm_time) cues.push({name:'Slip over 3 mm',time:test.sample_slip_mm_time});
    cues.push({name:test.stop?title(test.stop):'Three minutes',time:test.time_s});
    eventList(cues,cue=>{ stopPlay(); showAt(cue.time); });
    $('seek').max=test.time_s;
    hint('Scripted carry followed by a stationary hold. Switching grips keeps the same finger targets and cart request. The first pose sets the pinch position on the 6WF paddle.');
    showAt($('seek').value);
    address();
  };
  $('speed').value='12';
  $('push').title='Weaker jaw load, tilt from horizontal and wafer slip in the paddle';
  $('angle').onchange();
}

function closeFingers(trials,record) {
  const closure=$('closure');
  gripFrame=time=>{
    const p=closure.value;
    const rows=trials[p].rows;
    const row=rows.findLast(r=>r.s<=time+.0001)||rows[0];
    $('push').textContent='Jaw '+row.grip_N.toFixed(3)+' N · Slip '+row.slip_mm.toFixed(2)+
      ' mm · Base '+row.base_mm.toFixed(1)+' mm';
    return record.at(p,time);
  };
  closure.oninput=()=>{
    const selected=trials[closure.value];
    $('squeeze').querySelector('output').textContent=closure.value+'%';
    $('seek').max=selected.duration_s;
    let outcome=selected.held ? 'Held throughout the carry.' : 'The grip slipped.';
    if (selected.stop) outcome=title(selected.stop)+' at '+selected.duration_s.toFixed(2)+' s.';
    hint('Scripted grip test. At 1 s the hand retains '+closure.value+'% of its extra finger closure. '+
         'Jaw load is the smaller of the two contact forces. '+outcome);
    showAt($('seek').value);
  };
  $('squeeze').hidden=false;
  $('push').title='Weaker jaw load, sample slip relative to the tool and base travel';
  $('speed').value='.25';
  closure.value=100;
  closure.oninput();
}

async function carry(id,source) {
  if (!await loadRoom(id)) return;
  notice('Loading grip measurements…');
  const hold=source==='hold';
  const base=media+'contact/';
  const [data,record]=await Promise.all([
    json(base+(hold?'hold.gz':'grip.gz')),
    loadMotion(base+source+'.motion.gz')
  ]);
  if (id!==revision) return;
  const trials=hold ? data : data[source];
  carryCameras(hold?'wafer':source,trials[0].tool);
  $('controls').hidden=$('push').hidden=false;
  $('play').disabled=false;
  $('seek').min=.02;
  $('seek').value=.02;
  if (hold) longHold(trials,record);
  else closeFingers(trials,record);
  $('follow').onchange();
  notice('');
}

function targets() {
  const names=[['','Free camera'],['chassis','Track mobile base']];
  const bodies=sceneDoc.bodies;
  for(const [id,label] of [['left_link7','Left wrist'],['right_link7','Right wrist'],
                            ['sample','Silicon sample'],['chip','Chip'],['wafer','Wafer'],
                            ['resist','Resist dispenser'],['pick','Pickup tool']]) {
    if (bodies.includes(id)) names.push([id,label]);
  }
  if (model.group==='screw') {
    const size=task.task.split('.')[1];
    names.push(['screw/'+size,'Screw'],['driver/'+size,'Driver']);
  }
  options('follow',names,'chassis');
  $('follow').onchange=()=>{
    const key=$('follow').value;
    tracking=null;
    if (key==='chassis') camera('robot',true);
    else if (key && pose) {
      const target=pose.pose[bodies.indexOf(key)].slice(0,3);
      const delta=model.group==='wafer'||model.group==='chip'?[.33,.38,.38]:[.25,-.27,.30];
      camera({target,eye:target.map((v,i)=>v+delta[i]),lens:52},true);
    }
    showAt($('seek').value);
  };
}

async function replay(id) {
  if (!run?.complete) { notice('Robot run in progress.'); return; }
  options('attempt',run.attempts.map(a=>[a.n,'Attempt '+a.n+' · '+title(a.why)]),attempt.n);
  const clips=run.film?.attempt===attempt.n ? run.film.cuts : null;
  const streams=[['motion','3D replay'],['cameras','Robot cameras']];
  if (task.basketAttempt===attempt.n) streams.push(['basket','Chip leaving the basket']);
  if (clips) streams.unshift(['film','Highlights']);
  state.source=options('source',streams,state.source);
  if (state.source==='basket') return contactFilm(id,'basket');
  const prefix=media+'trials/'+state.key;
  if (state.source==='film') {
    video(prefix+'.film.mp4',id,screen=>{
      screen.currentTime=0;
      const {times,fps}=run.film;
      let index=0;
      videoReadings(screen,fps,times.length,frame=>{
        index=frame;
        const cut=clips.findLast(c=>c.at<=frame/fps+.001)||clips[0];
        const time=times[frame];
        hint('Attempt '+attempt.n+' · '+title(cut.name)+' · '+time.toFixed(2)+' s in simulation. Edited from recorded robot motion.');
      });
      inspectRecording(()=>index);
      eventList(clips,event=>{screen.currentTime=event.at+.01;});
    });
    return;
  }
  if (state.source==='cameras') {
    video(prefix+'.mp4',id,screen=>{
      const start=(attempt.first+.02)/3;
      const last=(attempt.first+attempt.samples.length-.15)/3;
      screen.currentTime=start;
      const frameIndex=()=>Math.max(0,Math.min(attempt.samples.length-1,
        Math.floor(3*screen.currentTime)-attempt.first));
      function update() {
        if (screen.currentTime < start-.006) screen.currentTime=start;
        if (screen.currentTime > last+.003) {
          screen.pause();
          screen.currentTime=last;
        }
        const frame=frameIndex();
        hint('Mast above, left and right wrists below. Observation '+(frame+1)+' / '+
          attempt.samples.length+' · '+attempt.samples[frame].toFixed(2)+' s in simulation. Playback shows three observations per second.');
      }
      screen.ontimeupdate=update;
      inspectRecording(frameIndex);
      screen.onplay=()=>{if (screen.currentTime>=last-.02) screen.currentTime=start;};
      eventList(attempt.events,cue=>{ screen.currentTime=(cue.i+.04)/3; });
      update();
    });
    return;
  }
  if (!await loadRoom(id)) return;
  if (motionID!==state.key) {
    notice('Loading the robot recording…');
    const value=await loadMotion(prefix+'.motion.gz');
    if (id!==revision) return;
    motion=value;
    motionID=state.key;
  }
  if (task.task==='fab.coat_bake' && !doses) {
    const log=await json(files+'contact/coat.gz');
    for (const window of log.presses) {
      for (const n of window.attempts) (log[n].presses??=[]).push(window);
    }
    doses=log;
    if (id!==revision) return;
  }
  // Opening a specific video frame in 3D and following a shared link
  // should recover the same time, move and close-up camera.
  const frameCue = /^(film|cameras)-(\d+)$/.exec(state.cue);
  const frame = Number(frameCue?.[2]);
  let recorded;
  if (frameCue?.[1]==='film' && clips && frame<run.film.times.length) {
    notice('Opening the recorded view…');
    recorded=await json(files+'cuts/'+state.key+'.json');
    if (id!==revision) return;
  }
  notice('');
  hint(orbitHint+' Simulated time pauses while the agent works.');
  targets();
  angles(state.angle || 'robot', key=>{
    camera(key,true);
    $('follow').value=key==='robot'?'chassis':'';
    if (pose) follow(pose,$('follow').value);
  });
  $('show').hidden=false;
  $('controls').hidden=false;
  $('speed').value='1';
  $('seek').max=motion.duration(attempt.n);
  $('play').disabled=+$('seek').max===0;
  showAt(0);
  const cues=[...attempt.events];
  if (task.task==='fab.coat_bake') {
    cues.push(...coaterEvents(doses[attempt.n]));
    cues.sort((a,b)=>a.time-b.time);
  }
  function jump(cue) {
    stopPlay();
    showAt(cue.time);
    state.cue=cue.id;
    if (cue.shot) {
      $('speed').value='.02';
      recordedView(cue.shot,cue.name);
      state.angle=null;
    }
    address();
  }
  eventList(cues,jump);
  const requested=state.cue && cues.find(cue=>cue.id===state.cue);
  if (recorded) {
    const shot=recorded.cameras[frame];
    recordedView(shot,shot.title+' · recorded view');
    state.angle=null;
    showAt(recorded.film.times[frame],recorded.source_moves[frame]);
  } else if (frameCue?.[1]==='cameras' && frame<attempt.samples.length) {
    showAt(attempt.samples[frame]);
  } else if (requested) jump(requested);
  else state.cue=null;
}

function togglePlay() {
  if (raf) {stopPlay();return;}
  if (+$('seek').value >= +$('seek').max) showAt(0);
  $('play').textContent='Pause';
  playClock=performance.now();
  function tick(now) {
    const delta=Math.min(.15,(now-playClock)/1000)*Number($('speed').value);
    playClock=now;
    showAt(+$('seek').value+delta);
    if (+$('seek').value>=+$('seek').max) stopPlay();
    else raf=requestAnimationFrame(tick);
  }
  raf=requestAnimationFrame(tick);
}

function events() {
  const photo=$('photo');
  // Use the full render on high-density displays and in full screen.
  // Fall back to the local image if the separate media host is unreachable.
  photo.onerror=()=>{if (photo.srcset) photo.removeAttribute('srcset');};
  new ResizeObserver(([entry])=>{
    const {width,height}=entry.contentRect;
    if (!photo.hidden && width && height) {
      photo.sizes=Math.ceil(Math.min(width,1.5*height))+'px';
    }
  }).observe($('stage'));
  for (const [group,label] of Object.entries(catalog.groups)) {
    const button=el('button',label);
    button.dataset.group=group;
    button.onclick=()=>{
      const first=Object.keys(catalog.tasks).find(k=>catalog.models[catalog.tasks[k].room].group===group);
      selectTrial(first,{mode:state.mode,source:state.mode==='physics'?state.source:null});
    };
    $('rooms').append(button);
  }
  for (const button of $('tabs').children) button.onclick=()=>mode(button.dataset.mode);
  $('task').onchange=()=>selectTrial($('task').value+'-'+task.seed,{mode:state.mode});
  $('seed').onchange=()=>selectTrial(task.task+'-'+$('seed').value,
                                      {mode:state.mode,angle:state.angle});
  $('orbit-toggle').onclick=()=>{state.three=!state.three;render();};
  $('robot').onchange=()=>inspector.showRobot($('robot').checked);
  $('attempt').onchange=()=>{
    attempt=run.attempts.find(a=>a.n===+$('attempt').value);
    state.cue=null;
    render();
  };
  $('source').onchange=()=>{
    Object.assign(state,{source:$('source').value,angle:null,cue:null,three:false});
    render();
  };
  $('seek').oninput=()=>{stopPlay();showAt($('seek').value);};
  $('play').onclick=togglePlay;
  $('full-screen').hidden=!document.fullscreenEnabled;
  $('full-screen').onclick=()=>document.fullscreenElement ? document.exitFullscreen() : $('viewer').requestFullscreen();
  window.addEventListener('keydown',event=>{
    if (event.target.matches('input,select,video,canvas') || $('next').hidden) return;
    if (event.key==='ArrowRight') $('next').click();
    if (event.key==='ArrowLeft') $('prev').click();
  });
  document.addEventListener('visibilitychange',()=>{if (document.hidden) stopPlay();});
  window.addEventListener('popstate',route);
}

function route() {
  const params=Object.fromEntries(new URLSearchParams(location.search));
  return selectTrial(params.trial,params);
}

async function init() {
  [catalog,results]=await Promise.all([json(files+'catalog.json'),json(files+'results.json')]);
  media=catalog.media;
  events();
  checks(catalog);
  scoreTable(catalog,results,key=>selectTrial(key,{mode:'trial'}));
  $('init').hidden=true;
  $('display').hidden=false;
  // The browser can process a fragment while the report is still hidden.
  const fragment=location.hash;
  await route();
  if (fragment && fragment===location.hash) $(fragment.slice(1))?.scrollIntoView();
}

init().catch(error=>{
  $('init').hidden=false;
  $('init').textContent='The catalog could not load. '+error.message+' Reload this page to try again.';
});
