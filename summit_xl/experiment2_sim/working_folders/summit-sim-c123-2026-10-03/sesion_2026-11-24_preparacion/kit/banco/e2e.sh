#!/bin/bash
# Prueba de punta a punta de sesion.sh / despliega.sh / tras_travesia.sh del kit del 24-nov SIN ROBOT (tarea «kit»).
# El «robot» es $F/home tras un ssh/scp/docker de mentira; ROS es el banco 2D del dominio 47 (ya arrancado con
# corre_kit.sh arranca). La sombra y el manifiesto son de mentira. Todo lo que escribe queda bajo $K/e2e y $F.
K=$HOME/summit_sesiones/prep_20261124/kit; F=$K/falso; KIT=$HOME/summit_sesiones/20261124
export PATH=$F/bin:$PATH SUMMIT_HOST=robot-falso SESION_RAIZ=$K/e2e/sombra SOMBRA_SH=$F/sombra_robot_falsa.sh MANIFIESTO_PY=$F/manifiesto_falso.py DIA=20261124 AYER=20261123
S() { echo; echo "################ $1"; shift; "$@"; echo "   [rc=$?]"; }
vuelve_a_A() { ( cd $K/banco; set +u; source /opt/ros/humble/setup.bash; export ROS_DOMAIN_ID=47 RMW_IMPLEMENTATION=rmw_cyclonedds_cpp CYCLONEDDS_URI=file://$K/banco/cyclone_p47.xml
  python3 -c "
import rclpy
from celda import Celda
rclpy.init(); c = Celda('amcl'); c.gira(2); c.tele(-0.019, 0.018, -1.5); c.limpia(); print('   (banco) robot en A · verdad', c.verdad, '· AMCL', c.amcl); rclpy.shutdown()" 2>&1 | grep -v "not found" ); }
date
S "e0 · una nav2 ANTES de prepara: el robot no lleva el guion de hoy" bash -c 'echo | bash '$KIT'/sesion.sh una nav2'
S "e1 · FOTO_COSTMAP=1 prepara" env FOTO_COSTMAP=1 bash $KIT/sesion.sh prepara
S "e1b · prepara otra vez: lo de ayer no se pisa" bash -c 'bash '$KIT'/sesion.sh prepara 2>&1 | sed -n "1,8p"'
S "e2 · una nav2 con posición, SIN terminal para el ENTER: no debe lanzar" bash -c 'bash '$KIT'/sesion.sh una nav2 -1.0 -0.13 0.12 < /dev/null'
S "e2b · otra vez con la sombra anterior aún armada: la sombra no se arma y no se lanza" bash -c 'echo | bash '$KIT'/sesion.sh una nav2 -1.0 -0.13 0.12'
S "e2c · se para la sombra colgada" bash $F/sombra_robot_falsa.sh para
vuelve_a_A
S "e3 · FOTO_COSTMAP=1 una nav2 -1.0 -0.13 0.12 (ENTER por la entrada estándar)" bash -c 'echo | FOTO_COSTMAP=1 bash '$KIT'/sesion.sh una nav2 -1.0 -0.13 0.12'
vuelve_a_A
S "e4 · una laser con una sombra que NO acusa: SIN_ACUSE, no cruza" bash -c 'echo | FALSA_SIN_ACUSE=1 bash '$KIT'/sesion.sh una laser'
S "e5 · una laser con una sombra que no se arma: no se lanza" bash -c 'echo | FALSA_NO_ARMA=1 bash '$KIT'/sesion.sh una laser'
sleep 600 & DUR=$!; echo $DUR > $F/home/ab/robusto.pid
S "e6 · la travesía no llega a lanzarse (el robot dice que ya hay una): no se liga nada" bash -c 'echo | bash '$KIT'/sesion.sh una laser'
kill $DUR; rm -f $F/home/ab/robusto.pid; bash $F/sombra_robot_falsa.sh para > /dev/null
S "e7 · estado" bash $KIT/sesion.sh estado
S "e8 · inflacion 1.0 (en el BANCO) y vuelta a 1.5" bash -c 'bash '$KIT'/sesion.sh inflacion 1.0 2>&1 | grep -E "OJO|Set|inflation|vigente|reposar"; bash '$KIT'/sesion.sh inflacion 1.5 2>&1 | grep -E "Set|inflation_radius"; cat '$K'/e2e/sombra/sombra_20261124/logs/cambios_de_parametros.txt'
touch $F/ROBOT_APAGADO
S "e9 · robot apagado: prepara y una" bash -c 'bash '$KIT'/sesion.sh prepara; echo | bash '$KIT'/sesion.sh una nav2'
rm -f $F/ROBOT_APAGADO
echo; echo "################ lo que quedó"; ls -la $K/e2e/sombra/sombra_20261124 $K/e2e/sombra/sombra_20261124/robusto $K/e2e/sombra/sombra_20261124/marcas $K/e2e/sombra/sombra_20261123/logs_robot $K/e2e/sombra/sombra_20261123/robot_ab
for r in $K/e2e/sombra/sombra_20261124/robusto/robusto_*; do echo "$(basename $r): ID_SOMBRA=$(cat $r/ID_SOMBRA.txt 2>/dev/null || echo NO) · $(ls $r | tr '\n' ' ')"; done
date; echo E2E_TERMINADO
