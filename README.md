# Fabrication & electronics

[Open the live gallery](https://yuxiaoj.github.io/Robotic_quantm_nanofab/)

Choose from 15 stations and 38 manipulation tasks. Select **Run baseline** or
use the manual controls. MuJoCo 4.0.1 runs locally in your browser through WebAssembly.
Browse 150 Blender renders and select **Inspect pose in 3D** to explore a pictured state.

Select **Dual arms** to operate the YAM-7 Duo and Sharpa Wave hands.
The MLA, XETCH, both wet benches and the four-plate station stop a trial
if either wrist camera or its bracket comes within 8 mm of a collision
surface. Select **Reset** to retry. At Sink 1, changing from the bath
cover to a rinse task places the stand in front of the basin.

Open **Dimensions & sources** for equipment references. The MLA starts with
an empty chuck and a loose chip on the loading pad. Click a switch in 3D or
use the panel to press it. The gauge reaches −60 kPa when the part covers the
port. A second press vents it. On the X3, vent and lift the lid before swinging
the arm. **Align microscope** centers the test field. **Fine focus** moves the
objective. Click the image inset to enlarge it.

The wet benches use a retractable 1.10 m line for each handheld nozzle.
Move the grip fixture to a handle and grip it before lifting. Squeeze the
trigger to regulate flow. The WAFAB manual gives supply pressures of 45 psi
for DI water and 40–60 psig for N₂. Nozzle pressures of 170 and 105 kPa
gauge respectively are estimates. The jet model applies recoil and impact
loads, with immediate drainage. Chamber pressure, spring forces, heating
and microscope optics are simulated. The camera interpolates a synthetic
focus stack from the project's circular-pupil microscope model.

| Instrument | Tasks |
| --- | --- |
| Heidelberg MLA150 | Toggle the window and bay light, stop and reset motion, place a chip over the 3 mm port and switch vacuum on or off |
| XACTIX XETCH X3 | Pump and vent, retract the hood, lift the lid, swing the microscope and focus the sample camera |
| Sink 1 · WAFAB MSINK1 | Lift a bath cover onto the rest, aim DI or N₂ into the basin, swivel the tap and control the hood plate |
| Sink 2 · WAFAB MSINK18 | Open waste funnels, use the tap, extend either spray line and control the hood plate |
| Four digital hotplates | Set the numbered plates independently and slide the pickup stage to the right |
| Wet bench with beakers | place a filled beaker upright on a mark; pour all the liquid into a second beaker, slowly, with the two beakers aligned |
| Kinematic mirror mount with HeNe laser | the red spot starts at a random place on the target card: bring it to the centre, or to a marked point, with the two knobs (the beam path itself is not drawn) |
| 150 mm wafer transfer | move a wafer with tweezers; move a wafer with the vacuum wand (button held, cup in contact); carry a loaded cassette with its open side facing up and seat it |
| Squeeze bottles and droppers | one drop from an eye-drop bottle; one drop from a glass dropper; 25 mL from a wash bottle into a beaker |
| Plasma system with latched door | unlatch and open the door |
| March CS-1701 clamshell chamber | break the seal and lift the lid |
| Spin coater with keyed vacuum chuck | lift the lid off and set it on its pad; turn the chuck until its keyway is over the shaft key, slide it on and push it onto its seat |
| Dilution refrigerator (whole insert, opened) with a sample holder | take the missing M3 screw of the sample box out of its stand on the tool shelf, start it by hand (one to two turns), then drive it home with the 2.5 mm hex screwdriver and tighten to 0.35–0.80 N·m, not tighter; put the hanging coax line's plug on the named open SMA port (A1 or A2), run the nut down hand-tight, then tighten it with the break-over torque wrench until it gives way (0.45 N·m) |
| SR830 lock-in amplifier with a BNC cable | lock the plug onto the named front-panel jack (grooves over the studs, push, quarter turn); unlock it and lay the cable back on the mat |
| SMA patch panel | start the cable's coupling nut on the named jack, run it down five turns hand-tight, turning only the nut, then tighten it with the break-over torque wrench until it gives way (0.45 N·m; accepted 0.30–0.60) |

Each baseline replays the native controller's recorded commands into live physics in the browser.
The panel shows "drift": how far the bodies stray from the native (MuJoCo 3.3.7) run of the same task.

## Hosting

The folder is a static site. Any static host works; nothing needs to be built.

- **GitHub Pages:** push this folder to a repository's `main` branch and set *Settings → Pages → Source* to
  *GitHub Actions*. The included workflow (`.github/workflows/pages.yml`) publishes it.
- **Local check:** `python3 -m http.server 8000` in this folder, then open http://127.0.0.1:8000/.

`tests/physics.html` replays every baseline without drawing and reports the drift per task.

Third-party components and their licences are listed in [THIRD_PARTY.md](THIRD_PARTY.md).

## Robot floor stand

`robot/` shows all ten setups with a YAM-7 Duo (two 7-axis arms on a floor stand) and two Sharpa Wave
hands, with live physics and manual control of the arms and fingers. Tasks are not graded on that page.
