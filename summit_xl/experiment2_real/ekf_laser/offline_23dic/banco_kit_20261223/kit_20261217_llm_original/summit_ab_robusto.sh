#!/bin/bash
# Summit XL · A → puerta → B, que se recupera sola de los dos fallos que tumbaron las travesías de septiembre.
# 29-oct-2026. Envuelve lo que ya funcionó en el robot; el cruce (cruza_vano.py) y la navegación (summit_ab.sh ir)
# NO cambian.
#
#   bash ~/summit_ab_robusto.sh seco  [B]   # SIN MOVER NADA: marcas, rumbo de llegada a B, latido, AMCL, Nav2, drives
#   bash ~/summit_ab_robusto.sh lanza [B]   # la travesía en SEGUNDO PLANO en el robot y la sigue en pantalla:
#                                           #   si se corta la WiFi o el SSH, la travesía sigue y su guarda también
#   bash ~/summit_ab_robusto.sh sigue       # vuelve a seguir la última travesía (tras un corte)
#   bash ~/summit_ab_robusto.sh para        # PARA: cancela Nav2, corta el cruce y manda cero a la base
#   bash ~/summit_ab_robusto.sh corre [B]   # la travesía en primer plano (es lo que ejecuta `lanza`)
#
# La seta sigue siendo la seguridad: Natan a un lado del marco, con ella en la mano.
#
# Qué añade a summit_ab_holgura.sh:
#  1. B con el RUMBO DE LLEGADA, no con el de la marca. La marca B del 17-sep mira a 148,5° y el robot llega desde la
#     puerta a unos −140°: Nav2 le pedía un giro de ~70° junto a los muebles y TEB lo declaraba infactible (19-sep:
#     47 y 241 avisos en los dos tramos a B; 22-sep: una travesía abortada en ese giro). La POSICIÓN de B no cambia.
#     El rumbo sale del camino que planifica Nav2 (su último medio metro); si no hay camino, de la recta.
#     B_RUMBO=marca vuelve al comportamiento de antes.
#  2. Alineación con el eje de la puerta antes del cruce, en lazo cerrado sobre la odometría (la de summit_cruce.sh,
#     18-sep): el 26-sep el robot llegó a vano_antes a −94,2° y cruza_vano dio SIN_VANO.
#  3. Reintentos SÓLO donde son seguros, limpiando los costmaps entre uno y otro: Nav2 hasta vano_antes (2 veces);
#     el cruce, si no ha llegado a moverse (SIN_VANO o SIN_DATOS con menos de 10 cm), realineando (3 veces); y Nav2
#     hasta B (3 veces). DENTRO DEL MARCO NO SE REINTENTA NADA: OBSTACULO, SIN_HOLGURA, LASER_MUDO, CHOQUE o TIEMPO
#     paran y Natan saca el robot con el mando.
#  4. Guarda de láser en los tramos de Nav2 (la de summit_cruce.sh): si el latido calla ~5 s, cancela y para.
#  5. Corre desacoplada de la sesión SSH, con su pid, su registro y un resumen por travesía en ~/ab/robusto_<fecha>/.
#  6. Los metros del cruce son los de siempre (1,35) contados desde donde Nav2 deja el robot, que da por llegado a
#     ~20 cm de vano_antes. Se probó a alargarlos para acabar siempre en el mismo punto y fue peor (banco, 29-oct): el
#     morro llega a los muebles de detrás de la puerta y el cruce para por OBSTACULO. Lo que se quedó corto se apunta.
#  7. Usa cruza_vano_v2.py: igual que la v1 salvo que el eje se congela PARA SIEMPRE a 0,6 m del plano del vano.
#     Medido en el banco el 29-oct: con la v1, saliendo del marco, el hueco entre los muebles de detrás pasó por un
#     vano nuevo, el eje giró 2,3° y el robot giró con la cola en el marco hasta tocar. CRUZA=~/cruza_vano.py vuelve a la v1.
#
# Variables (para el banco 2D; en el robot no hace falta ninguna):
#   SUMMIT_DOMINIO (39) · AB_DIR (~/ab) · SUMMIT_AB (~/summit_ab.sh) · CRUZA (~/cruza_vano_v2.py) · LATIDO (/tmp/latido.json)
#   LATIDO_PY (~/scan_latido.py) · CMD_VEL (/robot/move_base/cmd_vel; el banco usa /robot/cmd_vel)
#   EJE (−89) · METROS (1.35) · B_RUMBO (llegada|marca)
#
# 24-nov-2026 · tres añadidos de OPERATIVA, MEDIDA Y REGISTRO. Ninguno cambia cómo navega ni cómo cruza el robot
# (ni Nav2 ni cruza_vano): sin las variables, la travesía hace exactamente lo mismo que el guion del 23-nov.
#  a) SIN_ACUSE_PARA=1: si tras escribir la marca del corte la sombra no acusa en CORTE_ESPERA s, la travesía TERMINA
#     ahí, sin cruzar y con la base parada (=== FIN: SIN_ACUSE …). El 23-nov T09 siguió sin acuse y se perdió el registro.
#  b) La línea «=== FIN» lleva SIEMPRE «centro a X m del plano de la puerta» (plano del mapa: centro 1,779 −4,217,
#     eje −96,6°; positivo = pasado), también con el cruce por láser y en los finales por fallo. Los literales de antes
#     (LLEGÓ a B, CRUCE_PARADO, NAV2_BASICO · CRUZÓ…) no cambian: el dato se añade al final del texto.
#  c) FOTO_COSTMAP=1 (por defecto apagada): con el robot PARADO, una foto de los costmaps local y global alrededor de
#     la puerta tras el corte (costmap_pre.json) y otra justo antes del FIN (costmap_fin.json), en la carpeta de la
#     travesía. Un solo proceso (FOTO_PY, ~/foto_costmap_puerta.py) con tope FOTO_TOPE (12 s); si falta o falla, la
#     travesía sigue igual. `fotocostmap` la prueba SIN MOVER y dice la edad del láser antes y después.
#   bash ~/summit_ab_robusto.sh fotocostmap  # SIN MOVER: una foto de costmaps de prueba en ~/ab/costmap_prueba_<fecha>/
set -u
set +u; source /opt/ros/humble/setup.bash 2>/dev/null; set -u
export ROS_DOMAIN_ID=${SUMMIT_DOMINIO:-39} RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
# Modo foto (29-oct, medido en el robot): los contenedores van con una CYCLONEDDS_URI «cable primero» y un proceso del
# HOST sin ella no recibe el scan (sí la odometría, que es pequeña): el latido no lo veía y el vigilante reiniciaba el
# conversor en falso. Así que se toma la de los contenedores. En el banco ya viene puesta y no se toca.
if [ -z "${CYCLONEDDS_URI:-}" ] && command -v docker >/dev/null 2>&1; then
  U=$(docker exec nav-loc-navigation-1 printenv CYCLONEDDS_URI 2>/dev/null); [ -n "$U" ] && export CYCLONEDDS_URI="$U"
