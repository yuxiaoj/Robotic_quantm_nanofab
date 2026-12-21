"""RealSense D415 with the USB cover removed, in the RGB lens frame (m, kg).

+X is image right, +Y up and -Z forward. Nominal imager spacing, case,
mounts and mass: D400 datasheet 337029-006, fig. 10-7 and table 3-43.
https://www.realsenseai.com/wp-content/uploads/2019/07/Intel-RealSense-D400-Series-Datasheet-Jun-2019.pdf#page=105
https://github.com/realsenseai/realsense-ros/blob/ros2-master/realsense2_description/urdf/_d415.urdf.xacro
The rolled shell, finishes and small fittings approximate the ROS CAD and
https://www.realsenseai.com/products/stereo-depth-camera-d415/

The pinholes lie just in front of the glass, not at the nodal points inside
the housing. This avoids self-occlusion; it is not factory calibration.
"""
import numpy as np

SIZE = (.099, .023, .02005)  # width, height, depth
MASS = .072
FRONT, BACK = .0001, .02015
CENTER = (.035, 0., .010125)
IR_LEFT, IR_RIGHT = (.015, 0., 0.), (.070, 0., 0.)
PROJECTOR = (.043, 0., 0.)
FOV = 42.5  # nominal vertical RGB field, 16:9
REAR_HOLES = (.0125, .0575)  # x coordinates of the two M3 sockets
USB = (.0708, 0., .01597)  # +X-facing stepped end
VENTS = tuple((side, .035 + (k-10.5)*.003)
              for side in (-1, 1) for k in range(22)
              if side == 1 or (1 <= k <= 20 and abs(k-10.5) > 1.5))

# Linear RGB, metallic, roughness. Shared by the native and Blender exports.
PALETTE = {
    'd415_silver': ((.62,.64,.655), .70, .32),
    'd415_window': ((.012,.014,.019), .20, .16),
    'd415_alloy':  ((.205,.215,.23), .79, .25),
    'd415_black':  ((.008,.011,.014), .07, .45),
    'd415_iris':   ((.038,.042,.054), .44, .26),
    'd415_glass':  ((.021,.048,.074), .58, .09),
}

IDENTITY = np.eye(3)


def _part(name, kind, pos, size, finish='silver', rotation=IDENTITY):
    return dict(name='d415_'+name, type=kind, pos=pos, size=size,
                finish='d415_'+finish, rotation=rotation)


def collisions():
    """Conservative rolled-case envelope, with clearance for the USB step."""
    z, h = CENTER[2], SIZE[2]/2
    yield _part('body', 'box', (.0339,0,z), (.0369,.0115,h))
    yield _part('end0', 'cylinder', (-.003,0,z), (.0115,h))
    yield _part('step', 'box', (.0719,0,.0064), (.0011,.0115,.0063))
    yield _part('end1', 'cylinder', (.073,0,.0064), (.0115,.0063))


def _pill(name, x, a, r, z, h, finish):
    yield _part(name, 'box', (x,0,z), (a,r,h), finish)
    for i, cx in enumerate((x-a,x+a)):
        yield _part(name+str(i), 'cylinder', (cx,0,z), (r,h), finish)


def optics():
    """Three nested imager stacks and the paired IR projector windows."""
    for name,x in [('rgb',0.),('left',IR_LEFT[0]),('right',IR_RIGHT[0])]:
        for label,r,z,finish in [('trim',.00315,.00069,'alloy'),
                                 ('iris',.00288,.00059,'iris'),
                                 ('stop',.00212,.00047,'window')]:
            yield _part(name+label,'cylinder',(x,0,z),(r,.00009),finish)
        yield _part(name+'lens','ellipsoid',(x,0,.00038),(.0011,.0011,.00026),'glass')
    x = PROJECTOR[0]
    yield from _pill('emitter',x,.0025,.00235,.00066,.0001,'iris')
    for i, px in enumerate((x-.0019,x+.0019)):
        yield _part('frame'+str(i),'box',(px,0,.00054),(.00165,.00165,.00010),'alloy')
        yield _part('aperture'+str(i),'box',(px,0,.00037),(.00125,.00125,.00012),'window')


def details():
    """Native primitive visuals. The browser shell has real recessed vents."""
    yield from _pill('lip',.035,.038,.0095,.0025,.0016,'silver')
    yield from _pill('case',.035,.038,.0112,.0084,.0043,'silver')
    yield _part('rear','box',(.0339,0,.01636),(.0369,.0113,.00368))
    yield _part('cap','cylinder',(-.003,0,.01636),(.0113,.00368))
    yield from _pill('face',.035,.038,.0081,.00084,.00010,'window')
    yield from optics()
    for i,(side,x) in enumerate(VENTS):
        yield _part('vent'+str(i),'box',(x,side*.01122,.0092),(.00079,.00004,.00335),'black')
    for i,x in enumerate(REAR_HOLES):
        yield _part('m3_'+str(i),'cylinder',(x,0,.020065),(.00135,.000045),'black')
    yield _part('tripod','cylinder',(.035,-.01133,.00997),(.00318,.00009),'alloy',
                np.array([[1.,0.,0.],[0.,0.,-1.],[0.,1.,0.]]))
    yield _part('usb','box',USB,(.00004,.00435,.00148),'black')
    yield _part('usb_tongue','box',(.07086,0.,USB[2]),(.000025,.00322,.00031),'alloy')
