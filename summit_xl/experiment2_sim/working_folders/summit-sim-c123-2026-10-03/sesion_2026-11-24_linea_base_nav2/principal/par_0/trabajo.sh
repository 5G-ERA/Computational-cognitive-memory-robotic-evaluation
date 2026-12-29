#!/bin/bash
# Hilo principal, 24-nov-2026: parte 0 de 10 del barrido exploratorio de inflación del candidato E (DWB con huella entera,
# mapa del robot, padding 0,02, árbol de serie sin recuperaciones), 10 intentos por celda desde el centro a 0,80 m.
# Objetivo B o el punto de detrás de la puerta (marca vano_despues), según la lista. Dominio DDS 50.
B=$HOME/summit_sesiones/prep_20261124_ajuste/par_0; cd $B
BTD=/opt/ros/humble/share/nav2_bt_navigator/behavior_trees
export PON="bt_navigator/ros__parameters/default_nav_to_pose_bt_xml=$BTD/navigate_w_replanning_only_if_goal_is_updated.xml"
while read -r nombre r f obj <&3; do
  if [ "$obj" = B ]; then unset OBJ; else export OBJ="$obj"; fi
  bash corre_alt.sh "$nombre" dwbfp robot "$r" "$f" 0.02 10 "d08_L0_H0:1.7375,-3.475,-90" < /dev/null
done 3< lista.txt
date "+%F %T" > corridas/FIN
