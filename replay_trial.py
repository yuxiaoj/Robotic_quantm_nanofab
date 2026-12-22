"""Check a published robot trial by re-executing its controls in the Python kit."""
from argparse import ArgumentParser
import gzip
import hashlib
import json
from pathlib import Path
import sys
from zipfile import ZipFile

import mujoco
from mobile_lab.cell import Cell
from mobile_lab.evaluation import Trial
from evaluations.cypher.robot import Robot
from rooms.recording import output_file


class MeasuredCell(Cell):
    """Observe the solved contacts at the end of each 20 ms command tick."""
    def __init__(self, task, seed):
        from mobile_lab.handling.forces import HandLoads
        super().__init__(task, seed)
        self.hand_loads = HandLoads(self)

    def step(self, commands):
        super().step(commands)
        self.hand_loads.sample()


class Playback(Trial):
    """Use the trial's trajectory queue and control loop without model calls."""
    def __init__(self, task, seed, *, measured=False):
        self.cell = (MeasuredCell if measured else Cell)(task,seed)
        self.bot = Robot(self.cell,renderer="deferred")
        self.rates = {side:arm.maxstep.copy() for side,arm in self.cell.arms.items()}
        self.result = {"moves":0}
        self.end = float("inf")
        self.queue = {}
        self.tick = 0

    def frame(self):
        # Compare state at the camera exposures in the public archive.
        pass


def verify(archive, number, loads=None, chip=None):
    with ZipFile(archive) as f:
        result=json.loads(f.read("result.json"))
        with f.open("observations.jsonl.gz") as stream, gzip.open(stream) as rows:
            return verify_rows(result,map(json.loads,rows),number,loads,chip)


def verify_rows(result, rows, number, loads=None, chip=None):
    """Replay a stream of captures and check every recorded state and grade."""
    if mujoco.__version__!=result["mujoco"]:
        raise ValueError("This recording used MuJoCo "+result["mujoco"])
    trial=Playback(result["task"],result["seed"],measured=loads is not None)
    cell=trial.cell
    if cell.rigid_impacts:
        cell._physics_step.enabled = result.get("rigid_impacts", False)
    if cell.task.startswith("tem_bench."):
        cell._physics_step.set_grid_limit(result.get("grid_limit_um"))
    from physical_em import FAMILIES
    from physical_em.inspection import contact_pairs, task_geoms
    selected = task_geoms(cell.m) if cell.task.split(".")[0] in FAMILIES else None
    if chip is not None:
        from mobile_lab.handling.drops import ChipContacts
        chip_contacts = ChipContacts(cell)
        cell._physics_step = chip_contacts.step
    seen=0
    refinement = result.get("adaptive_after_frames")
    impact = result.get("impact_after_frames")
    for row in rows:
        if row["attempt"]!=number:
            continue
        if row["action"] is not None:
            if cell.task.startswith("tem_bench."):
                cell._physics_step.adaptive = refinement is not None and row["i"] >= refinement
                cell._physics_step.impact = impact is not None and row["i"] >= impact
            # The final observation can occur partway through a request.
            action=dict(row["action"],seconds=.02*row["ticks"])
            if trial._advance(action)!=row["ticks"]:
                raise ValueError(f'Unexpected stop at observation {row["i"]}')
        cell.refresh()
        cell.display()
        cell.tactile.begin_move()
        expected=row["grade"]
        actual=cell.score()
        sig=hashlib.sha256(cell.d.qpos.tobytes()+cell.d.qvel.tobytes()).hexdigest()
        if sig != row["digest"]:
            raise ValueError(f'Pose/velocity hash differs at observation {row["i"]}')
        if "contacts" in row and contact_pairs(cell,selected) != row["contacts"]:
            raise ValueError(f'Contact forces differ at observation {row["i"]}')
        for key in expected:
            if actual[key] != expected[key]:
                raise ValueError(f'Grade {key} differs at observation {row["i"]}')
        seen+=1
    trial.bot.close()
    if not seen:
        raise ValueError(f"No observations for attempt {number}")
    evidence = dict(task=result["task"],seed=result["seed"],attempt=number,observations=seen,
                    ticks=trial.tick,success=actual["success"],simulated_s=actual["time_s"])
    if loads is not None:
        payload = dict(evidence, **cell.hand_loads.summary())
        with output_file(loads) as path, gzip.open(path,"wt") as out:
            json.dump(payload,out,separators=(",",":"),allow_nan=False)
    if chip is not None:
        chip_contacts.save(chip)
    return evidence


if __name__=='__main__':
    mujoco.set_mju_user_warning(lambda msg: print(msg, file=sys.stderr))
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("archive",type=Path,help="Published trial ZIP")
    parser.add_argument("attempt",type=int,help="Number of the attempt")
    parser.add_argument("--loads",type=Path,help="Write a verified tweezer load history as gzipped JSON")
    parser.add_argument("--chip",type=Path,help="Save 1 ms pickup-bench chip positions and contacts as a NumPy NPZ file")
    args=parser.parse_args()
    print(json.dumps(verify(args.archive,args.attempt,args.loads,args.chip)))
