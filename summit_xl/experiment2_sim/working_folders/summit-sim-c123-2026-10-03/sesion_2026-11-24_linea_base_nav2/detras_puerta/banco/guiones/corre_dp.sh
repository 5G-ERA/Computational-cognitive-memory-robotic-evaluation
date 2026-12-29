#!/bin/bash
# Un trabajo del encargo «banco · detrás de la puerta» (24-nov-2026) en la copia dp___K__ (dominio __D__):
#   bash corre_dp.sh NOMBRE MUNDO.yaml LISTA.jsonl
# Candidato B1 de hoy (= corre_alt.sh dwbfp robot 0.20 4.0 0.02 + PON con navigate_w_replanning_time.xml e inf_is_valid=false en el
# costmap LOCAL; mapa de Nav2 = el del robot). Mundo (lo que traza el láser y contra lo que se choca) = el que se pase. AMCL, láser
# «real» (sigma 5 mm, 3 % de atípicos) y el ruido de §6.3 del arnés b1v1 (ensayo.py). Arranca el banco, corre la lista y lo para.
set -u
K=__K__; D=__D__
B=$HOME/summit_sesiones/prep_20261124_ajuste/dp_$K
NOMBRE=$1; FM=$2; LISTA=$3; C=$B/corridas
set +u; source /opt/ros/humble/setup.bash; source $HOME/summit_sim2d_v2/teb_ws/install/setup.bash; set -u
export ROS_DOMAIN_ID=$D RMW_IMPLEMENTATION=rmw_cyclonedds_cpp CYCLONEDDS_URI=file://$B/cyclone_d$D.xml BANCO_ID=dp_$D
export SIM_EXTRA="--ruido 0.005 --atipicos 0.03"
BTD=/opt/ros/humble/share/nav2_bt_navigator/behavior_trees
LC=local_costmap/local_costmap/ros__parameters
FN=$B/mapa_robot/rbk_2026_09_17_16_23_20.yaml
pg() { timeout 8 ros2 param get "$@" 2>&1 | tail -1; }
{
echo "=== $NOMBRE · $(date '+%F %T') · banco dp_$K dominio $D · mundo $FM · lista $LISTA"
python3 $B/gen_alt.py --base $B/nav2_sim.yaml --controlador dwbfp --mapa $FN --inflacion 0.20 --factor 4.0 --padding 0.02 \
  --pon "bt_navigator/ros__parameters/default_nav_to_pose_bt_xml=$BTD/navigate_w_replanning_time.xml" \
  --pon "$LC/top_laser_obstacle_layer/front_right_scan/inf_is_valid=false" --salida $B/params/$NOMBRE.yaml || exit 2
POSE=$(python3 -c "import json; e=json.loads(open('$LISTA').readline()); print(1.7375+e['l'], -4.275+e['d'], -90+e['th'])")
bash $B/banco.sh arranca amcl $FM $FN $B/params/$NOMBRE.yaml "$POSE" $NOMBRE
echo "--- vivos: radio $(pg /robot/global_costmap/global_costmap inflation_layer.inflation_radius) · factor $(pg /robot/global_costmap/global_costmap inflation_layer.cost_scaling_factor) · padding g $(pg /robot/global_costmap/global_costmap footprint_padding) l $(pg /robot/local_costmap/local_costmap footprint_padding)"
echo "--- vivos: inf_is_valid local $(pg /robot/local_costmap/local_costmap top_laser_obstacle_layer.front_right_scan.inf_is_valid) · global $(pg /robot/global_costmap/global_costmap top_laser_obstacle_layer.front_right_scan.inf_is_valid) · árbol $(pg /robot/bt_navigator default_nav_to_pose_bt_xml) · FollowPath $(pg /robot/controller_server FollowPath.plugin) · críticos $(pg /robot/controller_server FollowPath.critics) · mapa $(pg /robot/map_server yaml_filename)"
} > $C/$NOMBRE.arranque.txt 2>&1
( cd $B && nice -n 10 python3 $B/ensayo.py --lista $LISTA --salida $C/$NOMBRE.jsonl --trazas $C/$NOMBRE.trazas --b1 candidato_r020 --config $NOMBRE >> $C/$NOMBRE.txt 2>&1 )
{ bash $B/banco.sh para; echo "=== fin $(date '+%T')"; } >> $C/$NOMBRE.arranque.txt 2>&1
