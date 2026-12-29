#!/bin/bash
# RViz en la pantalla de gpuedge para dar la pose inicial al Summit · 11-dic-2026. Se lanza EN gpuedge:
#   bash ~/summit_sesiones/20261211/rviz_renxi/rviz_renxi.sh abre     # puente + RViz (se apagan solos a las 2 h)
#   bash ~/summit_sesiones/20261211/rviz_renxi/rviz_renxi.sh estado   # sólo mira
#   bash ~/summit_sesiones/20261211/rviz_renxi/rviz_renxi.sh cierra   # cierra TODO lo que abrió, aquí y en el robot
# No mueve el robot. Lo único que llega al robot es la pose que una persona marca con «2D Pose Estimate».
# RViz y el puente corren en un dominio ROS local (loopback): nada de DDS por la red del laboratorio ni la WiFi.
# Con el robot sólo hay UNA sesión ssh. No toca el modo del robot, ni su reloj, ni sus contenedores.
set -u
D=$(dirname "$(readlink -f "$0")"); H=${SUMMIT_HOST:-summit-wifi}
MAPA=/home/ros/Desktop/extraccion_20260917/mapa/rbk_2026_09_17_16_23_20.yaml
TFS=/tmp/tfstatic_robot.yaml; [ -f "$TFS" ] || TFS=$D/tfstatic_robot.yaml
RVIZ0=/home/ros/Desktop/summit_estacion.rviz; RVIZ=$D/summit_renxi.rviz
LOC='set +u; source /opt/ros/humble/setup.bash; unset CYCLONEDDS_URI; export ROS_LOCALHOST_ONLY=1 ROS_DOMAIN_ID=87 RMW_IMPLEMENTATION=rmw_cyclonedds_cpp'
PIDS=$D/pids
vivo(){ [ -n "${1:-}" ] && kill -0 "$1" 2>/dev/null; }
mios(){ pgrep -f "[p]uente_estacion.py|[s]ummit_renxi.rviz|[p]uente_rviz_robot.py" | tr '\n' ' '; }

case "${1:-}" in
abre)
  [ -n "$(mios)" ] && { echo ">>> ya hay algo abierto (pids $(mios)): usa «estado» o «cierra»"; exit 1; }
  [ -f "$TFS" ] || { echo ">>> falta el fichero de transformadas fijas ($TFS)"; exit 1; }
  cp -n /tmp/tfstatic_robot.yaml "$D/tfstatic_robot.yaml" 2>/dev/null
  /usr/bin/python3 -c "import PIL, yaml, numpy" || { echo ">>> falta PIL, yaml o numpy en la estación"; exit 1; }
  ssh -o ConnectTimeout=8 -o BatchMode=yes $H true || { echo ">>> el robot no responde por ssh"; exit 1; }
  scp -q "$D/puente_rviz_robot.py" "$H:puente_rviz_robot.py" || { echo ">>> no pude subir el puente al robot"; exit 1; }
  # RViz: copia del diseño de la casa con la herramienta «2D Pose Estimate» publicando en /robot/initialpose
  /usr/bin/python3 - "$RVIZ0" "$RVIZ" <<'PY'
import sys
t = open(sys.argv[1]).read()
a = "  - Class: rviz_default_plugins/MoveCamera\n"
assert t.count(a) == 1
h = ("  - Class: rviz_default_plugins/SetInitialPose\n    Covariance x: 0.25\n    Covariance y: 0.25\n"
     "    Covariance yaw: 0.06853891909122467\n    Topic:\n      Depth: 5\n      Durability Policy: Volatile\n"
     "      History Policy: Keep Last\n      Reliability Policy: Reliable\n      Value: /robot/initialpose\n")
open(sys.argv[2], "w").write(t.replace(a, a + h))
PY
  : > "$PIDS"; rm -f "$D/estado.json"
  setsid nohup timeout 2h bash -c "$LOC; exec /usr/bin/python3 -u $D/puente_estacion.py $MAPA $TFS 7200" > "$D/puente.out" 2>&1 </dev/null &
  echo "puente $!" >> "$PIDS"
  cat > "$D/lanza_rviz.sh" <<EOF
#!/bin/bash
$LOC
export DISPLAY=:0 XAUTHORITY=/run/user/1000/gdm/Xauthority
[ -d /home/ros/robotnik_overlay/opt/ros/humble ] && export AMENT_PREFIX_PATH=/home/ros/robotnik_overlay/opt/ros/humble:\$AMENT_PREFIX_PATH
exec rviz2 -d $RVIZ
EOF
  chmod +x "$D/lanza_rviz.sh"
  setsid nohup timeout 2h "$D/lanza_rviz.sh" > "$D/rviz.log" 2>&1 </dev/null &
  echo "rviz $!" >> "$PIDS"
  echo "abierto $(date '+%H:%M:%S %Z') · se apaga solo a las 2 h" | tee "$D/abierto.txt"
  sleep 14; exec bash "$0" estado ;;

