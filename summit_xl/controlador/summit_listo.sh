#!/bin/bash
# Summit XL · deja la sesión lista con un comando, desde gpuedge. 18-sep-2026; rehecho el 25-sep.
#
#   bash ~/Desktop/summit_listo.sh            # comprueba y arregla lo que falte (robot + estación + RViz)
#   bash ~/Desktop/summit_listo.sh estado     # sólo mira: dice qué haría, no toca nada
#   bash ~/Desktop/summit_listo.sh para       # cierra lo de la estación (RViz, relés); el robot no se toca
#   SOLO_ROBOT=1 bash ~/Desktop/summit_listo.sh   # 29-oct: deja el robot en MODO FOTO si lo está (WiFi limpia: el
#                                             # 8-oct sacó 122 KB/s de multicast de la radio y el mando dejó de ir con
#                                             # lag) y se salta lo de la estación (relé, mapa, escucha, RViz), que en
#                                             # ese modo no ve al robot. Todo lo del robot se comprueba y arregla igual.
#
# 4-nov: el latido y el vigilante del láser se lanzan con la CYCLONEDDS_URI de los contenedores (paso 5). El 29-oct, en
# modo foto, se lanzaron sin ella, no veían el scan y el vigilante reinició el conversor en falso; hubo que relanzarlos
# a mano. Un latido o un vigilante vivos que no la lleven se relanzan.
#
# Cada paso lleva el porqué de la trampa que evita. Están medidas el 17, el 18, el 22 y el 25 de septiembre de
# 2026, y cada una costó entre cinco y veinte minutos de sesión con alguien delante del robot.
#
# 25-sep: esta versión existe porque la anterior MENTÍA. `estado` no existía —cualquier argumento que no fuera
# `para` ejecutaba todos los arreglos— y cuatro comprobaciones ponían ✓ con la cosa rota: «tf 0 · scan 0», «Nav2
# 6/9», el relé contado como «0\n0» y el mapa leído de un log de una semana antes. Una lista que se pone verde
# estando rota es peor que no tenerla: quita las ganas de mirar. Regla de ahora: ✓ sólo si es verdad, ✗ si está
# roto y bloquea, ! si está mal pero no bloquea el experimento. Al final, resumen y código de salida.
set -u
H=summit-wifi
ENV='set +u; source /opt/ros/humble/setup.bash; export ROS_DOMAIN_ID=39 RMW_IMPLEMENTATION=rmw_cyclonedds_cpp'
EST="$ENV CYCLONEDDS_URI=file:///tmp/cyclone_estacion.xml"
MAPA=/home/ros/Desktop/extraccion_20260917/mapa/rbk_2026_09_17_16_23_20.yaml
RVIZ=/home/ros/Desktop/summit_estacion.rviz
NAV="controller_server planner_server behavior_server bt_navigator waypoint_follower velocity_smoother smoother_server amcl map_server"
FALLOS=0; AVISOS=0
ok()   { printf '  \033[32m✓\033[0m %s\n' "$*"; }
mal()  { printf '  \033[31m✗\033[0m %s\n' "$*"; FALLOS=$((FALLOS+1)); }
aviso(){ printf '  \033[33m!\033[0m %s\n' "$*"; AVISOS=$((AVISOS+1)); }
tocar(){ printf '  \033[33m→\033[0m %s\n' "$*"; }
rob()  { ssh -o ConnectTimeout=8 -o BatchMode=yes $H "$ENV; $1" 2>/dev/null; }
# pgrep con clase de caracteres: un patrón literal casa con el propio pgrep y con el shell que lo lanza, y entonces
# `pkill -f` mata su propia sesión SSH (pasó dos veces el 17 y el 18). [x]yz nunca casa consigo mismo.
# Y `pgrep -c` IMPRIME 0 y ADEMÁS sale con 1 cuando no hay nada: con `|| echo 0` salía «0\n0», que no es «0», y el
# guion daba el relé por vivo y no lo arrancaba (25-sep). Por eso se captura y se sustituye, no se encadena.
vivos(){ local n; n=$(pgrep -fc "$1" 2>/dev/null); echo "${n:-0}"; }

