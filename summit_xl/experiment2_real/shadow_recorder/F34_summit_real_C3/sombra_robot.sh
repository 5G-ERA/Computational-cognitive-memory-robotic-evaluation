#!/bin/bash
# Sesión de la SOMBRA en el Summit XL real, desde gpuedge (4-nov-2026). NO EJECUTADO: el robot estaba apagado el 4-nov.
# La travesía la sigue llevando summit_ab_robusto.sh (no se toca); la sombra sólo observa, decide y registra.
#   sombra_robot.sh seco                          # sólo comprueba: host del robot, temas, canal privado, sshd, carga, código
#   sombra_robot.sh tunel                         # túnel inverso al canal gpt-oss (tmux «sombra_tunel» en gpuedge)
#   sombra_robot.sh corre --id S01 --condicion C3 [--lote L] [--decisor real|prueba] [--sin-cuenta]
#   sombra_robot.sh estado --id S01 [--lote L]
#   sombra_robot.sh trae [--lote L]               # registros de la sombra del robot → ~/summit_sesiones/sombra/<lote>/
#   sombra_robot.sh para                          # SIGINT a la sombra del robot y cierre del túnel
# Orden en la sesión: summit_listo.sh y despliega.sh como el 29-oct → seco → tunel → corre (con el robot QUIETO en A) →
# cuando diga ARMADA, el robusto (ssh -t summit-wifi "bash ~/summit_ab_robusto.sh lanza B"), Natan junto al marco con la
# seta → estado → vuelta a A con el mando → siguiente id → al final trae y para.
set -u
ROBOT=${SOMBRA_ROBOT:-summit-wifi}
R=/home/ros/summit_sim2d_v2/R
CLAVE_F=/home/ros/.config/exp2/gptoss_clave
SESION=/home/ros/summit_sesiones/sombra
RR=exp2_sombra/R                                   # en el home del robot
orden=${1:-}; shift || true
LOTE=sombra_$(date +%Y%m%d); ID=""; COND=""; DECISOR=real; EXTRA_ROBOT=""
while [ $# -gt 0 ]; do
  case "$1" in
    --lote) LOTE=$2; shift;; --id) ID=$2; shift;; --condicion) COND=$2; shift;;
    --decisor) DECISOR=$2; shift;; --sin-cuenta) EXTRA_ROBOT="$EXTRA_ROBOT --sin-cuenta";;
    --corte) EXTRA_ROBOT="$EXTRA_ROBOT --corte $2"; CORTE=$2; shift;;
    *) echo "sombra_robot: opción $1" >&2; exit 2;;
  esac
  shift
done
mkdir -p "$SESION"
canal_desde_robot() {
  ssh -o ConnectTimeout=15 "$ROBOT" 'python3 -c "import urllib.request as u; print(\"canal desde el robot: HTTP\", u.urlopen(\"http://127.0.0.1:18300/v1/models\", timeout=10).status)"' 2>&1 | tail -1
}
case "$orden" in
  seco)
    F=$SESION/seco_$(date +%Y%m%d_%H%M%S).txt
    ssh -o ConnectTimeout=15 "$ROBOT" 'bash -s' > "$F" 2>&1 <<'EOF'
set +u
echo "== host"; uname -srm; uptime; echo "nucleos $(nproc)"; date -u
[ -f /opt/ros/humble/setup.bash ] && source /opt/ros/humble/setup.bash || echo "SIN /opt/ros/humble/setup.bash"
python3 -c 'import rclpy, numpy, yaml; print("python", __import__("sys").version.split()[0], "rclpy ok · numpy", numpy.__version__, "· yaml", yaml.__version__)' 2>&1 | tail -1
python3 -c 'import nav_msgs.msg, nav2_msgs.action, nav2_msgs.msg, lifecycle_msgs.srv, std_srvs.srv, action_msgs.msg, tf2_ros, geometry_msgs.msg; print("mensajes ok")' 2>&1 | tail -1
URI="$(docker exec nav-loc-navigation-1 printenv CYCLONEDDS_URI 2>/dev/null)"
if [ -n "$URI" ]; then echo "URI del contenedor: sí (sha256 $(printf %s "$URI" | sha256sum | cut -c1-12))"; else echo "URI del contenedor: NO"; fi
case "$URI" in file://*) [ -f "${URI#file://}" ] && echo "fichero de la URI visible en el host: sí" || echo "fichero de la URI visible en el host: NO";; esac
export ROS_DOMAIN_ID=39 RMW_IMPLEMENTATION=rmw_cyclonedds_cpp CYCLONEDDS_URI="$URI"
echo "== temas"
timeout 60 ros2 topic list -t --no-daemon --spin-time 8 2>&1
echo "== marcos y edad de los sellos (la captura sólo admite el láser en robot_top_3d_laser_link y AMCL en robot_map;"
echo "   un sello del futuro o de más de 0,5 s tumba la captura y la seguridad)"
timeout 30 python3 - <<'PY' 2>&1 | tail -6
import time, rclpy
from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy, qos_profile_sensor_data
from sensor_msgs.msg import LaserScan
from nav_msgs.msg import Odometry
from geometry_msgs.msg import PoseWithCovarianceStamped
rclpy.init()
n = rclpy.create_node('sombra_seco_sellos')
vistos = {}
def cb(nombre):
    def f(m):
        if nombre not in vistos:
            s = m.header.stamp.sec + m.header.stamp.nanosec * 1e-9
            vistos[nombre] = (m.header.frame_id, round(time.time() - s, 3))
    return f
