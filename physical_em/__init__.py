"""Mobile TEM and SEM tasks with independently handled instruments and tools."""
from pathlib import Path

FAMILIES = {
    "tem": "tem",
    "tem_dt": "tem",
    "tem_room": "tem",
    "tem_bench": "bench",
    "sem": "sem",
    "sem_disk": "sem",
    "sem_room": "sem",
}
WORKFLOWS = ("tem_room.insert", "sem_room.mount")


def budget(task):
    family = task.split(".")[0]
    return 7200 if family in FAMILIES and task not in WORKFLOWS else 14400


def register_models():
    from mobile_lab.native import SOURCES
    models = Path(__file__).parent / "models"
    for filename in models.glob("*/*.xml"):
        SOURCES[filename.stem] = str(filename)
