"""Isolated EOS-alpha interface for a wheeled Duo. Goals contain no scripted skills."""
import argparse
import contextlib
import gzip
import json
from pathlib import Path
import sys
import time

import mujoco

from .native import ROOT
from .cell import Cell, author
from physical_em import FAMILIES, budget
from physical_em.inspection import contact_pairs, task_geoms
sys.path[:0] = [str(ROOT/"019_sink_2/workflows"), str(ROOT/"018_sink_1/partial_pour")]
import joint_eval
from joint_policy import unpack_live
from live_script import ScriptError, evaluate, preflight
from joint_fk import geometry
from live_clock import prepare
from robot import InvalidMove, number
from retry import note
from run import dumps, read_pixels

RULES = """
You have one continuous session, {hours} hours of wall time including computation and unlimited requests. Scene time is paused between requested windows. Remain in the same physical scene throughout. Keep working from the current state until you reach the goal or run out of time.
Keep hands and robot off protected samples. Keep each robot segment below 35 N of compressive load averaged over 50 ms. A new fault interrupts the requested window and cancels queued commands. The next observation shows the resulting state. Diagnose and recover using the robot. A fault costs a clean pass. Permanent process errors disqualify the run.
"""


class Trial(joint_eval.Trial):
    def __init__(self, folder, task, seed):
        self.seed = seed
        self.tasks = {task: task}
        self.goals = author(task).GOALS
        self.budget = budget(task)
        super().__init__(folder,task,self.budget)
        self.contact_geoms = task_geoms(self.cell.m) if task.split(".")[0] in FAMILIES else None
        _, marker, manual = self.prompt.partition("Simulated tactile readings")
        if not marker:
            raise RuntimeError("Missing tactile manual")
        rules = RULES.format(hours="two" if self.budget == 7200 else "four")
        self.prompt = self.goals[task] + rules + marker + manual.replace("calls and retries","calls")
        self.prompt = self.prompt.replace("Joint angles only.", "Arms take joint angles only.")
        self.prompt = self.prompt.replace("0–5 s", "0–65 s")
        self.prompt = self.prompt.replace("World frame (mm): +x right, +y away from the robot",
                                          "World frame at base yaw 0 (mm): +x right, +y forward")
        self.prompt += """
Both arms, wrist cameras and the overhead camera travel on a four-wheel steerable base.
World coordinates stay fixed. obs['base']['xy_mm_yaw_deg'] and target are measured and
commanded base centre X, Y in mm and yaw in degrees. At yaw 0 the robot faces +Y;
positive yaw turns left. Supply base:[right_mm,forward_mm,turn_deg] to set a
new displacement from the measured pose in chassis axes. Each translation is within
±4000 mm and the turn within ±180°. Motors ramp up to 300 mm/s and 37°/s.
The base may slide or collide. Base targets persist; [0,0,0] brakes at the current pose.
Arm FK and camera calibration use the current world pose. Omitted arms hold joint
angles as the base moves. To look around, mast:[pan_left_deg,down_deg,zoom] sets
absolute optical angles relative to the chassis (±180, −15 to 85) and simulated
magnification (1 to 8). obs['base']['mast'] reports the settings. Mast only defaults
to zero seconds. Top-level base and mast fields can accompany an arm move, a trajectory
or be returned by a plan. seconds accepts 0 to 65. Use only as much time as you need.
"""
        props = self.spec["inputSchema"]["properties"]
        props.pop("reset",None)
        self.spec["description"] = "Send joint targets, query depth, run your own planner, or observe the current scene."
        for key, desc in (("base","Relative right mm, forward mm, and left turn degrees."),
                          ("mast","Absolute pan left, tilt down (degrees) and magnification.")):
            props[key] = dict(type="array",items=dict(type="number"),minItems=3,maxItems=3,description=desc)
        props["seconds"].update(maximum=65,description="0–65 s. Default 2 for motion, otherwise 0.")
        if task=="probe.measure":
            self.prompt += """
The square microscope image is available as rgb['scope'] in plans. The right
edge is +X, the top edge +Y. obs['display'] reports optical settings, indicator
lights and the source meter. XYZ on each needle moves 0.254 mm per revolution.
UP pivots the carrier. The chuck's front controls are XY brake, X, Y, Z and
vacuum. Counterclockwise turns increase settings. Press and release VAC once to
toggle the pump. A green light means the chip has sealed the central port.
"""
        (folder/"prompt.txt").write_text(self.prompt)
        joint_eval.save(folder/"tool.json",self.spec)
        self.result.update(seed=seed,wall_s=self.budget,model="eos-alpha",max_calls=None,
                           profile="mobile-yam7-sharpa",controller="SmoothSide + swerve",
                           furnished=True,mujoco=mujoco.__version__,effort="ultra",continuous=True)
        if self.cell.rigid_impacts:
            self.result["rigid_impacts"] = True
        if task.startswith("tem_bench."):
            self.result["grid_limit_um"] = self.cell._physics_step.grid_limit_um

    def new_cell(self):
        return Cell(self.mode,self.seed)

    def reset(self):
        if self.result["attempts"]:
            raise InvalidMove("This session has one continuous scene. Continue from the current state.")
        super().reset()

    def capture(self,action=None,ticks=0):
        self.cell.refresh()
        items=super().capture(action,ticks)
        self.obs["base"] = self.cell.base.read()
        items[0]["text"] = dumps(self.obs)
        self.log(frame=self.result["frames"]-1,base=self.obs["base"])
        if self.contact_geoms is not None:
            self.log(frame=self.result["frames"]-1,contacts=contact_pairs(self.cell,self.contact_geoms))
        self.record.flush()
        return items

    def advance(self, action):
        return self._advance(action)

    def _advance(self, action):
        move = dict(action)
        settings={}
        for name, limits in (("base",((-4000,4000),(-4000,4000),(-180,180))),
                             ("mast",((-180,180),(-15,85),(1,8)))):
            if name in move:
                values=move.pop(name)
                if not isinstance(values,list) or len(values)!=3:
                    raise InvalidMove(name+" expects three numbers.")
                settings[name] = [number(x,*bound) for x,bound in zip(values,limits)]
        seconds = number(move.pop("seconds",2. if move or "base" in settings else 0.),0.,65.)
        _, queue = prepare(move,29)
        if queue:
            self.queue = {self.tick+t:row for t,row in queue.items()}
        if "base" in settings:
            self.cell.base.command(*settings["base"])
        if "mast" in settings:
            self.cell.base.aim(settings["mast"])
        self.result["moves"] += 1
        count=round(seconds/.02)
        faults = len(self.cell.faults)
        for i in range(count+1):
            row=self.queue.pop(self.tick,{})
            for side, arm in self.cell.arms.items():
                if "speed" in row:
                    arm.maxstep[:] = self.rates[side]*row["speed"]
                if side in row:
                    arm.target[:] = self.bot._targets(side,row[side])
            if i==count or time.monotonic()>=self.end:
                return i
            self.cell.step({})
            self.tick+=1
            if self.tick%5==0 or self.cell.task.partition(".")[0] in FAMILIES:
                self.frame()
            if len(self.cell.faults)>faults:
                self.queue.clear()
                return i+1
            if self.cell.done:
                return i+1

    def dispatch(self, req):
        if "reset" in req:
            raise InvalidMove("No scene reset is available. Inspect or move in the current scene.")
        req = dict(req)
        req.pop("intent", None)
        if "depth" in req:
            return [note(dumps(read_pixels(req, self.depth)))]
        if "plan" in req:
            plan=req["plan"]
            if isinstance(plan,dict) and isinstance(plan.get("code"),str):
                req["plan"] = dict(plan,code=self.prefix+plan["code"])
            code,args,execute,timeout=unpack_live(req,self.code,self.end-time.monotonic())
            try:
                result, memory=evaluate(code,self.obs,geometry("sharpa"),args,self.jpeg,self.depth,
                                        timeout_s=timeout,memory=self.memory)
            except ScriptError as exc:
                raise InvalidMove("Script: "+str(exc)) from exc
            self.code, self.memory = code,memory
            if not execute:
                return [note(dumps(result))]
            allowed={"seconds","base","mast","trajectory","speed","left","right"}
            if type(result) is not dict or set(result)-allowed:
                raise InvalidMove("Expected motion targets.")
            req=result
        previous = len(self.cell.faults)
        ticks = self.advance(req)
        answer = self.capture(req, ticks)
        for fault in self.cell.faults[previous:]:
            cause = fault["name"].replace("_"," ")
            status = "" if fault["recoverable"] else " Permanent process error."
            answer.append(note(f"Fault at {fault['time_s']:.3f} s. {cause}.{status} "
                               "Queued motion cancelled. Continue from the observed state."))
        return answer