fi
AB=${AB_DIR:-$HOME/ab}; M=$AB/marcas.txt
SUMMIT_AB=${SUMMIT_AB:-$HOME/summit_ab.sh}; CRUZA=${CRUZA:-$HOME/cruza_vano_v2.py}
LATIDO=${LATIDO:-/tmp/latido.json}; LATIDO_PY=${LATIDO_PY:-$HOME/scan_latido.py}
FOTO_PY=${FOTO_PY:-$HOME/foto_costmap_puerta.py}; FOTOS_HECHAS=""
CMD=${CMD_VEL:-/robot/move_base/cmd_vel}; ODOM=/robot/robotnik_base_control/odom
EJE=${EJE:--89.0}; METROS=${METROS:-1.35}; B_RUMBO=${B_RUMBO:-llegada}
PIDF=$AB/robusto.pid; ULT=$AB/robusto_ultimo
ACC=${1:-seco}; DEST=${2:-B}
mkdir -p "$AB"
LOG=${LOG:-/dev/null}

say() { echo "$(date +%H:%M:%S) $*" | tee -a "$LOG"; }
marca() { awk -v n="$1" '$1==n{print $2, $3, $4}' "$M" | tail -1; }
pos() { timeout 6 ros2 topic echo --once /robot/amcl_pose --field pose.pose.position 2>/dev/null | grep -E '^[[:space:]]*(x|y):' | awk '{printf "%.2f ", $2}'; }
yaw() { timeout 6 ros2 topic echo --once /robot/amcl_pose --field pose.pose.orientation 2>/dev/null | grep -E '^[[:space:]]*(z|w):' | awk '{print $2}' | tr '\n' ' ' | python3 -c 'import sys,math; v=sys.stdin.read().split(); print("%.1f" % math.degrees(2*math.atan2(float(v[0]),float(v[1])))) if len(v)==2 else print("nan")'; }
yaw_odom() { timeout 3 ros2 topic echo --once $ODOM --field pose.pose.orientation 2>/dev/null | grep -E '^[[:space:]]*(z|w):' | awk '{print $2}' | tr '\n' ' ' | python3 -c 'import sys,math; v=sys.stdin.read().split(); print("%.2f" % math.degrees(2*math.atan2(float(v[0]),float(v[1])))) if len(v)==2 else print("nan")'; }
edad() { python3 -c "import json,time; d=json.load(open('$LATIDO')); print('%.1f' % (time.time()-d['$1']))" 2>/dev/null || echo 999; }
scan_ok() { python3 -c "import sys; sys.exit(0 if $(edad scan) < 3.0 else 1)"; }
distancia() { python3 -c "import math; print('%.2f' % math.hypot(($1)-($3), ($2)-($4)))"; }
para_base() { timeout 3 ros2 topic pub --once -w 0 $CMD geometry_msgs/msg/Twist "{}" >/dev/null 2>&1; }
cancela_todo() {
  for a in navigate_to_pose drive_on_heading spin; do   # back_up no expone cancel_goal en este Nav2
    timeout 5 ros2 service call /robot/$a/_action/cancel_goal action_msgs/srv/CancelGoal '{}' >/dev/null 2>&1
  done
}
limpia_costmaps() {
  for c in local_costmap/clear_entirely_local_costmap global_costmap/clear_entirely_global_costmap; do
    timeout 6 ros2 service call /robot/$c nav2_msgs/srv/ClearEntireCostmap '{}' >/dev/null 2>&1
  done
}
latido_vivo() { pgrep -f "[s]can_latido.py" >/dev/null; }
# (24-nov) Centro del robot respecto al plano de la puerta del mapa, por su eje (m; positivo = pasado). nan sin pose.
sp_plano() {  # sp_plano X Y
  python3 -c "import math; t=math.radians(${PUERTA_EJE:--96.6}); print('%.2f' % (((${1:-nan})-(${PUERTA_CX:-1.779}))*math.cos(t)+((${2:-nan})-(${PUERTA_CY:--4.217}))*math.sin(t)))" 2>/dev/null || echo nan
}
# (24-nov) Foto de los costmaps alrededor de la puerta. Sólo con FOTO_COSTMAP=1 y sólo con el robot PARADO (la llama
# quien ya ha parado la base). Una vez por etiqueta. Un proceso, con tope; pase lo que pase devuelve 0 y la travesía sigue.
foto_costmap() {  # foto_costmap pre|fin|prueba
  [ "${FOTO_COSTMAP:-0}" = 1 ] || return 0
  case " $FOTOS_HECHAS " in *" $1 "*) return 0;; esac
  FOTOS_HECHAS="$FOTOS_HECHAS $1"
  [ -f "$FOTO_PY" ] || { say "    foto de costmaps ($1): falta $FOTO_PY · sigo sin ella"; return 0; }
  local rc=0
  timeout -k 2 "${FOTO_TOPE:-12}" python3 "$FOTO_PY" "$RUN/costmap_$1.json" --espera "${FOTO_ESPERA:-6}" > "$RUN/costmap_$1.txt" 2>&1 || rc=$?
  say "    foto de costmaps ($1) → costmap_$1.json · $(tail -1 "$RUN/costmap_$1.txt" 2>/dev/null) · salida $rc · láser de hace $(edad scan) s"
  return 0
}

