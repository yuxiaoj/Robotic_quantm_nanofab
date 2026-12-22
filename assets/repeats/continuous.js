export const probe = {task:'probe.measure', name:'Measure NiCr resistivity', room:'probe', seed:0};
export const continuousTitle = 'Continuous trials · no resets';
export const continuousProtocol = 'The 13 furnished-lab layouts and the probe station all missed the goal on their initial attempts. ' +
  'EOS-alpha retried each in a fresh four-hour session with ultra reasoning, without feedback or resets. ' +
  'Only faults recorded by the task grader count. ' +
  'A missed grasp on the bench may go unflagged. A goal reached with zero faults earns a clean pass. ' +
  'A goal reached after a fault counts as a recovery. Irreversible damage fails the task.';

export function trialURL(key,replay=false) {
  if (key===probe.task+'-0') return 'probe.html?study=continuous&view='+(replay ? 'trial' : 'photos');
  return 'repeats.html?study=continuous&trial='+key+(replay ? '&run=1' : '');
}

export function recovery(runs) {
  if (!runs.some(run=>run?.complete)) return 'Awaiting results.';
  const faulted = runs.filter(run=>run?.complete && run.faults?.length);
  if (!faulted.length) return 'No faults in completed trials.';
  const recovered = faulted.filter(run=>run.recovered).length;
  return 'Recovery rate among trials with faults · '+recovered+'/'+faulted.length;
}
