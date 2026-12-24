const byId = id => document.getElementById(id);
const params = new URLSearchParams(location.search);
const titles = {
  'fpga.button_led':'Verify the user LED',
  'fpga.capture':'Capture a timed pulse',
  'fpga.sequence':'Scan the keypad',
  'fpga.find_open':'Find the open lead'
};
const slider = byId('scrub');
const scope = byId('scope');
const play = byId('play');
const seed = byId('seed');
const execute = byId('run');
let bench, saved, replays, task, run, viewer, worker;
let position = 0, playing = false, lastTick, animation, view = 'board';

function count(episodes) {
  return `${episodes.filter(e => e.is_success).length}/${episodes.length}`;
}

function signalPlot() {
  if (!run) return;
  const w = scope.clientWidth, h = scope.clientHeight;
  const ratio = Math.min(2, devicePixelRatio);
  const duration = Number(slider.max);
  if (scope.width !== Math.round(w * ratio) || scope.height !== Math.round(h * ratio)) {
    scope.width = Math.round(w * ratio);
    scope.height = Math.round(h * ratio);
  }
  const context = scope.getContext('2d');
  context.setTransform(ratio, 0, 0, ratio, 0, 0);
  context.clearRect(0, 0, w, h);
  const x = ms => 49 + ms / duration * (w - 61);
  function line(x1, y1, x2, y2, color) {
    context.strokeStyle = color;
    context.beginPath();
    context.moveTo(x1, y1);
    context.lineTo(x2, y2);
    context.stroke();
  }
  const ticks = [10, 20, 50, 100, 200, 500, 1000];
  const interval = ticks.find(tick => (w - 61) * tick / duration >= 53) || 1000;
  context.font = '12px system-ui';
  context.fillStyle = '#536861';
  context.lineWidth = 1;
  for (let ms = 0; ms <= duration; ms += interval) {
    line(x(ms), 0, x(ms), h-22, '#dce5df');
    if (x(ms) <= w - 25) context.fillText(ms, x(ms) - 4, h - 4);
  }
  context.fillText('ms', 2, h-4);
  const colors = ['#00765e', '#255db4', '#ac5614', '#8051b0'];
  colors.forEach((color, channel) => {
    const y = 26 + 33 * channel;
    context.fillStyle = color;
    context.fillText('CH' + channel, 2, y - 5);
    context.lineWidth = 1;
    line(x(0), y - 19, x(duration), y - 19, '#edf1ee');
    context.strokeStyle = color;
    context.lineWidth = 2;
    context.beginPath();
    context.moveTo(x(0), y);
    let value = 0;
    for (const [time, id, level] of run.edges) {
      if (id !== channel) continue;
      context.lineTo(x(time * 1000), y - 19 * value);
      value = level;
      context.lineTo(x(time * 1000), y - 19 * value);
    }
    context.lineTo(x(duration), y - 19 * value);
    context.stroke();
  });
  context.lineWidth = 1.6;
  line(x(position), 0, x(position), h-22, '#142c2a');
}

function seek(ms) {
  position = Math.min(Math.max(0, ms), Number(slider.max));
  slider.value = position;
  const frames = run.frames;
  let low = 0, high = frames.length;
  while (high - low > 1) {
    const mid = Math.floor((low + high) / 2);
    if (frames[mid][0] <= position) low = mid;
    else high = mid;
  }
  const frame = frames[low];
  let parity = false;
  for (const [time, channel, level] of run.edges) {
    if (time * 1000 > position) break;
    if (channel === 0) parity = Boolean(level);
  }
  const activeKey = task.sequence[frame[9]];
  const mask = parity && activeKey ? 1 << (Number(activeKey.slice(2)) - 1) : 0;
  const green = !bench.truth.ledg_n_and_parity[mask][0];
  viewer?.pose(frame, green, parity);
  byId('clock').textContent = `${position.toFixed(2)} ms`;
  byId('force').textContent = `${frame[8].toFixed(2)} N`;
  byId('travel').textContent = `${Math.max(...frame.slice(4,8)).toFixed(3)} mm`;
  byId('progress').textContent = `${frame[9]}/${task.sequence.length} released`;
  for (const [id, on] of [['green', green], ['red', parity]]) {
    const node = byId(id);
    node.classList.toggle('on', on);
    node.setAttribute('aria-label', `${node.textContent} ${on ? 'on' : 'off'}`);
  }
  signalPlot();
}

