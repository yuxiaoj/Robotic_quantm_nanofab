// The earlier, scored trials use the hardware and grading revisions recorded
// in the original mobile lab. Each furnished trial has its own full history.
import {title as eventTitle} from '../mobile/report.js';

const $ = id => document.getElementById(id);
const format = new Intl.NumberFormat('en', {maximumFractionDigits: 3});
const screws = {small:'M2', large:'M3', post:'¼-20'};
const drivers = {small:'1.5 mm', large:'2.5 mm', post:'3/16″'};
export function el(name, text, style) {
  const node = document.createElement(name);
  if (text != null) node.textContent = text;
  if (style) node.className = style;
  return node;
}

export function link(label, path) {
  const node = el('a', label);
  node.href = path;
  return node;
}

export function wall(seconds) {
  const total = Math.round(seconds);
  const h = Math.floor(total / 3600);
  const m = Math.floor(total % 3600 / 60);
  return [h && h + ' h', m && m + ' min', (total % 60 || !total) && total % 60 + ' s']
    .filter(Boolean).join(' ');
}

export function title(label) {
  if (label==='lost_resist_seal') return 'Chip lost its vacuum seal';
  if (label==='wall_limit') return 'Trial timed out';
  return label ? eventTitle(label) : '';
}

export function contactReadings(data) {
  const metrics=$('metrics');
  const asleep=data.sleeping;
  const values=[
    [data.lead?'Cable and plug mass':'Moving mass', format.format(data.mass*1000)+' g'],
    ['Loaded contacts', asleep?'At rest':String(data.count)],
    ['Largest normal force', asleep?'—':format.format(data.normal)+' N'],
    ['Shear at that contact', data.count?format.format(data.shear)+' N':'—'],
    ['Sliding friction µ', data.friction==null?'—':format.format(data.friction)],
  ];
  if (data.lead) {
    const {length,slack,sockets}=data.lead;
    values.push(['Wire length',(length*1000).toFixed(1)+' mm'],
                ['Slack',(slack*1000).toFixed(1)+' mm']);
    sockets.forEach(({name,load},i)=>{
      const part=(name||'socket').replaceAll('_',' ').replace(/\b(pc|ups|jds|dc)\b/g,s=>s.toUpperCase());
      const port=sockets[0].name===sockets[1].name ? part+' '+(i+1) : part;
      values.push(['Load at '+port,asleep||load==null?'—':format.format(load)+' N']);
    });
  }
  if (metrics.childElementCount!==2*values.length) {
    metrics.replaceChildren();
    for (const [label,value] of values) metrics.append(el('dt',label),el('dd',value));
  } else {
    values.flat().forEach((text,index)=>{
      const node=metrics.children[index];
      if (node.textContent!==text) node.textContent=text;
    });
  }
}

function mark(ok) { return el('strong', ok ? 'Pass' : 'Fail', ok ? 'pass' : 'fail'); }

function headings(table, labels) {
  const row = table.createTHead().insertRow();
  for (const label of labels) {
    const cell = el('th', label);
    cell.scope = 'col';
    row.append(cell);
  }
}

function nameOf(task) {
  return task.name + (task.layout ? ' · ' + task.layout : '');
}

