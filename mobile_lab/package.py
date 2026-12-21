"""Bundle the furnished rooms as standalone MJCF models or a graded Python kit."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import xml.etree.ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile

from rooms import export
from rooms.recording import output_file
from .cell import Cell, MODULES, author
from .native import ROOT, SOURCES, numbers
from .viewer import overview

MODELS = {
    "probe-0": ("probe.measure", 0),
    "wafer-0": ("fab.bake_etch", 0),
    "chip-0": ("fab.write_develop", 0),
    "tweezer-0": ("tweezer.transfer", 0),
    "tweezer-1": ("tweezer.transfer", 1),
    "screw-0": ("screw.small", 0),
    "screw-1": ("screw.small", 1),
}
ROBOT = Path("robotics/workcells/embodiments")
RUNNER = "measurement-lab"
MUJOCO_VERSION = "3.5.0"
REQUIREMENTS = f"mujoco=={MUJOCO_VERSION}\nnumpy>=2.2,<3\nscipy>=1.14,<2\nPillow>=11,<13\n"
SETTLE_COMMANDS = 160

VIEW_SCRIPT = '''"""Load the measured start pose in the standard MuJoCo viewer."""
from pathlib import Path

import mujoco as mj
import mujoco.viewer


def load():
    path = str(Path(__file__).with_name("room.xml"))
    model = mj.MjModel.from_xml_path(path)
    data = mj.MjData(model)
    mj.mj_resetDataKeyframe(model, data, model.key("room/snapshot").id)
    mj.mj_forward(model, data)
    return model, data, path


if __name__ == "__main__":
    mj.viewer.launch(loader=load, show_left_ui=False)
'''

ROOM_TEXT = """# Furnished mobile laboratory · {task} · layout {seed}

Extract this ZIP into its own directory. With a graphical display and
Python 3.11 or newer, run these commands in that directory.

    python -m pip install mujoco=={version}
    python view.py

The native viewer starts at {time:.1f} s. Press Space to pause or resume.
Expand Control to adjust the raw actuators. Double-click a loose object
to select it. Hold Ctrl and drag with the right mouse button to apply a
force. Ctrl and left drag apply a torque.

For another MuJoCo application, load room.xml, restore the room/snapshot
keyframe and call mj_forward. The XML loads the mechanical reference pose
until you apply the keyframe. The Python loader in this directory also works
without a display.

    from view import load
    model, data, path = load()

The model contains the free objects, articulated cables, contacts and
robot actuators. The instrument readings and liquid levels in this file
show the values at the saved instant. Use measurement-lab.zip for live
instrument and fluid updates, coordinated driving, joint trajectory
control and task grading.

The YAM-7 and Sharpa models include custom mounting, controls and contact
geometry. Their licenses and the DejaVu font license accompany this model.
"""

RUNNER_TEXT = """# Two-terminal probe station and mobile laboratory

The YAM-7 Duo has two Sharpa hands, wrist cameras and a steerable camera
mast. The two cleanrooms, optical bench and probe station include loose
supplies, movable workstation equipment and segmented cables.

Extract the ZIP and run these commands in the extracted directory with
Python 3.11 or newer.

    python -m pip install -r requirements.txt
    python -m mobile_lab.viewer probe.measure --seed 0

Use mjpython in place of python for the viewer on macOS. The viewer needs a
graphical display. The goal prints in the terminal. The simulation starts paused.
The first load generates meshes and textures in the system temporary directory.

## Room presets

| Portable model | Task | Seed |
| --- | --- | --- |
{models}

Supply a task and `--seed` from this table to open any of the seven layouts.
The tasks at the end of this guide use the same facilities.

## Controls

- Space starts or pauses simulation.
- Expand Control on the right and adjust joint targets in radians. Scroll for
  the right hand. T, I, M, R and P denote thumb through pinky. The suffixes
  f and a denote flexion and abduction.
