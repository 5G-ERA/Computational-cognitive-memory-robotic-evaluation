#!/bin/bash
# Tanda 3 (23-nov-2026): pregunta 4 en cruz (lateral y rumbo de uno en uno) con todo nominal, y qué hace falta para que
# cruce: padding 0,01 y 0,00, y el caso geométrico puro (pose perfecta, láser sin ruido). Espera a la tanda 2.
# Poses respecto al vano del MUNDO (mapa_25mm_vano): centro del hueco x = 1,7375 (jambas en 1,375 y 2,10), plano del
# muro y = -4,275, normal -90°. d = distancia del centro del robot al plano; L = lateral (+ hacia x creciente);
# H = rumbo respecto a la normal (+ antihorario).
B=$HOME/summit_sesiones/prep_20261124/banco; cd $B
while [ ! -f corridas/TANDA2_FIN ]; do sleep 5; done
GUION="guion:1.83,-3.42,-89"; C10="d10_L0_H0:1.7375,-3.275,-90"
bash corre_celda.sh q4_vano_amcl_i150_real amcl vano vano 1.5 0.02 1 real "$C10" \
  "d10_L+07_H0:1.8075,-3.275,-90" "d10_L-07_H0:1.6675,-3.275,-90" "d10_L+15_H0:1.8875,-3.275,-90" "d10_L-15_H0:1.5875,-3.275,-90" \
  "d10_L0_H+9:1.7375,-3.275,-81" "d10_L0_H+15:1.7375,-3.275,-75" "d10_L0_H-9:1.7375,-3.275,-99" "d08_L0_H0:1.7375,-3.475,-90"
bash corre_celda.sh q6_vano_amcl_pad010_real amcl vano vano 1.5 0.01 2 real "$GUION" "$C10"
bash corre_celda.sh q6_vano_amcl_pad000_real amcl vano vano 1.5 0.00 2 real "$GUION" "$C10"
bash corre_celda.sh q6_vano_verdad_ruido0    verdad vano vano 1.5 0.02 2 "--ruido 0.0" "$GUION" "$C10"
echo "TANDA3 TERMINADA $(date '+%F %T')" > corridas/TANDA3_FIN
