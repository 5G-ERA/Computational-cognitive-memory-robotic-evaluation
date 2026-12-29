#!/bin/bash
# Tanda 4 (23-nov-2026): pregunta 5, el guion del robot del 23-nov en el banco con CRUCE_MODO=nav2. Espera a la tanda 3.
B=$HOME/summit_sesiones/prep_20261124/banco; cd $B
while [ ! -f corridas/TANDA3_FIN ]; do sleep 5; done
bash q5.sh robot_i150_guion robot 1.5 1.83 -3.42 -89.0
echo "TANDA4 TERMINADA $(date '+%F %T')" > corridas/TANDA4_FIN
