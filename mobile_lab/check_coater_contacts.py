"""Recheck four spin-coater lid positions from the mobile robot trials."""
import numpy as np

from mobile_lab.cell import Cell


# Simulation time (s), world position (m) and lid orientation (wxyz).
CASES = [
    (41.770, (
        2.0900322844000376, -3.866991590158785, 1.0900016169580504,
        -4.362887823200315e-05, -1.8274911166624766e-06,
        9.80306363382005e-06, 0.9999999989985411,
    )),
    (72.054, (
        2.089991696830139, -3.867004040163859, 1.0900008982266327,
        -8.20071466568279e-05, 4.081576241398779e-06,
        -5.201937538987379e-06, 0.999999996615554,
    )),
    (7.037, (
        2.0899927826895572, -3.867019155490358, 1.0900000289440535,
        -1.869190651347993e-05, -1.2801447026473619e-07,
        1.0377908124075937e-07, 0.9999999998252931,
    )),
    (10.803, (
        2.0898873891408116, -3.867091746682057, 1.0900004170539177,
        0.00014740484018023245, -1.910200443129292e-06,
        8.240329522352454e-06, 0.9999999891001308,
    )),
]


def main():
    for time, pose in CASES:
        cell = Cell("fab.coat_bake", 0, robot=False)
        m, d = cell.m, cell.d
        lid = d.joint("spin/lid_free")
        lid.qpos[:] = pose
        tolerance = m.opt.ccd_tolerance
        assert cell.score()["ccd_retries"] == 0
        cell.step({})
        moved = np.linalg.norm(lid.qpos[:3] - pose[:3])
        assert abs(d.time - .020) < 1e-12 and m.opt.ccd_tolerance == tolerance
        assert cell.failure is None and not d.warning.number.any()
        assert moved < .0001 and np.linalg.norm(lid.qvel[:3]) < .1
        retries = cell.score()["ccd_retries"]
        print(f"Lid at {time:.3f} s · {retries} retries · {moved*1e6:.1f} µm displacement")


if __name__ == "__main__":
    main()
