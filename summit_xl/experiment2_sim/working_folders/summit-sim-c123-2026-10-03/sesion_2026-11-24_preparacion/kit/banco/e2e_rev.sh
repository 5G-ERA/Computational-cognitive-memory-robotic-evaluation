#!/bin/bash
# Pasada de punta a punta con el kit TRAS LA REVISIÓN (24-nov, 05:40 CET): robot de mentira + banco con el TEB y el mapa del robot.
# f1 = la configuración de una travesía de prueba (Nav2, posición puesta, SIN foto); f2 = láser con foto (prueba el láser tras la foto).
K=$HOME/summit_sesiones/prep_20261124/kit; F=$K/falso; KIT=$HOME/summit_sesiones/20261124
export PATH=$F/bin:$PATH SUMMIT_HOST=robot-falso SESION_RAIZ=$K/e2e_rev/sombra SOMBRA_SH=$F/sombra_robot_falsa.sh MANIFIESTO_PY=$F/manifiesto_falso.py DIA=20261124 AYER=20261123
mkdir -p $K/e2e_rev; cd $K; bash corre_kit.sh para; bash corre_kit.sh arranca teb robot k6_teb_robot_rev
ros() { set +u; source /opt/ros/humble/setup.bash; export ROS_DOMAIN_ID=47 RMW_IMPLEMENTATION=rmw_cyclonedds_cpp CYCLONEDDS_URI=file://$K/banco/cyclone_p47.xml; }
vuelve_a_A() { ( cd $K/banco; ros
  python3 -c "
import rclpy
from celda import Celda
rclpy.init(); c = Celda('amcl'); c.gira(2); c.tele(-0.019, 0.018, -1.5); c.limpia(); print('   (banco) robot en A · verdad', c.verdad, '· AMCL', c.amcl); rclpy.shutdown()" ); }
verdad() { ( ros; nice -n 10 setsid nohup python3 $K/banco/verdad_log.py $K/e2e_rev/verdad_$1.csv > $K/e2e_rev/verdad_$1.log 2>&1 < /dev/null & echo $! > $K/e2e_rev/verdad.pid ); }
fin_verdad() { sleep 8; kill $(cat $K/e2e_rev/verdad.pid); echo "   VERDAD del simulador ($1): final $(tail -1 $K/e2e_rev/verdad_$1.csv) [hora,x,y,yaw,holgura,choque,sp]"
  python3 - $K/e2e_rev/verdad_$1.csv <<'PY'
import csv, sys
f = [r for r in csv.DictReader(open(sys.argv[1]))]; c = f[-30:]
dx = max(float(r['x']) for r in c) - min(float(r['x']) for r in c); dy = max(float(r['y']) for r in c) - min(float(r['y']) for r in c)
print('   VERDAD · últimos ~6 s: se movió %.3f m en x y %.3f m en y → base %s' % (dx, dy, 'PARADA' if dx < 0.005 and dy < 0.005 else 'EN MOVIMIENTO'))
PY
}
date
echo; echo "################ r0 · prepara"; bash $KIT/sesion.sh prepara 2>&1 | grep -E "reloj|huellas|igual|DISTINTO|subidos|vigente|radio|no vale|siguiente|líneas|carpetas"
vuelve_a_A; verdad r1
echo; echo "################ r1 · una nav2 -1.0 0.0 0.0 (sin foto: como una travesía de prueba)"; echo | bash $KIT/sesion.sh una nav2 -1.0 0.0 0.0; echo "   [rc=$?]"
fin_verdad r1
vuelve_a_A; verdad r2
echo; echo "################ r2 · FOTO_COSTMAP=1 una laser"; echo | FOTO_COSTMAP=1 bash $KIT/sesion.sh una laser; echo "   [rc=$?]"
fin_verdad r2
echo; bash $KIT/sesion.sh estado
bash $F/sombra_robot_falsa.sh para; bash corre_kit.sh para
date; echo E2E_REV_TERMINADO