function pause() {
  playing = false;
  cancelAnimationFrame(animation);
  play.textContent = position >= Number(slider.max) ? 'Replay' : 'Play';
}

function tick(time) {
  const elapsed = Math.max(0, time - lastTick);
  lastTick = time;
  seek(position + elapsed * Number(byId('speed').value));
  if (position >= Number(slider.max)) pause();
  else animation = requestAnimationFrame(tick);
}

function start() {
  if (playing) return;
  if (position >= Number(slider.max)) seek(0);
  playing = true;
  play.textContent = 'Pause';
  lastTick = performance.now();
  animation = requestAnimationFrame(tick);
}

function focus(preset) {
  view = preset;
  for (const button of document.querySelectorAll('[data-view]')) {
    button.setAttribute('aria-pressed', button.dataset.view === view);
  }
  viewer?.focus(view, Number(task.sequence[0].slice(2)) - 1);
}

function display(result, liveSeed = null) {
  run = result;
  slider.max = (run.time_s * 1000).toFixed(4);
  seek(0);
  pause();
  play.disabled = false;
  const live = liveSeed !== null;
  const label = live ? `Browser run · Seed ${liveSeed}` : 'Reference demo · Seed 0';
  const grade = run.is_success ? 'Passed' : `Failed · ${run.failure.replaceAll('_',' ')}`;
  byId('status').textContent = `${label} · ${grade}`;
  byId('status').classList.toggle('fail', !run.is_success);
  const widths = run.pulse_ms.map(n => +n.toFixed(3)).join(' / ');
  const diagnosis = run.reported ? ` · CH${run.reported} open` : '';
  byId('summary').textContent = `${widths ? widths + ' ms · ' : ''}${run.peak_force_N.toFixed(3)} N peak${diagnosis}`;
  byId('source').textContent = `${live ? 'Browser simulation' : 'Recorded capture'} · CH0 parity · CH1–3 keypad`;
  byId('capture').hidden = live;
  byId('capture').href = `./fpga/captures/${task.id}.vcd`;
}

function recordedResults() {
  const episodes = saved.policies[task.id].episodes;
  const demo = saved.traces[task.id];
  byId('caption').textContent = `${titles[task.id]} · ${count(episodes)} passed`;
  byId('results-note').textContent = `${task.id} · Seed 0 reached ${(demo.peak_travel_m * 1000).toFixed(3)} mm of travel and ${demo.peak_force_N.toFixed(3)} N peak force in ${(demo.time_s * 1000).toFixed(2)} ms.`;
  const rows = byId('episodes');
  rows.replaceChildren();
  for (const episode of episodes) {
    const row = rows.insertRow();
    row.insertCell().textContent = episode.seed;
    const grade = row.insertCell();
    grade.textContent = episode.is_success ? 'Passed' : episode.failure || 'Failed';
    grade.className = episode.is_success ? 'pass' : 'fail';
    row.insertCell().textContent = episode.length;
    row.insertCell().textContent = (episode.time_s * 1000).toFixed(2) + ' ms';
    row.insertCell().textContent = episode.return.toFixed(2);
    const button = document.createElement('button');
    button.textContent = 'Run seed ' + episode.seed;
    button.onclick = () => {
      seed.value = episode.seed;
      byId('bench').scrollIntoView();
      runPolicy();
    };
    row.insertCell().append(button);
  }
}

