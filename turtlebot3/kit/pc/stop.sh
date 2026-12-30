#!/bin/bash
# STOP the robot: cancel every navigation goal, then send a zero velocity.
#
#     bash ~/tb3_slam/stop.sh
#
# Use it when go_to.py is not the one in control any more — for example a goal sent from
# RViz ("Nav2 Goal"), or go_to.py was killed without Ctrl-C. A goal in ROS 2 lives in the
# action SERVER (nav2), not in the program that sent it, so killing the sender does not stop
# the robot. This asks the server directly. An empty cancel request means "cancel ALL goals"
# — that is the rule of ROS 2 actions, not a trick.
#
# If the robot still moves after this: pick it up or switch it off. Software is the second
# line of defence, not the first.
source ~/tb3_slam/env.sh
echo "cancelling all navigation goals..."
out=$(timeout 10 ros2 service call /navigate_to_pose/_action/cancel_goal action_msgs/srv/CancelGoal "{}" 2>&1)
if echo "$out" | grep -q "return_code"; then
  # count only in the RESPONSE: ros2 service call also prints the request, which has a GoalInfo too
  echo "  nav2 answered: $(echo "$out" | sed -n '/^response:/,$p' | grep -o "GoalInfo(" | wc -l) goal(s) cancelled"
else
  echo "  (no answer: is navigation running?)"
fi
echo "zero velocity on /cmd_vel..."
timeout 5 ros2 topic pub --once /cmd_vel geometry_msgs/msg/Twist "{}" >/dev/null && echo "  sent"