n.create_subscription(LaserScan, '/robot/top_laser/scan', cb('scan'), qos_profile_sensor_data)
n.create_subscription(Odometry, '/robot/robotnik_base_control/odom', cb('odom'), qos_profile_sensor_data)
n.create_subscription(PoseWithCovarianceStamped, '/robot/amcl_pose', cb('amcl_pose (retenida)'),
                      QoSProfile(depth=1, reliability=ReliabilityPolicy.RELIABLE, durability=DurabilityPolicy.TRANSIENT_LOCAL))
fin = time.time() + 15
while time.time() < fin and len(vistos) < 3:
    rclpy.spin_once(n, timeout_sec=0.1)
for k, (marco, edad) in sorted(vistos.items()):
    print('%s: marco %s, edad %s s' % (k, marco, edad))
print('sin mensaje de: %s' % sorted({'scan', 'odom', 'amcl_pose (retenida)'} - set(vistos)))
PY
for t in /seguridad/salida_sombra/cmd_vel /robot/cmd_vel /robot/move_base/cmd_vel /robot/navigate_to_pose/_action/status; do
  echo "== info $t"; timeout 40 ros2 topic info -v --no-daemon --spin-time 5 "$t" 2>&1 | grep -E "Type:|Publisher count|Subscription count|Node name"
done
echo "== código"
if [ -f ~/exp2_sombra/R/F34_summit_real_C3/SUBIDA_ROBOT.sha256 ]; then
  (cd ~/exp2_sombra/R && sha256sum --quiet -c F34_summit_real_C3/SUBIDA_ROBOT.sha256 && echo "código subido: íntegro") 2>&1 | tail -3
else echo "código subido: NO (sube_codigo_robot.sh)"; fi
pgrep -af "[c]orre_sombra_robot.py|[s]eguridad_nodo_ros.py" | cut -c1-120 || true
EOF
    cat "$F"
    python3 - "$F" "$R/banco2d_v2/v2/temas_evidencia.json" <<'PY'
import json, re, sys
texto = open(sys.argv[1]).read()
vistos = dict(re.findall(r'^(/\S+) \[([^\]]+)\]', texto, re.M))
lista = json.load(open(sys.argv[2]))['evidencia']
v3 = ['/robot/robotnik_base_control/odom', '/robot/navigate_to_pose/_action/status', '/robot/navigate_to_pose/_action/feedback',
      '/robot/local_plan', '/robot/local_costmap/costmap_raw', '/robot/local_costmap/published_footprint']
basicos = ['/robot/top_laser/scan', '/robot/amcl_pose', '/robot/plan', '/tf', '/tf_static']
for nombre, temas in (('evidencia (temas_evidencia.json)', lista), ('registro v3', v3), ('captura y plan', basicos)):
    faltan = [t for t in temas if t not in vistos]
    print('%s: %d de %d en el robot; faltan %s' % (nombre, len(temas) - len(faltan), len(temas), faltan))
