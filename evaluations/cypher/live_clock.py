"""One owner of MuJoCo state. No model calls, image encoding or policy code here."""
from contextlib import contextmanager
import math
import multiprocessing as mp
import time
import traceback

from afm_eval import score
from robot import SIDES, STEP, InvalidMove, Robot, number
from webcam import WebCamera
from numerics import CypherStep
from robotics.workcells.dual import DualCell
import mujoco as mj


LAG_LIMIT_S = 0.50  # wall seconds; a host that cannot keep pace is not a policy failure
MAX_AT = 300.


def prepare(cmd, n):
    """Validate the entire joint sequence before publishing any of it."""
    if type(cmd) is not dict:
        raise InvalidMove("Expected a joint command or trajectory.")
    wait = round(number(cmd.get("seconds", 0), 0, 5) / STEP)
    if "trajectory" in cmd:
        rows = cmd["trajectory"]
        if (set(cmd)-{"seconds","trajectory"} or type(rows) is not list or
                not 1 <= len(rows) <= 15001):
            raise InvalidMove("Use trajectory and optional seconds only, with 1 to 15001 updates.")
    else:
        if set(cmd)-{"seconds","speed",*SIDES}:
            raise InvalidMove("Expected joint targets, trajectory or seconds.")
        rows = [dict(cmd, at=0)]
        rows[0].pop("seconds", None)
    updates = {}
    last = -1
    for row in rows:
        if type(row) is not dict or set(row)-{"at","speed",*SIDES}:
            raise InvalidMove("Each update accepts at, speed and joint targets.")
        tick = round(number(row.get("at"), 0, MAX_AT) / STEP)
        if tick <= last or last == -1 and tick != 0:
            raise InvalidMove("Start at 0 and increase at by distinct 20 ms ticks.")
        last = tick
        if "speed" in row:
            number(row["speed"], .001, 1.)
        for side in SIDES:
            if side not in row: continue
            command = row[side]
            if type(command) is not dict or set(command) != {"joints"}:
                raise InvalidMove(f"{side}: only joints are accepted.")
            pairs = command["joints"]
            if type(pairs) is not list or len(pairs) > n:
                raise InvalidMove("Expected a list of joint index/angle pairs")
            seen = set()
            for pair in pairs:
                if type(pair) is not list or len(pair) != 2:
                    raise InvalidMove("Expected [index, angle]")
                i,v = pair
                if type(i) is not int or not 0 <= i < n or i in seen:
                    raise InvalidMove(f"Use unique integer joint indices 0 to {n-1}")
                seen.add(i)
                number(v,-10.,10.)
        if len(row)>1 or "trajectory" in cmd:
            updates[tick] = row
    return wait, updates


class World:
    def __init__(self, task, seed, hand, rate):
        self.cell = DualCell(task,seed,profile="yam7-"+hand,visual=True,force_only=True)
        self.cell.sim.solver_step = CypherStep(self.cell.m,self.cell.d)
        self.bot = Robot(self.cell,"deferred")
        self.rates = {s:a.maxstep.copy() for s,a in self.cell.arms.items()}
        self.seed, self.rate = seed, rate
        self.episode = self.tick = 0
        self.started = None
        self.queue = {}

    def start(self):
        if self.episode:
            self.cell.sim.solver_step.events.clear()
            for s,a in self.cell.arms.items():
                a.maxstep = self.rates[s]
            self.cell.reset(self.seed)
        if self.cell.done:
            raise RuntimeError("Invalid initial AFM state")
        self.queue.clear()
        self.episode += 1
        self.tick = self.late = 0
        self.peak_lag = 0.
        self.origin = time.monotonic()
        return self.capture()

    def apply(self, row):
        for s,a in self.cell.arms.items():
            if "speed" in row:
                a.maxstep = self.rates[s]*row["speed"]
            for i,v in row.get(s,{}).get("joints",()):
                lo,hi = a.limits[i]
                a.target[i] = min(hi,max(lo,v))

    def schedule(self, updates):
        if updates:
            self.queue = updates
            self.offset = self.tick
            self.apply(self.queue.pop(0))

    def advance(self):
        self.cell.step({})
        self.tick += 1
        if not self.cell.done and self.queue:
            row = self.queue.pop(self.tick-self.offset,None)
            if row is not None: self.apply(row)
        if self.cell.done:
            if self.cell.success: return "success"
            if self.cell.failure in ("excess_force", "direct_sample_contact"):
                return self.cell.failure
            raise RuntimeError("Unexpected force-only stop")

    def capture(self, cause=None, applied=None):
        from retry import measured_load
        c = self.cell
        # mj_step computes transforms before integration. Refresh the poses
        # without a new solve; preserve contact measurements of the last ms.
        mj.mj_kinematics(c.m,c.d)
        mj.mj_camlight(c.m,c.d)
        obs = self.bot.state()
        wall = time.monotonic() if self.tick else self.origin
        event = dict(episode=self.episode, obs=obs, cause=cause, applied_s=applied,
                     sample_wall_s=round(wall-self.started,6) if self.started else 0.,
                     peak_lag_s=round(self.peak_lag,6), late_ticks=self.late,
                     render=WebCamera.snapshot(c,obs), grade=score(c),
                     touch={s:measured_load(c.tactile,s) for s in SIDES},
                     retries=list(c.sim.solver_step.events))
        c.tactile.begin_move()  # next peak includes the entire deliberation interval
        return event