# --- Guarda de láser (summit_cruce.sh, 17-sep) ------------------------------------------------------------------
# Corre la orden en su propio grupo de procesos y mira el latido cada ~1,5 s. Dos lecturas seguidas con el scan de más
# de 3 s (≈5 s mudo) → cancela todos los objetivos de Nav2, corta el grupo y para la base.
LASER_MUDO=0
vigilado() {
  local out=$1; shift; LASER_MUDO=0
  setsid "$@" > "$out" 2>&1 &
  local pid=$! miss=0
  echo $pid > "$AB/robusto_hijo.pid"
  while kill -0 $pid 2>/dev/null; do
    sleep 1.5
    if scan_ok; then miss=0; else miss=$((miss+1)); fi
    if [ $miss -ge 2 ]; then
      say "    !!! LÁSER MUDO ~5 s en movimiento: cancelo objetivos y paro"
      cancela_todo; kill -INT -- -$pid 2>/dev/null; sleep 2; kill -- -$pid 2>/dev/null; cancela_todo; para_base
      LASER_MUDO=1; break
    fi
  done
  wait $pid 2>/dev/null; rm -f "$AB/robusto_hijo.pid"; return 0
}

# --- Navegar con Nav2 a (x, y, yaw) con la guarda puesta. Devuelve 0 si llegó (SUCCEEDED o a menos de TOL m) -------
navega() {  # navega ETIQUETA X Y YAW SEG TOL
  local et=$1 x=$2 y=$3 yw=$4 seg=$5 tol=$6 out st px py d
  out=$RUN/ir_${et}_$(date +%H%M%S).txt
  vigilado "$out" bash "$SUMMIT_AB" ir "$x" "$y" "$yw" "$seg"
  st=$(grep -oE 'status: [A-Z]+' "$out" | tail -1 | sed 's/status: //')
  [ "$LASER_MUDO" = 1 ] && st=LASER_MUDO
  read px py <<<"$(pos)"
  d=$( [ -n "${px:-}" ] && distancia "$x" "$y" "$px" "$py" || echo nan )
  say "    $et: ${st:-SIN_RESULTADO} · en (${px:-?}, ${py:-?}) yaw $(yaw)° · a $d m del objetivo · recuperaciones $(grep -oE 'number_of_recoveries: [0-9]+' "$out" | tail -1 | awk '{print $2}')"
  [ "$st" = LASER_MUDO ] && return 2
  [ "$st" = SUCCEEDED ] && return 0
  [ "$d" != nan ] && python3 -c "import sys; sys.exit(0 if $d <= $tol else 1)" && { say "    (no dio SUCCEEDED, pero está a $d m: lo doy por llegado)"; return 0; }
  return 1
}

# --- Alineación con el eje de la puerta (summit_cruce.sh, 18-sep) ------------------------------------------------
# El Spin de Nav2 no sirve: arranca a 0,4 rad/s y la frenada sola son ~9°. Mando propio de 0,05–0,20 rad/s, en lazo
# cerrado sobre la ODOMETRÍA (50 Hz), con el desfase AMCL−odometría tomado una vez: AMCL sólo publica cada 5,7° de giro.
alinear() {
  local eje=$1 tol=$2 t0=$(date +%s) YA YO OFF Y E W n=0
  YA=$(yaw); YO=$(yaw_odom)
  case "$YA$YO" in *nan*) say "    sin rumbo fiable: no alineo"; return 1;; esac
  OFF=$(python3 -c "print('%.2f' % (($YA)-($YO)))")
  while [ $(( $(date +%s) - t0 )) -lt 25 ]; do
    YO=$(yaw_odom); Y=$(python3 -c "print('%.2f' % ((($YO)+($OFF)+180)%360-180))")
    E=$(python3 -c "print('%.2f' % ((($eje)-($Y)+180)%360-180))")
    n=$((n+1))
    python3 -c "import sys; sys.exit(0 if abs($E) <= $tol else 1)" && { para_base; say "    rumbo $Y° · error $E° · alineado en ${n} pasos, $(( $(date +%s) - t0 ))s"; return 0; }
    scan_ok || { para_base; say "    láser mudo al alinear: paro"; return 1; }
    W=$(python3 -c "import math; e=math.radians($E); print('%.3f' % (math.copysign(min(0.20, max(0.05, abs(e)*1.2)), e)))")
    timeout 2 ros2 topic pub -r 20 -t 6 $CMD geometry_msgs/msg/Twist "{angular: {z: $W}}" >/dev/null 2>&1
    para_base
  done
  para_base; YO=$(yaw_odom); Y=$(python3 -c "print('%.2f' % ((($YO)+($OFF)+180)%360-180))")
  E=$(python3 -c "print('%.2f' % ((($eje)-($Y)+180)%360-180))"); say "    rumbo $Y° · error $E° (se agotó el tiempo, $n pasos)"
  python3 -c "import sys; sys.exit(0 if abs($E) <= $tol else 1)"
}

