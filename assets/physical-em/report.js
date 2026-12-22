import {el, link, title as commonTitle, wall} from '../furnished/report.js';

const $ = id => document.getElementById(id);
const fmt = new Intl.NumberFormat('en', {maximumFractionDigits:6});
const blends = ['tem_room.insert','sem_room.mount','tem_bench.st_load','sem_disk.load'];

function title(key) {
  if (key==='robot_contact_with_sample') return 'Robot touched a protected sample';
  if (key==='invalid_specimen_contact') return 'Rejected specimen overlap';
  if (key==='ccd_retries') return 'Collision and contact retries';
  if (key==='below_max') return 'Specimen within height limit';
  return commonTitle(key);
}

function mark(run) {
  if (!run) return el('strong','Pending','note');
  if (run.success) return el('strong',run.grade.recovered ? 'Recovered pass' : 'Clean pass','pass');
  if (run.grade.failure) return el('strong','Disqualified','fail');
  if (run.reason==='wall_limit') return el('strong','Timed out','fail');
  if (run.reason==='infrastructure') return el('strong','Interrupted','fail');
  return el('strong','Fail','fail');
}

function datum(list,label,text) {
  list.append(el('dt',label),el('dd',text));
}

function formatForce(n) {
  if (n==null) return '—';
  if (n && Math.abs(n)<.001) return fmt.format(n*1e6)+' µN';
  if (n && Math.abs(n)<1) return fmt.format(n*1e3)+' mN';
  return fmt.format(n)+' N';
}

function measurement(label,n) {
  if (n==null) return '—';
  if (typeof n==='boolean') return n?'Yes':'No';
  if (typeof n!=='number') return String(n);
  const unit=label.split('_').at(-1);
  if (unit==='N') return formatForce(n);
  const suffix={s:' s',deg:'°',m:' m',mm:' mm',um:' µm'};
  return fmt.format(n)+(suffix[unit] || '');
}

function readings(grade) {
  const list=$('metrics');
  list.replaceChildren();
  datum(list,'Simulation time',measurement('s',grade.time_s));
  datum(list,'Base travel',measurement('m',grade.distance_m));
  for (const side of ['left','right']) {
    datum(list,'Peak 50 ms mean · '+side,formatForce(grade.peak_mean_N?.[side]));
    const part=grade.peak_link?.[side];
    if (part) datum(list,'Loaded segment · '+side,part);
  }
  const omit=['time_s','distance_m','success','failure','checks','milestones','clean','recovered',
              'faults','events_s','peak_mean_N','peak_link'];
  for (const [key,n] of Object.entries(grade)) {
    if (omit.includes(key)) continue;
    if (key==='door_deg' || key==='door_mm') {
      datum(list,'Door opening',measurement(key,Math.max(0,-n)));
      continue;
    }
    const label=key.replace(/_(N|mm|um|deg|m|s)$/,'');
    datum(list,title(label),measurement(key,n));
  }
}

function sweep(run, inspect) {
  const stats=run?.sweep;
  $('sweep').hidden=!stats;
  if (!stats) return;
  const list=$('overlaps');
  list.replaceChildren();
  $('sweep-info').textContent='MuJoCo checked '+fmt.format(stats.samples)+
    ' recorded poses at control ticks and camera exposures. Select a depth to inspect the pose.';
  if (stats.rejected) $('sweep-info').append(' The contact check excluded '+
    fmt.format(stats.rejected)+' poses with unresolved overlap.');
  for (const [label,peak] of Object.entries(stats.peaks)) {
    if (label.startsWith('door') && run.task.startsWith('tem_bench.')) continue;
    const depth=peak.overlap_mm;
    const name=label[0].toUpperCase()+label.slice(1);
    if (!depth) {
      datum(list,name,'0 µm');
      continue;
    }
    const value=depth<1?fmt.format(Number((1000*depth).toPrecision(3)))+' µm':
      fmt.format(Number(depth.toPrecision(3)))+' mm';
    const jump=el('button',value);
    jump.title=peak.bodies.join(' · ')+' at '+measurement('s',peak.time_s);
    jump.setAttribute('aria-label',name+' · '+value+' · '+jump.title);
    jump.onclick=()=>inspect({t:peak.time_s});
    const cell=el('dd');
    cell.append(jump);
    list.append(el('dt',name),cell);
  }
}

