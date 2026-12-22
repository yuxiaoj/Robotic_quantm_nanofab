import {asset, json, readScene} from '../furnished/loader.js';
import {loadMotion} from '../furnished/motion.js';
import {el, title, wall} from '../furnished/report.js';
import {readings, controls, checks} from './readings.js';
import {forcePanel, graspPoint} from '../repeats/readings.js';

const $ = id => document.getElementById(id);
const root = './probe/';
const movie = $('movie');
const modes = {
  photos:{album:'Rendered views',orbit:'Orbit in 3D'},
  demo:{film:'Demonstration film',album:'Key moments',orbit:'Inspect a moment in 3D'},
  control:{live:'Operate'},
  trial:{robot:'3D replay',cameras:'Robot cameras'}
};
const names = {box:'Box opened', load:'Chip centred', vacuum:'Vacuum sealed',
  lock:'XY locked', connection:'Leads latched', contact:'Pads contacted',microscope:'In focus'};
const params = new URLSearchParams(location.search);
const task = 'probe.measure-0';
const view = {mode:'photos',source:'album',angle:null,preset:'boxed',attempt:null,time:0};
let rev = 0, catalog, media, trial, clip, timeline, captures, inspector, scene, sceneReady;
let motion, marks, images, frameRequest, worker, controlsReady, playing, sampled;
let highlights, trialID, continuous, movieURL;
const forces = forcePanel($('tool-loads'), event =>
  open('trial',{source:'robot',attempt:view.attempt,angle:'tweezers'},event.time_s));

function select(id, options, active) {
  const input = $(id);
  input.replaceChildren(...Object.entries(options).map(([k,v]) => new Option(v,k)));
  if (active in options) input.value = active;
  return input.value;
}

function saveView() {
  const q = new URLSearchParams({view:view.mode,source:view.source});
  if (continuous) q.set('study','continuous');
  if (view.angle != null) q.set('at',view.angle);
  if (images.cut) q.set('frame',images.cut.frame);
  if (view.mode === 'control') q.set('state',view.preset);
  if (view.mode === 'trial') q.set('attempt',view.attempt);
  if (view.source==='robot' && !$('robot').checked) q.set('robot','0');
  if (!$('controls').hidden) q.set('t',movie.hidden ? view.time.toFixed(3) : String(view.time));
  history.replaceState(null,'','?'+q+location.hash);
}

function hint(text) {
  $('hint').textContent = text;
  $('hint').hidden = !text;
}

function waiting(text) {
  $('load').textContent = text;
  $('load').hidden = !text;
}

function error(reason) {
  waiting('');
  const div = el('div');
  div.setAttribute('role','alert');
  const retry = el('button','Reload');
  retry.onclick = () => location.reload();
  div.append(el('p',reason.message || String(reason)),retry);
  $('load').replaceChildren(div);
  $('load').hidden = false;
}

function stop() {
  playing = false;
  movie.pause();
  cancelAnimationFrame(frameRequest);
  $('play').textContent = 'Play';
}

async function prepareScene() {
  const [api, doc, response] = await Promise.all([
    import('../furnished/inspector.js'),
    readScene('probe-0',catalog.scene,media,root),
    asset('./furnished/light/response.gz').then(r => r.arrayBuffer())
  ]);
  scene = doc;
  inspector = await api.createInspector($('orbit'),response);
  await inspector.load(doc,()=>true);
}

function thumbStrip() {
  for (const [key,shot] of Object.entries(images)) {
    const button = el('button');
    button.title = shot.title;
    button.dataset.key = key;
    const img = el('img');
    img.src = root+'thumb/'+shot.image+'.webp';
    img.loading = 'lazy';
    img.alt = shot.title;
    button.append(img);
    button.onclick = ()=>choose(key);
    $('strip').append(button);
  }
}

function markView(key) {
  view.angle = $('angle').value = key;
  const strip = $('strip');
  for (const button of strip.children) {
    if (button.dataset.key === key) {
      button.setAttribute('aria-current','true');
      strip.scrollLeft += button.getBoundingClientRect().left - strip.getBoundingClientRect().left
                          - (strip.clientWidth-button.clientWidth)/2;
    } else button.removeAttribute('aria-current');
  }
}

function padCentre(frame) {
  const [x,y,z] = frame.pose[scene.bodies.indexOf('probe/chip')];
  // The deposited strip sits on the top face of a 525 µm die.
  return [x, y, z+.0002625];
}

