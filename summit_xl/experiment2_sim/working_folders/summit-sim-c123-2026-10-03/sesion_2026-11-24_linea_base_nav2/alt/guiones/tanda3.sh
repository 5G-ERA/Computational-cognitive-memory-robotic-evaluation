#!/bin/bash
# Tanda 3 (24-nov-2026, alt). DWB + ObstacleFootprint, padding 0,02, inflación 1,5, factor 4,0, AMCL, láser real, pose del guion.
#  c1: mapa CORREGIDO (vano a la cinta) y el árbol de comportamiento nominal (con recuperaciones).
#  c2: mapa corregido y el árbol de serie SIN recuperaciones (navigate_w_replanning_time.xml): un fallo = ABORTED en el sitio.
#  c3: mapa del robot y el árbol sin recuperaciones.
B=$HOME/summit_sesiones/prep_20261124_ajuste/alt; cd $B
GUION="guion:1.83,-3.42,-89"
BT="bt_navigator/ros__parameters/default_nav_to_pose_bt_xml=/opt/ros/humble/share/nav2_bt_navigator/behavior_trees/navigate_w_replanning_time.xml"
bash corre_alt.sh c1_dwbfp_vano_nom dwbfp vano 1.5 4.0 0.02 5 "$GUION"
PON="$BT" bash corre_alt.sh c2_dwbfp_vano_btsinrec dwbfp vano 1.5 4.0 0.02 5 "$GUION"
PON="$BT" bash corre_alt.sh c3_dwbfp_robot_btsinrec dwbfp robot 1.5 4.0 0.02 4 "$GUION"
echo "TANDA3 TERMINADA $(date '+%F %T')" > corridas/TANDA3_FIN
