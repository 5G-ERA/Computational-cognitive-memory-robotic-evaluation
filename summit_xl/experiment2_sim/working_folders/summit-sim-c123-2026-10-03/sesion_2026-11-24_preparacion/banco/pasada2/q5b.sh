#!/bin/bash
# (pasada 2, 24-nov: q5.sh con CONTROLADOR=teb|dwb y MUNDO fijo en el vano corregido) Pregunta 5: el guion NUEVO del robot (summit_ab_robusto.sh del 23-nov, sin tocar) en el banco, con CRUCE_MODO=nav2.
#   bash q5.sh ETIQUETA robot|vano(MAPA) INFLACION PRE_X PRE_Y EJE
# El guion se adapta SÓLO por variables de entorno. summit_ab.sh y scan_latido.py son copias del banco con las rutas
# cambiadas (ab_p47 → q5/ab; /tmp/latido_p47.json → /tmp/latido_prep47.json).
set -u
B=$HOME/summit_sesiones/prep_20261124/banco; Q=$B/q5; ET=$1; MAPA=$2; INFL=$3; PX=$4; PY=$5; EJE=$6
mkdir -p $Q/ab; cp -n $B/marcas.txt $Q/ab/marcas.txt
[ -f $Q/summit_ab_prep.sh ] || sed 's#ab_p47#summit_sesiones/prep_20261124/banco/q5/ab#g; s#summit_sim2d_p47/cyclone_p47.xml#summit_sesiones/prep_20261124/banco/cyclone_p47.xml#' $B/summit_ab.sh > $Q/summit_ab_prep.sh
[ -f $Q/scan_latido.py ] || sed 's#/tmp/latido_p47.json#/tmp/latido_prep47.json#' $B/scan_latido.py > $Q/scan_latido.py
ruta() { case $1 in robot) echo $B/mapa_robot/rbk_2026_09_17_16_23_20.yaml;; vano) echo $B/mapa_fino/mapa_25mm_vano.yaml;; esac; }
FM=$B/mapa_fino/mapa_25mm_vano.yaml; FN=$(ruta $MAPA); RUN=$Q/ab/robusto_$ET; mkdir -p $RUN
export SIM_EXTRA="--ruido 0.005 --atipicos 0.03"
set +u; source /opt/ros/humble/setup.bash; source $HOME/summit_sim2d_v2/teb_ws/install/setup.bash; set -u
export ROS_DOMAIN_ID=47 RMW_IMPLEMENTATION=rmw_cyclonedds_cpp CYCLONEDDS_URI=file://$B/cyclone_p47.xml
{
echo "=== q5 $ET · $(date '+%F %T') · mapa $MAPA · inflación $INFL · pre-cruce ($PX, $PY) eje $EJE ==="
python3 $B/gen_params.py --base $B/nav2_sim.yaml --teb $B/p_controller_server_volcado17sep.yaml --mapa $FN --inflacion $INFL --padding 0.02 --controlador ${CONTROLADOR:-teb} --salida $B/params/q5_$ET.yaml
bash $B/banco.sh arranca amcl $FM $FN $B/params/q5_$ET.yaml "-0.019 0.018 -1.5" q5_$ET
cd $B && python3 -c "
import rclpy
from celda import Celda
rclpy.init(); c = Celda('amcl'); c.gira(2); c.tele(-0.019, 0.018, -1.5); print('pose inicial en A · verdad', c.verdad, '· AMCL', c.amcl); rclpy.shutdown()"
nice -n 10 setsid nohup python3 $Q/scan_latido.py > $RUN/latido.log 2>&1 < /dev/null &
nice -n 10 setsid nohup python3 $B/verdad_log.py $RUN/verdad.csv > $RUN/verdad_log.log 2>&1 < /dev/null &
sleep 4
echo "--- seco:"
SUMMIT_DOMINIO=47 AB_DIR=$Q/ab SUMMIT_AB=$Q/summit_ab_prep.sh LATIDO=/tmp/latido_prep47.json LATIDO_PY=$Q/scan_latido.py CMD_VEL=/robot/cmd_vel EJE=$EJE bash $B/summit_ab_robusto_20261123.sh seco B
echo "--- corre (CRUCE_MODO=nav2, PRE_X=$PX PRE_Y=$PY EJE=$EJE):"
} > $RUN/q5.txt 2>&1
SUMMIT_DOMINIO=47 AB_DIR=$Q/ab SUMMIT_AB=$Q/summit_ab_prep.sh LATIDO=/tmp/latido_prep47.json LATIDO_PY=$Q/scan_latido.py CMD_VEL=/robot/cmd_vel \
  CRUCE_MODO=nav2 PRE_X=$PX PRE_Y=$PY EJE=$EJE RUN=$RUN LOG=$RUN/log.txt nice -n 10 bash $B/summit_ab_robusto_20261123.sh corre B > $RUN/salida.txt 2>&1
echo "código de salida del guion: $?" >> $RUN/q5.txt
{
echo "--- verdad del simulador al acabar: $(tail -1 $RUN/verdad.csv) · choques apuntados por el simulador: $(grep -c CHOQUE $B/log/q5_$ET/sim2d.log)"
echo "--- sp máximo en la verdad: $(awk -F, 'NR>1 && $7>m {m=$7} END{print m}' m=-9 $RUN/verdad.csv)"
for p in $(pgrep -f "prep_20261124/banco/q5/[s]can_latido.py") $(pgrep -f "prep_20261124/banco/[v]erdad_log.py"); do kill $p; done
bash $B/banco.sh para; echo "=== fin $(date '+%T') ==="
} >> $RUN/q5.txt 2>&1
