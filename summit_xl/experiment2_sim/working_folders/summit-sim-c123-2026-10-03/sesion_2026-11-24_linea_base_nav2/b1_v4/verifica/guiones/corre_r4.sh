#!/bin/bash
# Revisor B1 v4 (25-nov-2026), copia de corre_v2.sh (sólo rutas y VOLCADO=1) · un trabajo en la copia __COPIA__ (dominio __D__). En gpuedge en el anfitrión; en la A6000 DENTRO
# del contenedor (HOME=/tmp/h, la carpeta del banco montada en $HOME/summit_sesiones).
#   bash corre_v2.sh NOMBRE CAND LISTA.jsonl          (CAND = id del MANIFIESTO: v1, A1, …, P6)
#   VALIDA=1 bash corre_v2.sh NOMBRE CAND LISTA.jsonl (sólo arranque + consulta de plan; no es un ensayo)
# Copia de b1_v1/guiones/corre_b1.sh. Cambios: los parámetros ya no se generan aquí: se usa el yaml del candidato tal
# cual (derivado por deriva_r1.py del canónico de v1) y se comprueba su sha256 contra el MANIFIESTO; la ruta del mapa la
# fija banco.sh por línea de órdenes (-p yaml_filename), como antes. Arnés: ensayo_v2.py (sincronía del ruido, SINC=1).
# Reloj de pared y use_sim_time false, como b1v1 y como el robot. Mismo ruido del láser («real»).
set -u
K=__K__; D=__D__; COPIA=__COPIA__
A=$HOME/summit_sesiones/prep_20261124_ajuste; B=$A/$COPIA; G=$A/r4_guiones
NOMBRE=$1; CAND=$2; LISTA=$3; C=$B/corridas; PARAMS=$G/params/$CAND.yaml
set +u; source /opt/ros/humble/setup.bash; [ -f $HOME/summit_sim2d_v2/teb_ws/install/setup.bash ] && source $HOME/summit_sim2d_v2/teb_ws/install/setup.bash; set -u
export ROS_DOMAIN_ID=$D RMW_IMPLEMENTATION=rmw_cyclonedds_cpp CYCLONEDDS_URI=file://$B/cyclone_b$D.xml BANCO_ID=$COPIA
export SIM_EXTRA="--ruido 0.005 --atipicos 0.03" SINC=${SINC:-1}
FM=$B/mapa_fino/mapa_25mm_vano.yaml; FN=$B/mapa_robot/rbk_2026_09_17_16_23_20.yaml
pg() { timeout 8 ros2 param get "$@" 2>&1 | tail -1; }
GCM=/robot/global_costmap/global_costmap; LCM=/robot/local_costmap/local_costmap; CTL=/robot/controller_server
{
echo "=== $NOMBRE · $(date '+%F %T %Z') · banco $COPIA dominio $D · candidato $CAND · lista $LISTA · SINC $SINC · VALIDA ${VALIDA:-0}"
SHA=$(sha256sum $PARAMS | cut -c1-64)
ESP=$(python3 -c "import json; print({m['id']: m['sha256'] for m in json.load(open('$G/params/MANIFIESTO.json'))}.get('$CAND', 'NINGUNO'))")
echo "sha256 de los parámetros: $SHA · esperado (MANIFIESTO): $ESP"
[ "$SHA" = "$ESP" ] || { echo "SHA DISTINTO: no se corre"; exit 3; }
POSE=$(python3 -c "import json; e=json.loads(open('$LISTA').readline()); print(1.7375+e['l'], -4.275+e['d'], -90+e['th'])")
bash $B/banco.sh arranca amcl $FM $FN $PARAMS "$POSE" $NOMBRE
echo "--- vivos: radio $(pg $GCM inflation_layer.inflation_radius) · factor $(pg $GCM inflation_layer.cost_scaling_factor) · padding g $(pg $GCM footprint_padding) l $(pg $LCM footprint_padding) · capas g $(pg $GCM plugins) · l $(pg $LCM plugins)"
echo "--- vivos: persistencia l $(pg $LCM top_laser_obstacle_layer.front_right_scan.observation_persistence) · g $(pg $GCM obstacle_layer.top_laser_scan.observation_persistence) · inf_is_valid l $(pg $LCM top_laser_obstacle_layer.front_right_scan.inf_is_valid)"
echo "--- vivos: árbol $(pg /robot/bt_navigator default_nav_to_pose_bt_xml) · planificador $(pg /robot/planner_server GridBased.plugin) · FollowPath $(pg $CTL FollowPath.plugin) · críticos $(pg $CTL FollowPath.critics)"
echo "--- vivos: failure_tolerance $(pg $CTL failure_tolerance) · progreso $(pg $CTL progress_checker.required_movement_radius) m en $(pg $CTL progress_checker.movement_time_allowance) s · use_sim_time controller $(pg $CTL use_sim_time)"
} > $C/$NOMBRE.arranque.txt 2>&1 || { echo "=== no arrancó: ver $C/$NOMBRE.arranque.txt"; exit 3; }
if [ "${VOLCADO:-0}" = "1" ]; then
  # sólo arranque + volcado de parámetros vivos de todos los nodos de /robot (como corre_r3.sh); ningún ensayo
  mkdir -p $C/$NOMBRE.volcado
  for n in $(timeout 15 ros2 node list 2>/dev/null | grep '^/robot/' | grep -v -e transform_listener -e _rclcpp_node -e lifecycle_manager); do
    timeout 20 ros2 param dump $n > $C/$NOMBRE.volcado/$(echo ${n#/robot/} | tr / _).yaml 2> /dev/null
  done
  echo "--- volcado: $(ls $C/$NOMBRE.volcado | wc -l) nodos" >> $C/$NOMBRE.arranque.txt
elif [ "${VALIDA:-0}" = "1" ]; then
  ( cd $B && nice -n 10 python3 $B/valida_v2.py --lista $LISTA --salida $C/$NOMBRE.valida.jsonl --config $NOMBRE >> $C/$NOMBRE.txt 2>&1 )
else
  ( cd $B && nice -n 10 python3 $B/ensayo_v2.py --lista $LISTA --salida $C/$NOMBRE.jsonl --trazas $C/$NOMBRE.trazas --b1 $SHA --config $NOMBRE >> $C/$NOMBRE.txt 2>&1 )
fi
{ bash $B/banco.sh para; echo "=== fin $(date '+%F %T %Z')"; } >> $C/$NOMBRE.arranque.txt 2>&1
