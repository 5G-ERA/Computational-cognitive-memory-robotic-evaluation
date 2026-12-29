#!/bin/bash
# Hilo principal, 24-nov-2026: parte 0 de 10 del barrido piloto de posiciones (borrador de Renxi, §6.4), exploratorio.
# Candidato: DWB con la huella entera, mapa del robot, padding 0,02, factor 4, árbol de serie sin recuperaciones; radio de
# inflación 0,15 o 0,25 m. Objetivo: la marca de detrás de la puerta (vano_despues). Por celda: distancia al plano y rumbo
# fijos, siete desvíos laterales (0, ±0,05, ±0,10, ±0,15 m), 3 intentos por pose. Plano de la puerta en y = -4,275; eje x = 1,7375.
B=$HOME/summit_sesiones/prep_20261124_ajuste/par_0; cd $B
BTD=/opt/ros/humble/share/nav2_bt_navigator/behavior_trees
export PON="bt_navigator/ros__parameters/default_nav_to_pose_bt_xml=$BTD/navigate_w_replanning_only_if_goal_is_updated.xml"
export OBJ="1.646,-5.006,-99.9"
while read -r nombre r dist h <&3; do
  P=$(python3 -c "
d, h = float(\"$dist\"), float(\"$h\")
print(\" \".join(\"d%03d_L%+03d_H%+03d:%.4f,%.4f,%.1f\" % (round(d * 100), round(l * 100), h, 1.7375 + l, -4.275 + d, -90 + h) for l in (0, 0.05, -0.05, 0.10, -0.10, 0.15, -0.15)))")
  bash corre_alt.sh "$nombre" dwbfp robot "$r" 4.0 0.02 3 $P < /dev/null
done 3< lista2.txt
date "+%F %T" > corridas/FIN2
