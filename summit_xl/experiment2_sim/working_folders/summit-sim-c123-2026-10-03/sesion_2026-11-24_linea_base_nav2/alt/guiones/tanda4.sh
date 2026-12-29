#!/bin/bash
# Tanda 4 (24-nov-2026, alt). DWB + ObstacleFootprint, MAPA DEL ROBOT, padding 0,02, factor 4,0, AMCL, láser real, pose del
# guion, con el RADIO DE INFLACIÓN por debajo del radio inscrito de la huella (0,3265 m con padding 0,02): 0,25 m.
# Con el radio por debajo del inscrito, la capa de inflación del costmap global sólo prohíbe 0,25 m a cada lado.
#  d1: árbol nominal (con recuperaciones).
#  d2: árbol de serie que planifica UNA vez y no tiene recuperaciones (navigate_w_replanning_only_if_goal_is_updated.xml).
#  d3: árbol de serie que replanifica a 1 Hz y no tiene recuperaciones (navigate_w_replanning_time.xml).
B=$HOME/summit_sesiones/prep_20261124_ajuste/alt; cd $B
GUION="guion:1.83,-3.42,-89"
BTD=/opt/ros/humble/share/nav2_bt_navigator/behavior_trees
bash corre_alt.sh d1_dwbfp_robot_i025_nom dwbfp robot 0.25 4.0 0.02 5 "$GUION"
PON="bt_navigator/ros__parameters/default_nav_to_pose_bt_xml=$BTD/navigate_w_replanning_only_if_goal_is_updated.xml" bash corre_alt.sh d2_dwbfp_robot_i025_bt1plan dwbfp robot 0.25 4.0 0.02 5 "$GUION"
PON="bt_navigator/ros__parameters/default_nav_to_pose_bt_xml=$BTD/navigate_w_replanning_time.xml" bash corre_alt.sh d3_dwbfp_robot_i025_btreplan dwbfp robot 0.25 4.0 0.02 5 "$GUION"
echo "TANDA4 TERMINADA $(date '+%F %T')" > corridas/TANDA4_FIN