function choose(key, fromClock=false) {
  if (!images?.[key]) return;
  const {mode, source} = view;
  markView(key);
  const shot = images[key];
  if (source === 'album') {
    $('photo').src = root+'img/'+shot.image+'.webp';
    $('photo').alt = shot.title;
    $('original').href = media+'photos/'+shot.image+'.webp';
  } else if (source === 'orbit' || source === 'live' || source === 'robot') {
    if (key==='cut') inspector.view(highlights.cameras[shot.frame]);
    else if (key==='pads') {
      const target = padCentre(motion.at(view.attempt,view.time));
      inspector.view({target,eye:[target[0],target[1]-.002,target[2]+.014],lens:169});
    } else if (key==='tweezers') {
      const frame = motion.at(view.attempt,view.time);
      const target = graspPoint(frame.pose[scene.bodies.indexOf('probe/pick')]);
      inspector.view({target, eye:[target[0]+.19,target[1]+.19,target[2]+.19], lens:52});
    } else inspector.view(mode === 'demo' ? marks[key].view : key);
    if (mode === 'demo') inspector.pose(marks[key]);
    if (mode==='control' || mode==='trial') inspector.showRobot(mode==='trial' && $('robot').checked);
  } else if (source === 'film' && !fromClock) seek(shot.cue);
  if (mode === 'demo' && source !== 'film') readings(shot.probe);
  saveView();
}

function stepAngle(amount) {
  const keys = Object.keys(images);
  choose(keys[(keys.indexOf(view.angle)+amount+keys.length)%keys.length]);
}

function cleanup() {
  stop();
  worker?.terminate();
  worker = null;
  controlsReady = false;
  forces.load(null);
  inspector?.grips(null);
  inspector?.measure.toggle(false);
  $('measure').setAttribute('aria-pressed','false');
  $('strip').replaceChildren();
  for (const key of ['photo','movie','orbit','prev','next','original','experiment','operator','inspect',
                     'session','instruments','measure','controls','assignment','visibility']) $(key).hidden = true;
  $('angle').hidden = false;
  movie.onloadedmetadata = movie.onerror = movie.onseeked = null;
  movie.removeAttribute('src');
  movie.load();
  hint('');
  waiting('Loading…');
}

