#!/bin/bash
# Una celda del banco «alt» (24-nov-2026): genera parámetros, arranca el banco en el dominio 48, corre los intentos y para.
#   bash corre_alt.sh NOMBRE dwb|dwbfp|rpp robot|vano(MAPA de Nav2) INFLACION FACTOR PADDING N "etq:x,y,yaw" [...]
# Variables: PON="ruta/con/barras=valor ..." (ajustes sobre los parámetros, gen_alt.py) · MODO=amcl|verdad (amcl) ·
#            RUIDO=real|limpio (real) · MUNDO=vano (lo que traza el láser y contra lo que se choca) · TOPE=150 (s por intento)
#            OBJ="x,y,yaw" otro objetivo en lugar de B.
# Condiciones por defecto = las de la simulación del experimento: AMCL, láser real (sigma 5 mm + 3 % de atípicos), mundo
# mapa_25mm_vano. Un intento = teletransporte + pose inicial a AMCL + limpieza de costmaps + UN NavigateToPose (celda.py).
set -u
B=$HOME/summit_sesiones/prep_20261124_ajuste/principal
NOMBRE=$1; CTRL=$2; MAPA=$3; INFL=$4; FACTOR=$5; PAD=$6; N=$7; shift 7
MODO=${MODO:-amcl}; RUIDO=${RUIDO:-real}; MUNDO=${MUNDO:-vano}; TOPE=${TOPE:-150}
ruta() { case $1 in /*) echo $1;; robot) echo $B/mapa_robot/rbk_2026_09_17_16_23_20.yaml;; vano) echo $B/mapa_fino/mapa_25mm_vano.yaml;; estrecho) echo $B/mapa_fino/mapa_25mm.yaml;; esac; }
FM=$(ruta $MUNDO); FN=$(ruta $MAPA); C=$B/corridas
[ -e $C/$NOMBRE.jsonl ] && { echo "ya existe $C/$NOMBRE.jsonl: no se pisa"; exit 1; }
case $RUIDO in real) export SIM_EXTRA="--ruido 0.005 --atipicos 0.03";; limpio) export SIM_EXTRA="--ruido 0.01";; *) export SIM_EXTRA="$RUIDO";; esac
set +u; source /opt/ros/humble/setup.bash; source $HOME/summit_sim2d_v2/teb_ws/install/setup.bash; set -u
export ROS_DOMAIN_ID=49 RMW_IMPLEMENTATION=rmw_cyclonedds_cpp CYCLONEDDS_URI=file://$B/cyclone_p49.xml BANCO_ID=pral49
PONS=(); for kv in ${PON:-}; do PONS+=(--pon "$kv"); done
{
echo "=== celda $NOMBRE · $(date '+%F %T') · controlador $CTRL · modo $MODO · mundo $MUNDO · mapa Nav2 $MAPA · inflación $INFL · factor $FACTOR · padding $PAD · ruido $RUIDO ($SIM_EXTRA) · n $N · pon: ${PON:-nada} · objetivo ${OBJ:-B} ==="
python3 $B/gen_alt.py --base $B/nav2_sim.yaml --controlador $CTRL --mapa $FN --inflacion $INFL --factor $FACTOR --padding $PAD "${PONS[@]}" --salida $B/params/$NOMBRE.yaml || exit 2
PRIMERA=${1#*:}; bash $B/banco.sh arranca $MODO $FM $FN $B/params/$NOMBRE.yaml "${PRIMERA//,/ }" $NOMBRE
echo "--- parámetros vivos:"
echo "inflation_radius $(timeout 8 ros2 param get /robot/global_costmap/global_costmap inflation_layer.inflation_radius 2>&1 | tail -1) · cost_scaling $(timeout 8 ros2 param get /robot/global_costmap/global_costmap inflation_layer.cost_scaling_factor 2>&1 | tail -1) · padding global $(timeout 8 ros2 param get /robot/global_costmap/global_costmap footprint_padding 2>&1 | tail -1) · padding local $(timeout 8 ros2 param get /robot/local_costmap/local_costmap footprint_padding 2>&1 | tail -1)"
echo "FollowPath.plugin $(timeout 8 ros2 param get /robot/controller_server FollowPath.plugin 2>&1 | tail -1) · críticos $(timeout 8 ros2 param get /robot/controller_server FollowPath.critics 2>&1 | tail -1) · collision_detection $(timeout 8 ros2 param get /robot/controller_server FollowPath.use_collision_detection 2>&1 | tail -1) · failure_tolerance $(timeout 8 ros2 param get /robot/controller_server failure_tolerance 2>&1 | tail -1)"
echo "mapa $(timeout 8 ros2 param get /robot/map_server yaml_filename 2>&1 | tail -1)"
( cd $B && timeout 40 python3 -c "
import rclpy, sys
from celda import Celda
rclpy.init(); c = Celda('$MODO'); c.gira(2); x, y, yaw = [float(v) for v in '$PRIMERA'.split(',')]; c.tele(x, y, yaw); c.limpia(); print('--- robot puesto en', c.verdad, 'AMCL', c.amcl); rclpy.shutdown()" 2>&1 | tail -1 )
echo "--- $(timeout 20 python3 $B/mira_local.py 6 2>&1 | tail -1)"
} > $C/$NOMBRE.arranque.txt 2>&1
META=$(python3 -c "import json,sys; print(json.dumps(dict(mundo='$MUNDO', mapa='$MAPA', inflacion=float('$INFL'), factor=float('$FACTOR'), padding=float('$PAD'), ruido='$RUIDO', controlador='$CTRL', ajustes='${PON:-}', objetivo='${OBJ:-B}')))")
INI=(); for i in "$@"; do INI+=(--inicio "$i"); done
CELDA=celda.py; [ -n "${OBJ:-}" ] && CELDA=celda_obj.py
( cd $B && nice -n 10 python3 $B/$CELDA --nombre $NOMBRE --modo $MODO --n $N --tope $TOPE --salida $C/$NOMBRE.jsonl --meta "$META" "${INI[@]}" >> $C/$NOMBRE.txt 2>&1 )
{ echo "--- mensajes de Nav2 en la celda (recuento en log/$NOMBRE):"
  for m in "No valid trajectories" "Trajectory Hits Obstacle" "detected collision ahead" "Controller patience exceeded" "Failed to make progress" "failed to create plan" "Collision Ahead - Exiting Spin" "Collision Ahead - Exiting" "Running spin" "Running backup" "Goal succeeded" "Goal failed" "Aborting handle"; do
    echo "   $(cat $B/log/$NOMBRE/*.log | grep -c "$m") · $m"; done
  bash $B/banco.sh para; echo "=== fin $(date '+%T') ==="; } >> $C/$NOMBRE.arranque.txt 2>&1
