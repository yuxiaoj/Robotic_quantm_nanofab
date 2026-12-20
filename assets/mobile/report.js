export const names = {
  'fab.etch_rinse': 'XETCH & DI rinse',
  'fab.bake_etch': 'Bake & etch',
  'fab.write_develop': 'Expose & develop',
  'fab.coat_bake': 'Spin coat & bake',
  'fab.develop': 'Develop a chip',
  'tweezer.transfer': 'Lift a wafer and a chip',
  'screw.small': 'Small sample holder',
  'screw.large': 'Large sample holder',
  'screw.post': 'Mount an optical post'
};

const labels = {
  on_hotplate: 'Sample on hotplate', chip_on_MLA: 'Chip on MLA150',
  box_opened: 'Box opened', matched: 'Both tools matched',
  water_immersion: 'DI soak complete', chamber_open: 'Chamber opened',
  returned: 'Sample returned', immersed: 'Timed immersion started',
  cabinet_opened: 'Chemical hood opened', rinsed: 'Rinsed in DI water',
  nitrogen_dried: 'Dried with nitrogen', dipper_loaded: 'Sample seated in dipper',
  unloaded: 'Wafer unloaded',
  screw_lifted: 'Matching screw lifted', driver_lifted: 'Matching driver lifted',
  opposed_tip_contact: 'Screw gripped', opposed_jaw_contact: 'Screw gripped between tapers',
  delivered_with_tweezers: 'Screw at mounting hole',
  matching_driver_inserted: 'Driver in socket', preload_held_after_withdrawal: 'Preload retained',
  force_limit: '35 N load limit', robot_contact_with_sample: 'Robot touched silicon',
  wall_limit: '4 h elapsed', reset: 'Reset', success: 'Goal complete',
  turn_ended: 'Agent ended turn', agent_reset: 'Agent requested reset',
  simulator_reset:'Numerical reset',
  invalid_screw_contact:'Unresolved screw contact',
  invalid_coater_contact:'Unresolved lid contact',
  invalid_wafer_contact:'Unresolved wafer contact',
  spill_limit: 'Spill limit',
  lost_resist_seal: 'Vacuum lost after dosing',
  unrestrained_nitrogen_drying: 'Nitrogen on an unsecured sample',
  drying_before_rinse: 'Nitrogen before rinse', overdeveloped: 'Over 65 s in developer',
  infrastructure: 'Interrupted', running: 'In progress'
};
export function title(key) {
  return labels[key] || key[0].toUpperCase()+key.slice(1).replaceAll('_', ' ');
}

export function el(tag, text, classes) {
  const node = document.createElement(tag);
  if (text != null) node.textContent = text;
  if (classes) node.className = classes;
  return node;
}

const get = id => document.getElementById(id);
const release = 'https://github.com/yuxiaoj/Robotic_quantm_nanofab/releases/download/mobile-lab-v1/';
export function revised(entry) {
  return entry.task.startsWith('screw.') || entry.task.startsWith('fab.');
}
const letter = seed => seed ? 'B' : 'A';
function time(seconds) {
  const s=Math.round(seconds);
  if (s<3600) return Math.floor(s/60)+'m '+s%60+'s';
  return Math.floor(s/3600)+'h '+Math.floor(s%3600/60)+'m';
}
const source = (label, href) => Object.assign(el('a',label), {href});

function list(node, rows) {
  node.replaceChildren();
  for (const [label,value] of rows) {
    node.append(el('dt',label),el('dd',value));
  }
}

function table(headings, rows) {
  const grid = el('table');
  const row = grid.createTHead().insertRow();
  for (const heading of headings) row.append(el('th',heading));
  const body = grid.createTBody();
  for (const values of rows) {
    const tr = body.insertRow();
    for (const value of values) tr.insertCell().append(value);
  }
  return grid;
}

function sheet(parent, name) {
  const details = el('details');
  details.append(el('summary',name));
  parent.append(details);
  return details;
}

function sheetTable(parent, headings, rows) {
  const wrap = el('div',null,'scroll');
  wrap.append(table(headings,rows));
  parent.append(wrap);
}

