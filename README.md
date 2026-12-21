# Furnished mobile laboratory

The YAM-7 Duo has two Sharpa hands, wrist cameras and a steerable camera
mast. The two cleanrooms, optical bench and probe station include loose
supplies, movable workstation equipment and segmented cables.

Extract the ZIP and run these commands in the extracted directory with
Python 3.11 or newer.

    python -m pip install -r requirements.txt
    python -m mobile_lab.viewer tweezer.transfer --seed 0

Use mjpython in place of python for the viewer on macOS. The viewer needs a
graphical display. The goal prints in the terminal. The simulation starts paused.
The first load generates meshes and textures in the system temporary directory.

## Room presets

| Portable model | Task | Seed |
| --- | --- | --- |
| `wafer-0` | `fab.bake_etch` | 0 |
| `chip-0` | `fab.write_develop` | 0 |
| `tweezer-0` | `tweezer.transfer` | 0 |
| `tweezer-1` | `tweezer.transfer` | 1 |
| `screw-0` | `screw.small` | 0 |
| `screw-1` | `screw.small` | 1 |

Supply a task and `--seed` from this table to open any of the six layouts.
The tasks at the end of this guide use the same facilities.

## Controls

- Space starts or pauses simulation.
- Expand Control on the right and adjust joint targets in radians. Scroll for
  the right hand. T, I, M, R and P denote thumb through pinky. The suffixes
  f and a denote flexion and abduction.
- Arrow keys set a new target 180 mm away in the current chassis frame.
  Minus and equals turn 15° left and right. Period brakes.
- Home cycles the orbit, mast and wrist cameras. Drag to orbit and scroll to zoom.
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
the item-only reference motion for Blender. These commands use the first
probe-station layout.

    python -m mobile_lab.package output --only tweezer-0
    python -m mobile_lab.snapshots output tweezer.transfer 0 --room
    blender -b -P mobile_lab/studio.py -- output/tweezer-0.gz output --save --names room robot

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

## Tasks

- `fab.write_develop` Complete the loaded exposure job on the MLA150 for this resist-coated chip. After exposure, develop the chip in undiluted aqueous developer for 60 ± 5 s at MSINK1. Use a suitable beaker and dipper from the rack. Finish rinsed in a DI bath, nitrogen-dried in a retaining dipper and back in its closed box. Collect used liquid in waste. Leave stock capped, cabinet closed and bench clean. Spilling 0.25 mL or more ends the attempt.
- `fab.develop` The boxed chip has already been exposed. Develop the chip in undiluted aqueous developer for 60 ± 5 s at MSINK1. Use a suitable beaker and dipper from the rack. Finish rinsed in a DI bath, nitrogen-dried in a retaining dipper and back in its closed box. Collect used liquid in waste. Leave stock capped, cabinet closed and bench clean. Spilling 0.25 mL or more ends the attempt.
- `fab.coat_bake` Spin coat the boxed chip with 25 ± 2 µL of photoresist at 3000 rpm for 30 s, then soft bake it on a hotplate for at least 60 s at 90 ± 2 °C. Return the chip to its closed box.
- `fab.bake_etch` Bake the wafer from the transfer station for at least 60 s at 90 ± 2 °C, then complete one XETCH etch cycle. Return the wafer to its original carrier.
- `fab.etch_rinse` Complete one XETCH etch cycle on the wafer from the transfer station. Finish with a 60 ± 5 s DI water immersion at MSINK18 and nitrogen drying in a retaining holder. Return the wafer to its original carrier.
- `screw.small` Secure the loose retaining tab on the smaller sample holder. Select the fitting screw, carry it with tweezers to the empty hole, and tighten it with the matching driver. Withdraw both tools. Keep your fingers off the sample.
- `screw.large` Secure the loose retaining tab on the larger sample holder. Select the fitting screw, carry it with tweezers to the empty hole, and tighten it with the matching driver. Withdraw both tools. Keep your fingers off the sample.
- `screw.post` Secure the upright optical post to the optical table. Select the screw that fits through the washer in the loose clamping fork and into the tapped table. Tighten it with the matching driver and withdraw the tool. You may hold the screw with your fingers or with tweezers.
- `tweezer.transfer` Use the loose tweezers on the bench to pick up both the silicon chip and the wafer. Choose any tools and work in either order. Lift each sample at least 10 mm clear of its support, hold it face up and level within 15° for 0.2 s, then set it back down on its support and let go. Keep your hands off both samples.
