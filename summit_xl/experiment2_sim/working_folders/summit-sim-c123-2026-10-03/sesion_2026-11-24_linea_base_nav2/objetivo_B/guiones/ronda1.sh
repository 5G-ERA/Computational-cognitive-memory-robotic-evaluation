#!/bin/bash
# Ronda 1 (diagnóstico): 6 celdas a la vez, 10 intentos cada una, centro a 0,80 m, radio 0,20, factor 4.
G=$HOME/summit_sesiones/prep_20261124_ajuste/objB_guiones; cd $G; . ./frag.sh
REG=eval                                  setsid nohup bash lanza.sh 1 d0_base 10        > log_d0.txt 2>&1 < /dev/null &
REG=eval EXTRA="$INFNO"                   setsid nohup bash lanza.sh 2 d1_infno 10       > log_d1.txt 2>&1 < /dev/null &
REG=eval EXTRA="$EST"                     setsid nohup bash lanza.sh 3 d2_estatica 10    > log_d2.txt 2>&1 < /dev/null &
FIN_CRUCE=1                               setsid nohup bash lanza.sh 4 d3_fin 10         > log_d3.txt 2>&1 < /dev/null &
BTX=navigate_w_replanning_time.xml        setsid nohup bash lanza.sh 5 d4_reptime 10     > log_d4.txt 2>&1 < /dev/null &
EXTRA="$EST $INFNO"                       setsid nohup bash lanza.sh 6 d5_est_infno 10   > log_d5.txt 2>&1 < /dev/null &