async function open(mode, preferred={}, requestedTime) {
  const token = ++rev;
  cleanup();
  view.mode = $('station').dataset.mode = mode;
  const source = view.source = select('source',modes[mode],preferred.source);
  for (const button of $('tabs').children) {
    if (button.dataset.mode === mode) button.setAttribute('aria-current','page');
    else button.removeAttribute('aria-current');
  }
  const album = source === 'album';
  const orbit = ['robot','live','orbit'].includes(source);
  $('source').hidden = mode === 'control';
  images = mode === 'demo' ? catalog.marks : catalog.shots;
  if (source==='robot') {
    images = {...images,pads:{title:'Pads A and B · close-up'},tweezers:{title:'Track the tweezers'}};
  }
  const defaultAngle = mode === 'trial' ? 'room' : mode === 'control' ? 'probes' : null;
  const pickup = source==='robot' && preferred.angle==='pickup';
  const requestedAngle = pickup ? 'tweezers' : preferred.angle;
  $('angle').disabled = true;
  $('angle').hidden = source === 'cameras' || source === 'highlights';
  try {
    if (mode === 'trial') {
      if (!trial) throw Error('Robot trial is still running.');
      const frame = preferred.frame;
      const fromFilm = source==='robot' && trial.film && Number.isInteger(frame) && frame>=0;
      if (source==='highlights' || fromFilm) {
        const index = highlights || await json(clip+'.film.json');
        if (token!==rev) return;
        highlights = index;
      }
      if (source==='highlights') {
        hint('Highlights from attempt '+highlights.attempt+'. Select a moment below or inspect the current frame in 3D.');
      }
      const best = pickup && !trial.grips.includes(trial.top) ? trial.grips[0] : trial.top;
      showAttempt(source==='highlights' ? highlights.attempt : preferred.attempt || best);
      if (fromFilm && view.attempt===highlights.attempt && frame<highlights.frames) {
        images.cut = {title:'Film camera · '+highlights.cameras[frame].title,frame};
        requestedTime ??= highlights.film.times[frame];
      }
      if (trial.loads.includes(view.attempt)) {
        const file = 'loads/'+trialID+'-'+view.attempt+'.json.gz';
        await forces.load(media+file);
        if (token!==rev) return;
        if (pickup) requestedTime = forces.firstGrab()?.time_s;
        if (requestedAngle==='tweezers') $('tool-loads').open = true;
      }
    }
    const titleMap = Object.fromEntries(Object.entries(images).map(([k,row])=>[k,row.title]));
    const angle = select('angle',titleMap,Object.hasOwn(images,requestedAngle) ? requestedAngle : defaultAngle);
    if (mode === 'photos') $('assignment').hidden = false;
    else $('instruments').hidden = false;
    if (orbit) {
      $('orbit').hidden = false;
      waiting('Loading 3D bench and equipment…');
      sceneReady ??= prepareScene();
      await sceneReady;
      if (token!==rev) return;
      inspector.pose(scene.start);
      if (mode==='demo') marks ??= await json(root+'marks.gz');
      if (source==='robot' && !motion) {
        const poses = await loadMotion(clip+'.gz');
        if (token!==rev) return;
        motion = poses;
      }
      if (token!==rev) return;
      hint('Drag to orbit. Scroll or pinch to zoom. Double-click to centre a part.');
      $('measure').hidden = mode==='control';
      $('visibility').hidden = source!=='robot';
    }
    if (album || source==='orbit') {
      if (album) {
        $('photo').hidden = $('original').hidden = false;
        $('prev').hidden = $('next').hidden = false;
      }
      thumbStrip();
    }
    if (mode==='demo') {
      hint('Item-only fixture. The chip travels between the tweezer jaws. The meter and optical field follow the recorded physics state.');
    }
    if (source==='cameras') {
      const exposures = captures || await json(clip+'-scope.gz');
      if (token!==rev) return;
      captures = exposures;
      hint('Mast above, wrists below. Three camera exposures per playback second. The microscope shows the field at each exposure.');
    }
    if (source==='film') {
      timeline ??= await json(root+'timeline.gz');
      if (token!==rev) return;
    }
    $('angle').disabled = false;
    view.time = requestedTime || 0;
    choose(angle,true);
    if (source==='live') {
      operate(token,preferred.preset);
    } else if (source==='highlights') {
      await video(token,clip+'.film.mp4',requestedTime || 0);
    } else if (source==='film' || source==='cameras') {
      const time = requestedTime ?? (source==='film' ? images[angle].start : 0);
      await video(token,source==='film' ? media+'demo.mp4' : clip+'.mp4',time);
    } else {
      if (source==='robot') playback(motion.duration(view.attempt), requestedTime || 0);
      waiting('');
    }
  } catch (reason) {
    if (token===rev) error(reason);
  }
}

function operate(token,preset) {
  $('experiment').hidden = false;
  if (['boxed','ready','landed'].includes(preset)) $('preset').value = preset;
  view.preset = $('preset').value;
  $('group').value = view.preset==='boxed' ? 'chuck' : 'probe/1';
  waiting('Loading live MuJoCo contacts…');
  worker = new Worker('./furnished/physics.js',{type:'module'});
  const send = request => worker.postMessage(request);
  const command = (name,value)=>send({op:'command',name,value});
  let grip;
  worker.onerror = e => {if (rev===token) error(e)};
  worker.onmessage = ({data}) => {
    if (rev!==token) return;
    if (data.op==='ready') {
      grip = {movable:new Set(data.movable),send};
      inspector.grips(grip);
      hint('Use the dials below or drag a loose item. Shift-drag to orbit. Double-click to centre a part. Reset restores the selected starting state.');
      $('group').onchange = ()=>controls(command);
    } else if (data.op==='pose') {
      inspector.physics(data.poses,data.probe.digits);
      readings(data.probe);
      if (!controlsReady) {
        controlsReady = true;
        controls(command);
        $('operator').hidden = false;
        waiting('');
        saveView();
      }
    } else if (data.op==='error') {
      inspector.grips(null);
      error(data);
    }
  };
  function reset() {
    view.preset = $('preset').value;
    controlsReady = false;
    $('group').value = view.preset==='boxed' ? 'chuck' : 'probe/1';
    inspector.grips(grip);
    send({op:'reset',preset:view.preset});
    saveView();
  }
  $('reset').onclick = $('preset').onchange = reset;
  send({op:'load',url:new URL(root+'model.gz',location.href).href,preset:view.preset});
}

