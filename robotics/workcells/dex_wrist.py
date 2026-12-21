"""Under-wrist RealSense D415 poses in the hand frame (metres)."""


def sensor(arm, hand, side, asset=None, bridge=False):
    """One rigid bracket per hand, independent of the arm and task.

    +X faces out of the palm, +Z runs toward the extended fingers. The
    lens is offset on the D415, so it points back toward the fingers
    while the housing is approximately centered on the wrist.
    """
    offset, x, z, pitch = {'sharpa': (.019867, .082, .022, -.210),
                           'wuji':   (.024,    .065, .019, -.170)}[hand]
    # Socket seats against the middle of the 30 mm radius wrist sleeve.
    return dict(pos=[x,.027,z], forward=[pitch,-.135,1.], up=[-1.,0.,pitch],
                normal=[1.,0.,0.], sleeve_radius=.030,
                points=[[.033,0.,.0075-offset]])