# --- Corte de la sombra (10-nov-2026): robot PARADO y ALINEADO, antes del cruce -----------------------------------
# Renxi, 10-nov: «Pre-crossing position after calibration should be very stable». Sólo si CORTE_MARCA está puesta (la
# ruta de la marca que espera lazo_sombra_ros.py v0.2 con sombra_disparo.corte = alineado). No mueve nada: para la base,
# pide a AMCL una actualización sin movimiento (con el robot quieto AMCL no publica y la sombra necesita una pose de
# menos de 8 s), escribe la marca y espera <marca>.acuse (la sombra ya congeló y terminó su parada) como mucho
# CORTE_ESPERA s. Sin acuse, la travesía sigue igual: la sombra es descriptiva y no manda. (24-nov) Salvo con
# SIN_ACUSE_PARA=1: entonces sin acuse NO se cruza y la travesía termina ahí con la base parada.
corte_sombra() {
  [ -n "${CORTE_MARCA:-}" ] && [ "${CORTE_HECHO:-0}" = 0 ] || return 0
  CORTE_HECHO=1
  local t0 YA PXY n=0 esp=${CORTE_ESPERA:-45}
  para_base
  timeout 8 ros2 service call /robot/request_nomotion_update std_srvs/srv/Empty >/dev/null 2>&1; sleep 1
  YA=$(yaw); PXY=$(pos)
  python3 - "$CORTE_MARCA" "$EJE" "${YA:-nan}" $PXY <<'PYM'
import json, os, sys, time
ruta, eje, yaw = sys.argv[1], sys.argv[2], sys.argv[3]
xy = sys.argv[4:6]
m = {'pared_s': time.time(), 'quien': 'summit_ab_robusto.sh', 'eje_deg': eje, 'yaw_amcl_deg': yaw, 'pos_amcl': xy}
open(ruta + '.tmp', 'w').write(json.dumps(m)); os.replace(ruta + '.tmp', ruta)
PYM
  say "--- 2b) corte de la sombra: marca escrita · AMCL ($PXY) yaw ${YA}° · espero el acuse (máx $esp s)"
  t0=$(date +%s)
  while [ ! -f "$CORTE_MARCA.acuse" ] && [ $(( $(date +%s) - t0 )) -lt "$esp" ]; do
    timeout 6 ros2 service call /robot/request_nomotion_update std_srvs/srv/Empty >/dev/null 2>&1; n=$((n+1)); sleep 1
  done
  if [ -f "$CORTE_MARCA.acuse" ]; then say "    acuse en $(( $(date +%s) - t0 )) s: $(cut -c1-120 "$CORTE_MARCA.acuse")"
  elif [ "${SIN_ACUSE_PARA:-0}" = 1 ]; then
    # (24-nov) sin registro de la sombra no se cruza: la travesía no serviría y habría que sacar el robot del otro lado
    para_base
    fin "SIN_ACUSE en $esp s ($n peticiones a AMCL): la sombra no acusó el corte · travesía terminada SIN CRUZAR, base parada en el pre-cruce · vuelta a A con el mando y repetir" 4
  else say "    SIN ACUSE en $esp s ($n peticiones a AMCL): sigo sin corte de la sombra"; fi
  # (17-dic-2026) DECISIÓN EN LA PARADA. Sólo con DECISION_ESPERA=N (segundos); sin la variable no se ejecuta nada de esto.
  # Con el robot PARADO y ALINEADO, tras el acuse, espera como mucho N s el fichero <marca>.decision. Si su contenido es
  # exactamente «cruza», la travesía sigue al cruce como siempre. Con cualquier otra cosa, o sin fichero al acabar la
  # espera, la travesía TERMINA aquí, sin cruzar y con la base parada (como SIN_ACUSE). Una decisión escrita ANTES de esta
  # parada no vale: se borra al empezar a esperar. No manda nada a la base mientras espera (sólo el cero del principio y
  # el del final); el latido del láser sigue en su proceso, y antes de moverse se vuelve a mirar lo mismo que al salir de
  # A: láser vivo, AMCL localizando y drives listos. Mientras espera existe <marca>.espera_decision (quién y hasta cuándo).
  if [ -n "${DECISION_ESPERA:-}" ]; then
    local dec="$CORTE_MARCA.decision" td nd=0 txt="" DRD
    case "$DECISION_ESPERA" in ''|*[!0-9]*) para_base; fin "DECISION_ESPERA no es un número de segundos ($DECISION_ESPERA) · travesía terminada SIN CRUZAR, base parada en el pre-cruce" 4;; esac
    rm -f "$dec" "$dec.tmp"
    para_base
    td=$(date +%s)
    echo "{\"desde_s\": $td, \"espera_s\": $DECISION_ESPERA, \"travesia\": \"$(basename "$RUN")\"}" > "$CORTE_MARCA.espera_decision"
    say "--- 2c) DECISIÓN EN LA PARADA: base parada · espero $(basename "$dec") (máx $DECISION_ESPERA s) · «cruza» = cruzo · otra cosa o nada = termino aquí SIN CRUZAR"
    while [ ! -f "$dec" ] && [ $(( $(date +%s) - td )) -lt "$DECISION_ESPERA" ]; do
      sleep 1; nd=$((nd+1))
      [ $((nd % 30)) = 0 ] && say "    esperando la decisión: $(( $(date +%s) - td )) s de $DECISION_ESPERA · láser de hace $(edad scan) s"
    done
    rm -f "$CORTE_MARCA.espera_decision"
    if [ -f "$dec" ]; then sleep 0.5; txt=$(head -c 64 "$dec" 2>/dev/null | tr -d '\r\n'); cp "$dec" "$RUN/decision.txt" 2>/dev/null; rm -f "$dec"; fi
    para_base
    if [ "$txt" != cruza ]; then
      if [ -z "$txt" ]; then fin "SIN_DECISION en $DECISION_ESPERA s: nadie escribió la decisión · travesía terminada SIN CRUZAR, base parada en el pre-cruce · vuelta a A con el mando" 4; fi
      fin "DECISION_NO_CRUZA a los $(( $(date +%s) - td )) s (la decisión no es «cruza») · travesía terminada SIN CRUZAR, base parada en el pre-cruce · vuelta a A con el mando" 4
    fi
    say "    decisión «cruza» a los $(( $(date +%s) - td )) s: sigo al cruce"
    timeout 8 ros2 service call /robot/request_nomotion_update std_srvs/srv/Empty >/dev/null 2>&1; sleep 1
    scan_ok || fin "SIN_LASER tras la espera de la decisión (latido de hace $(edad scan) s) · SIN CRUZAR, base parada en el pre-cruce" 4
    python3 -c "import sys; sys.exit(0 if $(edad map_odom) < 5.0 else 1)" || fin "AMCL_SIN_LOCALIZAR tras la espera de la decisión · SIN CRUZAR, base parada en el pre-cruce" 4
    DRD=$(drives)
    if [ -n "$DRD" ]; then
      case "$DRD" in *0x0628*) fin "SETA_PULSADA tras la espera de la decisión ($DRD) · SIN CRUZAR" 4;; esac
      [ "$(echo $DRD | tr ' ' '\n' | grep -c 0x0637)" = 4 ] || fin "DRIVES_NO_LISTOS tras la espera de la decisión ($DRD) · SIN CRUZAR" 4
    fi
  fi
}

