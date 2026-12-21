"""Optional policy cameras. Set MUJOCO_GL=egl before importing MuJoCo on headless Linux.

    from robotics.workcells.runtime import Cell
    from robotics.workcells.sensors import RGBD

    cell = Cell('robot.nikon.tweezers', seed=7)  # visual=True for local detailed meshes
    with RGBD(cell) as camera:
        frame = camera.capture('wrist')  # also 'overview' and 'control'
        rgb, z = frame['rgb'], frame['depth_m']

For dual arms use camera.capture_all() for synchronized 'overhead',
'left_wrist' and 'right_wrist' RGB, depth and individual camera calibration.
Crossbar stands also have a 'head' camera on the raised center mast.
For a RoomEnv with a robot profile, pass env.cell. camera.room_views lists
fixed room cameras such as 'room/overview' and 'room/detail'. These return
ideal geometric depth. 'overview' uses the room's overview camera.
Use a 3:2 image size to match the full Blender room view. Robot sensors
use 16:9. Other sizes crop the view around the optical centre.

Each wrist view uses a MuJoCo camera attached to the hand. The overhead
view on the YAM-7 Duo looks across the worktop from above the shoulders.
Other cells have a ceiling-mounted camera. Robot sensors use aligned
geometric depth masked to the approximate D415 stereo coverage. Use
point_cloud(frame) to deproject valid samples. Microscope optics are separate.
"""
import math

import mujoco as mj
import numpy as np
from . import d415


def intrinsics(width, height, fov, aspect=None):
    """Square pixels with integer centres. Crop inside the nominal field."""
    slope = math.tan(math.radians(fov)/2)
    if aspect:
        slope *= min(1.,aspect*height/width)
    f = height / (2*slope)
    return np.array([[f,0,(width-1)/2],[0,f,(height-1)/2],[0,0,1]])


def d415_depth(depth, K):
    """Axial Z at the RGB pixels, in range and in both nominal IR frusta.

    Geometry approximation: no disparity noise, IR matching or second-eye
    occlusion test. Too-close surfaces obscure farther ones and return zero.
    """
    h,w = depth.shape
    x = (np.arange(w,dtype=np.float32)-K[0,2])/K[0,0]
    y = (np.arange(h,dtype=np.float32)-K[1,2])/K[1,1]
    sx,sy = np.tan(np.radians([32.5,20.]))
    valid = ((depth>=.45) & (depth<=10.) & (abs(y[:,None])<=sy)
             & (depth*(x+sx)>=d415.IR_RIGHT[0]) & (depth*(x-sx)<=d415.IR_LEFT[0]))
    return np.where(valid,depth,np.float32(0))


def point_cloud(frame, *, world=True):
    """Valid samples only, as (xyz_m, rgb) arrays of shape N×3.

    By default coordinates are MuJoCo world XYZ. Use world=False for
    optical XYZ (right, down, forward). Never fill in missing depth.
    """
    z, K = frame['depth_m'], frame['K']
    v,u = np.nonzero(z>0)
    points = np.column_stack(((u-K[0,2])/K[0,0], (v-K[1,2])/K[1,1], np.ones(len(u))))
    points *= z[v,u,None]
    if world:
        T = frame['T_world_camera']
        points = points @ T[:3,:3].T + T[:3,3]
    return points.astype(np.float32), frame['rgb'][v,u]


def light_workcell(cell, scene):
    """Light the Duo from fixed room directions instead of a camera headlight.

    One shadow-casting key gives contact cues. Side, rear and low reflected
    light keep recessed controls and the undersides of fingers visible.
    Only the render scene changes; no exposure adaptation or image edits.
    """
    if getattr(cell, 'hardware', {}).get('left', {}).get('arm') != 'yam7':
        return
    # Direction toward source, diffuse level, specular level.
    lamps = (
        ((.42, -.18, 1.), .29, .22),
        ((-.68, -.61, .36), .32, .20),
        ((.12, .67, .75), .18, .15),
        ((.72, -.50, -.34), .17, .09),
    )
    scene.nlight = len(lamps)
    for i, (direction, diffuse, specular) in enumerate(lamps):
        light = scene.lights[i]
        light.type = mj.mjtLightType.mjLIGHT_DIRECTIONAL
        light.headlight = False
        light.castshadow = (i == 0)
        light.pos[:] = direction
        light.dir[:] = -np.asarray(direction) / np.linalg.norm(direction)
        light.ambient[:] = .50 if i == 1 else 0.
        light.diffuse[:] = diffuse
        light.specular[:] = specular


