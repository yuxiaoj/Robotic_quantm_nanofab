# Fabrication & electronics

[Standalone instruments](https://yuxiaoj.github.io/Robotic_quantm_nanofab/?tab=instruments) · [Lab rooms, Gen 1](https://yuxiaoj.github.io/Robotic_quantm_nanofab/?tab=gen1) · [Lab rooms, Gen 2](https://yuxiaoj.github.io/Robotic_quantm_nanofab/?tab=gen2) · [TEM & SEM](https://yuxiaoj.github.io/Robotic_quantm_nanofab/assets/em-rooms.html) · [Evaluations and replays](https://yuxiaoj.github.io/Robotic_quantm_nanofab/?tab=evaluations)

## iCEBreaker FPGA bench

The XYZ test head presses a spring-loaded switch, times a pulse, scans three keypad inputs and diagnoses an open lead. The four reference policies passed **20/20 recorded trials** across five seeds per task. Each seed 0 replay uses the saved logic capture and MuJoCo motion checked against that capture. Select **Run in MuJoCo** to execute the policy in the browser. [Interactive bench](https://yuxiaoj.github.io/Robotic_quantm_nanofab/assets/fpga.html) · [Results](https://yuxiaoj.github.io/Robotic_quantm_nanofab/?tab=evaluations&study=fpga) · [Open-lead replay](https://yuxiaoj.github.io/Robotic_quantm_nanofab/assets/fpga.html?task=fpga.find_open&play=1) · [Task and model sources](fpga/) · [Blender, MuJoCo and Gymnasium downloads](https://github.com/yuxiaoj/Robotic_quantm_nanofab/releases/tag/fpga-v1.0.0)

## Electron microscopy

To use both viewers offline, extract the ZIP and open **em_rooms_page.html** in Chrome or Edge. [Download the offline viewer (86 MB)](https://github.com/yuxiaoj/Robotic_quantm_nanofab/releases/download/em-rooms-v1/em_rooms_page.zip)

The TEAM 0.5 TEM and Helios 5 UX SEM results come from `sim_env_contrib/em_rooms_page.html`. Eight models each ran once per room with resets allowed. **0/16 robot trials** met the goal before reaching the spending limit. Both scripted room references passed. [Room scores, cameras and robot replays](https://yuxiaoj.github.io/Robotic_quantm_nanofab/assets/em-rooms.html#results)

Seven models each tried **18 instrument and tool tasks**, passing **100 of 126 trials**. The viewer has 135 images of the scripted procedures, 18 reference films, starting joint positions and control ranges. Select a model to see its final attempt in 3D and how it scored on each check. Replaying the recorded commands in MuJoCo 4.1.0 reproduced all 126 final grades. [Browse all 18 tasks by image](https://yuxiaoj.github.io/Robotic_quantm_nanofab/assets/em-replay.html#browse) · [All scores](https://yuxiaoj.github.io/Robotic_quantm_nanofab/assets/em-rooms.html#joint) · [Data and models](https://github.com/yuxiaoj/Robotic_quantm_nanofab/tree/em-media)

Six tasks involve loading a TEM grid or securing a SEM stub. The agent can move tools and set the gap between the tweezer jaws directly. The two YAM-7 Duo tasks, `tem.insert` and `sem.mount`, start after the sample is secured in its holder. [All six preparation tasks](https://yuxiaoj.github.io/Robotic_quantm_nanofab/?tab=evaluations&study=em-joint&q=sample+preparation)

| Load the TEM grid | Secure the SEM stub |
| --- | --- |
| [![Loading the single-tilt holder](assets/em/thumbs/tem_bench.st_load/5.webp)](https://yuxiaoj.github.io/Robotic_quantm_nanofab/assets/em-replay.html?task=tem_bench.st_load&mode=images&step=5) | [![Fastening the stub in the four-arm holder](assets/em/thumbs/sem.clamp/4.webp)](https://yuxiaoj.github.io/Robotic_quantm_nanofab/assets/em-replay.html?task=sem.clamp&mode=images&step=4) |

## EOS-alpha Ultra trials without resets

EOS-alpha met **7 of 14 goals (50%)** in one trial per layout. It passed the wafer bake and etch, both chip-and-wafer pickups, three of six screw installations and the two-probe measurement. All seven passes had zero recorded faults. Of the five trials with a recorded fault, **0 of 5** later reached the full goal.

The 13 furnished mobile lab layouts and the probe station each had at least one unsuccessful attempt. EOS-alpha received the goal, robot controls and camera views in a fresh sandbox for each layout. Each trial had one four-hour clock, unlimited requests and zero scene resets. A fault stopped queued motion. The robot could inspect the scene and keep working. Permanent process errors disqualified the trial. [All 14 scores, prompts and replays](https://yuxiaoj.github.io/Robotic_quantm_nanofab/assets/repeats.html?study=continuous#results) · [Selection record, simulator and trial downloads](https://github.com/yuxiaoj/Robotic_quantm_nanofab/releases/tag/continuous-lab-v1)

Six trials reached the deadline. The spin-and-bake trial stalled while closing the chip box. Its client disconnected with 12 min 6 s left. In a post-trial replay, rejecting impossible contact points let the robot’s original command close the box. This check is excluded from the score. Seven other clients reconnected early in their trials. Each resumed on its original clock after replaying its own commands and matching all prior state hashes and grades. [Box contact tests and replay verification](https://github.com/yuxiaoj/Robotic_quantm_nanofab/releases/tag/continuous-lab-v1)

In pickup layout A, the chip fell off its seat into the open box at 64.8 s. The robot retrieved it from the bottom and completed both pickups. The grader flags drops below the bench, so this in-box recovery counted as a clean pass. [Watch the slip](https://yuxiaoj.github.io/Robotic_quantm_nanofab/assets/repeats.html?study=continuous&trial=tweezer.transfer-0&run=1&t=64.6&angle=case-floor&speed=0.25#panel) · [Watch the regrasp](https://yuxiaoj.github.io/Robotic_quantm_nanofab/assets/repeats.html?study=continuous&trial=tweezer.transfer-0&run=1&t=100&angle=case-floor&speed=0.25#panel)

At the probe station the robot connected probes 1 and 3 to the meter and contacted pads A and B. It measured **146.690 Ω at 100 µA**. Correcting for the simulated leads and contacts gives **1.09 µΩ·m** for the NiCr strip. [Inspect both probe tips at the reading](https://yuxiaoj.github.io/Robotic_quantm_nanofab/assets/probe.html?study=continuous&view=trial&source=robot&at=pads&t=679.59)

## Five-run trials and probe station

Five independent EOS-alpha runs repeated each of the six previously passed layouts. Each session received the same written feedback for its layout and could reset the scene on a single four-hour clock. Of 30 runs, **4 passed on the first attempt and 8 within four hours**. The two pickup layouts start from open chip and wafer cases. They accounted for 7 passes, and the small sample holder accounted for 1. [Individual runs, prompts and replay controls](https://yuxiaoj.github.io/Robotic_quantm_nanofab/assets/repeats.html#results)

In the 29 pickup attempts, the 5 × 5 × 0.525 mm chip lost contact and fell during 2 of 27 observed lifts. Two other falls occurred outside those lifts. In one ejection, the solver reported 1.77 mm of overlap at each jaw. Treat its predicted trajectory with caution. The jaw spring rates and sliding coefficients are estimates. [Contact traces, drop criteria and sensitivity checks](https://yuxiaoj.github.io/Robotic_quantm_nanofab/assets/repeats.html#chip-tests)

The probe station has four XYZ manipulators, a movable chuck with a brake and vacuum, a zoom microscope, four loose BNC leads and a two-terminal source meter. The item demonstration measures 146.55 Ω at 100 µA. Subtracting simulated lead and contact resistances gives 146.06 Ω for the NiCr strip and 1.09 µΩ·m using the strip geometry. [Operate the station and inspect the robot trial](https://yuxiaoj.github.io/Robotic_quantm_nanofab/assets/probe.html) · [MuJoCo, Blender and Python downloads](https://github.com/yuxiaoj/Robotic_quantm_nanofab/releases/tag/measurement-lab-v1)

## Furnished mobile lab

Explore the XETCH and MSINK18 wafer room, the MLA150 and MSINK1 lithography room, a microscope bench and a Newport optical table. Select **Inspect in 3D** to orbit a scene or **Move objects** to pull on an item or flexible cable. The two tool-selection rooms each have two layouts. [Open the furnished lab](https://yuxiaoj.github.io/Robotic_quantm_nanofab/assets/furnished.html)

Across the six layouts, all 512 free props and 238 hinges or slides responded to a force or torque pulse. All 80 cable instances flexed relative to their sockets. The measurements use estimated material and contact properties. The Python simulator includes the wheeled YAM-7 Duo with Sharpa hands, instrument control and grading. [Physics checks](https://yuxiaoj.github.io/Robotic_quantm_nanofab/assets/furnished.html#mechanics) · [Browse the simulator source](https://github.com/yuxiaoj/Robotic_quantm_nanofab/tree/furnished-lab-v1) · [Download the models](https://github.com/yuxiaoj/Robotic_quantm_nanofab/releases/tag/furnished-lab-v1)

EOS-alpha passed **0/13 on the first attempt and 6/13 within four hours**. Each trial has one four-hour clock shared across attempts and unlimited requests. The 13 trials used 59 attempts. All 13 scripted item demonstrations passed. [EOS-alpha results and replays](https://yuxiaoj.github.io/Robotic_quantm_nanofab/assets/furnished.html#results)

- **Processing, 1/5.** The robot traveled 21.07 m, baked the wafer for 66.96 s at the target temperature, completed a 30 s XETCH cycle and returned the wafer. The four other workflows reached the time limit.
- **Wafer and chip handling, 2/2.** EOS-alpha used a 6WF paddle for both wafers, P-640-P tips for the chip in layout A and 709.CF tips in B.
- **Threaded installation, 3/6.** The first screw and driver lifted matched the fixture in all six trials. The M2 holder in B, M3 holder in A and optical post in B held their preload after tool withdrawal.

The M3 installation depended on friction at the tapered steel behind the tweezer tips. Replaying the same commands with this sliding coefficient reduced from 0.82 to 0.28 let the screw fall 47.51 mm off the hole axis. The M2 installation in B held at both settings. [Compare the M3 screw releases in 3D](https://yuxiaoj.github.io/Robotic_quantm_nanofab/assets/furnished.html?trial=screw.large-0&mode=physics&source=taper#lab)

The gallery has 199 room views, 87 item views, six 360° tours and 13 robot highlight videos. In **Move objects**, open **Contact measurements** to inspect mass, sliding friction, cable tension and forces. Pause a highlight or contact video and select **Inspect frame in 3D** to orbit the recorded pose. Select **Robot cameras** for the images EOS-alpha received. [Sharpa fingertips pushing a USB cable](https://yuxiaoj.github.io/Robotic_quantm_nanofab/assets/furnished.html?trial=fab.bake_etch-0&mode=physics&source=lead&inspect=1&cue=278#lab) · [Loose chip in a nitrogen jet](https://yuxiaoj.github.io/Robotic_quantm_nanofab/assets/furnished.html?trial=fab.develop-0&mode=physics&source=jet&inspect=1&cue=58#lab)

Close-ups follow the simulated cable joints and liquid trajectories. The water and developer surfaces use the recorded volumes. Stream width and ripple highlights are estimates. The spin-coater replay resolves plunger travel, resist dose and spindle rotation every 10 ms around dispensing and spinning. [Developer pour](https://yuxiaoj.github.io/Robotic_quantm_nanofab/assets/furnished.html?trial=fab.develop-0&mode=trial&attempt=4&source=motion&cue=film-125#lab) · [Photoresist dispensing](https://yuxiaoj.github.io/Robotic_quantm_nanofab/assets/furnished.html?trial=fab.coat_bake-0&mode=trial&attempt=4&source=motion&cue=drop#lab)

On its fourth development attempt at MSINK1, EOS-alpha prepared about 112 mL of developer and 132 mL of DI water in two 250 mL beakers. The open basket tipped and the chip fell into the tray before immersion. Two slow-motion replays show how the chip lost support during development and after MLA exposure. Each frame shows the basket tilt and the peak normal force each object exerted on the chip over the preceding 10 ms. [DI nozzle and beaker](https://yuxiaoj.github.io/Robotic_quantm_nanofab/assets/furnished.html?trial=fab.develop-0&mode=trial&attempt=4&source=motion&cue=film-163#lab) · [Fall between the beakers](https://yuxiaoj.github.io/Robotic_quantm_nanofab/assets/furnished.html?trial=fab.develop-0&mode=trial&attempt=4&source=basket#lab) · [Fall after MLA exposure](https://yuxiaoj.github.io/Robotic_quantm_nanofab/assets/furnished.html?trial=fab.write_develop-0&mode=trial&attempt=3&source=basket#lab)

Re-executing the recorded controls in MuJoCo 3.5.0 reproduced the position and velocity digests and every grade field at all 3,125 observations across 59 attempts. The release includes the commands, original camera recordings and verification code. [Reproduce the trials](https://github.com/yuxiaoj/Robotic_quantm_nanofab/releases/download/furnished-lab-v1/replay-checks.zip)

## Earlier mobile robot lab

A wheeled YAM-7 Duo with Sharpa hands works across two cleanrooms, a sample-handling bench and an optical table. Nine goals cover chip processing, wafer transfer and wet work, tool selection and threaded installation. Each EOS-alpha trial has four hours including retries, with unlimited robot requests.

EOS-alpha passed **1/13 on the first attempt and 5/13 within four hours**. It completed the wafer bake and etch, both wafer-and-chip pickups and both optical-post installations. In all six mounting trials its first screw and driver lifts matched the target. All four sample-holder installations were incomplete. The site includes the 13 scored trials, 11 earlier recordings and item-only demonstrations.

[Explore the rooms and tools](https://yuxiaoj.github.io/Robotic_quantm_nanofab/assets/mobile.html) · [EOS-alpha scores and replays](https://yuxiaoj.github.io/Robotic_quantm_nanofab/assets/mobile.html#scores) · [Python source, MuJoCo models, Blender scenes and trial data](https://github.com/yuxiaoj/Robotic_quantm_nanofab/releases/tag/mobile-lab-v1)

## Revised room models

All 13 rooms have updated lighting, uneven gloss, scratches and wipe marks. Select **Compare** to see the earlier room from the same camera. Choose an item in **Object measurements** to locate it on the bench. Each room has a packed Blender scene and a MuJoCo model. The Python runner includes the task logic, adjustable layouts and YAM-7 Duo / Sharpa controls. [Download the models and runner](https://github.com/yuxiaoj/Robotic_quantm_nanofab/releases/tag/lab-benches-2)

The rooms add 125 loose objects and eight sliding joints. All 125 moved under an applied force, and all 5,840 tests of individual collision shapes against Sharpa fingertip pads registered contact. **Other movable equipment** lists 370 existing loose items and 52 cable-connected items. Counts refer to instances across rooms. Dimensions, masses, friction and off-camera layouts are estimates. Simple shapes approximate contact surfaces.

At instrument 007, scripted fingertip grasps lifted a pen, a sample box and a hex driver at least 80 mm for 1.2 s and replaced each within 1 mm. Shifting each starting position 5 mm in four directions gave **12/12 successful holds and 10/12 returns within 5 mm** with the same robot commands. The largest errors were 5.27 mm for the pen and 5.13 mm for the driver. The reduced browser model uses the right arm and fixed beakers. Move an object before a trial or remove fingertip friction after the hold. [Full-room recordings](https://yuxiaoj.github.io/Robotic_quantm_nanofab/assets/benches.html#grasps) · [Live grasp test](https://yuxiaoj.github.io/Robotic_quantm_nanofab/assets/benches/live/)

At the default free-play stands, 81 new objects start beyond both arms. With 19 optional stand positions, every new item has at least one position within an arm's theoretical reach. Of the 422 existing items, 171 lie beyond both arms at every tested position. Obstacles and joint limits can prevent a grasp. At two of the optional stands the robot picked up an inspection loupe and a quartz sample jar and moved each 30 mm. [Plasma cart](https://yuxiaoj.github.io/Robotic_quantm_nanofab/assets/benches.html#grasps/inspection_loupe) · [X3 loading bench](https://yuxiaoj.github.io/Robotic_quantm_nanofab/assets/benches.html#grasps/quartz_stock)

After each hold, lowering the sliding friction coefficient from 1.0 to 0.3 kept all five items in the hand for another 1.2 s. At 0.1 the loupe fell onto the cart in 0.238 s. Removing tangential grip entirely dropped all five items. The jar’s overhanging cap briefly caught on the fingers. [Friction measurements](https://yuxiaoj.github.io/Robotic_quantm_nanofab/assets/benches/friction.json)

The revised models passed **44/44 reference checks** at seed 0. These used 40 instrument fixtures, three scripted item workflows and one replay of the Sink 1 pour.

Replaying the joint commands from each successful trial in the first furnished rooms passed **33/34** at seed 0. The commands ran once without observing the revised scene or adapting. The vacuum wand missed the wafer. At 44.04 s its button was pressed in both models, but the cup was 9.41 mm from its earlier position and exerted 0 N on the wafer, down from 2.39 N. The EOS-alpha and Fable scores below come from the first furnished models. [Wafer transfer measurements](https://yuxiaoj.github.io/Robotic_quantm_nanofab/assets/benches.html#wafer)

## How the collections fit together

A task ID identifies a goal. The same ID can have a standalone model, a furnished model, a scripted demonstration and several robot trials. The task guide counts that ID once and shows the available versions.

The live gallery contains **42 goals at 16 stations**, including the four FPGA tasks. Twelve stations have furnished versions. They include instruments 007–012, both plasma systems numbered 011, and the five Nanolab stations 016–020. A new Newport table with an OptiCool cryostat completes the **13 rooms**.

| Origin of the furnished-room goals | Count | Examples |
| --- | ---: | --- |
| Shared with the live gallery | 33 | Mirror steering, wafer transfer, dispensing, plasma chamber opening, coater lid and chuck, Nanolab controls |
| Added in the cleanroom rebuild | 5 | Load, unload and reseat an MLA chip. Fill a beaker using the DI nozzle at either sink. |
| Process trials added before the room rebuild | 4 | Sink 1 partial pour, MSINK18 etch and development, spin coating |
| New Newport table | 2 | Center the beam at the camera and sample. Balance the detector powers. |
| **Total in furnished rooms** | **44** | |

Five original tasks on 013–015 (dilution insert, lock-in amplifier and SMA panel) and two tweezer pickups on 021 have standalone models. Together with the rooms these make **51 distinct YAM-7 Duo goals**. A separate tool-selection study at 022 covers five task families with an assisted SCARA arm.

The 007 full pour empties the source. The 018 partial pour leaves 100 ± 5 mL in the source. The nozzle-fill goals use a blue level mark. At MSINK18 the chip workflows use a pull-off stock cap, a loose immersion basket, a retaining dipper for nitrogen drying and waste collection. The 012 coating workflow uses a vacuum switch and a 25 µL dose. The task guide links the goals to the item demonstrations and robot recordings.

## Robot scores

Seed 0 furnished trials gave EOS-alpha **31/44** and Fable 5.2 **3 passes in 3 scored goals**. Four more Fable trials hit the API credit limit and 37 goals were untested. The complete etch, development and spin coating references passed. EOS-alpha timed out on all three workflows and Fable's trials were interrupted.

| EOS-alpha on IDs scored in both settings | Earlier | Room, first attempt | Room, including retries |
| --- | ---: | ---: | ---: |
| Instruments 007–012 | 7/14 | 4/14 | 10/14 |
| Nanolab 016–020 | 10/23 | 13/23 | 18/23 |
| Four process goals | 1/4 | 1/4 | 1/4 |
| **Total** | **18/41** | **18/41** | **29/41** |

The two Newport goals and the MLA emergency stop have room scores only. The earlier 007–012 and Nanolab trials allowed one attempt. Round 10 also provided Relay controls and a longer time limit. The four process trials and all room trials allowed resets within 60 minutes. The comparison cannot isolate the effect of the furnishings. Select the alternative Round 7 baseline in **Robot results** to see scores with basic controls. Fixtures, demonstrations, command replays and API interruptions are excluded from the agent scores.

## Earlier model files

Open **Scene files** in a room for packed Blender 4.2 scenes, MuJoCo 3.3.7 models and the Python runner with task logic and scoring. Load the `room/snapshot` keyframe in a room model. Standalone downloads for 013–015, 021 and 022 appear in the task guide. The rooms include 189 stills, 142 videos, agent prompts and measured results. [Download the Python runner](https://github.com/yuxiaoj/Robotic_quantm_nanofab/releases/download/lab-scenes-1/new-scenes-python.zip) · [All downloads](https://github.com/yuxiaoj/Robotic_quantm_nanofab/releases/tag/lab-scenes-1)

## Original live gallery

Choose from 15 stations and 38 manipulation tasks. Select **Run baseline** or
use the manual controls. MuJoCo 4.0.1 runs locally in your browser through WebAssembly.
Browse 150 Blender renders and select **Inspect pose in 3D** to explore a pictured state.

Select **Dual arms** to operate the YAM-7 Duo and Sharpa Wave hands.
The MLA, XETCH, both wet benches and the four-plate station stop a trial
if either wrist camera or its bracket comes within 8 mm of a collision
surface. Select **Reset** to retry. At Sink 1, changing from the bath
cover to a rinse task places the stand in front of the basin.

In **Dual arms**, select **Shoulder · Auto** to center the active task.
On the XETCH this follows the hood handle, then the lid handle and the
exposed sample. Choose a specific part under **Aim shoulder camera**
to follow it as it moves. The D415 case swivels with its lens. The view
includes real obstructions such as hands and closed lids. The swivel
tracks kinematically with a fixed 42.5° vertical field of view.

Both arms use the manufacturer's joint spacing. I2RT lists an 802.7 mm
workspace range. The modeled YAM-7 and Sharpa tool point is 803 mm
from joint 1 with the arm straight. Reach varies with the hand pose.
The shared stand, adapters and 1200 × 800 × 900 mm support table
are design estimates. [I2RT specifications](https://i2rt.com/products/yam-7) ·
[Arm geometry](https://github.com/i2rt-robotics/i2rt/tree/efd1e43186abfc5a9659d8d50823dbc900198447/i2rt/robot_models/arm) ·
[Hand geometry](https://github.com/sharpa-robotics/sharpa-urdf-usd-xml/tree/6eea427eb24189519f32b9f21674cd534d3f973c/wave_01)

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

**Dual arms** opens the selected task at its starting pose. All 15 stations
support manual arm and finger control with live physics. Python grades robot trials.
