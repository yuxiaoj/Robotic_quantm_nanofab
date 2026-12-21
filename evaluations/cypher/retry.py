"""Continuous Cypher trials. A fresh policy thread and one wall budget per task."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import math
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

# A spawned physics worker inherits a path also containing benchmarks/run.py.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from run import (DEPTH_GUIDE, HERE, MODEL, EFFORT, TASKS, InvalidMove, Robot,
                 dumps, public_frame, read_pixels, session, tool_spec)
from afm_eval import _CHIP, _CONTACT
from live_clock import LAG_LIMIT_S, MAX_AT, clock, prepare
from webcam import WebCamera
import joint_policy
from robot import DIGITS, SIDES
from robotics.workcells.afm_force import LIMIT_N


def tool(n, *, legacy_ik=False, live=False):
    t = deepcopy(tool_spec(False,legacy_ik=legacy_ik))
    props = t["inputSchema"]["properties"]
    for side in SIDES:
        q = props[side]["properties"]["joints"]
        q.update(maxItems=n, description=f"Pairs [joint index 0..{n-1}, absolute angle in radians].")
    props["speed"] = {"type": "number", "minimum": .001, "maximum": 1,
                      "description": "Joint speed as a fraction of the nominal limit for this move."}
    props["reset"] = {"type": "boolean", "description": "Use only reset:true to abandon the attempt."}
    t["description"] += " Moves include force and fingertip readings. A force failure resets automatically."
    if live:
        assert not legacy_ik
        props["seconds"].update(minimum=0, description="Optional delay before sampling (default 0).")
        props["speed"]["description"] = "Fraction of nominal joint target rate. Persists until changed."
        point = {s:props[s] for s in (*SIDES,"speed")}
        point["at"] = dict(type="number", minimum=0, maximum=MAX_AT)
        props["trajectory"] = dict(type="array",minItems=1,maxItems=15001,
            description="Updates at offsets in seconds. Start at 0; one per 20 ms tick.",
            items=dict(type="object",additionalProperties=False,properties=point,required=["at"]))
        props["plan"] = joint_policy.LIVE_SCHEMA
        t["description"] = ("Physics runs continuously. Supply joint angles or a trajectory; "
                            "{} takes a fresh observation. Optional seconds delays the observation. "
                            "Use plan alone for your own computations, depth alone to sample the "
                            "last frame, or reset:true alone to start over.")
    elif not legacy_ik:
        props["plan"] = joint_policy.SCHEMA
        t["description"] += (" Joint targets only. Optionally supply plan alone to calculate targets "
                             "in Python. plan.execute:true sends the returned joint command.")
    return t


def instructions(bot, task, seconds, *, rate=None):
    chip = ("Use the tweezers to pick up the chip with both tips (edge pinch, or vertical "
            "pinch at a supported overhang). Leave it flat and face up, with both tips "
            "more than 12 mm clear of its center after placement.")
    goal = TASKS[task].replace(_CHIP, chip).replace(_CONTACT, "").strip()
    brand = bot.cell.arms["right"].meta["hand"].title()
    intro = (goal + " Maintain the final condition for at least 0.30 simulated seconds.\n"
            f"Use the YAM-7 Duo with {brand} hands. Finish the task by operating the robot. "
            "A direct robot touch of the chip ends the attempt. A measured normal load must never rise "
            f"strictly above {LIMIT_N:g} N. A failure ends the move immediately. You receive "
            "the failed observation and the reset observation, then retry in this same conversation. "
            'You can also request {"reset":true} to start over. Each reset restores the same scene. '
            f"You have {seconds/60:g} minutes of total wall time including retries and deliberation. ")
    if rate is not None:
        touch = bot.cell.tactile.manual().replace("over the whole last timed command",
                  "since the previous camera observation").replace("during that command","in that interval")
        return (intro + f"Physics runs at {rate:g} simulated seconds per wall second, including "
                "while you think, run code or wait for images. Targets persist; objects can fall. "
                "A force failure cancels queued commands and resets immediately. If it occurred "
                "since your last reply, the next call returns the failure and reset instead of "
                "applying your stale command. Keep working until success or time runs out.\n"
                + touch + DEPTH_GUIDE.replace("Queries count toward the call limit, but advance no time.",
                                               "The scene keeps running during pixel queries.")
                + Robot.manual(bot,live=True) + "\n"
                'Send {"right":{"joints":[[0,0.4],[14,0.3]]}} or a trajectory such as '
                '{"trajectory":[{"at":0,"left":{"joints":[[7,0.1]]}},'
                '{"at":0.5,"right":{"joints":[[8,0.2]]}}]}. '
                'Times "at" are seconds from application, rounded to distinct 20 ms ticks '
                '(start at 0, up to 300 s). New targets or speed replace the outstanding queue. '
                'Optional speed (0.001–1, initially 1) scales both sides’ nominal 1 rad/s '
                'target rate until changed or reset. The last target holds after a queue ends. '
                'Supply {} for fresh observations without cancelling a trajectory. '
                'Optional "seconds" (0–5) waits that long AFTER submission before sampling '
                'the scene; it does not stop the robot. Check the observation timestamp and age.\n'
                + joint_policy.LIVE_GUIDE)
    return (intro + "Only moves advance scene time. Keep working until success or time runs out.\n"
            + bot.cell.tactile.manual() + "\n"
            + DEPTH_GUIDE.replace("Queries count toward the call limit, but advance no time.", "")
            + bot.manual() + "\n"
            'A move may include "speed" (0.001 to 1, default 1): multiply the joint rate limits '
            "of both arms and hands by this fraction for this move only. The position targets persist."
            + ("" if bot.legacy_ik else joint_policy.GUIDE))


def measured_load(sensor, side):
    data = sensor.observe(side)
    if (set(data) != {"normal_N","peak_N","peak_part","pads"} or
            data["peak_part"] is not None and data["peak_part"] not in sensor.parts[side] or
            set(data["pads"]) - set(DIGITS)):
        raise ValueError("Unexpected contact observation")
    for pad in data["pads"].values():
        if set(pad) != {"normal_N","peak_N","force_N","shear_N","center_mm","R_hand"}:
            raise ValueError("Unexpected fingertip reading")
    return data


def note(text):
    return dict(type="inputText", text=text)


def user_message(items):
    return [dict(type="image",url=item["imageUrl"],detail="high") if "imageUrl" in item
            else dict(type="text",text=item["text"]) for item in items]


class ClockStopped(Exception):
    pass


class Trial:
    def __init__(self, root, task, seed, seconds, hand, rate=1.):
        if not .1<=rate<=1 or seconds<1:
            raise ValueError("Expected rate 0.1–1 and at least one wall second.")
        self.folder = root / task
        self.folder.mkdir(parents=True, exist_ok=False)
        for name in ("rgb","depth"):
            (self.folder/name).mkdir()
        self.i = -1
        self.started = self.agent = self.camera = self.ep = None
        self.hand, self.code, self.obs = hand, None, None
        self.memory = {}
        self.calculating = False
        self.result = dict(task=task, seed=seed, profile="yam7-"+hand, job=os.getenv("SLURM_JOB_ID"),
            status="running", renderer="live", contact_rule="force_only", force_limit_N=LIMIT_N,
            cause=None, error=None, thread=None, model=MODEL, effort=EFFORT, protocol="d415_tactile",
            action_space=joint_policy.LIVE_SPACE, sim_rate=rate, lag_limit_s=LAG_LIMIT_S,
            previews=0, scripted_moves=0, discarded=0,
            attempts=0, moves=0, queries=0, max_wall_s=seconds, initial=None, final=None, episodes=[])

    def wall(self):
        return 0. if self.started is None else time.monotonic() - self.started

    def remaining(self):
        return max(0., self.result["max_wall_s"] - self.wall())

    def log(self, entry):
        entry.update(episode=self.ep["episode"],wall_s=round(self.wall(),3))
        self.trace.write(dumps(entry)+"\n")

    def save(self):
        if self.agent:
            self.result["usage_reported"] = self.agent.usage
        self.result["elapsed_s"] = round(self.wall(),3)
        tmp = self.folder/"result.tmp"
        tmp.write_text(dumps(self.result)+"\n")
        tmp.replace(self.folder/"result.json")

    def frames(self, events, action=None, scripted=False):
        """Render immutable snapshots. Only allowlisted sensor data enters a reply."""
        items = []
        r = self.result
        for event in events:
            cause, grade, applied = event["cause"],event["grade"],event["applied_s"]
            start = self.ep is None or event["episode"] != self.ep["episode"]
            if start:
                if r["initial"] is None:r["initial"] = grade
                self.ep = dict(episode=event["episode"], initial=grade, moves=0,
                               start_wall_s=event["sample_wall_s"],end_wall_s=None,cause=None)
                r["episodes"].append(self.ep)
                items.append(note(f"Start of attempt {self.ep['episode']}. Current observations:"))
            ep = self.ep
            r["final"] = ep["final"] = grade
            ep.update(solver_retries=event["retries"],peak_lag_s=event["peak_lag_s"],
                      late_ticks=event["late_ticks"])
            if cause:
                ep.update(cause=cause,end_wall_s=event["sample_wall_s"])
                if "outcome" in event:r["cause"] = event["outcome"]
            obs = event["obs"]
            ticks = 0 if start else math.ceil(round((obs["time_s"]-self.obs["time_s"])*1000)/20)
            self.i += 1
            self.jpeg = {}
            cmd = action if applied is not None else None if start else {}
            rgb,z = self.camera.render(obs,event["render"])
            media,entry,self.depth = public_frame(None,self.folder,self.i,cmd,ticks,False,
                                                   frozen=(obs,rgb,z),jpeg=self.jpeg)
            for side in SIDES:obs[side]["tactile"] = event["touch"][side]
            high = max(obs[s]["tactile"]["peak_N"] for s in SIDES)
            if cause != "direct_sample_contact" and (high>LIMIT_N) != (cause=="excess_force"):
                raise RuntimeError("Observed load and stop disagree")
            media[0] = note(dumps(obs))
            self.obs,self.sampled = obs,event["sample_wall_s"]
            if applied is not None:
                r["moves"] += 1
                ep["moves"] += 1
                if scripted:
                    r["scripted_moves"] += 1
                    entry["scripted"] = True
            self.log(dict(entry,call=r["attempts"],cause=cause,applied_s=applied,
                          sample_wall_s=self.sampled,withheld=bool(r["cause"] or not self.remaining())))
            if cause:
                print(r["task"],ep["episode"],cause,ep["moves"],"commands at",obs["time_s"],flush=True)
            if cause == "direct_sample_contact":
                msg = "The robot touched the chip. Use only the tweezer tips after reset."
                self.log(dict(feedback=msg,call=r["attempts"]))
                items.append(note(msg))
            if cause in ("excess_force","agent_stopped"):
                msg = (f"Attempt {ep['episode']} failed: {high} N exceeded {LIMIT_N:g} N. "
                       "The move ended. These are the readings at the failure, before reset:"
                       if cause=="excess_force" else
                       "The task was not completed before your turn ended. Retry after reset.")
                self.log(dict(feedback=msg,call=r["attempts"]))
                items.append(note(msg))
            items.extend(media)
        return items

    def changed(self):
        return self.clock.episode != self.ep["episode"] or not self.remaining()

    def exchange(self, op="sync", cmd=None, scripted=False, call=False):
        wait,updates = prepare(cmd,self.n) if op=="move" else (0,None)
        accepted,events = self.clock.request(self.ep["episode"],op,wait,updates)
        if not events:raise RuntimeError("Clock returned no snapshot")
        if call:
            if not accepted:
                self.log(dict(discarded=True,call=self.result["attempts"]))
                self.result["discarded"] += 1
            elif op=="agent_reset":
                self.log(dict(reset=True,call=self.result["attempts"]))
        items = self.frames(events,cmd,scripted)
        if call and not accepted:
            items.append(note("Your last request was discarded because its attempt had ended."))
        return accepted,items

    def act(self, action):
        # Check epoch here, after calculations, and in the clock process itself.
        if self.changed():return self.exchange(call=True)
        if not isinstance(action,dict):
            raise InvalidMove("Expected a move, depth query or reset.")
        if "depth" in action:
            reading = read_pixels(action,self.depth)
            self.result["queries"] += 1
            self.log(dict(i=self.i, depth_query=reading, call=self.result["attempts"], withheld=False))
            return True,[note(dumps(reading))]
        if "reset" in action:
            if set(action) != {"reset"} or action["reset"] is not True:
                raise InvalidMove("Use reset:true alone.")
            return self.exchange("agent_reset",call=True)
        if "plan" not in action:
            return self.exchange("move",action,call=True)

        memory = self.memory.copy()
        self.calculating = True
        try:
            signal.setitimer(signal.ITIMER_REAL,.25,.25)
            code,output,execute = joint_policy.calculate_live(
                action,self.obs,self.hand,self.code,self.jpeg,self.depth,
                timeout_s=self.remaining(),memory=memory)
        finally:
            signal.setitimer(signal.ITIMER_REAL,0)
            self.calculating = False
        if self.changed():return self.exchange(call=True)
        if execute:
            self.output = output
            accepted,items = self.exchange("move",output,scripted=True,call=True)
        else:
            self.result["previews"] += 1
            self.log(dict(call=self.result["attempts"],preview=output))
            accepted,items = True,[note(dumps(output))]
        if accepted:self.code,self.memory = code,memory
        return accepted,items

    def on_alarm(self,*_):
        # Only armed during an agent read or guest calculation. Never interrupt
        # a physics update, pipe response or recording. Success can arrive idle.
        if self.clock.episode < 0 or self.calculating and self.changed():
            raise ClockStopped()

    def status(self):
        return note(f"Latest frame at {self.obs['time_s']:.3f} s in attempt {self.ep['episode']} "
                    f"({max(0,self.wall()-self.sampled):.2f} wall s old). "
                    f"Wall time remaining: {int(self.remaining())} s.")

    def move(self, action):
        signal.setitimer(signal.ITIMER_REAL,0)
        if not self.remaining():raise ClockStopped()
        self.result["attempts"] += 1
        self.output = None
        self.log(dict(received=action,call=self.result["attempts"]))
        try:
            accepted,items = self.act(action)
        except ClockStopped:
            accepted,items = self.exchange(call=True)
        except InvalidMove as exc:
            if self.changed():
                accepted,items = self.exchange(call=True)
            else:
                entry = dict(invalid=str(exc),action=action,call=self.result["attempts"])
                if self.output is not None:entry["output"] = self.output
                self.log(entry)
                accepted,items = False,[note(str(exc))]
        # A limit can trip while the render is in flight. Deliver that event
        # and the reset too, without applying any more targets.
        if not self.result["cause"] and self.changed():
            _,extra = self.exchange()
            items.extend(extra)
        self.save()
        if self.result["cause"]:return None
        items.append(self.status())
        signal.setitimer(signal.ITIMER_REAL,.25,.25)
        return dict(success=accepted,contentItems=items)

    def run(self):
        # Preserve a single write offset through bursts of consecutive queries
        # on the shared filesystem. Flush each complete line for live replay.
        with (self.folder/"trace.jsonl").open("x",encoding="utf-8",buffering=1) as self.trace:
            self._run()

    def setup(self):
        from joint_fk import geometry
        from live_script import preflight
        r = self.result
        r["cli"] = subprocess.check_output(
            [os.getenv("CYPHER_CODEX","codex"),"--version"],text=True).strip()
        root = HERE.parents[1]
        r["viewer_commit"] = subprocess.check_output(
            ["git","rev-parse","HEAD"],cwd=root/"publish/github-sim",text=True).strip()
        sources = [*(HERE/k for k in ("retry.py","run.py","session.py","robot.py","afm_eval.py",
                   "webcam.py","web_capture.cjs","numerics.py","joint_policy.py","joint_fk.py",
                   "live_script.py","live_clock.py")), root/"005_afm"/"cypher_s.xml",
                   root/"benchmarks"/"sim.py", *(root/"robotics/workcells"/k for k in
                   ("afm_force.py","tactile.py","dual.py","runtime.py"))]
        (self.folder/"source").mkdir()
        r["runner_sha256"] = {}
        for path in sources:
            data = path.read_bytes()
            (self.folder/"source"/path.name).write_bytes(data)
            r["runner_sha256"][path.name] = hashlib.sha256(data).hexdigest()
        r["script_versions"] = preflight()
        model = dumps(geometry(self.hand))
        r["robot_geometry_sha256"] = hashlib.sha256(model.encode()).hexdigest()
        (self.folder/"robot-geometry.json").write_text(model)

    def _run(self):
        r = self.result
        self.save()
        previous = signal.signal(signal.SIGALRM,self.on_alarm)
        try:
            self.setup()
            with clock(r["task"],r["seed"],self.hand,r["max_wall_s"],r["sim_rate"]) as self.clock:
                first,task,spec,prompt = self.clock.read()
                self.n = len(first["obs"]["right"]["q_rad"])
                self.camera = WebCamera(task=task)
                (self.folder/"prompt.txt").write_text(prompt)
                (self.folder/"tool.json").write_text(dumps(spec))
                inputs = [note(prompt),*self.frames([first])]
                with session() as self.agent:
                    r.update(self.agent.start(spec))
                    r["start_utc"] = datetime.now(timezone.utc).isoformat()
                    self.started = self.clock.start()
                    self.save()
                    while not r["cause"]:
                        try:
                            signal.setitimer(signal.ITIMER_REAL,.25,.25)
                            self.agent.run(user_message(inputs),self.move,lambda s:self.log(dict(message=s)))
                        except ClockStopped:
                            pass
                        finally:
                            signal.setitimer(signal.ITIMER_REAL,0)
                        if not r["cause"]:
                            # Turn ended or physics reached a terminal state while
                            # Codex was still reasoning. Do not silently abandon it.
                            _,inputs = self.exchange("sync" if self.changed() else "agent_stopped")
                            inputs.append(self.status())
                            self.save()
            r["status"] = "finished"
        except Exception as exc:
            r.update(status="error",cause="infrastructure",error=f"{type(exc).__name__}: {exc}")
            raise
        finally:
            signal.setitimer(signal.ITIMER_REAL,0)
            signal.signal(signal.SIGALRM,previous)
            if self.ep and self.ep["cause"] is None:
                self.ep.update(cause=r["cause"],end_wall_s=round(self.wall(),3))
            self.save()
            if self.camera:self.camera.close()
            print(r["task"], r["status"],r["cause"],len(r["episodes"]),"attempts")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("task",choices=TASKS)
    parser.add_argument("--seed",type=int,default=0)
    parser.add_argument("--wall",type=int,default=7200)
    parser.add_argument("--rate",type=float,default=1.,
                        help="Fixed simulated seconds per wall second (default 1). Score rates separately.")
    parser.add_argument("--hand",choices=("sharpa","wuji"),default="sharpa")
    args = parser.parse_args()
    Trial(args.root,args.task,args.seed,args.wall,args.hand,rate=args.rate).run()