export function scoreTable(catalog, results, select) {
  const trials = Object.entries(catalog.tasks);
  const runs = Object.values(results);
  const completed = runs.filter(t => t.complete).length;
  const first = runs.filter(t => t.first).length;
  const within = runs.filter(t => t.success).length;
  const earlier = trials.map(([,t]) => t.earlier);
  const text = $('score-text');
  const score = completed === trials.length ?
    first+' / '+completed+' first attempt · '+within+' / '+completed+' within four hours. ' :
    completed+' of '+trials.length+' trials published. ';
  text.replaceChildren(el('strong', score), 'The earlier mobile lab passed '+
    earlier.filter(t=>t.first).length+' / '+trials.length+' and '+
    earlier.filter(t=>t.success).length+' / '+trials.length+' on the first attempt and within four hours, respectively.');
  const table = $('scores');
  table.replaceChildren();
  headings(table,['Task and layout','First attempt','Within 4 h','Attempts','Wall time','Requests','Earlier within 4 h']);
  const body = table.createTBody();
  for (const [key, task] of trials) {
    const run = results[key], row = body.insertRow();
    const cell = el('th');
    cell.scope = 'row';
    const here = link(nameOf(task), '?trial='+key+'&mode=trial#lab');
    here.onclick = e => {
      if (e.ctrlKey || e.metaKey || e.shiftKey) return;
      e.preventDefault();
      select(key);
      $('lab').scrollIntoView();
    };
    cell.append(here);
    row.append(cell);
    if (run?.complete) {
      row.insertCell().append(mark(run.first));
      row.insertCell().append(mark(run.success));
      for (const value of [run.attempts.length, wall(run.elapsed_s), format.format(run.calls)]) {
        row.insertCell().textContent = value;
      }
    } else {
      const status = row.insertCell();
      status.colSpan = 5;
      status.textContent = 'Pending';
    }
    const before = link((task.earlier.success ? 'Pass':'Fail')+' ↗','mobile.html?trial='+key+'&view=robot');
    row.insertCell().append(before);
  }
  $('protocol').textContent = 'One fresh EOS-alpha trial per task and layout. The agent receives the goal, joint controls, three RGB-D cameras, tactile readings and a Python sandbox with inverse kinematics. Requests are unlimited and include calculations. A fault, a requested reset or an unfinished model turn can start another attempt. The scene resets and the conversation continues on the same four-hour clock. The earlier trials used MuJoCo 3.3.7. These use 3.5.0 and include revised screw and immersion checks, obstacles and lighting. The score difference cannot isolate the effect of the furnishings.';
  if (completed===trials.length) {
    const endings=runs.flatMap(run=>run.attempts.slice(0,-1).map(a=>a.why));
    const requested=endings.filter(why=>why==='agent_reset').length;
    const turns=endings.filter(why=>why==='turn_ended').length;
    const faults=endings.length-requested-turns;
    const p=el('p','Across '+completed+' trials, EOS-alpha started '+(completed+endings.length)+
      ' attempts. Of the '+endings.length+' resets, '+requested+' were requested by EOS-alpha, '+
      turns+' followed an unfinished model turn and '+faults+' followed a task fault. Each replay lists the reason an attempt ended.');
    $('protocol').before(p);
  }
  const evidence=catalog.verified;
  if (evidence) {
    const check=el('p', 'Re-executing the recorded controls in MuJoCo 3.5.0 reproduced the positions, velocities and grades at all '+
      format.format(evidence.observations)+' observations across '+evidence.attempts+' attempts. ');
    check.append(link('Download replay code, verification results and frame data',catalog.release+'replay-checks.zip'));
    $('results').append(check);
  }
  const mounts=runs.filter(run=>run.complete && run.task.startsWith('screw.'));
  if (mounts.length) mountTable(mounts);
  $('results').hidden = false;
}

function mountTable(runs) {
  const table = $('mounts');
  table.replaceChildren();
  headings(table,['Fixture and layout','First screw','First driver','Peak turns / seat','Peak / required torque (N·m)']);
  const body = table.createTBody();
  let matched = 0;
  for (const run of runs) {
    const size = run.task.split('.')[1];
    const attempts = run.attempts;
    const goal = attempts[0].grade;
    const first = type => attempts.flatMap(a => a.grade.lifted[type])[0];
    const screw = first('screw'), driver = first('driver');
    if (screw===size && driver===size) matched++;
    const turns = Math.max(...attempts.map(a => a.max_turns || 0));
    const torque = Math.max(...attempts.map(a => a.grade.peak_torque_Nm));
    const row = body.insertRow();
    const cell = el('th',screws[size]+' · '+'AB'[run.seed]);
    cell.scope = 'row';
    row.append(cell);
    for (const value of [screws[screw] || 'None', drivers[driver] || 'None',
                       turns+' / '+goal.turns_to_seat, torque+' / '+goal.required_torque_Nm]) {
      row.insertCell().textContent=value;
    }
  }
  const installed = runs.filter(run=>run.success).length;
  $('selection').textContent='In '+matched+' of '+runs.length+' mounting trials, the first screw and the first driver lifted across all attempts both matched the fixture. EOS-alpha finished '+installed+' installations. A lift counts once the center of mass rises over 12 mm.';
  $('selection').append(' The M3 installation was sensitive to friction. ',
    link('Compare the two screw releases','?trial=screw.large-0&mode=physics&source=taper#lab'));
  $('selection').hidden=$('fasteners').hidden=false;
}

