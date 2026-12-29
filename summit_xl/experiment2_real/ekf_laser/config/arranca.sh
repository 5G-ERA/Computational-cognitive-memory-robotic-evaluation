#!/bin/bash
# Arranque DENTRO del contenedor ekf-laser (imagen ekf de Robotnik, que trae robot_localization).
# Lanza los dos ejecutables directamente: sin `ros2 launch` (ahorra un Python residente) y sin
# healthcheck. Si uno de los dos muere, sale el contenedor entero (lo que decida `restart:`).
#   EKF_PUBLISH_TF=false  -> SOMBRA: solo topicos, no toca TF
#   EKF_PUBLISH_TF=true   -> ACTIVO: publica robot_odom_ekf -> robot_odom
D=${EKF_LASER_DIR:-/ekf_laser}          # (la variable solo existe para probar el guion en el banco)
source /opt/ros/${ROS_DISTRO:-humble}/setup.bash
RF2O=$D/rf2o_install/rf2o_laser_odometry/lib/rf2o_laser_odometry/rf2o_laser_odometry_node
EKF=${EKF_NODE:-/opt/ros/${ROS_DISTRO:-humble}/lib/robot_localization/ekf_node}
for f in "$RF2O" "$EKF" $D/rf2o.yaml $D/ekf_laser.yaml; do
  [ -r "$f" ] || { echo "arranca.sh: falta $f"; exit 3; }
done
# comprobacion de enlazado antes de lanzar nada (ABI de Humble de la imagen frente a la de compilacion)
if ldd -r "$RF2O" 2>&1 | grep -E "not found|undefined symbol"; then
  echo "arranca.sh: rf2o no enlaza en esta imagen; no se lanza nada"; exit 4
fi
PUB=${EKF_PUBLISH_TF:-false}
echo "arranca.sh: dominio ${ROS_DOMAIN_ID:-?}, rmw ${RMW_IMPLEMENTATION:-?}, publish_tf=$PUB, $(date -u +%FT%TZ)"

# MARCO DE LA IMU (leido en el robot el 22-dic): /robot/imu/data lleva frame_id "robot/imu_link", pero el arbol de TF
# tiene "robot_imu_link". Sin esto el filtro no puede transformar la IMU y la descarta. Se publica una hoja estatica
# identidad robot_imu_link -> robot/imu_link (no cambia ningun marco existente; tambien en sombra).
STP=/opt/ros/${ROS_DISTRO:-humble}/lib/tf2_ros/static_transform_publisher
P0=""
if [ "${EKF_IMU_HOJA:-true}" = true ]; then
  if [ -x "$STP" ]; then
    nice -n 10 "$STP" --frame-id robot_imu_link --child-frame-id robot/imu_link --ros-args -r __node:=ekf_laser_hoja_imu -r __ns:=/robot &
    P0=$!
  else echo "arranca.sh: AVISO no hay $STP: la IMU no entrara en el filtro (marco robot/imu_link sin TF)"; fi
fi
nice -n 10 "$RF2O" --ros-args -r __ns:=/robot --params-file $D/rf2o.yaml ${ARGS_BANCO:-} &
P1=$!
nice -n 10 "$EKF" --ros-args -r __node:=ekf_filter_node -r __ns:=/robot \
  -r cmd_vel:=/robot/robotnik_base_control/cmd_vel_limited \
  --params-file $D/ekf_laser.yaml -p publish_tf:=$PUB ${ARGS_BANCO:-} &
P2=$!
trap 'kill -INT $P1 $P2 $P0 2>/dev/null; wait; exit 0' TERM INT
wait -n $P1 $P2
RC=$?
echo "arranca.sh: uno de los dos nodos ha salido (rc=$RC); se cierra el otro"
kill -INT $P1 $P2 $P0 2>/dev/null
wait
if [ "$PUB" = true ]; then
  # ACTIVO: NO se sale (con `restart: always` el filtro volveria a arrancar de cero y la localizacion saltaria
  # metros de golpe: medido en el banco 2D el 22-dic, 1,2 m y 29 grados). Se queda parado y sin publicar: sin la
  # TF robot_odom_ekf -> robot_odom Nav2 se queda sin pose y para. Lo levanta una persona.
  echo "arranca.sh: FILTRO CAIDO EN ACTIVO $(date -u +%FT%TZ). NO se relanza solo. Hacer: quita.sh --hazlo (vuelta atras) o activa.sh --hazlo, y pose inicial."
  sleep infinity &
  PS=$!
  trap 'kill $PS 2>/dev/null; exit 0' TERM INT
  wait $PS
fi
exit 1
