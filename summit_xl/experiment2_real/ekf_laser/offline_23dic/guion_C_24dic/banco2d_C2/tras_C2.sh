#!/bin/bash
# (VERSIÓN 2 del candidato C: programa ajuste_parada_v2.py y parada a mano) · 24-dic-2026 · banco 2D ekf_1 (SÓLO SIMULACIÓN; sin robot ni modelos; NUNCA se escribe «cruza») · CANDIDATO C del guion del kit.
# tras_kit_kw.sh + tras_cov.sh (23-dic) en un solo fichero, con añadidos: pasa al guion las variables del programa de
# ajuste (AJ_NODO, AJ_AXIAL), apunta la pose verdadera del simulador (verdad_log.py) y la nube de AMCL (cov_amcl.py) durante
# toda la celda, y con MATA_AJUSTE=s manda UN SIGTERM al programa de ajuste s segundos después de que aparezca.
#   KIT=nuevo2|nuevo3  N=travesías  AJ_NODO=0|1  AJ_AXIAL=0|1  MODELO_OMNI=0|1  ALFA5=valor  SEM=semilla  DEC_ESPERA=s
set -u
NOMBRE=$1; B=$HOME/summit_sesiones/prep_20261124_ajuste/ekf_1; KB=$B/kitbanco; KIT=${KIT:-nuevo3}; N=${N:-3}
Q=$KB/corridas/$NOMBRE; mkdir -p $Q/ab; cp $B/marcas.txt $Q/ab/marcas.txt
sed "s#~/ab_p47#$Q/ab#g; s#ROS_DOMAIN_ID=47#ROS_DOMAIN_ID=201#; s#\$HOME/summit_sim2d_p47/cyclone_p47.xml#$B/cyclone_b201.xml#" $B/no_usado/summit_ab.sh > $Q/summit_ab_b201.sh
grep -c "ROS_DOMAIN_ID=201" $Q/summit_ab_b201.sh; grep -c "p47" $Q/summit_ab_b201.sh
echo "GUION kit_$KIT.sh $(sha256sum $KB/kit_$KIT.sh | cut -c1-16) · ajuste_parada_v2.py $(sha256sum $KB/ajuste_parada_v2.py 2>/dev/null | cut -c1-16) · AJ_NODO ${AJ_NODO:-0} · AJ_AXIAL ${AJ_AXIAL:-0} · MATA_AJUSTE «${MATA_AJUSTE:-}»"
vivos() { c=0; for p in $(pgrep -u $(id -u) -f "nav2_amcl/[a]mcl"); do tr "\0" "\n" < /proc/$p/environ 2>/dev/null | grep -qx ROS_DOMAIN_ID=201 && c=$((c+1)); done; echo $c; }
if [ "${MODELO_OMNI:-0}" = 1 ]; then
  echo "MODELO antes: $(timeout 8 ros2 param get /robot/amcl robot_model_type 2>&1 | tail -1) · amcl vivos $(vivos)"
  echo "MODELO orden: $(timeout 12 ros2 param set /robot/amcl robot_model_type nav2_amcl::OmniMotionModel 2>&1 | tail -1)"
  sleep 2
  echo "MODELO despues: $(timeout 8 ros2 param get /robot/amcl robot_model_type 2>&1 | tail -1) · amcl vivos $(vivos)"
else
  echo "MODELO sin cambio: $(timeout 8 ros2 param get /robot/amcl robot_model_type 2>&1 | tail -1) · amcl vivos $(vivos)"
fi
if [ -n "${ALFA5:-}" ]; then
  echo "ALFA5 antes: $(timeout 8 ros2 param get /robot/amcl alpha5 2>&1 | tail -1)"
  echo "ALFA5 orden: $(timeout 12 ros2 param set /robot/amcl alpha5 $ALFA5 2>&1 | tail -1)"
  sleep 2
  echo "ALFA5 despues: $(timeout 8 ros2 param get /robot/amcl alpha5 2>&1 | tail -1) · amcl vivos $(vivos)"
