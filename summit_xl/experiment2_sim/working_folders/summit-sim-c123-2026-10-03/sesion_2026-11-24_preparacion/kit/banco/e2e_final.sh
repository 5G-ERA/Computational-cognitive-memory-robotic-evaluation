#!/bin/bash
# Pasada final con el kit DEFINITIVO (huellas de kit_final.sha256): robot de mentira + banco con el TEB y el mapa del robot.
K=$HOME/summit_sesiones/prep_20261124/kit; F=$K/falso; KIT=$HOME/summit_sesiones/20261124
export PATH=$F/bin:$PATH SUMMIT_HOST=robot-falso SESION_RAIZ=$K/e2e_final/sombra SOMBRA_SH=$F/sombra_robot_falsa.sh MANIFIESTO_PY=$F/manifiesto_falso.py DIA=20261124 AYER=20261123
cd $K; bash corre_kit.sh para; bash corre_kit.sh arranca teb robot k4_teb_robot_final
vuelve_a_A() { ( cd $K/banco; set +u; source /opt/ros/humble/setup.bash; export ROS_DOMAIN_ID=47 RMW_IMPLEMENTATION=rmw_cyclonedds_cpp CYCLONEDDS_URI=file://$K/banco/cyclone_p47.xml
  python3 -c "
import rclpy
from celda import Celda
rclpy.init(); c = Celda('amcl'); c.gira(2); c.tele(-0.019, 0.018, -1.5); c.limpia(); print('   (banco) robot en A · verdad', c.verdad, '· AMCL', c.amcl); rclpy.shutdown()" ); }
verdad() { nice -n 10 setsid nohup python3 $K/banco/verdad_log.py $K/e2e_final/verdad_$1.csv > /dev/null 2>&1 < /dev/null & echo $! > $K/e2e_final/verdad.pid; }
fin_verdad() { sleep 6; kill $(cat $K/e2e_final/verdad.pid); echo "   VERDAD del simulador ($1): final $(tail -1 $K/e2e_final/verdad_$1.csv) [hora,x,y,yaw,holgura,choque,sp]"; }
date
echo; echo "################ f0 · prepara"; bash $KIT/sesion.sh prepara 2>&1 | grep -E "huellas|igual|DISTINTO|subidos|vigente|siguiente|líneas|carpetas"
vuelve_a_A; verdad f1
echo; echo "################ f1 · FOTO_COSTMAP=1 una nav2 -1.0 -0.13 0.12"; echo | FOTO_COSTMAP=1 bash $KIT/sesion.sh una nav2 -1.0 -0.13 0.12; echo "   [rc=$?]"
fin_verdad f1
vuelve_a_A; verdad f2
echo; echo "################ f2 · FOTO_COSTMAP=1 una laser"; echo | FOTO_COSTMAP=1 bash $KIT/sesion.sh una laser; echo "   [rc=$?]"
fin_verdad f2
echo; bash $KIT/sesion.sh estado
bash $F/sombra_robot_falsa.sh para; bash corre_kit.sh para
date; echo E2E_FINAL_TERMINADO
