"""Export measured item-only references and the reset room for review."""
import argparse
from itertools import groupby
from pathlib import Path

from .cell import Cell, author
from .process import WAFER_TASKS
from .process_demo import Stages
from .visuals import body_frame, landscape, save


def room(task, seed):
    if task.startswith("fab."):
        return "wafer-0" if task in WAFER_TASKS else "chip-0"
    return f"{task.split('.')[0]}-{seed}"


def reference(task, seed, model):
    example = Cell(task, seed, robot=False)
    names = [example.m.body(i).name for i in range(example.m.nbody)]
    assert names == model["bodies"][:len(names)], "Robot changed the instrument body indices"
    handler = author(task)
    monitor = example.monitor
    params = example.m, example.d, task, seed
    if task.startswith("fab."):
        steps = Stages(*params)
        monitor = steps.monitor
        views = steps.replay()
    elif task.startswith("screw."):
        views = handler.trajectory(*params)
    elif task == "probe.measure":
        views = handler.replay(*params,monitor=monitor)
    else:
        views = handler.replay(*params)

    frames = []
    for view in views:
        if task.startswith("tweezer."):
            monitor.update(.02)
        view["hide_robot"] = True
        liquid = monitor.frame() if hasattr(monitor, "frame") else None
        frames.append(dict(body_frame(example, moving_only=True, instruments=liquid,monitor=monitor), view=view))

    if task.startswith("screw."):
        from .assembly.reference import demonstration
        _, _, marks, grade = demonstration(task, seed)
        picks = list(marks.values())
    elif task.startswith("tweezer."):
        grade = monitor.score()
        groups = groupby(range(len(frames)), key=lambda i: frames[i]["view"]["title"])
        picks = [max(indices) for title, indices in groups
                 if title.startswith(("Close", "Hold", "Release"))]
    else:
        grade = monitor.score()
        picks = list(range(len(frames)))
    if not grade["success"]:
        raise ValueError((task, seed, grade))
    return grade, frames, picks


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    p.add_argument("task")
    p.add_argument("seed", type=int)
    p.add_argument("--room", action="store_true")
    args = p.parse_args()
    key = f"{args.task}-{args.seed}"
    doc = landscape(Cell(args.task, args.seed))
    if args.room:
        save(args.out/(room(args.task, args.seed)+".gz"), doc)
    grade, frames, picks = reference(args.task, args.seed, doc)
    save(args.out/(key+".json"), dict(grade=grade, picks=picks))
    save(args.out/(key+".gz"), [frames[i] for i in picks])
    if len(picks) < len(frames):
        save(args.out/(key+"-movement.gz"), frames)
    print(key, grade["success"], len(frames))
