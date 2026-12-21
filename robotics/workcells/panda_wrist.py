"""Placement of the under-wrist imager on a Panda parallel gripper."""
def sensor(asset,bridge=False,side=None):
    """Lens and bracket in hand coordinates. The jaws move along local Y.

    A flat mounting strip on either side of the gripper is 15.26 mm
    from the centre plane. The socket sits on this strip, behind the
    finger rails. Flip the bracket on crossbars to keep the housing
    below the tilted wrist, and to clear the transfer nosepiece and
    the Zeiss filter cassette during their close approaches.
    """
    sign=1 if bridge or asset in ('transfer','zeiss') else -1
    # Compensate for the RGB aperture at the end of the long housing.
    return dict(pos=[sign*.044,-sign*.015,.044],forward=[-sign*.45,sign*.17,1.],
                up=[sign,0.,.45],
                points=[[sign*.01826,0.,.018]],normal=[sign,0.,0.])