function groupedFaults(records) {
  const entries=new Map();
  let previous,group;
  for (const [index,fault] of records.entries()) {
    const key=JSON.stringify(fault);
    if (key!==previous) {
      group={fault,count:0};
      entries.set(index,group);
      previous=key;
    }
    group.count++;
  }
  return entries;
}

function impacts(task) {
  const panel=$('impacts');
  panel.hidden=!task.impacts;
  panel.open=false;
  const data=$('impact-values');
  data.replaceChildren();
  for (const test of task.impacts || []) {
    const surface=test.surface==='epoxy_floor'?'Floor':'Worktop';
    const partNames={'tem.remove':'Holder','sem_disk.mount':'Disk base','sem_disk.load':'Disk base','sem.load':'Sleeve'};
    const part=test.surface==='prep/worktop' && test.task==='sem_disk.load'?'Driver':partNames[test.task];
    data.append(el('strong',[part,surface,measurement('s',test.start.time_s)].join(' · ')));
    const list=el('dl');
    for (const [label,record] of [
      ['Scored run',test.archived],
      ['Revised · 40 µm',test.current],
      ['Finer step · 20 µm',test.half_travel]
    ]) {
      datum(list,label,measurement('mm',Number(record.overlap_mm.toPrecision(3))));
    }
    const shift=measurement('mm',Number(test.current.end_part_delta_mm.toPrecision(3)));
    data.append(list,el('p','After one second the revised simulation placed the part '+shift+' from its recorded position.','note'));
  }
}

function gridContact(run) {
  const panel=$('grid-overlap');
  const test=run?.grid_overlap;
  panel.hidden=!test;
  panel.open=false;
  if (!test) return;
  const values=$('grid-depths');
  values.replaceChildren();
  for (const [name,data,field] of [
    ['Contact depth',test.contact_normal,'depth_um'],
    ['Along grid thickness',test.grid_axis,'axial_um']
  ]) {
    datum(values,name,measurement('um',Number(data.peak[field].toFixed(3))));
    datum(values,'Part at peak',data.peak.body);
    datum(values,'Time of peak',measurement('s',data.peak.time_s));
    datum(values,'Time ≥ 10 µm',fmt.format(data.at_least_um['10'].duration_ms)+' ms');
  }
  const section=$('grid-comparison');
  section.replaceChildren();
  if (!run.grid_comparison) return;
  section.append(el('h3','Same motor commands'),
    el('p','In each window MuJoCo started from the recorded pose and velocity. Values show the original 20 µm overlap limit followed by the 5 µm limit. The independent robot follow-up starts with a new agent session.','note'));
  for (const item of run.grid_comparison) {
    const before=item['20'];
    const after=item['5'];
    const pair=(key,unit)=>[before,after].map(m=>Number(m[key].toPrecision(3))).join(' → ')+' '+unit;
    section.append(el('strong',fmt.format(item.start_s)+'–'+fmt.format(item.start_s+item.window_ms/1000)+' s'));
    const readings=el('dl');
    datum(readings,'Peak overlap',pair('peak_um','µm'));
    if (before.pinch_N || after.pinch_N) datum(readings,'Peak pinch',pair('pinch_N','N'));
    section.append(readings);
    if (after.blocked) section.append(el('p','The tighter solver interrupted this window.','note'));
    if (before.pinch_N>0.50 && after.pinch_N<=0.50) {
      section.append(el('p','With the tighter limit, the pinch stayed below the damage threshold in this window.','note'));
    }
  }
}

function faultName({fault,count}) {
  return title(fault.name)+(count>1?' × '+fmt.format(count):'');
}

