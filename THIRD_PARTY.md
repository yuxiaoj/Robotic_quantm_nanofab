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
