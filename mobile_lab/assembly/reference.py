"""Item-only demonstration. Two removable fixtures hold the tool handles.

The score and threaded constraints are the same as in the mobile cell. The
robot trial has neither fixture. The demonstration starts with tool handles
held over the work, and the screw still in its blind storage hole.
"""
from functools import lru_cache
from math import atan2, cos, pi, sin, sqrt, tau
from xml.etree.ElementTree import SubElement

import mujoco as mj
import numpy as np

from ..handling.tools import TOOLS
from .parts import SCREWS


JAW = {"small":"steel", "large":"soft", "post":"flat"}
TIP_FORCE = {"small":.07, "large":.10, "post":.32}
DESCRIPTIONS = {
    "small": ("M2 × 5 mm", "1.5 mm", "8 turns at 0.40 mm per turn"),
    "large": ("M3 × 8 mm", "2.5 mm", "10 turns at 0.50 mm per turn"),
    "post": ("¼-20 × ½″", "3/16″", "5.67 turns at 1.27 mm per turn"),
}


def view(title, center, direction, width, lens=78):
    """Horizontal frame width in metres on a 36 mm film gate."""
    direction = np.asarray(direction)/np.linalg.norm(direction)
    eye = center + direction*width*lens/36
    return dict(title=title,eye=eye.tolist(),target=list(center),lens=lens)


def shots(m,d,task,seed):
    rack = d.body("tool_rack").xpos
    post = d.body("table_thread").xpos
    sign = -1 if seed%2 else 1
    carrier = (d.body("holder/small").xpos+d.body("holder/large").xpos)*.5
    result = {
        "room": view("Newport optical table · 8 × 4 ft",np.array([.11*sign,.43,.70]),
                     (.58*sign,-.94,.62),3.48,33),
        "rack": view("Tool and fastener selection",rack+(0,0,.030),(.04,-.48,1),.525,62),
        "screws": view("Socket head cap screws",rack+(-.019,-.016,.034),(.03,-.81,.65),.113,98),
        "bits": view("Hex drivers",rack+(.139,-.075,.051),(.02,-.74,1),.166,92),
        "holders": view("Sample holders · 10 and 20 mm dies",carrier+(0,0,.015),
                        (.12,-.65,1),.31),
        "post": view("TR2 post Ø12.7 × 50.8 mm · PH2E holder Ø25 × 55.5 mm",
                     post+(0,.023,.037),(-.62,-.88,.91),.208,95),
        "fork": view("CF125 fork · 73.8 × 36.3 mm · 31.5 mm slot travel",
                     post+(0,.014,.010),(.08,0,1),.114,158),
        "bearing": view("CF125 fork lips over the Ø31.8 × 4.7 mm PH2E pedestal",
                        post+(0,.04255,.009),(.41,.92,.29),.054,103),
    }
    for name,width,title in (
            ("small",.036,"10 × 10 mm die · M2 tapped seat"),
            ("large",.060,"20 × 20 mm die · M3 tapped seat")):
        result[name] = view(title,d.body("sample/"+name).xpos+(0,0,.002),
                            (-.60,-.26,1),width,93)
    return result


def fixture_cell(task,seed):
    from ..cell import Cell, build

    key = task.split(".")[1]
    root,spec,hardware = build(task,seed,robot=False,visual=False)
    for name,anchor in (("driver/"+key,"0 0 0"),("tweezer/"+JAW[key],"0 0 .105")):
        hand = name+"/hand"
        SubElement(root.find("worldbody"),"body",name=hand,mocap="true")
        SubElement(root.find("equality"),"weld",body1=hand,body2=name,anchor=anchor,
                   solref=".002 1",solimp=".999 .999 .001",relpose=anchor+" 1 0 0 0")
    return Cell(task,seed,robot=False,scene=(root,spec,hardware))