export function checks(catalog) {
  const panel=$('evidence');
  panel.append(el('p','The photographs guided the layout, finishes and equipment. Room dimensions, masses, friction and cable stiffness are estimates. Loose props, closures, drawers and cable links respond to contact. Walls, brackets and bolted parts are fixed.'));
  const table=el('table'), scroll=el('div',null,'scroller');
  headings(table,['Room','Free props','Hinges & slides','Flexible leads','Lead deflection','Tested layouts']);
  const body=table.createTBody();
  for (const [group, name] of Object.entries(catalog.groups)) {
    const models=Object.values(catalog.models).filter(m=>m.group===group);
    const a=models[0].counts;
    const row=body.insertRow();
    const values=[name,a.free,a.jointed,a.cables,
      Math.min(...models.map(m=>m.flex[0])).toFixed(1)+'–'+Math.max(...models.map(m=>m.flex[1])).toFixed(1)+' mm',models.length];
    for (const value of values) row.insertCell().textContent=value;
  }
  scroll.append(table);
  panel.append(scroll);
  const models=Object.values(catalog.models);
  const leads=models.reduce((n,r)=>n+r.counts.cables,0);
  const worst=Math.max(...models.map(m=>m.socketGap)).toFixed(3);
  const tested=models.reduce((n,r)=>n+r.counts.tested,0);
  const moved=models.reduce((n,r)=>n+r.counts.moved,0);
  panel.append(el('p', 'The table counts the added equipment in one layout per room. Across all six layouts, '+
    moved+' of '+tested+' props, hinges and slides moved by at least 0.5 mm or 0.3° under a 120 ms force or torque pulse. '+
    'We compared each with an unforced copy. The two spin rinse dryers moved under 1.4 kN. These tests measure mechanical response independently of the robot’s reach and force limits.'));
  const audit=el('p','Pulling each of the '+
    leads+' installed leads for 0.4 s and releasing it moved the midpoint relative to its sockets. The largest socket gap was '+
    worst+' mm. In the wafer room, a released keyboard struck a resting mouse at 0.627 m/s. The mouse moved 20.78 mm and settled. ');
  audit.append(link('Download measurements',catalog.release+'physical-checks.zip'));
  const detail=el('p','Move objects uses MuJoCo 4.0.1 in the browser for a robot-free mechanical inspection. The Python simulator adds fluid transfer, instrument control and grading. Bake plates track temperature. Wet baths have no temperature model. Workstation screens show stored data. Robot replays use the recorded instrument readings and liquid volumes. ');
  detail.append(link('Tool dimensions and sources','mobile.html#equipment'));
  const friction=el('p','In Move objects, drag an item and open Contact measurements. Mass includes the moving parts attached to that item. The readings show the largest compressive force from an outside surface, the shear force and the sliding friction coefficient at that contact. For a cable, slack is the length of the wire minus the straight-line distance between its ends. Each socket reading is the magnitude of the force keeping that plug attached. The solver pauses force updates for sleeping objects. ');
  friction.append(link('Pull a monitor cable','?trial=screw.post-0&mode=physics&angle=leads#lab'),
    ' · ',link('Open a cabinet','?trial=screw.post-0&mode=physics&angle=supplies#lab'));
  const liquid=el('p','The 3D and Blender views use the recorded volume to keep the liquid level inside a tilted vessel. They join consecutive parcels of liquid into a stream during a steady pour. Stream width and ripple highlights are estimates. Robot cameras show the original fill and individual parcels. ');
  liquid.append(link('Inspect the robot’s developer pour','?trial=fab.develop-0&mode=trial&attempt=4&source=motion&cue=film-125#lab'),
    ' · ',link('Inspect the robot’s DI fill','?trial=fab.develop-0&mode=trial&attempt=4&source=motion&cue=film-163#lab'));
  const rest=el('p','Move objects starts with the added equipment settled under gravity. Across six layouts, its largest unforced movement in 15 s was 0.024 mm in the browser. A pull raised the USB loop by 89.4 mm. Within 1.5 s of release it came back to within 0.44 mm of its original height. Robot trials use the Python kit’s starting poses. ');
  rest.append(link('Resting poses for MuJoCo and test data',catalog.release+'rest-poses.zip'));
  panel.append(audit,rest,detail,friction,liquid);
  const stud=el('p','The TR2 optical post has a 5/64″ (1.984 mm) hex socket in the top stud. The close-up uses an estimated 1.60 mm socket depth and 4.10 mm protrusion. The assembly task tightens a separate ¼-20 screw through the clamping fork. ');
  stud.append(link('Inspect the post stud','?trial=screw.post-0&mode=photos&angle=post_stud&inspect=1#lab'),
              ' · ',link('Thorlabs drawing','https://media.thorlabs.com/globalassets/items/t/tr/tr2/tr2/0335-e0w.pdf'));
  panel.append(stud);
  if (catalog.models['wafer-0'].lead) {
    panel.append(el('h3','Fingertip contact with a connected cable'));
    panel.append(el('p','In the wafer room, the left Sharpa fingertips pushed the USB lead and withdrew. A bend joint in the loop moved 18.69 mm and the keyboard moved less than 0.001 mm. A second sweep shifted the keyboard 122.71 mm after settling. Both plugs stayed attached. The largest 50 ms mean load on a hand link was 3.25 N.'));
    const contact=el('p','This scripted run used joint targets and the wheeled base. Displacements are relative to a second run where the hand stopped above the desk. At the 20 recorded instants of fingertip contact, the rendered jacket and the simulated cable surface differed by at most 0.213 mm. ');
    contact.append(link('Watch the hand and lead','?trial=fab.bake_etch-0&mode=physics&source=lead#lab'),
      ' · ',link('Inspect fingertip contact in 3D','?trial=fab.bake_etch-0&mode=physics&source=lead&inspect=1&cue=278#lab'),
      ' · ',link('Replay code and measurements',catalog.release+'robot-usb.zip'));
    panel.append(contact);
  }
  panel.append(el('h3','Grip during travel'));
  panel.append(el('p','The Sharpa hand started with a posed grasp and the base moved sideways. At 1 s we varied the extra finger closure from 0% to 100% in steps of 5%. At full closure both samples travelled 246.7 mm. Removing the extra closure let the chip slip more than 3 mm after 60 ms and the wafer after 160 ms.'));
  panel.append(el('p','The smallest tested settings that held were 50% with the P-640-J tips on the chip and 60% with the 6WF paddle on the wafer. A hold required contact on both jaws, less than 1 mm of slip and less than 15° of tilt across at least 200 mm of travel. The slider replays each measured run. These settings apply to the two starting grasps in layout A.'));
  const grips=el('p',null,'links');
  for (const item of ['chip','wafer']) {
    grips.append(link('Replay '+item+' grip','?trial=tweezer.transfer-0&mode=physics&source='+item+'#lab'));
  }
  grips.append(link('Grip checks and data', catalog.release+'grip-checks.zip'));
  panel.append(grips);
  const hold=el('p','In a longer test, the original wafer grip tilted past 15° at 97.44 s and the wafer fell at 127.72 s. With the same finger targets and a pinch 35 mm nearer the working end of the paddle, the wafer stayed in the jaws for 180 s with at most 0.12 mm of slip. ');
  hold.append(link('Compare the two grips','?trial=tweezer.transfer-0&mode=physics&source=hold#lab'),
    ' · ',link('Long hold measurements',catalog.release+'prolonged-grips.zip'));
  panel.append(hold);
  panel.append(el('h3','Tweezer friction during screw mounting'));
  panel.append(el('p','The P-891 tips use a sliding friction coefficient of 0.28. The tapered steel just behind the tips inherits 0.82 from the handle. We replayed one recorded attempt per sample holder and layout with the taper-to-screw coefficient lowered to 0.28. Both coefficients are estimates. The robot repeated the same commands without adapting.'));
  const slips=el('p','M2 A and M3 B lost their grip during pickup. In M3 A, the screw reached the hole, then fell 47.51 mm off axis. In M2 B only the tips touched the screw, and it held the same 127 N clamp load after withdrawal. ');
  slips.append(link('Compare M3 releases in 3D','?trial=screw.large-0&mode=physics&source=taper#lab'),
    ' · ',link('Replay code and measurements',catalog.release+'taper-checks.zip'));
  panel.append(slips);
  if (catalog.tasks['fab.develop-0'].basketAttempt) {
    panel.append(el('h3','Chip support in the open basket'));
    panel.append(el('p','In a level Style 11 basket on the MSINK1 tray, the chip stayed supported for 60 s at each of four starting positions. We allowed 1 s to settle, then measured the force on the chip every millisecond. The chip, basket and tray remained free to move.'));
    const falls=el('p','Both robot replays show the basket tipping and the chip falling into the tray before immersion. Pause either clip to inspect a frame in 3D. ');
    falls.append(link('Chip development, attempt 4','?trial=fab.develop-0&mode=trial&source=basket&attempt=4#lab'),
      ' · ',link('After MLA exposure, attempt 3','?trial=fab.write_develop-0&mode=trial&source=basket&attempt=3#lab'));
    panel.append(falls);
  }
  if (catalog.models['chip-0'].jet && catalog.models['wafer-0'].jet) {
    panel.append(el('h3','Retention under nitrogen'));
    panel.append(el('p','A simulated jet aimed 24° below horizontal from 110 mm ejected the chip from the open Style 11 basket. It travelled up to 96.94 mm relative to the basket. The Style 2 slots limited that motion to 0.23 mm.'));
    panel.append(el('p','In the four-inch wafer dipper, the oblique jet shifted the wafer 3.05 mm. Contact was absent at four successive 10 ms checks, exceeding the 30 ms tolerance. The grader flagged unsecured drying at 50 ms. A vertical jet maintained support. The item-only test continued after each fault to show the motion and landing. A robot attempt ends when the fault occurs.'));
    const jets=el('p',null,'links');
    jets.append(link('Chip and two dippers','?trial=fab.develop-0&mode=physics&source=jet#lab'),
      link('Inspect the airborne chip in 3D','?trial=fab.develop-0&mode=physics&source=jet&inspect=1&cue=58#lab'),
      link('Wafer and two jet angles','?trial=fab.etch_rinse-0&mode=physics&source=jet#lab'),
      link('Jet checks and data',catalog.release+'nitrogen-checks.zip'));
    panel.append(jets);
  }
  panel.append(el('h3','Where the photoresist went'));
  panel.append(el('p','On attempt 4 the left little finger pressed the plunger with the dispenser still in its rack, 191 mm from the chip. That used 16.66 µL of the 25 µL stroke. Only 8.31 µL landed on the chip. The chuck reached 3,000 rpm, but the dose was below the 23 µL minimum.'));
  panel.append(el('p','The close-ups use the simulated plunger position, drop paths and spindle angle at 10 ms intervals. The bead on the chip illustrates the received volume at an assumed contact angle of 32°.'));
  const coater=el('p',null,'links');
  const replay='?trial=fab.coat_bake-0&mode=trial&source=motion&attempt=4&cue=';
  coater.append(link('Plunger in the rack',replay+'rack#lab'),
                link('Resist in flight',replay+'drop#lab'),
                link('Inside the coater',replay+'spin#lab'));
  panel.append(coater);
  $('mechanics').hidden=false;
}

