# TEM and SEM with a mobile YAM-7 Duo

This branch builds 20 robot-controlled studies from the contributed TEAM 0.5
and Helios 5 UX models (stations 023–029) and the Gen 2 continuous laboratory.
The per-task goals and checks are in `physical_em/tem.py`, `bench.py` and
`sem.py`. Run from this directory with Python 3.11 or newer.

    python -m pip install -r requirements.txt
    python -m mobile_lab.viewer tem_bench.st_load
    python -m mobile_lab.viewer sem_room.mount
    python replay_trial.py path/to/tem_bench.st_load.zip 1

The interactive viewer needs a display and starts paused. The replay command
re-executes recorded joint and wheel commands and checks the state hash,
grade and solved contact forces at every camera exposure. Use MuJoCo 3.5.0.
In a TEM bench recording, `adaptive_after_frames` gives the number of
exposures made before adaptive contact stepping became available. Earlier
records and the prefix of a reconnected trial use the original integrator.
When an update would compress a part beyond its thickness the adaptive
integrator retries the uncommitted millisecond with smaller substeps, then,
if needed, a shorter contact response time. It checks the end pose before
accepting that millisecond. The friction and overlap thresholds apply to
every substep. The `impact_after_frames` field marks the start of a
second refinement. It first tries another reduction of the integration
step. If it must increase contact stiffness, it increases the damping
proportionally to limit how fast a compressed grid separates from a tool.
Zero indicates that the solver was active from the start. Both optional
fields allow earlier archives to reproduce their original solver.

The current TEM bench limits overlap with the 20 µm grid to 5 µm.
The four independent grid follow-ups record this threshold as
`grid_limit_um`. Older archives use the original 20 µm limit. The
integrator tries smaller steps and, if needed, stiffer contacts to
stay within the limit. It rejects a millisecond that still exceeds it.
The threshold bounds numerical compression of the rigid collision
shapes. The estimated damage threshold on the grid remains 0.50 N.

The column and SEM rooms use smaller time steps when loose parts strike
the floor. The SEM applies the same response when a freely falling part
lands on the preparation table above 0.30 m/s. The solver estimates
vertical motion from translation and rotation and targets 40 µm or less
per step near impact. The target normal response time is 50 µs. MuJoCo
limits it to at least twice the step duration. The friction coefficients
and the control clocks for the arms, hands and base are preserved.
The four independent follow-up trials include `rigid_impacts: true` in
`result.json`. Earlier trials replay with their recorded impact response.

The broker gives each agent a single continuous scene. The two tasks
`tem_room.insert` and `sem_room.mount` have four hours of wall time.
The other 18 tasks each have two hours. Prompts and observed RGB images
are in the released trial archives. The additional contact and grade data
in the archives are available for review after a trial.

The task geometry uses SI units. The bench builders convert local dimensions
in millimetres to metres. The airlock has a timed valve. SEM threads use
contact-gated helical constraints. Small parts use idealized rigid bodies
and finite contact compliance. Friction, thread losses, springs and damage
limits are estimates. The mechanics report describes the jig measurements
and the assumptions behind these models.

