#!/bin/bash
# 23-dic-2026 (noche del 22) · corre el GUION DEL KIT de verdad en el banco 2D ekf_1 (sólo simulación; sin robot ni modelos).
# Lo llama corre_zm.sh como TRAS=kitbanco/tras_kit.sh con el banco ya arrancado y el robot simulado en A.
#   KIT=viejo|nuevo  N=travesías  DEC_ESPERA=s
# Por travesía: robot a A (teletransporte + pose inicial), guion `corre B` con las variables de la sesión real
# (CRUCE_MODO=nav2, punto de paso 1.65 -1.8, SIN_ACUSE_PARA=1, marca de corte, espera de decisión), una «sombra» de
# palo que acusa el corte y contesta no_cruza, y al acabar la verdad del simulador. NUNCA se escribe «cruza».
set -u
NOMBRE=$1; B=$HOME/summit_sesiones/prep_20261124_ajuste/ekf_1; KB=$B/kitbanco; KIT=${KIT:-nuevo2}; N=${N:-3}
Q=$KB/corridas/$NOMBRE; mkdir -p $Q/ab; cp $B/marcas.txt $Q/ab/marcas.txt
sed "s#~/ab_p47#$Q/ab#g; s#ROS_DOMAIN_ID=47#ROS_DOMAIN_ID=201#; s#\$HOME/summit_sim2d_p47/cyclone_p47.xml#$B/cyclone_b201.xml#" $B/no_usado/summit_ab.sh > $Q/summit_ab_b201.sh
grep -c "ROS_DOMAIN_ID=201" $Q/summit_ab_b201.sh; grep -c "p47" $Q/summit_ab_b201.sh
LAT=$B/latido_kit_scan_latido.py; cp $B/latido_nuevo.py $LAT
nice -n 10 setsid nohup python3 $LAT > $Q/latido.log 2>&1 < /dev/null &
sleep 5; echo "latido: $(python3 $LAT edad 2>&1 | tail -1)"
KW=${KW:-1.0}; KV=${KV:-1.0}; LAT_S=${LAT_S:-0.07}; SEM=${SEM:-20261223}
( cd $B && nice -n 10 python3 $B/pon_ajuste.py $KW $KV $LAT_S $SEM ) 2>&1 | tail -n 1
[ -n "${MIDE_KW:-}" ] && ( cd $B && nice -n 10 python3 $B/mide_kw.py ) 2>&1 | tail -n 2
for i in $(seq 1 $N); do
  RUN=$Q/ab/robusto_$i; mkdir -p $RUN; MARCA=$Q/ab/CORTE_$i.json; rm -f $MARCA $MARCA.acuse $MARCA.decision
  ( cd $B && python3 -c "
import rclpy
from celda import Celda
rclpy.init(); c = Celda('amcl'); c.gira(2); c.tele(-0.019, 0.018, -1.5); c.gira(2); print('travesia $i · en A · verdad', c.verdad, '· AMCL', c.amcl); rclpy.shutdown()" ) 2>&1 | tail -1
  # sombra de palo: acusa el corte y, cuando el guion espera la decisión, escribe no_cruza
  ( for t in $(seq 1 600); do [ -f $MARCA ] && break; [ -f $RUN/resultado.txt ] && exit 0; sleep 0.5; done
    sleep 2; echo "acuse de palo $(date +%T)" > $MARCA.acuse
    for t in $(seq 1 240); do [ -f $MARCA.espera_decision ] && break; [ -f $RUN/resultado.txt ] && exit 0; sleep 0.5; done
    sleep 3; printf 'no_cruza' > $MARCA.decision.tmp && mv $MARCA.decision.tmp $MARCA.decision ) &
  SOMBRA=$!
  T0=$(date +%s)
  SUMMIT_DOMINIO=201 AB_DIR=$Q/ab SUMMIT_AB=$Q/summit_ab_b201.sh LATIDO=/tmp/latido_ekf1_nuevo.json LATIDO_PY=$LAT CMD_VEL=/robot/cmd_vel \
    AYUDANTE_PY=$KB/ayudante_ros.py NAV2_GUARDA=0 CRUCE_MODO=nav2 PASO_X=1.65 PASO_Y=-1.8 SIN_ACUSE_PARA=1 CORTE_MARCA=$MARCA \
    DECISION_ESPERA=${DEC_ESPERA:-60} ID_TRAVESIA=${NOMBRE}_$i RUN=$RUN LOG=$RUN/log.txt nice -n 10 bash $KB/kit_$KIT.sh corre B > $RUN/salida.txt 2>&1
  RC=$?; wait $SOMBRA 2>/dev/null
  V=$( cd $B && python3 -c "
import rclpy
from celda import Celda
rclpy.init(); c = Celda('amcl'); c.gira(2); print(c.verdad, '· AMCL', c.amcl, '· choque', c.choque); rclpy.shutdown()" 2>&1 | tail -1 )
  PASOS=$(grep -E '^[0-9:]+ +(paso|vano_antes): ' $RUN/log.txt | sed -E 's/^[0-9:]+ +//; s/ · en .* · a / a /; s/ del objetivo.*//' | tr '\n' ';')
  ALI=$(grep -oE 'error -?[0-9.]+° (≤|>) [0-9.]+°' $RUN/log.txt | tail -1)
  E=$( cd $B && nice -n 10 python3 $B/lee_estado.py 2 2>&1 | tail -n 1 | sed -E "s/.*error map->base frente a la verdad: ([0-9.]+ m -?[0-9.]+°).*/\1/" | cut -c1-60 )
  SA=$(grep -c "sin alinear" $RUN/log.txt 2>/dev/null)
  echo "FILA $NOMBRE $i kit=$KIT rc=$RC t=$(( $(date +%s) - T0 ))s · $(cut -c1-60 $RUN/resultado.txt 2>/dev/null) · $PASOS · alineación: $ALI · dados por llegados: $(grep -c 'lo doy por llegado' $RUN/log.txt) · verdad al acabar $V · loc $E · sin_alinear $SA · kw $KW"
done
for p in $(pgrep -u $(id -u) -f "ekf_1/[l]atido_kit_scan_latido.py"); do kill $p; done