# --- Rumbo con el que se LLEGA a (x, y): el del último medio metro del camino de Nav2; si no hay camino, la recta ----
rumbo_llegada() {  # rumbo_llegada X Y  → "grados fuente"
  local r
  r=$(python3 - "$1" "$2" 2>/dev/null <<'PY'
import math, sys, rclpy
from rclpy.action import ActionClient
from rclpy.node import Node
from nav2_msgs.action import ComputePathToPose
bx, by = float(sys.argv[1]), float(sys.argv[2])
rclpy.init(); n = Node("rumbo_llegada_robusto"); c = ActionClient(n, ComputePathToPose, "/robot/compute_path_to_pose")
out = "nan"
try:
    if c.wait_for_server(timeout_sec=10):
        g = ComputePathToPose.Goal(); g.goal.header.frame_id = "robot_map"
        g.goal.pose.position.x = bx; g.goal.pose.position.y = by; g.goal.pose.orientation.w = 1.0; g.use_start = False
        f = c.send_goal_async(g); rclpy.spin_until_future_complete(n, f, timeout_sec=15); h = f.result()
        if h is not None and h.accepted:
            r = h.get_result_async(); rclpy.spin_until_future_complete(n, r, timeout_sec=30); res = r.result()
            p = [(q.pose.position.x, q.pose.position.y) for q in res.result.path.poses] if res is not None else []
            if len(p) >= 2:
                ex, ey = p[-1]; acc = 0.0; i = len(p) - 1
                while i > 0 and acc < 0.5:
                    acc += math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]); i -= 1
                sx, sy = p[i]
                if math.hypot(ex - sx, ey - sy) > 0.1:
                    out = "%.1f" % math.degrees(math.atan2(ey - sy, ex - sx))
finally:
    print(out); n.destroy_node(); rclpy.shutdown()
PY
)
  if [ -n "$r" ] && [ "$r" != nan ]; then echo "$r camino"; return; fi
  read px py <<<"$(pos)"
  if [ -n "${px:-}" ]; then python3 -c "import math; print('%.1f recta' % math.degrees(math.atan2(($2)-($py), ($1)-($px))))"; return; fi
  echo "nan ninguna"
}

drives() {  # imprime el estado de los 4 drives por su TPDO1 (summit_ab.sh pre); vacío si no hay bus CAN
  command -v candump >/dev/null && ip link show can0 >/dev/null 2>&1 || return 0
  timeout 3 candump -L can0,4A1:7FF,362:7FF,363:7FF,364:7FF > /tmp/robusto_sw.txt 2>/dev/null
  for id in 4A1 362 363 364; do
    V=$(grep -m1 "$id#" /tmp/robusto_sw.txt | sed -E "s/.*$id#//" | cut -c1-4)
    [ -n "$V" ] && echo -n "0x${V:2:2}${V:0:2} " || echo -n "SIN_TPDO "
  done; rm -f /tmp/robusto_sw.txt; echo
}

case "$ACC" in
seco)
  echo "=== comprobación SIN MOVER · $(date '+%F %H:%M:%S') · dominio $ROS_DOMAIN_ID ==="
  Y=$(date +%Y); [ "$Y" -ge 2026 ] && echo "reloj         OK ($(date '+%F %H:%M'))" || echo "reloj         MAL ($(date +%F)): ponerlo desde la estación y resetear la odometría ANTES de nada"
  for n in A vano_antes vano_despues "$DEST"; do
    L=$(marca "$n"); printf "marca %-12s %s\n" "$n" "${L:-NO ESTÁ en $M}"
  done
  read BX BY BYAW <<<"$(marca "$DEST")"; read VX VY _ <<<"$(marca vano_despues)"
  if [ -n "${BX:-}" ] && [ -n "${VX:-}" ]; then
    RL=$(python3 -c "import math; print('%.1f' % math.degrees(math.atan2(($BY)-($VY), ($BX)-($VX))))")
    GI=$(python3 -c "print('%.0f' % ((($BYAW)-($RL)+180)%360-180))")
    echo "rumbo a $DEST    marca ${BYAW}° · recta desde vano_despues ${RL}° → giro final que pedía la marca: ${GI}°"
  fi
  latido_vivo && echo "latido        vivo · $(python3 $LATIDO_PY edad 2>/dev/null || echo "sin $LATIDO")" || echo "latido        NO corre (corre lo arranca: python3 $LATIDO_PY)"
  scan_ok && echo "láser         OK (scan de hace $(edad scan) s)" || echo "láser         MUDO o sin latido (edad $(edad scan) s)"
  python3 -c "import sys; sys.exit(0 if $(edad map_odom) < 5.0 else 1)" && echo "AMCL          localizando (map→odom de hace $(edad map_odom) s) · pose $(pos)yaw $(yaw)°" || echo "AMCL          SIN LOCALIZAR: bash $SUMMIT_AB pose A"
  for nd in bt_navigator controller_server planner_server behavior_server; do
    printf "%-13s %s\n" "$nd" "$(timeout 6 ros2 lifecycle get /robot/$nd 2>/dev/null | head -1 || echo '?')"
  done
  DR=$(drives); [ -n "$DR" ] && echo "drives        $DR (0x0637 = Operation Enabled · 0x0628 = SETA pulsada)" || echo "drives        sin bus CAN aquí (banco)"
  echo "carga         $(cut -d' ' -f1-3 /proc/loadavg) sobre $(nproc) núcleos"
  echo "salvaguardas  padding $(timeout 6 ros2 param get /robot/local_costmap/local_costmap footprint_padding 2>/dev/null | sed 's/.*: //') · simulate_ahead $(timeout 6 ros2 param get /robot/behavior_server simulate_ahead_time 2>/dev/null | sed 's/.*: //') s"
  RB=$(rumbo_llegada "$BX" "$BY"); echo "rumbo llegada $RB (desde la pose de ahora; en la travesía se recalcula tras el cruce)"
  echo "scripts       $(for f in "$SUMMIT_AB" "$CRUZA" "$LATIDO_PY" "$FOTO_PY"; do [ -f "$f" ] && echo -n "$(basename $f) $(sha256sum "$f" | cut -c1-12) · " || echo -n "FALTA $f · "; done)"
  ;;

