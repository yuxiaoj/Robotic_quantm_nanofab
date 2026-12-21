"""Isolated YAM-7 Duo / Sharpa evaluation using the 01–07 IK survey interface."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import contextlib
import gzip
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
POUR = HERE.parents[1]/'018_sink_1/partial_pour'
sys.path.insert(0,str(POUR))
sys.path.insert(0,str(HERE.parents[1]))
from sandbox import ROOT, client, session, claude_session
from isolated import GOAL, MODELS, save

TASKS = {'pour':'sink_1.partial_pour','etch':'sink_2.etch',
         'develop':'sink_2.develop','coat':'spin.coat'}
GOALS = {TASKS['pour']:GOAL, **json.loads((HERE/'tasks.json').read_text())}


def create(mode, *, legacy_thread=False, furnished=False):
    if mode=='pour':
        if furnished:
            from pour_room import PourRoom
            cell = PourRoom()
        else:
            from direct import Direct
            cell = Direct()
        cell.limit_s = float('inf')
        return cell
    from workcell import build_cell
    return build_cell(mode, legacy_thread=legacy_thread, furnished=furnished)


class Trial:
    """All commands reach the scene through the validated joint trajectory queue."""
    tasks = TASKS
    goals = GOALS

    def new_cell(self):
        return create(self.mode,legacy_thread=self.result.get('closure')!='snap',
                      furnished=self.result.get('furnished',False))

    def __init__(self,folder,mode,wall,*,furnished=False):
        from evaluations.suite.public import policy
        from retry import tool
        self.folder,self.mode,self.wall = folder,mode,wall
        self.result = dict(task=self.tasks[mode],attempts=0,moves=0,calls=0,frames=0,complete=False)
        if mode in ('etch','develop'):
            self.result['closure']='snap'
        if furnished:
            self.result['furnished']=True
        self.memory = {}
        self.code = None
        self.bot = None
        self.reset()
        cfg = SimpleNamespace(space='joint',task=self.tasks[mode],clock='paused',harness='ik',wall=wall)
        intro = dict(goal=self.goals[cfg.task],manual=self.bot.manual(live=True),
                     tool=tool(29,live=True),touch=self.cell.tactile.manual())
        self.spec,self.prompt,self.prefix = policy(cfg,intro)
        # Preserve the survey's robot description while documenting this clock and grader.
        rule = 'It advances at one second per wall second only during the requested window.'
        self.spec['description'] = self.spec['description'].replace(rule,'Only requested windows advance it.')
        self.prompt = self.prompt.replace(rule,'Only requested windows advance it.')
        self.prompt = self.prompt.replace('Maintain the final condition for 0.30 simulated seconds.',
            'Maintain the final condition for 0.50 simulated seconds.' if mode=='pour' else '')
        self.prompt = self.prompt.replace('above 35 N on','above 35 N averaged over 50 ms on')
        self.prompt = self.prompt.replace('This is the 35 N limit.',
            'These peaks are instantaneous. The limit uses a 50 ms mean.')
        if mode!='pour':
            self.prompt += '\nobs["display"] contains the instrument panel readings visible at the bench.'
        (folder/'prompt.txt').write_text(self.prompt)
        save(folder/'tool.json', self.spec)
        for sub in ('rgb','depth'):
            (folder/sub).mkdir()

    def reset(self):
        from robot import Robot
        if self.bot:
            self.bot.close()
        self.cell = self.new_cell()
        self.bot = Robot(self.cell)
        self.rates = {s:a.maxstep.copy() for s,a in self.cell.arms.items()}
        self.tick=0
        self.queue={}
        self.result['attempts']+=1

    def log(self,**fields):
        with (self.folder/'trace.jsonl').open('a') as file:
            print(json.dumps(fields,allow_nan=False),file=file)

    def frame(self):
        row = dict(attempt=self.result['attempts'],move=self.result['moves'],
                   tick=self.tick,state=self.cell.frame())
        print(json.dumps(row,separators=(',',':'),allow_nan=False),file=self.record)

    def capture(self, action=None, ticks=0):
        from retry import measured_load
        from evaluations.cypher.run import public_frame, dumps
        if hasattr(self.cell,'draw_water'):
            self.cell.draw_water()
        self.jpeg = {}
        i = self.result['frames']
        items,row,self.depth = public_frame(self.bot,self.folder,i,action,ticks,False,jpeg=self.jpeg)
        self.obs = row['obs']
        for side in self.cell.arms:
            self.obs[side]['tactile'] = measured_load(self.cell.tactile,side)
        if self.mode!='pour':
            self.obs['display'] = self.cell.display()
        items[0]['text'] = dumps(self.obs)
        self.cell.tactile.begin_move()
        self.sampled=time.monotonic()
        self.result['frames']+=1
        grade=self.cell.score()
        self.result.update(grade=grade,success=grade['success'])
        self.log(**row,attempt=self.result['attempts'],private=grade,
                 digest=hashlib.sha256(self.cell.d.qpos.tobytes()+self.cell.d.qvel.tobytes()).hexdigest())
        self.frame()
        return items

    def advance(self,action):
        from live_clock import prepare
        cmd = dict(action)
        cmd.setdefault('seconds',2 if cmd else 0)
        count,queue = prepare(cmd,29)
        if queue:
            self.queue = {self.tick+t:row for t,row in queue.items()}
        self.result['moves'] += 1
        for i in range(count+1):
            row=self.queue.pop(self.tick,{})
            for side,arm in self.cell.arms.items():
                if 'speed' in row:
                    arm.maxstep[:] = self.rates[side]*row['speed']
                if side in row:
                    arm.target[:] = self.bot._targets(side,row[side])
            if i==count:
                break
            self.cell.step({})
            self.tick += 1
            if self.tick%4==0:
                self.frame()
            if self.cell.done:
                return i+1
        return count

    def dispatch(self,req):
        from evaluations.cypher.run import read_pixels,dumps
        from retry import note
        from joint_policy import calculate_live
        action=dict(req)
        action.pop('intent',None)
        if 'depth' in action:
            return [note(dumps(read_pixels(action,self.depth)))]
        if action=={'reset':True}:
            self.reset()
            return [note('Reset.'),*self.capture()]
        if 'plan' in action:
            plan=action['plan']
            if isinstance(plan,dict) and isinstance(plan.get('code'),str):
                action['plan']=dict(plan,code=self.prefix+plan['code'])
            self.code,value,execute=calculate_live(action,self.obs,'sharpa',self.code,self.jpeg,
                self.depth,timeout_s=max(.01,self.end-time.monotonic()),memory=self.memory)
            if not execute:
                return [note(dumps(value))]
            action=value
        steps=self.advance(action)
        items=self.capture(action,steps)
        if self.cell.done and not self.result['success']:
            items.append(note(f'Attempt ended ({self.cell.failure}). Reset.'))
            self.reset()
            items.extend(self.capture())
        return items

    def handle(self,request):
        from robot import InvalidMove
        signal.alarm(0)
        self.result['calls'] += 1
        self.log(request=request)
        try:
            response = dict(success=True,contentItems=self.dispatch(request))
        except InvalidMove as e:
            self.log(invalid=str(e))
            response = dict(success=False,contentItems=[dict(type='inputText',text=str(e))])
        remain=self.end-time.monotonic()
        self.result['elapsed_s']=round(self.wall-remain,2)
        save(self.folder/'result.json',self.result)
        if self.result['success'] or remain<=0:
            self.result['reason']='success' if self.result['success'] else 'wall_limit'
            return None
        response['contentItems'].append(self.status())
        signal.setitimer(signal.ITIMER_REAL,remain)
        return response

    def status(self):
        from retry import note
        now=time.monotonic()
        message=(f"Attempt {self.result['attempts']}. Latest frame: "
                 f"{self.obs['time_s']:.3f} scene seconds, "
                 f"{max(0.,now-self.sampled):.2f} wall seconds old. "
                 f"Time left: {int(max(0.,self.end-now))} wall seconds.")
        self.log(status=message)
        return note(message)

    def run(self,model,name):
        from retry import note,user_message
        def expire(*_):
            raise TimeoutError
        self.result.update(model=name,wall_s=self.wall,controller='BenchSide',clock_feedback=True,
                           outcome_grading=True)
        with gzip.open(self.folder/'motion.jsonl.gz','wt',compresslevel=2) as self.record:
            try:
                items=[note(self.prompt),*self.capture()]
                self.result.update(model.start(self.spec))
                save(self.folder/'result.json',self.result)
                self.end = time.monotonic()+self.wall
                signal.signal(signal.SIGALRM,expire)
                while not self.result.get('reason'):
                    items.append(self.status())
                    initial=(user_message(items) if name=='eos-alpha' else
                             claude_session.content(items,anthropic=True))
                    remaining=self.end-time.monotonic()
                    if remaining<=0:
                        break
                    try:
                        signal.setitimer(signal.ITIMER_REAL,remaining)
                        model.run(initial,self.handle,lambda text:self.log(message=text))
                    except TimeoutError:
                        self.result['reason']='wall_limit'
                    except RuntimeError as error:
                        # A rate-limited Codex turn can resume in its existing
                        # thread. Keep the robot, the planner and the deadline.
                        count = self.result.get('rate_retries', 0)
                        delay = 30 * (count + 1)
                        if (name != 'eos-alpha' or '429 Too Many Requests' not in str(error)
                                or count >= 3 or self.end - time.monotonic() <= delay):
                            raise
                        signal.alarm(0)
                        self.result['rate_retries'] = count + 1
                        self.log(retry='rate_limit', seconds=delay, attempt=self.result['attempts'])
                        time.sleep(delay)
                        items = [note('Continue the current attempt after the API interruption.')]
                        continue
                    finally:
                        signal.alarm(0)
                    if not self.result.get('reason') and time.monotonic()<self.end:
                        self.log(retry='agent_stopped',attempt=self.result['attempts'])
                        self.reset()
                        items=[note('Task unfinished. Try again after reset.'),*self.capture()]
                self.result.setdefault('reason','wall_limit')
                self.result.update(complete=True,elapsed_s=round(time.monotonic()-self.end+self.wall,2))
            except Exception as exc:
                self.result.update(reason='infrastructure',error=str(exc))
                raise
            finally:
                signal.alarm(0)
                self.result['usage']=model.usage
                save(self.folder/'result.json',self.result)
                self.bot.close()


def launch(args, *, script=__file__):
    os.umask(0o077)
    api_key=os.environ.pop('ANTHROPIC_API_KEY',None)
    def run(pair):
        mode,name=pair
        path=args.out.resolve()/mode/name
        path.mkdir(parents=True)
        slots=os.environ.get('SLURM_CPUS_PER_TASK','20')
        cmd=['srun','--exact','-n1','-c'+slots,'--cpu-bind=cores',str(ROOT/'python.sh'),'-B',
             str(Path(script).resolve()),str(path),mode,'--worker',name,'--wall',str(args.wall)]
        if args.room:
            cmd.append('--room')
        env=dict(os.environ,MUJOCO_GL='egl',LP_NUM_THREADS='8')
        with client(name,api_key=api_key) as proc, (path/'worker.log').open('x') as log:
            result=subprocess.run(cmd,stdin=proc.stdout,stdout=proc.stdin,stderr=log,
                                  env=env,timeout=args.wall+200)
        print(mode,name,result.returncode,flush=True)
        return result.returncode
    pairs=[(m,n) for m in args.modes for n in (MODELS if not args.model else [args.model])]
    with ThreadPoolExecutor(len(pairs)) as pool:
        return max(pool.map(run,pairs))


def main(trial=Trial, *, script=__file__, description=__doc__):
    parser=argparse.ArgumentParser(description=description)
    parser.add_argument('out',type=Path)
    parser.add_argument('modes',nargs='+',choices=trial.tasks)
    parser.add_argument('--worker',choices=MODELS)
    parser.add_argument('--model',choices=MODELS)
    parser.add_argument('--wall',type=int,default=3600)
    parser.set_defaults(room=False)
    if trial is Trial:
        parser.add_argument('--room',action='store_true',help='Use the furnished process rooms')
    args=parser.parse_args()
    if args.worker:
        if args.room or trial is not Trial:
            # The planner uses python -I, so it cannot rely on PYTHONPATH.
            # Check the actual worker environment before starting the agent clock.
            from live_script import preflight, ScriptError
            try:
                preflight()
            except ScriptError as error:
                raise SystemExit(
                    "The isolated robot planner failed its startup check. "
                    "Select a Python environment containing NumPy, SciPy and Pillow "
                    "with QUANTUMLAB_PYTHON."
                ) from error
        pipe=SimpleNamespace(stdin=sys.stdout,stdout=sys.stdin)
        peer=session.Codex(pipe) if args.worker=='eos-alpha' else claude_session.Claude(pipe)
        with contextlib.redirect_stdout(sys.stderr):
            trial(args.out,args.modes[0],args.wall,furnished=args.room).run(peer,args.worker)
    else:
        sys.exit(launch(args,script=script))


if __name__=='__main__':
    main()