ACC=${1:-arregla}
case "$ACC" in arregla|estado|para) ;; *) sed -n '4,6p' "$0"; exit 2;; esac
# arregla → hace el cambio. estado → dice qué haría. Toda acción que cambie algo pasa por aquí.
arregla(){ [ "$ACC" = arregla ]; }

[ "$ACC" = para ] && {
  for p in $(pgrep -x rviz2) $(pgrep -f "[p]ub_tfstatic.py") $(pgrep -f "[l]anza_estacion_map.sh") $(pgrep -f "nav2_map_server/[m]ap_server"); do kill $p 2>/dev/null; done
  sleep 1; ok "estación cerrada (rviz $(vivos "^[r]viz2"), relés $(vivos "[p]ub_tfstatic.py")); el robot sigue como estaba"; exit 0; }

[ "$ACC" = estado ] && echo "(modo estado: miro y digo qué haría; no toco nada)"

echo "=== 1) robot en red"
ssh -o ConnectTimeout=6 -o BatchMode=yes $H true 2>/dev/null || { mal "no responde: enciéndelo y espera; la WiFi puede tardar hasta 10 min en asociarse"; exit 1; }
ok "responde · $(rob 'uptime | grep -oE "up [^,]*"')"

# 1b) modo del DDS. El «modo foto» (eno1 primero) deja al robot conduciéndose fuera del laboratorio pero
# INVISIBLE para la estación, y sobrevive a un reinicio porque vive en ros_config.env. Su vuelta automática
# NO sobrevive: es un sleep y un reinicio se lo lleva (pasó el 22-sep).
MODO=$(rob 'bash ~/modo_foto.sh estado 2>/dev/null | head -1 | cut -d" " -f2')
if [ "${MODO:-lab}" = foto ] && [ "${SOLO_ROBOT:-0}" != 1 ]; then
  if arregla; then
    tocar "el robot está en MODO FOTO (DDS por la LAN interna): lo devuelvo a modo laboratorio"
    rob 'bash ~/modo_foto.sh lab' | sed 's/^/    /'; sleep 4
  else
    mal "el robot está en MODO FOTO: la estación no lo verá. Arreglo: ssh $H 'bash ~/modo_foto.sh lab'"
  fi
fi
MODO=$(rob 'bash ~/modo_foto.sh estado 2>/dev/null | head -1 | cut -d" " -f2')
if [ "${SOLO_ROBOT:-0}" = 1 ] && [ "${MODO:-?}" = foto ]; then
  ok "modo DDS: foto, a propósito (SOLO_ROBOT=1): WiFi limpia; la estación no verá al robot y los pasos 6-8 se saltan"
else
  [ "${MODO:-?}" = lab ] && ok "modo DDS: lab" || { [ "$ACC" = estado ] || mal "modo DDS: ${MODO:-?}"; }
fi

echo "=== 2) reloj  ·  si está mal, la odometría explota"
# El robot arranca con el reloj en 2023 y sus contenedores YA en marcha. Ponerlo entonces mete un salto de tiempo en
# el controlador y la odometría se va a decenas de miles de metros: 2235 m el 17-sep, 41078 m el 18-sep. Por eso el
# paso 3 va SIEMPRE después de tocar el reloj, no sólo cuando se ve raro.
ANIO=$(rob 'date +%Y')
if [ "${ANIO:-0}" -lt 2026 ]; then
  mal "reloj en $ANIO · ponlo TÚ (pide contraseña de sudo del robot) y vuelve a lanzar esto:"
  echo "      ssh -t $H \"sudo date -u -s '\$(date -u '+%F %T')' && date\""
  exit 1
fi
ok "reloj $(rob 'date "+%F %H:%M"')"