print('tipos: ' + ', '.join('%s=%s' % (t, vistos.get(t)) for t in ('/robot/cmd_vel', '/robot/robotnik_base_control/cmd_vel_limited', '/robot/move_base/cmd_vel')))
print('/seguridad/* en el robot: %s' % sorted(t for t in vistos if t.startswith('/seguridad/')))
PY
    if tmux has-session -t sombra_tunel 2>/dev/null; then
      echo "túnel ya abierto: $(canal_desde_robot)"
    else
      echo "reenvío del sshd del robot (túnel de prueba, se cierra solo):"
      ssh -o ExitOnForwardFailure=yes -o ConnectTimeout=15 -R 18300:127.0.0.1:18300 "$ROBOT" \
        'python3 -c "import urllib.request as u; print(\"canal por el túnel: HTTP\", u.urlopen(\"http://127.0.0.1:18300/v1/models\", timeout=10).status)"' 2>&1 | tail -1
    fi
    echo "guardado en $F";;
  tunel)
    if tmux has-session -t sombra_tunel 2>/dev/null; then echo "el túnel ya está abierto"
    else
      tmux new-session -d -s sombra_tunel "ssh -N -o ExitOnForwardFailure=yes -o ServerAliveInterval=15 -o ServerAliveCountMax=4 -R 18300:127.0.0.1:18300 $ROBOT"
      sleep 3
    fi
    canal_desde_robot;;
  corre)
    [ -n "$ID" ] && [ -n "$COND" ] || { echo "faltan --id y --condicion" >&2; exit 2; }
    REMOTO="exec bash ~/$RR/F34_summit_real_C3/sombra_en_robot.sh corre --lote $LOTE --id $ID --condicion $COND --decisor $DECISOR $EXTRA_ROBOT"
    if [ "$DECISOR" = real ]; then
      tmux has-session -t sombra_tunel 2>/dev/null || { echo "sin túnel: sombra_robot.sh tunel" >&2; exit 5; }
      CLAVE="$(cat "$CLAVE_F" 2>/dev/null)"
      [ -n "$CLAVE" ] || { echo "sin clave del canal en gpuedge" >&2; exit 2; }
      # La clave va por stdin al entorno del proceso remoto: ni en la línea de órdenes ni en disco del robot.
      printf '%s\n' "$CLAVE" | ssh "$ROBOT" "IFS= read -r EXP2_GPTOSS_CLAVE; export EXP2_GPTOSS_CLAVE; $REMOTO" || exit $?
      unset CLAVE
    else
      ssh "$ROBOT" "$REMOTO" < /dev/null || exit $?
    fi
    D="$RR/F5b_exploracion/corridas/sombra/$LOTE/$ID"
    echo "esperando a que la sombra esté ARMADA (robot quieto en A)…"
    for _ in $(seq 1 60); do
      if ssh "$ROBOT" "test -f ~/$D/SOMBRA_ARMADA.json"; then
        if [ "${CORTE:-}" = alineado ]; then PRE='CORTE_MARCA=$HOME/ab/CORTE_ALINEADO.json '; else PRE=""; fi
        echo "ARMADA ($(date)). Ahora el robusto: ssh -t $ROBOT '${PRE}bash ~/summit_ab_robusto.sh lanza B' (Natan junto al marco con la seta)"
        exit 0
      fi
      if ! ssh "$ROBOT" "pgrep -f '[c]orre_sombra_robot.py' > /dev/null"; then
        echo "la sombra terminó antes de armarse:"; ssh "$ROBOT" "tail -20 ~/exp2_sombra/logs/${LOTE}_${ID}.log; tail -5 ~/$D/ejecutor.log 2>/dev/null"; exit 4
      fi
      sleep 3
    done
    echo "no se armó en 180 s: sombra_robot.sh estado --id $ID" >&2; exit 4;;
  estado)
    ssh "$ROBOT" "bash ~/$RR/F34_summit_real_C3/sombra_en_robot.sh estado --lote $LOTE --id $ID";;
  trae)
    mkdir -p "$SESION/$LOTE"
    rsync -a "$ROBOT:$RR/F5b_exploracion/corridas/sombra/$LOTE/" "$SESION/$LOTE/" && \
    rsync -a "$ROBOT:exp2_sombra/logs/" "$SESION/$LOTE/logs/" && echo "registros en $SESION/$LOTE";;
  para)
    ssh "$ROBOT" "bash ~/$RR/F34_summit_real_C3/sombra_en_robot.sh para"
    tmux kill-session -t sombra_tunel 2>/dev/null && echo "túnel cerrado" || echo "no había túnel";;
  *) sed -n '2,12p' "$0"; exit 2;;
esac
