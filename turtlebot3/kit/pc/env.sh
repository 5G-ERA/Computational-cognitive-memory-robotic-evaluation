# Source this at the start of EVERY terminal that talks to the Waffle:   source ~/tb3_slam/env.sh
# The robot and your computer only see each other if all three match (and you are on the same network).
source /opt/ros/humble/setup.bash
export ROS_DOMAIN_ID=30              # the same number on the robot and here, or they do not see each other
export RMW_IMPLEMENTATION=rmw_fastrtps_cpp
export TURTLEBOT3_MODEL=waffle
