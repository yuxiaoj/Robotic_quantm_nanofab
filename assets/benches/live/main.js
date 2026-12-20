import {createView} from './scene.js';

const $ = id => document.getElementById(id);
const choices = Array.from(document.querySelectorAll('[data-name]'));
const forces = Array.from(document.querySelectorAll('.forces > div'));
const phaseNames = {
  approach:'Approaching', lower:'Lowering the hand', closed:'Closing the fingers',
  held:'Lifting', hold:'Testing the hold', replace:'Setting down',
  release:'Opening the fingers', settled:'Withdrawing the hand', slip:'Pad friction off'
};
const playLabels = {ready:'Run grasp', running:'Pause', paused:'Resume', done:'Run again'};
const mm = value => (value*1000).toFixed(1)+' mm';
const normalCriteria = $('criteria').textContent;
function showCriteria() {
  $('criteria').textContent = $('slip').checked
    ? 'After 1.2 s of grip, the pads can slide. Motor inputs stay fixed for 0.24 s, then the test ends.'
    : normalCriteria;
}
$('slip').onchange = showCriteria;
let view, state;

function show(s) {
  view.update(s);
  const done = s.mode==='done';
  let label = phaseNames[s.phase], result = '';
  if (s.mode==='ready') label = s.adjusted ? 'Ready · Custom placement' : 'Ready';
  if (s.mode==='paused') label = 'Paused · '+label;
  if (done) {
    result = 'bad';
    if (s.held<1.2) label = 'Missed hold';
    else if (s.otherContact) label = 'Extra robot contact';
    else if (s.slip) {
      result = '';
      label = s.drop>.005 ? 'Slipped without friction' : 'Held without friction';
    } else if (!s.replaced) label = 'Missed placement';
    else {
      result = 'good';
      label = 'Lifted and replaced';
    }
  }
  if ($('status').textContent!==label) $('status').textContent = label;
  $('status').className = result;
  $('clock').textContent = s.time.toFixed(2)+' s';
  $('play').textContent = done && s.adjusted ? 'Reset and run' : playLabels[s.mode];
  $('progress').value = s.time/s.duration;
  $('gap-label').textContent = done ? 'Min. hold gap' : 'Deck clearance';
  const gap = done ? s.minGap : s.clearance;
  $('gap').textContent = mm(Math.abs(gap)<.00005 ? 0 : gap);
  $('held').textContent = s.held.toFixed(2)+' s';
  $('slip').disabled = s.mode==='running' || s.mode==='paused';
  $('end-label').textContent = s.slip ? 'Drop in 0.24 s' : 'Return error';
  $('error').textContent = done ? mm(s.slip ? s.drop : s.error) : '–';
  for (const button of choices) button.setAttribute('aria-pressed', button.dataset.name===s.name);
  $('force-label').textContent = done ? 'Mean normal force during hold' : 'Normal force per pad';
  forces.forEach((item,i) => {
    item.querySelector('output').value = s.loads[i].toFixed(1)+' N';
    item.querySelector('meter').value = s.loads[i];
  });
}

async function load() {
  const worker = new Worker(new URL('./physics.js', import.meta.url), {type:'module'});
  const buttons = ['play','reset','choices','focus','bench'];
  function fail(reason) {
    worker.terminate();
    buttons.forEach(id => $(id).disabled=true);
    $('status').textContent = 'Simulation stopped';
    $('notice').hidden=false;
    $('notice').textContent = reason+' · Reload to retry.';
  }
  worker.onerror = event => fail(event.message || 'Unable to start MuJoCo');
  const response = await fetch('./bench.json.gz');
  if (!response.ok) throw Error('Bench assets unavailable');
  const bytes = await response.arrayBuffer();
  // Some hosts decompress .gz responses before fetch exposes their contents.
  let source = new Blob([bytes]).stream();
  if (new Uint8Array(bytes)[0]===31) source = source.pipeThrough(new DecompressionStream('gzip'));
  const {display, ...spec} = await new Response(source).json();
  const query = location.hash.slice(1);
  const name = Object.hasOwn(display, query) ? query : 'lab_pen';
  worker.onmessage = async ({data}) => {
    if (data.type==='error') return fail(data.message);
    if (data.type==='state') {
      state = data;
      if (view) show(state);
      return;
    }
    try {
      view = await createView($('view'), data.bodies, display, active => {
        $('focus').setAttribute('aria-pressed', active==='focus');
        $('bench').setAttribute('aria-pressed', active==='bench');
      }, drag => worker.postMessage({type:'drag', drag}));
      if (state) show(state);
      buttons.forEach(id => $(id).disabled=false);
      $('notice').hidden = true;
    } catch (error) { fail(error.message); }
  };
  function reset(name) {
    $('results').hash = 'grasps/'+name;
    view.endDrag();
    view.select('focus');
    $('slip').checked = false;
    showCriteria();
    worker.postMessage({type:'reset', name});
  }
  for (const button of choices) button.onclick = () => {
    const name = button.dataset.name;
    history.replaceState(null, '', '#'+name);
    reset(name);
  };
  window.addEventListener('hashchange', () => {
    const name = location.hash.slice(1);
    if (view && Object.hasOwn(display, name)) reset(name);
  });
  for (const mode of ['focus','bench']) $(mode).onclick = () => view.select(mode);
  $('reset').onclick = () => reset(state.name);
  $('play').onclick = () => {
    view.endDrag();
    worker.postMessage({type:'play', slip:$('slip').checked});
  };
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) {
      view?.endDrag();
      if (state?.mode==='running') worker.postMessage({type:'pause'});
    }
  });
  $('results').hash = 'grasps/'+name;
  worker.postMessage({type:'load', spec, name});
}

load().catch(error => {
  $('notice').textContent = error.message+' · Reload to retry.';
  $('status').textContent = 'Unable to start';
});
