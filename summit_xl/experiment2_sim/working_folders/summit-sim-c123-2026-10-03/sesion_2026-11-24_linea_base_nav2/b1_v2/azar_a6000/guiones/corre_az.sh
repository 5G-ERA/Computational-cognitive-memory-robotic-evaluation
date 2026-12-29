#!/bin/bash
# Un trabajo del encargo «azar_a6000» (24-nov-2026) en la copia az___K__ (dominio __D__), DENTRO del contenedor:
#   bash corre_az.sh NOMBRE MODO RELOJ LISTA.jsonl      MODO = amcl | verdad · RELOJ = 0 (pared) o el ritmo del /clock
# Copia de b1_v1/guiones/corre_b1.sh: mismos parámetros (candidato v1, radio 0,15, factor 10), mismo generador, mismas
# opciones. Cambia: el modo de localización, el reloj (USE_SIM y --reloj) y el arnés (ensayo_az.py).
set -u
K=__K__; D=__D__
B=$HOME/summit_sesiones/prep_20261124_ajuste/az_$K
NOMBRE=$1; MODO=$2; RELOJ=$3; LISTA=$4; C=$B/corridas; R=0.15; F=10
set +u; source /opt/ros/humble/setup.bash; set -u
export ROS_DOMAIN_ID=$D RMW_IMPLEMENTATION=rmw_cyclonedds_cpp CYCLONEDDS_URI=file://$B/cyclone_p49.xml BANCO_ID=pral49
export SIM_EXTRA="${LASER:---ruido 0.005 --atipicos 0.03}"; ARN=""; echo "láser: $SIM_EXTRA" >&2
if [ "$RELOJ" != "0" ]; then export SIM_EXTRA="$SIM_EXTRA --reloj $RELOJ" USE_SIM=true; ARN="--reloj"; else export USE_SIM=false; fi
BTD=/opt/ros/humble/share/nav2_bt_navigator/behavior_trees
LC=local_costmap/local_costmap/ros__parameters
FM=$B/mapa_fino/mapa_25mm_vano.yaml; FN=$B/mapa_robot/rbk_2026_09_17_16_23_20.yaml
pg() { timeout 8 ros2 param get "$@" 2>&1 | tail -1; }
{
echo "=== $NOMBRE · $(date '+%F %T %Z') · banco az_$K dominio $D · modo $MODO · reloj $RELOJ · radio $R · factor $F · lista $LISTA · SIM_EXTRA $SIM_EXTRA"
python3 $B/gen_alt.py --base $B/nav2_sim.yaml --controlador dwbfp --mapa $FN --inflacion $R --factor $F --padding 0.02 \
  --pon "bt_navigator/ros__parameters/default_nav_to_pose_bt_xml=$BTD/navigate_w_replanning_time.xml" \
  --pon "$LC/top_laser_obstacle_layer/front_right_scan/inf_is_valid=false" --salida $B/params/$NOMBRE.yaml || exit 2
python3 - $B/params/$NOMBRE.yaml $B/params/$NOMBRE.canon.yaml <<'PY'
import sys, yaml
p = yaml.safe_load(open(sys.argv[1])); p["map_server"]["ros__parameters"]["yaml_filename"] = "mapa_robot/rbk_2026_09_17_16_23_20.yaml"
yaml.safe_dump(p, open(sys.argv[2], "w"), sort_keys=False, allow_unicode=True)
PY
SHA=$(sha256sum $B/params/$NOMBRE.canon.yaml | cut -c1-64); echo "sha256 de los parámetros (ruta del mapa canónica): $SHA"
[ "$SHA" = "2dd3222e0be0597d837719cd01a3bfb6ba19f35e75680307d6837366f38b15b1" ] || { echo "SHA DISTINTO: no se corre"; exit 3; }
POSE=$(python3 -c "import json; e=json.loads(open('$LISTA').readline()); print(1.7375+e['l'], -4.275+e['d'], -90+e['th'])")
bash $B/banco.sh arranca $MODO $FM $FN $B/params/$NOMBRE.yaml "$POSE" $NOMBRE
echo "--- vivos: radio $(pg /robot/global_costmap/global_costmap inflation_layer.inflation_radius) · factor $(pg /robot/global_costmap/global_costmap inflation_layer.cost_scaling_factor) · padding g $(pg /robot/global_costmap/global_costmap footprint_padding) l $(pg /robot/local_costmap/local_costmap footprint_padding)"
echo "--- vivos: inf_is_valid local $(pg /robot/local_costmap/local_costmap top_laser_obstacle_layer.front_right_scan.inf_is_valid) · árbol $(pg /robot/bt_navigator default_nav_to_pose_bt_xml) · FollowPath $(pg /robot/controller_server FollowPath.plugin) · críticos $(pg /robot/controller_server FollowPath.critics)"
echo "--- vivos: use_sim_time controller $(pg /robot/controller_server use_sim_time) · bt $(pg /robot/bt_navigator use_sim_time) · planner $(pg /robot/planner_server use_sim_time) · costmap l $(pg /robot/local_costmap/local_costmap use_sim_time) · amcl $(pg /robot/amcl use_sim_time)"
echo "--- nodos: $(timeout 8 ros2 node list 2>/dev/null | tr '\n' ' ')"
} > $C/$NOMBRE.arranque.txt 2>&1
( cd $B && nice -n 10 python3 $B/ensayo_az.py --lista $LISTA --salida $C/$NOMBRE.jsonl --trazas $C/$NOMBRE.trazas --b1 $SHA --config $NOMBRE $ARN >> $C/$NOMBRE.txt 2>&1 )
{ bash $B/banco.sh para; echo "=== fin $(date '+%F %T %Z')"; } >> $C/$NOMBRE.arranque.txt 2>&1
