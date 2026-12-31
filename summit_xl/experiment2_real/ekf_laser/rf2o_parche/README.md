# Laser-odometry patch

`rf2o_parche_sobre_b38c68e.diff` is the patch applied to
[MAPIRlab/rf2o_laser_odometry](https://github.com/MAPIRlab/rf2o_laser_odometry),
branch `ros2`, at commit `b38c68e46387b98845ecbfeb6660292f967a00d3`. It changes
`include/rf2o_laser_odometry/CLaserOdometry2DNode.hpp`,
`src/CLaserOdometry2D.cpp` and `src/CLaserOdometry2DNode.cpp`. The build is
described in [`../binario_MONTAJE.txt`](../binario_MONTAJE.txt):

```bash
git clone -b ros2 https://github.com/MAPIRlab/rf2o_laser_odometry
cd rf2o_laser_odometry && git checkout b38c68e
git apply rf2o_parche_sobre_b38c68e.diff
colcon build --packages-select rf2o_laser_odometry --cmake-args -DCMAKE_BUILD_TYPE=Release
```

The patch modifies code of that project and is under its licence (GPL v3), not
under this repository's licence. The prebuilt package is not included.
