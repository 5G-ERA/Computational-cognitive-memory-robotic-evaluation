#!/bin/bash
# Revisor «verifica-B»:  [VIVO=1] [OBJ=x,y,yaw] bash lanza_v.sh K NOMBRE N elegido|control ["etq:x,y,yaw" ...]
# elegido = candidato + inf_is_valid false en el costmap LOCAL + árbol navigate_w_replanning_time.xml · control = candidato tal cual.
# Radio 0,20, factor 4, padding 0,02, DWB + ObstacleFootprint, mapa del robot, AMCL, láser «real».
set -u
K=$1; NOMBRE=$2; N=$3; AJ=$4; shift 4
T=$HOME/summit_sesiones/prep_20261124_ajuste/verB_$K
BTD=/opt/ros/humble/share/nav2_bt_navigator/behavior_trees
LC=local_costmap/local_costmap/ros__parameters
case $AJ in
  elegido) export PON="bt_navigator/ros__parameters/default_nav_to_pose_bt_xml=$BTD/navigate_w_replanning_time.xml $LC/top_laser_obstacle_layer/front_right_scan/inf_is_valid=false";;
  control) export PON="bt_navigator/ros__parameters/default_nav_to_pose_bt_xml=$BTD/navigate_w_replanning_only_if_goal_is_updated.xml";;
  *) echo "elegido|control"; exit 1;;
esac
[ $# -eq 0 ] && set -- "c08:1.7375,-3.475,-90"
cd $T && bash corre_alt.sh $NOMBRE dwbfp robot 0.20 4.0 0.02 $N "$@" < /dev/null