function measures(g) {
  const rows = [];
  for (const [key,label,unit] of [
    ['exposure_s','MLA150 exposure','s'], ['etch_s','XETCH cycle','s'],
    ['resist_ul','Resist deposited','µL'], ['spin_s','Spin at speed','s'],
    ['bake_s','Bake in range','s']
  ]) {
    if (g[key] > 0) rows.push([label,g[key]+' '+unit]);
  }
  for (const key of ['chip','wafer']) {
    const sample = g[key];
    if (!sample) continue;
    if (sample.picked_with) rows.push([title(key)+' strongest grip', sample.picked_with]);
    rows.push([title(key)+' peak clearance', sample.peak_clearance_mm+' mm']);
  }
  if (g.thread) {
    const screw = {small:'M2',large:'M3',post:'¼-20'};
    const bit = {small:'1.5 mm',large:'2.5 mm',post:'3/16″'};
    const jaws = {steel:'P-891',soft:'P-640-J',flat:'P-645-S'};
    if (g.lifted.screw.length) rows.push(['Screws lifted',g.lifted.screw.map(k=>screw[k]).join(', ')]);
    if (g.lifted.driver.length) rows.push(['Drivers lifted',g.lifted.driver.map(k=>bit[k]).join(', ')]);
    if (g.tweezer_grip) rows.push(['Screw gripped with',jaws[g.tweezer_grip]]);
    rows.push(['Thread', g.thread], ['Hex size',g.tool_flats_mm+' mm'],
              ['Turns at end',g.turns+' / '+g.turns_to_seat],
              ['Peak / target torque',g.peak_torque_Nm+' / '+g.required_torque_Nm+' N·m'],
              ['Load at end',g.clamp_N+' N']);
    if (g.post_bearing_N) rows.push(['Fork load',g.post_bearing_N+' N']);
  }
  if (g.ccd_retries != null) rows.push(['Collision checks repeated',g.ccd_retries]);
  if (g.wet?.selected) {
    const w = g.wet;
    const picked = w.selected;
    if (picked.stock.length) rows.push(['Bottles moved',picked.stock.join(', ')]);
    if (picked.beakers_ml.length) rows.push(['Beakers moved',picked.beakers_ml.join(', ')+' mL']);
    if (picked.dippers.length) rows.push(['Dippers moved',picked.dippers.join(', ')]);
    for (const [stage,selection] of Object.entries(w.tools)) {
      const cup = selection.beaker_ml ? selection.beaker_ml+' mL · ' : '';
      rows.push([title(stage)+' tools',cup+selection.dipper]);
    }
    if (w.developer_fraction) rows.push(['Developer in bath',(100*w.developer_fraction).toFixed(2)+'%']);
    if (w.di_ml) rows.push(['DI dispensed',w.di_ml+' mL']);
    rows.push(['Longest supported immersion',w.immersion_s+' s']);
    if (w.rinse_s) rows.push(['Supported DI rinse',w.rinse_s+' s']);
    rows.push(['Nitrogen',w.nitrogen_s+' s']);
    if (w.peak_jet_N) rows.push(['Peak nitrogen force',w.peak_jet_N+' N']);
    if (w.film_ul) rows.push(['Liquid left on sample',w.film_ul+' µL']);
    rows.push(['Waste',w.waste_ml+' mL'],['Spill',w.spill_ml+' mL']);
  }
  return rows;
}

function decision(pass) {
  if (pass == null) return 'Pending';
  return pass ? 'Pass' : 'Incomplete';
}