lanza)
  if [ -f "$PIDF" ] && kill -0 "$(cat $PIDF)" 2>/dev/null; then echo "ya hay una travesía en marcha (pid $(cat $PIDF)): bash $0 sigue | para"; exit 1; fi
  TS=$(date +%Y%m%d_%H%M%S); R=$AB/robusto_$TS; mkdir -p "$R"; : > "$R/log.txt"
  RUN=$R LOG=$R/log.txt setsid nohup bash "$0" corre "$DEST" > "$R/salida.txt" 2>&1 < /dev/null &
  echo $! > "$PIDF"; ln -sfn "$R" "$ULT"
  sleep 1; echo "travesía lanzada (pid $(cat $PIDF)) · registro $R/log.txt · parar: bash $0 para"
  exec bash "$0" sigue ;;

sigue)
  for i in 1 2 3 4 5 6 7 8 9 10; do [ -e "$ULT/log.txt" ] && break; sleep 1; done
  [ -e "$ULT/log.txt" ] || { echo "no hay travesía lanzada"; exit 1; }
  echo "--- siguiendo $(readlink -f $ULT)/log.txt (Ctrl-C deja de mirar; la travesía sigue) ---"
  tail -n +1 -f "$ULT/log.txt" | sed -u '/=== FIN/q' ;;

para)
  say "PARA pedido a mano"
  [ -f "$PIDF" ] && kill -INT -- -"$(cat $PIDF)" 2>/dev/null
  [ -f "$AB/robusto_hijo.pid" ] && kill -INT -- -"$(cat $AB/robusto_hijo.pid)" 2>/dev/null
  pkill -INT -f "[c]ruza_vano(_v2)?[.]py" 2>/dev/null   # (24-nov) "[c]ruza_vano.py" no casaba con cruza_vano_v2.py
  cancela_todo; for i in 1 2 3; do para_base; done
  sleep 2; [ -f "$PIDF" ] && kill -- -"$(cat $PIDF)" 2>/dev/null; rm -f "$PIDF"
  echo "parado: objetivos de Nav2 cancelados, cruce cortado y cero a la base" ;;