function processResult(run) {
  const grades = run.attempts.map(a=>a.grade);
  if (run.task==='fab.coat_bake') {
    const most = Math.max(...grades.map(g=>g.resist_ul));
    if (most<23) return 'On attempts 2–7 the robot pressed the plunger with the dispenser still in its rack. The largest dose to reach the chip was '+
      format.format(most)+' µL. A qualifying spin required 23–27 µL.';
  }
  if (grades.every(g=>g.wet?.full_bath_s===0)) {
    const bath = run.task==='fab.etch_rinse' ? 'DI water' : 'developer';
    return 'All '+grades.length+' attempts recorded 0 s in the required 55–65 s '+bath+' bath.';
  }
}

// These positions, beaker fills and speeds come from the downloadable motion
// and observation records. Tie each note to its attempt and final clock.
function processAttempt(task, a) {
  const g = a.grade;
  switch (task+'/'+a.n+'/'+g.time_s) {
    case 'fab.bake_etch/3/577.9':
      return 'After a '+g.bake_s+' s bake and a '+g.etch_s+
        ' s etch, the wafer returned within 1.16 mm of the carrier center.';
    case 'fab.etch_rinse/8/311.56':
      return 'The robot brought the wafer back to its carrier after a '+g.etch_s+
        ' s etch. It left the 3 L beaker and 4-inch dipper on the rack and skipped nitrogen drying.';
    case 'fab.coat_bake/4/261.59':
      return 'The coater reached 3,000 rpm with '+g.resist_ul+
        ' µL on the chip. Venting the chuck ended the attempt before baking.';
    case 'fab.coat_bake/5/224.15':
      return 'The coater reached 3,000 rpm with '+g.resist_ul+
        ' µL on the chip. When the seal broke, the vacuum was still on and the gauge read −56.9 kPa.';
    case 'fab.develop/3/319.28':
      return 'The robot dropped the Style 11 basket with the chip inside on the way to the wet bench.';
    case 'fab.develop/4/432.18':
      return 'The Style 11 basket slipped off the right fingers. Its handle caught the rim of the DI beaker and the basket tipped sideways. The chip hit the tray between two 250 mL beakers at 338.863 s. '+
        'One held about 112 mL of developer and the other held '+Math.round(g.wet.di_ml)+' mL of DI water.';
    case 'fab.write_develop/3/277.639':
      return 'The exposed chip sat in the Style 11 basket at '+g.events_s.dipper_loaded+
        ' s. The right fingers and a tweezer tip lost contact with the handle. At 259.87 s the basket had tilted 43° from upright and the chip was unseated. It hit the tray at 259.917 s.';
    case 'fab.write_develop/10/371.64':
      return 'At timeout the chip was on the MLA150 stage after a '+g.exposure_s+
        ' s exposure. The 250 mL beaker held about 129 mL of developer. '+
        'The 100 mL beaker and Style 11 basket were empty.';
  }
}

