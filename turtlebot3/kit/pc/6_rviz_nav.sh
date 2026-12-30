#!/bin/bash
# RViz for NAVIGATION, in this terminal (home version, see 4_rviz_waffle.sh). nav2's view with the
# robot model switched off: map, laser, AMCL particles, both costmaps, the planned path, and the two
# tools you need - "2D Pose Estimate" and "Nav2 Goal". Close the mapping RViz first: two work, but
# you will look at the wrong one. Log in /tmp/rviz_nav.log.
source ~/tb3_slam/env.sh
echo "RViz (navigation) - ROS_DOMAIN_ID=$ROS_DOMAIN_ID $RMW_IMPLEMENTATION - log in /tmp/rviz_nav.log"
rviz2 -d ~/tb3_slam/waffle_nav.rviz 2>&1 | tee /tmp/rviz_nav.log