def worker(folder,task,seed,warm,legacy_frames=0,impact_frames=0,legacy_floor=False,grid_limit_um=None):
    preflight()
    # Native engine warnings otherwise share stdout with the JSON reply stream.
    mujoco.set_mju_user_warning(lambda msg: print(msg,file=sys.stderr,flush=True))
    folder.mkdir(parents=True,exist_ok=True)
    trial=Trial(folder,task,seed)
    if trial.cell.rigid_impacts and legacy_floor:
        trial.cell._physics_step.enabled = False
        trial.result["rigid_impacts"] = False
    if task.startswith("tem_bench."):
        if grid_limit_um is not None:
            trial.cell._physics_step.set_grid_limit(grid_limit_um)
            trial.result["grid_limit_um"] = grid_limit_um
        trial.result["adaptive_after_frames"] = legacy_frames
        trial.result["impact_after_frames"] = impact_frames
    with gzip.open(folder/"motion.jsonl.gz","wt",compresslevel=2) as trial.record:
        items=[note(trial.prompt),*trial.capture()]
        if warm:
            joint_eval.save(folder/"initial.json",items)
            joint_eval.save(folder/"result.json",trial.result)
            trial.bot.close()
            return
        epoch=float(sys.stdin.readline())
        trial.end=time.monotonic()+epoch-time.time()
        joint_eval.save(folder/"result.json",trial.result)
        for row in sys.stdin:
            if time.monotonic()>=trial.end:
                break
            request=json.loads(row)
            if task.startswith("tem_bench."):
                trial.cell._physics_step.adaptive = trial.result["frames"] >= legacy_frames
                trial.cell._physics_step.impact = trial.result["frames"] >= impact_frames
            trial.log(request=request)
            trial.result["calls"]+=1
            try:
                reply=dict(success=True,contentItems=trial.dispatch(request))
            except InvalidMove as e:
                trial.log(invalid=str(e))
                reply=dict(success=False,contentItems=[note(str(e))])
            if trial.result["success"]:
                trial.result["reason"]="success"
            trial.result["elapsed_s"] = round(time.monotonic()+trial.budget-trial.end,2)
            joint_eval.save(folder/"result.json",trial.result)
            reply["contentItems"].append(trial.status())
            print(dumps(None if trial.result["success"] else reply),file=sys.__stdout__,flush=True)
    trial.bot.close()


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("task")
    parser.add_argument("seed",type=int)
    parser.add_argument("--warm",action="store_true")
    parser.add_argument("--legacy-frames",type=int,default=0,
                        help="Number of TEM bench exposures recorded before adaptive contact refinement")
    parser.add_argument("--impact-frames",type=int,default=0,
                        help="Number of exposures recorded before the improved impact solver")
    parser.add_argument("--legacy-floor",action="store_true",
                        help="Continue a trial recorded before rigid drop contacts were introduced")
    parser.add_argument("--grid-limit-um",type=float,help="Maximum grid overlap in the recorded run")
    args=parser.parse_args()
    with contextlib.redirect_stdout(sys.stderr):
        worker(args.folder,args.task,args.seed,args.warm,args.legacy_frames,
               args.impact_frames,args.legacy_floor,args.grid_limit_um)
