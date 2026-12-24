"""Export the browser fixture from an unpacked WOrkflow_env FPGA release."""

import argparse
import json
import math
import shutil
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np

WEB = Path(__file__).resolve().parents[1] / 'assets' / 'fpga'


def initial_state(seed, diagnostic):
    # Match BoardTest.reset, including the RNG draw before positioning the diagnostic head.
    rng = np.random.default_rng(seed)
    channel = int(rng.integers(1, 4)) if diagnostic else None
    offset = rng.uniform([-0.0005, -0.0005, 0.0012], [0.0005, 0.0005, 0.002])
    return {'offset': offset.tolist(), 'open': channel}


def export_physics(pack, instances):
    root = ET.Element('mujoco', model='iCEBreaker V1.0e')
    ET.SubElement(root, 'compiler', angle='radian', inertiafromgeom='false', fusestatic='false')
    ET.SubElement(root, 'option', timestep='0.000025', integrator='implicitfast',
                  cone='elliptic', iterations='100', tolerance='1e-10')
    defaults = ET.SubElement(root, 'default')
    world = ET.SubElement(root, 'worldbody')
    # The table is the origin. GLB supplies the visuals, MJCF supplies all five contact models.
    ET.SubElement(world, 'geom', type='box', pos='0 0 -0.02', size='1.05 0.55 0.02', conaffinity='3')
    for instance in instances:
        asset = instance['asset']
        model = ET.parse(pack / 'models' / asset / (asset + '.xml'))
        contact = model.find("default/default[@class='contact']")
        if not len(defaults):
            defaults.append(contact)
        elif defaults[0].find('geom').attrib != contact.find('geom').attrib:
            raise ValueError(f'{asset} requires a separate contact class')
        body = model.find('worldbody/body')
        x, y = instance['xy_m']
        body.set('pos', f'{x} {y} 0')
        body.set('euler', f"0 0 {math.radians(instance['yaw_deg'])}")
        for item in body.iter('body'):
            for visual in item.findall("geom[@class='visual']"):
                item.remove(visual)
        for item in body.iter():
            if item.get('name'):
                item.set('name', instance['name'] + '/' + item.get('name'))
        world.append(body)
    head = ET.parse(pack / 'head.xml')
    frame = head.find('worldbody/body')
    board = next(i for i in instances if i['name'] == 'dut')
    x, y = board['xy_m']
    frame.set('pos', f"{x} {y} {frame.get('pos').split()[2]}")
    world.append(frame)
    root.append(head.find('actuator'))
    ET.indent(root)
    ET.ElementTree(root).write(WEB / 'bench.xml', encoding='utf-8')
    return [dict(name=g.get('name'), kind=g.get('type'),
                 **{k: list(map(float, g.get(k).split())) for k in ('size', 'pos', 'rgba')})
            for g in frame.findall('geom')]


def export(pack, gltfpack):
    WEB.mkdir(parents=True, exist_ok=True)
    def read(path):
        return json.loads((pack / path).read_text())

    instances = read('room.json')['instances']
    validation = read('validation.json')
    tasks = []
    for task in read('simenv.json')['records']:
        if task['kind'] != 'task':
            continue
        runs = validation['policies'][task['id']]['episodes']
        seeds = [0] + [run['seed'] for run in runs]
        task['starts'] = {s: initial_state(s, 'fault' in task) for s in seeds}
        tasks.append(task)
    bench = dict(instances=instances, tasks=tasks, truth=read('rtl/truth.json'),
                 head=export_physics(pack, instances))
    (WEB / 'bench.json').write_text(json.dumps(bench, indent=2, ensure_ascii=False) + '\n')
    for name in ['validation.json', 'rgb-evaluation.json']:
        shutil.copyfile(pack / name, WEB / name)
    shutil.copytree(pack / 'captures', WEB / 'captures', dirs_exist_ok=True)
    for view in ['room', 'contact', 'detail']:
        subprocess.run(['convert', str(pack / 'previews' / (view + '.png')), '-strip',
                        '-quality', '90', str(WEB / (view + '.webp'))], check=True)
    if gltfpack:
        for model in sorted((pack / 'models').glob('*/assets/*.glb')):
            subprocess.run([gltfpack, '-i', str(model), '-o', str(WEB / model.name),
                            '-cc', '-ce', 'ext', '-vp', '16', '-kn', '-km', '-tw',
                            '-ts', '0.5', '-tq', '8', '-tj', '2'], check=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pack', type=Path)
    parser.add_argument('--gltfpack', help='Path to native gltfpack 1.3 to refresh the GLB files')
    args = parser.parse_args()
    export(args.pack, args.gltfpack)
