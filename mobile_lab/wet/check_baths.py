"""Replay interrupted support and check the 55–65 s immersion window."""
from mobile_lab.cell import Cell
from mobile_lab.wet.monitor import Monitor
from mobile_lab.process_demo import Stages


def check(cell, task, intervals, target):
    wash = Monitor(cell.m, cell.d, task, 0)
    for duration, cup, support in intervals:
        for _ in range(round(duration / .01)):
            wash.time_bath(.01, cup, support)
    assert not wash.treated
    wash.time_bath(.01, None, False)
    assert wash.treated == target, (task, intervals, wash.best)


def timers(cell, task):
    for seconds in (54.99, 55, 60, 65, 65.01):
        check(cell, task, [(seconds, "one", True)], 55 <= seconds <= 65)
    # Recorded development intervals after the contact-gap tolerance.
    check(cell, task, [(55.23, "one", True), (.03, "one", False),
                       (7.48, "one", True)], True)
    check(cell, task, [(45.92, "one", True), (.04, "one", False),
                       (16.90, "one", True)], False)
    check(cell, task, [(59, "one", True), (7, "one", False)], False)
    check(cell, task, [(30, "one", True), (30, "two", True)], False)
    check(cell, task, [(30, "one", True), (.01, None, False),
                       (30, "one", True)], False)


def run():
    for task in ('fab.develop', 'fab.etch_rinse', 'fab.write_develop'):
        cell = Cell(task, robot=False, visual=False)
        timers(cell, task)
        stage = Stages(cell.m, cell.d, task, 0)
        for _ in stage.replay():
            pass
        grade = stage.monitor.score()
        assert grade['success'], grade
        wet = grade['wet']
        print(task, "longest bath", wet['full_bath_s'], "s · supported", wet['immersion_s'], "s")


if __name__ == '__main__':
    run()
