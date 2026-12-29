#!/bin/bash
# Tanda 2 (24-nov-2026): paso 3, los cambios DE UNO EN UNO sobre la configuración nominal. Pose del guion, 2 intentos.
B=$HOME/summit_sesiones/prep_20261124_ajuste/teb; G="guion:1.83,-3.42,-89"
CS=controller_server.ros__parameters; LC=local_costmap.local_costmap.ros__parameters
while kill -0 $(cat $B/tanda1.pid) 2>/dev/null; do sleep 2; done
bash $B/corre.sh s1_pad001 robot 1.5 0.01 2 $G
bash $B/corre.sh s2_pad000 robot 1.5 0.00 2 $G
AJUSTES="$CS.FollowPath.include_costmap_obstacles=true $CS.FollowPath.min_obstacle_dist=0.01 $CS.FollowPath.inflation_dist=0.05" bash $B/corre.sh s3_tebobst robot 1.5 0.02 2 $G
AJUSTES="$CS.FollowPath.feasibility_check_no_poses=2" bash $B/corre.sh s4_nposes2 robot 1.5 0.02 2 $G
AJUSTES="$CS.failure_tolerance=3.0" TOPE=240 bash $B/corre.sh s5_ftol3 robot 1.5 0.02 2 $G
AJUSTES="$LC.resolution=0.01" bash $B/corre.sh s6_lres001 robot 1.5 0.02 2 $G
bash $B/corre.sh s7_mapa vano 1.5 0.02 2 $G
echo "TANDA2 FIN $(date '+%T %Z')"
