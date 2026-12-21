"""Where each 007-012 instrument stands in the robot lab, and what a robot may hold.

Lab coordinates are those of robotics/workcells: z up, the desk top at
z = -0.001 m and the lab floor at z = -0.901 m. The compact desk is
1.20 x 0.80 m; its front edge is at y = FRONT and it is centred on x = 0.

An instrument keeps its own x and y, so all positions in its asset.json and
graders stay valid. Only `dz` moves it vertically (used for the floor-standing
door cabinet, whose tasks are graded on joint angles alone).
"""
import math

# asset key -> placement
#   front   y of the desk's front edge (m). The shoulders stand 270 mm in front of it.
#   dz      vertical shift of the whole instrument (m)
#   desk    False: floor-standing machine, no desk
#   mount   optional changes to the default YAM-7 Duo mount (x of the chest centre, y, height above floor)
#   home    optional additions to the default home joint angles, by side
#   home_q  rest pose of the seven arm joints by side, from workspace.find_home: at least 100 mm from everything
#           (60 mm at the wet bench), the hand in the overhead camera's picture (except the right hand at the cabinet,
#           where every visible pose is in the door's swing), joints as far from their limits as possible, and
#           'steady': a first 50 mm or 12 degree hand move by the evaluation tool is accepted, keeps 15 mm from
#           everything and moves no joint more than 0.6 rad;
#           home_q_profile gives a different one for a stand profile whose hand needs it
#   remove  geoms of the instrument that the desk or lab floor replaces
#   clear   site that the 'hand has let go and withdrawn' test of each task refers to
#   mast    this instrument's own mast camera: dict(raise_m, tilt_deg) instead of MAST_RAISE_M / MAST_TILT_DEG below
LAB = {
    # Wet bench unit (deck 180 mm above the desk, side walls at x = +-0.5): chest 20 mm right of centre (130 mm left
    # boxed the left arm in against the side wall: no rest pose in the camera's view), 60 mm closer, 200 mm higher (at 100 mm every rest pose in view was at a joint limit or too near the deck).
    'beaker': dict(home_q={"left": [0.9153, 0.8753, -0.6769, 1.7149, 1.2933, 0.232, -1.4007], "right": [0.4885, 0.4314, -0.2942, 1.407, 0.4072, -0.5871, -0.5825]}, front=-.370, mount=dict(x=.02, y=.06, height=.20), clear={'beaker.place': 'beaker_grip', 'beaker.pour': 'beaker_grip'}),
    'mirror': dict(home_q={"left": [0.8617, 0.6612, -0.2646, 1.5495, 0.9889, -0.5309, -1.1215], "right": [0.6276, 0.6092, -0.2295, 1.5, 0.7493, -0.6291, -0.8534]}, front=-.270),
    'wafer': dict(home_q={"left": [1.2511, 0.8322, -0.6512, 1.7485, 1.0474, 0.127, -1.2318], "right": [0.8403, 0.6959, -0.3332, 1.6783, 1.2493, -0.6712, -1.1576]}, front=-.260, mount=dict(x=.05), clear={'wafer.cassette_load': 'cassette_a_grip'}),
    'squeeze': dict(home_q={"left": [1.0443, 0.7298, -0.516, 1.7394, 0.8646, -0.2806, -0.8397], "right": [0.8654, 0.6718, -0.2797, 1.5496, 0.9941, -0.5243, -1.1099]}, front=-.215, mount=dict(x=.05)),
    # The asset's own 40 mm bench slab is replaced by the desk. The lid swings up and back past vertical, so the
    # shoulders are 200 mm higher and 180 mm closer.
    'lid': dict(home_q={"left": [0.4155, 0.7159, -0.0587, 1.3627, 0.7651, -0.1673, -0.9496], "right": [0.4155, 0.7159, -0.0587, 1.3627, 0.7651, -0.1673, -0.9496]}, front=-.010, mount=dict(y=.18, height=.20), dz=-.041, remove=('base__Bench', 'visual_base__benchwood')),
    'spin': dict(home_q={"left": [0.6279, 0.6104, -0.2311, 1.5, 0.75, -0.6284, -0.8522], "right": [0.8654, 0.6718, -0.2797, 1.5496, 0.9941, -0.5243, -1.1099]}, front=-.300, clear={'spin.chuck_mount': 'chuck_grip', 'spin.lid_open': 'lid_grip'}),
    # Floor-standing cabinet: no desk, its own floor slab is replaced by the lab floor. The door is hinged on the
    # right (x = +0.27) and sweeps a 0.54 m arc in front of the cabinet. The stand is left of centre and 80 mm farther
    # back, where one arm can follow the latch lever over the whole swing; the rest pose keeps both arms out of the arc.
    'door': dict(home_q={"left": [0.5799, 0.7349, -0.583, 0.9659, 0.8298, -0.4751, -0.4773], "right": [2.2629, 0.9627, -1.4273, 0.9472, 1.3857, -0.2147, -1.2595]}, front=-.300, dz=-.901, desk=False, footprint=((-.32, 0., 0.), (.32, .87, 0.)), mount=dict(x=-.30, y=-.08),
                 remove=('base__Floor', 'visual_base__floor')),
    # SR830 with its BNC cable: the asset's 30 mm bench slab is replaced by the desk (the mat lies on the desk).
    'lockin': dict(home_q={"left": [0.6982, 0.8521, -0.4361, 1.379, 0.8716, -0.6517, -0.6127], "right": [0.9187, 0.8809, -0.4248, 1.4292, 1.1129, -0.6154, -0.9255]}, front=-.400, dz=-.031, remove=('base__Bench_top', 'visual_base__benchtop')),
    # SMA patch panel in its desktop rack: the asset's 30 mm bench slab is replaced by the desk.
    'sma': dict(home_q={"left": [0.8039, 0.9501, -0.515, 1.3685, 1.1852, -0.2919, -1.0077], "right": [0.8039, 0.9501, -0.515, 1.3685, 1.1852, -0.2919, -1.0077]}, front=-.360, dz=-.031, remove=('base__Bench_top', 'visual_base__benchtop')),
    # Dilution refrigerator (revision 5, 2026-12-03): floor-standing, the asset's floor is replaced by the lab floor.
    # The cryostat hangs 485 mm higher than in revision 3 (mixing-chamber flange 1.44 m above the floor; revision 4: 1.30 m) and
    # the stand is 0.15 m closer than in revision 3 and centred on it, so the work is in front of the chest: the two open SMA
    # ports 220 mm above shoulder height, the screw 85 mm above it, both 0.5 m in front of the shoulders. Shoulders 1.10 m above
    # the floor (0.20 m lower than usual). The tool shelf (190 x 150 mm, top 1.01 m) stands in the middle, in front of and below
    # the holder, 90 mm under shoulder height: neither arm reaches across it (in revision 4 it stood at the right of the holder
    # and the right forearm met it).
    # Mast camera: at the height of robotics/workcells (0.41 m above the shoulders, no extra raise) and looking 40 degrees below
    # horizontal, under the mixing-chamber flange: ports and hanging plug 0.46 m, screw hole 0.56 m, tools 0.54-0.62 m from the
    # lens. That is as near as it can usefully be: the D415 measures no depth below 0.45 m. (Revision 4: 0.54 and 0.64 m;
    # revision 3: 0.86 and 0.98 m with the holder at the top edge of the picture, half hidden.)
    'fridge': dict(home_q={"left": [0.7837, 0.6646, -0.6406, 1.1751, 0.9691, -0.5804, -0.8238], "right": [0.7837, 0.6646, -0.6406, 1.1751, 0.9691, -0.5804, -0.8238]}, front=-.280, dz=-.901, desk=False, footprint=((-.16, -.16, 0.), (.16, .16, 0.)), mount=dict(x=0., y=.03, height=-.20),
                   mast=dict(raise_m=0., tilt_deg=-17.5),
                   clear={'fridge.sma_connect': 'sma_grip'}, remove=('base__Floor', 'visual_base__floorgrey')),
}

