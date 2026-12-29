#!/bin/bash
# Diagnóstico b1_v4 de la parada de A1 (25-nov-2026) · copia de b1_v3/verifica/guiones/corre_r3.sh con TRES cambios:
# guiones en d4_guiones, manifiesto MANIFIESTO_V4.json (A1 con el mismo sha + los arreglos exploratorios) y ensayo_v4.py
# (ensayo_v2.py + trazas). Ruido del láser del banco, SINC=1. TRAZA_EVAL=1 por defecto (evaluación de DWB).
#   bash corre_v4.sh NOMBRE CAND LISTA.jsonl
set -u
K=__K__; D=__D__; COPIA=__COPIA__
A=$HOME/summit_sesiones/prep_20261124_ajuste; B=$A/$COPIA; G=$A/d4_guiones
NOMBRE=$1; CAND=$2; LISTA=$3; C=$B/corridas; PARAMS=$G/params/$CAND.yaml; MODO=amcl
# b1_v4: un candidato acabado en V corre los MISMOS parámetros en modo verdad (sin AMCL; el simulador da map->odom exacto)
case "$CAND" in *V) MODO=verdad; CAND=${CAND%V}; PARAMS=$G/params/$CAND.yaml;; esac
set +u; source /opt/ros/humble/setup.bash; [ -f $HOME/summit_sim2d_v2/teb_ws/install/setup.bash ] && source $HOME/summit_sim2d_v2/teb_ws/install/setup.bash; set -u
export ROS_DOMAIN_ID=$D RMW_IMPLEMENTATION=rmw_cyclonedds_cpp CYCLONEDDS_URI=file://$B/cyclone_b$D.xml BANCO_ID=$COPIA
export SIM_EXTRA="--ruido 0.005 --atipicos 0.03" SINC=${SINC:-1}
FM=$B/mapa_fino/mapa_25mm_vano.yaml; FN=$B/mapa_robot/rbk_2026_09_17_16_23_20.yaml
pg() { timeout 8 ros2 param get "$@" 2>&1 | tail -1; }
GCM=/robot/global_costmap/global_costmap; LCM=/robot/local_costmap/local_costmap; CTL=/robot/controller_server
{
echo "=== $NOMBRE · $(date '+%F %T %Z') · banco $COPIA dominio $D · candidato $CAND · lista $LISTA · SINC $SINC · TRAZA_EVAL ${TRAZA_EVAL:-1} · SIM_EXTRA $SIM_EXTRA"
SHA=$(sha256sum $PARAMS | cut -c1-64)
ESP=$(python3 -c "import json; print({m['id']: m['sha256'] for m in json.load(open('$G/params/MANIFIESTO_V4.json'))}.get('$CAND', 'NINGUNO'))")
echo "sha256 de los parámetros: $SHA · esperado (MANIFIESTO_V4): $ESP"
[ "$SHA" = "$ESP" ] || { echo "SHA DISTINTO: no se corre"; exit 3; }
echo "sha256 mundo: $(sha256sum $B/mapa_fino/mapa_25mm_vano.png | cut -c1-64)"
POSE=$(python3 -c "import json; e=json.loads(open('$LISTA').readline()); print(1.7375+e['l'], -4.275+e['d'], -90+e['th'])")
bash $B/banco.sh arranca $MODO $FM $FN $PARAMS "$POSE" $NOMBRE; echo "modo de localización: $MODO"
echo "--- vivos: radio $(pg $GCM inflation_layer.inflation_radius) · factor $(pg $GCM inflation_layer.cost_scaling_factor) · padding g $(pg $GCM footprint_padding) l $(pg $LCM footprint_padding) · capas g $(pg $GCM plugins) · l $(pg $LCM plugins)"
echo "--- vivos: persistencia l $(pg $LCM top_laser_obstacle_layer.front_right_scan.observation_persistence) · g $(pg $GCM obstacle_layer.top_laser_scan.observation_persistence) · inf_is_valid l $(pg $LCM top_laser_obstacle_layer.front_right_scan.inf_is_valid)"
echo "--- vivos: árbol $(pg /robot/bt_navigator default_nav_to_pose_bt_xml) · planificador $(pg /robot/planner_server GridBased.plugin) · FollowPath $(pg $CTL FollowPath.plugin) · críticos $(pg $CTL FollowPath.critics)"
echo "--- vivos: failure_tolerance $(pg $CTL failure_tolerance) · progreso $(pg $CTL progress_checker.required_movement_radius) m en $(pg $CTL progress_checker.movement_time_allowance) s · use_sim_time controller $(pg $CTL use_sim_time)"
mkdir -p $C/$NOMBRE.volcado
for n in $(timeout 15 ros2 node list 2>/dev/null | grep '^/robot/' | grep -v -e transform_listener -e _rclcpp_node -e lifecycle_manager); do
  timeout 20 ros2 param dump $n > $C/$NOMBRE.volcado/$(echo ${n#/robot/} | tr / _).yaml 2> /dev/null
done
echo "--- volcado: $(ls $C/$NOMBRE.volcado | wc -l) nodos"
} > $C/$NOMBRE.arranque.txt 2>&1 || { echo "=== no arrancó: ver $C/$NOMBRE.arranque.txt"; exit 3; }
( cd $B && nice -n 10 python3 $B/ensayo_v4.py --lista $LISTA --salida $C/$NOMBRE.jsonl --trazas $C/$NOMBRE.trazas --b1 $SHA --config $NOMBRE >> $C/$NOMBRE.txt 2>&1 )
{ bash $B/banco.sh para; echo "=== fin $(date '+%F %T %Z')"; } >> $C/$NOMBRE.arranque.txt 2>&1