function current() {return trial.attempts[view.attempt-1]}

function showFaults() {
  const faults = trial.faults || [];
  $('faults').hidden = !faults.length;
  if (!faults.length) return;
  $('fault-count').textContent = 'Inspect faults in 3D · '+faults.length;
  const n = trial.windows_after_first_fault;
  const time = trial.attempts[0].grade.time_s - faults[0].time_s;
  $('continued').textContent = n==null ? '' :
    'After the first fault · '+n+' more motion window'+(n===1?'':'s')+
    ' · '+time.toFixed(3)+' s of simulated time';
  $('fault-list').replaceChildren();
  for (const fault of faults) {
    const item = el('li');
    const jump = el('a',title(fault.name)+' · '+fault.time_s+' s');
    const settings = {source:'robot',attempt:1,angle:'probe_bench'};
    jump.href = '?study=continuous&view=trial&source=robot&attempt=1&at=probe_bench&t='+fault.time_s+'#station';
    jump.onclick = event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      open('trial',settings,fault.time_s);
      $('viewer').scrollIntoView();
    };
    item.append(jump);
    const details = [fault.side,fault.link?.replaceAll('_',' '),
                     fault.load_N==null?'':fault.load_N+' N',
                     fault.recoverable===false?'Irreversible':''].filter(Boolean);
    if (details.length) item.append(el('div',details.join(' · ')));
    $('fault-list').append(item);
  }
}

function showAttempt(n) {
  const why = row => row.grade.success ? 'Passed' : title(row.why);
  const options = Object.fromEntries(trial.attempts.map(row=>[row.n,'Attempt '+row.n+' · '+why(row)]));
  view.attempt = +select('attempt',options,n || trial.top);
  $('session').hidden = false;
  const row = current();
  $('attempt').hidden = continuous;
  const result = continuous ? title(row.grade.failure) : wall(row.elapsed_s)+' elapsed';
  $('attempt-result').textContent = [result,row.grade.time_s+' s simulated'].filter(Boolean).join(' · ');
  $('moments').replaceChildren();
  $('moments').inert = true;
  if (view.source==='highlights') {
    for (const cut of highlights.film.cuts) {
      const button = el('button',cut.name);
      button.onclick = () => seek(cut.at);
      $('moments').append(button);
    }
    return;
  }
  for (const event of row.events) {
    const label = names[event.name] || title(event.name);
    const button = el('button',label+' · '+event.time+' s');
    button.title = 'Show the first recorded state at or after '+event.time+' s';
    button.onclick = () => seek(view.source==='cameras' ? (event.i-row.first)/3 :
                                motion.sampleAtOrAfter(view.attempt,event.time));
    $('moments').append(button);
  }
  const end = el('button',(row.grade.success?'Valid reading':'End')+' · '+row.grade.time_s+' s');
  end.onclick = () => {
    seek(span);
    if (row.grade.success && view.source==='robot' && view.angle==='room') choose('pads');
  };
  $('moments').append(end);
}

let span, offset;
function playback(duration,time) {
  span = duration;
  offset = view.source==='cameras' ? current().first/3 : 0;
  $('controls').hidden = false;
  $('moments').inert = false;
  $('seek').step = 'any';
  $('seek').max = span;
  sampled = null;
  seek(time);
}

async function video(token,src,time) {
  // Keep the current clip seekable across attempts on hosts that ignore Range.
  if (movie.dataset.url!==src) {
    const data = await asset(src).then(response=>response.blob());
    if (token!==rev) return;
    if (movieURL) URL.revokeObjectURL(movieURL);
    movie.dataset.url = src;
    movieURL = URL.createObjectURL(data);
  }
  movie.hidden = false;
  movie.onerror = () => {if (token===rev) error('Could not load video. Select another display to inspect the same run.')};
  movie.onloadedmetadata = () => {
    if (token!==rev) return;
    waiting('');
    playback(view.source==='cameras' ? (current().samples.length-1)/3 : movie.duration,time);
    $('inspect').hidden = view.source!=='highlights';
  };
  movie.src = movieURL;
}

