# SOLO LECTURA
source /opt/ros/humble/setup.bash; export ROS_DOMAIN_ID=39 RMW_IMPLEMENTATION=rmw_cyclonedds_cpp; U=$(docker exec nav-loc-navigation-1 printenv CYCLONEDDS_URI 2>/dev/null); [ -n "$U" ] && export CYCLONEDDS_URI="$U"
echo "URI: ${CYCLONEDDS_URI:0:60}…"
echo "--- temas de laser/scan:"; timeout 12 ros2 topic list 2>/dev/null | grep -i -E "scan|laser|points" | head -12
echo "--- info del scan:"; timeout 8 ros2 topic info -v /robot/top_laser/scan 2>/dev/null | grep -E "count|Node name|Reliability|Durability" | head -12
echo "--- un scan (cabecera):"; timeout 10 ros2 topic echo --once --qos-reliability best_effort /robot/top_laser/scan --field header 2>&1 | head -6
echo "--- conversor nube->scan, ultimas lineas:"; docker logs --tail 4 data-process-pointcloud-2-scan-1 2>&1 | cut -c1-160
echo "--- contenedores de sensores:"; docker ps --format "{{.Names}} {{.Status}}" | grep -i -E "laser|lidar|sensors|pointcloud"
