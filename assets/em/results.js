import {el, link, wall} from '../furnished/report.js';

export const description = {
  tem:['Insert a single-tilt holder',
       'Transfer the uncabled holder from the loading bench through the TEAM 0.5 airlock. Finish with the holder seated and the enclosure closed.'],
  sem:['Mount the SEM sample holder',
       'Install the sleeve and threaded holder on the Helios 5 UX stage. Check the sample height with the MAX gauge, return the gauge and close the chamber.']
};

const stations = {
  tem:'TEM · Single-tilt holder', tem_dt:'TEM · Double-tilt holder',
  tem_bench:'TEM · Loading bench', sem:'SEM · Four-arm holder', sem_disk:'SEM · Multi-stub disk'
};
const actions = {
  open:'Open door', insert:'Insert', remove:'Remove', clamp:'Clamp stub', mount:'Mount', load:'Load and mount',
  st_load:'Load single-tilt', st_unload:'Unload single-tilt',
  dt_load:'Load double-tilt', dt_unload:'Unload double-tilt'
};

export const difference = {
  'tem.insert':'The instrument starts with the holder aligned. The robot must also select it, carry it from the bench and align the guide pin.',
  'sem.mount':'The instrument trial checks that the holder is mounted and the stub seated. The robot must also check the height, remove the gauge and close the chamber.'
};

export function jointTitle(id) {
  const [station,action] = id.split('.');
  return stations[station]+' · '+actions[action];
}

export function instrumentPath(task,model) {
  return './em-replay.html?'+new URLSearchParams({task,model});
}

export function imagesPath(task) {
  return './em-replay.html?'+new URLSearchParams({task,mode:'images'});
}

// Use the reference image that shows the action, rather than a closed enclosure.
const covers = {
  'tem.open':1, 'tem.insert':5, 'tem.remove':2, 'tem_dt.open':1, 'tem_dt.insert':6, 'tem_dt.remove':3,
  'tem_bench.st_load':5, 'tem_bench.st_unload':7, 'tem_bench.dt_load':1, 'tem_bench.dt_unload':1,
  'sem.open':1, 'sem.clamp':4, 'sem.mount':8, 'sem.load':13,
  'sem_disk.open':1, 'sem_disk.clamp':4, 'sem_disk.mount':7, 'sem_disk.load':13
};

export function thumbnail(task,frame=covers[task]) {
  return './em/thumbs/'+task+'/'+frame+'.webp';
}

const models = {
  'openai/gpt-6.3-astra-xhigh': 'GPT-6.3 Astra',
  'openai/gpt-6.2-sol-xhigh': 'GPT-6.2 Sol',
  'gpt-6-astra-xhigh@microsoft': 'GPT-6 Astra',
  'gpt-6.1-sol-xhigh@microsoft': 'GPT-6.1 Sol',
  'claude-fable-5-2-high': 'Fable 5.2',
  'gemini-4-argon-high': 'Gemini 4 Argon',
  'google/grok-4.7 (effort high)': 'Grok 4.7',
  'google/claude-haiku-5-5-high': 'Haiku 5.5'
};

export const modelName = t => models[t.model] || t.model;
export const trialID = t => t.folder.slice(t.folder.indexOf('_') + 1);
export const best = t => t.attempts.reduce((a,b) => b.done.length > a.done.length ? b : a);

export function replayPath(t) {
  const query = new URLSearchParams({room:t.room, mode:'trial', trial:trialID(t)});
  const attempt = best(t);
  const start = t.film.marks.find(c=>c.attempt===attempt.n);
  if (start?.t) query.set('t',start.t);
  return '?'+query+'#panel';
}

export function trialLink(t, label) {
  const a = link(label, replayPath(t));
  a.dataset.open = 'trial';
  a.setAttribute('aria-label', 'Replay '+modelName(t)+' · '+t.task);
  return a;
}

function heading(table, label) {
  const row = table.tBodies[0].insertRow();
  const head = el('th',label);
  head.scope = 'row';
  row.append(head);
  return row;
}

function cell(row, label, value) {
  const node = row.insertCell();
  node.dataset.label = label;
  if (value) node.textContent = value;
  return node;
}

export function robotResults(data) {
  const included = data.trials.filter(t=>t.counted);
  const wins = included.filter(t=>t.success).length;
  document.querySelector('#robot-summary').textContent = wins+' of '+included.length+
    ' trials reached the goal. Each model ran once per room with resets allowed. All trials stopped at the $10.50 spending limit.';
  const table = document.querySelector('#robot');
  for (const model of new Set(included.map(t=>t.model))) {
    const row = heading(table,modelName({model}));
    row.cells[0].append(el('small',model));
    for (const room of ['tem','sem']) {
      const t = included.find(t=>t.model===model && t.room===room);
      const node = cell(row,room.toUpperCase());
      const total = data.rooms[room].milestones.length;
      const score = best(t).done.length;
      const action = trialLink(t,score+' / '+total+' · Replay →');
      action.className = 'score-link';
      action.setAttribute('aria-label',action.getAttribute('aria-label')+' · '+score+' of '+total+' milestones');
      const bars = el('span',null,'bars');
      bars.setAttribute('aria-hidden','true');
      for (let i=0;i<total;i++) bars.append(el('span',null,i<score?'done':''));
      action.prepend(bars);
      const attempts = t.attempts.length===1 ? '1 attempt' : t.attempts.length+' attempts';
      node.append(action,el('small',attempts+' · '+wall(t.elapsed_s)+' · $'+t.usd.toFixed(2)));
    }
  }
  for (const t of data.trials.filter(t=>!t.counted)) {
    document.querySelector('#pilot').append('The gateway rejected an oversized request in an earlier '+
      modelName(t)+' '+t.room.toUpperCase()+' pilot (HTTP 413). Its score is excluded. ',
      trialLink(t,'Replay pilot →'));
  }
}

