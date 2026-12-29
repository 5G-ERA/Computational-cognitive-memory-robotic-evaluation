#!/bin/bash
# Tanda 5 (24-nov-2026, alt). Espera a la 4. El candidato «E»: DWB + ObstacleFootprint, MAPA DEL ROBOT, inflación 0,25,
# factor 4,0, padding 0,02, árbol de serie que planifica una vez y no tiene recuperaciones
# (navigate_w_replanning_only_if_goal_is_updated.xml). AMCL, láser real.
#  e1: 7 intentos más desde la pose del guion (con los 5 de d2 son 12).
#  e2: rejilla de poses de salida, 2 intentos por pose: a 1,0 m del plano (y -3,275), lateral L -15/0/+15 cm respecto al
#      eje del hueco (x 1,7375) y rumbo H -15/0/+15 grados respecto a la normal (-90); más L0 H0 a 0,8 m y a 1,3 m.
B=$HOME/summit_sesiones/prep_20261124_ajuste/alt; cd $B
while [ ! -f corridas/TANDA4_FIN ]; do sleep 3; done
GUION="guion:1.83,-3.42,-89"
BTD=/opt/ros/humble/share/nav2_bt_navigator/behavior_trees
export PON="bt_navigator/ros__parameters/default_nav_to_pose_bt_xml=$BTD/navigate_w_replanning_only_if_goal_is_updated.xml"
bash corre_alt.sh e1_dwbfp_robot_i025_bt1plan_guion dwbfp robot 0.25 4.0 0.02 7 "$GUION"
bash corre_alt.sh e2_dwbfp_robot_i025_bt1plan_rejilla dwbfp robot 0.25 4.0 0.02 2 \
  "d10_L0_H0:1.7375,-3.275,-90" "d10_L+15_H0:1.8875,-3.275,-90" "d10_L-15_H0:1.5875,-3.275,-90" \
  "d10_L0_H+15:1.7375,-3.275,-75" "d10_L0_H-15:1.7375,-3.275,-105" \
  "d10_L+15_H+15:1.8875,-3.275,-75" "d10_L+15_H-15:1.8875,-3.275,-105" "d10_L-15_H+15:1.5875,-3.275,-75" "d10_L-15_H-15:1.5875,-3.275,-105" \
  "d08_L0_H0:1.7375,-3.475,-90" "d13_L0_H0:1.7375,-2.975,-90"
echo "TANDA5 TERMINADA $(date '+%F %T')" > corridas/TANDA5_FIN
