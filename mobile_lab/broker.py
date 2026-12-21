"""Run an EOS-alpha thread outside the Slurm worker with only the robot tool.

Warm images allow the wall clock to start before the four-hour allocation
opens. The model reasons about the identical reset state during worker setup.
"""
import argparse
import contextlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

from .native import ROOT
sys.path.insert(0,str(ROOT/"018_sink_1/partial_pour"))
from sandbox import client, session
from retry import note, user_message
from isolated import save


class Expired(Exception):
    pass


def expire(*_):
    raise Expired()


def worker(folder, task, seed, handle, log):
    cmd = ["srun","--jobid="+handle,"--exact","-N1","-n1","-c16","--gres=none",
           "--cpu-bind=threads","--resv-ports=0",sys.executable,"-B","-u",
           "-m","mobile_lab.evaluation",str(folder),task,str(seed)]
    env=dict(os.environ,OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="1",LP_NUM_THREADS="4",MUJOCO_GL="egl")
    return subprocess.Popen(cmd,text=True,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=log)


def run(warm,out,allocation):
    start = json.loads((warm/"result.json").read_text())
    task, seed = start["task"],start["seed"]
    schema = json.loads((warm/"tool.json").read_text())
    initial = json.loads((warm/"initial.json").read_text())
    out.mkdir(parents=True,exist_ok=False)
    process=None
    reason=None
    api_events=[]
    turn_resets=[]
    with (out/"worker.log").open("w") as log, client("eos-alpha") as proc:
        model=session.Codex(proc)
        info=model.start(schema)
        t0=time.time()
        deadline=t0+start["wall_s"]
        save(out/"clock.json",dict(start=t0,end=deadline,task=task,seed=seed))
        signal.signal(signal.SIGALRM,expire)
        def handle(req):
            nonlocal process,reason
            if process is None:
                while not allocation.is_file():
                    time.sleep(.25)
                process=worker(out,task,seed,allocation.read_text().strip(),log)
                print(deadline,file=process.stdin,flush=True)
            print(json.dumps(req,separators=(",",":")),file=process.stdin,flush=True)
            payload=process.stdout.readline()
            if not payload:
                raise RuntimeError("Simulation worker disconnected")
            reply=json.loads(payload)
            if reply is None:
                reason="success"
            return reply
        try:
            signal.setitimer(signal.ITIMER_REAL,deadline-time.time())
            while reason is None:
                try:
                    model.run(user_message(initial),handle,lambda msg:None)
                except RuntimeError as exc:
                    text = str(exc)
                    transient = ("429","503","502","504","overloaded","stream disconnected",
                                 "temporarily unavailable","error sending request","Connection reset")
                    if not any(code in text for code in transient):
                        raise
                    api_events.append(round(time.time()-t0,2))
                    time.sleep(min(60,10+5*len(api_events)))
                    remaining = int(max(0,deadline-time.time()))
                    initial=[note(f"Continue the same attempt. {remaining} seconds remaining.")]
                    if not process:
                        initial += json.loads((warm/"initial.json").read_text())
                    continue
                if not reason:
                    current = out/"result.json"
                    attempt = json.loads(current.read_text())["attempts"] if current.exists() else 1
                    turn_resets.append(attempt)
                    initial=[note("Goal unfinished. Try again."),*handle({"reset":True})["contentItems"]]
        except Expired:
            reason="wall_limit"
        except Exception as exc:
            reason="infrastructure"
            print(type(exc).__name__,str(exc),file=log)
        finally:
            signal.alarm(0)
            if process:
                # Drain any final observation so the physics worker can flush its motion file.
                process.stdin.close()
                process.stdin = None
                try:
                    process.communicate(timeout=24)
                except subprocess.TimeoutExpired:
                    process.terminate()
            result_file=out/"result.json"
            result = json.loads(result_file.read_text()) if result_file.exists() else start
            if result.get("reason")=="success":
                reason="success"
            if not result["calls"]:
                reason="infrastructure"
            result.update(info,reason=reason,complete=reason in ("success","wall_limit"),
                          elapsed_s=round(min(start["wall_s"],time.time()-t0),2),
                          usage=model.usage,api_errors_s=api_events,turn_resets=turn_resets)
            save(result_file,result)
            print(task,seed,reason,flush=True)


if __name__=="__main__":
    os.umask(0o077)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("warm",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("allocation_file",type=Path)
    opts=p.parse_args()
    run(opts.warm,opts.output,opts.allocation_file)
