#!/bin/bash
# Tanda 2 de la verificación (24-nov-2026): pruebas PROVOCADAS del arnés y del costmap, con el candidato «E» vivo.
# Espera a la tanda 1. Cinco objetivos navigate_to_pose (cuentan en el presupuesto) y tres sondas del costmap local.
B=$HOME/summit_sesiones/prep_20261124_ajuste/verifica; cd $B
while [ ! -f corridas/TANDA_V1_FIN ]; do sleep 3; done
BTD=/opt/ros/humble/share/nav2_bt_navigator/behavior_trees
export PON="bt_navigator/ros__parameters/default_nav_to_pose_bt_xml=$BTD/navigate_w_replanning_only_if_goal_is_updated.xml"
EJECUTA=provoca bash corre_ver.sh v2_provocadas dwbfp robot 0.25 4.0 0.02 1 \
  "costmap=a_080_centro:1.7375,-3.475,-90" "costmap=dentro_del_vano:1.725,-4.30,-90" "costmap=antes_de_la_esquina:1.25,-5.46,-130" \
  "empuja=contra_el_muro:2.05,-3.60,-90" "nav=clavado_antes:2.0,-3.95,-90" "nav=clavado_despues:2.0,-4.8,-90" \
  "nav=pegado_a_la_jamba:1.80,-3.80,-90" "nav=boca_del_vano_a_2cm:1.775,-4.05,-90"
echo "TANDA_V2 TERMINADA $(date '+%F %T')" > corridas/TANDA_V2_FIN
