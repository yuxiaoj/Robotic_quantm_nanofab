"""Run an EOS-alpha thread outside the Slurm worker with only the robot tool.

Warm images allow the model to inspect the starting scene while the single
physics worker starts. The deadline includes setup and model computation.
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
from physical_em import FAMILIES, budget
sys.path.insert(0,str(ROOT/"018_sink_1/partial_pour"))
from sandbox import client, session
from retry import note, user_message
from isolated import save


class Expired(Exception):
    pass


def expire(*_):
    raise Expired()


def worker(folder, task, seed, handle, log, legacy_frames=0, impact_frames=0,
           legacy_floor=False, grid_limit_um=None):
    cores = 12 if task.split(".")[0] in FAMILIES else 16
    cmd = ["srun","--jobid="+handle,"--exact","-N1","-n1",f"-c{cores}","--gres=none",
           "--cpu-bind=threads","--resv-ports=0",sys.executable,"-B","-u",
           "-m","mobile_lab.evaluation",str(folder),task,str(seed)]
    if legacy_frames:
        cmd.extend(["--legacy-frames",str(legacy_frames)])
    if impact_frames:
        cmd.extend(["--impact-frames",str(impact_frames)])
    if legacy_floor:
        cmd.append("--legacy-floor")
    if grid_limit_um is not None:
        cmd.extend(["--grid-limit-um",str(grid_limit_um)])
    env=dict(os.environ,OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="1",LP_NUM_THREADS="4",MUJOCO_GL="egl")
    return subprocess.Popen(cmd,text=True,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=log)


def captures(folder):
    with (folder/"trace.jsonl").open() as trace:
        for line in trace:
            row = json.loads(line)
            if "digest" in row:
                yield row["digest"], row["private"], row["ticks"], row["action"]
            if "base" in row:
                yield row["base"]
            if "contacts" in row:
                yield row["contacts"]


def reconnect(old, out, handle, initial):
    """Reconstruct a closed worker from its own controls before accepting input."""
    history = []
    current = initial[1:]
    with (old/"trace.jsonl").open() as trace:
        for line in trace:
            row = json.loads(line)
            if "request" not in row:
                continue
            request = row["request"]
            reply = handle(request)
            if reply is None:
                raise RuntimeError("Unexpected completion during reconstruction")
            items = reply["contentItems"]
            history.append(note("Previous robot request: " + json.dumps(request)))
            if any("imageUrl" in item for item in items):
                current = items
            elif items:
                history.append(items[0])
    if list(captures(old)) != list(captures(out)):
        raise RuntimeError("Interrupted worker state mismatch")
    frontier = json.loads((old/"result.json").read_bytes())
    restored = json.loads((out/"result.json").read_bytes())
    for key in ("attempts", "frames", "grade", "moves", "calls"):
        if frontier[key] != restored[key]:
            raise RuntimeError("Interrupted worker history mismatch: " + key)
    return [initial[0], note("Connection restored. Continue the same trial. Your planner "
                "memory and controls were retained. Recent requests are followed by the current view."),
            *history[-12:], *current]


def run(warm,out,allocation,previous=None):
    start = json.loads((warm/"result.json").read_text())
    task, seed = start["task"],start["seed"]
    schema = json.loads((warm/"tool.json").read_text())
    initial = json.loads((warm/"initial.json").read_text())
    out.mkdir(parents=True,exist_ok=False)
    process=None
    reason=None
    api_events=[]
    turns_continued=[]
    legacy_frames=impact_frames=0
    legacy_floor=False
    grid_limit_um=None
    if (start.get("model") != "eos-alpha" or start.get("effort") != "ultra" or
            start.get("wall_s") != budget(task) or not start.get("continuous") or
            "reset" in schema["inputSchema"]["properties"]):
        raise ValueError("Expected a continuous EOS-alpha Ultra assignment")
    with (out/"worker.log").open("w") as log, client("eos-alpha") as proc:
        model=session.Codex(proc,effort=start["effort"])
        info=model.start(schema)
        t0=time.time() if previous is None else json.loads((previous/"clock.json").read_bytes())["start"]
        deadline=t0+start["wall_s"]
        save(out/"clock.json",dict(start=t0,end=deadline,task=task,seed=seed,
                                   model=info["model"],effort=info["effort"]))
        signal.signal(signal.SIGALRM,expire)
        def handle(req):
            nonlocal process,reason
            if process is None:
                while not allocation.is_file():
                    time.sleep(.25)
                process=worker(out,task,seed,allocation.read_text().strip(),log,
                               legacy_frames,impact_frames,legacy_floor,grid_limit_um)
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
            if previous is not None:
                frontier = json.loads((previous/"result.json").read_bytes())
                if frontier.get("reason") != "infrastructure" or frontier["attempts"] != 1:
                    raise ValueError("Only an interrupted worker is eligible for reconnection")
                legacy_floor = not frontier.get("rigid_impacts",False)
                if task.startswith("tem_bench."):
                    grid_limit_um=frontier.get("grid_limit_um",20.)
                    legacy_frames=frontier.get("adaptive_after_frames",frontier["frames"])
                    impact_frames=frontier.get("impact_after_frames",frontier["frames"])
                initial = reconnect(previous, out, handle, initial)
                if impact_frames==frontier["frames"]:
                    initial.append(note("The solver now refines the contact step on difficult impacts. "
                                        "Your scene, controls, previous faults and original deadline persist."))
                if frontier.get("reconnected"):
                    info["prior_connections"] = [*frontier.get("prior_connections",[]),frontier["reconnected"]]
                info["reconnected"] = dict(calls=frontier["calls"], frames=frontier["frames"],
                    scene_s=frontier["grade"]["time_s"], stopped_wall_s=frontier["elapsed_s"],
                    resumed_wall_s=round(time.time()-t0, 2), captures_matched=True)
                save(out/"reconnection.json",info["reconnected"])
            while reason is None:
                try:
                    model.run(user_message(initial),handle,lambda msg:None)
                except RuntimeError as exc:
                    text = str(exc)
                    transient = ("429", "502", "503", "504", "overloaded", "stream disconnected",
                                 "temporarily unavailable", "error sending request", "connection reset",
                                 "codex turn failed", "codex turn interrupted", "timed out")
                    if not any(code in text.lower() for code in transient):
                        raise
                    api_events.append(round(time.time()-t0,2))
                    time.sleep(min(60,10+5*len(api_events)))
                    remaining = int(max(0,deadline-time.time()))
                    initial=[note(f"Continue the same attempt. {remaining} seconds remaining.")]
                    if not process:
                        initial += json.loads((warm/"initial.json").read_text())
                    continue
                if not reason:
                    turns_continued.append(round(time.time()-t0,2))
                    remaining = int(max(0,deadline-time.time()))
                    initial = [note(f"Goal unfinished. Continue from the current state. "
                                    f"{remaining} seconds remaining. Use the robot to diagnose and recover.")]
        except Expired:
            reason="wall_limit"
        except Exception as exc:
            reason="infrastructure"
            print(type(exc).__name__,str(exc),file=log)
        finally:
            signal.alarm(0)
            if process:
                # Drain any final observation so the physics worker can flush its motion file.
                with contextlib.suppress(BrokenPipeError):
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
                          usage=model.usage,api_errors_s=api_events,turn_resets=[],
                          turns_continued_s=turns_continued)
            save(result_file,result)
            print(task,seed,reason,flush=True)


if __name__=="__main__":
    os.umask(0o077)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("warm",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("allocation_file",type=Path)
    p.add_argument("--previous",type=Path)
    opts=p.parse_args()
    run(opts.warm,opts.output,opts.allocation_file,opts.previous)