function faults(grade,inspect,crush) {
  const records=grade.faults || [];
  $('fault-log').hidden=!records.length;
  $('fault-log').open=grade.recovered || Boolean(crush);
  $('fault-count').textContent='Faults · '+records.length;
  const list=$('faults');
  list.replaceChildren();
  for (const [index,group] of groupedFaults(records)) {
    const {fault}=group;
    const item=el('li');
    const description=[measurement('s',fault.time_s),faultName(group)];
    if (fault.link) description.push([fault.side,fault.link].filter(Boolean).join(' '));
    if (fault.load_N!=null) description.push(formatForce(fault.load_N));
    if (!fault.recoverable) description.push('Permanent');
    const jump=el('button',description.join(' · '));
    jump.onclick=()=>inspect({t:fault.time_s,fault:index});
    item.append(jump);
    if (crush && fault.name==='grid_crushed') {
      const pair=values=>values.map(n=>n.toFixed(3)).join(' and ')+' N';
      item.append(el('p',
        'At '+measurement('s',crush.time_s)+' the two tips pressed on the grid with '+
        pair(crush.tip_N)+'. The hand pressed on the corresponding leaves with '+pair(crush.hand_N)+'. '+
        'Both tip loads exceeded the estimated 0.50 N damage limit in a '+
        fmt.format(crush.dt_s*1e6)+' µs step. That permanently disqualified the trial. '+
        (crush.stiffened?'The solver had increased contact stiffness in this step. ':'')+
        'The grid remains rigid in the replay.','note'));
    }
    list.append(item);
  }
}

function transitions(run) {
  const labels=new Map();
  if (run.adaptive_after_frames>0) labels.set(run.adaptive_after_frames,'Contact solver change');
  if (run.impact_after_frames>(run.adaptive_after_frames || 0)) labels.set(run.impact_after_frames,'Impact damping change');
  return labels;
}

function showRefinement(verdict,run,inspect) {
  const changes=transitions(run);
  const connections=[...(run.prior_connections || []),run.reconnected];
  for (const [frame,label] of changes) {
    const pause=connections.find(c=>c?.frames===frame);
    const time=pause?measurement('s',pause.scene_s):'Observation '+frame;
    const jump=el('button',label+' · '+time);
    jump.onclick=()=>inspect({i:frame-1});
    const detail=['After observation '+frame];
    if (pause) detail.push(wall(pause.resumed_wall_s-pause.stopped_wall_s)+' pause');
    verdict.append(jump,el('p',detail.join(' · '),'note'));
  }
  const updates=[];
  if (run.adaptive_after_frames>0) updates.push('The solver began retrying rejected steps with shorter time intervals and, if needed, stiffer contacts.');
  if (run.impact_after_frames>0) updates.push('The damping change limits how quickly compressed surfaces spring apart.');
  updates.push('Reconnection time counted toward the original limit. Replay matched all prior positions, velocities, contact readings and grades exactly.',
               'Each new EOS-alpha session received recent requests and current camera views. The planner retained its memory.');
  verdict.append(el('p',updates.join(' '),'note'));
  if (run.task==='tem_bench.dt_unload' && run.grade.time_s===48.718) {
    verdict.append(el('p','At 48.718 s the original solver accepted a pose with 23.80 µm of grid overlap, deeper than the 20 µm grid. Every later motion from that pose was rejected. In a separate test starting 1 ms earlier, the scored solver used 40 substeps and limited the overlap at 48.718 s to 0.006 µm.','note'));
  }
}

export function trialName(task,trial) {
  return task.id+(trial.kind?'-'+trial.kind:'');
}

