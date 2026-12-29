#!/bin/bash
# Tanda 4 (24-nov-2026): paso 3, la otra vía para que el planificador pase por la puerta SIN cambiar el mapa del robot:
# inflation_radius 0,25 m (por debajo del radio inscrito 0,3265: deja un pasillo libre de ~0,14 m en el centro de la
# puerta de 0,64 m del mapa del robot). Sola, y combinada con la paciencia del controlador, el padding y TEB con obstáculos.
B=$HOME/summit_sesiones/prep_20261124_ajuste/teb; G="guion:1.83,-3.42,-89"; Z="d10_L0_H0:1.7375,-3.275,-90"
CS=controller_server.ros__parameters
OBST="$CS.FollowPath.include_costmap_obstacles=true $CS.FollowPath.min_obstacle_dist=0.01 $CS.FollowPath.inflation_dist=0.05"
while kill -0 $(cat $B/tanda3.pid) 2>/dev/null; do sleep 2; done
export TOPE=240
bash $B/corre.sh r1_r025 robot 0.25 0.02 1 $G $G
AJUSTES="$CS.failure_tolerance=3.0" bash $B/corre.sh r2_r025_ftol3 robot 0.25 0.02 1 $G $G $Z
AJUSTES="$CS.failure_tolerance=3.0" bash $B/corre.sh r3_r025_pad001_ftol3 robot 0.25 0.01 1 $G $G $Z
AJUSTES="$CS.failure_tolerance=3.0 $OBST" bash $B/corre.sh r4_r025_obst_ftol3 robot 0.25 0.02 1 $G $G $Z
echo "TANDA4 FIN $(date '+%T %Z')"