echo "=== 3) odometría"
OD=$(rob 'timeout 5 ros2 topic echo --once /robot/robotnik_base_control/odom --field pose.pose.position 2>/dev/null | grep -E "^\s*(x|y):" | awk "{printf \"%.1f \", \$2}"')
GRANDE=$(python3 -c "
v='''${OD:-999 999}'''.split()
print(1 if not v or max(abs(float(x)) for x in v) > 50 else 0)" 2>/dev/null || echo 1)
# El umbral es 50 m, no 5: tras mover el robot a mano la odometría marca metros de verdad (-3,4 el 25-sep) y eso no
# es un fallo. Lo que delata el salto de reloj son decenas de miles de metros.
if [ "$GRANDE" = 1 ]; then
  if arregla; then
    tocar "odometría en ($OD) → reseteando"
    # OJO con el tipo: es SetOdometry (no set_odometry) y la petición es un geometry_msgs/Pose completo, no x/y/z sueltos.
    rob "timeout 20 ros2 service call /robot/robotnik_base_control/set_odometry robotnik_msgs/srv/SetOdometry '{pose: {position: {x: 0.0, y: 0.0, z: 0.0}, orientation: {x: 0.0, y: 0.0, z: 0.0, w: 1.0}}}'" | grep -q "success=True" && ok "odometría a cero" || mal "el reseteo falló: míralo antes de mover el robot"
  else
    mal "odometría en ($OD): hay que resetearla (salto de reloj)"
  fi
else
  ok "odometría ($OD)"
fi

echo "=== 4) base y sensores"
PRE=$(rob 'bash ~/summit_ab.sh pre 2>&1' | grep -E "maestro:|SYNC|statusword|láser:|odom:")
echo "$PRE" | sed 's/^/  /' | head -8
ND=$(echo "$PRE" | grep -c "Operation Enabled")
# Tras recrear base-hw un drive puede leer 0x0237 unos segundos mientras termina de habilitarse (25-sep): se avisa,
# no se bloquea; relee con `estado` antes de mover.
NS=$(echo "$PRE" | grep -c "seta pulsada")
if [ "$ND" = 4 ]; then ok "los 4 drives en Operation Enabled"
elif [ "$NS" -gt 0 ]; then aviso "la SETA está pulsada ($NS drives en Switch On Disabled): suéltala antes de mover. No es un fallo del arranque"
else aviso "sólo $ND de 4 drives en Operation Enabled: relee con «estado» antes de mover"; fi

echo "=== 5) latido del láser y vigilante  ·  en el robot"
# La sonda `ros2 topic echo` desde el host da 0 con el scan fluyendo (medido el 17-sep: 10 reinicios del conversor,
# la mayoría en falso). El latido es un nodo persistente y es lo que mira summit_cruce.sh.
# 4-nov (medido el 29-oct): los contenedores llevan una CYCLONEDDS_URI —en modo foto, «cable primero»— y un proceso del
# HOST sin ella recibe la odometría (mensajes pequeños) pero NO el scan. El latido lanzado así no veía el láser, y el
# vigilante, que lee el latido, reinició el conversor nube→scan en falso a las 17:43: en un cruce deja sin láser a Nav2
# y a cruza_vano. Los dos se lanzan ahora con la URI del contenedor de Nav2 —la misma lectura que hace
# summit_ab_robusto.sh— y, si ya corren sin ella, se relanzan: un latido sin URI está ciego aunque esté vivo.
# Si el robot no da la URI (sin docker o sin el contenedor), se lanza como antes, sin ella.
URI_ROB='U=$(docker exec nav-loc-navigation-1 printenv CYCLONEDDS_URI 2>/dev/null); [ -n "$U" ] && export CYCLONEDDS_URI="$U"'
# con_uri PATRON → OK (corre y lleva una CYCLONEDDS_URI) · SIN_URI (corre sin ella) · NO (no corre) · SIN_DOCKER (el
# robot no da la URI). El patrón va con clase de caracteres para no casar con el propio pgrep ni con el shell remoto.
con_uri(){ rob "U=\$(docker exec nav-loc-navigation-1 printenv CYCLONEDDS_URI 2>/dev/null); p=\$(pgrep -f '$1' | head -1); if [ -z \"\$U\" ]; then echo SIN_DOCKER; elif [ -z \"\$p\" ]; then echo NO; elif tr '\\0' '\\n' < /proc/\$p/environ 2>/dev/null | grep -q '^CYCLONEDDS_URI='; then echo OK; else echo SIN_URI; fi"; }
lanza_latido(){ ssh -o BatchMode=yes $H "$ENV; $URI_ROB; setsid nohup python3 ~/scan_latido.py >/dev/null 2>&1 </dev/null &"; sleep 6; }
lanza_vigilante(){ ssh -o BatchMode=yes $H "$ENV; $URI_ROB; setsid nohup bash /home/robot/vigila_scan.sh >/dev/null 2>&1 </dev/null &"; sleep 2; }
LU=$(con_uri '[s]can_latido.py$')
if [ "${LU:-NO}" = SIN_URI ]; then
  arregla && { tocar "el latido corre SIN la CYCLONEDDS_URI de los contenedores (ciego al scan): lo relanzo con ella"; rob 'pkill -f "[s]can_latido.py$"; sleep 1'; lanza_latido; } \
    || mal "el latido corre SIN la CYCLONEDDS_URI de los contenedores: no ve el scan (29-oct); «arregla» lo relanza"
elif [ "${LU:-NO}" = NO ] || [ "$(rob 'n=$(pgrep -fc "scan_latido.py$"); echo ${n:-0}')" = 0 ]; then
  arregla && { tocar "arrancando latido (con la CYCLONEDDS_URI de los contenedores)"; lanza_latido; } || mal "el latido no corre"
fi
VU=$(con_uri '^bash /home/robot/vigila_scan.sh')
if [ "${VU:-NO}" = SIN_URI ]; then
  arregla && { tocar "el vigilante corre SIN la CYCLONEDDS_URI (relanzaría el latido ciego): lo relanzo con ella"; rob 'pkill -f "^bash /home/robot/[v]igila_scan.sh"; sleep 1'; lanza_vigilante; } \
    || mal "el vigilante del scan corre SIN la CYCLONEDDS_URI de los contenedores; «arregla» lo relanza"
elif [ "${VU:-NO}" = NO ] || [ "$(rob 'n=$(pgrep -fc "^bash /home/robot/vigila_scan.sh"); echo ${n:-0}')" = 0 ]; then
  arregla && { tocar "arrancando vigilante del scan (con la CYCLONEDDS_URI de los contenedores)"; lanza_vigilante; } || mal "el vigilante del scan no corre"
fi
LAT=$(rob 'python3 ~/scan_latido.py edad')
ESC=$(echo "$LAT" | grep -oE "scan [0-9.]+" | awk '{print $2}')
python3 -c "import sys; sys.exit(0 if float('${ESC:-999}') < 3 else 1)" 2>/dev/null && ok "latido: $LAT" || mal "láser mudo o latido parado: $LAT"

if [ "${SOLO_ROBOT:-0}" != 1 ]; then
echo "=== 6) estación: DDS, transformadas fijas y mapa"
# /tmp se limpia entre arranques de gpuedge y se lleva por delante los tres ficheros de la estación.
[ -f /tmp/cyclone_estacion.xml ] || { tocar "recreando /tmp/cyclone_estacion.xml"; printf '<CycloneDDS><Domain><General><Interfaces><NetworkInterface name="enp6s0"/></Interfaces><AllowMulticast>true</AllowMulticast></General></Domain></CycloneDDS>\n' > /tmp/cyclone_estacion.xml; }
if [ "$(vivos "python3 /tmp/[p]ub_tfstatic.py")" = 0 ]; then
  if arregla; then
    tocar "capturando las transformadas fijas del robot y republicándolas"
    # /tf_static es transient_local y su único envío NO cruza el enlace: sin esto RViz no dibuja ni el robot ni el láser.
    ssh -o BatchMode=yes $H "$ENV; timeout 12 ros2 topic echo --once --qos-durability transient_local --qos-reliability reliable /tf_static" 2>/dev/null > /tmp/tfstatic_robot.yaml
    # `ros2 topic echo --once` cierra con una línea `---`, y eso es un SEGUNDO documento YAML que revienta safe_load.
    python3 - <<'PY'
t = open("/tmp/tfstatic_robot.yaml").read()
open("/tmp/tfstatic_robot.yaml", "w").write(t.split("\n---\n")[0])
PY
    N=$(grep -c child_frame_id /tmp/tfstatic_robot.yaml)
    [ "$N" -gt 0 ] || { mal "no se capturaron transformadas fijas"; exit 1; }
    setsid nohup timeout 4h bash -c "$EST; python3 /tmp/pub_tfstatic.py /tmp/tfstatic_robot.yaml" > /tmp/tfstatic.log 2>&1 </dev/null &
    sleep 5
  fi
fi
[ "$(vivos "python3 /tmp/[p]ub_tfstatic.py")" -gt 0 ] && ok "relé de transformadas fijas vivo · $(tail -1 /tmp/tfstatic.log 2>/dev/null | grep -oE 'republicando [0-9]+' || echo '?')" || mal "relé de transformadas fijas parado: RViz no pintará robot ni láser"
# El mapa se comprueba por su ciclo de vida: contar «Activating» en el log daba por bueno un log de hacía una semana.
mapa_activo(){ bash -c "$EST; timeout 8 ros2 lifecycle get /map_server 2>/dev/null" | grep -c "active \[3\]"; }
if [ "$(vivos "nav2_map_server/[m]ap_server")" = 0 ] || [ "$(mapa_activo)" = 0 ]; then
  if arregla; then
    tocar "sirviendo el mapa como /estacion/map"
    for p in $(pgrep -f "nav2_map_server/[m]ap_server") $(pgrep -f "[l]anza_estacion_map.sh"); do kill $p 2>/dev/null; done; sleep 1
    # Lanzar esto EN LÍNEA por SSH falla (la sesión muere con 255 antes de arrancarlo): va en su propio script.
    cat > /tmp/lanza_estacion_map.sh <<EOF
#!/bin/bash
$EST
ros2 run nav2_map_server map_server --ros-args -p yaml_filename:=$MAPA -p topic_name:=/estacion/map -p frame_id:=robot_map &
sleep 5
ros2 lifecycle set /map_server configure     # el nodo se llama /map_server: -r __node:= NO lo renombra
ros2 lifecycle set /map_server activate
wait
EOF
    chmod +x /tmp/lanza_estacion_map.sh
    setsid nohup /tmp/lanza_estacion_map.sh > /tmp/estacion_map.log 2>&1 </dev/null &
    sleep 12
  fi
fi
[ "$(mapa_activo)" -gt 0 ] && ok "mapa de la estación activo (/estacion/map)" || mal "mapa de la estación NO activo: RViz sin mapa"

echo "=== 7) ¿recibe la estación los datos del robot?  ·  25 s"
# Sondas cortas (`ros2 topic echo` de 4 s) dan cero con el dato fluyendo: es un participante nuevo que no ha
# terminado de descubrir. Esto escucha 25 s con un nodo propio. Y el resultado NO bloquea: lo que llega a la
# estación es una afirmación sobre el ENLACE, no sobre el robot (ficha «Arranque de sesión», 19-sep). El 25-sep la
# recepción fue de 0 a ~50 % y vuelta a 0 con el robot quieto y sin tocar nada: la WiFi va a ratos.
cat > /tmp/escucha_estacion.py <<'PY'
import sys, time, rclpy
from tf2_msgs.msg import TFMessage
from nav_msgs.msg import Odometry
from sensor_msgs.msg import LaserScan
from rclpy.qos import QoSProfile, ReliabilityPolicy
rclpy.init(); n = rclpy.create_node("summit_listo_escucha")
c = {"tf": 0, "odom": 0, "scan": 0}
rel = QoSProfile(depth=100, reliability=ReliabilityPolicy.RELIABLE)
be = QoSProfile(depth=5, reliability=ReliabilityPolicy.BEST_EFFORT)
n.create_subscription(TFMessage, "/tf", lambda m: c.__setitem__("tf", c["tf"] + 1), rel)
n.create_subscription(Odometry, "/robot/robotnik_base_control/odom", lambda m: c.__setitem__("odom", c["odom"] + 1), be)
n.create_subscription(LaserScan, "/robot/top_laser/scan", lambda m: c.__setitem__("scan", c["scan"] + 1), be)
T = float(sys.argv[1]) if len(sys.argv) > 1 else 25
t0 = time.time()
while time.time() - t0 < T:
    rclpy.spin_once(n, timeout_sec=0.2)
print(c["tf"], c["odom"], c["scan"])
PY
read TFN ODN SCN <<<"$(bash -c "$EST; python3 /tmp/escucha_estacion.py 25" 2>/dev/null | tail -1)"
TFN=${TFN:-0}; ODN=${ODN:-0}; SCN=${SCN:-0}
POD=$(( ODN * 100 / 1250 )); PSC=$(( SCN * 100 / 125 ))     # odom ~50 Hz y scan ~5 Hz en el robot
if [ "$POD" -ge 50 ] && [ "$PSC" -ge 50 ]; then
  ok "llega bien: tf $TFN · odom $POD % · scan $PSC %"
elif [ "$ODN" -gt 0 ] || [ "$SCN" -gt 0 ] || [ "$TFN" -gt 0 ]; then
  aviso "llega a trompicones: tf $TFN · odom $POD % · scan $PSC %. RViz irá a ratos y la TF saldrá naranja. EL ROBOT NO SE VE AFECTADO: pregúntale al robot (paso 5, summit_ab.sh pre)"
else
  aviso "no llega nada en 25 s: RViz a oscuras. EL ROBOT NO SE VE AFECTADO si el paso 5 está en verde. No diagnostiques el robot desde RViz"
fi

echo "=== 8) RViz"
if [ "$(pgrep -xc rviz2)" = 0 ]; then
  if arregla; then
    tocar "abriendo RViz en la pantalla de gpuedge"
    cat > /tmp/lanza_rviz.sh <<EOF
#!/bin/bash
$EST
export DISPLAY=:0 XAUTHORITY=/run/user/1000/gdm/Xauthority
# El modelo del robot: robot_description es latched y NO cruza el enlace (como el mapa y tf_static), así que RViz lo
# lee del URDF extraído del robot. Sus 13 mallas son package://robot_description y package://robotnik_sensors, que la
# estación no tiene instalados: están desempaquetados SIN sudo (dpkg -x de los .deb de ~/deploy/debs del robot) en
# ~/robotnik_overlay, y esta línea los hace visibles. 25-sep.
[ -d /home/ros/robotnik_overlay/opt/ros/humble ] && export AMENT_PREFIX_PATH=/home/ros/robotnik_overlay/opt/ros/humble:\$AMENT_PREFIX_PATH
# el remapeo va DESPUÉS de --ros-args: "rviz2 -r ..." es 'Unknown option r' y no arranca
exec rviz2 -d $RVIZ --ros-args -r /tf_static:=/tf_static_estacion
EOF
    chmod +x /tmp/lanza_rviz.sh
    setsid nohup /tmp/lanza_rviz.sh > /tmp/rviz.log 2>&1 </dev/null &
    sleep 12
  fi
fi
[ "$(pgrep -xc rviz2)" -gt 0 ] && ok "RViz abierto" || { arregla && mal "RViz no arrancó · mira /tmp/rviz.log" || aviso "RViz cerrado"; }
else
echo "=== 6-8) estación (relé, mapa, escucha, RViz): saltado con SOLO_ROBOT=1"
fi

echo "=== 9) Nav2 y localización"
# 9a) costmap local sano. 22-sep: tras poner el reloj, el costmap rodante quedó con el origen a 3,5·10¹¹ m y Nav2
# abortó en A con 21 recuperaciones sin moverse. El RESET del gestor de ciclo de vida mata controller_server
# (exit -11): el remedio es reiniciar el contenedor entero. Va ANTES de contar Nav2, porque ese reinicio puede
# dejar Nav2 a medias (9b).
FL=$(rob 'docker logs --since 40s nav-loc-navigation-1 2>&1 | grep -c "out of bounds"')
if [ "${FL:-0}" -gt 0 ]; then
  if arregla; then
    tocar "costmap local fuera de límites ($FL avisos en 40 s): reinicio nav-loc-navigation-1"
    rob 'docker restart nav-loc-navigation-1 >/dev/null'; sleep 25
    FL=$(rob 'sleep 15; docker logs --since 15s nav-loc-navigation-1 2>&1 | grep -c "out of bounds"')
  fi
fi
[ "${FL:-0}" = 0 ] && ok "costmap local dentro de límites" || mal "costmap local fuera de límites ($FL): no navegues; arreglo: docker restart nav-loc-navigation-1"
# 9b) Nav2 entero. 25-sep: reiniciar nav-loc sin pose dejó bt_navigator, waypoint_follower y velocity_smoother en
# `inactive`: el gestor espera una TF que aún no existe y se rinde, y el contenedor sigue diciendo «healthy» (es la
# carrera de arranque de la ficha de Nav2, 10-sep). Sin bt_navigator no hay goals. Se arregla activándolos uno a uno;
# un nodo `unconfigured` no, ése pide reiniciar el contenedor con la pose ya dada.
estados_nav(){ rob "for n in $NAV; do echo \"\$n \$(timeout 5 ros2 lifecycle get /robot/\$n 2>/dev/null | head -1)\"; done"; }
EN=$(estados_nav); NA=$(echo "$EN" | grep -c "active \[3\]")
if [ "$NA" -lt 9 ]; then
  INAC=$(echo "$EN" | awk '/inactive \[2\]/{print $1}' | tr '\n' ' ')
  if arregla && [ -n "$INAC" ]; then
    tocar "Nav2 $NA/9 · activo los inactivos: $INAC"
    for n in $INAC; do printf '    %-18s %s\n' "$n" "$(rob "timeout 15 ros2 lifecycle set /robot/$n activate 2>&1 | tail -1")"; done
    EN=$(estados_nav); NA=$(echo "$EN" | grep -c "active \[3\]")
  fi
fi
[ "$NA" = 9 ] && ok "Nav2 9/9 activos" || mal "Nav2 $NA/9: $(echo "$EN" | grep -v "active \[3\]" | tr '\n' ';') · si hay «unconfigured», da la pose A y: docker restart nav-loc-navigation-1"
# 9c) afinado de AMCL del 18-sep (sigma_hit 0,08 · z_rand 0,2 · max_beams 180). Va en caliente y el reinicio del
# contenedor lo borra: el 22-sep arrancó con los valores de fichero (0,2 · 0,5 · 60) sin que nadie lo viera, y el
# 25-sep otra vez tras reiniciar nav-loc.
SH=$(rob 'timeout 6 ros2 param get /robot/amcl sigma_hit 2>/dev/null | sed "s/.*is: //"')
if [ "${SH:-?}" != "0.08" ]; then
  if arregla; then
    tocar "AMCL con sigma_hit ${SH:-?}: reaplico el afinado del 18-sep"
    rob 'for p in "sigma_hit 0.08" "z_rand 0.2" "max_beams 180"; do timeout 10 ros2 param set /robot/amcl $p; done' | grep -c successful | sed 's/^/    /'
  fi
fi
AP=$(rob 'for p in sigma_hit z_rand max_beams; do timeout 6 ros2 param get /robot/amcl $p 2>/dev/null | sed "s/.*is: //"; done' | tr '\n' ' ')
[ "$AP" = "0.08 0.2 180 " ] && ok "AMCL afinado: sigma_hit · z_rand · max_beams = $AP" || mal "AMCL sin el afinado del 18-sep ($AP)"
AM=$(rob 'timeout 5 ros2 topic echo --once /robot/amcl_pose --field pose.pose.position 2>/dev/null | grep -E "^\s*(x|y):" | awk "{printf \"%.2f \", \$2}"')

echo
if [ "$FALLOS" = 0 ]; then
  printf '\033[32mLISTO\033[0m · %s aviso(s)\n' "$AVISOS"
else
  printf '\033[31mNO LISTO\033[0m · %s fallo(s) y %s aviso(s): arriba, en rojo\n' "$FALLOS" "$AVISOS"
fi
echo "AMCL en (${AM:-?}). Si el robot está en A y no es (≈0,0 · ≈0,0), dale la pose:   ssh $H \"bash ~/summit_ab.sh pose A\""
echo "Comprobar sin mover:   ssh $H \"bash ~/summit_ab_robusto.sh seco\""
echo "Y para ir de A a B:    ssh -t $H \"bash ~/summit_ab_robusto.sh lanza B\"   · alguien junto al marco, con la seta."
echo "(si se corta la conexión, la travesía sigue: ssh -t $H \"bash ~/summit_ab_robusto.sh sigue\" · parar: … para)"
[ "$FALLOS" = 0 ]