# Cleanroom stations. The wet-bench skirt overhangs the 815 mm deep plinth.
# Use the plinth footprint at floor level and keep the full skirt in collision.
TOOLS = ('steel', 'soft')
CLEANROOM = ('mla', 'etcher_2', 'sink_1', 'sink_2', 'multi_hotplate', *TOOLS)
CLEANROOM_SECONDS = 300
WRIST_GAP = 0.  # Camera housings are load-bearing links with no proximity stop.
_bay = [-.5267, 1.6283, -1.2758, 1.2905, .7533, -.3536, 1.0095]
_deck = [-.0564, 1.828, -.7388, 1.366, .9198, -.6337, .7855]
for key, width, front, depth in (
        ('mla', .65, -.65, .65), ('etcher_2', .33, -.275, .275),
        ('sink_1', 1.2192, -.478, .4075), ('sink_2', 1.2192, -.478, .4075)):
    LAB[key] = dict(front=front, dz=-.901, desk=False, remove=('base__Floor',),
                    footprint=((-width,-depth,0.),(width,depth,0.)))
LAB['mla'].update(mount=dict(y=.075, height=-.02), home_q=dict(left=_bay, right=_bay))
LAB['etcher_2'].update(
    mount=dict(x=-.025, y=.015, height=-.01),
    home_q=dict(left=[-1.2415,1.1832,-.3512,1.5351,.7794,.2051,1.1358],
                right=[2.4163,1.6235,-1.2573,1.7295,1.4857,-.0865,-1.2721]))
