"""Furnished mobile laboratory. Grading and robot control live in mobile_lab."""
from .workstations import visible


def decorate(root,task,seed):
    from . import aisle, cleanrooms, benches, workstations
    station = cleanrooms if task.startswith("fab.") else benches
    station.decorate(root,task,seed)
    workstations.decorate(root,task,seed)
    aisle.decorate(root,task)


def configure_dynamics(root):
    """Let resting props sleep. Keep all task and robot dynamics active."""
    option=root.find("option")
    option.find("flag").set("sleep","enable")
    option.set("sleep_tolerance","0.0005")

    def visit(node):
        if node.find("joint") is not None or node.find("freejoint") is not None:
            extra = node.get("name","").startswith("scene/")
            node.set("sleep","allowed" if extra else "never")
            return
        for child in node.findall("body"):
            visit(child)

    visit(root.find("worldbody"))
