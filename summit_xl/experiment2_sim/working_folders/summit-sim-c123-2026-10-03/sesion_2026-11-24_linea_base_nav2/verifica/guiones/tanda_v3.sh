#!/bin/bash
# Tanda 3 de la verificación (24-nov-2026): 16 intentos más del candidato «E», orden barajado (semilla 2026112403):
# 4 desde el centro a 0,80 m, 4 desde el centro a 1,0 m, 4 con +0,05 m y 4 con -0,05 m de desvío lateral a 0,80 m.
B=$HOME/summit_sesiones/prep_20261124_ajuste/verifica; cd $B
while [ ! -f corridas/TANDA_V2_FIN ]; do sleep 3; done
BTD=/opt/ros/humble/share/nav2_bt_navigator/behavior_trees
export PON="bt_navigator/ros__parameters/default_nav_to_pose_bt_xml=$BTD/navigate_w_replanning_only_if_goal_is_updated.xml"
bash corre_ver.sh v3_E_16 dwbfp robot 0.25 4.0 0.02 1 "c080:1.7375,-3.475,-90" "Lm05:1.6875,-3.475,-90" "c080:1.7375,-3.475,-90" "c080:1.7375,-3.475,-90" "Lm05:1.6875,-3.475,-90" "c100:1.7375,-3.275,-90" "c100:1.7375,-3.275,-90" "Lp05:1.7875,-3.475,-90" "c080:1.7375,-3.475,-90" "Lp05:1.7875,-3.475,-90" "Lp05:1.7875,-3.475,-90" "c100:1.7375,-3.275,-90" "Lm05:1.6875,-3.475,-90" "Lp05:1.7875,-3.475,-90" "Lm05:1.6875,-3.475,-90" "c100:1.7375,-3.275,-90"
echo "TANDA_V3 TERMINADA $(date '+%F %T')" > corridas/TANDA_V3_FIN