def _worker(pipe, revision, task, seed, hand, seconds, rate):
    """Commands take effect at a boundary no earlier than their submission.

    A reset cancels queued updates. A request from an old episode receives
    the failure and reset frames instead of moving the new scene.
    """
    from retry import instructions, tool
    try:
        w = World(task, seed, hand, rate)
        n = w.cell.arms["right"].n
        pipe.send((w.start(), w.cell.spec["id"], tool(n, live=True),
                   instructions(w.bot,task,seconds,rate=rate)))
        w.started = w.origin = pipe.recv()
        end = w.started + seconds
        dt = STEP / rate
        pending = []
        request = applied = stop = None
        while True:
            # Each completed physics tick has an absolute monotonic deadline.
            # Never drop steps, run ahead of the clock or backdate a command.
            due = w.origin + round(w.cell.d.time,3)/rate
            delay = due - time.monotonic()
            if delay > 0: time.sleep(delay)
            lag = max(0.,time.monotonic()-due)
            w.peak_lag = max(w.peak_lag,lag)
            w.late += int(lag>dt)
            if lag > LAG_LIMIT_S:
                raise RuntimeError(f"Physics clock {lag:.3f} s behind; host cannot sustain {rate:g}x")
            if not stop and w.origin + (w.tick+1)*dt > end+1e-8:
                delay = end-time.monotonic()
                if delay>0: time.sleep(delay)
                stop = "wall_timeout"
            if not stop and request is None and pipe.poll():
                epoch, sent, op, wait, updates = pipe.recv()
                if pending or epoch != w.episode:
                    pipe.send((False,pending))
                    pending = []
                elif op == "sync" and sent >= end:
                    request = (math.inf,op,0,None)  # finish ticks up to cutoff
                elif op == "sync":
                    raise RuntimeError("No outstanding clock event")
                else:
                    start = max(w.tick,math.ceil((sent-w.origin)/dt))
                    request = (start,op,wait,updates)
            if not stop and request is not None:
                start,op,wait,updates = request
                if w.tick == start:
                    if op == "move":
                        w.schedule(updates)
                        applied = round(w.tick*STEP,3)
                    elif op in ("agent_reset","agent_stopped"):
                        stop = op
                    else:
                        raise RuntimeError("Invalid clock request")
                if not stop and w.tick == start+wait:
                    pipe.send((True,[w.capture(applied=applied)]))
                    request = applied = None
            if stop:
                accepted = applied is not None or stop in ("agent_reset","agent_stopped")
                pending.append(w.capture(stop,applied))
                restart = None
                if stop not in ("success","wall_timeout") and time.monotonic()<end:
                    revision.value = 0  # reset in progress; agent's epoch is stale
                    restart = w.start()
                if restart is None or w.origin >= end:
                    pending[-1]["outcome"] = "success" if stop=="success" else "wall_timeout"
                    revision.value = -1
                    if request is None: pipe.recv()
                    pipe.send((accepted,pending))
                    return
                pending.append(restart)
                revision.value = w.episode
                if request is not None:
                    pipe.send((accepted,pending))
                    pending = []
                request = applied = stop = None
                continue
            stop = w.advance()
    except EOFError:
        pass
    except Exception:
        revision.value = -1
        pipe.send(traceback.format_exc())
    finally:
        pipe.close()


class Clock:
    def __init__(self, pipe, proc, revision):
        self.pipe,self.proc,self.revision = pipe,proc,revision

    @property
    def episode(self):
        return self.revision.value if self.proc.is_alive() else -1

    def read(self):
        packet = self.pipe.recv()
        if isinstance(packet,str):
            raise RuntimeError(packet)
        return packet

    def start(self):
        stamp = time.monotonic()
        self.pipe.send(stamp)
        return stamp

    def request(self, epoch, op="sync", wait=0, updates=None):
        try:
            self.pipe.send((epoch,time.monotonic(),op,wait,updates))
        except BrokenPipeError:
            pass  # read the private worker error, never send it to the policy
        return self.read()


@contextmanager
def clock(task, seed, hand, seconds, rate):
    ctx = mp.get_context("spawn")
    pipe, peer = ctx.Pipe()
    revision = ctx.RawValue("i",1)
    proc = ctx.Process(target=_worker,args=(peer,revision,task,seed,hand,seconds,rate))
    proc.start()
    peer.close()
    try:
        yield Clock(pipe,proc,revision)
    finally:
        pipe.close()
        proc.join(1.)
        if proc.is_alive():
            proc.terminate()
            proc.join()
