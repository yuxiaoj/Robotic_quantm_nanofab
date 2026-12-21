"""Agent-side calculations. Only the robot model and public sensor readings."""
from robot import InvalidMove, SIDES

SPACE = 'joint_targets_v1'
SCHEMA = {
    "type": "object", "additionalProperties": False, "properties": {
        "code": {"type":"string","maxLength":32768,
                 "description":"Python source. Omit to reuse the last successful script."},
        "args": {"type":"object","additionalProperties":True,
                 "description":"Input dictionary for this run of the script."},
        "execute": {"type":"boolean","description":"Apply the returned timed joint command (default false)."}
    }
}
GUIDE = r"""
You may calculate joint targets in your own Python scripts. Supply ONLY plan:
{"plan":{"code":"q = obs['right']['q_rad']\n{'seconds':0.3, 'right':{'joints':[[0,q[0]+args['step']]]}}","args":{"step":0.01},"execute":false}}
The last expression is the result. By default this only returns JSON for inspection; it does not advance simulation time. Set execute:true to send that result as ONE timed joint command, using the same checks and servos as a direct command. To reuse the last successful source (also across retries), omit code: {"plan":{"args":{"step":0.01},"execute":true}}. Variables are fresh on every call.
The script gets obs (the last public numeric observation, including robot state, camera calibration and touch), args (defaults to {}) and model (robot-only geometry). Pass pixel readings or visual estimates in args. fk('right', q) returns points_mm and hand_R computed from a full list of arm and finger angles in radians; use 'left' for the other side. Optional axes=True adds joint_origins_mm and joint_axes in world coordinates. This is forward kinematics only. Write your own IK if needed. There is no collision prediction or instrument state. Use the Monty Python subset: math, loops, functions and lists; no numpy, files, network, or print. Limits: 32 KiB code, 64 KiB output, 2 s of computation per call. Calculations count toward wall time."""


def calculate(request, obs, hand, previous_code):
    from joint_fk import geometry
    from joint_script import evaluate, ScriptError
    plan = request.get("plan")
    if (set(request)!={"plan"} or type(plan) is not dict or
            set(plan)-SCHEMA["properties"].keys()):
        raise InvalidMove("Use plan alone with code, args, and/or execute.")
    code = plan.get("code",previous_code)
    args = plan.get("args",{})
    execute = plan.get("execute",False)
    if type(code) is not str or not code.strip():
        raise InvalidMove("Supply code or reuse a previous successful script.")
    if type(args) is not dict or type(execute) is not bool:
        raise InvalidMove("Expected an args object and boolean execute.")
    try:
        value = evaluate(code,obs,geometry(hand),args)
    except ScriptError as exc:
        raise InvalidMove("Script: "+str(exc)) from exc
    if execute and (type(value) is not dict or "seconds" not in value or
                    set(value)-{"seconds","speed",*SIDES}):
        raise InvalidMove("Script must return one timed joint command.")
    return code,value,execute


# Keep the original interface above for replaying the paused-clock trials.
LIVE_SPACE = "live_joint_targets_v2"
LIVE_SCHEMA = {
    "type": "object", "additionalProperties": False, "properties": {
        "code": {"type": "string", "maxLength": 262144,
                 "description": "Python source. Omit to reuse the last accepted script."},
        "args": {"type": "object", "additionalProperties": True,
                 "description": "Your inputs for this calculation."},
        "execute": {"type": "boolean",
                    "description": "Send the resulting joint command or trajectory (default false)."},
        "timeout_s": {"type": "number", "minimum": 0.01,
                      "description": "Optional shorter timeout for this script, in wall seconds."}
    }
}

LIVE_GUIDE = r"""
Choose your own method to produce joint position targets. Send them directly or use Python (including your own perception, optimization, planning or IK). To run Python, supply only plan:
{"plan":{"code":"q = obs['right']['q_rad']\n{'right':{'joints':[[0,q[0]+args['step']]]}}","args":{"step":0.01},"execute":false}}
End the script with an expression. A preview returns its JSON value. With execute:true its value is sent as a joint command or trajectory. Omit code to reuse the last accepted source. Use args for inputs and the memory dictionary for your own persistent data across calls and retries. Otherwise variables start fresh. The world keeps moving during both computation and preview.
Inputs are copies of the last delivered frame, timestamped by obs['time_s']. obs includes joint readings, touch and calibration. For each view ('overhead', 'left_wrist', 'right_wrist'), rgb[view] is a NumPy RGB uint8 array [v,u,channel], and depth_mm[view] is registered measured Z [v,u], rounded to mm; 0 means no return. model contains robot-only kinematics. fk('right', q) returns points_mm and hand_R for a full list of arm and finger angles; use 'left' for the other side. axes=True adds joint_origins_mm and joint_axes in world coordinates.
The script runs in isolated CPython with np (NumPy), scipy (including optimize, spatial, linalg, signal and ndimage), math and Pillow available. Only preloaded packages are available; no host files, network, simulator state or grading data. Print output is discarded. NumPy result arrays and scalars are converted to JSON. Maximum sizes: source 256 KiB, result 512 KiB, memory 2 MiB. Scripts use the trial's remaining wall time; optionally set plan.timeout_s for a shorter limit."""


def unpack_live(request, previous_code, timeout_s):
    """Pure validation, shared with the offline auditor. Never execute a script here."""
    plan = request.get("plan")
    if (set(request) != {"plan"} or type(plan) is not dict or
            set(plan) - LIVE_SCHEMA["properties"].keys()):
        raise InvalidMove("Use plan alone with code, args, execute and/or timeout_s.")
    code = plan.get("code", previous_code)
    args = plan.get("args", {})
    execute = plan.get("execute", False)
    if type(code) is not str or not code.strip():
        raise InvalidMove("Supply code or reuse a previous successful script.")
    if type(args) is not dict or type(execute) is not bool:
        raise InvalidMove("Expected an args object and boolean execute.")
    if "timeout_s" in plan:
        shorter = plan["timeout_s"]
        if type(shorter) not in (float, int) or not .01 <= shorter < float("inf"):
            raise InvalidMove("Expected a finite timeout_s >= 0.01.")
        timeout_s = min(timeout_s, shorter)
    return code, args, execute, timeout_s


def calculate_live(request, obs, hand, previous_code, rgb_jpeg, depth_m, *, timeout_s, memory=None):
    from joint_fk import geometry
    from live_script import evaluate, ScriptError

    code, args, execute, timeout_s = unpack_live(request, previous_code, timeout_s)
    try:
        value, updated = evaluate(code, obs, geometry(hand), args, rgb_jpeg, depth_m,
                                  timeout_s=timeout_s, memory=memory if memory is not None else {})
    except ScriptError as exc:
        raise InvalidMove("Script: " + str(exc)) from exc
    if execute and (type(value) is not dict or
                    set(value) - {"seconds", "trajectory", "speed", *SIDES}):
        raise InvalidMove("Script must return a joint command or trajectory.")
    if memory is not None:
        memory.clear()
        memory.update(updated)
    return code, value, execute