export function side(key, entry, trial, attempt) {
  get('goal').textContent = entry.goal;
  get('prompt').href = './mobile/data/'+(entry.prompt || entry.task)+'.txt';
  get('schema').href = './mobile/data/control.json';
  const links = get('files');
  const original = revised(entry) && !key.endsWith('-checked');
  const wetV4=key.endsWith('-checked') && entry.task.endsWith('develop');
  let runner = wetV4?'v4':'v3';
  if (entry.room==='wafer-0') runner='v5';
  if (original || !revised(entry)) runner='v1';
  const python=runner==='v1'?'mobile-lab-python.zip':'mobile-lab-python-'+runner+'.zip';
  const model=wetV4?'chip-0-v4':entry.room;
  links.replaceChildren(source('Trial simulator '+runner,release+python),
                        source('MuJoCo',release+model+'.zip'),
                        source('Blender',release+entry.room+'.blend'));
  const process = entry.task.startsWith('fab.');
  get('method').textContent = process
    ? 'This check places tools and samples at the stations and advances the instrument, contact and fluid models. Transfers are staged.'
    : 'Guided fixtures move the tool handles. The contacts, free workpieces and final condition are simulated.';
  list(get('readings'),[['Item check',decision(entry.grade.success)],...measures(entry.grade)]);
  const panel = get('outcome');
  panel.replaceChildren(el('h3','EOS-alpha trial'));
  if (original) panel.append(el('p','Comparison only. This run predates the contact corrections.','small'));
  if (!trial) {
    panel.append(el('p','Robot evaluation in progress. Each trial has four hours.'));
    return;
  }
  if (trial.complete) links.append(source('Trial data',release+'trial-'+key+'.zip'));
  const rows = el('dl');
  list(rows,[['First attempt',decision(trial.first)],['Within 4 hours',decision(trial.success)],
             ['Attempts',trial.attempts.length],['Elapsed time',time(trial.elapsed_s)],
             ['Robot requests',trial.calls],['Motion & camera commands',trial.moves]]);
  panel.append(rows);
  const summary = sheet(panel,'Attempt '+attempt.n+' · '+title(attempt.why));
  const g = attempt.grade;
  const readings = el('dl');
  const state=[['Scene time',g.time_s+' s'],['Base travel',g.distance_m+' m'],
                 ['Largest link load, 50 ms',Math.max(...Object.values(g.peak_mean_N)).toFixed(2)+' N'],
                 ...measures(g)];
  if (attempt.max_turns) state.push(['Most turns observed',attempt.max_turns]);
  if (g.failure==='force_limit') {
    const link=Object.keys(g.peak_mean_N).find(k=>g.peak_mean_N[k]>35);
    if (link) state.push(['Overloaded link',g.peak_link[link]]);
  }
  list(readings,state);
  summary.append(readings);
  const message = attempt.events.length ? attempt.events.map(x=>title(x.name)).join(' · ') : 'No graded milestone reached.';
  panel.append(el('p',message,'small'));
  if (attempt.note) panel.append(el('p',attempt.note,'small'));
  if (original && g.wet?.spill_ml>=0.25 && entry.task.endsWith('develop')) {
    panel.append(el('p','This attempt exceeded the 0.25 mL spill threshold. The simulator has no wiping action, so the cleanup condition could only be restored by a reset.','small'));
  }
  if (key==='tweezer.transfer-0' && g.success) {
    panel.append(el('p','EOS-alpha picked up the chip with the Ideal-tek 710.CF. It lifted the wafer with the 710.CF in its right hand and a PELCO 6WF paddle at the opposite edge in its left hand. The grader records only the stronger opposing grip.','small'));
  } else if (key==='tweezer.transfer-1' && g.success) {
    panel.append(el('p','EOS-alpha used the narrower Ideal-tek 709.CF for the chip. It lifted and released the wafer with the PELCO 6WF paddle alone.','small'));
  } else if (key==='screw.post-1-checked' && g.success) {
    panel.append(el('p','EOS-alpha started the ¼-20 screw by hand and drove back to the rack for the 3/16-inch driver. Its left hand steadied the tool during regrips. After withdrawal, the clamp held 170.25 N and the fork pressed down on the pedestal with 66.63 N. Replay reproduced all 39 observations with zero collision retries.','small'));
  } else if (key==='screw.post-0-checked' && g.success) {
    panel.append(el('p','EOS-alpha carried the ¼-20 screw in its left hand and the matching 3/16-inch driver in its right hand on one trip. After withdrawal, the clamp held 111.49 N and the fork pressed down on the pedestal with 43.89 N. Replay reproduced all 192 observations with three collision retries.','small'));
  } else if (key==='screw.large-0-checked' && attempt.n===2) {
    panel.append(el('p','Replay shows both tapered steel jaws holding the M3 screw behind the tips throughout the drive. The tip-only contact check missed this delivery. The screw seated in 10.017 turns, but peak estimated torque reached only 0.0454 N·m of the required 0.0550 N·m.','small'));
  } else if (key==='screw.large-0-checked' && attempt.n===4) {
    panel.append(el('p','Replay confirmed delivery with both tapered jaws. The driver cleared the screw before the grader registered tightening with the bit engaged. EOS-alpha reinserted the bit, earned tightening credit and released the handle. At the deadline the screw held 225.52 N, with the bit still 1.54 mm deep in the socket.','small'));
  } else if (key==='screw.small-1-checked' && attempt.n===1) {
    panel.append(el('p','The M2 screw seated. Peak estimated torque reached 0.0116 N·m of the 0.0150 N·m target. The bit was still in the socket when time expired.','small'));
  } else if (key==='fab.bake_etch-0-checked' && g.success) {
    panel.append(el('p','The wafer spent '+g.bake_s+' s at 90 ± 2 °C. After the 30 s XETCH cycle, EOS-alpha unloaded the wafer with a paddle and released it on its original carrier. The base travelled '+g.distance_m.toFixed(2)+' m.','small'));
  } else if (key==='fab.etch_rinse-0-checked' && attempt.n===2) {
    panel.append(el('p','After unloading XETCH, EOS-alpha chose a 3 L beaker and the 4-inch dipper, dispensed 2.55 L of DI water at MSINK18 and immersed the wafer for 60.21 s. As the base moved, the left wrist camera struck a splash guard. The dipper slipped 3 ms later. Contact with a second guard exceeded the load limit at 35.27 N averaged over 50 ms.','small'));
  } else if (key==='fab.etch_rinse-0-checked' && attempt.n===4) {
    panel.append(el('p','After etching, EOS-alpha immersed the wafer in DI water for 57.89 s at MSINK18 and set the loaded dipper on the deck. Its left fingers moved the nitrogen gun 27.7 mm along the deck. When time expired, the valve was still closed and the wafer was wet in the dipper.','small'));
  } else if (key==='fab.write_develop-0-checked' && attempt.n===1) {
    panel.append(el('p','EOS-alpha completed the 10 s exposure and carried the chip from the MLA150 to the wet rack. The chip slipped out of the tweezers at 417.3 s. The right arm hit the wet-bench sidewall at 36.20 N averaged over 50 ms. Development was incomplete.','small'));
  } else if (key==='fab.coat_bake-0-checked' && [3,9].includes(attempt.n)) {
    const why=attempt.n===3?'The dispenser fell onto the coater bowl.':'The vacuum button was pressed twice and the chip lost suction.';
    panel.append(el('p',why+' The chip received '+g.resist_ul+' µL of resist. The spin and bake remained incomplete.','small'));
  } else if (key==='fab.develop-0-checked' && attempt.n===2) {
    panel.append(el('p','The chip spent 62.86 s under undiluted developer in a 250 mL beaker. When the Style 11 handle slipped, the basket dropped 14 mm. It lost contact with the chip for 68 ms. The timer allows a 30 ms gap and recorded 45.92 s as the longest supported interval.','small'));
    panel.append(el('p','The chip then spent 12.02 s under DI water in a 100 mL beaker. The attempt ended when EOS-alpha applied nitrogen with the chip still in the loose basket. Style 2 was required for drying.','small'));
  } else if (key==='fab.develop-0-checked' && attempt.n===4) {
    panel.append(el('p','EOS-alpha selected developer, a 250 mL beaker, a 100 mL DI beaker and the Style 11 basket. The chip was fully submerged in developer for 62.74 s and in DI water for 14.89 s. The right thumb pressed the underside of the basket at 35.22 N averaged over 50 ms. Drying, cleanup and return were incomplete.','small'));
    panel.append(el('p','The recorded timer credited 55.23 s of continuous support and marked the chip developed. When the basket slipped and the chip settled again, the timer treated the same bath as a new one and erased rinse eligibility. Replaying these commands in version 6 earned both development and rinse credit.','small'));
  }
  if (trial.recovery) panel.append(el('p',recoveryDetails(trial),'small'));
}

