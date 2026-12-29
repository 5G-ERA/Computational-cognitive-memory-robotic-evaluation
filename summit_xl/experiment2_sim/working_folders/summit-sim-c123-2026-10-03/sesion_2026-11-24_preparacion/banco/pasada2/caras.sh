#!/bin/bash
# (pasada 2) Mide dónde ve el costmap local las caras del paso, con el robot parado centrado y alineado a 0,48 m del
# plano (1,7375 -3,80 -90°): con AMCL y láser realista, con AMCL y láser limpio (sigma 1 cm), y con pose perfecta sin ruido.
B=$HOME/summit_sesiones/prep_20261124/banco; cd $B
while [ ! -f corridas/TANDA9_FIN ]; do sleep 5; done
set +u; source /opt/ros/humble/setup.bash; source $HOME/summit_sim2d_v2/teb_ws/install/setup.bash
export ROS_DOMAIN_ID=47 RMW_IMPLEMENTATION=rmw_cyclonedds_cpp CYCLONEDDS_URI=file://$B/cyclone_p47.xml
M=$B/mapa_fino/mapa_25mm_vano.yaml
una() { # etiqueta modo ruido
  export SIM_EXTRA="$3"
  bash $B/banco.sh arranca $2 $M $M $B/params/r1_teb_vano_amcl_sonda.yaml "1.7375 -3.80 -90" $1 > corridas/$1.arranque.txt 2>&1
  ( cd $B && timeout 40 python3 -c "
import rclpy
from celda import Celda
rclpy.init(); c = Celda('$2'); c.gira(2); c.tele(1.7375, -3.80, -90); c.limpia(); print('robot en', c.verdad, 'AMCL', c.amcl); rclpy.shutdown()" 2>&1 | tail -1 ) >> corridas/$1.arranque.txt
  echo "$1 · $2 · $3 · $(timeout 60 nice -n 10 python3 $B/mira_caras.py 25 2>&1 | tail -1)" >> corridas/r11_caras.txt
  bash $B/banco.sh para >> corridas/$1.arranque.txt 2>&1
}
una r11_caras_amcl_real amcl "--ruido 0.005 --atipicos 0.03"
una r11_caras_amcl_limpio amcl "--ruido 0.01"
una r11_caras_verdad_ruido0 verdad "--ruido 0.0"
echo "TANDA10 TERMINADA $(date '+%F %T')" > corridas/TANDA10_FIN
