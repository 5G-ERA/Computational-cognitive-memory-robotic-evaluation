#!/bin/bash
# Autonomous navigation on a SAVED map (home version: the map is an argument). Starts, in tmux session "tb3nav":
#   map_server  - publishes the saved map (default home_nav.yaml -> home.pgm) on /map
#   AMCL        - works out where the robot is IN that map; publishes map -> odom
#   nav2        - global planner, local controller, recoveries, and the
#                 navigate_to_pose action that go_to.py talks to
# Log: /tmp/tb3nav.log      Watch it: tmux attach -t tb3nav   (leave with Ctrl-b d)
#
#     bash ~/tb3_slam/5_nav_map.sh                         # ~/tb3_slam/home_nav.yaml
#     bash ~/tb3_slam/5_nav_map.sh ~/tb3_slam/other_nav.yaml  # any other saved map
#
# Needs the robot up first (clock right, three containers, ver.sh happy).
source ~/tb3_slam/env.sh
MAP=${1:-$HOME/tb3_slam/home_nav.yaml}
PARAMS=$HOME/tb3_slam/config/nav2.yaml
LOG=/tmp/tb3nav.log

# SLAM and AMCL both publish the transform map -> odom. Two authors for one transform and
# the robot's position flips between two answers many times a second. Never run both.
if tmux has-session -t tb3slam 2>/dev/null; then
  echo "SLAM is running (tmux session tb3slam). Stopping it: on a saved map, AMCL replaces it."
  tmux kill-session -t tb3slam
  sleep 2
fi
if tmux has-session -t tb3nav 2>/dev/null; then
  echo "Navigation is already running (tmux session tb3nav)."
  echo "To restart it:  tmux kill-session -t tb3nav   and run this again."
  exit 0
fi
for f in "$MAP" "$PARAMS"; do
  [ -f "$f" ] || { echo "Missing: $f   (a map for navigation is made from a saved one: see the guide, section 5.4)"; exit 1; }
done

: > "$LOG"
tmux new -d -s tb3nav "source ~/tb3_slam/env.sh; ros2 launch nav2_bringup bringup_launch.py \
  map:=$MAP params_file:=$PARAMS use_sim_time:=False autostart:=True 2>&1 | tee $LOG"

echo "Starting map_server + AMCL + nav2..."
for i in $(seq 60); do
  grep -q "Managed nodes are active" "$LOG" && break
  sleep 1
done
if ! grep -q "Managed nodes are active" "$LOG"; then
  echo "Localisation did not come up in 60 s. Last lines of the log:"
  tail -15 "$LOG"
  exit 1
fi
echo
echo "Localisation is up (map_server + AMCL)."
echo
echo "NEXT: tell AMCL where the robot is. Navigation finishes starting only after that,"
echo "because nav2 needs to know where the robot is in the map before it can plan."
echo "  - first time:        RViz (~/tb3_slam/6_rviz_nav.sh) -> '2D Pose Estimate' ->"
echo "                       click where the robot is, drag in the direction it faces"
echo "  - with saved poses:  python3 ~/tb3_slam/set_pose.py A   (robot parked at A)"
echo
echo "Then check:  grep -c 'Managed nodes are active' $LOG   -> must say 2"
