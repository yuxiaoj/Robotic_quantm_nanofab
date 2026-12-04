# Lab instruments 007–015: live MuJoCo in your browser

Ten lab setups with 19 manipulation tasks. The physics runs on the visitor's own computer
(MuJoCo 4.0.1 compiled to WebAssembly), so no server, account or installation is needed: open the page,
pick an instrument, and choose **Run baseline** or use the manual controls.

| Instrument | Tasks |
| --- | --- |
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
