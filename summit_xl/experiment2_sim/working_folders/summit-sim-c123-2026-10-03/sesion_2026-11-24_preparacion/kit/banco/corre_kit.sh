#!/bin/bash
# Arnés de pruebas del kit del 24-nov en el banco 2D (dominio 47, cyclone a localhost, nice 10). Tarea «kit».
# El «robot» es la carpeta $ROB: lleva lo que despliega.sh subiría al robot y el summit_ab.sh / scan_latido.py del banco.
#   corre_kit.sh arranca teb|dwb robot|vano ET      banco arriba con ese controlador y ese mapa de Nav2; robot en A
#   corre_kit.sh una NOMBRE si|no [VAR=valor …]     vuelve a A y lanza `summit_ab_robusto.sh lanza B` con esas variables;
#                                                   «si» = hay sombra de mentira que acusa el corte; «no» = no hay nadie
#   corre_kit.sh seco NOMBRE [VAR=valor …]          la comprobación sin mover
#   corre_kit.sh para
set -u
K=$HOME/summit_sesiones/prep_20261124/kit; BK=$K/banco; ROB=$K/robot; KIT=$HOME/summit_sesiones/20261124
set +u; source /opt/ros/humble/setup.bash; source $HOME/summit_sim2d_v2/teb_ws/install/setup.bash; set -u
export ROS_DOMAIN_ID=47 RMW_IMPLEMENTATION=rmw_cyclonedds_cpp CYCLONEDDS_URI=file://$BK/cyclone_p47.xml
ENTORNO=(SUMMIT_DOMINIO=47 AB_DIR=$ROB/ab SUMMIT_AB=$ROB/summit_ab.sh LATIDO=/tmp/latido_kit47.json LATIDO_PY=$ROB/scan_latido.py
         CMD_VEL=/robot/cmd_vel CRUZA=$ROB/cruza_vano_v2.py FOTO_PY=$ROB/foto_costmap_puerta.py)
mata() { for p in $(pgrep -f "$1"); do kill $p 2>/dev/null; done; }
ACC=${1:?}; shift
case "$ACC" in
arranca)
  CTRL=$1; MAPA=$2; ET=$3
  case $MAPA in robot) FN=$BK/mapa_robot/rbk_2026_09_17_16_23_20.yaml;; vano) FN=$BK/mapa_fino/mapa_25mm_vano.yaml;; esac
  FM=$BK/mapa_fino/mapa_25mm_vano.yaml
  for f in summit_ab_robusto.sh cruza_vano_v2.py foto_params.sh foto_costmap_puerta.py; do cp -p $KIT/$f $ROB/; done   # lo que subiría despliega.sh
  ( cd $KIT && sha256sum summit_ab_robusto.sh cruza_vano_v2.py foto_params.sh foto_costmap_puerta.py ) > $K/corridas/huellas_$ET.txt
  export SIM_EXTRA="--ruido 0.005 --atipicos 0.03"
  python3 $BK/gen_params.py --base $BK/nav2_sim.yaml --teb $BK/p_controller_server_volcado17sep.yaml --mapa $FN --inflacion 1.5 --padding 0.02 --controlador $CTRL --salida $BK/params/$ET.yaml
  bash $BK/banco.sh arranca amcl $FM $FN $BK/params/$ET.yaml "-0.019 0.018 -1.5" $ET
  mata "prep_20261124/kit/robot/[s]can_latido.py"
  nice -n 10 setsid nohup python3 $ROB/scan_latido.py > $K/corridas/latido_$ET.log 2>&1 < /dev/null &
  sleep 3; echo "latido: $(python3 $ROB/scan_latido.py edad)" ;;
seco)
  N=$1; shift; mkdir -p $K/corridas/$N
  env "${ENTORNO[@]}" "$@" nice -n 10 bash $ROB/summit_ab_robusto.sh seco B 2>&1 | tee $K/corridas/$N/seco.txt ;;
