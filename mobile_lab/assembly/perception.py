"""One-shot unlabelled visual choices, separate from the motion trials.

Capture a frozen layout from parked mast positions. Each goal in this layout
receives the same photographs in a fresh sandbox. Only the referee sees the
world positions and camera projection used for grading.
"""
import argparse
import base64
import hashlib
import json
import math
import os
from pathlib import Path
import signal
import time

import numpy as np

from . import GOALS
from .parts import SCREWS


LOCATIONS = ("left", "middle", "right")
BUDGET = 14_400
SCHEMA = {
    "name":"submit_selection",
    "description":"Submit your final choice of one screw and one driver by their locations.",
    "inputSchema":{
        "type":"object",
        "properties":{k:{"type":"string","enum":list(LOCATIONS)} for k in ("screw","driver")},
        "required":["screw","driver"],
        "additionalProperties":False,
    }
}


def save(path,data):
    path.write_text(json.dumps(data,indent=2,ensure_ascii=False)+"\n")


def project(frame,xyz):
    camera = np.linalg.inv(frame["T_world_camera"]) @ [*xyz,1.]
    uvw = frame["K"] @ camera[:3]
    if camera[2]<=0:
        raise ValueError("Item behind camera")
    return uvw[:2]/uvw[2]


def positions(frame,group,d):
    """Derive ranks in the photograph from private poses, independently for each row."""
    height,width = frame["rgb"].shape[:2]
    candidates = {}
    for key,spec in SCREWS.items():
        b = d.body(group+"/"+key)
        offset = spec.height*.001 if group=="screw" else .012
        center = b.xpos+b.xmat[2::3]*offset
        u,v = project(frame,center)
        if not (0<u<width and 0<v<height):
            raise ValueError((key,"outside photograph",u,v))
        candidates[key] = dict(world_m=center.tolist(),image_px=[u,v])
    ranked = sorted(candidates,key=lambda key:candidates[key]["image_px"][0])
    if min(np.diff([candidates[k]["image_px"][0] for k in ranked])) < width*.07:
        raise ValueError("Ambiguous horizontal separation")
    for key,rank in zip(ranked,LOCATIONS):
        candidates[key]["location"] = rank
    return candidates


def capture(folder,seed):
    from PIL import Image
    from robotics.workcells.sensors import RGBD
    from ..cell import Cell

    folder.mkdir(parents=True,exist_ok=False)
    cell = Cell("screw.small",seed)
    d = cell.d
    rack = d.body("tool_rack").xpos.copy()
    mounts = sorted([d.body("holder/"+k).xpos.copy() for k in ("small","large")],
                    key=lambda p:p[0])
    post = d.body("table_thread").xpos.copy()
    scene_center = (min(post[0],mounts[0][0])+max(post[0],mounts[1][0]))/2
    photos = [
        ("Fixtures",np.array([scene_center,.178,.92]),2.5),
        ("Left sample holder",mounts[0]+(0,0,.020),8.),
        ("Right sample holder",mounts[1]+(0,0,.020),8.),
        ("Optical post",post+(0,.020,.025),6.6),
        ("Parts rack",rack+(0,0,.035),2.5),
        ("Screws",rack+(-.019,-.016,.044),8.),
        ("Drivers",rack+(.139,-.080,.051),7.),
    ]
    public,private = [],{}
    with RGBD(cell,width=1280,height=720) as camera:
        for i,(title,point,zoom) in enumerate(photos):
            # Freeze all item poses. Park at the centreline of the view with
            # zero yaw to preserve left-to-right order throughout the photos.
            chassis = d.joint("chassis_pose").qpos
            chassis[0] = point[0]
            cell.refresh()
            dy,dz = (point-d.body("gimbal").xpos)[1:]
            down = math.degrees(math.atan2(-dz,dy))
            cell.base.aim([0,down,zoom])
            cell.refresh()
            frame = camera.capture("overhead")
            path = folder/f"{i+1}.png"
            Image.fromarray(frame["rgb"]).save(path)
            _,width = frame["rgb"].shape[:2]
            distance = np.linalg.norm(point-frame["T_world_camera"][:3,3])
            public.append(dict(title=title,image=path.name,
                               sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                               center_width_mm=round(width*distance/frame["K"][0,0]*1000,1),
                               down_deg=round(down,1),zoom=zoom,
                               intrinsics_px=frame["K"].tolist(),
                               world_from_camera_m=frame["T_world_camera"].tolist()))
            if title in ("Screws","Drivers"):
                group = title.lower()[:-1]
                private[group] = positions(frame,group,d)
    save(folder/"photos.json",public)
    save(folder/"positions.json",private)