function draw(time) {
  view.time = Math.max(0,Math.min(span,time));
  $('seek').value = view.time;
  const {source} = view;
  let simTime = view.time;
  if (source==='film') {
    const tick = Math.min(timeline.length-1,Math.floor(view.time*catalog.fps+1e-6));
    const [mark,sim,probe] = timeline[tick];
    simTime = sim;
    if (view.angle!==String(mark)) markView(String(mark));
    if (sampled!==tick) readings(probe);
    sampled = tick;
  } else if (source==='highlights') {
    const index = Math.min(highlights.frames-1, Math.floor(view.time*highlights.fps+1e-6));
    simTime = highlights.film.times[index];
    if (sampled!==index) readings(highlights.probe[index]);
    sampled = index;
  } else if (source==='cameras') {
    const nth = Math.floor(view.time*3+1e-5);
    simTime = current().samples[nth];
    if (sampled!==nth) readings(captures[current().first+nth]);
    sampled = nth;
  } else {
    // Several observations may share a time. Match the film's exact move at its cue.
    const index = images.cut?.frame;
    const move = index!=null && view.time===highlights.film.times[index] ? highlights.source_moves[index] : null;
    const frame = motion.at(view.attempt,view.time,move);
    inspector.pose(frame);
    if (view.angle==='pads') inspector.focus(padCentre(frame));
    if (view.angle==='tweezers') inspector.focus(graspPoint(frame.pose[scene.bodies.indexOf('probe/pick')]));
    readings(frame.probe);
  }
  if (view.mode==='trial') forces.show(simTime);
  $('time').textContent = simTime.toFixed(3).replace(/0$/,'')+' s';
  $('time').title = 'Simulation time';
}

function seek(time) {
  draw(time);
  if (!movie.hidden) movie.currentTime = Math.min(movie.duration,offset+view.time+.00001);
  saveView();
}

function play() {
  if (playing) {stop();saveView();return}
  if (view.time>=span) seek(0);
  playing = true;
  $('play').textContent = 'Pause';
  if (!movie.hidden) {
    movie.playbackRate = +$('rate').value;
    const id = rev;
    movie.play().catch(reason=>{if (id===rev && playing) {stop();error(reason)}});
  }
  let prev = performance.now();
  function step(t) {
    const next = movie.hidden ? view.time + (t-prev)/1000 * +$('rate').value : movie.currentTime-offset;
    prev = t;
    draw(next);
    if (next>=span || (!movie.hidden && movie.ended)) {stop();seek(span);return}
    frameRequest = requestAnimationFrame(step);
  }
  frameRequest = requestAnimationFrame(step);
}

function status(row) {
  if (row.clean) return 'Clean pass';
  if (row.recovered) return 'Recovered';
  if (row.success) return 'Passed';
  return row.reason==='wall_limit' ? 'Timed out' : 'Failed';
}

function chooseStudy(study,files) {
  continuous = study==='continuous';
  trial = catalog[study];
  trialID = task+(continuous?'-continuous':'-1');
  clip = media+'trials/'+trialID;
  motion = highlights = captures = null;
  delete modes.trial.highlights;
  const release = continuous ? new URL('../continuous-lab-v1/',files.release).href : files.release;
  $('study-rules').textContent = continuous ?
    'EOS-alpha had four hours in one continuous scene, with no resets or prior feedback. Reaching the goal with zero recorded faults earns a clean pass. Reaching it after a fault counts as a recovery.' :
    'EOS-alpha had four hours to complete the task. The robot could reset the scene and try again within that time.';
  $('prompt').href = continuous ? media+'assignments/'+task+'.txt' : root+'prompt.txt';
  $('interface').href = continuous ? media+'assignments/'+task+'.json' : root+'tool.json';
  $('results').href = continuous ? './repeats.html?study=continuous#results' : '../?tab=evaluations&q=probe.measure';
  $('simulator').href = release+(continuous?'continuous-lab.zip':'measurement-lab.zip');
  $('study').value = study;
  for (const option of $('study').options) {
    const row = catalog[option.value];
    const link = $(option.value===study?'result':'other-result');
    option.disabled = !row;
    link.hidden = false;
    if (!row) {
      const label = option.value==='continuous' ? 'Continuous' : 'Resets allowed';
      option.text = label+' · Pending';
      link.removeAttribute('href');
      link.textContent = label+' · Replay pending';
      continue;
    }
    link.href = '?view=trial'+(option.value==='continuous'?'&study=continuous':'')+'#station';
    link.textContent = option.text+' · '+status(row)+' →';
  }
  document.querySelector('[data-mode="trial"]').disabled = !trial;
  $('recording').hidden = !trial;
  if (!trial) return;
  if (trial.film) modes.trial.highlights = 'Highlights · Attempt '+trial.top;
  $('outcome').textContent = 'EOS-alpha · '+status(trial);
  const count = continuous ? trial.faults.length : trial.attempts.length;
  const label = continuous ? ' recorded fault' : ' attempt';
  $('summary').textContent = count+label+(count===1?'':'s')+' · '+trial.calls+' requests · '+wall(trial.elapsed_s)+' total';
  const restored = trial.reconnected;
  $('reconnect').hidden = !restored;
  if (restored) {
    $('reconnect').textContent = 'The model client reconnected at '+restored.scene_s.toFixed(2)+
      ' s of simulation time. Pose and velocity hashes and grades matched at all '+restored.frames+
      ' observations. EOS-alpha received its recent requests and the current view. The original clock kept running.';
  }
  $('recording').textContent = 'Trial archive ('+Math.round(trial.bytes/1e6)+' MB)';
  $('recording').href = release+trialID+'.zip';
  showFaults();
}