function recoveryDetails(trial) {
  const r=trial.recovery;
  return names[trial.task]+' · Layout '+letter(trial.seed)+' · Attempt '+r.attempt+
    '. An unstable acceleration interrupted MuJoCo. Recovery took '+time(r.pause_s)+
    ' of the four-hour allowance. A fresh EOS-alpha session resumed at '+r.scene_time+
    ' scene seconds with the verified robot state and restored planner memory.';
}

function cleanroomResults(node, results) {
  const develop = results['fab.develop-0'];
  const expose = results['fab.write_develop-0'];
  if (!develop?.complete || !expose?.complete) return;
  node.append(el('h3','Cleanroom workflows'));
  const progress = [
    ['Bake & etch','The robot completed the bake, etch and return on attempt 3. It drove 20.77 m.'],
    ['XETCH & DI rinse','The robot etched the wafer and completed DI soaks on attempts 2 and 4. On the last attempt it drove 31.46 m and set the loaded dipper down. Drying and return remained incomplete.'],
    ['Expose & develop','Five of seven attempts completed the MLA150 exposure. On attempt 1 the chip reached the wet rack and slipped from the tweezers.'],
    ['Develop a chip','All four attempts that moved stock chose developer. Each selected 250 mL and 100 mL beakers and a Style 11 basket. None selected the retaining Style 2 dipper for drying.'],
    ['Spin coat & bake','Four of ten attempts deposited the target dose. Three lost the vacuum seal. In the fourth, the dispenser fell into the bowl. None completed the spin or bake.']
  ];
  sheetTable(node,['Goal','Observed progress'],progress);
}

