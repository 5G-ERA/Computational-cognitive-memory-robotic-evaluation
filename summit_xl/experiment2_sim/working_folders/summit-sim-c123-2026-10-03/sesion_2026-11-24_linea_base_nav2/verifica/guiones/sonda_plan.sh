#!/bin/bash
# Sonda del planificador (sin intentos de navegación): arranca el banco con el ajuste dado, pone el robot en la pose del
# guion, pide N planes (mira_plan.py) y para.   bash sonda_plan.sh NOMBRE robot|vano INFLACION FACTOR PADDING [N]
set -u
B=$HOME/summit_sesiones/prep_20261124_ajuste/verifica
NOMBRE=$1; MAPA=$2; INFL=$3; FACTOR=$4; PAD=$5; N=${6:-8}
ruta() { case $1 in robot) echo $B/mapa_robot/rbk_2026_09_17_16_23_20.yaml;; vano) echo $B/mapa_fino/mapa_25mm_vano.yaml;; esac; }
FM=$(ruta vano); FN=$(ruta $MAPA); C=$B/corridas
export SIM_EXTRA="--ruido 0.005 --atipicos 0.03"
set +u; source /opt/ros/humble/setup.bash; source $HOME/summit_sim2d_v2/teb_ws/install/setup.bash; set -u
export ROS_DOMAIN_ID=47 RMW_IMPLEMENTATION=rmw_cyclonedds_cpp CYCLONEDDS_URI=file://$B/cyclone_p47.xml BANCO_ID=ver47
{
echo "=== sonda del planificador $NOMBRE · $(date '+%F %T') · mapa Nav2 $MAPA · inflación $INFL · factor $FACTOR · padding $PAD · AMCL · láser real · pose del guion ==="
python3 $B/gen_alt.py --base $B/nav2_sim.yaml --controlador dwbfp --mapa $FN --inflacion $INFL --factor $FACTOR --padding $PAD --salida $B/params/$NOMBRE.yaml
bash $B/banco.sh arranca amcl $FM $FN $B/params/$NOMBRE.yaml "1.83 -3.42 -89" $NOMBRE
echo "inflation_radius vivo: $(timeout 8 ros2 param get /robot/global_costmap/global_costmap inflation_layer.inflation_radius 2>&1 | tail -1)"
( cd $B && timeout 40 python3 -c "
import rclpy
from celda import Celda
rclpy.init(); c = Celda('amcl'); c.gira(2); c.tele(1.83, -3.42, -89.0); c.limpia(); print('--- robot puesto en', c.verdad, 'AMCL', c.amcl); rclpy.shutdown()" 2>&1 | tail -1 )
timeout 150 python3 $B/mira_plan.py $N
bash $B/banco.sh para; echo "=== fin $(date '+%T') ==="
} > $C/$NOMBRE.sonda_plan.txt 2>&1
