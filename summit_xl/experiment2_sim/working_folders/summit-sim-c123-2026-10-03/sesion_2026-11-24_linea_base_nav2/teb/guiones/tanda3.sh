#!/bin/bash
# Tanda 3 (24-nov-2026): paso 3, cambios COMBINADOS. Mapa de Nav2 corregido (mapa_25mm_vano) + paciencia del controlador
# (failure_tolerance 3,0 s) y, encima, padding o TEB viendo obstáculos. Por celda: 2 intentos desde la pose del guion y
# 1 centrado y alineado a 1,0 m.
B=$HOME/summit_sesiones/prep_20261124_ajuste/teb; G="guion:1.83,-3.42,-89"; Z="d10_L0_H0:1.7375,-3.275,-90"
CS=controller_server.ros__parameters; LC=local_costmap.local_costmap.ros__parameters
OBST="$CS.FollowPath.include_costmap_obstacles=true $CS.FollowPath.min_obstacle_dist=0.01 $CS.FollowPath.inflation_dist=0.05"
while kill -0 $(cat $B/tanda2.pid) 2>/dev/null; do sleep 2; done
export TOPE=240
AJUSTES="$CS.failure_tolerance=3.0" bash $B/corre.sh k1_m_ftol3 vano 1.5 0.02 1 $G $G $Z
AJUSTES="$CS.failure_tolerance=3.0" bash $B/corre.sh k2_m_pad001_ftol3 vano 1.5 0.01 1 $G $G $Z
AJUSTES="$CS.failure_tolerance=3.0 $OBST" bash $B/corre.sh k4_m_obst_ftol3 vano 1.5 0.02 1 $G $G $Z
AJUSTES="$CS.failure_tolerance=3.0 $OBST" bash $B/corre.sh k5_m_obst_pad001_ftol3 vano 1.5 0.01 1 $G $G $Z
AJUSTES="$CS.failure_tolerance=3.0" bash $B/corre.sh k3_m_pad000_ftol3 vano 1.5 0.00 1 $G $G $Z
echo "TANDA3 FIN $(date '+%T %Z')"