function physicalSelections(catalog,results) {
  const node = get('selection');
  const vision = catalog.vision.rows;
  const count = vision.filter(row=>row.grade.both).length;
  node.append(el('h3','Screw and driver selection'),
    el('p','EOS-alpha identified both parts in '+count+' of '+vision.length+
    ' image-only tests. Each fresh session received seven unlabelled views with field widths and submitted one choice per part. The physical tests start from a single robot pose and grade installation.'));
  if (vision.every(v=>results[v.task+'-'+v.seed]?.complete)) {
    node.append(el('p','In all six robot trials, the first lifts matched the target and EOS-alpha inserted the correct driver. Both optical posts passed. On the sample holders, M2 layout B seated below the torque threshold. M3 layout A tightened but ended with the bit in the socket. The other two screws stopped short of seating.'));
  }
  const rows = vision.map(row => {
    const id = row.task+'-'+row.seed;
    const result = results[id];
    const target = row.task.split('.')[1];
    const pair = result?.attempts.some(a => ['screw','driver'].every(k=>a.grade.lifted[k].includes(target)));
    const inserted = result?.attempts.some(a=>a.grade.milestones.includes('matching_driver_inserted'));
    const first = part => result?.attempts.find(a=>a.grade.lifted[part].length)?.grade.lifted[part][0];
    const picks = ['screw','driver'].filter(part=>first(part)===target);
    const match = !result?'Pending':picks.length===2?'Both':picks.length?title(picks[0]):'Neither';
    return [names[row.task],letter(row.seed),row.answer.screw,row.answer.driver,
            match,!result?'Pending':pair?'Yes':'No',!result?'Pending':inserted?'Yes':'No',decision(result?.success)];
  });
  sheetTable(node,['Target','Layout','Photo screw','Photo driver','First lifts matched','Both lifted','Bit inserted','Installed'],rows);
  node.append(el('p','First lifts compares the first screw and first driver raised more than 12 mm across the trial. Both lifted requires raising the matching pair in the same attempt. Bit inserted requires the correct socket depth, angle and hex orientation.','small'));
  for (const seed of [0,1]) {
    const id = 'layout-'+seed;
    const detail = sheet(node,'Images given to EOS-alpha · Layout '+letter(seed));
    const folder = './mobile/vision/'+id+'/';
    const images = el('div',null,'photos');
    for (const v of catalog.vision[id]) {
      const a = source(v.title+' · '+v.center_width_mm+' mm',folder+v.image);
      a.prepend(Object.assign(el('img'), {src:a.href,alt:v.title,loading:'lazy'}));
      images.append(a);
    }
    detail.append(source('Exact selection prompts',folder+'prompts.json'),images);
  }
}

