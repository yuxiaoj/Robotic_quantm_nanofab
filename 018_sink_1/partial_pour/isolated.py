"""Fresh goal-only trials. The CLI sandbox and Slurm broker share a pipe only."""
import argparse
import contextlib
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
from types import SimpleNamespace

from sandbox import ROOT, client, session, claude_session

HERE = Path(__file__).resolve().parent
MODELS = ('claude-fable-5-2','eos-alpha')
WALL, CALLS = 840,256
GOAL = ("Leave 100 ± 5 mL of water in beaker 1 (on the raised support). "
        "Collect any water removed in beaker 2. Spill nothing. Finish with both "
        "vessels upright, released and at rest on their original supports.")


def save(path,doc):
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(doc,indent=2,ensure_ascii=False,allow_nan=False)+'\n')
    temp.replace(path)


def broker(folder, name, wall=WALL):
    from direct import Direct, mj
    from evaluations.cypher.run import public_frame,read_pixels,tool_spec,DEPTH_GUIDE,dumps
    from robot import Robot,InvalidMove

    pipe = SimpleNamespace(stdin=sys.stdout,stdout=sys.stdin)
    model = session.Codex(pipe) if name==MODELS[1] else claude_session.Claude(pipe)
    result = dict(model=name,controller='BenchSide',complete=False,moves=0,calls=0,reason=None,mujoco=mj.__version__)
    cell = Direct()
    robot = Robot(cell,legacy_ik=True)
    for sub in ['rgb','depth']:
        (folder/sub).mkdir()
    spec = tool_spec(False,legacy_ik=True)
    spec['description'] += ('\n'+robot.manual()+'\n'+DEPTH_GUIDE+
                            f' Limit of {CALLS} requests, 300 simulated seconds and {wall} wall seconds. '
                            'Contact limit is 35 N per link averaged over 50 ms. '
                            'End your turn to submit the final state.')
    save(folder/'tool.json',spec)
    (folder/'prompt.txt').write_text(GOAL+'\n')
    depth = None

    def log(doc):
        with (folder/'trace.jsonl').open('a') as stream:
            stream.write(dumps(doc)+'\n')

    def capture(action,ticks):
        nonlocal depth
        cell.draw_water()
        items,entry,depth = public_frame(robot,folder,result['moves'],action,ticks,False)
        log(dict(**entry,private=cell.score(),hash=cell.fingerprint()))
        return items

    def handle(action):
        signal.alarm(0)
        result['calls'] += 1
        try:
            if 'depth' in action:
                reply = read_pixels(action,depth)
                items = [dict(type='inputText',text=dumps(reply))]
                log(dict(depth_query=action,reply=reply))
            else:
                ticks = robot.action(action)
                result['moves'] += 1
                items = capture(action,ticks)
            response = dict(success=True,contentItems=items)
        except InvalidMove as error:
            log(dict(invalid=action,error=str(error)))
            response = dict(success=False,contentItems=[dict(type='inputText',text=str(error))])
        remain = wall-(time.monotonic()-start)
        if cell.done:
            result['reason'] = cell.failure
        elif remain<=0:
            result['reason'] = 'wall_limit'
        elif result['calls']>=CALLS:
            result['reason'] = 'call_limit'
        result.update(cell.score())
        save(folder/'result.json',result)
        if result['reason']:
            return None
        signal.setitimer(signal.ITIMER_REAL,remain)
        return response

    def expire(*_):
        raise TimeoutError

    start = time.monotonic()
    with contextlib.redirect_stdout(sys.stderr):
        try:
            initial = [dict(type='text',text=GOAL)]
            for item in capture(None,0):
                if 'imageUrl' in item:
                    initial.append(dict(type='image',url=item['imageUrl'],detail='high'))
                else:
                    initial.append(dict(type='text',text=item['text']))
            result.update(model.start(spec))
            start = time.monotonic()
            signal.signal(signal.SIGALRM,expire)
            signal.alarm(wall)
            try:
                model.run(initial,handle,lambda msg:log(dict(message=msg)))
            except TimeoutError:
                result['reason']='wall_limit'
            signal.alarm(0)
            result.update(complete=True,reason=result['reason'] or 'agent_stopped')
        except Exception as e:
            result.update(reason='infrastructure',error=str(e))
            raise
        finally:
            signal.alarm(0)
            result.update(cell.score(),elapsed_s=round(time.monotonic()-start,2),usage=model.usage)
            save(folder/'result.json',result)
            robot.close()


def launch(folder, models, wall=WALL):
    os.umask(0o077)
    folder.mkdir(parents=True)
    sources = [HERE/k for k in ['isolated.py','sandbox.py','direct.py','station.py']]
    sources += [ROOT/k for k in ['evaluations/cypher/robot.py','evaluations/cypher/run.py',
                                  'evaluations/suite/claude_session.py','evaluations/cypher/session.py',
                                  'benchmarks/liquid.py','018_sink_1/sink_1.xml',
                                  '007_beaker/wet_bench_beaker.xml']]
    save(folder/'design.json',dict(goal=GOAL,wall_s=wall,max_calls=CALLS,models=models,
         effort='xhigh',job=os.environ['SLURM_JOB_ID'],sandbox='bwrap',fixed_start=True,
         sha256={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}))
    def run(name):
        path = folder/name
        path.mkdir()
        cmd = ['srun','--exact','-n1','-c16','--cpu-bind=cores',str(ROOT/'python.sh'),
               '-B',str(HERE/'isolated.py'),str(path),'--worker',name,'--wall',str(wall)]
        env = dict(os.environ,MUJOCO_GL='egl',LP_NUM_THREADS='6')
        with client(name) as proc, (path/'worker.log').open('x') as log:
            result = subprocess.run(cmd,stdin=proc.stdout,stdout=proc.stdin,stderr=log,
                                    env=env,timeout=wall+150)
        print(name,result.returncode,flush=True)
        return result.returncode
    with ThreadPoolExecutor(len(models)) as workers:
        return max(workers.map(run,models))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    parser.add_argument('--worker',choices=MODELS)
    parser.add_argument('--model',choices=MODELS)
    parser.add_argument('--wall', type=int, default=WALL, help='Wall-clock seconds per trial')
    args = parser.parse_args()
    if args.wall <= 0:
        parser.error('--wall must be positive')
    if args.worker:
        broker(args.directory, args.worker, args.wall)
    else:
        sys.exit(launch(args.directory.resolve(),[args.model] if args.model else MODELS, args.wall))

