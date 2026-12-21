"""Check dial travel, spring contacts, vacuum slip, XY braking and image formation."""
import argparse
import json
from math import pi, tau
from xml.etree.ElementTree import tostring

import mujoco as mj
import numpy as np

from furnished_lab import visible
from mobile_lab.native import document
from mobile_lab.room import bench
from . import microscope, station
from .contact import Chuck
from .reference import Fixture


def fixture(m, *, chip=False):
    d = mj.MjData(m)
    if chip:
        d.joint("probe/chip").qpos[:3] = station.SURFACE + (0,0,station.THICKNESS/2)
    mj.mj_forward(m,d)
    c = Chuck(m,d)
    c.update(0.)
    return Fixture(c)


def dials(m):
    f = fixture(m)
    f.advance(.30)
    d = f.d
    rows = []
    for axis in ("x","y","z","tilt"):
        keys = [f"probe/{i}/{axis}" for i in station.NUMBERS]
        target = tau*station.GEARING[keys[0]]
        start = [d.geom(f"probe/{i}/point").xpos.copy() for i in station.NUMBERS]
        f.turn(dict.fromkeys(keys,target),.78)
        for i,key in enumerate(keys):
            motion = d.geom(f"probe/{i+1}/point").xpos-start[i]
            actual = d.joint(key).qpos[0]
            drive = d.joint(key+"_dial").qpos[0]
            assert abs(actual/target-1)<.005, (key,actual)
            assert abs(actual-drive*station.GEARING[key])<.001*target, (key,drive)
            if axis=="tilt":
                assert motion[2]>.0025, motion
            else:
                assert abs(motion["xyz".index(axis)]-target)<2e-6, motion
            rows.append(dict(control=key,turns=round(float(drive/tau),5),
                             point_shift_um=(motion*1e6).round(3).tolist()))
        f.turn(dict.fromkeys(keys,0.),.78)
    f.advance(.12)
    return rows


def drag(m, *, chip, secured):
    """Scrub 400 µm along Y after landing a single point."""
    f = fixture(m,chip=chip)
    if chip and secured:
        f.vacuum()
    if secured or chip:
        f.turn({"chuck/lock":1.30},.32)
    part = "probe/chip" if chip else "chuck/z"
    initial = f.d.body(part).xpos.copy()
    f.turn({"probe/1/z":-.001024 if chip else -.001024-station.THICKNESS},1.20)
    start = f.d.body(part).xpos.copy()
    normal = float(f.monitor.force[0])
    assert .001<normal<.010, normal
    f.turn({"probe/1/y":.0004},1.60)
    finish = f.d.body(part).xpos.copy()
    assert not f.d.warning.number.any()
    shift = np.linalg.norm((finish-start)[:2])*1e6
    if secured:
        assert shift<5, shift
    else:
        assert shift>60, shift
    return dict(part=part,secured=secured,normal_mN=round(normal*1e3,4),
                pressure_Pa=round(f.monitor.pressure_pa),drag_um=round(float(shift),4),
                landing_shift_um=round(float(np.linalg.norm((start-initial)[:2]))*1e6,4))


def pads(m,indices):
    f = fixture(m,chip=True)
    f.vacuum()
    f.turn({"chuck/lock":1.35},.32)
    for _ in f.align(indices):
        pass
    samples = []
    for _ in range(100):
        f.advance(.01)
        for pad,i in enumerate(indices,1):
            landed = f.monitor.contacts[i]
            assert landed and landed[0]==pad, (indices,pad,landed)
        samples.append(f.monitor.force[np.asarray(indices)-1]*1000)
    return dict(needles=indices,force_range_mN=[round(float(np.min(samples)),4),
                                                round(float(np.max(samples)),4)])


def field(m):
    f = fixture(m,chip=True)
    f.vacuum()
    f.turn({"scope/light":1.12},.40)
    before = microscope.capture(f.d,256)
    field = microscope.settings(f.d)["field_width_m"]
    f.turn({"chuck/x":.00016,"chuck/y":-.00008},.48)
    shifted = microscope.capture(f.d,256)
    # Locate the leading edge of the left gold pad by its color.
    def corner(image):
        gold = (image[:,:,0]>180)&(image[:,:,2]<140)
        y,x = np.nonzero(gold[98:164,5:92])
        return np.array((x.min(),y.min()))

    shift = corner(shifted)-corner(before)
    assert max(abs(shift-[16,8]))<=2, shift
    f.turn({"chuck/z":-.001},.74)
    def energy():
        green = microscope.capture(f.d,256).astype(float)[:,:,1]
        return float(np.mean(np.diff(green,axis=1)**2))
    blurred = energy()
    f.turn({"scope/focus":-.001},.55)
    sharp = energy()
    assert sharp>1.8*blurred, (blurred,sharp)
    f.turn({"scope/zoom":pi/2,"scope/light":0.},.55)
    dark = microscope.capture(f.d,256)
    zoomed = microscope.settings(f.d)["field_width_m"]
    assert np.max(dark)==0 and zoomed<.84*field
    return dict(shift_pixels=shift.tolist(),field_mm=round(field*1e3,4),
                zoomed_mm=round(zoomed*1e3,4),focused_gradient=round(sharp,3),
                defocused_gradient=round(blurred,3))


def run(room=False):
    if room:
        from mobile_lab.cell import Cell
        m = Cell("probe.measure",robot=False,visual=False).m
    else:
        root = document()
        bench(root.find("worldbody"),0,.45,2.40,.90,.90)
        with visible(False):
            station.install(root)
        m = mj.MjModel.from_xml_string(tostring(root,encoding="unicode"))
    return dict(mujoco=mj.__version__,room=room,dials=dials(m),
                slip=[drag(m,chip=c,secured=s) for c in (False,True) for s in (False,True)],
                pads=[pads(m,pair) for pair in ((1,3),(2,4),(1,4),(2,3))],
                optics=field(m))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--room",action="store_true",help="Include the meter, BNC leads and room props")
    print(json.dumps(run(parser.parse_args().room),indent=2))
