#!/bin/bash
# salto_reloj.sh · banco AISLADO (dominio propio, sólo localhost, nice 10): el ekf_node del banco (3.5.5) con la configuración
# DESPLEGADA en el robot, publicando TF, y un reloj simulado que salta. No toca el banco ekf_1 ni el robot.
#   bash salto_reloj.sh SALTO_S [ETIQUETA]
set -u
D=$(dirname "$(readlink -f "$0")"); B=$HOME/summit_sesiones/prep_20261124_ajuste/ekf_1; RL=$HOME/summit_ekf_laser_20261222/rl_prefix
SALTO=${1:-97500000}; ET=${2:-salto}; O=$D/salida_$ET; mkdir -p $O
set +u; source /opt/ros/humble/setup.bash; set -u
export ROS_DOMAIN_ID=207 ROS_LOCALHOST_ONLY=1 RMW_IMPLEMENTATION=rmw_cyclonedds_cpp BANCO_ID=salto_reloj
unset CYCLONEDDS_URI
export LD_LIBRARY_PATH=$RL/opt/ros/humble/lib:$RL/usr/lib/x86_64-linux-gnu:${LD_LIBRARY_PATH:-} AMENT_PREFIX_PATH=$RL/opt/ros/humble:${AMENT_PREFIX_PATH:-}
Y=$B/ekf_laser/variantes/desplegado/ekf_laser.yaml
echo "configuración del filtro: $(sha256sum $Y | cut -c1-16) · salto $SALTO s" > $O/medida.txt
nice -n 10 $RL/opt/ros/humble/lib/robot_localization/ekf_node --ros-args -r __node:=ekf_filter_node -r __ns:=/robot \
  --params-file $Y -p publish_tf:=true -p use_sim_time:=true ${EXTRA:-} > $O/ekf.log 2>&1 &
PE=$!
sleep 1
nice -n 10 python3 $D/salto_reloj.py --salto $SALTO >> $O/medida.txt 2>&1
kill -INT $PE 2>/dev/null; sleep 1; kill -KILL $PE 2>/dev/null; wait $PE 2>/dev/null
echo "--- registro del filtro: $(wc -l < $O/ekf.log) líneas · con error: $(grep -c -i -E 'error|nan|fatal' $O/ekf.log)" >> $O/medida.txt
grep -i -E "error|nan|fatal|failed|jump" $O/ekf.log | cut -c1-220 | sort | uniq -c | sort -rn | head -8 >> $O/medida.txt