function downloads(catalog,task,trial) {
  const prefix=catalog.repo+'/releases/download/'+catalog.release+'/';
  const run=trial.result;
  const source=run?.source || catalog.source;
  const items=[
    ['Task prompt', './physical-em/'+task.id+'.txt'],
    ['Robot control schema', './physical-em/tool.json'],
    ['Simulator source (ZIP)', catalog.repo+'/archive/'+source+'.zip']
  ];
  if (run?.initial_source) {
    items.push(['Source before solver change (ZIP)', catalog.repo+'/archive/'+run.initial_source+'.zip']);
  }
  if (run?.intermediate_source) {
    items.push(['Source before damping change (ZIP)', catalog.repo+'/archive/'+run.intermediate_source+'.zip']);
  }
  if (run) {
    const id=trialName(task,trial);
    const size=run.bytes ? ' · '+fmt.format(Math.ceil(run.bytes/1e6))+' MB' : '';
    items.push(['Trial archive (ZIP)'+size,prefix+id+'.zip']);
    items.push(['Observations and checks (JSON.gz)',catalog.media+'trials/'+id+'.json.gz']);
  }
  if (blends.includes(task.id)) items.push(['Editable scene (Blender)',prefix+task.id+'.blend']);
  items.push(['Mechanical tests for this task',$('mechanics').href]);
  const list=$('downloads');
  list.replaceChildren();
  for (const [text,url] of items) {
    const entry=el('li');
    entry.append(link(text,url));
    list.append(entry);
  }
}

export function outcome(catalog,task,trial,inspect) {
  $('task-title').textContent=task.title;
  $('task-id').textContent=task.id;
  $('objective').textContent=task.goal;
  $('mechanics').href='./physical-mechanics.html?task='+task.id;
  $('original-room').href='./em-rooms.html?room='+task.group;
  const paired=task.workflow ? (task.group==='tem'?'tem.insert':'sem.mount') : task.id;
  $('direct-control').href='./em-replay.html?task='+paired+'&mode=images';
  downloads(catalog,task,trial);
  const run=trial.result;
  const scope=(task.workflow?'Room workflow':'Instrument task')+' · '+wall(task.wall_s)+' limit';
  const diagnostic=trial.kind==='development';
  const followup=trial.kind==='drop';
  const label={drop:'Drop follow-up',grid:'Grid follow-up',development:'Diagnostic run'};
  const h=el('h3',label[trial.kind] || 'Scored trial');
  h.append(mark(run));
  const verdict=$('verdict');
  verdict.replaceChildren(h,el('p',scope,'scope'));
  if (diagnostic) verdict.append(el('p',
    'Excluded from the score. The contact solver changed and the agent reconnected during the original time limit.','note'));
  if (followup) verdict.append(el('p',
    'Excluded from the 20-task score. This independent run used the same starting scene and prompt with shorter MuJoCo steps for falling parts.','note'));
  if (trial.kind==='grid') verdict.append(el('p',
    'Excluded from the 20-task score. This independent run used the same starting scene and prompt with a 5 µm grid overlap limit.','note'));
  if (run?.grid_overlap) verdict.append(el('p',
    'Overlap approached the full thickness of the 20 µm grid. Select Grid follow-up to see the robot work with a 5 µm overlap limit.','note'));
  if (!followup && task.impacts) verdict.append(el('p',
    'The falling part briefly penetrated the floor. Open the impact test below for measurements, or select Drop follow-up to see the robot work with the revised solver.','note'));
  sweep(run,inspect);
  impacts(task);
  gridContact(run);
  for (const id of ['numbers','grading','fault-log']) $(id).hidden=!run;
  if (!run) return;
  const g=run.grade;
  const list=el('dl');
  const model=run.model==='eos-alpha'?'EOS-alpha':run.model;
  datum(list,'Model',model+' · '+title(run.effort));
  if (run.reason && !['success','wall_limit','infrastructure'].includes(run.reason)) datum(list,'End of trial',title(run.reason));
  if (g.failure) {
    datum(list,'Permanent fault',title(g.failure));
    if (run.reason==='wall_limit') datum(list,'End of trial','Time limit');
  }
  datum(list,'Wall time',wall(run.elapsed_s));
  datum(list,'Simulation time',measurement('s',g.time_s));
  if (g.max_grid_overlap_um!=null) datum(list,'Peak grid overlap',measurement('um',g.max_grid_overlap_um));
  datum(list,'Requests',fmt.format(run.calls));
  if (run.depth_queries != null) datum(list,'Depth queries',fmt.format(run.depth_queries));
  datum(list,'Robot and camera commands',fmt.format(run.moves));
  datum(list,'Observations',fmt.format(run.frames));
  if (run.api_errors_s?.length) datum(list,'API interruptions',run.api_errors_s.length);
  const refined=run.adaptive_after_frames>0 || run.impact_after_frames>0;
  if (!refined && run.reconnected?.captures_matched) datum(list,'Connection restored','Prior states matched');
  if (run.verified!=null) datum(list,'Replay verification',run.verified?'Matched':'Unverified');
  verdict.append(list);
  if (refined) showRefinement(verdict,run,inspect);
  const checks=$('checks');
  checks.replaceChildren();
  for (const [key,value] of Object.entries(g.checks || {})) {
    checks.append(el('dt',title(key)),el('dd',value?'Met':'Unmet',value?'pass':'fail'));
  }
  $('grading').hidden=!checks.childElementCount;
  $('grading').open=!run.success;
  faults(g,inspect,run.crush);
  readings(g);
}