- Arrow keys set a new target 180 mm away in the current chassis frame.
  Minus and equals turn 15° left and right. Period brakes.
- Home cycles the orbit, mast, wrist and station cameras. Drag to orbit and scroll to zoom.
- Enter prints the grade, force readings and instrument state in the terminal.
  Backspace restores the same layout.
- To move a loose object in the running viewer, double-click to select it.
  Hold Ctrl and drag with the right mouse button to apply a force. Use the
  left button with Ctrl to apply a torque.

## Python control

    from mobile_lab.cell import Cell

    cell = Cell("tweezer.transfer", seed=1)
    target = cell.arms["left"].target.copy()
    target[0] -= 0.03
    cell.step({"left": target, "base": [120, 0, 0], "mast": [15, 48, 2]})
    for _ in range(99):
        if cell.done:
            break
        cell.step({})
    cell.refresh()
    print(cell.score(), cell.display())

Each command advances up to 20 ms. Targets persist. Each side takes 7 arm
and 22 hand angles in radians, in the order given by cell.arms[side].names.
Base targets are relative right and forward displacements in mm and rotation
to the left in degrees. The mast takes pan left and tilt down in degrees and
a zoom factor. Direct robot contact with a protected sample or a link load
over 35 N averaged over 50 ms ends the attempt.

Use `Cell(task, seed, visual=False)` for headless physics and grading.
For your own renderer, call `cell.refresh()` after stepping to update camera
poses and instrument surfaces. The four numbered bake stations display
surface temperatures. Auxiliary heater displays show dial settings.
The chamber, exposure and coating instruments report their process state
through `cell.display()`.

## Checks

    python -m mobile_lab.probe.check --room
    python -m mobile_lab.snapshots output probe.measure 0 --room
    python -m mobile_lab.probe.check_meter

The first command measures dial travel, needle contact, die and stage
slip, and through-lens image shifts. The second operates a robot-free
fixture, saves the room and measured views and checks the final grade.
The third tests each pair of leads on HI and LO under a 30 N pull.
To see the microscope image at each fixture stop, run

    from PIL import Image
    from mobile_lab.cell import Cell, author
    from mobile_lab.probe.microscope import capture

    cell = Cell("probe.measure", 0, robot=False)
    fixture = author(cell.task).replay(cell.m, cell.d, cell.task, 0, monitor=cell.monitor)
    for i, view in enumerate(fixture):
        Image.fromarray(capture(cell.d)).save(f"scope-{i}.png")
    print(cell.score())

The tweezer layouts include raised open cases around the wafer and chip.

    python -m mobile_lab.handling.squeeze
    python -m mobile_lab.handling.slip

These two checks measure jaw opening versus finger force and the load
needed to keep the empty tool from slipping vertically. Both report forces
per side in newtons. The spring rates and friction coefficients are
estimates. The transfer die measures 5 × 5 × 0.525 mm. Its edge height
affects contact geometry and its mass. The probe station uses a
10 × 10 × 0.525 mm die with a 100 nm NiCr strip and widened tweezers.

    python -m mobile_lab.handling.carry

This headless check compares firm and weak grips on a chip and a wafer
during lateral travel. It starts with the free samples and tools in posed
grasps. For a separate item-only pickup and release reference, run

    from mobile_lab.cell import Cell, author

    task = "tweezer.transfer"
    cell = Cell(task, 0, robot=False)
    for view in author(task).replay(cell.m, cell.d, task, 0):
        cell.monitor.update(.02)
    print(cell.score())

## Export and render

Write a portable model with a settled keyframe or export camera views and
the item-only reference motion for Blender.

    python -m mobile_lab.package output --only probe-0
    python -m mobile_lab.snapshots output probe.measure 0 --room
    blender -b -P mobile_lab/studio.py -- output/probe-0.gz output --save --names room robot

The last command uses Blender 4.2 and Cycles. It saves a packed, editable
scene and renders two views. Add `--width 800 --samples 8` for a quick
preview. The portable MJCF files save the settled simulation after 3.2 s.

