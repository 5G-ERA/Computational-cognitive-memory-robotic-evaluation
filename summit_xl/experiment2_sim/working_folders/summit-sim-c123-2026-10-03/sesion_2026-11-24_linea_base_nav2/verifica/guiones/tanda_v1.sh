#!/bin/bash
# Tanda 1 de la verificación (24-nov-2026): candidato «E» tal como lo lanzó la tanda 5 de alt (mismos argumentos de
# gen_alt.py), 24 intentos en orden barajado (semilla 20261124), un intento por entrada. Con volcado de parámetros vivos.
B=$HOME/summit_sesiones/prep_20261124_ajuste/verifica; cd $B
BTD=/opt/ros/humble/share/nav2_bt_navigator/behavior_trees
export PON="bt_navigator/ros__parameters/default_nav_to_pose_bt_xml=$BTD/navigate_w_replanning_only_if_goal_is_updated.xml"
VOLCADO=1 bash corre_ver.sh v1_E_24 dwbfp robot 0.25 4.0 0.02 1 "Lm10:1.6375,-3.475,-90" "Lp10:1.8375,-3.475,-90" "c080:1.7375,-3.475,-90" "c080:1.7375,-3.475,-90" "c100:1.7375,-3.275,-90" "Lp10:1.8375,-3.475,-90" "c100:1.7375,-3.275,-90" "Lp05:1.7875,-3.475,-90" "c100:1.7375,-3.275,-90" "Lm15:1.5875,-3.475,-90" "Lp15:1.8875,-3.475,-90" "c080:1.7375,-3.475,-90" "c100:1.7375,-3.275,-90" "Lp05:1.7875,-3.475,-90" "c080:1.7375,-3.475,-90" "Lm10:1.6375,-3.475,-90" "Lm15:1.5875,-3.475,-90" "Lm05:1.6875,-3.475,-90" "Lm05:1.6875,-3.475,-90" "c080:1.7375,-3.475,-90" "c080:1.7375,-3.475,-90" "c080:1.7375,-3.475,-90" "Lp15:1.8875,-3.475,-90" "c080:1.7375,-3.475,-90"
echo "TANDA_V1 TERMINADA $(date '+%F %T')" > corridas/TANDA_V1_FIN
