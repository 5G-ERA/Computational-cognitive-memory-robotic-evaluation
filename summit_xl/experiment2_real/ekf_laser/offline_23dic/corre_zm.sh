#!/bin/bash
# 22-dic-2026 · una corrida del banco ekf_1:  bash corre_ekf.sh NOMBRE hoy|sombra|activo LISTA.jsonl|- "OBJ" TOPE_S
#   hoy    = sin filtro, AMCL sobre robot_odom (lo del robot ahora)
#   sombra = filtro arrancado sin publicar TF, AMCL sobre robot_odom (fase «instala» del kit)
#   activo = filtro publicando robot_odom_ekf -> robot_odom y AMCL sobre robot_odom_ekf (fase «activa»)
#   activo_sinctl = activo SIN el término de control (lo que pasaría si el filtro del robot, 3.5.2, no entiende la orden sellada)
# LISTA «-» = sólo arrancar, mirar y parar. TRAS=guion.sh se ejecuta tras los ensayos y antes de parar.
set -u
B=$HOME/summit_sesiones/prep_20261124_ajuste/ekf_1; D=201; COPIA=ekf_1; G=$HOME/summit_sesiones/prep_20261124_ajuste/ll_guiones
NOMBRE=$1; MODO=$2; LISTA=$3; OBJ=${4:-}; TOPE_S=${5:-120}; C=$B/corridas
case $MODO in hoy) EKF=no; PARAMS=$B/params_hoy.yaml;; sombra) EKF=sombra; PARAMS=$B/params_hoy.yaml;; activo) EKF=activo; PARAMS=$B/params_ekf.yaml;; activo_sinctl) EKF=activo; PARAMS=$B/params_ekf.yaml; export ARGS_BANCO="-p use_control:=false";; *) echo "modo?"; exit 2;; esac
[ -n "${PARAMS_ZM:-}" ] && PARAMS=$PARAMS_ZM
set +u; source /opt/ros/humble/setup.bash; [ -f $HOME/summit_sim2d_v2/teb_ws/install/setup.bash ] && source $HOME/summit_sim2d_v2/teb_ws/install/setup.bash; set -u
export ROS_DOMAIN_ID=$D RMW_IMPLEMENTATION=rmw_cyclonedds_cpp CYCLONEDDS_URI=file://$B/cyclone_b$D.xml BANCO_ID=$COPIA
export SIM_PY=sim2d_zm.py SIM_EXTRA="--ruido 0.005 --atipicos 0.03 --odom-rumbo-imu --imu 100 --orden-sellada ${SIM_MAS:-}" SINC=${SINC:-1}
export ROS_LOG_DIR=$B/ros_log/$NOMBRE EKF_MODO=$EKF
mkdir -p $C $ROS_LOG_DIR
FM=$B/mapa_fino/mapa_25mm_vano.yaml; FN=$B/mapa_robot/rbk_2026_09_17_16_23_20.yaml
pg() { timeout 8 ros2 param get "$@" 2>&1 | tail -1; }
SHA=$(sha256sum $PARAMS | cut -c1-64)
{
echo "=== $NOMBRE · $(date '+%F %T %Z') · banco $COPIA dominio $D · modo $MODO · lista $LISTA · OBJ «$OBJ» · TOPE_S $TOPE_S · SIM_EXTRA «$SIM_EXTRA»"
echo "parámetros $(basename $PARAMS) sha256 ${SHA:0:16}"
if [ "$LISTA" = "-" ]; then POSE="-0.019 0.018 -1.5"; else POSE=$(python3 -c "import json; e=json.loads(open('$LISTA').readline()); print(1.7375+e['l'], -4.275+e['d'], -90+e['th'])"); fi
bash $B/banco.sh arranca amcl $FM $FN $PARAMS "$POSE" $NOMBRE
echo "--- vivos: amcl odom_frame_id $(pg /robot/amcl odom_frame_id) · llegada xy $(pg /robot/controller_server general_goal_checker.xy_goal_tolerance)"
grep -h -E "sim2d_(ekf|zm):" $B/log/$NOMBRE/sim2d.log | cut -c1-200
echo "--- padres en /tf (4 s):"; nice -n 10 python3 $B/padres_tf.py 4 2>&1 | tail -n 4
echo "--- $(nice -n 10 python3 $B/lee_estado.py 3 2>&1 | tail -n 1)"
} > $C/$NOMBRE.arranque.txt 2>&1
if [ "$LISTA" != "-" ]; then
  ( cd $B && OBJ="$OBJ" TOPE_S="$TOPE_S" nice -n 10 python3 $B/ensayo_llegada_zm.py --lista $LISTA --salida $C/$NOMBRE.jsonl --trazas $C/$NOMBRE.trazas --b1 $SHA --config $NOMBRE >> $C/$NOMBRE.txt 2>&1 )
fi
{
echo "--- tras los ensayos: $(nice -n 10 python3 $B/lee_estado.py 3 2>&1 | tail -n 1)"
echo "--- filtro: $(grep -c -i -E 'error|fatal' $B/log/$NOMBRE/ekf_laser.log 2>/dev/null) líneas con error en su log · $(grep -h 'rf2o' $B/log/$NOMBRE/ekf_laser.log 2>/dev/null | tail -n 1 | cut -c1-200)"
[ -n "${TRAS:-}" ] && bash $B/$TRAS $NOMBRE
bash $B/banco.sh para; echo "=== fin $(date '+%F %T %Z')"
} >> $C/$NOMBRE.arranque.txt 2>&1
