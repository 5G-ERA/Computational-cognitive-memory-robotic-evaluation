# SOLO LECTURA
source /opt/ros/humble/setup.bash; export ROS_DOMAIN_ID=39 RMW_IMPLEMENTATION=rmw_cyclonedds_cpp; U=$(docker exec nav-loc-navigation-1 printenv CYCLONEDDS_URI 2>/dev/null); [ -n "$U" ] && export CYCLONEDDS_URI="$U"
echo "teleop en el host: $(ros2 pkg prefix teleop_twist_keyboard 2>&1 | head -1)"
for c in mobile-base-twist-mux-1 mobile-base-gamepad-1 nav-loc-navigation-1; do echo "teleop en $c: $(docker exec $c bash -c 'source /opt/ros/humble/setup.bash; ros2 pkg prefix teleop_twist_keyboard 2>&1 | head -1')"; done
echo "--- entradas del twist_mux:"; timeout 8 ros2 param dump /robot/twist_mux 2>/dev/null | grep -E "topic:|priority:|timeout:|^\s{6}[a-z_]+:$" | head -24
echo "--- suscriptores de los cmd_vel:"; for t in /robot/pad_teleop/cmd_vel_unstamped /robot/move_base/cmd_vel /robot/cmd_vel_nav /robot/robotnik_base_control/cmd_vel_unstamped; do echo "$t: $(timeout 6 ros2 topic info $t 2>/dev/null | tr '\n' ' ' | cut -c1-90)"; done