The YAM-7 and Sharpa models use custom
mounting, controls and contact geometry. Their licenses and upstream source
references are in robotics/workcells/embodiments. The font license is in
assets/fonts.

## Agent interface

On Linux with libseccomp.so.2 and working EGL, the following writes the
isolated agent's initial images, prompt and tool schema into a new folder.

    MUJOCO_GL=egl python -m mobile_lab.evaluation initial tweezer.transfer 0 --warm

The broker for a timed model run additionally uses Slurm, Bubblewrap and a
separately authenticated Codex CLI with access to the specified model.

Six previously passed layouts include fixed feedback in the initial
prompt. Read `mobile_lab/experience.json` for the text given to each
fresh session. The probe task starts without prior feedback.

## Recorded controls

Download a trial ZIP from the measurement-lab-v1 GitHub release. Run
the following command to check the first attempt with MuJoCo 3.5.0.
Supply the desired attempt number after the path.

    python replay_trial.py probe.measure-0-1.zip 1

The check compares simulation state hashes and grades at each observation.
Use `check_start.py` with an earlier furnished-lab-v1 trial ZIP to test
its successful attempt against the new sample supports.

    python replay_trial.py tweezer.transfer-1-4.zip 1 --loads loads.json.gz --chip chip.npz
    python -m mobile_lab.handling.drops chip.npz
    python check_start.py tweezer.transfer-0-4.zip --variant tip
    python check_start.py tweezer.transfer-0-4.zip --thickness-um 300

The first command extracts solved contacts during an exact replay.
Hand loads use the weaker inward component for pinch and sum contact
normals on each tip and taper separately. The replay samples those
loads every 20 ms and reports sustained events over 100 ms. The chip
history records positions and all contact normals every millisecond.
The second command identifies bilateral lifts and free descents in this
history. The last two commands replay a passing sequence open-loop with
half the tip friction or a thinner chip. The robot executes the recorded
targets without adapting. These checks have their own measured outcomes.

## Tasks

