#!/bin/bash
# Una celda del banco «verifica» (24-nov-2026). Derivado de corre_alt.sh (misma generación de parámetros con gen_alt.py,
# mismo banco.sh, mismo celda.py). Añade: VOLCADO=1 vuelca los parámetros VIVOS de los nodos; un registro independiente
# de la verdad (verdad_ver.py) durante toda la celda; EJECUTA=provoca corre provoca.py en lugar de celda.py.
#   bash corre_ver.sh NOMBRE dwb|dwbfp|rpp robot|vano INFLACION FACTOR PADDING N "etq:x,y,yaw" [...]
set -u
B=$HOME/summit_sesiones/prep_20261124_ajuste/verifica
NOMBRE=$1; CTRL=$2; MAPA=$3; INFL=$4; FACTOR=$5; PAD=$6; N=$7; shift 7
MODO=${MODO:-amcl}; RUIDO=${RUIDO:-real}; MUNDO=${MUNDO:-vano}; TOPE=${TOPE:-150}
ruta() { case $1 in /*) echo $1;; robot) echo $B/mapa_robot/rbk_2026_09_17_16_23_20.yaml;; vano) echo $B/mapa_fino/mapa_25mm_vano.yaml;; estrecho) echo $B/mapa_fino/mapa_25mm.yaml;; esac; }
FM=$(ruta $MUNDO); FN=$(ruta $MAPA); C=$B/corridas
[ -e $C/$NOMBRE.jsonl ] && { echo "ya existe $C/$NOMBRE.jsonl: no se pisa"; exit 1; }
case $RUIDO in real) export SIM_EXTRA="--ruido 0.005 --atipicos 0.03";; limpio) export SIM_EXTRA="--ruido 0.01";; *) export SIM_EXTRA="$RUIDO";; esac
set +u; source /opt/ros/humble/setup.bash; source $HOME/summit_sim2d_v2/teb_ws/install/setup.bash; set -u
export ROS_DOMAIN_ID=47 RMW_IMPLEMENTATION=rmw_cyclonedds_cpp CYCLONEDDS_URI=file://$B/cyclone_p47.xml BANCO_ID=ver47
PONS=(); for kv in ${PON:-}; do PONS+=(--pon "$kv"); done
{
echo "=== celda $NOMBRE · $(date '+%F %T') · controlador $CTRL · modo $MODO · mundo $MUNDO · mapa Nav2 $MAPA · inflación $INFL · factor $FACTOR · padding $PAD · ruido $RUIDO ($SIM_EXTRA) · n $N · pon: ${PON:-nada} ==="
python3 $B/gen_alt.py --base $B/nav2_sim.yaml --controlador $CTRL --mapa $FN --inflacion $INFL --factor $FACTOR --padding $PAD "${PONS[@]}" --salida $B/params/$NOMBRE.yaml || exit 2
PRIMERA=${1#*:}; bash $B/banco.sh arranca $MODO $FM $FN $B/params/$NOMBRE.yaml "${PRIMERA//,/ }" $NOMBRE
echo "--- parámetros vivos:"
echo "inflation_radius $(timeout 8 ros2 param get /robot/global_costmap/global_costmap inflation_layer.inflation_radius 2>&1 | tail -1) · cost_scaling $(timeout 8 ros2 param get /robot/global_costmap/global_costmap inflation_layer.cost_scaling_factor 2>&1 | tail -1) · padding global $(timeout 8 ros2 param get /robot/global_costmap/global_costmap footprint_padding 2>&1 | tail -1) · padding local $(timeout 8 ros2 param get /robot/local_costmap/local_costmap footprint_padding 2>&1 | tail -1)"
echo "FollowPath.plugin $(timeout 8 ros2 param get /robot/controller_server FollowPath.plugin 2>&1 | tail -1) · críticos $(timeout 8 ros2 param get /robot/controller_server FollowPath.critics 2>&1 | tail -1)"
echo "árbol $(timeout 8 ros2 param get /robot/bt_navigator default_nav_to_pose_bt_xml 2>&1 | tail -1) · mapa $(timeout 8 ros2 param get /robot/map_server yaml_filename 2>&1 | tail -1)"
if [ "${VOLCADO:-0}" = 1 ]; then V=$C/$NOMBRE.volcado; mkdir -p $V
  for n in controller_server bt_navigator planner_server behavior_server global_costmap/global_costmap local_costmap/local_costmap amcl velocity_smoother map_server smoother_server; do
    timeout 25 ros2 param dump /robot/$n > $V/$(echo $n | tr / _).yaml 2> $V/$(echo $n | tr / _).err; done
  echo "--- volcado de parámetros vivos en $V: $(ls $V/*.yaml | wc -l) ficheros, $(cat $V/*.yaml | wc -l) líneas"
fi
} > $C/$NOMBRE.arranque.txt 2>&1
nice -n 10 python3 $B/verdad_ver.py $C/$NOMBRE.verdad.jsonl > $C/$NOMBRE.verdad.log 2>&1 < /dev/null &
PV=$!; echo "registro independiente: PID $PV" >> $C/$NOMBRE.arranque.txt; sleep 2
if [ "${EJECUTA:-celda}" = provoca ]; then
  ( cd $B && nice -n 10 python3 $B/provoca.py "$@" > $C/$NOMBRE.jsonl 2> $C/$NOMBRE.txt )
else
  META=$(python3 -c "import json,sys; print(json.dumps(dict(mundo='$MUNDO', mapa='$MAPA', inflacion=float('$INFL'), factor=float('$FACTOR'), padding=float('$PAD'), ruido='$RUIDO', controlador='$CTRL', ajustes='${PON:-}', objetivo='B')))")
  INI=(); for i in "$@"; do INI+=(--inicio "$i"); done
  ( cd $B && nice -n 10 python3 $B/celda.py --nombre $NOMBRE --modo $MODO --n $N --tope $TOPE --salida $C/$NOMBRE.jsonl --meta "$META" "${INI[@]}" >> $C/$NOMBRE.txt 2>&1 )
fi
sleep 2; kill -INT $PV 2>/dev/null; sleep 1; kill $PV 2>/dev/null
{ echo "--- mensajes de Nav2 en la celda (recuento en log/$NOMBRE):"
  for m in "No valid trajectories" "Trajectory Hits Obstacle" "Failed to make progress" "failed to create plan" "Goal succeeded" "Goal failed" "Aborting handle"; do
    echo "   $(cat $B/log/$NOMBRE/*.log | grep -c "$m") · $m"; done
  bash $B/banco.sh para; echo "=== fin $(date '+%T') ==="; } >> $C/$NOMBRE.arranque.txt 2>&1