function scoreTable(heading,tasks,onSelect) {
  const table=el('table');
  const completed=tasks.filter(t=>t.result);
  const passed=completed.filter(t=>t.result.success);
  const summary=[heading];
  if (completed.length) summary.push(passed.length+' of '+completed.length+' passed');
  if (completed.length<tasks.length) summary.push((tasks.length-completed.length)+' pending');
  table.createCaption().textContent=summary.join(' · ');
  const labels=['Task','Outcome','Faults','Requests','Wall time','Simulation time'];
  const header=table.createTHead().insertRow();
  for (const label of labels) {
    const th=el('th',label);
    th.scope='col';
    header.append(th);
  }
  const body=table.createTBody();
  for (const task of tasks) {
    const run=task.result;
    const row=body.insertRow();
    row.dataset.task=trialName(task,task);
    const name=el('th');
    name.scope='row';
    const url='?task='+task.id+(task.kind?'&trial='+task.kind:'')+'&mode='+(run?'cameras':'images')+'#lab';
    const here=link(task.title,url);
    here.onclick=e=>{
      if (e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
      e.preventDefault();
      history.pushState(null,'',url);
      onSelect();
      $('lab').scrollIntoView();
    };
    name.append(here,el('small',task.id));
    if (run && !run.success) {
      const unmet=Object.entries(run.grade.checks || {}).filter(([,ok])=>!ok);
      if (unmet.length) {
        const line=el('div',null,'unmet');
        line.append(el('strong','Unmet','fail'),' · '+unmet.map(([key])=>title(key)).join(', '));
        name.append(line);
      }
      if (run.grade.failure) name.append(el('div',title(run.grade.failure),'unmet fail'));
    }
    row.append(name);
    row.insertCell().append(mark(run));
    if (run) {
      const values=[run.grade.faults?.length || 0,fmt.format(run.calls),wall(run.elapsed_s),measurement('s',run.grade.time_s)];
      for (const n of values) row.insertCell().textContent=n;
    } else row.cells[1].colSpan=labels.length-1;
    for (const cell of row.cells) cell.dataset.label=labels[cell.cellIndex];
  }
  const sheet=el('div',null,'sheet');
  sheet.append(table);
  return sheet;
}

export function scores(catalog,onSelect) {
  const tasks=catalog.tasks;
  $('grid-protocol').hidden=!tasks.some(t=>t.otherTrials?.development);
  const results=tasks.map(t=>t.result).filter(Boolean);
  const passed=results.filter(t=>t.success);
  const recovered=passed.filter(t=>t.grade.recovered).length;
  $('summary').replaceChildren(el('strong',passed.length+' of '+results.length+' scored trials passed'),
    ' · '+(passed.length-recovered)+' clean · '+recovered+' recovered');
  if (results.length<tasks.length) $('summary').append(' · '+(tasks.length-results.length)+' pending');
  const workflows=tasks.filter(t=>t.workflow);
  const list=$('scores');
  list.replaceChildren(scoreTable('Room workflows · 4 h each',workflows,onSelect));
  for (const group of ['tem','sem']) {
    const entries=tasks.filter(t=>!t.workflow && t.group===group);
    list.append(scoreTable(group.toUpperCase()+' instrument tasks · 2 h each',entries,onSelect));
  }
  function variants(kind) {
    return tasks.filter(t=>t.otherTrials?.[kind]).map(t=>({...t,...t.otherTrials[kind]}));
  }
  const grid=variants('grid');
  if (grid.length) {
    const heading=el('h2','Grid follow-ups');
    heading.id='grid-followups';
    $('summary').append(' · ',link('Grid follow-ups ↓','#grid-followups'));
    list.append(heading,
      el('p','In all four scored trials, the contact solver briefly allowed overlap close to the 20 µm thickness of the grid. Each task received one independent two-hour trial with a 5 µm overlap limit. The starting scene, damage threshold and agent prompt were identical. These follow-ups are excluded from the 20-task score.'),
      scoreTable('5 µm overlap limit · 2 h each',grid,onSelect));
  }
  const followups=variants('drop');
  if (followups.length) {
    const heading=el('h2','Drop follow-ups');
    heading.id='drop-followups';
    $('summary').append(' · ',link('Drop follow-ups ↓','#drop-followups'));
    list.append(heading,el('p','Four scored trials had excessive contact overlap when a loose part struck the floor. Each task received one independent two-hour trial with refined impact handling. These follow-ups are excluded from the 20-task score. Both recordings are available in the Trial menu.'),
      scoreTable('Revised impact response · 2 h each',followups,onSelect));
  }
  $('source').href=catalog.repo+'/tree/'+catalog.source;
  $('release').href=catalog.repo+'/releases/tag/'+catalog.release;
}

export function forces(row) {
  const touch=$('touch');
  touch.replaceChildren();
  for (const side of ['left','right']) {
    const t=row.obs?.[side]?.tactile;
    const p=el('p',title(side)+' side · ');
    p.append(el('strong',formatForce(t?.normal_N)));
    touch.append(p);
  }
  const contacts=row.contacts || [];
  $('contacts').hidden=!contacts.length;
  $('empty-contacts').hidden=!!contacts.length;
  const body=$('contacts').tBodies[0];
  body.replaceChildren();
  for (const {bodies,mu,normal_N,shear_N,overlap_mm} of [...contacts].sort((a,b)=>b.normal_N-a.normal_N)) {
    const tr=body.insertRow();
    const names=tr.insertCell();
    for (const name of bodies) names.append(el('code',name || 'World'));
    const depth=overlap_mm<1 ? fmt.format(1000*overlap_mm)+' µm' : fmt.format(overlap_mm)+' mm';
    for (const val of [mu,formatForce(normal_N),formatForce(shear_N),depth]) {
      const cell=tr.insertCell();
      cell.dataset.label=$('contacts').tHead.rows[0].cells[cell.cellIndex].textContent;
      cell.textContent=val;
    }
  }
}

export function events(rows,run) {
  const options=[new Option('Jump to event…',''),new Option('Start','0')];
  function add(label,time,index) {
    const option=new Option(measurement('s',time)+' · '+label,index);
    option.dataset.time=time;
    options.push(option);
  }
  const seen=new Set();
  const groups=groupedFaults(rows.at(-1).grade.faults || []);
  const changes=transitions(run);
  let count=0;
  rows.forEach(({grade},i)=>{
    const reached=(grade?.milestones || []).filter(k=>!seen.has(k));
    for (const key of reached) {
      add(title(key),grade.events_s?.[key] ?? grade.time_s,i);
      seen.add(key);
    }
    while (count<grade.faults?.length) {
      const group=groups.get(count++);
      if (group) add(faultName(group),group.fault.time_s,i);
    }
    if (changes.has(i+1)) add(changes.get(i+1),grade.time_s,i);
  });
  if (rows.length>1) options.push(new Option('Last observation',rows.length-1));
  $('event').replaceChildren(...options);
}
