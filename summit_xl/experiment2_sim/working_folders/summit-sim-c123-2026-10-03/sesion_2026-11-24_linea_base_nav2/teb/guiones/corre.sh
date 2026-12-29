#!/bin/bash
# Una celda de la búsqueda del ajuste «teb» (24-nov-2026). Derivado de prep_20261124/banco/corre_celda3.sh, más ligero.
#   [AJUSTES="clave=valor ..."] [MODO=amcl] [RUIDO=real] [MUNDO=vano] [OBJ="x,y,yaw"] [TOPE=150] [SONDA=1] \
#   bash corre.sh NOMBRE MAPA(robot|vano) INFLACION PADDING N "etq:x,y,yaw" [...]
# MUNDO: lo que traza el láser y contra lo que se choca (por defecto vano = mapa_25mm_vano).
# MAPA:  lo que usan map_server, AMCL y el costmap global · robot = rbk_2026_09_17_16_23_20 (5 cm, puerta 0,64) · vano = corregido.
# N intentos POR pose de salida. Un intento = teletransporte, pose inicial a AMCL, limpieza de costmaps, UN NavigateToPose.
set -u
B=$HOME/summit_sesiones/prep_20261124_ajuste/teb
NOMBRE=$1; MAPA=$2; INFL=$3; PAD=$4; N=$5; shift 5
MODO=${MODO:-amcl}; RUIDO=${RUIDO:-real}; MUNDO=${MUNDO:-vano}
ruta() { case $1 in /*) echo $1;; robot) echo $B/mapa_robot/rbk_2026_09_17_16_23_20.yaml;; vano) echo $B/mapa_fino/mapa_25mm_vano.yaml;; estrecho) echo $B/mapa_fino/mapa_25mm.yaml;; esac; }
FM=$(ruta $MUNDO); FN=$(ruta $MAPA); C=$B/corridas
[ -e $C/$NOMBRE.jsonl ] && { echo "ya existe $C/$NOMBRE.jsonl: no se pisa"; exit 1; }
case $RUIDO in real) export SIM_EXTRA="--ruido 0.005 --atipicos 0.03";; limpio) export SIM_EXTRA="--ruido 0.01";; *) export SIM_EXTRA="$RUIDO";; esac
set +u; source /opt/ros/humble/setup.bash; source $HOME/summit_sim2d_v2/teb_ws/install/setup.bash; set -u
export ROS_DOMAIN_ID=47 RMW_IMPLEMENTATION=rmw_cyclonedds_cpp CYCLONEDDS_URI=file://$B/cyclone_p47.xml BANCO_AJUSTE_MARCA=prep_20261124_ajuste/teb
{
echo "=== celda $NOMBRE · $(date '+%F %T %Z') · modo $MODO · mundo $MUNDO · mapa $MAPA · inflación $INFL · padding $PAD · ruido $RUIDO ($SIM_EXTRA) · n $N · objetivo ${OBJ:-B} · ajustes: ${AJUSTES:-ninguno} ==="
python3 $B/gen_params.py --base $B/nav2_sim.yaml --teb $B/p_controller_server_volcado17sep.yaml --mapa $FN --inflacion $INFL --padding $PAD --controlador teb --salida $B/params/${NOMBRE}_base.yaml
python3 $B/ajusta.py $B/params/${NOMBRE}_base.yaml $B/params/$NOMBRE.yaml ${AJUSTES:-}
PRIMERA=${1#*:}; bash $B/banco_teb.sh arranca $MODO $FM $FN $B/params/$NOMBRE.yaml "${PRIMERA//,/ }" $NOMBRE
echo "--- parámetros vivos: $(timeout 40 python3 $B/vivos.py 2>&1 | tail -1)"
} > $C/$NOMBRE.arranque.txt 2>&1
if [ "${SONDA:-0}" = 1 ]; then nice -n 10 setsid nohup python3 $B/sonda_local.py $C/$NOMBRE.sonda.csv $PAD > $C/$NOMBRE.sonda.log 2>&1 < /dev/null & fi
META=$(python3 -c "import json,sys; print(json.dumps(dict(mundo='$MUNDO', mapa='$MAPA', inflacion=float('$INFL'), padding=float('$PAD'), ruido='$RUIDO', controlador='teb', ajustes='${AJUSTES:-}', objetivo='${OBJ:-B}')))")
INI=(); for i in "$@"; do INI+=(--inicio "$i"); done
PY=celda.py; [ -n "${OBJ:-}" ] && PY=celda_obj.py
( cd $B && nice -n 10 python3 $B/$PY --nombre $NOMBRE --modo $MODO --n $N --tope ${TOPE:-150} --salida $C/$NOMBRE.jsonl --meta "$META" "${INI[@]}" ) >> $C/$NOMBRE.txt 2>&1
{ L=$B/log/$NOMBRE
  echo "--- mensajes de Nav2 en la celda: not_feasible $(grep -c 'not feasible' $L/controller_server.log) · patience $(grep -c 'patience exceeded' $L/controller_server.log) · sin_progreso $(grep -c 'Failed to make progress' $L/controller_server.log) · plan_fallido $(grep -c 'failed to create plan' $L/planner_server.log) · spin_colision $(grep -ci 'Collision Ahead - Exiting Spin' $L/behavior_server.log) · backup_colision $(grep -ci 'Collision Ahead - Exiting DriveOnHeading\|Collision Ahead - Exiting BackUp' $L/behavior_server.log) · spins $(grep -c 'Running spin' $L/behavior_server.log) · backups $(grep -c 'Running backup' $L/behavior_server.log)"
  bash $B/banco_teb.sh para; echo "=== fin $(date '+%T %Z') ==="; } >> $C/$NOMBRE.arranque.txt 2>&1
cat $C/$NOMBRE.txt | cut -c1-330
tail -3 $C/$NOMBRE.arranque.txt
