#!/bin/bash
# Pasada 2 (24-nov-2026). corre_celda2.sh más OBJ="x,y,yaw": otro objetivo de Nav2 en lugar de B (celda_obj.py).
#   AJUSTES="clave=valor ..."  ajustes sobre los parámetros de la celda (ajusta.py), p. ej. un parámetro de TEB;
#   SONDA=1                    deja corriendo sonda_local.py durante los intentos (corridas/NOMBRE.sonda.csv).
#   bash corre_celda2.sh NOMBRE verdad|amcl MUNDO MAPA INFLACION PADDING N limpio|real|"--ruido X" "etq:x,y,yaw" [...]
set -u
B=$HOME/summit_sesiones/prep_20261124/banco
NOMBRE=$1; MODO=$2; MUNDO=$3; MAPA=$4; INFL=$5; PAD=$6; N=$7; RUIDO=$8; shift 8
ruta() { case $1 in /*) echo $1;; robot) echo $B/mapa_robot/rbk_2026_09_17_16_23_20.yaml;; vano) echo $B/mapa_fino/mapa_25mm_vano.yaml;; estrecho) echo $B/mapa_fino/mapa_25mm.yaml;; esac; }
FM=$(ruta $MUNDO); FN=$(ruta $MAPA); C=$B/corridas
[ -e $C/$NOMBRE.jsonl ] && { echo "ya existe $C/$NOMBRE.jsonl: no se pisa"; exit 1; }
case $RUIDO in real) export SIM_EXTRA="--ruido 0.005 --atipicos 0.03";; limpio) export SIM_EXTRA="--ruido 0.01";; *) export SIM_EXTRA="$RUIDO";; esac
set +u; source /opt/ros/humble/setup.bash; source $HOME/summit_sim2d_v2/teb_ws/install/setup.bash; set -u
export ROS_DOMAIN_ID=47 RMW_IMPLEMENTATION=rmw_cyclonedds_cpp CYCLONEDDS_URI=file://$B/cyclone_p47.xml
{
echo "=== celda $NOMBRE · $(date '+%F %T') · modo $MODO · mundo $MUNDO · mapa $MAPA · inflación $INFL · padding $PAD · ruido $RUIDO ($SIM_EXTRA) · n $N · ajustes: ${AJUSTES:-ninguno} ==="
python3 $B/gen_params.py --base $B/nav2_sim.yaml --teb $B/p_controller_server_volcado17sep.yaml --mapa $FN --inflacion $INFL --padding $PAD --controlador ${CONTROLADOR:-teb} --salida $B/params/${NOMBRE}_base.yaml
python3 $B/ajusta.py $B/params/${NOMBRE}_base.yaml $B/params/$NOMBRE.yaml ${AJUSTES:-}
PRIMERA=${1#*:}; bash $B/banco.sh arranca $MODO $FM $FN $B/params/$NOMBRE.yaml "${PRIMERA//,/ }" $NOMBRE
echo "--- parámetros vivos:"
echo "inflation_radius $(timeout 8 ros2 param get /robot/global_costmap/global_costmap inflation_layer.inflation_radius 2>&1 | tail -1) · padding global $(timeout 8 ros2 param get /robot/global_costmap/global_costmap footprint_padding 2>&1 | tail -1) · padding local $(timeout 8 ros2 param get /robot/local_costmap/local_costmap footprint_padding 2>&1 | tail -1) · FollowPath $(timeout 8 ros2 param get /robot/controller_server FollowPath.plugin 2>&1 | tail -1)"
for kv in ${AJUSTES:-}; do k=${kv%%=*}; nodo=${k%%.*}; par=${k#*.ros__parameters.}
  case $nodo in controller_server|planner_server|behavior_server|bt_navigator) echo "vivo $nodo $par: $(timeout 8 ros2 param get /robot/$nodo $par 2>&1 | tail -1)";; esac; done
( cd $B && timeout 40 python3 -c "
import rclpy, sys
from celda import Celda
rclpy.init(); c = Celda('$MODO'); c.gira(2); x, y, yaw = [float(v) for v in '$PRIMERA'.split(',')]; c.tele(x, y, yaw); c.limpia(); print('--- robot puesto en', c.verdad, 'AMCL', c.amcl); rclpy.shutdown()" 2>&1 | tail -1 )
echo "--- $(timeout 30 python3 $B/mira_local.py 12 2>&1 | tail -1)"
} > $C/$NOMBRE.arranque.txt 2>&1
if [ "${SONDA:-0}" = 1 ]; then nice -n 10 setsid nohup python3 $B/sonda_local.py $C/$NOMBRE.sonda.csv $PAD > $C/$NOMBRE.sonda.log 2>&1 < /dev/null & fi
META=$(python3 -c "import json,sys; print(json.dumps(dict(mundo='$MUNDO', mapa='$MAPA', inflacion=float('$INFL'), padding=float('$PAD'), ruido='$RUIDO', controlador='${CONTROLADOR:-teb}', ajustes='${AJUSTES:-}', objetivo='${OBJ:-B}')))")
INI=(); for i in "$@"; do INI+=(--inicio "$i"); done
nice -n 10 python3 $B/${CELDA_PY:-celda.py} --nombre $NOMBRE --modo $MODO --n $N --salida $C/$NOMBRE.jsonl --meta "$META" "${INI[@]}" >> $C/$NOMBRE.txt 2>&1
for p in $(pgrep -f "prep_20261124/banco/[s]onda_local.py"); do kill $p; done
{ echo "--- costmap global al acabar (mira_costmap.py):"; timeout 40 python3 $B/mira_costmap.py; bash $B/banco.sh para; echo "=== fin $(date '+%T') ==="; } >> $C/$NOMBRE.arranque.txt 2>&1
