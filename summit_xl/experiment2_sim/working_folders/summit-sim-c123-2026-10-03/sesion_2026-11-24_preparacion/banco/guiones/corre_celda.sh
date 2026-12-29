#!/bin/bash
# Una celda entera: genera parámetros, arranca el banco, mira el costmap global, corre los intentos y para.
#   bash corre_celda.sh NOMBRE verdad|amcl robot|vano|estrecho(MUNDO) robot|vano(MAPA) INFLACION PADDING N limpio|real "etq:x,y,yaw" [...]
# MUNDO: lo que traza el láser y contra lo que se choca · vano = mapa_25mm_vano (puerta a la medida de la cinta),
#        estrecho = mapa_25mm (la puerta como la dibujó el SLAM), robot = el mapa de 5 cm del robot.
# MAPA:  lo que usan map_server, AMCL y los costmaps · robot = rbk_2026_09_17_16_23_20 (5 cm) · vano = mapa_25mm_vano.
set -u
B=$HOME/summit_sesiones/prep_20261124/banco
NOMBRE=$1; MODO=$2; MUNDO=$3; MAPA=$4; INFL=$5; PAD=$6; N=$7; RUIDO=$8; shift 8
ruta() { case $1 in /*) echo $1;; robot) echo $B/mapa_robot/rbk_2026_09_17_16_23_20.yaml;; vano) echo $B/mapa_fino/mapa_25mm_vano.yaml;; estrecho) echo $B/mapa_fino/mapa_25mm.yaml;; esac; }
FM=$(ruta $MUNDO); FN=$(ruta $MAPA); C=$B/corridas
case $RUIDO in real) export SIM_EXTRA="--ruido 0.005 --atipicos 0.03";; limpio) export SIM_EXTRA="--ruido 0.01";; *) export SIM_EXTRA="$RUIDO";; esac
set +u; source /opt/ros/humble/setup.bash; source $HOME/summit_sim2d_v2/teb_ws/install/setup.bash; set -u
export ROS_DOMAIN_ID=47 RMW_IMPLEMENTATION=rmw_cyclonedds_cpp CYCLONEDDS_URI=file://$B/cyclone_p47.xml
{
echo "=== celda $NOMBRE · $(date '+%F %T') · modo $MODO · mundo $MUNDO · mapa $MAPA · inflación $INFL · padding $PAD · ruido $RUIDO ($SIM_EXTRA) · n $N ==="
python3 $B/gen_params.py --base $B/nav2_sim.yaml --teb $B/p_controller_server_volcado17sep.yaml --mapa $FN --inflacion $INFL --padding $PAD --controlador ${CONTROLADOR:-teb} --salida $B/params/$NOMBRE.yaml
PRIMERA=${1#*:}; bash $B/banco.sh arranca $MODO $FM $FN $B/params/$NOMBRE.yaml "${PRIMERA//,/ }" $NOMBRE
echo "--- parámetros vivos:"
echo "inflation_radius $(timeout 8 ros2 param get /robot/global_costmap/global_costmap inflation_layer.inflation_radius 2>&1 | tail -1) · padding global $(timeout 8 ros2 param get /robot/global_costmap/global_costmap footprint_padding 2>&1 | tail -1) · padding local $(timeout 8 ros2 param get /robot/local_costmap/local_costmap footprint_padding 2>&1 | tail -1) · FollowPath $(timeout 8 ros2 param get /robot/controller_server FollowPath.plugin 2>&1 | tail -1)"
( cd $B && timeout 40 python3 -c "
import rclpy, sys
from celda import Celda
rclpy.init(); c = Celda('$MODO'); c.gira(2); x, y, yaw = [float(v) for v in '$PRIMERA'.split(',')]; c.tele(x, y, yaw); c.limpia(); print('--- robot puesto en', c.verdad, 'AMCL', c.amcl); rclpy.shutdown()" 2>&1 | tail -1 )
echo "--- $(timeout 30 python3 $B/mira_local.py 12 2>&1 | tail -1)"
} > $C/$NOMBRE.arranque.txt 2>&1
META=$(python3 -c "import json,sys; print(json.dumps(dict(mundo='$MUNDO', mapa='$MAPA', inflacion=float('$INFL'), padding=float('$PAD'), ruido='$RUIDO', controlador='${CONTROLADOR:-teb}')))")
INI=(); for i in "$@"; do INI+=(--inicio "$i"); done
nice -n 10 python3 $B/celda.py --nombre $NOMBRE --modo $MODO --n $N --salida $C/$NOMBRE.jsonl --meta "$META" "${INI[@]}" >> $C/$NOMBRE.txt 2>&1
{ echo "--- costmap global al acabar (mira_costmap.py):"; timeout 40 python3 $B/mira_costmap.py; bash $B/banco.sh para; echo "=== fin $(date '+%T') ==="; } >> $C/$NOMBRE.arranque.txt 2>&1
