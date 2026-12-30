#!/bin/bash
# RViz for MAPPING, in this terminal. Home version: on gpuedge this script opened its own window on
# the lab screen (and kept clear of the Summit's RViz); at home you run it from a terminal on your
# own desktop, so it just starts rviz2 here. Log in /tmp/rviz_waffle.log.
source ~/tb3_slam/env.sh
echo "RViz (mapping) - ROS_DOMAIN_ID=$ROS_DOMAIN_ID $RMW_IMPLEMENTATION - log in /tmp/rviz_waffle.log"
rviz2 -d ~/tb3_slam/waffle_slam.rviz 2>&1 | tee /tmp/rviz_waffle.log
