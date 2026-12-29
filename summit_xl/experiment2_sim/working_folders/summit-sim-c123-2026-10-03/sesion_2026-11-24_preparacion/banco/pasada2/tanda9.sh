#!/bin/bash
# Tanda 9 (24-nov-2026, pasada 2). Espera a la 8.
#  r10: el MEJOR caso posible para el TEB del robot tal cual: pose perfecta, láser sin ruido, salida centrada y alineada
#       (a 1,0 m y con el morro 6 cm dentro del hueco) y objetivo en el eje, justo detrás de la puerta.
#  q5b: el guion del robot del 23-nov (CRUCE_MODO=nav2) en un caso que SÍ cruza (DWB, mapa corregido), para ver si su
#       veredicto CRUZÓ coincide con la verdad del simulador.
B=$HOME/summit_sesiones/prep_20261124/banco; cd $B
while [ ! -f corridas/TANDA8_FIN ]; do sleep 5; done
OBJ="1.7375,-4.85,-90" CELDA_PY=celda_obj.py SONDA=1 bash corre_celda3.sh r10_teb_vano_verdad_ruido0_obj_eje verdad vano vano 1.5 0.02 3 "--ruido 0.0" "d10_L0_H0:1.7375,-3.275,-90" "y380_L0_H0:1.7375,-3.80,-90"
CONTROLADOR=dwb bash q5b.sh vano_i150_guion_dwb vano 1.5 1.83 -3.42 -89.0
echo "TANDA9 TERMINADA $(date '+%F %T')" > corridas/TANDA9_FIN
