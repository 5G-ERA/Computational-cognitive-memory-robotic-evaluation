#!/bin/bash
# tras_reinicio.sh · 23-dic-2026 · banco 2D ekf_1 (SÓLO SIMULACIÓN; sin robot ni modelos; nunca se escribe «cruza»).
# Lo llama corre_skid.sh como TRAS=kitbanco/tras_reinicio.sh con el banco arrancado (Nav2 y AMCL activos, filtro activo).
#   PRUEBA=reinicio   para el filtro como «docker restart» (TERM a su arranca.sh), espera, lo arranca otra vez y corre N travesías
#                     del kit (cada una empieza con la pose inicial en A): ¿queda todo bien tras reiniciar con Nav2 y AMCL en marcha?
#   PRUEBA=caida      mata el filtro (kill -9 al ekf_node) a media travesía 1: ¿qué hace el kit y dónde queda el robot simulado?
#                     Después lo reinicia y corre 2 travesías más: ¿se recupera con reinicio + pose en A?
set -u
NOMBRE=$1; B=$HOME/summit_sesiones/prep_20261124_ajuste/ekf_1; KB=$B/kitbanco; L=$B/log/$NOMBRE; N0=${N:-4}
pids() { for p in $(pgrep -u $(id -u) -f "$1"); do e=$(tr "\0" "\n" < /proc/$p/environ 2>/dev/null); echo "$e" | grep -qx ROS_DOMAIN_ID=201 && echo "$e" | grep -qx BANCO_ID=ekf_1 && echo $p; done; }
P_ARR="ekf_1/ekf_laser/[a]rranca.sh"; P_RF="[r]f2o_laser_odometry_node"; P_EK="robot_localization/[e]kf_node"
vivos() { echo "arranca.sh $(pids "$P_ARR" | wc -l) · rf2o $(pids "$P_RF" | wc -l) · ekf $(pids "$P_EK" | wc -l)"; }
para_filtro() { for p in $(pids "$P_ARR"); do kill -TERM $p 2>/dev/null; done; sleep 3
                for q in "$P_ARR" "$P_RF" "$P_EK"; do for p in $(pids "$q"); do kill -9 $p 2>/dev/null; done; done; sleep 1; }
arranca_filtro() { RL=$HOME/summit_ekf_laser_20261222/rl_prefix
  LD_LIBRARY_PATH=$RL/opt/ros/humble/lib:$RL/usr/lib/x86_64-linux-gnu:$LD_LIBRARY_PATH AMENT_PREFIX_PATH=$RL/opt/ros/humble:$AMENT_PREFIX_PATH \
    EKF_LASER_DIR=$B/ekf_laser EKF_NODE=$RL/opt/ros/humble/lib/robot_localization/ekf_node EKF_PUBLISH_TF=true \
    setsid nohup bash $B/ekf_laser/arranca.sh >> $L/ekf_laser.log 2>&1 < /dev/null & }
reinicia() { echo "--- REINICIO del filtro con Nav2 y AMCL en marcha · $(date +%T) · antes: $(vivos)"
  para_filtro; echo "    parado: $(vivos)"; sleep ${PARADA_S:-8}; arranca_filtro; sleep 8
  echo "    arrancado: $(vivos) · marcas de arranque en su registro: $(grep -a -c 'arranca.sh: dominio' $L/ekf_laser.log) · errores tras la última marca: $(awk '/arranca.sh: dominio/ {b=""} {b=b $0 "\n"} END {printf "%s", b}' $L/ekf_laser.log | grep -a -c -i -E 'error|fatal|CAIDO|ha salido')"
  echo "    padres en /tf (4 s):"; nice -n 10 python3 $B/padres_tf.py 4 2>&1 | tail -n 4 | sed 's/^/      /'; }
case "${PRUEBA:-reinicio}" in
reinicio)
  reinicia
  N=$N0 bash $KB/tras_kit_kw.sh $NOMBRE ;;
caida)
  ( for t in $(seq 1 240); do grep -q -E '^[0-9:]+ +paso: ' $KB/corridas/$NOMBRE/ab/robusto_1/log.txt 2>/dev/null && break; sleep 0.5; done
    sleep ${CAIDA_TRAS:-6}; for p in $(pids "$P_EK"); do kill -9 $p 2>/dev/null; done
    echo "--- FILTRO MATADO (kill -9 al ekf_node) a media travesía 1 · $(date +%T)" ) &
  MAT=$!
  N=1 bash $KB/tras_kit_kw.sh $NOMBRE
  wait $MAT 2>/dev/null
  echo "    tras la travesía con el filtro caído: $(vivos) · último aviso del arranque: $(grep -a 'FILTRO CAIDO' $L/ekf_laser.log | tail -n 1 | cut -c1-110)"
  V1=$( cd $B && python3 -c "
import rclpy, time
from celda import Celda
rclpy.init(); c = Celda('amcl'); c.gira(2); a = c.verdad; c.gira(4); b = c.verdad; print('verdad', a, '→ 4 s después', b); rclpy.shutdown()" 2>&1 | tail -1 )
  echo "    ¿quieto? $V1"
  reinicia
  N=2 bash $KB/tras_kit_kw.sh ${NOMBRE}_tras ;;
esac
