"""Exercise the physical bayonets with a test load in place of the die."""
from itertools import permutations
import json
from math import isclose

import mujoco as mj
import numpy as np

from mobile_lab.cell import Cell
from . import bnc, meter


def bench(m, hi, lo):
    d = mj.MjData(m)
    mj.mj_forward(m,d)
    smu = meter.Meter(m,d,0)
    loads = {hi:(1,.003), lo:(2,.003)}
    states = set()

    def advance(ticks=1):
        for _ in range(ticks):
            mj.mj_step(m,d,nstep=round(.01/m.opt.timestep))
            smu.update(.01, loads)
            states.add(smu.score()["status"])

    def release():
        while smu.busy:
            advance()
        advance(12)
        assert not smu.message, smu.message
        assert not d.warning.number.any(), d.warning.number
        assert not any(d.eq_active[m.equality(f"probe/{i}/fixture").id] for i in bnc.LEADS)

    def check(contacts, status):
        smu.update(0., contacts)
        row = smu.score()
        assert row["status"] == status, row
        assert row["success"] == (status=="valid"), row
        if row["success"]:
            assert isclose(row["strip_ohm"], meter.STRIP)
            assert isclose(row["resistivity_ohm_m"], meter.RHO)
        else:
            assert row["resistivity_ohm_m"] is None
        return row

    advance(25)
    terminals = (("HI",hi), ("LO",lo))
    for port,i in terminals:
        smu.connect(i,port)
        release()
        assert smu.score()[port.lower()] == i
    assert states == {"open","turn","valid"}, states

    reading = check(loads, "valid")
    expected = meter.STRIP + meter.path_ohms(hi) + meter.path_ohms(lo) + .20
    assert isclose(reading["voltage_v"]/reading["current_a"], expected)
    check({hi:(2,.003), lo:(1,.003)}, "valid")
    check({hi:(1,.003), lo:(1,.003)}, "short")
    check({hi:(1,.003), lo:(2,meter.MIN_FORCE/2)}, "open")
    check({hi:(1,.003)}, "open")
    end = smu.ends[lo][1]
    d.eq_active[end] = False
    check(loads, "open")
    d.eq_active[end] = True

    # Pull upward on both released nuts. Only the studs oppose withdrawal.
    ids = [m.body(f"probe/{i}/bayonet").id for _,i in terminals]
    start = d.xpos[ids,2]
    for tick in range(20):
        d.xfrc_applied[ids,2] = min(3*tick,30.)
        advance()
        assert smu.score()["success"]
    slip = float(np.max(np.abs(d.xpos[ids,2]-start)))
    assert slip < .00003, slip
    d.xfrc_applied[ids,2] = 0.
    advance(10)

    for port,i in reversed(terminals):
        smu.disconnect(i)
        release()
        check(loads, "open")
        assert port not in smu.pins
        assert np.linalg.norm(smu.nuts[i].xpos-bnc.parked(i)) < .001
    return dict(hi=hi, lo=lo, resistance_ohm=round(expected,3),
                pull_N=30, pull_slip_um=round(slip*1e6,3))


def run():
    cell = Cell("probe.measure",robot=False,visual=False)
    return [bench(cell.m,hi,lo) for hi,lo in permutations(bnc.LEADS,2)]


if __name__ == "__main__":
    print(json.dumps(run(),indent=2))
