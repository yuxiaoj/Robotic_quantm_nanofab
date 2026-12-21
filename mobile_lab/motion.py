"""Export every attempt in a robot trial for kinematic playback in the browser."""
import argparse
import gzip
import json
from pathlib import Path

import mujoco as mj
import numpy as np

from rooms.recording import output_file
from .cell import Cell


# 10 nm in a translational coordinate. Quaternions are normalized at playback.
SCALE = 100_000_000


def hierarchy(m):
    """Preserve joint order and local pivots, including the two-axis thread followers."""
    # BNC guides are invisible and disabled during every robot attempt.
    # Item demonstrations move them independently of the robot recordings.
    for index in np.flatnonzero(m.body_mocapid>=0):
        name = m.body(int(index)).name
        if (not name.startswith("probe/") or not name.endswith("/fixture")
                or m.body_geomnum[index] or m.eq_active0[m.equality(name).id]):
            raise ValueError("This recording format requires joint-driven bodies")
    bodies = []
    for i in range(m.nbody):
        joints = []
        first = int(m.body_jntadr[i])
        for j in range(first, first + m.body_jntnum[i]):
            index = int(m.jnt_qposadr[j])
            kind = mj.mjtJoint(int(m.jnt_type[j])).name.removeprefix("mjJNT_").lower()
            joints.append(dict(kind=kind, at=index, ref=float(m.qpos0[index]),
                               axis=m.jnt_axis[j].tolist(), pivot=m.jnt_pos[j].tolist()))
        bodies.append(dict(parent=int(m.body_parentid[i]), pos=m.body_pos[i].tolist(),
                           quat=m.body_quat[i].tolist(), joints=joints))
    return bodies


def read_trial(path, nq):
    """Read complete rows even if the worker still has the gzip stream open."""
    clock, masts, liquids, poses = [], [], [], []
    digits = []
    attempts = {}
    complete = True
    with gzip.open(path, "rb") as stream:
        while True:
            try:
                row = stream.readline()
            except EOFError:
                complete = False
                break
            if not row:
                break
            record = json.loads(row)
            state = record["state"]
            time, attempt = state["time"], record["attempt"]
            span = attempts.setdefault(attempt, [len(clock), len(clock)])
            if span[1] != len(clock) or (span[1] > span[0] and time < clock[-1][0]):
                raise ValueError(f"Out-of-order frame in attempt {attempt}")
            span[1] += 1
            if not masts or state["mast"] != masts[-1]:
                masts.append(state["mast"])
            liquid = state.get("instruments", {})
            if not liquids or liquid != liquids[-1]:
                liquids.append(liquid)
            masks = state.get("digits",[])
            if not digits or digits[-1]!=masks:
                digits.append(masks)
            clock.append([time, record["move"], len(masts)-1, len(liquids)-1, len(digits)-1])
            if len(state["qpos"]) != nq:
                raise ValueError(f"Recording does not match the model's {nq} coordinates")
            poses.append(np.array(state["qpos"], dtype=float))
    if not poses:
        raise ValueError("No complete frames in the motion file")
    metadata = dict(clock=clock, attempts=attempts, masts=masts, liquids=liquids, digits=digits)
    return metadata, np.vstack(poses), complete


def deltas(poses):
    """One independently delta-coded track per coordinate, low byte plane first."""
    if not np.isfinite(poses).all() or abs(poses).max() * SCALE >= 2**50:
        raise ValueError("Pose is outside the exact integer range for playback")
    tracks, payload = [], []
    for channel in poses.T:
        q = np.rint(channel * SCALE).astype(np.int64)
        diff = np.diff(q)
        # Zigzag maps 0, -1, 1, -2, ... to increasing unsigned integers.
        packed = np.where(diff < 0, -2*diff-1, 2*diff).astype("<u8")
        bits = int(packed.max(initial=0)).bit_length()
        width = (bits+7) // 8
        tracks.append([int(q[0]), width])
        if width:
            payload.append(packed.view(np.uint8).reshape(-1, 8).T[:width].tobytes())
    return tracks, payload


def encode(task, seed, motion_file, output):
    """Write a gzip containing a JSON header line and binary joint tracks."""
    path, destination = Path(motion_file), Path(output)
    if path.resolve() == destination.resolve():
        raise ValueError("Choose a separate destination for browser playback")
    cell = Cell(task, seed, visual=False)
    m = cell.m
    metadata, poses, complete = read_trial(path, m.nq)
    tracks, payload = deltas(poses)
    metadata.update(version=1, scale=SCALE, tracks=tracks, bodies=hierarchy(m),
                    gimbal=m.body("gimbal").id)
    if task == "probe.measure":
        metadata["probe"] = metadata.pop("liquids")
        metadata["liquids"] = []
    if task.startswith("fab."):
        if cell.monitor.wash:
            metadata["film"] = dict(names=[m.geom(i).name for i in cell.monitor.wash.fluid.beads],
                                    sample=m.body("sample").id, at=int(m.joint("sample_pose").qposadr[0]))
        elif metadata["liquids"] == [{}]:
            # In a dry run, the unmonitored bottles retain their initial fill.
            for i in range(m.ngeom):
                g = m.geom(i)
                if g.name.startswith("wet/fluid/") and g.rgba[3]:
                    metadata["liquids"][0][g.name] = np.r_[g.pos, g.size, g.rgba].tolist()
    with output_file(destination) as temporary:
        with gzip.open(temporary, "wb", compresslevel=6) as archive:
            archive.write(json.dumps(metadata, separators=(",", ":"), allow_nan=False).encode()+b"\n")
            for data in payload:
                archive.write(data)
    return dict(frames=len(poses), attempts=list(metadata["attempts"]),
                complete_stream=complete, bytes=destination.stat().st_size)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task")
    parser.add_argument("seed", type=int)
    parser.add_argument("motion_file", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(encode(**vars(args)))
