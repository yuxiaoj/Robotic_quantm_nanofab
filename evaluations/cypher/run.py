"""Run one contact-only AFM episode in a fresh Codex thread; keep grading private."""
import argparse
import base64
import hashlib
import io
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from afm_eval import TASKS, make_cell, score
from robot import Robot, InvalidMove, action_schema, POINTS, WIDTH, HEIGHT
from session import session, MODEL, EFFORT

VIEWS = ('overhead', 'left_wrist', 'right_wrist')
MAX_PIXELS = 32
DEPTH_GUIDE = (
    "Each D415 RGB image is followed by a registered depth heatmap. "
    "Depth is camera-forward Z, not distance along a ray. Colors run on a log scale: "
    "yellow = 450 mm, teal = 2121 mm, violet = 10000 mm. Black = no return, "
    "including surfaces too close or outside stereo coverage. "
    'To read measured Z at pixels of the latest frame, call move with only '
    '{"depth":{"camera":"overhead","pixels":[[480,270],[320,200]]}}. '
    f"Choose one camera ({', '.join(VIEWS)}) and 1–{MAX_PIXELS} integer [u,v] "
    "pairs, counting columns from the left and rows from the top, starting at 0. "
    "The reply gives z_mm in input order, rounded to 1 mm; 0 = no return. "
    "Queries count toward the call limit, but advance no time.\n"
)


def dumps(data):
    return json.dumps(data, separators=(',', ':'), allow_nan=False)


def tool_spec(rgb_only, *, legacy_ik=False):
    schema = dict(action_schema, properties=action_schema['properties'].copy())
    if not legacy_ik:
        for side in ('left','right'):
            props = schema['properties'][side]
            schema['properties'][side] = dict(props, properties={'joints': props['properties']['joints']})
    desc = "Set arm and hand targets, advance seconds, and get robot state and 3 calibrated RGB"
    if rgb_only:
        desc += " images."
    else:
        # Keep an object schema at the root for Codex. Enforce mutually
        # exclusive branches before consulting either the robot or the sensor.
        depth = {
            'type':'object', 'additionalProperties':False, 'required':['camera','pixels'],
            'properties':{
                'camera':{'type':'string','enum':list(VIEWS)},
                'pixels':{'type':'array','minItems':1,'maxItems':MAX_PIXELS,
                          'items':{'type':'array','minItems':2,'maxItems':2,
                                   'items':{'type':'integer','minimum':0,'maximum':WIDTH-1}},
                          'description':f'Pixel pairs [u=0..{WIDTH-1}, v=0..{HEIGHT-1}].'}
            }
        }
        schema = dict(schema,required=[],properties=dict(schema['properties'],depth=depth))
        desc += ("-D views. Alternatively supply ONLY depth to read the last frame's "
                 "measured z_mm without moving (0 = no return).")
    return dict(name='move',inputSchema=schema,description=desc)


def read_pixels(request, depth_m):
    """Read from the last public sensor frame; no simulation or grading access."""
    q = request.get('depth')
    if set(request) != {'depth'} or type(q) is not dict or set(q) != {'camera','pixels'}:
        raise InvalidMove('Use only depth with camera and pixels, or seconds and optional arm commands.')
    camera, pixels = q['camera'], q['pixels']
    if camera not in VIEWS:
        raise InvalidMove('Expected one of: ' + ', '.join(VIEWS))
    if type(pixels) is not list or not 1 <= len(pixels) <= MAX_PIXELS:
        raise InvalidMove(f'Provide 1–{MAX_PIXELS} pixel pairs.')
    z_mm = []
    for pixel in pixels:
        if (type(pixel) is not list or len(pixel) != 2 or
                not all(type(x) is int and 0 <= x < n for x,n in zip(pixel,(WIDTH,HEIGHT)))):
            raise InvalidMove(f'Expected integer pixel [u=0..{WIDTH-1}, v=0..{HEIGHT-1}].')
        u,v = pixel
        z_mm.append(round(1000 * float(depth_m[camera][v,u])))
    return dict(camera=camera,pixels=pixels,z_mm=z_mm)


def heatmap(z):
    """Same fixed D415 log scale as camera-depth.js. Reject ideal-range frames."""
    if (z.shape != (HEIGHT,WIDTH) or z.dtype != np.float32 or
            not np.all((z == 0) | ((z >= .45) & (z <= 10.)))):
        raise RuntimeError('Expected registered, D415-limited float32 Z in metres')
    t = np.log(np.maximum(z,.45)/.45) / np.log(10./.45)
    colors = np.array([[1.,.94,.32],[.13,.68,.62],[.24,.14,.54]]) * 255
    out = np.empty((*z.shape,3),dtype=np.uint8)
    for i in range(3):
        out[:,:,i] = np.rint(np.interp(t,[0,.5,1],colors[:,i]))
    out[z == 0] = 0
    return out


