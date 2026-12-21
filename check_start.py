"""Replay a passing trial with this layout and optional tweezer parameter changes."""
from argparse import ArgumentParser
import gzip
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

import mujoco as mj
from replay_trial import Playback


def adjust_tools(cell, variant):
    """Change one parameter family for an open-loop sensitivity test."""
    if cell.task != "tweezer.transfer":
        raise ValueError("Tool parameter changes require a wafer-and-chip transfer trial")
    model = cell.m
    if variant in ("softer", "stiffer"):
        for j in range(model.njnt):
            name = model.joint(j).name
            if name.startswith("tool") and "/bend_" in name:
                model.jnt_stiffness[j] *= .75 if variant == "softer" else 1.25
    elif variant in ("handle", "tip", "taper"):
        # Change only the sliding coefficient. Leave rolling and torsional
        # friction, damping and contact priorities at their recorded values.
        regions = {"handle":("/heel", "/grip_", "/spring_"),
                   "tip":("/tip_",), "taper":("/taper_", "/neck_")}
        for g in range(model.ngeom):
            name = model.geom(g).name
            if name.startswith("tool") and any(part in name for part in regions[variant]):
                model.geom_friction[g,0] *= .5
    else:
        raise ValueError(variant)


def check(archive, variant=None):
    with ZipFile(archive) as source:
        prior = json.loads(source.read("result.json"))
        records = gzip.decompress(source.read("observations.jsonl.gz"))
    assert mj.__version__ == prior["mujoco"]
    attempt = prior["attempts"][-1]
    assert attempt["grade"]["success"]
    trial = Playback(prior["task"], prior["seed"])
    cell = trial.cell
    if variant:
        adjust_tools(cell, variant)
    first_difference = None
    samples = 0
    for record in map(json.loads, records.splitlines()):
        if record["attempt"] != attempt["n"]:
            continue
        if record["action"] is not None:
            trial._advance(dict(record["action"], seconds=.02*record["ticks"]))
        cell.refresh()
        cell.display()
        cell.tactile.begin_move()
        signature = hashlib.sha256(cell.d.qpos.tobytes() + cell.d.qvel.tobytes()).hexdigest()
        if first_difference is None and signature != record["digest"]:
            first_difference = record["i"]
        samples += 1
        if cell.done:
            break
    trial.bot.close()
    return dict(task=prior["task"], seed=prior["seed"], attempt=attempt["n"], variant=variant,
                observations=samples, first_difference=first_difference,
                expected=len(attempt["samples"]), grade=cell.score())


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("trial",type=Path)
    parser.add_argument("--variant",choices=["softer","stiffer","handle","tip","taper"],
                        help="Use 75%% or 125%% spring stiffness, or halve sliding friction on a surface")
    parser.add_argument("--thickness-um",type=int,choices=(300,525,725),
                        help="Rebuild the pickup chip at this silicon thickness in micrometres")
    args = parser.parse_args()
    # Set the shared dimension only in this standalone process, before the
    # geometry, mass, initial support height and clearance test are built.
    if args.thickness_um:
        from mobile_lab.handling import THICKNESS
        THICKNESS["chip"] = args.thickness_um / 1e6
    result = check(args.trial,args.variant)
    if args.thickness_um:
        if result["task"] != "tweezer.transfer":
            parser.error("--thickness-um applies to the wafer-and-chip pickup bench")
        result["thickness_um"] = args.thickness_um
    print(json.dumps(result, indent=2))