corre)
  RUN=${RUN:-$AB/robusto_$(date +%Y%m%d_%H%M%S)}; mkdir -p "$RUN"; LOG=${LOG:-$RUN/log.txt}
  T0=$(date +%s); dt() { echo "+$(( $(date +%s) - T0 ))s"; }
  # (24-nov) FIN lleva siempre «centro a X m del plano de la puerta»: si el texto no lo trae ya (el cruce con Nav2 lo
  # calcula él), se lee la pose y se añade AL FINAL, sin tocar los literales. Y con FOTO_COSTMAP=1, si se hizo la foto
  # del pre-cruce, la segunda foto va aquí, con el robot ya parado y antes de escribir FIN (no tras un PARA a mano, un
  # láser mudo o un corte sin acuse: ahí no se añade carga ni espera).
  fin() {
    local m=$1 fx fy
    case "$m" in *"del plano de la puerta"*) ;; *) read -r fx fy <<<"$(pos)"; m="$m · centro a $(sp_plano "${fx:-}" "${fy:-}") m del plano de la puerta";; esac
    case "$m" in PARADO_A_MANO*|*LASER_MUDO*|*SIN_LASER*|SIN_ACUSE*) ;; *) case " $FOTOS_HECHAS " in *" pre "*) foto_costmap fin;; esac;; esac
    say "=== FIN: $m · $(dt) ==="; echo "$m" > "$RUN/resultado.txt"; rm -f "$PIDF"; exit "${2:-1}"
  }
  trap 'say "señal recibida: cancelo y paro"; cancela_todo; pkill -INT -f "[c]ruza_vano(_v2)?[.]py"; para_base; fin PARADO_A_MANO 3' INT TERM
  read AX AY _ <<<"$(marca vano_antes)"; read BX BY BYAW <<<"$(marca "$DEST")"
  # 23-nov-2026 (Renxi: «Pre-crossing position after calibration»): PRE_X y PRE_Y sustituyen a la marca vano_antes como
  # posición de pre-cruce; el rumbo de pre-cruce es EJE. Sin ellas, todo queda como estaba.
  if [ -n "${PRE_X:-}" ] && [ -n "${PRE_Y:-}" ]; then AX=$PRE_X; AY=$PRE_Y; PRE_PUESTA=1; else PRE_PUESTA=0; fi
  [ -n "${AX:-}" ] && [ -n "${BX:-}" ] || fin "FALTAN_MARCAS (vano_antes o $DEST en $M)"
  say "=== A → PUERTA → $DEST · robusto · desde $(pos)yaw $(yaw)° · eje ${EJE}° ==="
  [ "$PRE_PUESTA" = 1 ] && say "posición de pre-cruce PUESTA A MANO: ($AX, $AY) rumbo ${EJE}° (en lugar de la marca vano_antes)"

  # --- 0) comprobaciones que paran ---
  latido_vivo || { say "arranco el latido del láser"; setsid nohup python3 "$LATIDO_PY" >/dev/null 2>&1 < /dev/null & sleep 5; }
  scan_ok || fin "SIN_LASER (latido de hace $(edad scan) s)"
  python3 -c "import sys; sys.exit(0 if $(edad map_odom) < 5.0 else 1)" || fin "AMCL_SIN_LOCALIZAR: bash $SUMMIT_AB pose A"
  timeout 6 ros2 lifecycle get /robot/bt_navigator 2>/dev/null | grep -q "^active" || fin "NAV2_INACTIVO (bt_navigator): bash ~/Desktop/summit_listo.sh en gpuedge"
  DR=$(drives)
  if [ -n "$DR" ]; then
    case "$DR" in *0x0628*) fin "SETA_PULSADA ($DR)";; esac
    [ "$(echo $DR | tr ' ' '\n' | grep -c 0x0637)" = 4 ] || fin "DRIVES_NO_LISTOS ($DR): ver Bloqueo de motores"
    say "drives 4/4 Operation Enabled"
  fi
  say "salvaguardas: padding $(timeout 6 ros2 param get /robot/local_costmap/local_costmap footprint_padding 2>/dev/null | sed 's/.*: //') · simulate_ahead $(timeout 6 ros2 param get /robot/behavior_server simulate_ahead_time 2>/dev/null | sed 's/.*: //') s"

  # --- 1) Nav2 hasta vano_antes, y alineación ---
  CRUZADO=0; INTENTO=0; CORTE_HECHO=0
  [ -n "${CORTE_MARCA:-}" ] && rm -f "$CORTE_MARCA" "$CORTE_MARCA.acuse" "$CORTE_MARCA.tmp"
  while [ $CRUZADO = 0 ]; do
    INTENTO=$((INTENTO+1)); [ $INTENTO -le 3 ] || fin "NO_CRUZA tras 3 intentos sin empezar a moverse (SIN_VANO): mirar la puerta y la pose"
    if [ $INTENTO = 1 ] || [ "${VOLVER_NAV:-0}" = 1 ]; then
      OK=0
      for k in 1 2; do
        say "--- 1) Nav2 hasta vano_antes ($AX, $AY, ${EJE}°) · intento $k"
        navega vano_antes "$AX" "$AY" "$EJE" 120 0.12; r=$?
        [ $r = 2 ] && fin "LASER_MUDO en Nav2 hacia la puerta"
        [ $r = 0 ] && { OK=1; break; }
        say "    limpio costmaps y reintento"; limpia_costmaps; sleep 3
      done
      [ $OK = 1 ] || fin "NO_LLEGA_A_LA_PUERTA (2 intentos de Nav2)"
    fi
    say "--- 2) alineo con el eje ${EJE}°"
    if ! alinear "$EJE" 1.5; then
      YN=$(yaw); E=$(python3 -c "print('%.1f' % ((($EJE)-($YN)+180)%360-180))" 2>/dev/null || echo 99)
      python3 -c "import sys; sys.exit(0 if abs(${E:-99}) <= 3.5 else 1)" || { say "    sin alinear (error ${E}°): vuelvo a vano_antes"; VOLVER_NAV=1; continue; }
      say "    error ${E}° ≤ 3,5°: cruza_vano lo tolera, sigo"
    fi
    scan_ok || fin "SIN_LASER antes del cruce"
    corte_sombra
    foto_costmap pre      # (24-nov) sólo con FOTO_COSTMAP=1: robot parado y alineado, tras el acuse y antes de cruzar
    # (24-nov, revisión) la foto mete hasta 14 s y un proceso más: se vuelve a mirar el láser antes de cruzar. Sin la foto, nada.
    if [ "${FOTO_COSTMAP:-0}" = 1 ]; then sleep 2; scan_ok || fin "SIN_LASER tras la foto de costmaps"; fi
    # 23-nov-2026 (Adrián a Renxi: «basic nav2 with nothing optimizing the door crosssing»; Renxi: «hat is the way»): con CRUCE_MODO=nav2 no se usa cruza_vano.
    # Tras el corte alineado, UN objetivo de Nav2 hasta el destino, que atraviesa la puerta con mapa y AMCL. Sin reintentos
    # nuestros ni limpieza de costmaps; las recuperaciones son las del propio Nav2. La guarda de láser sigue puesta.
    if [ "${CRUCE_MODO:-laser}" = nav2 ]; then CRUZADO=2; break; fi
    read PX0 PY0 <<<"$(pos)"
    MET=$(python3 -c "import math; s=(($AX)-(${PX0:-$AX}))*math.cos(math.radians($EJE))+(($AY)-(${PY0:-$AY}))*math.sin(math.radians($EJE)); s=max(-0.15,min(0.30,s)); print('%.2f %.2f' % ($METROS+s, s))")
    read _ CORTO <<<"$MET"; METROS_EF=$METROS
    CSV=$RUN/holgura_$(date +%H%M%S).csv
    say "--- 3) cruce por holgura ($(basename $CRUZA), sin AMCL ni costmap) · intento $INTENTO · $METROS_EF m (se quedó a $CORTO m de vano_antes) · CSV $(basename $CSV)"
    python3 "$CRUZA" --metros "$METROS_EF" --csv "$CSV" --cmd "$CMD" > "$RUN/cruce_$INTENTO.txt" 2>&1
    CR=$?; LC=$(grep -m1 '^cruce:' "$RUN/cruce_$INTENTO.txt")
    say "    ${LC:-sin línea de resultado: $(tail -2 $RUN/cruce_$INTENTO.txt | tr '\n' ' ')}"
    MOT=$(echo "$LC" | awk -F' · ' '{sub(/^cruce: /, "", $1); print $1}'); DIS=$(echo "$LC" | awk -F' · ' '{split($2, a, " "); print a[1]+0}')
    para_base
    if [ $CR = 0 ]; then CRUZADO=1; break; fi
    case "$MOT" in
      SIN_VANO|SIN_DATOS)
        if python3 -c "import sys; sys.exit(0 if ${DIS:-9} < 0.10 else 1)"; then
          say "    $MOT sin haberse movido (${DIS} m): es seguro reintentar · limpio costmaps y realineo"; limpia_costmaps; sleep 2
          VOLVER_NAV=$( [ $INTENTO -ge 2 ] && echo 1 || echo 0 ); continue
        fi
        fin "CRUCE_INCOMPLETO ($MOT a ${DIS} m): Natan lo saca con el mando";;
      *) fin "CRUCE_PARADO ($MOT a ${DIS} m, dentro o junto al marco): NO se reintenta; Natan lo saca con el mando";;
    esac
  done
  if [ $CRUZADO = 2 ]; then
    read YB FU <<<"$(rumbo_llegada "$BX" "$BY")"; case "${YB:-nan}" in nan|"") YB=$BYAW; FU="marca";; esac
    say "--- 3n) CRUCE CON NAV2 BÁSICO (mapa + AMCL, sin cruza_vano): un objetivo hasta $DEST ($BX, $BY) con rumbo ${YB}° ($FU), sin reintentos nuestros"
    navega "$DEST" "$BX" "$BY" "$YB" 150 0.25; r=$?
    # (24-nov, revisión) el intento ya terminó o agotó sus 150 s: si el cliente murió por el tope y el objetivo siguiera
    # vivo en Nav2, el robot seguiría moviéndose con FIN ya escrito. Se cancela ANTES del cero. No cambia el intento.
    cancela_todo
    para_base
    read PX PY <<<"$(pos)"
    S=$(python3 -c "import math; print('%.2f' % (((${PX:-nan})-($AX))*math.cos(math.radians($EJE))+((${PY:-nan})-($AY))*math.sin(math.radians($EJE))))" 2>/dev/null || echo nan)
    CZ=$(python3 -c "print('CRUZÓ' if float('$S') >= ${S_CRUZADO:-1.20} else 'NO_CRUZÓ')" 2>/dev/null || echo SIN_POSE)
    [ "$S" = nan ] && CZ=SIN_POSE
    DET="en (${PX:-?}, ${PY:-?}) yaw $(yaw)° · avance $S m desde vano_antes (cruzado si ≥ ${S_CRUZADO:-1.20})"
    # posición respecto al plano de la puerta del mapa (centro 1,779 −4,217; eje −96,6°): no depende de dónde se paró antes
    SP=$(python3 -c "import math; t=math.radians(${PUERTA_EJE:--96.6}); print('%.2f' % (((${PX:-nan})-(${PUERTA_CX:-1.779}))*math.cos(t)+((${PY:-nan})-(${PUERTA_CY:--4.217}))*math.sin(t)))" 2>/dev/null || echo nan)
    if [ "$PRE_PUESTA" = 1 ]; then
      CZ=$(python3 -c "print('CRUZÓ' if float('$SP') >= ${SP_CRUZADO:-0.40} else 'NO_CRUZÓ')" 2>/dev/null || echo SIN_POSE); [ "$SP" = nan ] && CZ=SIN_POSE
      DET="en (${PX:-?}, ${PY:-?}) yaw $(yaw)° · centro a $SP m del plano de la puerta (cruzado si ≥ ${SP_CRUZADO:-0.40}) · pre-cruce puesto en ($AX, $AY, ${EJE}°)"
    else
      DET="$DET · centro a $SP m del plano de la puerta"
    fi
    [ $r = 2 ] && fin "NAV2_BASICO · $CZ · LASER_MUDO · $DET"
    [ $r = 0 ] && fin "NAV2_BASICO · $CZ · LLEGÓ a $DEST · $DET · a $(distancia "$BX" "$BY" "${PX:-0}" "${PY:-0}") m de $DEST" 0
    fin "NAV2_BASICO · $CZ · Nav2 no llegó a $DEST · $DET · si está en el marco, Natan lo saca con el mando"
  fi
  say "    $(dt) cruzado · en $(pos)yaw $(yaw)°"
  [ "${HASTA:-}" = cruce ] && fin "CRUZADO (prueba con HASTA=cruce: sin tramo a $DEST) · cruces intentados $INTENTO" 0

  # --- 4) Nav2 hasta B, con el rumbo de llegada ---
  if [ "$B_RUMBO" = marca ]; then YB=$BYAW; FU="marca"; else read YB FU <<<"$(rumbo_llegada "$BX" "$BY")"; fi
  case "$YB" in nan|"") YB=$BYAW; FU="marca (no pude calcular el de llegada)";; esac
  say "--- 4) Nav2 hasta $DEST ($BX, $BY) con rumbo ${YB}° ($FU; la marca dice ${BYAW}°)"
  OK=0
  for k in 1 2 3; do
    scan_ok || fin "SIN_LASER antes de ir a $DEST"
    say "    intento $k"
    navega "$DEST" "$BX" "$BY" "$YB" 150 0.25; r=$?
    [ $r = 2 ] && fin "LASER_MUDO en Nav2 hacia $DEST"
    [ $r = 0 ] && { OK=1; break; }
    say "    limpio costmaps y reintento"; limpia_costmaps; sleep 3
    [ "$B_RUMBO" = marca ] || { read YB2 FU2 <<<"$(rumbo_llegada "$BX" "$BY")"; case "$YB2" in nan|"") ;; *) YB=$YB2;; esac; }
  done
  read PX PY <<<"$(pos)"
  HM=$(python3 -c "
import csv, glob, os
fs = sorted(glob.glob('$RUN/holgura_*.csv'), key=os.path.getmtime)
f = [r for r in csv.DictReader(open(fs[-1]))] if fs else []
i = [float(r['holg_izq']) for r in f if r['holg_izq'] not in ('', 'nan')]; d = [float(r['holg_der']) for r in f if r['holg_der'] not in ('', 'nan')]
print('izq %.0f mm · der %.0f mm' % (1000 * min(i), 1000 * min(d)) if i and d else 'sin datos')" 2>/dev/null)
  [ $OK = 1 ] || fin "NO_LLEGA_A_$DEST tras 3 intentos · en ($PX, $PY) · holgura del cruce: $HM"
  fin "LLEGÓ a $DEST · en ($PX, $PY) yaw $(yaw)° · a $(distancia "$BX" "$BY" "$PX" "$PY") m · holgura mínima del cruce: $HM · cruces intentados $INTENTO" 0 ;;

fotocostmap)
  # (24-nov) Prueba SIN MOVER de la foto de costmaps: para hacerla una vez en A antes de usar FOTO_COSTMAP=1 en una
  # travesía. Dice la carga y la edad del láser antes y 5 s después: si el láser se calla, no usarla.
  if [ -f "$PIDF" ] && kill -0 "$(cat "$PIDF")" 2>/dev/null; then echo "hay una travesía en marcha: no hago la prueba"; exit 1; fi
  RUN=$AB/costmap_prueba_$(date +%Y%m%d_%H%M%S); mkdir -p "$RUN"; LOG=$RUN/log.txt
  latido_vivo || { say "arranco el latido del láser"; setsid nohup python3 "$LATIDO_PY" >/dev/null 2>&1 < /dev/null & sleep 5; }
  say "prueba de la foto de costmaps, sin mover · carga $(cut -d' ' -f1-3 /proc/loadavg) · láser de hace $(edad scan) s"
  FOTO_COSTMAP=1; foto_costmap prueba
  sleep 5; say "5 s después · carga $(cut -d' ' -f1-3 /proc/loadavg) · láser de hace $(edad scan) s · $RUN"
  ;;

*) sed -n 2,13p "$0" ;;
esac
