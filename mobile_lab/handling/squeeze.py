"""Measure the passive tool force–opening curves with opposed frictionless pushers."""
import json
import xml.etree.ElementTree as ET

import mujoco as mj
import numpy as np

from .tools import TOOLS, paddle, tweezers


SPANS = {"probe":10., "paddle":.675, "screw_steel":3.8, "screw_soft":5.5, "screw_flat":6.35}


def fixture(kind, z, gauge):
    root = ET.fromstring("""
      <mujoco>
        <compiler angle="radian"/>
        <option gravity="0 0 0" timestep=".001" integrator="implicitfast" tolerance="1e-14"/>
        <asset/><worldbody/>
      </mujoco>""")
    world = root.find("worldbody")
    span = SPANS.get(kind,5.)*.001
    if kind == "paddle":
        tool = paddle(root,"tool",(0,0,0),(1,0,0,0),span=span)
    else:
        key = "soft" if kind=="probe" else kind.removeprefix("screw_")
        opening = None if kind=="probe" else .001*TOOLS[key].opening
        tool = tweezers(root,"tool",key,(0,0,0),(1,0,0,0),span=span,opening=opening)
    # Anchor the heel while keeping the parent/child collision exclusions
    # that apply in the hand. Welding the heel into the *world* body would
    # wrongly make each sprung root collide with the heel at the hinge.
    equality = ET.SubElement(root,"equality")
    ET.SubElement(equality,"weld",body1="tool",solref=".002 1",
                  solimp=".999999 .999999 .000001")
    for side in (-1,1):
        body = ET.SubElement(world, "body", pos=f"{.018*side} 0 {z*.001}")
        ET.SubElement(body, "joint", type="slide", axis=f"{-side} 0 0", name=f"pad{side}", damping=".8")
        ET.SubElement(body,"geom",type="sphere",size=".003",mass=".005",condim="1",priority="4",
                      solref=".002 1",solimp=".99999 .99999 .00001")
    if gauge:
        # Constrain only rotation and transverse movement. Along X the block
        # must balance both opposing jaw loads, even on the fixed paddle.
        depth = .0077 if kind=="paddle" else .0028
        b = ET.SubElement(world,"body",pos=f"0 0 {depth/2}")
        ET.SubElement(b,"joint",type="slide",axis="1 0 0",damping=".3")
        ET.SubElement(b,"geom",name="gauge",type="box",size=f"{span/2} .010 {depth/2}",
                      mass=".005",condim="1",priority="3",solref=".002 1",solimp=".99999 .99999 .00001")
    m = mj.MjModel.from_xml_string(ET.tostring(root,encoding="unicode"))
    d = mj.MjData(m)
    mj.mj_forward(m,d)
    return m,d


def gap_mm(m,d,tips):
    # Projection of the inner faces. For the paddle the spherical contact
    # points form the rolling footprint of the six upper fingers.
    sides = []
    for sign,ids in zip((-1,1),tips):
        center = sign*d.geom_xpos[ids,0]
        if m.geom_type[ids[0]] == mj.mjtGeom.mjGEOM_SPHERE:
            offset = m.geom_size[ids,0]
        else:
            offset = (abs(d.geom_xmat[ids,:3])*m.geom_size[ids]).sum(axis=1)
        sides.append(np.min(center-offset))
    return 1000*sum(sides)


def squeeze(m,d,pads,force,ticks=240):
    d.qfrc_applied[pads] = force
    mj.mj_step(m,d,nstep=ticks)
    if d.warning.number.any():
        raise ArithmeticError("Unstable force test")


def test(kind,z):
    m,d = fixture(kind,z,False)
    tips = [[i for i in range(m.ngeom) if m.geom(i).name.startswith("tool/tip_"+side)]
            for side in "LR"]
    pads = [m.joint(f"pad{i}").dofadr[0] for i in (-1,1)]
    hinge = m.joint("tool/bend_R")
    pivot = m.jnt_pos[hinge.id,2]*1000
    k = m.jnt_stiffness[hinge.id]
    opening = gap_mm(m,d,tips)
    moving = 1 if kind=="paddle" else 2
    estimate = 1000*k*opening / (moving*pivot*(pivot-z))
    curve = [[0.,round(opening,4)]]
    for force in np.linspace(0.,1.15*estimate,37)[1:]:
        squeeze(m,d,pads,force)
        gap = gap_mm(m,d,tips)
        if gap <= .002:
            break
        curve.append([round(force,5),round(gap,4)])
    else:
        raise ValueError((kind,z,"tips cannot close",gap))
    lo,hi = curve[-1][0],force
    for _ in range(12):
        mid = (lo+hi)/2
        squeeze(m,d,pads,mid)
        if gap_mm(m,d,tips) <= .002:
            hi = mid
        else:
            lo = mid
    curve.append([round(hi,5),.002])
    width = SPANS.get(kind,5.)
    # Find the squeeze at first occupancy of the working aperture.
    x,y = np.array(curve[::-1]).T
    reach = float(np.interp(width,y,x))

    m,d = fixture(kind,z,True)
    applied = reach+.5
    squeeze(m,d,pads,applied,900)
    target = m.geom("gauge").id
    load = np.zeros(2)
    wrench = np.empty(6)
    for i,c in enumerate(d.contact):
        if target not in c.geom:
            continue
        jaw = c.geom[0] if c.geom[1]==target else c.geom[1]
        mj.mj_contactForce(m,d,i,wrench)
        for side,ids in enumerate(tips):
            if jaw in ids:
                load[side] += abs(wrench[0]*c.frame[0])
    if min(load)<=0:
        raise ValueError((kind,z,"gauge unsupported",load))
    return dict(grip_mm=z, stiffness_Nm_rad=k, spring_arms=moving,
                opening_mm=round(opening,4), pivot_mm=pivot, gauge_mm=width,
                touch_N=round(reach,4), close_N=round(hi,4), extra_N=.5,
                tip_N=load.round(4).tolist(),curve=curve)


def run():
    rows = {}
    for key in [*TOOLS,*SPANS]:
        rows[key] = [test(key,z) for z in (50,59,68)]
    return dict(mujoco=mj.__version__,samples=rows)


if __name__=="__main__":
    print(json.dumps(run(),allow_nan=False,separators=(",",":")))