export function jointResults(data, roomTrials) {
  const task = document.querySelector('#joint-task');
  const table = document.querySelector('#joint-scores');
  const trials = data.rows.length * data.models.length;
  const passed = data.passed.reduce((total,n)=>total+n,0);
  document.querySelector('#joint-caption').textContent = passed+' of '+trials+' trials passed.';
  const index = document.querySelector('#joint-index');
  const groups = document.querySelector('#task-groups');
  const narrow = matchMedia('(max-width:970px)');
  index.open = !narrow.matches;
  const controls = {};
  for (const [key,name] of Object.entries(stations)) {
    const group = el('fieldset');
    controls[key] = el('div');
    group.append(el('legend',name),controls[key]);
    groups.append(group);
  }
  for (const r of data.rows) {
    const [station,action] = r.task.split('.');
    const passes = r.cells.filter(cell=>cell.startsWith('Pass')).length;
    const score = passes+'/'+data.models.length;
    task.add(new Option(jointTitle(r.task)+' ('+score+')',r.task));
    const button = el('button');
    const thumb = el('img');
    thumb.alt = '';
    thumb.loading = 'lazy';
    thumb.src = thumbnail(r.task);
    button.append(thumb,actions[action]);
    button.append(el('span',score));
    button.dataset.task = r.task;
    button.title = r.task+' · '+score+' models passed';
    button.setAttribute('aria-label',jointTitle(r.task)+' · '+score+' models passed');
    button.onclick = () => {
      task.value = r.task;
      task.onchange();
      if (narrow.matches) {
        index.open = false;
        task.focus({preventScroll:true});
        document.querySelector('#joint').scrollIntoView();
      }
    };
    controls[station].append(button);
  }

  const records = [['Task', ...data.models], ...data.rows.map(r=>[r.task,...r.cells])];
  const csv = records.map(row=>row.map(s=>'"'+s.replaceAll('"','""')+'"').join(',')).join('\r\n');
  document.querySelector('#joint-data').href = URL.createObjectURL(new Blob([csv],{type:'text/csv'}));

  function select() {
    table.tBodies[0].replaceChildren();
    const result = data.rows[task.selectedIndex];
    document.querySelector('#image-link').href = imagesPath(result.task);
    const start = document.querySelector('#start-thumb');
    start.alt = jointTitle(result.task);
    start.src = thumbnail(result.task);
    document.querySelector('#reference-link').href = instrumentPath(result.task,'reference');
    const paired = roomTrials.filter(t=>t.counted && t.task===result.task);
    const note = document.querySelector('#pairing');
    table.classList.toggle('paired',paired.length>0);
    document.querySelector('#paired-title').hidden = note.hidden = !paired.length;
    if (paired.length) {
      const wins = paired.filter(t=>t.success).length;
      note.textContent = difference[result.task]+' '+wins+' of '+paired.length+' room robot trials passed. ';
      note.append(link('See all '+paired.length+' models ↑','#results'));
    }
    document.querySelector('#joint-selected').textContent = result.task;
    for (const b of groups.querySelectorAll('button')) {
      b.setAttribute('aria-pressed',b.dataset.task===result.task);
    }
    data.models.forEach((model,i)=>{
      const row = heading(table,model);
      cell(row,'All tasks',data.passed[i]+' / '+data.rows.length);
      const [verdict,...details] = result.cells[i].split(', ');
      const status = cell(row,result.task);
      const reason = details.join(', ').replace(': failed ',' · Unmet goals · ')
        .replace(': wall time',' · Time limit reached').replace(': ',' · ');
      status.append(el('strong',verdict,verdict==='Pass'?'pass':'fail'),el('small',reason));
      const motion = link('Instrument replay →',instrumentPath(result.task,model));
      motion.className = 'instrument-link';
      motion.setAttribute('aria-label', 'Instrument replay · '+result.task+' · '+model);
      status.append(motion);
      if (paired.length) {
        const robot = paired.find(t=>modelName(t)===model);
        const recording = cell(row,'Room robot');
        if (robot) recording.append(trialLink(robot,'Replay →'));
        else recording.textContent = 'Joint only';
      }
    });
  }
  task.onchange = () => {
    select();
    const url = new URL(location.href);
    url.searchParams.set('task',task.value);
    url.hash = 'joint';
    history.replaceState(null,'',url);
  };
  function restore() {
    const chosen = new URLSearchParams(location.search).get('task');
    task.value = data.rows.some(r=>r.task===chosen) ? chosen : 'tem.insert';
    select();
  }
  window.addEventListener('popstate',restore);
  restore();
}

export function physicsChecks(rooms) {
  const list = document.querySelector('#check-tables');
  for (const room of Object.values(rooms)) {
    const tests = el('details');
    const passes = room.checks.filter(c=>c.ok).length;
    tests.append(el('summary',room.name+' · '+passes+' of '+room.checks.length+' checks passed'));
    const table = el('table');
    const head = table.createTHead().insertRow();
    for (const label of ['Test','Reading','Result']) head.append(el('th',label));
    table.createTBody();
    for (const c of room.checks) {
      const row = heading(table,c.test.replaceAll(': ',' · '));
      cell(row,'Reading',c.reading.replace('Reached: ','Reached · '));
      cell(row,'Result',c.ok?'Pass':'Fail').className = c.ok?'pass':'fail';
    }
    const wrap = el('div',null,'sheet');
    wrap.append(table);
    tests.append(wrap);
    list.append(tests);
  }
}