fi
LAT=$B/latido_kit_scan_latido.py; cp $B/latido_nuevo.py $LAT
nice -n 10 setsid nohup python3 $LAT > $Q/latido.log 2>&1 < /dev/null &
sleep 5; echo "latido: $(python3 $LAT edad 2>&1 | tail -1)"
KW=${KW:-1.0}; KV=${KV:-1.0}; LAT_S=${LAT_S:-0.07}; SEM=${SEM:-20261224}
( cd $B && nice -n 10 python3 $B/pon_ajuste.py $KW $KV $LAT_S $SEM ) 2>&1 | tail -n 1
rm -f $B/corridas/$NOMBRE.cov.tsv $B/corridas/$NOMBRE.verdad.tsv
nice -n 10 python3 $B/cov_amcl.py $B/corridas/$NOMBRE.cov.tsv > /dev/null 2>&1 &
CP=$!
nice -n 10 python3 $KB/verdad_log.py $B/corridas/$NOMBRE.verdad.tsv > /dev/null 2>&1 &
VP=$!
for i in $(seq 1 $N); do
  RUN=$Q/ab/robusto_$i; mkdir -p $RUN; MARCA=$Q/ab/CORTE_$i.json; rm -f $MARCA $MARCA.acuse $MARCA.decision
  ( cd $B && python3 -c "
import rclpy
from celda import Celda
rclpy.init(); c = Celda('amcl'); c.gira(2); c.tele(-0.019, 0.018, -1.5); c.gira(2); print('travesia $i · en A · verdad', c.verdad, '· AMCL', c.amcl); rclpy.shutdown()" ) 2>&1 | tail -1
  # sombra de palo: acusa el corte y, cuando el guion espera la decisión, escribe no_cruza
  ( for t in $(seq 1 1200); do [ -f $MARCA ] && break; [ -f $RUN/resultado.txt ] && exit 0; sleep 0.25; done
    date +%s.%N > $RUN/t_marca_vista.txt
    sleep 2; echo "acuse de palo $(date +%T)" > $MARCA.acuse
    for t in $(seq 1 240); do [ -f $MARCA.espera_decision ] && break; [ -f $RUN/resultado.txt ] && exit 0; sleep 0.5; done
    sleep 3; printf 'no_cruza' > $MARCA.decision.tmp && mv $MARCA.decision.tmp $MARCA.decision ) &
  SOMBRA=$!
  if [ -n "${MATA_AJUSTE:-}" ] && [ $i = 1 ]; then     # UNA señal, sólo en la primera travesía, al python del programa (no a timeout)
    ( P=""; for t in $(seq 1 3000); do P=$(pgrep -u $(id -u) -f "^python3 $KB/ajuste_parada_v2.py" | head -n 1); [ -n "$P" ] && break; [ -f $RUN/resultado.txt ] && exit 0; sleep 0.1; done
      [ -n "$P" ] || exit 0
      # (v2) se actúa cuando la base de VERDAD ya ha girado más de 0,5° desde que apareció el programa (está moviendo);
      # MATA_AJUSTE=term → un SIGTERM al python del programa · MATA_AJUSTE=para → `bash guion para`, como lo haría una persona
      VT=$B/corridas/$NOMBRE.verdad.tsv; Y0=$(tail -n 1 $VT | cut -f4); GIRA=0
      for t in $(seq 1 400); do Y=$(tail -n 1 $VT | cut -f4); awk -v a="$Y" -v b="$Y0" 'BEGIN { d = a - b; if (d < 0) d = -d; exit !(d > 0.5 && d < 300) }' && { GIRA=1; break; }; [ -f $RUN/resultado.txt ] && break; sleep 0.05; done
      [ $GIRA = 1 ] || { echo "no_actuo: la base no llegó a girar 0,5° con el programa en marcha" > $RUN/t_mata_no.txt; exit 0; }
      date +%s.%N > $RUN/t_mata.txt
      if [ "$MATA_AJUSTE" = para ]; then
        SUMMIT_DOMINIO=201 AB_DIR=$Q/ab CMD_VEL=/robot/cmd_vel CORTE_MARCA=$MARCA bash $KB/kit_$KIT.sh para > $RUN/para.txt 2>&1
        echo "PARA a mano · volvió a las $(date +%s.%N) con salida $?" >> $RUN/t_mata.txt
      else kill -TERM $P; echo "SIGTERM al pid $P" >> $RUN/t_mata.txt; fi ) &
    MATA=$!
  fi
  T0=$(date +%s); date +%s.%N > $RUN/t_inicio.txt
  SUMMIT_DOMINIO=201 AB_DIR=$Q/ab SUMMIT_AB=$Q/summit_ab_b201.sh LATIDO=/tmp/latido_ekf1_nuevo.json LATIDO_PY=$LAT CMD_VEL=/robot/cmd_vel \
    AYUDANTE_PY=$KB/ayudante_ros.py NAV2_GUARDA=0 CRUCE_MODO=nav2 PASO_X=1.65 PASO_Y=-1.8 SIN_ACUSE_PARA=1 CORTE_MARCA=$MARCA \
    AJUSTE_NODO=${AJ_NODO:-0} AJUSTE_AXIAL=${AJ_AXIAL:-0} AJUSTE_PY=$KB/ajuste_parada_v2.py \
    DECISION_ESPERA=${DEC_ESPERA:-60} ID_TRAVESIA=${NOMBRE}_$i RUN=$RUN LOG=$RUN/log.txt nice -n 10 bash $KB/kit_$KIT.sh corre B > $RUN/salida.txt 2>&1
  RC=$?; date +%s.%N > $RUN/t_fin.txt; wait $SOMBRA 2>/dev/null; [ -n "${MATA:-}" ] && wait $MATA 2>/dev/null; MATA=""
  V=$( cd $B && python3 -c "
import rclpy
from celda import Celda
rclpy.init(); c = Celda('amcl'); c.gira(2); print(c.verdad, '· AMCL', c.amcl, '· choque', c.choque); rclpy.shutdown()" 2>&1 | tail -1 )
  PASOS=$(grep -E '^[0-9:]+ +(paso|vano_antes): ' $RUN/log.txt | sed -E 's/^[0-9:]+ +//; s/ · en .* · a / a /; s/ del objetivo.*//' | tr '\n' ';')
  ALI=$(grep -oE 'error -?[0-9.]+° (≤|>) [0-9.]+°' $RUN/log.txt | tail -1)
  E=$( cd $B && nice -n 10 python3 $B/lee_estado.py 2 2>&1 | tail -n 1 | sed -E "s/.*error map->base frente a la verdad: ([0-9.]+ m -?[0-9.]+°).*/\1/" | cut -c1-60 )
  SA=$(grep -c "sin alinear" $RUN/log.txt 2>/dev/null)
  AJL=$(grep -h "    ajuste" $RUN/log.txt | sed -E 's/^[0-9:]+ +//' | tr '\n' ';' | cut -c1-420)
  echo "FILA $NOMBRE $i kit=$KIT rc=$RC t=$(( $(date +%s) - T0 ))s · $(cut -c1-60 $RUN/resultado.txt 2>/dev/null) · $PASOS · alineación: $ALI · dados por llegados: $(grep -c 'lo doy por llegado' $RUN/log.txt) · verdad al acabar $V · loc $E · sin_alinear $SA · kw $KW · $AJL"
done
kill -INT $CP $VP 2>/dev/null; sleep 1; kill $CP $VP 2>/dev/null
for p in $(pgrep -u $(id -u) -f "ekf_1/[l]atido_kit_scan_latido.py"); do kill $p; done
echo "MODELO al acabar: amcl vivos $(vivos)"
