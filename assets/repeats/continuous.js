export const probe = {task:'probe.measure', name:'Measure NiCr resistivity', room:'probe', seed:0};
export const continuousTitle = 'Continuous trials · no resets';
export const continuousProtocol = 'Each of the 13 furnished mobile lab layouts and the probe station had an earlier failed attempt. ' +
  'EOS-alpha Ultra ran each once in a fresh sandbox with four hours, unlimited requests and no hints from earlier runs. ' +
  'After a fault, queued motion stopped and the robot kept working from the same state. ' +
  'The grader counts a goal reached with zero recorded faults as a clean pass and a goal reached after a fault as a recovery. ' +
  'An in-box slip can go unflagged. Irreversible process errors disqualify the trial.';

export function trialURL(key,replay=false) {
  if (key===probe.task+'-0') return 'probe.html?study=continuous&view='+(replay ? 'trial' : 'photos');
  return 'repeats.html?study=continuous&trial='+key+(replay ? '&run=1' : '');
}

export function failureLabel(run) {
  if (run?.physics_stalled) return 'Physics stalled';
  if (run?.faults?.some(f=>f.name==='overdeveloped')) return 'Overdeveloped';
}

export function faultCount(run, showUnit = false) {
  if (!run?.complete) return '—';
  const n = run.faults.length;
  if (run.physics_stalled) {
    const warnings = run.faults.filter(f=>f.name==='numerical_interruption').length;
    const alarms = n-warnings;
    return alarms+' force alarm'+(alarms===1?'':'s')+' + '+warnings+' solver warnings';
  }
  return showUnit ? n+' fault'+(n===1?'':'s') : n;
}

export function recovery(runs) {
  if (!runs.some(run=>run?.complete)) return 'Awaiting results.';
  const faulted = runs.filter(run=>run?.complete && run.faults?.length);
  if (!faulted.length) return 'No faults in completed trials.';
  const recovered = faulted.filter(run=>run.recovered).length;
  return 'Recovery rate among trials with faults · '+recovered+'/'+faulted.length;
}

export function screwNote(key, run, grade) {
  if (!key.startsWith('screw.')) return;
  const {turns, turns_to_seat, driven_turns, torque_Nm, clamp_N} = grade;
  if (key==='screw.post-0' && grade.time_s===1118.85) {
    return 'The screw and driver rotated together about 6.93 turns before the simulator registered thread engagement. ' +
      'At the first engaged reading (777.14 s), thread depth already corresponded to 5.679 turns, just past the seat at 5.669. ' +
      'At 985.04 s, with the driver 110 mm clear, the clamp held 517.14 N (0.6568 N·m). ' +
      'The grader counted only 0.027 driver turns since engagement. It requires one full turn.';
  }
  if (run.success) {
    const start = key==='screw.large-1' && grade.time_s===1156.61 ?
      'The screw and driver rotated together about 8.8 turns before the simulator registered thread engagement. ' +
      'At the first engaged reading (830.78 s), thread depth already corresponded to 5.956 of the 10 turns needed to seat the screw. ' :
      'The screw seated after '+turns_to_seat+' turns. ';
    return start+'The grader credited '+driven_turns+' driver turns after engagement. ' +
      'After tool withdrawal, the clamp held for 0.20 s with a final preload of '+clamp_N+' N ('+torque_Nm+' N·m).';
  }
  if (run.reason==='wall_limit' && grade.thread_engaged && clamp_N===0 && !grade.keyed) {
    return 'The robot selected the matching screw and driver on the first lift of each. ' +
      'At the deadline the driver was out of the socket. The screw had advanced '+turns+' of the '+turns_to_seat+
      ' turns needed to seat it, with '+driven_turns+' credited to the driver. The tab carried no preload.';
  }
}
