#!/bin/bash
# Tanda 4 (24-nov-2026), rehecha tras ver la tanda 3: con mapa corregido + padding 0,01 + paciencia 3 s el robot PASA el
# plano de la puerta (3 de 3) y choca después al girar hacia B. Aquí, sobre esa base: (a1) inflación más fuerte en el
# costmap global (cost_scaling_factor 1,5) para que el plan gire más abierto; (a3) lo mismo de base pero con el mapa del
# robot e inflation_radius 0,25 en vez del mapa corregido; (a2) inf_is_valid false en el costmap local; (a4) objetivo en
# la marca vano_despues del robot en vez de B.
B=$HOME/summit_sesiones/prep_20261124_ajuste/teb; G="guion:1.83,-3.42,-89"; Z="d10_L0_H0:1.7375,-3.275,-90"
CS=controller_server.ros__parameters; GC=global_costmap.global_costmap.ros__parameters; LC=local_costmap.local_costmap.ros__parameters
while kill -0 $(cat $B/tanda3.pid) 2>/dev/null; do sleep 2; done
export TOPE=240
AJUSTES="$CS.failure_tolerance=3.0 $GC.inflation_layer.cost_scaling_factor=1.5" bash $B/corre.sh a1_m_pad001_ftol3_f15 vano 1.5 0.01 1 $G $G $Z
AJUSTES="$CS.failure_tolerance=3.0" bash $B/corre.sh a3_r025_pad001_ftol3 robot 0.25 0.01 1 $G $G $Z
AJUSTES="$CS.failure_tolerance=3.0 $LC.top_laser_obstacle_layer.front_right_scan.inf_is_valid=false" bash $B/corre.sh a2_m_pad001_ftol3_infno vano 1.5 0.01 1 $G $G $Z
AJUSTES="$CS.failure_tolerance=3.0" OBJ="1.646,-5.006,-99.9" bash $B/corre.sh a4_m_pad001_ftol3_objvd vano 1.5 0.01 1 $G $G $Z
echo "TANDA4 FIN $(date '+%T %Z')"
