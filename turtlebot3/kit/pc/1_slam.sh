#!/bin/bash
# Live SLAM: the map grows while the robot moves. Needs the scan relay (scan_fijo.py) running:
# slam.yaml reads /scan_fijo, not the raw /scan.
source ~/tb3_slam/env.sh
exec ros2 launch slam_toolbox online_async_launch.py \
     slam_params_file:=$HOME/tb3_slam/config/slam.yaml use_sim_time:=false
