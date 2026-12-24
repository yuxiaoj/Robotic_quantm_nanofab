// Regenerate the reference motion only if it agrees with all four native captures.
import assert from 'node:assert/strict';
import {readFileSync, writeFileSync} from 'node:fs';
import load from '../vendor/mujoco/mujoco.js';
import {simulate} from '../assets/fpga/simulate.js';

const folder = new URL('../assets/fpga/', import.meta.url);
const read = file => readFileSync(new URL(file, folder), 'utf8');
const bench = JSON.parse(read('bench.json'));
const saved = JSON.parse(read('validation.json'));
const mj = await load();
const model = mj.MjModel.from_xml_string(read('bench.xml'));
const replays = {};
try {
  for (const task of bench.tasks) {
    const run = simulate(mj, model, bench, task, 0);
    const trace = saved.traces[task.id];
    for (const key of ['edges', 'pulse_ms', 'reported', 'is_success', 'completed', 'failure']) {
      assert.deepEqual(run[key], trace[key], `${task.id} ${key}`);
    }
    assert.ok(Math.abs(run.time_s - trace.time_s) < 1e-7);
    assert.ok(Math.abs(run.peak_force_N - trace.peak_force_N) < 1e-5);
    assert.ok(Math.abs(run.peak_travel_m - trace.peak_travel_m) < 1e-9);
    replays[task.id] = run;
  }
} finally {
  model.delete();
}
writeFileSync(new URL('replays.json', folder), JSON.stringify(replays) + '\n');
