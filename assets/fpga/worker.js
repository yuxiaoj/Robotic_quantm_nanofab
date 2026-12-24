import load from '../../vendor/mujoco/mujoco.js';
import {simulate} from './simulate.js';

async function loadBench() {
  const [mj, response] = await Promise.all([load(), fetch(new URL('bench.xml', import.meta.url))]);
  if (!response.ok) throw Error('Unable to load the fixture geometry.');
  return {mj, model:mj.MjModel.from_xml_string(await response.text())};
}

let fixture;
self.onmessage = async ({data}) => {
  try {
    fixture ??= await loadBench();
    const task = data.bench.tasks.find(t => t.id === data.task);
    const run = simulate(fixture.mj, fixture.model, data.bench, task, data.seed);
    self.postMessage({run});
  } catch (error) {
    self.postMessage({error:error.message || String(error)});
  }
};
