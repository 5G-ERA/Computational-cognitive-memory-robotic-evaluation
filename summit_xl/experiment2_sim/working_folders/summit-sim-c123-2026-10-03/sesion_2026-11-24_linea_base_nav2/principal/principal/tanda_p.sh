#!/bin/bash
# Hilo principal, 24-nov-2026: repetición del candidato E de la búsqueda «alt» y barrido exploratorio de inflación (§6.3 del
# borrador de Renxi). Copia propia del banco en el dominio DDS 49 (los agentes usan el 47 y el 48). Candidato E: DWB con el
# crítico de la huella entera, mapa del robot, padding 0,02, árbol de serie que planifica una vez y no tiene recuperaciones.
B=$HOME/summit_sesiones/prep_20261124_ajuste/principal; cd $B
BTD=/opt/ros/humble/share/nav2_bt_navigator/behavior_trees
export PON="bt_navigator/ros__parameters/default_nav_to_pose_bt_xml=$BTD/navigate_w_replanning_only_if_goal_is_updated.xml"
C="d08_L0_H0:1.7375,-3.475,-90"
bash corre_alt.sh p1_E_centro_d08 dwbfp robot 0.25 4.0 0.02 10 "$C"
bash corre_alt.sh p2_E_transicion_d08 dwbfp robot 0.25 4.0 0.02 3 "d08_L+5_H0:1.7875,-3.475,-90" "d08_L-5_H0:1.6875,-3.475,-90" "d08_L+10_H0:1.8375,-3.475,-90" "d08_L-10_H0:1.6375,-3.475,-90" "d08_L0_H+8:1.7375,-3.475,-82" "d08_L0_H-8:1.7375,-3.475,-98" "d10_L0_H0:1.7375,-3.275,-90"
date "+%F %T" > corridas/TANDA_P1_FIN
for r in 0.15 0.20 0.30 0.35 0.25; do for f in 2 4 6 8 10; do
  [ "$r $f" = "0.25 4" ] && continue        # ya está en p1
  bash corre_alt.sh s_r${r/./}_f${f} dwbfp robot $r $f 0.02 10 "$C"
done; done
date "+%F %T" > corridas/TANDA_P2_FIN
