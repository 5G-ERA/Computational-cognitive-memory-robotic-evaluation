#!/bin/bash
# Navigation while mapping. Needs SLAM already publishing map->odom. (On a SAVED map use 5_nav_map.sh.)
source ~/tb3_slam/env.sh
exec ros2 launch nav2_bringup navigation_launch.py \
     params_file:=$HOME/tb3_slam/config/nav2.yaml use_sim_time:=false
