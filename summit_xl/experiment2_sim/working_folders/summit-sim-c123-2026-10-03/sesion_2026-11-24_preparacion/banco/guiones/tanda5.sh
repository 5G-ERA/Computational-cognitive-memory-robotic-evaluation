#!/bin/bash
# Tanda 5 (23-nov-2026): dos contrastes para saber qué separa «cruza» de «no cruza» en el banco.
#  - el mismo caso con DWB (el controlador del banco p47 del 17-sep) en vez del TEB del robot;
#  - el TEB del robot con el vano más ancho (0,85 y 0,95 m) en el mundo y en el mapa (abre_vano.py, mismos centro y eje).
# Espera a la tanda 4.
B=$HOME/summit_sesiones/prep_20261124/banco; cd $B
while [ ! -f corridas/TANDA4_FIN ]; do sleep 5; done
GUION="guion:1.83,-3.42,-89"
CONTROLADOR=dwb bash corre_celda.sh q7_dwb_vano_amcl_real amcl vano vano 1.5 0.02 2 real "$GUION"
bash corre_celda.sh q7_teb_vano0950_amcl_real amcl $B/mapas_ancho/vano_0950.yaml $B/mapas_ancho/vano_0950.yaml 1.5 0.02 2 real "$GUION"
bash corre_celda.sh q7_teb_vano0850_amcl_real amcl $B/mapas_ancho/vano_0850.yaml $B/mapas_ancho/vano_0850.yaml 1.5 0.02 2 real "$GUION"
echo "TANDA5 TERMINADA $(date '+%F %T')" > corridas/TANDA5_FIN
