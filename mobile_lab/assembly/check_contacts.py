"""Exercise recorded and synthetic screw orientations near the first thread in MuJoCo 3.3.7."""
import numpy as np

from mobile_lab.cell import Cell


# Task, layout, screw pose (world metres and wxyz), thread travel and angle.
# These cases put a cylinder edge against a platen, table or thread start.
RECORDED = [
    ("small", 0, (
        0.40626909813454803, 0.16951827735722513, 0.923004078108061,
        0.9988936313935229, -0.0019984292118804784, -0.0005621983244710774,
        0.04698088308229057,
    ), 0., 0.),
    ("small", 0, (
        0.406253690136981, 0.16952247671436246, 0.923002388006163,
        0.989759440352077, -0.0001251375491793453, -0.0009818006249844567,
        0.1427419722508793,
    ), 0., 0.),
    ("large", 0, (
        0.5587940384505612, 0.16370922146771935, 0.9259956967729726,
        0.9715522135538006, 1.2078766997597062e-05, -1.96027648392957e-05,
        -0.23682545430874713,
    ), 4.3761e-06, 0.0549914569),
    ("large", 1, (
        -0.4064720247632273, 0.16393866297869925, 0.9260012113480585,
        0.9924635750176666, -0.0005966109699756792, 0.00019029224453469135,
        0.1225384025820611,
    ), 0., 0.),
    ("post", 1, (
        -0.7618667760226405, 0.1778481868247368, 0.9127034039394563,
        0.7998322833291185, 0.0006500782736737798, 0.00028124851893737826,
        0.6002231392091091,
    ), 0., 0.),
]


# Near-coplanar cases that required a second or third search on the test host.
SYNTHETIC = [
    ("large", 0, (
        0.5588965596192652, 0.1638039626101482, 0.9260000002364234,
        0.25651220791669255, -3.588030579197996e-08, -4.691534986761338e-08,
        -0.9665409909515995,
    ), 0., 0.),
    ("large", 0, (
        0.5587487246888597, 0.1635962220512587, 0.9260000000602426,
        0.9948383330691675, 2.2264797391612444e-08, 2.587114800683514e-08,
        0.1014726123451993,
    ), 0., 0.),
    ("large", 1, (
        -0.40633891080683504, 0.16396064502986957, 0.9259999999490165,
        0.9880638481232352, 9.177326849311763e-09, 2.722419558468795e-08,
        -0.15404490264823267,
    ), 0., 0.),
    ("large", 1, (
        -0.40649177891322236, 0.1638856489902086, 0.9260000004772088,
        0.9767531771048709, -1.313238568720926e-07, -2.8479958229714956e-08,
        -0.21436704741056395,
    ), 0., 0.),
    ("post", 0, (
        0.7618482693281127, 0.17789777495320347, 0.9126999999543769,
        0.6758838244714424, -1.1155880629105285e-08, 1.8517187784468523e-08,
        -0.7370081789355232,
    ), 0., 0.),
    ("post", 0, (
        0.7618569565226779, 0.1779841269372554, 0.9127000002813699,
        0.6795338108026451, -4.2745076128247724e-10, -3.690974022490562e-08,
        -0.7336441916733435,
    ), 0., 0.),
    ("post", 1, (
        -0.7620292811275616, 0.17787893919008843, 0.9127000005570186,
        0.9736574150853856, -7.57728909305825e-09, -1.1204557160361351e-07,
        -0.22801587236250154,
    ), 0., 0.),
    ("post", 1, (
        -0.7619542823724271, 0.1776439398421998, 0.9127000000315187,
        0.9420717548175322, 1.2360969425730352e-08, -1.5370313144545873e-08,
        0.3354114022734096,
    ), 0., 0.),
    ("small", 0, (
        0.40621542161240076, 0.16947479712384958, 0.9230000001167634,
        0.9903923028598441, 2.8794273765785763e-08, -6.196574694263531e-08,
        0.13828624818097396,
    ), 0., 0.),
    ("small", 0, (
        0.4065276530708655, 0.1696578294165936, 0.9230000002651411,
        0.18363090551449257, 7.905108244092488e-08, -6.018241295584526e-08,
        0.9829952647596618,
    ), 0., 0.),
    ("small", 1, (
        -0.5587878716722481, 0.16949081248779552, 0.9230000000592221,
        0.7598487591707833, 2.523393592716603e-08, 5.552993860848612e-09,
        -0.6500998870839928,
    ), 0., 0.),
    ("small", 1, (
        -0.5589947186453305, 0.1696799061691548, 0.9230000004222,
        0.991488951047683, -1.9063861013339364e-07, 1.0272217779897308e-08,
        0.1301908597034697,
    ), 0., 0.),
]


def check(cases, *, single_step):
    for size, seed, pose, travel, angle in cases:
        cell = Cell("screw."+size, seed, robot=False)
        m, d = cell.m, cell.d
        screw = d.joint("screw/"+size+"/pose")
        screw.qpos[:] = pose
        d.joint("thread/"+size+"/travel").qpos[:] = travel
        d.joint("thread/"+size+"/angle").qpos[:] = angle
        tolerance = m.opt.ccd_tolerance
        assert cell.score()["ccd_retries"] == 0
        if single_step:
            # The synthetic poses sit off-axis. Check the first impulse
            # before a freely balanced screw can tip under gravity.
            error = cell._physics_step(m, d)
            assert error is None and not cell._physics_step.impossible_contact(m, d)
            duration = m.opt.timestep
        else:
            cell.step({})
            duration = .020
        moved = np.linalg.norm(screw.qpos[:3] - pose[:3])
        assert abs(d.time - duration) < 1e-12 and m.opt.ccd_tolerance == tolerance
        assert cell.failure is None and not d.warning.number.any()
        assert moved < .0001 and np.linalg.norm(screw.qvel[:3]) < .1
        # Collision reports can vary across platforms. Check the physical
        # outcome even if the initial collision search succeeded.
        retries = cell.score()["ccd_retries"]
        print(f"{size} {seed} · {duration*1000:g} ms · retries {retries} · {moved*1e6:.1f} µm")


def main():
    check(RECORDED, single_step=False)
    check(SYNTHETIC, single_step=True)


if __name__ == "__main__":
    main()
