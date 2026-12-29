#!/bin/bash
# Una celda del encargo «objetivo-B» en la copia objB_K (24-nov-2026).
#   [EXTRA="pon pon"] [R=0.20] [F=4.0] [BTX=arbol.xml] [REG=eval] [FIN_CRUCE=1] [OBJ=x,y,yaw] bash lanza.sh K NOMBRE N ["etq:x,y,yaw" ...]
# Candidato de partida: DWB + ObstacleFootprint, mapa del robot, padding 0,02, árbol que planifica una vez. Salida por defecto:
# el centro a 0,80 m (1,7375 -3,475 -90°).
set -u
K=$1; NOMBRE=$2; N=$3; shift 3
T=$HOME/summit_sesiones/prep_20261124_ajuste/objB_$K
BTD=/opt/ros/humble/share/nav2_bt_navigator/behavior_trees
export PON="bt_navigator/ros__parameters/default_nav_to_pose_bt_xml=$BTD/${BTX:-navigate_w_replanning_only_if_goal_is_updated.xml} ${EXTRA:-}"
[ $# -eq 0 ] && set -- "d08_L0_H0:1.7375,-3.475,-90"
cd $T && bash corre_alt.sh $NOMBRE dwbfp robot ${R:-0.20} ${F:-4.0} 0.02 $N "$@" < /dev/null