def public_frame(bot, folder, i, action, ticks, rgb_only, *, frozen=None, jpeg=None):
    obs, rgb, depth_m = bot.observe() if frozen is None else frozen
    if (set(obs) != {'time_s', 'left', 'right', 'cameras'} or set(rgb) != set(VIEWS) or
            set(obs['cameras']) != set(VIEWS) or (not rgb_only and set(depth_m) != set(VIEWS))):
        raise RuntimeError('Unexpected observations')
    for side in ('left', 'right'):
        if (set(obs[side]) != {'q_rad','v_rad_s','target_rad','points_mm','hand_R'} or
                set(obs[side]['points_mm']) != set(POINTS)):
            raise RuntimeError('Unexpected proprioception')
    for view in VIEWS:
        if (set(obs['cameras'][view]) != {'p_mm','R','f'} or
                rgb[view].shape != (HEIGHT,WIDTH,3) or rgb[view].dtype != np.uint8):
            raise RuntimeError('Unexpected camera frame or calibration')
    items = [dict(type='inputText', text=dumps(obs))]
    entry = dict(i=i, action=action, ticks=ticks, obs=obs, images={})

    def add_image(label, path, data, kind, **options):
        buf = io.BytesIO()
        Image.fromarray(data).save(buf, kind.upper(), **options)
        content = buf.getvalue()
        if jpeg is not None and kind == 'jpeg':
            jpeg[key] = content
        (folder / path).write_bytes(content)
        url = f'data:image/{kind};base64,' + base64.b64encode(content).decode('ascii')
        items.extend([dict(type='inputText',text=label), dict(type='inputImage',imageUrl=url)])
        return path

    if rgb_only:
        depth_m = None
    else:
        entry['depth_images'] = {}
    for key in VIEWS:
        entry['images'][key] = add_image(key+' RGB',f'rgb/{i:04d}-{key}.jpg',
                                         rgb[key],'jpeg',quality=95,subsampling=0)
        if not rgb_only:
            entry['depth_images'][key] = add_image(key+' depth',f'depth/{i:04d}-{key}.png',
                                                    heatmap(depth_m[key]),'png')
    if not rgb_only:
        entry['depth_m'] = f'depth/{i:04d}.npz'
        np.savez_compressed(folder/entry['depth_m'],**depth_m)
    if getattr(getattr(bot, 'cell', None), 'task', None) == 'probe.measure':
        from mobile_lab.probe.microscope import capture
        key = 'scope'
        entry['images'][key] = add_image('Probe microscope', f'rgb/{i:04d}-scope.jpg',
                                         capture(bot.cell.d),'jpeg',quality=95,subsampling=0)
    return items, entry, depth_m


class Deadline(Exception):
    pass


def deadline(*_):
    raise Deadline()


