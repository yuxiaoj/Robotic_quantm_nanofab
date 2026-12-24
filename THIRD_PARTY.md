# Third-party components

| Component | Version / source | License |
| --- | --- | --- |
| MuJoCo | Official `@mujoco/mujoco` 4.0.1, single-thread WebAssembly; https://github.com/google-deepmind/mujoco | [Apache 2.0](vendor/mujoco/LICENSE) |
| Three.js and addons | r160 (0.160.0) | [MIT](vendor/three/THREE-LICENSE.txt) |
| Studio Small 09 environment | Poly Haven; https://polyhaven.com/a/studio_small_09 | [CC0](assets/lighting/LICENSE.txt) |

MuJoCo's dependency notices for libccd, Qhull, TinyXML-2 and LodePNG are in `vendor/mujoco/*-LICENSE`.
Both components are unmodified upstream distributions.

Product names identify the reference equipment the models were reconstructed from. This is not
manufacturer CAD and is not endorsed by any manufacturer; physical parameters are estimates unless cited.

## Robot floor-stand page (`robot/`)

- YAM-7 arm model (I2RT) and Sharpa Wave hand model: licences and sources in `robot/robotics/workcells/hardware/`
  (`yam7.LICENSE`, `sharpa.LICENSE`, `SOURCES.json`).
- three.js, meshoptimizer and three-gpu-pathtracer builds in `robot/vendor/`, with their licence files.

### iCEBreaker FPGA bench

PCB artwork © 2019 Piotr Esden-Tempski and 1BitSquared. The board drawing and derived 3D geometry use [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The adaptation of the [V1.0e KiCad source](https://codeberg.org/icebreaker-fpga/icebreaker/src/commit/7ac3d6c14d49333f3d588c4c2785ff4d2ee8614a/hardware/v1.0e) recenters the drawing, reverses the Y axis, tessellates the board, models component packages and populates the J23 header. The website uses a compressed mesh and smaller textures. [Model sources and measurement limits](https://github.com/yuxiaoj/Robotic_quantm_nanofab/tree/main/fpga#hardware-references-and-measurement-limits)
