#!/bin/bash
# Tanda 1 (24-nov-2026, alt). Los dos controladores con los ajustes NOMINALES del robot (mapa del robot, inflación 1,5,
# factor 4,0, padding 0,02), AMCL, láser real, desde la pose del guion. 4 intentos cada uno.
B=$HOME/summit_sesiones/prep_20261124_ajuste/alt; cd $B
GUION="guion:1.83,-3.42,-89"
bash corre_alt.sh a1_dwbfp_robot_nom dwbfp robot 1.5 4.0 0.02 4 "$GUION"
bash corre_alt.sh b1_rpp_robot_nom   rpp   robot 1.5 4.0 0.02 4 "$GUION"
echo "TANDA1 TERMINADA $(date '+%F %T')" > corridas/TANDA1_FIN
