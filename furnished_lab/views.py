"""In-room inspection angles in metres, with lens lengths in millimetres."""
from mobile_lab.process_demo import shot
from mobile_lab.process import WAFER_TASKS
from . import workstations


def shots(task,seed):
    from . import aisle, cleanrooms, benches
    station = cleanrooms if task.startswith("fab.") else benches
    return {**station.shots(task,seed), **workstations.shots(task,seed), **aisle.shots(task)}


def composition(views,task,seed,pivot):
    wafer = task in WAFER_TASKS
    if task.startswith("fab."):
        main = "XETCH and wafer transfer" if wafer else "MLA150 and spin station"
        sink = "MSINK18" if wafer else "MSINK1"
        views["room"] = shot(main,(-.74,-.90,1.56),(.30,-3.91,1.12),18)
        views["wet"] = dict(shot(sink+" and glassware",(1.18,-3.18,1.54),
                                 (.20,.22,1.16),20),hide_robot=True)
        views["hood"] = dict(shot(sink+" wet hood",(.43,-2.22,1.40),
                                  (0.,.16,1.10),28),hide_robot=True)
        views["aisle"] = shot("Process aisle",(-3.04,-1.14,1.41),(.60,-2.74,1.27),19)
        views["robot"] = shot("YAM-7 Duo at the workbench",(2.23,-.88,1.43),
                               pivot+[-.10,-.15,.065],24)
        views["plan"] = dict(shot("Room cutaway",(-12.6,6.54,12.90),
                                  (-.08,-1.61,1.12),47),cut=["west","north","roof"])
        views["reverse"] = dict(shot("Cutaway toward the wet hood",(11.2,-10.71,13.68),
                                     (0.,-1.71,1.17),46),cut=["east","south","roof"])
    else:
        name = "Optical table" if task.startswith("screw.") else "Probe station"
        views["room"] = shot(name+" and workstation",(1.44,-2.61,1.58),(-.06,.41,1.13),24)
        views["aisle"] = shot("From the workstation",(-2.219,-1.946,1.74),(.01,.27,.965),21)
        views["plan"] = dict(shot("Room cutaway",(7.21,-10.89,10.37),
                                  (-.02,-.81,1.09),48),cut=["south","east","roof"])


def panorama(task):
    if task.startswith("fab."):
        return [0.,-1.80,1.52]
    return [.12,-1.889,1.46]
