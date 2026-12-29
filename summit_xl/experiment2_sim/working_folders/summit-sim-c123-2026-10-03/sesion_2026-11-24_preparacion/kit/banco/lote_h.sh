#!/bin/bash
# g3: el final con éxito del modo láser («LLEGÓ a DESTINO») con el guion definitivo. En este banco Nav2 no llega a B tras
# la puerta, así que el destino es la marca vano_despues, que queda a medio metro de donde acaba el cruce.
K=$HOME/summit_sesiones/prep_20261124/kit; BK=$K/banco; ROB=$K/robot; cd $K
bash corre_kit.sh arranca teb vano k6_teb_vano_final
set +u; source /opt/ros/humble/setup.bash; set -u
export ROS_DOMAIN_ID=47 RMW_IMPLEMENTATION=rmw_cyclonedds_cpp CYCLONEDDS_URI=file://$BK/cyclone_p47.xml
D=$K/corridas/g3_laser_llega_final; mkdir -p $D
( cd $BK && python3 -c "
import rclpy
from celda import Celda
rclpy.init(); c = Celda('amcl'); c.gira(2); c.tele(-0.019, 0.018, -1.5); c.limpia(); print('en A · verdad', c.verdad, '· AMCL', c.amcl); rclpy.shutdown()" ) > $D/arnes.txt 2>&1
nice -n 10 setsid nohup python3 $BK/verdad_log.py $D/verdad.csv > $D/verdad_log.log 2>&1 < /dev/null & VP=$!
rm -f $ROB/ab/CORTE_ALINEADO.json.acuse
nice -n 10 setsid nohup python3 $K/sombra_falsa.py $ROB/ab/CORTE_ALINEADO.json g3 > $D/sombra_falsa.log 2>&1 < /dev/null &
env SUMMIT_DOMINIO=47 AB_DIR=$ROB/ab SUMMIT_AB=$ROB/summit_ab.sh LATIDO=/tmp/latido_kit47.json LATIDO_PY=$ROB/scan_latido.py CMD_VEL=/robot/cmd_vel CRUZA=$ROB/cruza_vano_v2.py FOTO_PY=$ROB/foto_costmap_puerta.py \
  CORTE_MARCA=$ROB/ab/CORTE_ALINEADO.json SIN_ACUSE_PARA=1 FOTO_COSTMAP=1 nice -n 10 bash $ROB/summit_ab_robusto.sh lanza vano_despues > $D/sigue.txt 2>&1
echo "rc de lanza/sigue: $?" >> $D/arnes.txt
sleep 8; kill $VP; cp -p "$(readlink -f $ROB/ab/robusto_ultimo)/log.txt" $D/log.txt
echo "VERDAD del simulador · final $(tail -1 $D/verdad.csv) [hora,x,y,yaw,holgura,choque,sp] · sp máximo $(awk -F, 'NR>1 && $7>m {m=$7} END{print m}' m=-9 $D/verdad.csv)" >> $D/arnes.txt
echo "huella del guion usado: $(sha256sum $ROB/summit_ab_robusto.sh | cut -c1-16)" >> $D/arnes.txt
cat $D/arnes.txt $D/log.txt
bash corre_kit.sh para
echo LOTE_H_TERMINADO