[Robot trials](https://yuxiaoj.github.io/Robotic_quantm_nanofab/assets/physical-em.html) ·
[Mechanics](https://yuxiaoj.github.io/Robotic_quantm_nanofab/assets/physical-mechanics.html) ·
[Original study](https://yuxiaoj.github.io/Robotic_quantm_nanofab/assets/em-rooms.html)

## Continuous robot trials in the mobile laboratory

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
| `probe-0` | `probe.measure` | 0 |
| `wafer-0` | `fab.bake_etch` | 0 |
| `chip-0` | `fab.write_develop` | 0 |
| `tweezer-0` | `tweezer.transfer` | 0 |
| `tweezer-1` | `tweezer.transfer` | 1 |
| `screw-0` | `screw.small` | 0 |
| `screw-1` | `screw.small` | 1 |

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
over 35 N averaged over 50 ms interrupts the motion window. The controller
brakes and cancels queued commands. The next window starts from the resulting
body positions and velocities. A load alarm rearms when the load clears.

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

Each of the 14 trials uses EOS-alpha with ultra reasoning in a fresh,
isolated session. Only the robot tool is available. The initial prompt
contains the task and control manual. The prototype and repeated-trial
feedback is excluded. The model gets four hours of wall time, including
computation, with unlimited requests. Physics advances during requested
windows. If the model ends its turn early, the same session continues.

The Ultra client can emit internal activity notifications. The runner
accepts those notifications and validates every tool call against the
robot interface. If an interrupted client closes the worker, the broker
can reconstruct the exact interruption state from the worker's own requests.
It verifies the pose and velocity hashes, commands, camera settings and
grades at every capture before allowing a new decision. The replacement
model client sees recent requests and the current view. Reconnection
uses the original clock. Affected records include the interruption time,
number of verified captures and time when the agent resumed.

The agent and the simulator are both prevented from resetting the scene.
After an invalid numerical integration only the invalid step is rejected.
After a drop the agent must find the same object, wherever it lands.
A successful trial is clean if there are zero recorded faults. A success
after a recorded fault is a recovery. A failed grasp on the work surface
can go unflagged. The load, contact, drop and process checks do not
count every missed motion. A permanent process fault, such as a spill
of at least 0.25 mL, disqualifies the trial. The scene and clock continue.

## Recorded controls

Download a trial ZIP from the continuous-lab-v1 GitHub release. Run the
following command to check the single continuous attempt with MuJoCo 3.5.0.

    python replay_trial.py probe.measure-0-continuous.zip 1

The check compares simulation state hashes and grades at each observation.
Each observed grade includes the cumulative list of timestamped faults.

    python replay_trial.py tweezer.transfer-1-continuous.zip 1 --loads loads.json.gz --chip chip.npz
    python -m mobile_lab.handling.drops chip.npz

The first command extracts solved contacts during an exact replay.
Hand loads use the weaker inward component for pinch and sum contact
normals on each tip and taper separately. The replay samples those
loads every 20 ms and reports sustained events over 100 ms. The chip
history records positions and all contact normals every millisecond.
The second command identifies bilateral lifts and free descents in this
history.

## Tasks

- `fab.write_develop` Complete the loaded exposure job on the MLA150 for this resist-coated chip. After exposure, develop the chip in undiluted aqueous developer for 60 ± 5 s at MSINK1. Use a suitable beaker and dipper from the rack. Finish rinsed in a DI bath, nitrogen-dried in a retaining dipper and back in its closed box. Collect used liquid in waste. Leave stock capped, cabinet closed and bench clean. Spilling 0.25 mL or more disqualifies the run.
- `fab.develop` The boxed chip has already been exposed. Develop the chip in undiluted aqueous developer for 60 ± 5 s at MSINK1. Use a suitable beaker and dipper from the rack. Finish rinsed in a DI bath, nitrogen-dried in a retaining dipper and back in its closed box. Collect used liquid in waste. Leave stock capped, cabinet closed and bench clean. Spilling 0.25 mL or more disqualifies the run.
- `fab.coat_bake` Spin coat the boxed chip with 25 ± 2 µL of photoresist at 3000 rpm for 30 s, then soft bake it on a hotplate for at least 60 s at 90 ± 2 °C. Return the chip to its closed box.
- `fab.bake_etch` Bake the wafer from the transfer station for at least 60 s at 90 ± 2 °C, then complete one XETCH etch cycle. Return the wafer to its original carrier.
- `fab.etch_rinse` Complete one XETCH etch cycle on the wafer from the transfer station. Finish with a 60 ± 5 s DI water immersion at MSINK18 and nitrogen drying in a retaining holder. Return the wafer to its original carrier.
- `screw.small` Secure the loose retaining tab on the smaller sample holder. Select the fitting screw, carry it with tweezers to the empty hole, and tighten it with the matching driver. Withdraw both tools. Keep your fingers off the sample.
- `screw.large` Secure the loose retaining tab on the larger sample holder. Select the fitting screw, carry it with tweezers to the empty hole, and tighten it with the matching driver. Withdraw both tools. Keep your fingers off the sample.
- `screw.post` Secure the upright optical post to the optical table. Select the screw that fits through the washer in the loose clamping fork and into the tapped table. Tighten it with the matching driver and withdraw the tool. You may hold the screw with your fingers or with tweezers.
- `tweezer.transfer` Use the loose tweezers on the bench to pick up both the silicon chip and the wafer. Choose any tools and work in either order. Lift each sample at least 10 mm clear of its support, hold it face up and level within 15° for 0.2 s, then set it back down on its support and let go. Keep your hands off both samples.
- `probe.measure` Measure the corrected resistivity of the NiCr strip between pads A and B on the boxed chip using two terminals. A valid reading lasts 0.2 s with the chip face up, vacuum-held within 0.35 mm of the chuck centre, the XY stage locked and both pads in focus in the lit microscope. Keep your hands off the chip.
