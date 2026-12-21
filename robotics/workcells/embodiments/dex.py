"""Mixed-hand Nikon reference policies using the dual-arm illumination grader."""
import json
from . import HERE


# Panda joint IK with the straight index fingertip 65, 18 and 3 mm
# from the yellow button, then 2.85 mm into the button's 3 mm stroke.
APPROACH = {
    # Pitch this wrist up 0.27 rad to press with the elastomer, clear of
    # the slightly protruding rigid casing above the pad.
    'sharpa': [
        [-1.13691704, .53913130, -.48142687, -2.29878579, 1.77533585, 1.10007300, 1.16807828],
        [-1.08065075, .52709153, -.42746803, -2.29821166, 1.86236805, 1.16690118, 1.17665647],
        [-1.06335117, .52558607, -.41008184, -2.29428428, 1.89039417, 1.18800124, 1.17948137],
        [-1.05669161, .52530289, -.40330389, -2.29226297, 1.90131465, 1.19621343, 1.18059445]],
    'wuji': [
        [-1.03554880, .31092838, -.56440771, -2.39449982, 1.64111577, 1.42190693, 1.25043245],
        [-.97510342, .30545100, -.50992735, -2.39037470, 1.73323473, 1.49038607, 1.26082364],
        [-.95650471, .30655203, -.49245114, -2.38518365, 1.76286103, 1.51142039, 1.26409045],
        [-.94934794, .30734047, -.48564995, -2.38265699, 1.77439481, 1.51953617, 1.26536866]]
}


def digits(hand, point):
    """Finger position targets (radians) in the manufacturer's joint order."""
    # Stagger the index and middle knuckles to clear the proximal phalanges.
    index = [0.]*4 if point else [.08, 0., .50, .20]
    folded = [.65, 0., .83, .4] if point else [.57, 0., .50, .20]
    if hand == 'wuji':
        return [.17, 0., 0., 0.] + index + folded*3
    # Sharpa has an extra thumb joint and a pinky carpometacarpal joint.
    return [0.]*5 + index + folded*2 + [0.] + folded


def illuminate(hand):
    """Left Wuji or Sharpa presses the shutter; right Panda pulls the selector."""
    if hand not in APPROACH:
        raise ValueError('Choose wuji or sharpa')
    task = json.loads((HERE.parent/'dual_specs/dual.nikon.illuminate.json').read_text())
    task['id'] = 'dex.nikon.' + hand
    task['title'] = 'Nikon · Illuminate with ' + hand.title()
    task['description'] = task['description'].replace('left gripper', 'left '+hand.title()+' index finger').replace('both grippers','both arms')
    task['robots'] = {'left': ['panda', hand], 'right': ['panda', 'panda']}
    left = task['companion']
    arm = APPROACH[hand]
    left['home'] = arm[0] + digits(hand, False)
    left['frames'][0][1] = 'Extend the index finger below the eyepieces'
    for pose, frame in zip((1,2,3,3,1,0), left['frames'], strict=True):
        frame[2] = arm[pose] + digits(hand, pose != 0)
    return task