def stimulus(folder,task):
    intro = (
        f"The assembly goal is to {GOALS[task][0].lower()+GOALS[task][1:]}\n"
        "Make a visual selection for this goal. Give the position of one screw in the "
        "Screws photograph and one driver in the Drivers photograph. For each, choose "
        "left, middle or right as seen in that photograph. Submit your final answer once "
        "with submit_selection. The mast photographs show the same bench from different "
        "parking positions and magnifications. Each width is the approximate horizontal "
        "field at the subject and each angle is below horizontal."
    )
    inputs = [dict(type="text",text=intro)]
    audit = [inputs[0]]
    for frame in json.loads((folder/"photos.json").read_text()):
        caption = f"{frame['title']} · {frame['center_width_mm']:.1f} mm across · {frame['down_deg']:.1f}°"
        image = (folder/frame["image"]).read_bytes()
        if hashlib.sha256(image).hexdigest()!=frame["sha256"]:
            raise ValueError("Stimulus hash mismatch")
        inputs.append(dict(type="text",text=caption))
        inputs.append(dict(type="image",detail="high",url="data:image/png;base64,"+
                           base64.b64encode(image).decode("ascii")))
        audit.extend((inputs[-2],dict(type="image",detail="high",path="../"+frame["image"],
                                       sha256=frame["sha256"])))
    return inputs,audit


def grade(positions,task,answer):
    key = task.split(".")[1]
    truth = {k:positions[k][key]["location"] for k in ("screw","driver")}
    correct = {k:answer.get(k)==truth[k] for k in truth}
    return dict(expected=truth,correct=correct,both=all(correct.values()))


def run(folder,task,seed):
    from ..broker import Expired, client, expire, session

    out = folder/task
    out.mkdir(exist_ok=False)
    initial,manifest = stimulus(folder,task)
    save(out/"stimulus.json",dict(schema=SCHEMA,inputs=manifest))
    answer,messages = {},[]
    reason = "no_submission"

    def submit(args):
        nonlocal answer,reason
        answer = args
        reason = "submitted"
        return None  # Stop immediately without sending the submission grade.

    with client("eos-alpha") as cli:
        model = session.Codex(cli)
        metadata = model.start(SCHEMA)
        start = time.time()
        save(out/"clock.json",dict(start=start,end=start+BUDGET))
        signal.signal(signal.SIGALRM,expire)
        signal.setitimer(signal.ITIMER_REAL,BUDGET)
        try:
            model.run(initial,submit,messages.append)
        except Expired:
            reason = "wall_limit"
        finally:
            signal.setitimer(signal.ITIMER_REAL,0.)
        elapsed = min(BUDGET,time.time()-start)
    private = json.loads((folder/"positions.json").read_text())
    result = dict(task=task,seed=seed,wall_s=BUDGET,elapsed_s=round(elapsed,3),
                  reason=reason,answer=answer,messages=messages,grade=grade(private,task,answer),
                  usage=model.usage,**metadata)
    save(out/"result.json",result)
    print(task,seed,reason,result["grade"])


if __name__=="__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("seed",type=int)
    parser.add_argument("mode",choices=["capture",*GOALS])
    args = parser.parse_args()
    directory = args.root/f"layout-{args.seed}"
    if args.mode=="capture":
        capture(directory,args.seed)
    else:
        run(directory,args.mode,args.seed)