una)
  N=$1; ACUSE=$2; shift 2; D=$K/corridas/$N; mkdir -p $D
  { echo "=== $N · $(date '+%F %T') · acuse: $ACUSE · variables: $* ==="
  ( cd $BK && python3 -c "
import rclpy
from celda import Celda
rclpy.init(); c = Celda('amcl'); c.gira(2); c.tele(-0.019, 0.018, -1.5); c.limpia(); print('en A · verdad', c.verdad, '· AMCL', c.amcl); rclpy.shutdown()" )
  } > $D/arnes.txt 2>&1
  nice -n 10 setsid nohup python3 $BK/verdad_log.py $D/verdad.csv > $D/verdad_log.log 2>&1 < /dev/null &
  echo $! > $D/verdad.pid
  rm -f $ROB/ab/CORTE_ALINEADO.json.acuse
  if [ "$ACUSE" = si ]; then nice -n 10 setsid nohup python3 $K/sombra_falsa.py $ROB/ab/CORTE_ALINEADO.json "$N" > $D/sombra_falsa.log 2>&1 < /dev/null & echo $! > $D/sombra.pid; fi
  T0=$(date +%s)
  env "${ENTORNO[@]}" CORTE_MARCA=$ROB/ab/CORTE_ALINEADO.json "$@" nice -n 10 bash $ROB/summit_ab_robusto.sh lanza B > $D/sigue.txt 2>&1
  echo "rc de lanza/sigue: $? · $(( $(date +%s) - T0 )) s" >> $D/arnes.txt
  R=$(readlink -f $ROB/ab/robusto_ultimo); echo "$R" > $D/carpeta_travesia.txt
  for _ in $(seq 1 30); do pgrep -f "[s]ummit_ab_robusto.sh corre" > /dev/null || break; sleep 1; done
  echo "proceso de la travesía tras FIN: $(pgrep -f "[s]ummit_ab_robusto.sh corre" | wc -l) (0 = terminó) · código de salida no visible (desacoplada) · resultado.txt: $(cat $R/resultado.txt 2>/dev/null | cut -c1-200)" >> $D/arnes.txt
  sleep 8      # ocho segundos más de verdad para ver si la base se queda quieta
  kill "$(cat $D/verdad.pid)" 2>/dev/null; [ -f $D/sombra.pid ] && kill "$(cat $D/sombra.pid)" 2>/dev/null
  python3 - $D/verdad.csv "$(basename $(cat $BK/log/ULTIMA 2>/dev/null || echo x))" >> $D/arnes.txt <<'PY'
import csv, sys
f = [r for r in csv.DictReader(open(sys.argv[1]))]
u = f[-1]; cola = f[-30:]      # ~6 s a 5 Hz
dx = max(float(r['x']) for r in cola) - min(float(r['x']) for r in cola); dy = max(float(r['y']) for r in cola) - min(float(r['y']) for r in cola)
dyaw = max(float(r['yaw']) for r in cola) - min(float(r['yaw']) for r in cola)
print('VERDAD del simulador · final x %s y %s yaw %s · sp final %s · sp máximo %.3f · holgura mínima %.3f · choque %s' % (u['x'], u['y'], u['yaw'], u['sp'], max(float(r['sp']) for r in f), min(float(r['holgura']) for r in f if r['holgura'] != 'nan'), u['choque']))
print('VERDAD · últimos %d renglones (~%.0f s): se movió %.3f m en x, %.3f m en y, %.1f° → base %s' % (len(cola), len(cola) / 5.0, dx, dy, dyaw, 'PARADA' if dx < 0.005 and dy < 0.005 and dyaw < 0.5 else 'EN MOVIMIENTO'))
print('VERDAD · cruzó según la verdad (sp final ≥ 0,40 y sin choque): %s' % (float(u['sp']) >= 0.40 and u['choque'] == '0'))
PY
  cp -p $R/log.txt $D/log.txt; cat $D/arnes.txt; echo; cat $D/log.txt ;;
para)
  mata "prep_20261124/kit/robot/[s]can_latido.py"; mata "prep_20261124/kit/banco/[v]erdad_log.py"; mata "prep_20261124/kit/[s]ombra_falsa.py"
  bash $BK/banco.sh para ;;
esac