export function scores(catalog,results,open) {
  const cases=Object.entries(catalog.cases);
  const primary = {};
  for (const [key,t] of cases) {
    primary[key]=results[revised(t)?key+'-checked':key];
  }
  const done = Object.values(primary).filter(t=>t?.complete);
  for (const [label,n] of [
    ['Passed on first attempt',done.filter(t=>t.first).length],
    ['Passed within 4 hours',done.filter(t=>t.success).length]
  ]) {
    const block = el('div');
    block.append(el('strong',done.length?n+' / '+done.length:'Pending'),el('span',label));
    get('totals').append(block);
  }
  get('protocol').textContent =
    'Nine goals have 13 trials. The four tool goals use two layouts each. EOS-alpha controls both arms, hands and wheels in an isolated session. Requests are unlimited. The four-hour wall clock includes planning and retries. Scene time advances only during requested motion and holds. An ordinary reset restores the same scene and preserves the session and planner memory.';
  if (done.length<13) get('protocol').prepend('Interim results. '+done.length+' of 13 trials have finished. ');
  const headers=['Task','Layout','First attempt','Within 4 h','Resets','Requests','Wall time','Featured attempt'];
  function row(key,t,series='checked') {
    const trial = series==='checked'?primary[key]:results[key];
    const param = series==='original'?'&run=original':'';
    const link = source(names[t.task], '?trial='+key+param+'&view=robot#review');
    link.onclick = e => {
      if (e.ctrlKey || e.metaKey || e.shiftKey) return;
      e.preventDefault();
      open(key,series);
      get('review').scrollIntoView();
    };
    const target = el('div');
    target.append(link);
    const film=revised(t) && series==='checked' ? t.checked?.film : t.film;
    if (film) {
      const watch=source('Film · attempt '+film.attempt,'?view=highlights&trial='+key+param+'#review');
      watch.className='film-link';
      watch.onclick=e=>{
        if (e.ctrlKey || e.metaKey || e.shiftKey) return;
        e.preventDefault();
        open(key,series,'highlights');
        get('review').scrollIntoView();
        get('film').play().catch(()=>{});
      };
      target.append(watch);
    }
    const layout = t.task.startsWith('fab.') ? '—' : letter(t.seed);
    if (!trial) return [target,layout,'Pending','Pending','—','—','—','—'];
    const best = trial.attempts[trial.top-1];
    const first = trial.attempts[0];
    const progress = title(best.highlight || best.why);
    const result = el('strong',decision(trial.success),trial.success ? 'pass' : 'fail');
    return [target,layout,first.why==='success'?'Pass':title(first.why),result,trial.attempts.length-1,
            trial.calls,time(trial.elapsed_s),'#'+best.n+' · '+progress];
  }
  get('scoresTable').replaceChildren(table(headers,cases.map(([key,t])=>row(key,t))));
  get('scoresTable').after(el('p','A pass requires the entire goal in one attempt. Requests include depth queries and planner calls. The featured replay shows the furthest graded stage. Select any attempt to see its camera views, motion and reset reason. The agent can request a reset or trigger one by ending an unfinished turn.','small'));
  const section = get('selection');
  section.append(el('p','The six assembly trials and five fabrication trials use corrected contacts. Each rerun started with a fresh EOS-alpha session and four-hour clock.'));
  const old=sheet(section,'Earlier trials and collision corrections');
  old.append(el('p','The original evaluation passed 1 of 13 trials on the first attempt and 4 of 13 within four hours. The two pickup results carry through to the current totals. The other eleven runs are available below for comparison.'));
  old.append(el('p','MuJoCo occasionally reported impossible screw penetration at the mounting hole. The resulting impulse could throw the screw. In spin-coater attempts 1, 6, 7 and 8, a spurious 54 mm lid overlap triggered the load limit.'));
  old.append(el('p','Before solving contact forces, the simulator checks the coater rim and screws near their target holes for overlap beyond a geometric bound. It repeats suspect checks at up to three tighter tolerances. An unresolved contact or numerical instability resets the attempt. The clock keeps running. Two preliminary sets of assembly runs stopped during validation and are excluded from scoring.'));
  old.append(el('p','In the earlier development trial the chip bounced out of a nearly stationary Style 11 basket on attempt 8. Version 4 gives that contact more compliance while retaining 0.10 sliding friction. Both development goals now state the existing 0.25 mL spill limit. Exceeding it had made cleanup impossible. Reaching it now ends the attempt immediately.'));
  old.append(el('p','On bake-and-etch attempt 2, a false 4.55 mm overlap with locating pin 3 launched the wafer. The height check incorrectly marked it as unloaded. Version 5 requires tool contact during lift from the open chamber. A collision retry reduced peak wafer speed from 63.02 m/s to 0.019 m/s in that motion.'));
  if (results['screw.small-1']?.success) {
    old.append(el('p','The original M2 trial on layout B passed on attempt 3. At 55.468 s the screw had cleared the holder by 0.34 µm, yet the collision check reported 1.318 mm of overlap. Replaying the same commands in v3 left the screw unfastened with zero clamp load.'));
  }
  if (results['fab.coat_bake-0']?.success) {
    old.append(el('p','The original coat-and-bake trial passed on attempt 10. A false contact propelled the lid upward at 4.34 m/s. With corrected contacts, the recorded alignment commands left the chip 11 mm off the vacuum port. The new trial lets EOS-alpha plan from fresh observations.'));
  }
  sheetTable(old,headers,cases.filter(([,t])=>revised(t)).map(([key,t])=>row(key,t,'original')));
  for (const t of Object.values(results).filter(t=>t.recovery)) {
    old.append(el('p',recoveryDetails(t),'small'));
  }
  cleanroomResults(section,primary);
  physicalSelections(catalog,primary);
}

