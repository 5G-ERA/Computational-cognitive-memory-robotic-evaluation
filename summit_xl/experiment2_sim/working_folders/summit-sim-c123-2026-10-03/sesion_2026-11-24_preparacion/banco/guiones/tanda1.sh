#!/bin/bash
# Tanda 1 (23-nov-2026): preguntas 1, 2 y 3. Una celda detrás de otra, en el dominio 47.
B=$HOME/summit_sesiones/prep_20261124/banco; cd $B
GUION="guion:1.83,-3.42,-89"; T12="T12:1.82,-3.22,-87.7"; T17="T17:1.92,-3.19,-95.6"
# P1: lo de hoy · mapa del robot (vano 0,65 en el mapa), mundo con la puerta a la medida de la cinta, AMCL, ruido realista
bash corre_celda.sh q1_robot_amcl_i150      amcl vano robot 1.5  0.02 2 real "$GUION" "$T12" "$T17"
# P2: inflación
bash corre_celda.sh q2_robot_amcl_i100      amcl vano robot 1.0  0.02 3 real "$GUION"
bash corre_celda.sh q2_robot_amcl_i060      amcl vano robot 0.6  0.02 3 real "$GUION"
bash corre_celda.sh q2_robot_amcl_i055      amcl vano robot 0.55 0.02 3 real "$GUION"
# P3: mapa corregido (vano a la cinta) en mapa y mundo
bash corre_celda.sh q3_vano_amcl_i150       amcl   vano vano 1.5 0.02 5 real "$GUION"
bash corre_celda.sh q3_vano_amcl_i060       amcl   vano vano 0.6 0.02 5 real "$GUION"
bash corre_celda.sh q3_vano_verdad_i150     verdad vano vano 1.5 0.02 5 real "$GUION"
bash corre_celda.sh q3_vano_verdad_i060     verdad vano vano 0.6 0.02 5 real "$GUION"
echo "TANDA1 TERMINADA $(date '+%F %T')" > corridas/TANDA1_FIN
