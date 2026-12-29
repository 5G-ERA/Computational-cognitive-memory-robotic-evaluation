#!/bin/bash
# 22-dic-2026 · dos pruebas con el banco en ACTIVO y el robot simulado parado (lo llama corre_ekf.sh con TRAS=):
#  (1) reinicio del filtro: cuánto salta map->base cuando el filtro vuelve a arrancar de cero;
#  (2) latido: con AMCL muerto, ¿qué dice el latido de hoy y qué dice el arreglado?
B=$HOME/summit_sesiones/prep_20261124_ajuste/ekf_1; L=$B/log/$1
mios() { for p in $(pgrep -u $(id -u) -f "$1"); do e=$(tr "\0" "\n" < /proc/$p/environ 2>/dev/null); echo "$e" | grep -qx ROS_DOMAIN_ID=201 && echo "$e" | grep -qx BANCO_ID=ekf_1 && echo $p; done; }
echo "### (1) REINICIO DEL FILTRO"
echo "antes:   $(nice -n 10 python3 $B/lee_estado.py 3 2>&1 | tail -n 1)"
for p in $(mios "ekf_1/ekf_laser/[a]rranca.sh"); do kill -TERM $p; done; sleep 3
echo "parado:  quedan $(mios '[r]f2o_laser_odometry_node' | wc -l) rf2o y $(mios 'robot_localization/[e]kf_node' | wc -l) ekf · $(nice -n 10 python3 $B/lee_estado.py 3 2>&1 | tail -n 1)"
RL=$HOME/summit_ekf_laser_20261222/rl_prefix
LD_LIBRARY_PATH=$RL/opt/ros/humble/lib:$RL/usr/lib/x86_64-linux-gnu:$LD_LIBRARY_PATH AMENT_PREFIX_PATH=$RL/opt/ros/humble:$AMENT_PREFIX_PATH \
  EKF_LASER_DIR=$B/ekf_laser EKF_NODE=$RL/opt/ros/humble/lib/robot_localization/ekf_node EKF_PUBLISH_TF=true \
  setsid nohup bash $B/ekf_laser/arranca.sh > $L/ekf_laser_reinicio.log 2>&1 < /dev/null &
sleep 5
echo "después: $(nice -n 10 python3 $B/lee_estado.py 3 2>&1 | tail -n 1)"
echo "### (2) LATIDO CON AMCL MUERTO"
nice -n 10 setsid nohup python3 $B/latido_viejo.py > $L/latido_viejo.log 2>&1 < /dev/null &
nice -n 10 setsid nohup python3 $B/latido_nuevo.py > $L/latido_nuevo.log 2>&1 < /dev/null &
sleep 6
echo "AMCL vivo   · latido de hoy:  $(python3 $B/latido_viejo.py edad 2>&1 | tr '\n' ' ' | cut -c1-200)"
echo "AMCL vivo   · latido nuevo:   $(python3 $B/latido_nuevo.py edad 2>&1 | tr '\n' ' ' | cut -c1-200)"
for p in $(mios "/opt/ros/humble/lib/nav2_amcl/[a]mcl"); do kill -TERM $p; done; sleep 9
echo "AMCL muerto ($(mios '/opt/ros/humble/lib/nav2_amcl/[a]mcl' | wc -l) vivos) 9 s · latido de hoy:  $(python3 $B/latido_viejo.py edad 2>&1 | tr '\n' ' ' | cut -c1-200)"
echo "AMCL muerto 9 s · latido nuevo:   $(python3 $B/latido_nuevo.py edad 2>&1 | tr '\n' ' ' | cut -c1-200)"
rm -f /tmp/latido_ekf1_viejo.json /tmp/latido_ekf1_nuevo.json