def evaluate(root, task, seed, max_calls, seconds, contact_rule='strict', renderer='live', rgb_only=False):
    started = time.monotonic()
    folder = root / task
    folder.mkdir(parents=True, exist_ok=False)
    (folder / 'rgb').mkdir()
    if not rgb_only:
        (folder / 'depth').mkdir()
    cli = os.environ.get('CYPHER_CODEX','codex')
    result = dict(task=task, seed=seed, profile='yam7-sharpa', job=os.environ.get('SLURM_JOB_ID'),
                  status='running', renderer=renderer, contact_rule=contact_rule, cause=None, error=None, thread=None,
                  model=MODEL, effort=EFFORT, action_space='direct_joints',
                  protocol='d415_rgb' if rgb_only else 'd415_rgbd',
                  attempts=0, moves=0, queries=0, max_calls=max_calls, max_wall_s=seconds, initial=None, final=None,
                  cli=subprocess.check_output([cli,'--version'],text=True).strip(),
                  runner_sha256={f.name:hashlib.sha256(f.read_bytes()).hexdigest()
                                 for f in sorted(HERE.iterdir()) if f.suffix in ('.py','.cjs') and f.stem!='report'})
    cell = bot = agent = None

    def snapshot():
        if cell:
            result['final'] = score(cell)
        if agent:
            result['usage_reported'] = agent.usage
        result['elapsed_s'] = round(time.monotonic() - started, 2)
        tmp = folder / 'result.tmp'
        tmp.write_text(json.dumps(result, indent=2, allow_nan=False) + '\n')
        tmp.replace(folder / 'result.json')

    def log(entry):
        with (folder/'trace.jsonl').open('a') as f:
            f.write(dumps(entry) + '\n')

    def move(action):
        nonlocal depth_m
        result['attempts'] += 1
        try:
            if not rgb_only and isinstance(action,dict) and 'depth' in action:
                reading = read_pixels(action, depth_m)
                result['queries'] += 1
                entry = dict(i=result['moves'], depth_query=reading)
                items = [dict(type='inputText',text=dumps(reading))]
            else:
                ticks = bot.action(action)
                result['moves'] += 1
                items, entry, depth_m = public_frame(bot, folder, result['moves'], action, ticks, rgb_only)
        except InvalidMove as e:
            entry = dict(i=result['moves'], invalid=str(e), action=action)
            reply = dict(success=False,contentItems=[dict(type='inputText',text=str(e))])
        else:
            reply = dict(success=True,contentItems=items)
        if cell.done:
            result['cause'] = 'success' if cell.success else cell.failure or 'simulation_timeout'
        elif result['attempts'] >= max_calls:
            result['cause'] = 'action_limit'
        entry.update(call=result['attempts'], withheld=bool(result['cause']))
        log(entry)
        snapshot()
        return None if result['cause'] else reply

    signal.signal(signal.SIGALRM, deadline)
    signal.alarm(seconds)
    try:
        cell = make_cell(task, seed)
        goal = TASKS[task]
        if contact_rule == 'same_hand':
            from finger_rule import allow_finger_contacts
            allow_finger_contacts(cell)
            goal = goal.replace("Avoid all other robot contacts.",
                                "Light contact between distinct fingers on the same hand is permitted. "
                                "Avoid all other robot contacts.")
        result['initial'] = score(cell)
        snapshot()
        if cell.done:
            raise RuntimeError('Invalid initial condition')
        if renderer == 'live':
            webroot = HERE.parents[1] / 'publish/github-sim'
            result['viewer_commit'] = subprocess.check_output(
                ['git', 'rev-parse', 'HEAD'], cwd=webroot, text=True).strip()
        bot = Robot(cell, renderer)
        prompt = (goal + "\nUse the YAM-7 Duo with Sharpa hands to finish this task "
            "by operating the robot. Call move repeatedly until the episode ends. "
            "You have only the three cameras and robot state. No demonstration or reset. "
            "The clock in the scene runs only during a timed move. "
            f"Limits: {cell.spec['seconds']:g} simulated seconds, {max_calls} calls, "
            f"{seconds/60:g} minutes of wall time.\n\n" +
            ("D415 RGB images only; depth is unavailable.\n" if rgb_only else DEPTH_GUIDE) + bot.manual())
        spec = tool_spec(rgb_only)
        (folder/'prompt.txt').write_text(prompt)
        (folder/'tool.json').write_text(dumps(spec))
        items, entry, depth_m = public_frame(bot, folder, 0, None, 0, rgb_only)
        entry['withheld'] = False
        log(entry)
        initial = [dict(type='text',text=prompt)]
        for it in items:
            initial.append(dict(type='image',url=it['imageUrl'],detail='high') if 'imageUrl' in it
                           else dict(type='text',text=it['text']))
        with session() as agent:
            result.update(agent.start(spec))
            snapshot()
            agent.run(initial, move, lambda s: log(dict(message=s)))
        result.update(status='finished', cause=result['cause'] or 'agent_stopped')
    except Deadline:
        result.update(status='finished' if result['attempts'] else 'error', cause='wall_timeout')
    except Exception as e:
        result.update(status='error', cause='infrastructure', error=f'{type(e).__name__}: {e}')
        raise
    finally:
        signal.alarm(0)
        snapshot()
        if bot:
            bot.close()
        print(task, result['status'], result['cause'], result['moves'], 'actions')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    parser.add_argument('task',choices=TASKS)
    parser.add_argument('--seed',type=int,default=0)
    parser.add_argument('--calls',type=int,default=256)
    parser.add_argument('--wall',type=int,default=5400)
    parser.add_argument('--contact-rule',choices=('strict','same_hand'),default='strict')
    parser.add_argument('--renderer',choices=('live','native'),default='live')
    parser.add_argument('--rgb-only',action='store_true',help='Omit all depth images, pixel queries and stored depths')
    args = parser.parse_args()
    evaluate(args.root, args.task, args.seed, args.calls, args.wall, args.contact_rule, args.renderer, args.rgb_only)

