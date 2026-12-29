#!/bin/bash
# Regresión en el banco 2D: cruza_vano.py (original) frente a habilidad_cruce.py + seguridad_comun.py (descompuesto),
# desde las mismas salidas. Deben dar el mismo desenlace. 3-oct-2026. En el banco el simulador escucha /robot/cmd_vel
# (la copia de cruza_vano.py del banco ya lo tiene por defecto; la del robot usa /robot/move_base/cmd_vel).
#   bash prueba_regresion_cruce.sh "lat_cm:rumbo_deg ..."
set +u; source /opt/ros/humble/setup.bash; set -u
export ROS_DOMAIN_ID=40 RMW_IMPLEMENTATION=rmw_cyclonedds_cpp CYCLONEDDS_URI=file:///tmp/cyclone_estacion.xml
CCM=$(cd "$(dirname "$0")" && pwd); cd ~/summit_sim2d; N=0; IGUAL=0
for caso in $1; do
  LAT=${caso%%:*}; RUM=${caso##*:}
  P=$(python3 -c "
import math; ax,ay,eje=1.7345,-3.213,-89.8; th=math.radians(eje); vx,vy=-math.sin(th),math.cos(th)
print('%.3f %.3f %.1f' % (ax+$LAT/100*vx, ay+$LAT/100*vy, eje+$RUM))")
  bash summit_sim.sh pose "$P" >/dev/null 2>&1; sleep 3
  O=$(python3 cruza_vano.py --metros 1.50 --csv /tmp/reg_orig_${N}.csv 2>/dev/null | grep "cruce:" | sed 's/^cruce: //')
  bash summit_sim.sh pose "$P" >/dev/null 2>&1; sleep 3
  D=$(python3 "$CCM/habilidad_cruce.py" --cmd /robot/cmd_vel --metros 1.50 --csv /tmp/reg_desc_${N}.csv --json /tmp/reg_desc_${N}.json 2>/dev/null | grep "habilidad:" | sed 's/^habilidad: //')
  RO=$(echo "$O" | cut -d' ' -f1); RD=$(python3 -c "import json,sys; print(json.loads(sys.argv[1])['resultado'])" "$D" 2>/dev/null)
  RDN=${RD#SEGURIDAD:}
  echo "caso lat ${LAT} cm rumbo ${RUM}°"
  echo "   original:     $O"
  echo "   descompuesto: $D"
  [ "$RO" = "$RDN" ] && IGUAL=$((IGUAL+1)); N=$((N+1))
done
echo "→ mismo desenlace en $IGUAL de $N"
