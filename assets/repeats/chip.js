import {el, link} from '../furnished/report.js?v=2';

const variants = [
  ['default','Reference · 525 µm'], ['300','Chip · 300 µm'], ['725','Chip · 725 µm'],
  ['handle','Handle friction × 0.5'], ['tip','Tip friction × 0.5'], ['taper','Taper friction × 0.5'],
  ['softer','Spring rate −25%'], ['stiffer','Spring rate +25%']
];

function outcome(grade) {
  if (!grade) return '—';
  if (grade.success) return 'Both';
  if (grade.milestones.includes('chip_released')) return 'Chip';
  if (grade.milestones.includes('wafer_released')) return 'Wafer';
  return 'Neither';
}

export function chipChecks(data, continuous, scores, address, release) {
  const table = document.getElementById('chip-table');
  for (const [variant,label] of variants) {
    const row = table.insertRow();
    row.append(el('th',label));
    for (const key of ['0-4','1-2']) {
      const grade = data.sensitivity[key+'-'+variant]?.grade;
      const cell = row.insertCell();
      cell.textContent = outcome(grade);
      cell.className = grade?.success ? 'pass' : 'fail';
    }
  }
  if (continuous) document.getElementById('drop-heading').textContent = 'Chip drops in continuous trials';
  const list = document.getElementById('drop-links');
  const checks = continuous ? data.continuous : data.repeats;
  let attempts = 0, lifts = 0, lost = 0, outside = 0;
  for (const archive of Object.keys(checks).sort()) {
    const [task,seed,number,attempt] = archive.split('-');
    const key = task+'-'+seed;
    const run = continuous ? 1 : Number(number);
    if (!scores[key]?.some(r=>r.run===run && r.complete)) continue;
    attempts++;
    const check = checks[archive];
    lifts += check.lifts.length;
    lost += check.lifts.filter(lift=>lift.lost).length;
    const layout = seed==='0' ? 'A' : 'B';
    const session = continuous ? 'Layout '+layout : layout+' · Run '+run+' · Attempt '+attempt;
    for (const fall of check.falls) {
      if (!fall.while_raised) outside++;
      const time = Math.max(0,fall.start_s-.2).toFixed(3);
      const options = {attempt,t:time,follow:'chip',speed:'0.25'};
      if (continuous && key==='tweezer.transfer-0') options.angle='case-floor';
      const url = address(key,run,options)+'#panel';
      const item = el('li');
      const source = fall.while_raised ? 'during lift' : 'outside lift';
      item.append(link(session+' · '+fall.start_s+' s',url),
                  ' · '+fall.max_free_descent_mm+' mm '+source);
      list.append(item);
    }
  }
  const count = document.getElementById('drop-count');
  count.textContent = attempts ?
    attempts+' inspected pickup attempts · '+lost+' of '+lifts+' lifts included a drop. ' +
    outside+' additional drop'+(outside===1?'':'s')+' occurred outside a lift.' :
    'Awaiting pickup recordings.';
  const verified = ['tweezer.transfer-0','tweezer.transfer-1'].every(key =>
    checks[key+'-continuous-1'] && scores[key]?.[0]?.loads?.includes(1));
  const traces = document.getElementById('chip-traces');
  if (attempts && (!continuous || verified)) {
    traces.href = release+'chip-contact-checks.zip';
    traces.hidden = false;
  }
  return checks;
}