"""


def licenses(archive):
    for brand in ("yam7", "sharpa"):
        archive.write(ROOT / ROBOT / (brand + ".LICENSE"), "LICENSE-" + brand + ".txt")
    archive.write(ROOT / "assets/fonts/LICENSE-DejaVu.txt", "LICENSE-DejaVu.txt")


def preset(root, cell):
    """Keep the initial orbit camera inside the room and preserve clipping distances."""
    center, azimuth, elevation, distance = overview(cell)
    stat = root.find("statistic")
    extent = distance / 1.5  # mjv_defaultFreeCamera
    scale = float(stat.get("extent")) / extent
    stat.attrib.update(center=numbers(center), extent=str(extent))
    clip = root.find("visual/map")
    for key in ("znear", "zfar"):
        clip.set(key, str(float(clip.get(key)) * scale))
    root.find("visual/global").attrib.update(azimuth=str(azimuth), elevation=str(elevation))


def snapshot(cell):
    """Set compiler defaults for state outside the native keyframe."""
    cell.refresh()
    root, m, d = deepcopy(cell.root), cell.m, cell.d
    export.physical_defaults(root, m, d)
    preset(root, cell)
    gimbal = root.find(".//body[@name='gimbal']")
    gimbal.attrib.pop("euler")
    gimbal.set("quat", export.coefficients(m.body("gimbal").quat))
    gimbal.find("camera").set("fovy", str(m.camera("overhead").fovy[0]))
    for node in root.findall("actuator/position[@name]"):
        i = m.actuator(node.get("name")).id
        if m.actuator_biasprm[i,2] != cell.drive_bias[i,2]:
            node.set("kv", str(-m.actuator_biasprm[i,2]))
    for node in root.findall("worldbody//body[@name]"):
        name = node.get("name")
        if name.endswith("/liquid"):
            body = m.body(name)
            node.find("inertial").attrib.update(
                mass=str(body.mass[0]), pos=export.coefficients(body.ipos),
                diaginertia=export.coefficients(body.inertia))
    for node in root.findall("worldbody//geom[@name]"):
        name = node.get("name")
        if name.startswith("wet/fluid/"):
            geom = m.geom(name)
            node.attrib.update(pos=export.coefficients(geom.pos), size=export.coefficients(geom.size),
                               rgba=export.coefficients(geom.rgba))
        if name.startswith("indicator/"):
            node.set("rgba", export.coefficients(m.geom(name).rgba))

    key = ET.SubElement(ET.SubElement(root, "keyframe"), "key", name="room/snapshot", time=str(d.time))
    for name, value in (("qpos", d.qpos), ("qvel", d.qvel), ("act", d.act), ("ctrl", d.ctrl),
                        ("mpos", d.mocap_pos), ("mquat", d.mocap_quat)):
        if value.size:
            key.set(name, export.coefficients(value))
    return root


def model_archive(path, task, seed):
    cell = Cell(task, seed)
    for _ in range(SETTLE_COMMANDS):
        cell.step({})
        if cell.done:
            raise ValueError(cell.score())
    export.bundle(snapshot(cell), path)
    with ZipFile(path, "a", ZIP_DEFLATED) as archive:
        licenses(archive)
        archive.writestr("README.md", ROOM_TEXT.format(task=task, seed=seed, version=MUJOCO_VERSION,
                                                        time=cell.d.time))
        archive.writestr("view.py", VIEW_SCRIPT)


# Shared scene builders and the isolated agent interface have lazy imports.
# Enumerate the needed files so logs, photographs and local settings stay private.
MODULE_FILES = {
    "benchmarks": (
        "afm_tasks beaker_tasks bench_handling bonder_tasks cleanroom_tasks fixture_control "
        "fridge_tasks imaging liquid lockin_tasks mirror_tasks mla_workflows nikon_handling "
        "nikon_optics nikon_tasks opening_tasks optics pads_layout pads_optics pads_tasks "
        "probe_tasks sim sma_tasks sma_wrench spin_tasks squeeze_tasks tasks thread "
        "tool_tasks transfer_optics transfer_tasks wafer_tasks zeiss_optics zeiss_tasks"
    ),
    "robotics/lab_stands": "__init__ cell layout relocate scene",
    "robotics/workcells": (
        "afm_force d415 dex_wrist dual dual_scene floor mounts overhead panda_wrist plates "
        "runtime sensors tactile wrist wrist_housing"
    ),
    "robotics/workcells/embodiments": "__init__ dex",
    "018_sink_1/partial_pour": "isolated sandbox",
    "019_sink_2/workflows": "joint_eval",
    "evaluations/cypher": (
        "afm_eval finger_rule joint_fk joint_policy joint_script live_clock live_script "
        "numerics retry robot run session webcam"
    ),
    "evaluations/rss": "harness protocol",
    "evaluations/suite": "claude_session public",
    "rooms": (
        "__init__ architecture artwork cartons cleanroom cleanroom_equipment decals dynamics export "
        "fabrication_finishes fabrication_lab fabrication_pen fabrication_props fabrication_stock "
        "fabrication_wear finishes geometry handling_lab handling_screen handling_wafer handling_wet "
        "hardware_finish jacket_finish laminate legends microscopy_details microscopy_props "
        "nanolab nanolab_art nanolab_carrier nanolab_machines nanolab_sinks native_worktop "
        "optical optical_auxiliary optical_bench optical_equipment optical_interior optical_trim "
        "photoptics photoptics_board photoptics_lab photoptics_layout photoptics_mirror "
        "photoptics_mounts photoptics_sample photoptics_screen photoptics_sources photoptics_table "
        "process_equipment process_equipment_art process_equipment_finish process_equipment_lab "
        "process_equipment_tools prop_finish props recording scene screens studio workstation_wear"
    ),
    "rooms/whole": (
        "__init__ litho litho_art litho_bench_art litho_cleaners litho_coater litho_controls "
        "litho_cylinders litho_inventory litho_microscope litho_objectives litho_props "
        "litho_storage litho_wash litho_wet litho_writer sample_seats"
    ),
    "tools": "cycles_device",
}


def model_files(path):
    yield path
    root = ET.parse(ROOT / path).getroot()
    compiler = root.find("compiler")
    for key in ("meshdir", "texturedir"):
        compiler.set(key, str(ROOT / path.parent / compiler.get(key, compiler.get("assetdir", ""))))
    for _, _, source in export.asset_files(root):
        yield source.relative_to(ROOT)


def python_files():
    for path in SOURCES.values():
        yield from model_files(Path(path))
    for side in ("left", "right"):
        name = f"yam7_sharpa_{side}.xml"
        yield from model_files(ROBOT / "assets" / name)
        yield ROBOT / "models" / name
    for brand in ("yam7", "sharpa"):
        yield ROBOT / (brand + ".LICENSE")
    yield Path("assets/fonts/LICENSE-DejaVu.txt")
    for folder, modules in MODULE_FILES.items():
        for module in modules.split():
            yield Path(folder, module+".py")
    for directory in ("", "assembly", "handling", "wet", "probe"):
        for file in (ROOT / "mobile_lab" / directory).glob("*.py"):
            yield file.relative_to(ROOT)
    for file in (ROOT / "mobile_lab/probe/plugs").iterdir():
        if file.suffix in (".obj", ".xml"):
            yield file.relative_to(ROOT)
    for directory in ("", "benches", "cleanrooms", "workstations"):
        for file in (ROOT / "furnished_lab" / directory).glob("*.py"):
            yield file.relative_to(ROOT)
    for name in ("assets/fonts/DejaVuSans.ttf", "assets/fonts/DejaVuSans-Bold.ttf",
                 "assets/fonts/DejaVuSans-BoldOblique.ttf", "assets/fonts/DejaVuSansMono.ttf",
                 "019_sink_2/workflows/tasks.json", "evaluations/rss/harness.txt",
                 "mobile_lab/assembly/taps.png", "mobile_lab/experience.json",
                 "check_start.py", "replay_trial.py"):
        yield Path(name)


def runner_archive(path):
    goals = {task:goal for family in MODULES for task,goal in author(family).GOALS.items()}
    models = "\n".join(f"| `{name}` | `{task}` | {seed} |" for name, (task, seed) in MODELS.items())
    text = RUNNER_TEXT.replace("{models}", models)
    text += "\n".join(f"- `{task}` {goal}" for task, goal in goals.items()) + "\n"
    catalog = json.loads((ROOT / ROBOT / "catalog.json").read_text())
    hardware = {name: meta for name,meta in catalog.items() if name.startswith("yam7_sharpa_")}
    sources = json.loads((ROOT / ROBOT / "SOURCES.json").read_text())
    sources = [s for s in sources if s["brand"] in ("yam7", "sharpa")]
    with ZipFile(path, "w", ZIP_DEFLATED, compresslevel=5, strict_timestamps=False) as archive:
        for file in sorted(set(python_files())):
            archive.write(ROOT / file, file.as_posix())
        archive.writestr((ROBOT / "catalog.json").as_posix(), json.dumps(hardware, indent=2))
        archive.writestr((ROBOT / "SOURCES.json").as_posix(), json.dumps(sources, indent=2))
        archive.writestr("README.md", text)
        archive.writestr("requirements.txt", REQUIREMENTS)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--only", nargs="+", choices=[*MODELS, RUNNER])
    args = parser.parse_args()
    for label in (args.only or [*MODELS, RUNNER]):
        destination = args.directory / (label+".zip")
        with output_file(destination) as path:
            if label == RUNNER:
                runner_archive(path)
            else:
                model_archive(path, *MODELS[label])
        print(label, destination.stat().st_size, "bytes", flush=True)
