"""Render measured AFM poses with the local Live viewer, outside the policy.

The private renderer receives body transforms over a pipe. Only the three
registered RGB-D frames leave this adapter. Neither ideal depth nor
instrument readings are sent to the policy.
"""
import base64
import json
import os
from pathlib import Path
import select
import shutil
import signal
import subprocess
import time
import zlib

import numpy as np
from robotics.workcells.sensors import d415_depth


HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
VIEWS = ("overhead", "left_wrist", "right_wrist")


def _launch(task, width, height):
    tools = LAB.parent / "experiments/020/tools"
    driver = tools / "browser-env/lib/python3.12/site-packages/playwright/driver"
    chromium = tools / "browsers/chromium_headless_shell-1161/chrome-linux/headless_shell"
    env = dict(os.environ, LAB_ROOT=str(LAB / "publish/github-sim"),
               AFM_TASK=task, AFM_WIDTH=str(width), AFM_HEIGHT=str(height))
    if (driver / "package").is_dir():
        env.setdefault("PLAYWRIGHT_MODULE", str(driver / "package"))
    if chromium.is_file():
        env.setdefault("CHROMIUM_PATH", str(chromium))
    node = env.get("NODE_BINARY") or (driver / "node" if (driver / "node").is_file()
                                       else shutil.which("node"))
    if not node:
        raise RuntimeError("Set NODE_BINARY, PLAYWRIGHT_MODULE and CHROMIUM_PATH to run the Live camera")
    return subprocess.Popen([node, HERE / "web_capture.cjs"], env=env,
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, start_new_session=True)


class WebCamera:
    def __init__(self, cell=None, width=960, height=540, *, task=None):
        self.cell = cell
        self.size = (width, height)
        self.proc = _launch(task or cell.spec["id"], width, height)
        try:
            if self._receive(150) != {"ready": True}:
                raise RuntimeError("Live camera did not initialize")
        except BaseException:
            self.close()
            raise

    def _receive(self, seconds):
        # One line per request, one request in flight. Bound the entire
        # read, including partial frames if Chromium stops responding.
        until = time.monotonic() + seconds
        data = bytearray()
        fd = self.proc.stdout.fileno()
        while not data.endswith(b"\n"):
            wait = until - time.monotonic()
            if wait <= 0 or not select.select([fd], [], [], wait)[0]:
                raise TimeoutError("Live camera timed out")
            chunk = os.read(fd, 65536)
            if not chunk:
                raise RuntimeError("Live camera exited before rendering; see worker stderr")
            data.extend(chunk)
        return json.loads(data)

    def capture(self, obs):
        return self.render(obs, self.snapshot(self.cell, obs))

    @staticmethod
    def snapshot(cell, obs):
        """Use the same pinhole calibration and tick as robot proprioception."""
        if obs["time_s"] != round(float(cell.d.time), 3) or set(obs["cameras"]) != set(VIEWS):
            raise ValueError("Camera observations must match the current physics tick")
        cameras = {}
        for name in VIEWS:
            i = cell.m.camera(name if name=="overhead" else name+"_cam").id
            axes = cell.d.cam_xmat[i].reshape(3,3)  # right, up, backward
            cameras[name] = {
                "pos": cell.d.cam_xpos[i].tolist(),
                "forward": (-axes[:, 2]).tolist(), "up": axes[:, 1].tolist(),
                "fov": float(cell.m.cam_fovy[i]),
            }
        # The AFM and the tweezer jaws are rigid links. Their measured
        # transforms suffice; don't pass any instrument joint readings.
        poses = cell.sim.poses()
        poses.pop("tool_fixture", None)
        return {"poses": poses, "cameras": cameras, "time":obs["time_s"]}

    def render(self, obs, frame):
        """Private transforms go to the renderer only; return measured images."""
        self.proc.stdin.write(json.dumps(frame, allow_nan=False, separators=(",", ":")).encode() + b"\n")
        self.proc.stdin.flush()
        images = self._receive(60)
        if set(images) != set(VIEWS):
            raise RuntimeError("Live camera returned unexpected views")
        rgb, depth = {}, {}
        w,h = self.size
        def unpack(data, dtype, shape):
            raw = zlib.decompress(base64.b64decode(data,validate=True))
            return np.frombuffer(raw,dtype=dtype).reshape(shape)
        for name in VIEWS:
            image, c = images[name], obs["cameras"][name]
            K,T = np.asarray(image["K"]), np.asarray(image["T_world_camera"])
            expected = [[c["f"],0,(w-1)/2],[0,c["f"],(h-1)/2],[0,0,1]]
            if (image["view"]!=name or image["time_s"]!=obs["time_s"] or image["ideal"] is not False
                or not np.allclose(K,expected,rtol=0,atol=.0006)
                or not np.allclose(T[:3,:3],c["R"],rtol=0,atol=.000006)
                or not np.allclose(T[:3,3]*1000,c["p_mm"],rtol=0,atol=.006)):
                raise RuntimeError("Live camera projection, pose, time or depth mode mismatch")
            rgb[name] = unpack(image["rgb"], np.uint8, (h,w,3))
            z = unpack(image["depth_m"], "<f4", (h,w))
            if not np.isfinite(z).all():
                raise RuntimeError("Invalid WebGL depth")
            depth[name] = d415_depth(z,K)
        return rgb, depth

    def close(self):
        if self.proc is None:
            return
        proc, self.proc = self.proc, None
        try:
            # EOF lets the worker shut down Playwright and its browser.
            proc.communicate(timeout=8)
        except subprocess.TimeoutExpired:
            proc.terminate()
            try:
                proc.communicate(timeout=5)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.communicate()