class RGBD:
    """Keep one renderer per cell. Capture after reset or step; close when done."""

    def __init__(self, cell, width=960, height=540):
        self.cell = cell
        self.width, self.height = width, height
        # Some instrument models specify a smaller offscreen buffer.
        buffer = cell.m.vis.global_
        buffer.offwidth = max(buffer.offwidth,width)
        buffer.offheight = max(buffer.offheight,height)
        # The optical rooms exceed MuJoCo's default 10,000 display shapes.
        self.renderer = mj.Renderer(cell.m, width=width, height=height,
                                    max_geom=max(10000, cell.m.ngeom))
        self.options = mj.MjvOption()
        self.options.sitegroup[:] = 0
        self.options.tendongroup[:] = 0
        # Loose room objects can have group-2 meshes even in a portable
        # scene. Only render-only meshes indicate a full visual model.
        m = cell.m
        detailed = np.any((m.geom_group==2) & (m.geom_type==mj.mjtGeom.mjGEOM_MESH)
                          & (m.geom_contype==0) & (m.geom_conaffinity==0))
        self.geometry = 'visual_meshes' if detailed else 'collision_proxies'
        self.options.geomgroup[3] = not detailed
        sides = getattr(cell,'tcp_ids',None) or ('robot',)
        self.wrists = {('wrist' if side=='robot' else side+'_wrist'):
                       cell.m.camera(side+'_wrist_cam').id for side in sides}
        self.overhead = mj.mj_name2id(m, mj.mjtObj.mjOBJ_CAMERA, 'overhead')
        self.views = ('overhead', *self.wrists) if self.overhead >= 0 else tuple(self.wrists)
        self.head = mj.mj_name2id(cell.m,mj.mjtObj.mjOBJ_CAMERA,'head')
        if self.head >= 0:
            self.views += ('head',)
        names = (m.camera(i).name for i in range(m.ncam))
        self.room_views = tuple(name for name in names if name.startswith('room/'))

    def capture_all(self, *, ideal=False):
        """Observe all robot cameras at the same physics step."""
        return {view:self.capture(view, ideal=ideal) for view in self.views}

    def _view(self, name):
        cell = self.cell
        def pose(cam):
            p = cell.d.cam_xpos[cam]
            r = cell.d.cam_xmat[cam].reshape(3,3)
            return p, p-r[:,2], r[:,1], cell.m.cam_fovy[cam]
        if name in self.room_views:
            return pose(cell.m.camera(name).id)
        if name=='head' and self.head>=0:
            return pose(self.head)
        up = np.array([0.,0.,1.])
        if name == 'overhead' and self.overhead >= 0:
            return pose(self.overhead)
        if name == 'overview':
            # Look across the instrument toward the arm. Keep the lab view
            # fixed even when the benchmark relocates the mounting plate.
            side = 1 if cell.asset in ('transfer','probe') else -1
            return np.array([1.15*side,-1.65,1.05]), np.array([0.,-.24,.29]), up, 44
        if name == 'control':
            v = cell.spec['camera']
            return np.array(v['position']), np.array(v['target']), up, 32
        if name in self.wrists:
            return pose(self.wrists[name])
        raise ValueError('Choose a view: '+', '.join((*self.views,'overview','control',*self.room_views)))

    def capture(self, view=None, *, ideal=False):
        """RGB uint8, forward-axis depth in metres (0 = no return), calibration.

        With pixel centres at integer (u, v), a point in camera coordinates
        is depth_m[v,u] * inv(K) @ [u,v,1]. T_world_camera maps those
        coordinates (right, down, forward) into the instrument frame.
        """
        view = view or self.views[0]
        name = view
        if self.room_views:
            if view == 'overview':
                name = 'room/overview'
            elif view == 'control':
                name = self.cell.spec['camera'].get('room_view', view)
            # mj_step integrates qpos after computing body and camera poses.
            # Keep the handheld geometry, wrist optics and Blender snapshot
            # at the same time without advancing the solver.
            mj.mj_kinematics(self.cell.m, self.cell.d)
            mj.mj_camlight(self.cell.m, self.cell.d)
            displays = getattr(self.cell, "displays", None)
            if displays:
                displays.refresh(self.renderer)
        p, target, up, fov = self._view(name)
        forward = target-p
        cam = mj.MjvCamera()
        cam.lookat[:] = target
        cam.distance = np.linalg.norm(forward)
        forward = forward / cam.distance
        cam.azimuth = math.degrees(math.atan2(forward[1],forward[0]))
        cam.elevation = math.degrees(math.asin(np.clip(forward[2],-1,1)))
        right = np.cross(forward,up)
        right /= np.linalg.norm(right)
        down = np.cross(forward,right)
        r = self.renderer
        r.update_scene(self.cell.d, camera=cam, scene_option=self.options)
        if not self.room_views:
            # Furnished rooms already have lighting inside the ceiling.
            light_workcell(self.cell, r.scene)
        # Set roll explicitly (a free MjvCamera has no roll). Both eyes
        # share the same optical centre and projection. Only the render scene
        # is edited, never the model, camera calibration or physics state.
        sensor = view in self.views
        aspect = 16/9 if sensor else None
        if name in self.room_views:
            room = getattr(self.cell, "room", None)
            aspect = room.cameras[name.removeprefix("room/")].aspect if room else 1.5
        K = intrinsics(self.width, self.height, fov, aspect)
        slope = self.height/(2*K[1,1])
        for eye in r.scene.camera:
            eye.pos[:] = p
            eye.forward[:] = forward
            eye.up[:] = -down
            eye.frustum_top = slope*eye.frustum_near
            eye.frustum_bottom = -eye.frustum_top
            eye.frustum_center = 0
        if self.geometry == 'collision_proxies':
            # The portable collision shapes are translucent in debug mode.
            # Draw them opaque so RGB and depth describe the same surface.
            for i in range(r.scene.ngeom):
                g = r.scene.geoms[i]
                if g.objtype==mj.mjtObj.mjOBJ_GEOM and self.cell.m.geom_group[g.objid]==3:
                    g.rgba[3] = 1.
        rgb = r.render()
        r.enable_depth_rendering()
        try:
            depth = r.render()
        finally:
            r.disable_depth_rendering()
        if getattr(self.cell, "asset", None) == "mobile":
            from furnished_lab.illumination import shade
            rgb = shade(rgb,depth,K)
        far = r.scene.camera[0].frustum_far
        depth[depth >= far*.999] = 0.
        T = np.eye(4)
        T[:3,:3] = np.column_stack((right,down,forward))
        T[:3,3] = p
        if sensor and not ideal:
            depth = d415_depth(depth,K)
        return dict(view=view, ideal=not sensor or ideal, geometry=self.geometry, time_s=float(self.cell.d.time),
                    rgb=rgb, depth_m=depth, K=K, T_world_camera=T)

    def close(self):
        self.renderer.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
