# SOLO LECTURA
source /opt/ros/humble/setup.bash; export ROS_DOMAIN_ID=39 RMW_IMPLEMENTATION=rmw_cyclonedds_cpp; U=$(docker exec nav-loc-navigation-1 printenv CYCLONEDDS_URI 2>/dev/null); [ -n "$U" ] && export CYCLONEDDS_URI="$U"
echo "reloj del robot: $(date '+%F %H:%M:%S %Z')"
echo "--- mando en el sistema: $(ls /dev/input/js* 2>/dev/null | tr '\n' ' ')"; grep -i -h -A1 -E "N: Name=.*(pad|joy|controller|sony|wireless|xbox|logitech)" /proc/bus/input/devices 2>/dev/null | grep "N: Name" | head -3
echo "--- contenedor del mando: $(docker ps --format '{{.Names}} {{.Status}}' | grep gamepad)"
docker logs --tail 400 mobile-base-gamepad-1 2>&1 | grep -i -E "Opened joystick|Couldn.t open|error|disconnect|No such" | tail -4 | cut -c1-170
echo "--- temas del mando:"; timeout 10 ros2 topic list 2>/dev/null | grep -i -E "joy|pad|teleop|cmd_vel" | head -12
J=$(timeout 10 ros2 topic list 2>/dev/null | grep -i -E "/joy$" | head -1)
echo "--- mensajes del mando en 8 s (${J:-sin tema joy}):"; [ -n "$J" ] && timeout 8 ros2 topic hz "$J" 2>&1 | grep -E "average rate" | tail -1
echo "--- un mensaje del mando:"; [ -n "$J" ] && timeout 6 ros2 topic echo --once "$J" 2>/dev/null | grep -E "axes|buttons" -A0 | head -2; [ -n "$J" ] && timeout 6 ros2 topic echo --once "$J" --field axes 2>/dev/null | head -1 | cut -c1-120
echo "--- motores:"; docker logs --tail 200 mobile-base-base-hw-1 2>&1 | grep -i -E "motors|ready|emergency|e-stop|safety" | tail -3 | cut -c1-170
echo "--- procesos de lectura que quedan: $(pgrep -f '[r]os2 topic (echo|hz)' | wc -l)"
