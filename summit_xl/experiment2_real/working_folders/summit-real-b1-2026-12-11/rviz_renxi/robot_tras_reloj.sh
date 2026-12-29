# SOLO LECTURA
source /opt/ros/humble/setup.bash; export ROS_DOMAIN_ID=39 RMW_IMPLEMENTATION=rmw_cyclonedds_cpp; U=$(docker exec nav-loc-navigation-1 printenv CYCLONEDDS_URI 2>/dev/null); [ -n "$U" ] && export CYCLONEDDS_URI="$U"
echo "--- base y sensores (summit_ab.sh pre):"; bash ~/summit_ab.sh pre 2>&1 | grep -E "maestro:|SYNC|statusword|láser:|odom:|seta" | head -9 | cut -c1-170
echo "--- odometria:"; timeout 6 ros2 topic echo --once /robot/robotnik_base_control/odom --field pose.pose.position 2>/dev/null | grep -E "^\s*(x|y):"
echo "--- orden del mando hacia la base (pad_teleop, 5 s): $(timeout 5 ros2 topic hz /robot/pad_teleop/cmd_vel_unstamped 2>&1 | grep -E 'average rate' | tail -1)"
echo "--- costmap fuera de limites (40 s): $(docker logs --since 40s nav-loc-navigation-1 2>&1 | grep -c 'out of bounds')"
echo "--- contenedores: $(docker ps --format '{{.Names}}:{{.Status}}' | grep -v -c healthy) no sanos de $(docker ps -q | wc -l)"