LAB['sink_1'].update(mount=dict(x=.34, y=.07, height=-.10), home_q=dict(left=_bay, right=_bay))
LAB['sink_2'].update(mount=dict(x=-.055, y=.115, height=-.01), home_q=dict(left=_deck, right=_bay))
LAB['multi_hotplate'] = dict(front=-.40, dz=-.001, remove=('base__Floor',),
                            mount=dict(y=.07, height=.065), home_q=dict(left=_deck, right=_deck))
_tweezer_pose = [-1.23420,3.09664,.13576,1.75830,1.51615,.24388,-.14607]
_sharpa_open = [0]*5+[.4,-.12,0,0,.218,.12,.4,0,1,0,1.45,.95,0,1,0,1.45,.95]
for key in TOOLS:
    ready = dict(left=_deck, right=_tweezer_pose+_sharpa_open)
    LAB[key] = dict(front=-.40, mount=dict(y=.07,height=.065), home_q=dict(left=_deck,right=_deck),
                    home_q_profile={'yam7-sharpa':ready})
for key in CLEANROOM:
    LAB[key]['mast'] = dict(raise_m=0., tilt_deg=0.)  # match the shared duo-head mesh and overhead feed

# Per-task changes for the robot workcell only (the bench-fixture benchmark keeps its own start):
#   mount / home_q   stand position and rest pose for this task instead of the instrument's
#   relocate         loose objects moved at reset, after the task's own seeded start:
#                    (bodies moved together, shift x, shift y, turn about vertical in degrees about the first body)
_WAFERS = ['wafer_1', 'wafer_2', 'wafer_3']
TASK_SETUP = {
    'sink_1.uncover': dict(mount=dict(x=-.645, y=.073, height=-.12)),
    # Both cassettes start 80 mm nearer the robot; chest 0.2 m left of centre, 160 mm closer, 200 mm higher (at 100 mm every rest pose in view was at a joint limit or too near the deck).
    'wafer.tweezer_transfer': dict(
        home_q={"left": [0.5433, 0.6782, -0.1495, 1.2388, 0.8169, -0.5121, -0.9615], "right": [0.8845, 0.5542, -0.3432, 1.6262, 0.9023, -0.3911, -1.1465]},
        relocate=((['cassette_a'] + _WAFERS, 0., -.08, 0.), (['cassette_b'], 0., -.08, 0.)),
        mount=dict(x=-.20, y=.16, height=.10)),
    # The loaded cassette starts where the empty one stands (next to the load station), turned half round;
    # the empty one takes its place. Chest 0.2 m right of centre, 80 mm closer.
    'wafer.cassette_load': dict(
        home_q={"left": [1.3066, 0.7262, -0.7002, 1.5559, 1.2082, -0.2181, -1.1219], "right": [0.519, 0.9525, -0.3553, 1.1688, 1.0253, -0.2179, -0.7336]},
        relocate=((['cassette_a'] + _WAFERS, .22, 0., 180.), (['cassette_b'], -.22, 0., 0.)),
        mount=dict(x=.20, y=.08)),
}

# The mast (overhead) camera is this much higher than in robotics/workcells, on a longer mast, and tilted this much
# further down (57.5 -> 63 degrees below horizontal) so the picture stays centred on the same part of the bench.
# From about 0.8 m to 1.0 m above the desk: the picture is 18 % wider at desk level (1.3 -> 1.55 m) and about 40 %
# wider at raised-hand height (0.4 m above the desk: 0.65 -> 0.93 m); it starts 6 cm nearer the robot; a pixel at the
# desk grows from 1.4 to 1.6 mm. Asked for by the user (2026-12-02): the hands left the picture too easily.
MAST_RAISE_M = .20
MAST_TILT_DEG = 5.5

# Derivative gains (N m s/rad) of the arm joint servos by arm type; a servo keeps its own gain if that is larger.
# Empty: the published gains of the real controller are used unchanged (kp 80/80/80/40/40/10/10, kd 5/5/5/3/3/1.5/1.5).
# They leave joints 1-4 of the frictionless simulated arm underdamped (ratio 0.3-0.5), which showed as shaking after
# every move while the commanded angle stopped dead; the fix is in how the move is commanded (ARM_MOTION below), as in
# the upstream workcells, not in the gains. tune_servos.py gives the critically damped gains
# ({'yam7': [20.4, 20.4, 10.2, 7.2, 3.0, 1.5, 1.5]}) if a stiffer arm is ever wanted: they also stop the ringing but
# make the joints lag unequally, so the hand leaves the straight line by up to 30 mm on a 100 mm move.
ARM_KV = {}

