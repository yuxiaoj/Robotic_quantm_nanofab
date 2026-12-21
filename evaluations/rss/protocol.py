"""Public interface for the matched experiments. No scene or grading data."""
import base64
from copy import deepcopy
from pathlib import Path
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/"cypher"),str(HERE.parents[1])]
from run import DEPTH_GUIDE, POINTS, VIEWS, dumps, read_pixels
from robot import SIDES, InvalidMove
from retry import note, user_message, prepare
from joint_policy import LIVE_GUIDE
from robotics.workcells.tactile import valid_part, DIGITS


def policy(cfg, intro):
    live=cfg.clock=="live"
    spec=deepcopy(intro["tool"])
    props=spec["inputSchema"]["properties"]
    rule=("Scene physics runs continuously at one second per wall second, even while you "
          "think or compute. Targets persist. Images are readings from the indicated time. "
          if live else
          "Scene time is PAUSED while you think, compute or receive images. "
          "It advances at one second per wall second only during the requested window. "
          "Targets and pending trajectories resume on the next window. ")
    spec["description"]=rule+"Send an action, query depth, take an observation, or reset."
    prompt=(intro["goal"]+" Maintain the final condition for 0.30 simulated seconds. "
            f"You have {cfg.wall/60:g} minutes of total wall time including retries. "
            +rule+"All contacts are allowed. A compressive load above 35 N on one robot "
            "segment ends the attempt; you receive the failed observation and reset. "
            "An old command cannot cross a reset. To start over send reset:true alone. "
            "Keep working until the goal is met or the time expires.\n")
    prompt+=intro["touch"].replace("over the whole last timed command","since the last observation"
                                ).replace("during that command","since the last observation")
    prompt+=DEPTH_GUIDE.replace("Queries count toward the call limit, but advance no time.","")
    if cfg.space=="api":
        for s in ["left","right","trajectory","speed","plan"]:props.pop(s)
        props["command"]=dict(type="string", enum=intro["commands"])
        prompt+=intro["manual"].split("q_rad")[0]
        prompt+=("A simulator-side operator acts on one named control or object at a time. "
                 "Use {command: ...} alone with an exact phrase from the tool. Each "
                 "command includes its own execution time. An inapplicable "
                 "command may do nothing. The operator does not plan steps or tell you "
                 "the state of the instrument. Inspect images to decide what to do. "
                 "The robot arms stay parked. With no command, seconds (0–5) samples after a delay.")
    else:
        props["intent"]=dict(type="string",maxLength=160,
                              description="Optional short label for the intended action.")
        props["seconds"]["description"]="Sampling delay 0–5 s; default 2 for action, 0 otherwise."
        prompt+=intro["manual"]+"""
Use the two YAM-7 arms and Sharpa hands. Joint angles only. Give a short intent label
when moving, e.g. "reach for knob". It has no effect on the robot. Send left and/or
right with joints:[[index,radians],…], or trajectory:[{at:0,left:…},{at:1.2,right:…},…].
Times are seconds from application on distinct 20 ms ticks up to 300 s.
speed scales the nominal 1 rad/s rate until changed. New targets or speed replace
queued updates. Omitted joints hold their targets. Sampling delay seconds defaults
to 2 with targets, 0 with no targets. Use {"seconds":3} to advance another 3 s.
"""
        prompt+=LIVE_GUIDE.replace("The world keeps moving during both computation and preview.","")
        if cfg.harness!="raw":
            prompt+="\n"+(HERE/(cfg.harness+".txt")).read_text()
    return spec,prompt


def exact(keys,data):
    if set(data)!=set(keys):raise ValueError("Unexpected public keys")


def check_obs(obs):
    exact(("left","right","cameras","time_s"),obs)
    exact(VIEWS,obs["cameras"])
    for view in VIEWS:exact(("p_mm","R","f"),obs["cameras"][view])
    for side in SIDES:
        hand=obs[side]
        exact(("q_rad","v_rad_s","target_rad","points_mm","hand_R","tactile"),hand)
        exact(POINTS,hand["points_mm"])
        touch=hand["tactile"]
        exact(("normal_N","peak_N","peak_part","pads"),touch)
        if not valid_part("sharpa",touch["peak_part"]) or set(touch["pads"])-set(DIGITS):
            raise ValueError("Unexpected tactile source")
        for pad in touch["pads"].values():
            exact(("normal_N","peak_N","force_N","shear_N","center_mm","R_hand"),pad)


def media(folder,event):
    exact(("episode","obs","at","applied","cause","outcome","i"),event)
    i,obs=event["i"],event["obs"]
    check_obs(obs)
    items=[note(dumps(obs))]
    jpg={}
    for view in VIEWS:
        for label,part,ext,kind in (("RGB","rgb","jpg","jpeg"),("depth","depth","png","png")):
            data=(folder/part/f"{i:04d}-{view}.{ext}").read_bytes()
            if label=="RGB":jpg[view]=data
            src=f"data:image/{kind};base64,"+base64.b64encode(data).decode()
            items.extend([note(view+" "+label),dict(type="inputImage",imageUrl=src)])
    with np.load(folder/"depth"/f"{i:04d}.npz") as data:
        depth={v:data[v] for v in VIEWS}
    return items,jpg,depth


def command(space,cmd,commands):
    if type(cmd) is not dict:raise InvalidMove("Expected a command object.")
    if space=="api":
        if set(cmd)=={"command"} and cmd["command"] in commands:return cmd
        if set(cmd)-{"seconds"}:raise InvalidMove("Use one command from the given list.")
    elif "seconds" not in cmd and (set(cmd)&{"left","right","trajectory","speed"}):
        cmd=dict(seconds=2.,**cmd)
    prepare(cmd,29)
    return cmd
