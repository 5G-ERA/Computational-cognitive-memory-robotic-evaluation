#!/bin/bash
# Un trabajo del encargo «verifica-b1v1» (copia de corre_b1.sh) (24-nov-2026) en la copia vb1___K__ (dominio __D__):
#   bash corre_b1.sh NOMBRE RADIO FACTOR LISTA.jsonl
# Genera los parámetros (candidato: DWB + ObstacleFootprint, mapa del robot, padding 0,02, árbol de serie que replanifica
# cada segundo, inf_is_valid false en la capa de obstáculos del costmap LOCAL; radio y factor los del trabajo), arranca el
# banco con AMCL y el láser «real», corre ensayo.py sobre la lista y para el banco.
set -u
K=__K__; D=__D__
B=$HOME/summit_sesiones/prep_20261124_ajuste/vb1_$K
NOMBRE=$1; R=$2; F=$3; LISTA=$4; C=$B/corridas
set +u; source /opt/ros/humble/setup.bash; source $HOME/summit_sim2d_v2/teb_ws/install/setup.bash; set -u
export ROS_DOMAIN_ID=$D RMW_IMPLEMENTATION=rmw_cyclonedds_cpp CYCLONEDDS_URI=file://$B/cyclone_v$D.xml BANCO_ID=vb1_$D
export SIM_EXTRA="--ruido 0.005 --atipicos 0.03"
BTD=/opt/ros/humble/share/nav2_bt_navigator/behavior_trees
LC=local_costmap/local_costmap/ros__parameters
FM=$B/mapa_fino/mapa_25mm_vano.yaml; FN=$B/mapa_robot/rbk_2026_09_17_16_23_20.yaml
pg() { timeout 8 ros2 param get "$@" 2>&1 | tail -1; }
{
echo "=== $NOMBRE · $(date '+%F %T') · banco vb1_$K dominio $D · radio $R · factor $F · lista $LISTA"
python3 $B/gen_alt.py --base $B/nav2_sim.yaml --controlador dwbfp --mapa $FN --inflacion $R --factor $F --padding 0.02 \
  --pon "bt_navigator/ros__parameters/default_nav_to_pose_bt_xml=$BTD/navigate_w_replanning_time.xml" \
  --pon "$LC/top_laser_obstacle_layer/front_right_scan/inf_is_valid=false" --salida $B/params/$NOMBRE.yaml || exit 2
python3 - $B/params/$NOMBRE.yaml $B/params/$NOMBRE.canon.yaml <<'PY'
import sys, yaml
p = yaml.safe_load(open(sys.argv[1])); p["map_server"]["ros__parameters"]["yaml_filename"] = "mapa_robot/rbk_2026_09_17_16_23_20.yaml"
yaml.safe_dump(p, open(sys.argv[2], "w"), sort_keys=False, allow_unicode=True)
PY
SHA=$(sha256sum $B/params/$NOMBRE.canon.yaml | cut -c1-64); echo "sha256 de los parámetros (ruta del mapa canónica): $SHA"
POSE=$(python3 -c "import json; e=json.loads(open('$LISTA').readline()); print(1.7375+e['l'], -4.275+e['d'], -90+e['th'])")
bash $B/banco.sh arranca amcl $FM $FN $B/params/$NOMBRE.yaml "$POSE" $NOMBRE
echo "--- vivos: radio $(pg /robot/global_costmap/global_costmap inflation_layer.inflation_radius) · factor $(pg /robot/global_costmap/global_costmap inflation_layer.cost_scaling_factor) · padding g $(pg /robot/global_costmap/global_costmap footprint_padding) l $(pg /robot/local_costmap/local_costmap footprint_padding)"
echo "--- vivos: inf_is_valid local $(pg /robot/local_costmap/local_costmap top_laser_obstacle_layer.front_right_scan.inf_is_valid) · global $(pg /robot/global_costmap/global_costmap top_laser_obstacle_layer.front_right_scan.inf_is_valid) · árbol $(pg /robot/bt_navigator default_nav_to_pose_bt_xml) · FollowPath $(pg /robot/controller_server FollowPath.plugin) · críticos $(pg /robot/controller_server FollowPath.critics)"
} > $C/$NOMBRE.arranque.txt 2>&1
mkdir -p $C/$NOMBRE.volcado
for N in /robot/controller_server /robot/planner_server /robot/global_costmap/global_costmap /robot/local_costmap/local_costmap /robot/bt_navigator /robot/velocity_smoother /robot/amcl /robot/behavior_server; do
  timeout 25 ros2 param dump $N > $C/$NOMBRE.volcado/$(echo $N | tr / _).yaml 2>&1; done
( cd $B && nice -n 10 python3 $B/ensayo.py --lista $LISTA --salida $C/$NOMBRE.jsonl --trazas $C/$NOMBRE.trazas --b1 $SHA --config $NOMBRE >> $C/$NOMBRE.txt 2>&1 )
{ bash $B/banco.sh para; echo "=== fin $(date '+%T')"; } >> $C/$NOMBRE.arranque.txt 2>&1
