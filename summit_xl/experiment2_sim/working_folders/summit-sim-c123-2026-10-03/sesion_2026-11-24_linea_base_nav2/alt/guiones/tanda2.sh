#!/bin/bash
# Tanda 2 (24-nov-2026, alt). DWB + ObstacleFootprint con TODO lo demás nominal del robot (mapa del robot, inflación 1,5,
# factor 4,0, padding 0,02), AMCL, láser real.
#  a2: 10 intentos desde la pose del guion.
#  a3: rejilla de poses de salida, 2 intentos por pose: a 1,0 m del plano (y -3,275), lateral L -15/0/+15 cm respecto al
#      eje del hueco (x 1,7375) y rumbo H -15/0/+15 grados respecto a la normal (-90); más L0 H0 a 0,8 m y a 1,3 m.
B=$HOME/summit_sesiones/prep_20261124_ajuste/alt; cd $B
GUION="guion:1.83,-3.42,-89"
bash corre_alt.sh a2_dwbfp_robot_nom_guion dwbfp robot 1.5 4.0 0.02 10 "$GUION"
bash corre_alt.sh a3_dwbfp_robot_nom_rejilla dwbfp robot 1.5 4.0 0.02 2 \
  "d10_L0_H0:1.7375,-3.275,-90" "d10_L+15_H0:1.8875,-3.275,-90" "d10_L-15_H0:1.5875,-3.275,-90" \
  "d10_L0_H+15:1.7375,-3.275,-75" "d10_L0_H-15:1.7375,-3.275,-105" \
  "d10_L+15_H+15:1.8875,-3.275,-75" "d10_L+15_H-15:1.8875,-3.275,-105" "d10_L-15_H+15:1.5875,-3.275,-75" "d10_L-15_H-15:1.5875,-3.275,-105" \
  "d08_L0_H0:1.7375,-3.475,-90" "d13_L0_H0:1.7375,-2.975,-90"
echo "TANDA2 TERMINADA $(date '+%F %T')" > corridas/TANDA2_FIN