export function outcome(task,run,attempt,mode,showReplay) {
  const box=$('verdict');
  box.replaceChildren();
  const heading=el('h3',mode==='items'?'Item reference':mode==='physics'?'Scored EOS-alpha trial':'EOS-alpha');
  box.append(heading);
  if (mode==='items') {
    heading.append(mark(task.grade.success));
    const message=task.room.startsWith('screw')?
      'Virtual fixtures grip the tools. The screw must engage and hold preload after withdrawal.':
      task.room.startsWith('tweezer')?
      'The demonstration positions the tools and closes the jaws. Contact forces determine whether the samples stay in the grip.':
      'Sample and tool transfers are staged. Instrument cycles and task checks run in simulation.';
    box.append(el('p',message));
  } else if (run?.complete) {
    heading.append(mark(run.success));
    const status = run.first ? 'Passed on the first attempt' :
      run.success ? 'Passed on attempt '+run.attempts.length : 'Reached the four-hour limit';
    box.append(el('p',status+' · '+format.format(run.calls)+' requests · '+wall(run.elapsed_s)+'.'));
    const process = run.task.startsWith('fab.');
    const summary = process && processResult(run);
    if (summary) box.append(el('p',summary));
    if (mode==='trial') {
      const a = attempt;
      const last = a.grade.milestones.at(-1);
      const featured = process && a.n===run.top ? ' (featured replay)' : '';
      box.append(el('p','Attempt '+a.n+' of '+run.attempts.length+featured+' · '+title(a.why)+(a.elapsed_s != null?' · '+wall(a.elapsed_s):'')+'.'));
      const note = process && processAttempt(run.task,a);
      if (note) box.append(el('p',note));
      else if (!a.grade.success) box.append(el('p',last?'Last credited event was “'+title(last)+'”.':'No milestones credited.'));
    } else {
      const button=el('button','View robot replay');
      button.onclick=showReplay;
      box.append(button);
    }
  } else box.append(el('p','Robot result pending. The item demo is available.'));
  const show=mode==='items'||(mode==='trial'&&attempt);
  $('numbers').hidden=!show;
  if (!show) return;
  measurements($('metrics'), task, mode==='items' ? task.grade : attempt.grade);
}