# How the commanded arm joint angles approach a new target (cell.SmoothSide): all seven together, with smooth
# acceleration and braking. omega = rate of the critically damped filter (1/s), accel = largest commanded joint
# acceleration (rad/s^2); the speed limit stays 1 rad/s. None = the independent fixed-rate ramp of workcells.
# Measured on 100 mm hand moves at the spin coater (evaluations/lab/check_servo.py), published gains:
#   old ramp          hand passes its target by 4-50 mm, 6-7 turn-backs, up to 108 mm off the straight line
#   omega 6, accel 6  0-8 mm, up to 6 small turn-backs, 6 mm off line, within 1 mm after 1.1-1.5 s
#   omega 4, accel 4  0 mm, at most 3 turn-backs below 0.05 mm, 6 mm off line, within 1 mm after 1.4-1.7 s   <- used
#   omega 3, accel 3  0 mm, none, 6 mm off line, within 1 mm after 2.0-2.2 s
ARM_MOTION = dict(omega=4., accel=4.)

# Where the wrist camera (RealSense D415) sits on a dexterous hand, in the hand frame: x out of the palm, z toward the
# fingers (metres), pitch = how far the view tilts out of the palm (the 'forward' x component; negative looks back toward
# the palm). robotics/workcells puts it on a strut 82 mm out of the palm side of the wrist (Sharpa: x .082, z .022,
# pitch -.21); there the case reaches 93 mm out of the palm and was what touched first in palm-down grasps (evaluation
# round 6). An entry here replaces that pose for LabCell (scene.fit_wrist_camera); None or no entry keeps workcells' pose.
# The environment variable LAB_WRIST='x,z,pitch' overrides it for tests; LabCell(wrist_camera=False) gives workcells' pose
# (needed to replay episodes recorded with it: every run up to round 6).
# Sharpa, chosen 2026-12-03 (user: the camera should lie against the hand or arm, not stand out where it hits things):
# flat on the wrist sleeve just behind the palm. The case then reaches 62 mm out of the palm side instead of 99 mm.
# Tested over 1500 random finger postures and 600 random wrist postures (jx/tools/wip/r7/wristcam_explore.py):
#   pose (x, z, pitch)        case reaches   fingers touch it   case touches the forearm
#   .082, .022, -.21 (before)     99 mm        40 postures            never
#   .046, .022, -.03              58 mm      1205 (thumb base)        never
#   .050, -.012, .03              62 mm         0                     19 (wrist fully bent)
#   .050, -.004, .03              62 mm         0                     never                  <- used
# The picture still shows the four fingertips and what lies under the palm; the thumb's base covers more of its corner.
WRIST_CAMERA = {'sharpa': dict(x=.050, z=-.004, pitch=.03)}

# The three YAM-7 Duo floor stands of robotics/workcells (shared chest on one column).
PROFILES = ('yam7-sharpa', 'yam7-wuji', 'yam7')
DEFAULT_PROFILE = 'yam7-sharpa'

FORCE_LIMIT_N = 35.      # largest load on any one robot link (same number as the Cypher floor-stand tasks) ...
# ... judged on the link's mean load over this window, not on a single 1 ms physics step (user decision, 2026-12-02).
# A single-step limit is in effect a speed limit: a hand touching something rigid at 16 mm/s already reads 39 N for
# a millisecond. 16 of 18 replayed stops of the last single-step round were spikes of 1-8 ms with a 50 ms mean of
# 4-26 N. LabCell(force_window_s=0) gives the old single-step rule (needed to replay episodes recorded under it).
FORCE_WINDOW_S = .050
TIME_FACTOR = 20         # robot time limit = 20 x the bench-fixture limit (same factor as robotics/workcells)
RELEASE_GRACE_S = .030   # contact must be absent this long before an object counts as let go
# 'Hand withdrawn' (graders: fixture_clear): no surface of either hand (palm, fingers, wrist camera) is nearer than this
# to any surface of the object. Until 2026-12-03 the test was 'nearest hand point (tool point, palm origin, pad centre)
# farther than the task's own 30-50 mm from the object's grip point'; a grip point on the axis of a 70 mm beaker made
# that true while the fingers still lay on the glass (found in evaluation round 6). LabCell(clear_m=None) gives the
# earlier test, needed to replay episodes recorded under it.
CLEAR_M = .050


def placement(asset, task=None):
    p = dict(dz=0., desk=True, mount={}, home={}, home_q=None, home_q_profile={}, clear={}, remove=(), relocate=(), mast=None)
    p.update(LAB[asset])
    if task in TASK_SETUP:
        p.update(TASK_SETUP[task])
    return p