export function hardware({wet,tools,screws,friction,access}) {
  const node = get('equipment');
  const current=el('p');
  current.append(source('Download Python simulator v6 · All nine goals',release+'mobile-lab-python-v6.zip'));
  node.append(current);
  const changes=sheet(node,'Grading updates after the robot trials');
  changes.append(
    el('p','Each replay links to the simulator used for its EOS-alpha trial. Version 6 includes two later grading corrections. We tested them by replaying the recorded commands.'),
    el('p','For screw delivery, both jaws of the same tweezers must press in opposing directions. Version 6 accepts contact along either gripping taper as well as the tips. The M3 screw on layout A earned delivery credit on attempts 2 and 4. All 1,422 observations in six replays matched the recorded positions and velocities.'),
    el('p','In version 6, full immersion must last 55–65 s in a single bath with at least 55 s of continuous dipper support. When the sample slips and settles again under liquid, the timer retains the longest supported interval. The standalone development trial earned rinse credit on attempt 4. Two chip and two wafer replays matched all 511 recorded positions and velocities. Across the ten replays, every full-goal decision agreed with the scored trial.')
  );
  const rules = sheet(node,'Wheeled robot & grading');
  rules.append(
    el('p','The YAM-7 Duo has two 7-axis arms, two 22-joint Sharpa hands and four driven, steerable wheels. It receives calibrated mast and wrist RGB and depth views, proprioception, simulated touch and instrument readouts. The agent can script perception and joint-space motion with robot kinematics and generic inverse kinematics. Task-specific motion commands and scene coordinates are excluded.'),
    el('p','Each physics tick lasts 1 ms. Direct robot contact with silicon or a compressive load above 35 N on one robot link averaged over 50 ms ends the attempt. Drops, cross-threading and invalid process conditions can also end an attempt.'),
    el('p','The fabrication rooms use 10 mm square chips and 100 mm wafers. The pickup bench uses a 5 mm square chip and a 150 mm wafer. For XETCH and MLA150, cycle completion is a proxy for processing the sample. Grading uses panel inputs, interlocks, sample position and elapsed time. Etch depth, pattern quality and wafer damage are outside the model.')
  );
  const wash = sheet(node,'Wet benches, glassware & chemical storage');
  wash.append(el('p',wet.physics));
  for (const x of wet.hardware) {
    wash.append(el('h3',x.name),el('p',x.description),el('p',x.dimensions));
    if (x.sizes) {
      sheetTable(wash,['Capacity','Quantity','Bore × diameter × height (mm)'],
        x.sizes.map(s=>[source(s.ml+' mL',s.url),s.quantity||1,s.mm.join(' × ')]));
    }
    wash.append(el('p',x.assumptions,'small'));
    if (x.links) {
      const links = el('p',null,'links small');
      x.links.forEach((url,i)=>links.append(source('Specification '+(i+1),url)));
      wash.append(links);
    }
  }
  const gas = sheet(node,'Nitrogen jet & dipper retention');
  gas.append(el('p',wet.checks.nitrogen.method));
  gas.append(el('p','A timed bath requires continuous immersion and support by a suitable dipper. The timer tolerates up to 30 ms of lost contact while the sample still fits. Rinse credit requires completing the timed bath. A jet hitting a wet chip outside the slots or a wet wafer outside the wafer dipper ends the attempt.'));
  sheetTable(gas,['Sample','Dipper','Peak motion','Peak rise','Peak force','Retained'],
    wet.checks.nitrogen.rows.map(x=>[x.sample,x.dipper,x.max_motion_mm+' mm',x.max_rise_mm+' mm',
                                   x.peak_force_N+' N',x.retained?'Yes':'No']));
  gas.append(el('p',wet.checks.valves+' '+wet.checks.stopper));
  const t = sheet(node,'Tweezer geometry & grip checks');
  sheetTable(t,['Tool','Material','Length','Tip width','Mass','Tip friction μ','Spring (N·m/rad)'],
    tools.tools.map(x=>[source(x.model,x.url),x.material,x.length_mm+' mm',x.tip_width_mm+' mm',
                        x.mass_g+' g',x.tip_mu,x.hinge_stiffness_Nm_rad]));
  for (const line of tools.assumptions) t.append(el('p',line));
  sheetTable(t,['Sample','Grip','Base travel','Maximum slip','Outcome'],
    tools.carry.map(x=>[title(x.sample),x.weak?'Weak':'Firm',x.travel_mm+' mm',x.drift_mm+' mm',
                        x.carried?'Held':'Slipped']));
  const contacts=sheet(node,'Sliding friction between contacting surfaces');
  contacts.append(el('p','These coefficients come from loaded MuJoCo contacts. A higher-priority surface sets the value. At equal priority, MuJoCo takes the larger coefficient. The assumed values and spring constants are estimates for the physical hardware.'));
  sheetTable(contacts,['Contact','Effective μ','Measurement'],
    friction.map(x=>[x.name,Array.isArray(x.mu)?x.mu.join('–'):x.mu,x.method]));
  const handling=sheet(node,'Jaw clearance & wafer access');
  handling.append(el('p',access.method),el('p',access.dipper),
    el('p','The simulated hold-down force peaked at '+access.stem_peak_N.toFixed(1)+
      ' N. Wafer damage is outside the rigid-body model.'));
  const stations={mla:'MLA150',etch:'XETCH',spin:'Spin coater',plate:'Hotplate',dipper:'4-inch dipper',
                  basket:'Style 11',slots:'Style 2'};
  sheetTable(handling,['Sample','Station','Lift (mm)','Return error (mm)'],
    ['chip','wafer'].flatMap(k=>access[k].map(x=>[title(k),stations[x.seat] || (k==='chip'?'Box':'Carrier'),
      x.lift_mm,x.return_error_mm])));
  handling.append(el('p',access.robot_method),el('p',access.dual_trace.method));
  const mount = sheet(node,'Sample holders, optical post & fasteners');
  mount.append(el('p','Dimensions are in millimetres unless specified.'),el('p',screws.sample_holders.construction));
  sheetTable(mount,['Target','Thread','Length','Head Ø','Hex size','Turns to seat','Torque (N·m)'],
    screws.screws.map(x=>[names[x.task],x.thread,x.length,x.head_diameter,x.socket_AF,x.turns_to_seat,x.minimum_torque_Nm]));
  mount.append(el('p',screws.physics),el('p',screws.drivers.construction+' '+screws.drivers.model_choices));
  const links = el('p',null,'links small');
  links.append(source('Metric screws',screws.standards.metric),source('Thorlabs fastener',screws.standards.imperial),
               source('Driver dimensions',screws.drivers.source));
  mount.append(links,el('h3','Optical assembly'));
  sheetTable(mount,['Drawing','Part and dimensions'],['TR2','PH2E','CF125'].map(k=>{
    const obj = screws.optical_mount[k];
    return [source(k,obj.drawing),obj.part];
  }));
  mount.append(el('p',screws.optical_mount.model_choices),el('p',screws.table.construction+' '+screws.table.model_choices));
  const ref = el('p');
  ref.append(source('Newport table dimensions',screws.table.source));
  mount.append(ref);
}