export function measurements(metrics, task, g) {
  metrics.replaceChildren();
  function add(label,value,unit='') {
    if (value == null) return;
    const text=typeof value==='number'?format.format(value):String(value);
    metrics.append(el('dt',label),el('dd',text+' '+unit));
  }
  add('Simulated time',g.time_s,'s');
  add('Base travel',g.distance_m,'m');
  if (g.peak_mean_N) add('Peak link load',Math.max(...Object.values(g.peak_mean_N)),'N');
  if (g.thread) {
    add('Required thread',g.thread);
    add('Required driver',drivers[task.task.split('.')[1]]);
    for (const [type,values] of Object.entries(g.lifted || {})) {
      const sizes = {screw:screws, driver:drivers}[type];
      add('Lifted '+(type==='tweezer'?'tweezers':type),values.map(k=>sizes?.[k]||k).join(', ') || 'None');
    }
    add('Turns driven',g.driven_turns);
    add('Turns to seat',g.turns_to_seat);
    add('Required torque',String(g.required_torque_Nm),'N·m');
    add('Peak torque',String(g.peak_torque_Nm),'N·m');
    add('Final preload',g.clamp_N,'N');
    if (g.post_bearing_N) add('Load on fork',g.post_bearing_N,'N');
  }
  for (const key of ['wafer','chip']) {
    const sample=g[key];
    if (!sample) continue;
    add(title(key)+' tool',sample.picked_with);
    add(title(key)+' clearance',sample.peak_clearance_mm,'mm');
    add(title(key)+' peak grip',sample.peak_grip_N,'N');
  }
  for (const [entry,label,unit] of [['bake_s','Bake','s'],['exposure_s','MLA exposure','s'],
      ['spin_s','Qualifying spin','s'],['resist_ul','Resist received','µL'],['etch_s','Etch','s']]) {
    const coating = task.task==='fab.coat_bake' && ['spin_s','resist_ul','bake_s'].includes(entry);
    if (g[entry]>0 || coating) add(label,g[entry],unit);
  }
  const w=g.wet;
  if (w) {
    if (w.selected) {
      add('Stock moved',w.selected.stock.join(', ')||'None');
      add('Beakers moved',w.selected.beakers_ml.map(x=>x+' mL').join(', ')||'None');
      add('Holders moved',w.selected.dippers.join(', ')||'None');
    }
    add('Continuous bath',w.full_bath_s,'s');
    add('Supported interval',w.immersion_s,'s');
    add('DI dispensed',w.di_ml,'mL');
    add('DI rinse',w.rinse_s,'s');
    add('Nitrogen',w.nitrogen_s,'s');
    if (w.peak_jet_N) add('Peak jet force',w.peak_jet_N,'N');
    add('Waste',w.waste_ml,'mL');
    add('Spilled',w.spill_ml,'mL');
  }
}