async function main() {
  const [info,files,measured] = await Promise.all([
    json(root+'catalog.json'),json('./repeats/catalog.json'),json(root+'checks.json')
  ]);
  catalog = info;
  if (!catalog.film) delete modes.demo.film;
  media = files.media;
  checks(measured,catalog.grade);
  $('objective').textContent = $('goal').textContent = catalog.goal;
  for (const link of document.querySelectorAll('[data-release]')) link.href = files.release+link.dataset.release;
  chooseStudy(params.get('study')==='continuous'?'continuous':'trial',files);
  $('robot').checked = params.get('robot')!=='0';
  $('robot').onchange = () => {
    inspector.showRobot($('robot').checked);
    saveView();
  };
  $('study').onchange = () => {
    chooseStudy($('study').value,files);
    open('trial',{source:view.source});
  };
  for (const button of $('tabs').children) button.onclick = ()=>open(button.dataset.mode);
  $('angle').onchange = ()=>choose($('angle').value);
  $('prev').onclick = ()=>stepAngle(-1);
  $('next').onclick = ()=>stepAngle(1);
  $('measure').onclick = () => {
    const active = !inspector.measure.active;
    inspector.measure.toggle(active);
    $('measure').setAttribute('aria-pressed',active);
    hint(active ? 'Select two surface points to measure their separation.' : 'Drag to orbit. Scroll to zoom.');
  };
  $('inspect').onclick = () =>
    open('trial',{source:'robot',attempt:highlights.attempt,angle:'cut',frame:sampled});
  $('attempt').onchange = () => open('trial',{...view,attempt:$('attempt').value,
    source:view.source==='highlights' ? 'robot' : view.source});
  $('source').onchange = () => open(view.mode,{...view,source:$('source').value});
  $('seek').oninput = () => seek(+$('seek').value);
  $('play').onclick = play;
  $('rate').onchange = ()=> {if (!movie.hidden) movie.playbackRate = +$('rate').value};
  $('full-screen').onclick = ()=>document.fullscreenElement ? document.exitFullscreen() : $('viewer').requestFullscreen();
  window.addEventListener('keydown',e=>{
    if (['INPUT','BUTTON','SELECT'].includes(document.activeElement?.tagName)) return;
    if (e.key===' ' && !$('controls').hidden) {e.preventDefault();play()}
    if (view.source==='album' && e.key==='ArrowRight') stepAngle(1);
    if (view.source==='album' && e.key==='ArrowLeft') stepAngle(-1);
  });
  const selected = params.get('view');
  const valid = Object.hasOwn(modes,selected) && (selected!=='trial' || trial);
  const frame = params.get('frame') ? Number(params.get('frame')) : undefined;
  const time = params.has('t') ? Number(params.get('t')) : undefined;
  await open(valid ? selected : 'photos',{source:params.get('source'),angle:params.get('at'),
    preset:params.get('state'),attempt:Number(params.get('attempt')),frame},Number.isFinite(time) ? time : undefined);
  if (selected==='trial' && !trial) history.replaceState(null,'','?'+params+location.hash);
}

main().catch(error);
