# SOLO LECTURA: sondas desde DENTRO de los contenedores
P='source /opt/ros/humble/setup.bash 2>/dev/null; [ -f /home/robot/robot_ws/install/setup.bash ] && source /home/robot/robot_ws/install/setup.bash 2>/dev/null;'
echo "--- scan visto desde el contenedor de navegacion (8 s):"; docker exec nav-loc-navigation-1 bash -c "$P timeout 8 ros2 topic hz /robot/top_laser/scan 2>&1 | tail -2" | cut -c1-120
echo "--- nube visto desde el conversor (8 s):"; docker exec data-process-pointcloud-2-scan-1 bash -c "$P timeout 8 ros2 topic hz /robot/top_laser/point_cloud 2>&1 | tail -2" | cut -c1-120
echo "--- lidar, ultimas lineas:"; docker logs --tail 3 sensors-top-lidar-1 2>&1 | cut -c1-160
echo "--- amcl/localizacion, ultimas lineas:"; docker logs --tail 3 nav-loc-localization-1 2>&1 | cut -c1-200