@lru_cache(maxsize=6)
def demonstration(task,seed):
    cell = fixture_cell(task,seed)
    m,d,grade = cell.m,cell.d,cell.monitor
    key,s = grade.key,grade.spec
    tweezer = "tweezer/"+JAW[key]
    t = TOOLS[JAW[key]]
    joints = ["screw/"+key+"/pose","driver/"+key+"/pose",tweezer+"/pose",
              tweezer+"/bend_L",tweezer+"/bend_R","thread/"+key+"/angle",
              "thread/"+key+"/travel","pedestal/pose","fork/pose"]
    screw,driver,grip = [d.joint(j).qpos for j in joints[:3]]
    jaws = [int(m.joint(j).dofadr[0]) for j in joints[3:5]]
    origin = screw[:3].copy()
    target = grade.receiver.copy()
    contact = np.array([0,.0015,s.height*.00052])
    grip[:3] = d.mocap_pos[1] = origin+contact
    grip[3:] = d.mocap_quat[1] = [sqrt(.5),sqrt(.5),0,0]
    driver[:3] = d.mocap_pos[0] = target+(0,0,.104)
    driver[3:] = d.mocap_quat[0] = screw[3:]
    mj.mj_forward(m,d)
    grade.update(0.)
    closing = t.stiffness*(t.opening-s.head)/(2*(t.length-20)) + TIP_FORCE[key]*.104
    frames,marks = [],{}
    tick = 0
    dt = m.opt.timestep

    def record(phase):
        pose = [d.joint(j).qpos.copy() for j in joints]
        frames.append((d.time,phase,pose))

    def step(phase):
        nonlocal tick
        mj.mj_step(m,d)
        tick += 1
        if tick % round(.010/dt)==0:
            grade.update(.010)
            if grade.failure or d.warning.number.any():
                raise ArithmeticError((task,grade.score(),d.warning.number))
        if tick % round(.050/dt)==0:
            record(phase)

    def squeeze(phase,amount,seconds):
        before = d.qfrc_applied[jaws].copy()
        steps = round(seconds/dt)
        for i in range(steps):
            fraction = .5*(1-cos((i+1)*pi/steps))
            d.qfrc_applied[jaws] = before+fraction*(amount-before)
            step(phase)

    def move(phase,hand,goal,seconds):
        before = d.mocap_pos[hand].copy()
        steps = round(seconds/dt)
        for i in range(steps):
            fraction = .5*(1-cos((i+1)*pi/steps))
            d.mocap_pos[hand] = before+fraction*(goal-before)
            step(phase)

    record("grip")
    squeeze("grip",closing,.5)
    move("grip",1,origin+contact+(0,0,.050),.6)
    marks["grip"] = round(.75/.05)
    move("carry",1,target+contact+(0,0,.090),3.)
    # Measure the small amount of slip in the tips before advancing the screw.
    align = d.mocap_pos[1]+target-screw[:3]
    move("align",1,align+(0,0,s.plate*.001+.003),.5)
    marks["align"] = len(frames)-1
    move("align",1,d.mocap_pos[1]+target-screw[:3],.3)
    angle = -atan2(grade.screw.xmat[3],grade.screw.xmat[0])
    offset = (s.height-.82*s.depth)*.001
    d.mocap_quat[0] = [cos(-angle/2),0,0,sin(-angle/2)]
    move("insert",0,target+(0,0,offset),.75)
    marks["insert"] = len(frames)-1
    squeeze("insert",0.,.2)
    move("insert",1,d.mocap_pos[1]+(0,-.080,.015),.5)

    # The fixture spins the driver. Only contact with the socket turns the
    # screw. Ease off approaching the seat and release at measured preload.
    tightened = None
    for i in range(round(14/dt)):
        turns = d.joint("thread/"+key+"/angle").qpos[0]/tau
        rate = 11. if s.travel-turns*s.pitch>s.pitch*.11 else .65
        if i*dt>.08 and tightened is None:
            angle += rate*dt
        d.mocap_quat[0] = [cos(-angle/2),0,0,sin(-angle/2)]
        d.mocap_pos[0,2] = target[2]+offset-turns*s.pitch*.001
        elapsed = d.time-tightened if tightened is not None else 0.
        d.mocap_pos[0,2] += min(.060,max((elapsed-.18)*.1,0.))
        step("finish" if elapsed>.18 else "turn")
        if tightened is None and grade.tightened and grade.torque>=1.65*s.torque:
            tightened = d.time
            marks["turn"] = len(frames)
        if elapsed>1.20:
            break
    marks["finish"] = len(frames)-1
    if not grade.success:
        raise ArithmeticError((task,seed,grade.score()))
    return joints,frames,marks,grade.score()


def camera(key,position,phase,t):
    s = SCREWS[key]
    fastener,bit,turns = DESCRIPTIONS[key]
    titles = {
        "grip": f"Pick up the {fastener} screw",
        "carry": "Carry the screw to the mounting hole",
        "align": "Lower the screw through the washer" if key=="post" else "Align the shank with the retainer",
        "insert": f"Engage the {bit} hex socket",
        "turn": turns,
        "finish": "Fork clamped to the pedestal" if key=="post" else "Sample retainer secured",
    }
    # Track the fastener, pulling back during transport.
    center = position.copy()
    direction = np.array([.82,.31,.42])
    width = s.head*.008
    if phase=="carry":
        width += .12*sin(pi*(t-1.1)/3.)**2
    if phase in ("carry","align","insert","turn","finish"):
        progress = min(1.,max(0.,(t-2.5)/1.60))
        final = (.75,-.43,.74) if key=="post" else (.86,-.18,.61)
        direction += progress*(np.asarray(final)-direction)
    if phase=="finish":
        if key=="post":
            center += (0,.019,.010)
            width = .128
            direction = np.array([.74,-.63,.60])
        else:
            center += (0,.006 if key=="small" else .011,0.)
            width *= 1.5
            direction = np.array([.36,-.55,1.])
    return view(titles[phase],center,direction,width,95)


def play(m,d,task,seed,stills):
    joints,frames,marks,_ = demonstration(task,seed)
    key = task.split(".")[1]
    outputs = [d.joint(name).qpos for name in joints]
    indices = marks.values() if stills else range(len(frames))
    for i in indices:
        t,phase,pose = frames[i]
        for q,v in zip(outputs,pose):
            q[:] = v
        d.time = t
        mj.mj_kinematics(m,d)
        yield camera(key,pose[0][:3],phase,t)


def replay(m,d,task,seed):
    yield from play(m,d,task,seed,True)


def trajectory(m,d,task,seed):
    yield from play(m,d,task,seed,False)
