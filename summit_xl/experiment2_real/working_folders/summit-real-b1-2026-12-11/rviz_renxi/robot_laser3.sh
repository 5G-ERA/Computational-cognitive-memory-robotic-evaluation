# SOLO LECTURA
P='source /opt/ros/humble/setup.bash 2>/dev/null;'
echo "--- nube desde el contenedor del lidar (15 s):"; docker exec sensors-top-lidar-1 bash -c "$P timeout 15 ros2 topic hz /robot/top_laser/point_cloud 2>&1 | grep -E 'average rate|no new' | tail -1" | cut -c1-100
echo "--- scan desde el conversor (15 s):"; docker exec data-process-pointcloud-2-scan-1 bash -c "$P timeout 15 ros2 topic hz /robot/top_laser/scan 2>&1 | grep -E 'average rate|no new' | tail -1" | cut -c1-100
echo "--- errores del lidar en este arranque: $(docker logs sensors-top-lidar-1 2>&1 | grep -c -i -E 'ERRCODE|timeout|error')"; docker logs sensors-top-lidar-1 2>&1 | grep -i -E 'ERRCODE|timeout|error' | tail -2 | cut -c1-160
echo "--- avisos del conversor: $(docker logs data-process-pointcloud-2-scan-1 2>&1 | grep -c -i -E 'warn|error|drop|transform')"; docker logs data-process-pointcloud-2-scan-1 2>&1 | grep -i -E 'warn|error|drop|transform' | tail -2 | cut -c1-200
echo "--- vigilante/latido: $(pgrep -f '[s]can_latido.py|[v]igila_scan.sh' | wc -l) procesos"
