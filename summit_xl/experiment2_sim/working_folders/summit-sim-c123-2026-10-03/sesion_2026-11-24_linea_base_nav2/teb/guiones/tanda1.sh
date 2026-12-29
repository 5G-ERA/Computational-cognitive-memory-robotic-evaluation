#!/bin/bash
# Tanda 1 (24-nov-2026): paso 1 (nominal, 3 intentos) y paso 2 (sólo la inflación del costmap global). Mapa de Nav2: el del robot.
B=$HOME/summit_sesiones/prep_20261124_ajuste/teb; G="guion:1.83,-3.42,-89"; GC=global_costmap.global_costmap.ros__parameters
bash $B/corre.sh n1_nominal robot 1.5 0.02 3 $G
bash $B/corre.sh i1_r030_f4 robot 0.30 0.02 2 $G
bash $B/corre.sh i2_r010_f4 robot 0.10 0.02 2 $G
AJUSTES="$GC.inflation_layer.cost_scaling_factor=10.0" bash $B/corre.sh i3_r150_f10 robot 1.5 0.02 2 $G
AJUSTES="$GC.inflation_layer.cost_scaling_factor=10.0" bash $B/corre.sh i4_r030_f10 robot 0.30 0.02 2 $G
AJUSTES="$GC.plugins=[static_layer,obstacle_layer]" bash $B/corre.sh i5_sin_capa robot 1.5 0.02 2 $G
echo "TANDA1 FIN $(date '+%T %Z')"