function selectTask(selected) {
  worker?.terminate();
  worker = null;
  task = selected;
  execute.disabled = false;
  seed.disabled = false;
  seed.replaceChildren();
  for (const id of Object.keys(task.starts)) seed.add(new Option(id, id));
  for (const button of byId('choices').children) button.setAttribute('aria-pressed', button.value === task.id);
  byId('order').textContent = task.sequence.join(' → ');
  byId('instruction').textContent = task.title + '.';
  byId('limits').textContent = `${task.high_ms.join('–')} ms per pulse · ${task.seconds} s limit`;
  byId('speed').value = task.sequence.length > 1 ? '.1' : '.05';
  focus(view);
  display({...replays[task.id], edges:saved.traces[task.id].edges});
  recordedResults();
}

function runPolicy() {
  if (execute.disabled) return;
  pause();
  const chosenSeed = Number(seed.value);
  execute.disabled = seed.disabled = true;
  const status = byId('status');
  status.classList.remove('fail');
  status.textContent = `Simulating seed ${chosenSeed} in MuJoCo…`;
  function finish(error) {
    execute.disabled = seed.disabled = false;
    if (!error) return;
    worker?.terminate();
    worker = null;
    status.classList.add('fail');
    status.textContent = 'Run failed. ' + error;
  }
  try {
    worker ??= new Worker(new URL('worker.js', import.meta.url), {type:'module'});
    worker.onmessage = ({data}) => {
      finish(data.error);
      if (!data.run) return;
      display(data.run, chosenSeed);
      start();
    };
    worker.onerror = event => finish(event.message || 'Unable to start MuJoCo.');
    worker.postMessage({bench, task:task.id, seed:chosenSeed});
  } catch (error) { finish(error.message); }
}

async function init() {
  [bench, saved, replays] = await Promise.all(['bench','validation','replays'].map(async file => {
    const response = await fetch(`./fpga/${file}.json`);
    if (!response.ok) throw Error(`${file} · HTTP ${response.status}`);
    return response.json();
  }));
  byId('total').textContent = count(Object.values(saved.policies).flatMap(p => p.episodes)) + ' reference passes';
  for (const item of bench.tasks) {
    const button = document.createElement('button');
    button.value = item.id;
    button.textContent = titles[item.id];
    const score = document.createElement('small');
    score.textContent = count(saved.policies[item.id].episodes);
    button.append(score);
    button.onclick = () => {
      history.replaceState(null, '', '?task=' + item.id);
      selectTask(item);
    };
    byId('choices').append(button);
  }
  const checks = Object.entries(saved.challenges);
  byId('fault-title').textContent = `Inspect ${checks.length} grader checks`;
  for (const [name, result] of checks) {
    const row = document.createElement('div');
    const verdict = document.createElement('strong');
    verdict.textContent = result.replaceAll('_', ' ');
    row.append(name.includes('/') ? name.replaceAll(',', ', ') : name.replaceAll('_', ' '), verdict);
    byId('faults').append(row);
  }
  selectTask(bench.tasks.find(t => t.id === params.get('task')) || bench.tasks[0]);
  play.onclick = () => playing ? pause() : start();
  execute.onclick = runPolicy;
  slider.oninput = () => { pause(); seek(+slider.value); };
  scope.onclick = event => {
    pause();
    seek((event.offsetX - 49) / (scope.clientWidth - 61) * Number(slider.max));
  };
  new ResizeObserver(signalPlot).observe(scope);
  for (const button of document.querySelectorAll('[data-view]')) button.onclick = () => focus(button.dataset.view);
  if (location.hash === '#results' || location.hash === '#models') byId(location.hash.slice(1)).scrollIntoView();
  const initial = run;
  try {
    const {mount} = await import('./viewer.js');
    viewer = await mount(byId('stage'), bench);
    focus(view);
    seek(position);
    byId('poster').hidden = true;
    byId('hint').textContent = 'Drag to orbit · Scroll to zoom';
  } catch (error) {
    console.error(error);
    document.querySelector('.views').hidden = true;
    byId('hint').textContent = 'Studio still · 3D unavailable';
  }
  if (params.get('play') === '1' && run === initial && !position) start();
}

init().catch(error => {
  byId('error').hidden = false;
  byId('error').textContent = 'Unable to load the bench. ' + error.message;
  console.error(error);
});
