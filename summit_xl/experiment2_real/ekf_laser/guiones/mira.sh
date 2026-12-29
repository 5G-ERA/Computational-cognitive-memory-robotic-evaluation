#!/bin/bash
# SOLO LECTURA. No cambia nada del robot.
#   bash mira.sh          -> estado por Docker (barato: no lanza nada de ROS)
#   bash mira.sh sonda    -> ademas lanza UN contenedor de usar y tirar (medio nucleo como techo, nice 15)
#                            que lee unos segundos los topicos y la TF nuevos. No lo uses con el robot navegando.
. "$(dirname "$0")/comun.sh"
en_robot
IMG="$(imagen_ekf)"
di "perfil ekf-laser: $(estado_ekf) | imagen $IMG $(docker image inspect "$IMG" >/dev/null 2>&1 && echo presente || echo AUSENTE)"
di "override de nav-loc: $([ -f "$OVR" ] && (override_es_nuestro && echo 'el nuestro (AMCL -> robot_odom_ekf)' || echo 'HAY UNO AJENO') || echo ninguno)"
di "ODOM_FRAME de localization: $(docker inspect -f '{{range .Config.Env}}{{println .}}{{end}}' nav-loc-localization-1 2>/dev/null | grep '^ODOM_FRAME=' || echo '?')"
[ -f "$PERFIL/ekf-laser.env" ] && di "ekf-laser.env: $(grep -v '^#' "$PERFIL/ekf-laser.env" | tr '\n' ' ')"
C=$(docker ps -q --filter "label=com.docker.compose.project=ekf-laser" | head -1)
if [ -n "$C" ]; then
  di "contenedor: $(docker inspect -f 'arrancado {{.State.StartedAt}} reinicios {{.RestartCount}}' "$C")"
  di "uso ahora: $(docker stats --no-stream --format 'CPU {{.CPUPerc}}  MEM {{.MemUsage}}' "$C")"
  di "ultimas lineas del log:"; docker logs --tail 8 "$C" 2>&1 | cut -c1-230
fi
di "carga del ordenador: $(cut -d' ' -f1-3 /proc/loadavg)"
di "controlador: $(docker inspect -f 'mobile-base-base-hw-1 arrancado {{.State.StartedAt}} reinicios {{.RestartCount}}' mobile-base-base-hw-1 2>/dev/null || echo '?')  (estos guiones no lo tocan: la fecha no debe cambiar)"

if [ "${1:-}" = sonda ]; then
  [ -n "$C" ] || muere "no hay contenedor del perfil en marcha"
  DOM=$(docker inspect -f '{{range .Config.Env}}{{println .}}{{end}}' "$C" | sed -n 's/^ROS_DOMAIN_ID=//p')
  SONDA='source /opt/ros/humble/setup.bash
echo "== frecuencia de /robot/laser_odom (6 s)";        timeout 7 ros2 topic hz /robot/laser_odom 2>&1 | grep -E "average rate|no new" | tail -1
echo "== frecuencia de /robot/odometry/filtered (6 s)"; timeout 7 ros2 topic hz /robot/odometry/filtered 2>&1 | grep -E "average rate|no new" | tail -1
echo "== un mensaje de /robot/odometry/filtered";       timeout 6 ros2 topic echo --once /robot/odometry/filtered 2>&1 | grep -A3 -E "^header|frame_id|position:|linear:|angular:" | grep -v covariance | head -24
echo "== TF robot_odom_ekf -> robot_odom (solo en ACTIVO)"; timeout 5 ros2 run tf2_ros tf2_echo robot_odom_ekf robot_odom 2>&1 | grep -E "Translation|Rotation: in RPY \(degree\)|Invalid|not exist" | head -3
echo "== padres en /tf (4 s): robot_odom debe tener UN solo padre"; python3 /kit_guiones/padres_tf.py 4 2>&1 | tail -n 4
echo "== TF robot_map -> robot_base_footprint";             timeout 5 ros2 run tf2_ros tf2_echo robot_map robot_base_footprint 2>&1 | grep -E "Translation|Rotation: in RPY \(degree\)|Invalid|not exist" | head -3'
  di "sonda (contenedor de usar y tirar, dominio $DOM):"
  docker run --rm --network host --cpus 0.5 --entrypoint /bin/bash -v "$KIT/guiones":/kit_guiones:ro -e ROS_DOMAIN_ID="$DOM" -e RMW_IMPLEMENTATION=rmw_cyclonedds_cpp "$IMG" -c "nice -n 15 bash -c '$SONDA'" 2>&1 | cut -c1-200
fi
