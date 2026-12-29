#!/bin/bash
# Tanda 2 (23-nov-2026): lo mismo que la pregunta 3 y la 1 pero con el láser SIN atípicos (sigma 1 cm, el ruido por
# defecto del simulador), para separar el efecto del ruido del láser del de la localización. Espera a la tanda 1.
B=$HOME/summit_sesiones/prep_20261124/banco; cd $B
while [ ! -f corridas/TANDA1_FIN ]; do sleep 5; done
GUION="guion:1.83,-3.42,-89"
bash corre_celda.sh q3L_vano_amcl_i150_limpio    amcl   vano vano  1.5 0.02 5 limpio "$GUION"
bash corre_celda.sh q3L_vano_verdad_i150_limpio  verdad vano vano  1.5 0.02 3 limpio "$GUION"
bash corre_celda.sh q1L_robot_amcl_i150_limpio   amcl   vano robot 1.5 0.02 3 limpio "$GUION"
echo "TANDA2 TERMINADA $(date '+%F %T')" > corridas/TANDA2_FIN
