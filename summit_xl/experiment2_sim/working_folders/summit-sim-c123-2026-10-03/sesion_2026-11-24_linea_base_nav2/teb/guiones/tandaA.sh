#!/bin/bash
# Tanda A (24-nov-2026): ablaciones del ajuste elegido (mapa del robot + inflation_radius 0,25 + padding 0,01 +
# failure_tolerance 3,0): se quita UN cambio cada vez. 2 intentos desde la pose del guion y 1 centrado por celda.
# Y una variante: padding nominal 0,02 con el costmap local a 1 cm.
B=$HOME/summit_sesiones/prep_20261124_ajuste/teb; G="guion:1.83,-3.42,-89"; Z="d10_L0_H0:1.7375,-3.275,-90"
CS=controller_server.ros__parameters; LC=local_costmap.local_costmap.ros__parameters
while kill -0 $(cat $B/tandaF1.pid) 2>/dev/null; do sleep 2; done
export TOPE=240
bash $B/corre.sh b1_r025_pad001_sinpaciencia robot 0.25 0.01 1 $G $G $Z
AJUSTES="$CS.failure_tolerance=3.0" bash $B/corre.sh b2_r025_pad002_ftol3 robot 0.25 0.02 1 $G $G $Z
AJUSTES="$CS.failure_tolerance=3.0" bash $B/corre.sh b3_r150_pad001_ftol3 robot 1.5 0.01 1 $G $G $Z
AJUSTES="$CS.failure_tolerance=3.0 $LC.resolution=0.01" bash $B/corre.sh b4_r025_pad002_lres001_ftol3 robot 0.25 0.02 1 $G $G $Z
echo "TANDAA FIN $(date '+%T %Z')"