estado)
  echo "=== procesos de esta sesión en gpuedge"
  while read -r n p; do vivo "$p" && echo "  $n (pid $p): vivo" || echo "  $n (pid $p): NO corre"; done < "$PIDS" 2>/dev/null
  echo "  rviz2: $(pgrep -xc rviz2) · otros míos: $(mios)"
  echo "=== ventana en la pantalla (:0)"
  if command -v xwininfo >/dev/null; then DISPLAY=:0 XAUTHORITY=/run/user/1000/gdm/Xauthority xwininfo -root -tree 2>/dev/null | grep -i -c "rviz" | sed 's/^/  ventanas con «rviz» en el nombre: /'; else echo "  (sin xwininfo: no puedo contar ventanas)"; fi
  echo "  pantalla bloqueada: $(loginctl show-session "$(loginctl list-sessions --no-legend 2>/dev/null | awk '$3=="ros" && $4=="seat0"{print $1; exit}')" -p LockedHint --value 2>/dev/null || echo '?')"
  echo "=== puente (lo que llega del robot por ssh)"
  /usr/bin/python3 - "$D/estado.json" <<'PY'
import json, sys, math
try: e = json.load(open(sys.argv[1]))
except Exception as x: print("  sin estado todavía:", x); sys.exit(0)
print("  hora %s · ssh vivo: %s · líneas %s · última hace %s s · reconexiones %s" % (e.get("hora"), e.get("ssh_vivo"), e.get("lineas"), e.get("edad_ultima_s"), e.get("reconexiones")))
print("  en el robot: láser %s mensajes · tf %s · amcl_pose %s · suscriptores de /robot/initialpose: %s" % (e.get("nscan"), e.get("ntf"), e.get("namcl"), e.get("sub_initialpose_robot")))
print("  láser republicado aquí: %s · pongs %s" % (e.get("scans_publicados"), e.get("pongs")))
a = e.get("amcl")
if a: print("  amcl_pose del robot: x=%.3f y=%.3f yaw=%.1f° · sigma x=%.3f m, y=%.3f m, yaw=%.2f°" % (a[0], a[1], math.degrees(a[2]), math.sqrt(max(a[3], 0)), math.sqrt(max(a[4], 0)), math.degrees(math.sqrt(max(a[5], 0)))))
print("  poses marcadas y enviadas: %s · confirmadas por el robot: %s" % (e.get("poses_enviadas"), e.get("acks")))
print("  marcos móviles que llegan:", ", ".join(e.get("marcos_tf", [])[:12]))
PY
  echo "=== RViz en el dominio local"
  bash -c "$LOC; for t in /robot/initialpose /robot/top_laser/scan /estacion/map; do printf '  %s: ' \$t; timeout 6 ros2 topic info \$t 2>/dev/null | grep -E 'count' | tr '\n' ' '; echo; done"
  tail -4 "$D/puente.log" 2>/dev/null | sed 's/^/  log: /' ;;

cierra)
  echo "=== cierro lo de esta sesión en gpuedge"
  while read -r n p; do vivo "$p" && { kill "$p" 2>/dev/null; echo "  $n (pid $p): señal de fin"; }; done < "$PIDS" 2>/dev/null
  sleep 3
  for p in $(mios); do kill "$p" 2>/dev/null; echo "  resto (pid $p): señal de fin"; done
  sleep 2
  for p in $(mios); do kill -9 "$p" 2>/dev/null; echo "  resto (pid $p): forzado"; done
  echo "  quedan míos: [$(mios)] · rviz2: $(pgrep -xc rviz2)"
  echo "=== robot"
  ssh -o ConnectTimeout=8 -o BatchMode=yes $H 'for p in $(pgrep -f "[p]uente_rviz_robot.py"); do kill $p; echo "  puente del robot (pid $p): señal de fin"; done; sleep 1; echo "  puentes vivos en el robot: $(pgrep -f "[p]uente_rviz_robot.py" | wc -l)"; rm -f ~/puente_rviz_robot.py; echo "  fichero del puente borrado del robot"; echo "  $(bash ~/modo_foto.sh estado 2>/dev/null | head -1)"' || echo "  >>> el robot no responde: compruébalo cuando vuelva (el puente acaba solo al cortarse el ssh)"
  echo "=== otros canales de sesiones anteriores en gpuedge (NO los toco)"
  ps -eo pid,lstart,args | grep -E "[m]ap_server|[p]ub_tfstatic|[l]anza_estacion_map" | cut -c1-120 | sed 's/^/  /'
  echo "cerrado $(date '+%H:%M:%S %Z')" | tee "$D/cerrado.txt" ;;
*) sed -n 2,8p "$0" ;;
esac
