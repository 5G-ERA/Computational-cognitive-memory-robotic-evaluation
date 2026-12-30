#!/bin/bash
# What can this computer see of the robot? One-glance diagnosis.   ~/tb3_slam/ver.sh
# (On gpuedge this script printed Spanish: "ninguno" = none, "sin datos" = no data.)
source ~/tb3_slam/env.sh
echo "=== nodes";  timeout 8 ros2 node list  2>/dev/null | sed "s/^/  /" || echo "  (none)"
echo "=== topics"; timeout 8 ros2 topic list 2>/dev/null | sed "s/^/  /" || echo "  (none)"
for t in /scan /odom /tf; do
  printf "=== %s: " "$t"
  timeout 6 ros2 topic hz "$t" 2>/dev/null | grep -m1 "average rate" || echo "no data"
done
