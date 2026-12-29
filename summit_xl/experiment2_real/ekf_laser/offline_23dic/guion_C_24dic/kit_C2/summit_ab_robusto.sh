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
#
# 18-dic-2026 · arreglos de OPERATIVA Y REGISTRO tras la sesión del 17-dic. Lo que se le manda al robot NO cambia: los
# mismos objetivos, tolerancias, topes, reintentos, orden y comprobaciones antes de mover; alinear() y el bloque de la
# decisión en la parada están como estaban. NADA DE ESTO HA CORRIDO EN EL ROBOT: sólo en el banco de palo.
#  d) AYUDANTE DE LECTURA (ayudante_ros.py; AYUDANTE=0 lo apaga y todo queda como el 17-dic): un solo proceso que sigue
#     vivo toda la travesía y SÓLO ESCUCHA (pose de AMCL y, mientras dura cada objetivo, lo que antes grababan cuatro
#     `ros2 topic echo` por objetivo). No publica, no llama a servicios y no manda objetivos. La pose y el rumbo de la
#     línea de salida y de la llegada de cada objetivo salen de él; si no está fresco, cae al programa ros2 de siempre.
#  e) OBJETIVO RÁPIDO (`ir_rapido`; IR_RAPIDO=0 lo apaga): manda el objetivo de Nav2 con LA MISMA orden que
#     `summit_ab.sh ir` (misma línea `timeout SEG ros2 action send_goal …`, mismo mensaje, mismo tope, misma cancelación
#     por SIGINT), pero sin las lecturas de pose y de batería de antes y de después, sin cuatro grabadores ros2 por
#     objetivo y mirando cada 0,5 s (no cada 5) si el objetivo ha acabado. Sólo se usa si el summit_ab.sh de esta máquina
#     contiene, literales, las líneas con las que se manda el objetivo (ir_igual); si no, se usa summit_ab.sh ir.
#     HORAS: con el objetivo rápido, la carpeta ~/ab/ir_* lleva además cmd_vel_nav.t.csv y amcl.t.csv (hora de llegada
#     de cada mensaje, reloj del robot, con milésimas, delante). Sin objetivo rápido pero con el ayudante vivo, los
#     mismos ficheros quedan en <travesía>/ayudante/ir_<etiqueta>_<hora>/ (los de summit_ab.sh ir siguen sin hora).
#  f) carga del ordenador al empezar, por objetivo y al acabar (carga.tsv y dos líneas en el registro).
#  g) FOTO_FALLO=1: foto de costmaps (puerta y alrededor del robot) cuando la travesía acaba SIN LLEGAR, con el robot
#     ya parado y antes de FIN. No tras un PARA a mano, un láser mudo, un corte sin acuse o un objetivo que no acabó.
#  h) el registro de Nav2 de ESTA travesía se guarda en su carpeta al acabar (nav2_contenedor.log.gz), después de FIN.
#  i) ID_TRAVESIA=Tnn (lo pone sesion.sh) queda escrito en la carpeta: la recogida la liga por ese id, no por «la última».
#  j) FIN borra <marca>.espera_decision (tras un PARA no queda «esperando» para la travesía siguiente).
#  k) PUNTO DE PASO optativo, INACTIVO sin las variables y sin valor por defecto: PASO_X y PASO_Y (metros, marco del
#     mapa) [y PASO_YAW, grados] añaden UN objetivo de Nav2 antes del de vano_antes, con sus mismos topes e intentos.
#     Es movimiento nuevo: sólo con las variables puestas. No vale con COLOCADO_A_MANO. (b1_llegada_20261218/tramo_A_parada)
#  k) COLOCADO_A_MANO=1 (apagado por defecto; sólo con CRUCE_MODO=nav2): NO navega de A a la parada y NO alinea. Una
#     persona lleva el robot con el mando al punto de pre-cruce; el guion sólo LEE la pose y exige que esté dentro de
#     TOL_AX, TOL_LAT (metros) y TOL_RUM (GRADOS), que NO tienen valor por defecto. Desde ahí, lo de siempre.
#   bash ~/summit_ab_robusto.sh donde        # SIN MOVER: dónde está el robot respecto al punto de pre-cruce pedido
#
# 24-dic-2026 · CANDIDATO C (versión 2) · SIN APROBAR NI DESPLEGAR · NUNCA HA CORRIDO EN EL ROBOT (sólo pruebas sin robot).
# Pedido de Adrián del 24-dic: «el robot debe llegar bien a los objetivos de pose». Lleva DOS cosas separadas.
#
#  A) LA PARADA A MANO (siempre activa: es lo ÚNICO que cambia respecto al guion B con las variables apagadas).
#     Por qué: una travesía lanzada con `lanza` corre en segundo plano y hereda la señal INT IGNORADA. La INT que
#     mandaba `para` no le hacía nada, y el guion sólo se enteraba con la TERM del final, después de cancelar, de tres
#     ceros y de 2 s. Entre tanto podía mandar otro pulso de alinear() u otro objetivo de Nav2 (visto en el banco de
#     palo, sin robot; en las fichas de las travesías del 21 al 23-dic ninguna acabó con una parada a mano).
#     Qué cambia: `para` deja primero la marca ~/ab/para_pedido y manda TERM (no INT) al grupo de la travesía, que
#     corre su trampa enseguida; después cancela y manda los ceros como antes, y espera a que la travesía escriba su
#     FIN (hasta PARA_ESPERA s, 30) antes de la segunda señal. La travesía mira la marca justo antes de cada cosa que
#     mueve la base (un objetivo de Nav2, un pulso de alinear(), el programa de ajuste, el cruce por láser): con la
#     marca puesta cancela, manda el cero y acaba PARADO_A_MANO sin mandar nada más. `corre` borra la marca al empezar.
#     La seta y el mando siguen siendo la parada de verdad: esto es sólo la parada por programa.
#
#  B) EL PROGRAMA DE AJUSTE (apagado por defecto: sin las variables el paso 2 es la alinear() de siempre).
#  l) AJUSTE_NODO=1: la alineación del paso 2 la hace UN programa (AJUSTE_PY, ~/ajuste_parada.py) en vez del bucle de
#     pulsos de alinear(). Pide a AMCL UNA actualización sin movimiento, toma esa pose como ancla y gira con una orden
#     CONTINUA a 20 Hz en lazo cerrado sobre la odometría. NO es la misma ley que alinear(), que manda pulsos de 0,3 s y
#     mira entre pulso y pulso. Usa sus mismas velocidades (1,2 · error, entre 0,05 y 0,20 rad/s; 0,20 por encima de
#     5,7° con el cruce por Nav2), su misma tolerancia (1,5°) y sus mismos 25 s por giro. Como la orden es continua
#     lleva dos frenos propios: si mandando el máximo (0,20 rad/s) el rumbo cambia menos de 0,3° por segundo durante
#     2 s seguidos, deja de girar (NO_GIRA); y nunca manda más giro acumulado que cinco veces (error + 5°)
#     (PRESUPUESTO). Sólo da el giro por bueno con la base PARADA. Deja un resumen sin posiciones en la carpeta de la
#     travesía (ajuste_<hora>.json).
#  m) AJUSTE_AXIAL=1 (sólo con AJUSTE_NODO=1 y SÓLO con el cruce por Nav2; con el cruce por láser no se usa): además,
#     si AMCL dice que el robot quedó CORTO a lo largo del eje, avanza recto a 0,06 m/s mirando el láser de delante,
#     vuelve a preguntar a AMCL y repite hasta 3 veces. Topes: en total nunca manda avanzar más de lo que faltaba al
#     principio + 0,10 m, ni más de 0,35 m; no avanza si la nube de AMCL es más ancha de 0,20 m o no se conoce; y si
#     tras avanzar el rumbo se fue más de 10°, no lo corrige y lo dice. NUNCA retrocede y no corrige el desvío lateral
#     (la base no se mueve de lado). ES MOVIMIENTO NUEVO. AMCL puede leer de menos lo que falta: en el banco 2D
#     (simulación, versión 1) el robot acabó unos 0,06 m corto de verdad con AMCL diciendo que había llegado.
#     OJO: con AJUSTE_AXIAL=1 la compensación de 0,18 m del conductor (--compensa-corto, sólo en recolocaciones) tiene que
#     ir APAGADA, o el robot acabaría esos 0,18 m más allá de lo que pidió el modelo. Eso es un cambio de la declaración.
#     OJO: el programa pide a AMCL 1 actualización sin movimiento (2 o más con el ajuste axial) antes del corte; alinear()
#     no pedía ninguna. Puede cambiar la nube de AMCL que lee la guarda en el corte, hacia cualquier lado.
#  Qué hace el guion con la salida del programa (sólo se fía de un resultado escrito que coincide con esa salida):
#     0 = alineado y parado → sigue al corte · 1 = acabó sin alinear, 2 = parada de seguridad con algo ya mandado →
#     decide como hoy con el rumbo de AMCL (5,7° con cruce por Nav2; 3,5° con el de láser) · 4 = lo cortó una señal (o
#     el proceso murió por INT o TERM) → la travesía ACABA como PARADO_A_MANO, no sigue · cualquier otra cosa (3 = no
#     pudo empezar y no mandó nada, sin resultado, se pasó de AJUSTE_TOPE, 80 s) → manda su cero y alinea con alinear().
#  El programa corre en su propio grupo de procesos y el guion lo espera con `wait`. Una señal TERM al guion corta el
#  programa al momento (corta_ajuste); si el guion muere de golpe, el programa lo nota, manda el cero y sale.
#  Si el último objetivo de Nav2 no acabó por sí mismo (lo cortó el tope de su cliente), el guion cancela los objetivos
#  antes de lanzar el programa, para que no manden los dos a la vez.
#  No cambian: los objetivos de Nav2, los umbrales de llegada (0,30 y 0,20 m), el punto de paso, el corte, la espera de
#  la decisión ni el cruce (un objetivo de Nav2 básico, I141).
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
AYUDANTE=${AYUDANTE:-1}; AYUDANTE_PY=${AYUDANTE_PY:-$HOME/ayudante_ros.py}; AYU_DIR=${AYU_DIR:-}; AYU_PID=""; IR_IGUAL=0
AJUSTE_NODO=${AJUSTE_NODO:-0}; AJUSTE_AXIAL=${AJUSTE_AXIAL:-0}; AJUSTE_PY=${AJUSTE_PY:-$HOME/ajuste_parada.py}; AJUSTE_TOPE=${AJUSTE_TOPE:-80}
PARA_F=$AB/para_pedido; EN_CORRE=0     # (candidato C) la marca que deja `para`; sólo la travesía (rama corre) la mira
YO=$(readlink -f "$0" 2>/dev/null || echo "$0")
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
# (18-dic) Lectura por el AYUDANTE: el dato sólo vale si su estado se escribió hace menos de AYU_FRESCO s (está vivo y
# girando) y ya ha recibido una pose de AMCL. Mismo formato que pos() y yaw(). Si no vale, no imprime nada y devuelve 1.
ayu_lee() {  # ayu_lee pos|yaw|larga|vivo
  [ -n "$AYU_DIR" ] && [ -f "$AYU_DIR/estado.json" ] || return 1
  python3 -c '
import json, math, sys, time
try:
    d = json.load(open(sys.argv[1])); a = d.get("amcl") or {}; q = sys.argv[2]
    if d.get("error") or time.time() - d["escrito_s"] > float(sys.argv[3]): sys.exit(1)
    if q == "vivo": print("vivo"); sys.exit(0)
    if "x" not in a: sys.exit(1)
    yaw = math.degrees(2 * math.atan2(a["qz"], a["qw"]))
    if q == "pos": sys.stdout.write("%.2f %.2f " % (a["x"], a["y"]))
    elif q == "yaw": print("%.1f" % yaw)
    elif q == "larga": print("(%.2f, %.2f) yaw %.0f°  σ x %.2f m  y %.2f m  yaw %.0f°" % (a["x"], a["y"], yaw, a["sx"], a["sy"], a["syaw"]))
    else: sys.exit(1)
except Exception: sys.exit(1)' "$AYU_DIR/estado.json" "$1" "${AYU_FRESCO:-2.0}" 2>/dev/null
}
pos_r() { ayu_lee pos || pos; }     # sólo donde la lectura NO decide nada: líneas del registro (y dónde centrar la foto de un fallo)
yaw_r() { ayu_lee yaw || yaw; }
ayudante_arranca() {  # un proceso, sólo suscripciones; muere con la travesía (vigila al padre) y por su propio tope
  AYU_DIR=""; [ "$AYUDANTE" = 1 ] || return 0
  [ -f "$AYUDANTE_PY" ] || { say "ayudante de lectura: falta $AYUDANTE_PY · sigo como siempre (un programa ros2 por lectura)"; return 0; }
  AYU_DIR=$RUN/ayudante; mkdir -p "$AYU_DIR"; rm -f "$AYU_DIR/graba" "$AYU_DIR/estado.json"
  nice -n "${AYUDANTE_NICE:-5}" python3 "$AYUDANTE_PY" --dir "$AYU_DIR" --padre $$ --tope "${AYUDANTE_TOPE:-3600}" > "$AYU_DIR/salida.txt" 2>&1 < /dev/null &
  AYU_PID=$!
  local i
  for i in $(seq 1 $(( ${AYU_ARRANQUE:-8} * 4 ))); do ayu_lee pos >/dev/null && break; kill -0 "$AYU_PID" 2>/dev/null || break; sleep 0.25; done
  if ayu_lee pos >/dev/null; then say "ayudante de lectura vivo (pid $AYU_PID): sólo escucha, no manda nada al robot"
  else say "ayudante de lectura SIN pose en ${AYU_ARRANQUE:-8} s ($(tail -1 "$AYU_DIR/salida.txt" 2>/dev/null | cut -c1-90)): las lecturas caen al programa ros2 de siempre"; fi
}
ayudante_para() { [ -n "$AYU_PID" ] && kill "$AYU_PID" 2>/dev/null; AYU_PID=""; return 0; }
# (18-dic) ¿Manda el summit_ab.sh de ESTA máquina el objetivo con las líneas que copia ir_rapido? Comparación LITERAL
# (sin el sangrado). Si falta una sola, el objetivo rápido no se usa y se sigue con summit_ab.sh ir.
ir_igual() {
  [ -f "$SUMMIT_AB" ] || { echo 0; return; }
  local n=0 t=0 l
  while IFS= read -r l; do t=$((t+1)); grep -qF -- "$l" "$SUMMIT_AB" && n=$((n+1)); done <<'LINEAS'
quat() { python3 -c "import math,sys; y=math.radians(float(sys.argv[1])); print('%.6f %.6f'%(math.sin(y/2),math.cos(y/2)))" "$1"; }
if [ -f "$MARCAS" ] && [[ "$1" =~ ^[A-Za-z_]+[A-Za-z0-9_\']*$ ]]; then
*) echo "$1 $2 $3";;
shift; NOMBRE=$1; read X Y YAW <<<"$(punto "$@")"; [ "$X" = ERR ] && exit 1; read QZ QW <<<"$(quat "$YAW")"; SEG=${4:-${2:-180}}; [ "$NOMBRE" = "$X" ] && SEG=${4:-180}
timeout $SEG ros2 action send_goal --feedback /robot/navigate_to_pose nav2_msgs/action/NavigateToPose \
"{pose: {header: {frame_id: robot_map}, pose: {position: {x: $X, y: $Y}, orientation: {z: $QZ, w: $QW}}}}" > "$OUT/goal.txt" 2>&1 &
trap 'echo; echo "Ctrl-C: cancelando el goal"; kill -INT $GOAL 2>/dev/null; sleep 2' INT
LINEAS
  [ $n = $t ] && echo 1 || echo 0
}
ir_rapido_vale() {  # ir_rapido_vale X Y YAW SEG → 0 si se puede mandar por el camino rápido
  [ "$AYUDANTE" = 1 ] && [ "${IR_RAPIDO:-1}" = 1 ] && [ "$IR_IGUAL" = 1 ] && [ -n "$AYU_DIR" ] || return 1
  local v; for v in "$@"; do [[ "$v" =~ ^-?[0-9]+([.][0-9]+)?$ ]] || return 1; done
  ayu_lee pos >/dev/null
}
# (18-dic) carga del ordenador del robot, con su etiqueta, en la carpeta de la travesía. Sólo lee /proc/loadavg.
carga_apunta() {
  [ -n "${RUN:-}" ] && [ -d "$RUN" ] && printf '%s\t%s\t%s\t%s\n' "$(date +%s)" "$1" "$(cut -d' ' -f1-3 /proc/loadavg 2>/dev/null)" "$(nproc 2>/dev/null)" >> "$RUN/carga.tsv"
  return 0
}
# (18-dic) Dónde está el robot respecto al punto de pre-cruce pedido, en los dos marcos, y cuánto falta. SIN MOVER:
# sólo cuentas. Salida 0 = dentro de la tolerancia · 1 = fuera · 2 = no hay tolerancia puesta · 3 = sin pose.
donde_calcula() {  # donde_calcula X Y YAW°  PX PY EJE°
  TOL_AX="${TOL_AX:-}" TOL_LAT="${TOL_LAT:-}" TOL_RUM="${TOL_RUM:-}" python3 - "$@" "${PUERTA_CX:-1.779}" "${PUERTA_CY:--4.217}" "${PUERTA_EJE:--96.6}" <<'PYD'
import math, os, sys
try:
    x, y, yaw, px, py, pyaw, cx, cy, eje = (float(v) for v in sys.argv[1:10])
    if any(math.isnan(v) for v in (x, y, yaw, px, py, pyaw)): raise ValueError
except Exception:
    print("    SIN POSE de AMCL (o punto pedido ilegible): no sé dónde está el robot"); sys.exit(3)
OX, OY, EJG = 1.7375, -4.275, -90.0                      # marco del gemelo: d = y - O_y · l = x - O_x · θ = yaw + 90°
def kit(a, b, w):
    t = math.radians(eje); u = (math.cos(t), math.sin(t)); n = (-math.sin(t), math.cos(t))
    return (a - cx) * u[0] + (b - cy) * u[1], (a - cx) * n[0] + (b - cy) * n[1], (w - eje + 180) % 360 - 180
def gem(a, b, w):
    return b - OY, a - OX, (w - EJG + 180) % 360 - 180
ra, rl, rr = kit(x, y, yaw); pa, pl, pr = kit(px, py, pyaw)
print("    pose leída (AMCL): (%.3f, %.3f) yaw %.1f° · punto pedido: (%.3f, %.3f) yaw %.1f°" % (x, y, yaw, px, py, pyaw))
print("    marco del kit (puerta %.3f, %.3f, eje %.1f°): real axial %+.3f m · lateral %+.3f m · rumbo %+.4f rad (%+.1f°) | pedido axial %+.3f · lateral %+.3f · rumbo %+.4f rad"
      % (cx, cy, eje, ra, rl, math.radians(rr), rr, pa, pl, math.radians(pr)))
print("    marco del gemelo (origen %.4f, %.3f, eje %.0f°): real d %+.3f m · l %+.3f m · θ %+.1f° | pedido d %+.3f · l %+.3f · θ %+.1f°"
      % ((OX, OY, EJG) + gem(x, y, yaw) + gem(px, py, pyaw)))
fa, fl, fr = pa - ra, pl - rl, (pr - rr + 180) % 360 - 180
print("    faltan: %+.3f m al frente (+ = hacia la puerta) · %+.3f m al lado (+ = a la IZQUIERDA mirando a la puerta) · %+.1f° (+ = girar a la IZQUIERDA)" % (fa, fl, fr))
try:
    ta, tl, tr = (float(os.environ[k]) for k in ("TOL_AX", "TOL_LAT", "TOL_RUM"))
    if min(ta, tl, tr) <= 0: raise ValueError
except Exception:
    print("    colocación: SIN TOLERANCIA puesta (TOL_AX y TOL_LAT en metros, TOL_RUM en GRADOS): no digo si vale"); sys.exit(2)
ok = abs(fa) <= ta and abs(fl) <= tl and abs(fr) <= tr
print("    colocación: %s de la tolerancia (±%s m al frente, ±%s m al lado, ±%s°)" % ("DENTRO" if ok else "FUERA", os.environ["TOL_AX"], os.environ["TOL_LAT"], os.environ["TOL_RUM"]))
sys.exit(0 if ok else 1)
PYD
}
donde_lee() {  # pide a AMCL una actualización sin movimiento (lo mismo que hace el corte) y deja la pose en DL_X DL_Y DL_YAW
  timeout 8 ros2 service call /robot/request_nomotion_update std_srvs/srv/Empty >/dev/null 2>&1; sleep 1
  # las MISMAS dos lecturas que yaw() y pos(), sin redondear a 0,1° y a 1 cm: aquí la lectura se compara con una tolerancia
  DL_YAW=$(timeout 6 ros2 topic echo --once /robot/amcl_pose --field pose.pose.orientation 2>/dev/null | grep -E '^[[:space:]]*(z|w):' | awk '{print $2}' | tr '\n' ' ' | python3 -c 'import sys,math; v=sys.stdin.read().split(); print("%.2f" % math.degrees(2*math.atan2(float(v[0]),float(v[1])))) if len(v)==2 else print("nan")')
  read -r DL_X DL_Y <<<"$(timeout 6 ros2 topic echo --once /robot/amcl_pose --field pose.pose.position 2>/dev/null | grep -E '^[[:space:]]*(x|y):' | awk '{printf "%.4f ", $2}')"
}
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
  # (18-dic) con FOTO_ROBOT="x y" guarda además la misma ventana centrada en el robot (mismo proceso, mismos mensajes)
  local rob=(); case "${FOTO_ROBOT:-}" in *[0-9]*" "*[0-9]*) read -r -a rob <<<"--robot $FOTO_ROBOT";; esac
  timeout -k 2 "${FOTO_TOPE:-12}" python3 "$FOTO_PY" "$RUN/costmap_$1.json" --espera "${FOTO_ESPERA:-6}" ${rob[@]+"${rob[@]}"} > "$RUN/costmap_$1.txt" 2>&1 || rc=$?
  say "    foto de costmaps ($1) → costmap_$1.json · $(tail -1 "$RUN/costmap_$1.txt" 2>/dev/null) · salida $rc · láser de hace $(edad scan) s"
  return 0
}

# --- Guarda de láser (summit_cruce.sh, 17-sep) ------------------------------------------------------------------
# Corre la orden en su propio grupo de procesos y mira el latido cada ~1,5 s. Dos lecturas seguidas con el scan de más
# de 3 s (≈5 s mudo) → cancela todos los objetivos de Nav2, corta el grupo y para la base.
LASER_MUDO=0
vigilado() {
  local out=$1; shift; LASER_MUDO=0
  si_para_pedido                                  # (candidato C) con un PARA pedido no se manda otro objetivo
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
  carga_apunta "objetivo_${et}_ini"
  # (18-dic) el MISMO objetivo, por el camino rápido si se puede; si no, por summit_ab.sh ir como siempre
  if ir_rapido_vale "$x" "$y" "$yw" "$seg"; then vigilado "$out" env AYU_DIR="$AYU_DIR" bash "$YO" ir_rapido "$x" "$y" "$yw" "$seg"
  else
    # sin objetivo rápido el objetivo va por summit_ab.sh ir, con sus grabadores de siempre (sin hora). Si el ayudante está
    # vivo, graba ADEMÁS lo mismo con la hora de llegada, en la carpeta de la travesía. Sólo escucha: no cambia qué se manda.
    local gd=""
    if [ -n "$AYU_DIR" ] && ayu_lee vivo >/dev/null; then
      gd=$AYU_DIR/ir_${et}_$(date +%H%M%S); mkdir -p "$gd" && printf '%s\n' "$gd" > "$AYU_DIR/graba.tmp" && mv "$AYU_DIR/graba.tmp" "$AYU_DIR/graba"
    fi
    vigilado "$out" bash "$SUMMIT_AB" ir "$x" "$y" "$yw" "$seg"
    [ -n "$gd" ] && rm -f "$AYU_DIR/graba"
  fi
  carga_apunta "objetivo_${et}_fin"
  st=$(grep -oE 'status: [A-Z]+' "$out" | tail -1 | sed 's/status: //')
  [ "$LASER_MUDO" = 1 ] && st=LASER_MUDO
  case "${st:-}" in SUCCEEDED|ABORTED|CANCELED) NAV_ACABO=1;; *) NAV_ACABO=0;; esac   # ¿acabó Nav2 el objetivo por sí mismo?
  # (18-dic) con SUCCEEDED la pose de llegada sólo es para esta línea del registro: vale la del ayudante. Con cualquier
  # otro resultado la pose DECIDE («a menos de TOL m: lo doy por llegado»): se lee con el programa ros2 de siempre.
  if [ "${st:-}" = SUCCEEDED ]; then read px py <<<"$(pos_r)"; else read px py <<<"$(pos)"; fi
  d=$( [ -n "${px:-}" ] && distancia "$x" "$y" "$px" "$py" || echo nan )
  say "    $et: ${st:-SIN_RESULTADO} · en (${px:-?}, ${py:-?}) yaw $(yaw_r)° · a $d m del objetivo · recuperaciones $(grep -oE 'number_of_recoveries: [0-9]+' "$out" | tail -1 | awk '{print $2}')"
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
    si_para_pedido                                # (candidato C) con un PARA pedido no se manda otro pulso
    # (CANDIDATO B, 23-dic, SIN APROBAR NI DESPLEGAR) con cruce por Nav2 y el error por encima del límite de 5,7°, el pulso
    # va al máximo que ya usaba esta función (0,20 rad/s): un pulso más flojo no mueve la base (21-dic: el rumbo no cambiaba).
    W=$(python3 -c "import math; e=math.radians($E); w=min(0.20, max(0.05, abs(e)*1.2)); w=0.20 if ('${CRUCE_MODO:-laser}'=='nav2' and abs($E)>5.7) else w; print('%.3f' % math.copysign(w, e))")
    timeout 2 ros2 topic pub -r 20 -t 6 $CMD geometry_msgs/msg/Twist "{angular: {z: $W}}" >/dev/null 2>&1
    para_base
  done
  para_base; YO=$(yaw_odom); Y=$(python3 -c "print('%.2f' % ((($YO)+($OFF)+180)%360-180))")
  E=$(python3 -c "print('%.2f' % ((($eje)-($Y)+180)%360-180))"); say "    rumbo $Y° · error $E° (se agotó el tiempo, $n pasos)"
  python3 -c "import sys; sys.exit(0 if abs($E) <= $tol else 1)"
}

# --- (CANDIDATO C, 24-dic-2026, SIN APROBAR NI DESPLEGAR) A · La parada a mano ---------------------------------------
# si_para_pedido: fuera de una travesía, o sin la marca de `para`, no hace nada. Con la marca, la travesía no manda nada
# más: cancela los objetivos, manda el cero y termina como PARADO_A_MANO (lo mismo que su trampa de señales).
si_para_pedido() {
  [ "${EN_CORRE:-0}" = 1 ] && [ -f "$PARA_F" ] || return 0
  say "    PARA pedido a mano (marca $(basename "$PARA_F")): no mando nada más · cancelo y paro"
  cancela_todo; para_base
  fin PARADO_A_MANO 3
}

# --- (CANDIDATO C, 24-dic-2026, SIN APROBAR NI DESPLEGAR) B · Alineación por UN programa, apagada por defecto --------
# inicio_de PID: cuándo arrancó ese proceso (en tics desde el arranque de la máquina). Vacío si no existe.
inicio_de() { sed 's/^.*) //' "/proc/$1/stat" 2>/dev/null | cut -d' ' -f20; }
# corta_ajuste: corta el programa de ajuste si está en marcha (su grupo de procesos). Sin programa no hace nada. El
# fichero lleva el pid Y su hora de arranque: si ese pid es ahora otro proceso (fichero viejo), no se le manda nada.
corta_ajuste() {
  local p i
  [ -f "$AB/ajuste_hijo.pid" ] || return 0
  read -r p i < "$AB/ajuste_hijo.pid"; rm -f "$AB/ajuste_hijo.pid"
  case "$p" in ''|*[!0-9]*) return 0;; esac
  [ -z "$i" ] || [ "$(inicio_de "$p")" = "$i" ] || return 0
  kill -INT -- -"$p" 2>/dev/null; return 0
}
# alinea_parada EJE TOL → 0 alineado · 1 no (y el guion decide como siempre con el rumbo de AMCL).
# Sin AJUSTE_NODO=1 es exactamente alinear(). Con él lanza ajuste_parada.py con el punto de la parada ($AX, $AY) y el
# eje, en su propio grupo de procesos (como vigilado()) y esperándolo con `wait`, para que una señal al guion corra su
# trampa al momento. Al volver manda SIEMPRE el cero del guion. Sólo se fía de un resultado escrito cuyo código coincide
# con la salida del proceso (un python que revienta también sale con 1 o 2): 0 = alineado; 1 o 2 = no alineado o parada
# de seguridad. Si el programa salió CORTADO por una señal (salida 4, o muerto por INT o TERM), o si hay un PARA pedido,
# la travesía TERMINA aquí. Cualquier otra cosa (3 = no pudo empezar y no mandó nada, sin resultado, tope de tiempo) →
# alinear().
alinea_parada() {
  local eje=$1 tol=$2 sal extra="" L rc cod pid
  [ "${AJUSTE_NODO:-0}" = 1 ] || { alinear "$eje" "$tol"; return $?; }
  [ -f "$AJUSTE_PY" ] || { say "    ajuste: falta $AJUSTE_PY · alineo como siempre"; alinear "$eje" "$tol"; return $?; }
  si_para_pedido
  # si el último objetivo de Nav2 no acabó por sí mismo (lo cortó el tope de su cliente) puede seguir vivo en Nav2 y
  # mandar a la vez que el programa: se cancela antes
  [ "${NAV_ACABO:-1}" = 1 ] || { say "    ajuste: el último objetivo de Nav2 no acabó por sí mismo: cancelo los objetivos antes de ajustar"; cancela_todo; }
  sal="$RUN/ajuste_$(date +%H%M%S).json"; rm -f "$sal" "${sal%.json}.txt"
  if [ "${AJUSTE_AXIAL:-0}" = 1 ]; then
    if [ "${CRUCE_MODO:-laser}" = nav2 ]; then extra="$extra --axial"
    else say "    ajuste: el avance a lo largo del eje sólo se usa con el cruce por Nav2: aquí sólo alineo"; fi
  fi
  [ "${CRUCE_MODO:-laser}" = nav2 ] && extra="$extra --sobre 5.7"
  setsid timeout -k 5 "${AJUSTE_TOPE:-80}" python3 "$AJUSTE_PY" --x "$AX" --y "$AY" --eje "$eje" --tol-rumbo "$tol" $extra \
      --cmd "$CMD" --odom "$ODOM" --padre $$ --salida "$sal" > "${sal%.json}.txt" 2>>"$RUN/ajuste.err" < /dev/null &
  pid=$!; echo "$pid $(inicio_de $pid)" > "$AB/ajuste_hijo.pid"
  wait $pid; rc=$?
  rm -f "$AB/ajuste_hijo.pid"
  para_base
  L=$(tail -n 1 "${sal%.json}.txt" 2>/dev/null)
  cod=$(python3 -c "import json, sys; print(json.load(open(sys.argv[1])).get('codigo'))" "$sal" 2>/dev/null || echo "")
  say "    ${L:-ajuste: sin línea de resultado} · salida $rc"
  si_para_pedido
  case "$rc" in 4|130|143)
    say "    ajuste: el programa salió CORTADO por una señal (salida $rc, código «${cod:-ninguno}»): no sigo · cancelo y paro"
    cancela_todo; para_base
    fin PARADO_A_MANO 3;;
  esac
  if [ -n "$cod" ] && [ "$cod" = "$rc" ]; then
    case "$cod" in
      0) return 0;;
      1|2) return 1;;
    esac
  fi
  say "    ajuste: no pudo empezar o no dejó resultado (salida $rc, código «${cod:-ninguno}»): alineo como siempre"
  alinear "$eje" "$tol"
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
  echo "objetivo rápido $( [ "$(ir_igual)" = 1 ] && echo "SÍ: $(basename "$SUMMIT_AB") manda el objetivo con las mismas líneas que ir_rapido" || echo "NO: $(basename "$SUMMIT_AB") no trae literales las líneas del objetivo → se usará summit_ab.sh ir, como siempre") · ayudante $( [ -f "$AYUDANTE_PY" ] && echo "está" || echo "FALTA ($AYUDANTE_PY)")"
  echo "scripts       $(for f in "$SUMMIT_AB" "$CRUZA" "$LATIDO_PY" "$FOTO_PY" "$AYUDANTE_PY"; do [ -f "$f" ] && echo -n "$(basename $f) $(sha256sum "$f" | cut -c1-12) · " || echo -n "FALTA $f · "; done)"
  if [ "${AJUSTE_NODO:-0}" = 1 ]; then echo "ajuste        $([ -f "$AJUSTE_PY" ] && echo "$(basename "$AJUSTE_PY") $(sha256sum "$AJUSTE_PY" | cut -c1-12)" || echo "FALTA $AJUSTE_PY") · axial ${AJUSTE_AXIAL:-0}$([ "${AJUSTE_AXIAL:-0}" = 1 ] && [ "${CRUCE_MODO:-laser}" != nav2 ] && echo " (NO se usa: sólo con el cruce por Nav2)") · tope ${AJUSTE_TOPE:-80} s"; fi
  ;;

lanza)
  if [ -f "$PIDF" ] && kill -0 "$(cat $PIDF)" 2>/dev/null; then echo "ya hay una travesía en marcha (pid $(cat $PIDF)): bash $0 sigue | para"; exit 1; fi
  TS=$(date +%Y%m%d_%H%M%S); R=$AB/robusto_$TS; mkdir -p "$R"; : > "$R/log.txt"
  [ -n "${ID_TRAVESIA:-}" ] && printf '%s\n' "$ID_TRAVESIA" > "$R/ID_TRAVESIA.txt"     # (18-dic) la recogida liga por este id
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
  : > "$PARA_F"                                   # (candidato C) lo PRIMERO: con esta marca la travesía no manda nada más
  say "PARA pedido a mano"
  KP=$(cat "$PIDF" 2>/dev/null)
  [ -f "$AB/robusto_hijo.pid" ] && kill -INT -- -"$(cat $AB/robusto_hijo.pid)" 2>/dev/null
  corta_ajuste                                    # (candidato C) el programa de ajuste, si está en marcha
  pkill -INT -f "[c]ruza_vano(_v2)?[.]py" 2>/dev/null   # (24-nov) "[c]ruza_vano.py" no casaba con cruza_vano_v2.py
  # (candidato C) TERM, y no INT, al grupo de la travesía: lanzada con `lanza` (segundo plano, sin terminal) hereda INT
  # IGNORADA y su trampa de INT no puede dispararse; la de TERM sí, y corre enseguida (corta, cancela, cero y FIN).
  case "$KP" in ''|*[!0-9]*) KP=""; rm -f "$PIDF";; *) kill -TERM -- -"$KP" 2>/dev/null;; esac
  cancela_todo; for i in 1 2 3; do para_base; done
  # (candidato C) antes de la segunda señal se espera a que la travesía escriba su FIN (al escribirlo borra $PIDF), para
  # no cortarle a medias la cancelación y el cero de su trampa. Los ceros de aquí arriba ya están mandados.
  if [ -n "$KP" ]; then
    for i in $(seq 1 $(( ${PARA_ESPERA:-30} * 2 ))); do
      [ "$(cat "$PIDF" 2>/dev/null)" = "$KP" ] && kill -0 "$KP" 2>/dev/null || break; sleep 0.5
    done
    if [ "$(cat "$PIDF" 2>/dev/null)" = "$KP" ]; then kill -- -"$KP" 2>/dev/null; rm -f "$PIDF"; fi
  fi
  rm -f "${CORTE_MARCA:-$AB/CORTE_ALINEADO.json}.espera_decision"   # (18-dic) si el guion murió sin pasar por FIN, que no quede «esperando»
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
    case "$m" in PARADO_A_MANO*|*LASER_MUDO*|*SIN_LASER*|SIN_ACUSE*) ;; *) case " $FOTOS_HECHAS " in *" pre "*) foto_costmap fin;;
      *) # (18-dic) FOTO_FALLO=1: foto también cuando acaba SIN LLEGAR (salida distinta de 0), con las comprobaciones
         # previas pasadas y sólo si el último objetivo de Nav2 acabó por sí mismo (si lo cortó el tope puede seguir vivo)
         if [ "${FOTO_FALLO:-0}" = 1 ] && [ "${2:-1}" != 0 ] && [ "${PREVIAS_OK:-0}" = 1 ] && [ "${NAV_ACABO:-1}" = 1 ]; then
           [ -n "${fx:-}" ] || read -r fx fy <<<"$(pos_r)"
           FOTO_COSTMAP=1 FOTO_ROBOT="${fx:-} ${fy:-}" foto_costmap fin
         fi;; esac;; esac
    [ -n "${CORTE_MARCA:-}" ] && rm -f "$CORTE_MARCA.espera_decision"     # (18-dic) acabe como acabe, ya no espera decisión
    # (18-dic) la marca y el acuse de ESTE corte viajan en la carpeta de la travesía (al empezar se borraron los de antes)
    [ -n "${CORTE_MARCA:-}" ] && [ "${CORTE_HECHO:-0}" = 1 ] && cp -p "$CORTE_MARCA" "$CORTE_MARCA.acuse" "$RUN/" 2>/dev/null
    ayudante_para; carga_apunta fin
    say "    carga del ordenador al acabar: $(cut -d' ' -f1-3 /proc/loadavg 2>/dev/null)"
    say "=== FIN: $m · $(dt) ==="; echo "$m" > "$RUN/resultado.txt"; rm -f "$PIDF"
    trap - INT TERM       # (18-dic) la travesía ya está escrita: una señal ahora no debe escribir un segundo FIN
    nav2_guarda
    exit "${2:-1}"
  }
  # (18-dic) el registro de Nav2 de ESTA travesía (desde su arranque), en su carpeta. DESPUÉS de FIN, con el robot parado,
  # con nice y con tope. Sólo lee del contenedor. Si no hay docker (banco) o falla, la travesía ya está terminada igual.
  nav2_guarda() {
    [ "${NAV2_GUARDA:-1}" = 1 ] && command -v docker >/dev/null 2>&1 || return 0
    timeout -k 2 "${NAV2_GUARDA_TOPE:-25}" nice -n 19 bash -c 'docker logs --timestamps --since "$1" nav-loc-navigation-1 2>&1 | tail -n 60000 | gzip -c > "$2.tmp" && mv "$2.tmp" "$2"' _ "$T0" "$RUN/nav2_contenedor.log.gz" >/dev/null 2>&1
    return 0
  }
  trap 'corta_ajuste; say "señal recibida: cancelo y paro"; cancela_todo; pkill -INT -f "[c]ruza_vano(_v2)?[.]py"; para_base; fin PARADO_A_MANO 3' INT TERM
  EN_CORRE=1; rm -f "$PARA_F"     # (candidato C) desde aquí la travesía mira la marca de `para`; una marca de antes no vale
  read AX AY _ <<<"$(marca vano_antes)"; read BX BY BYAW <<<"$(marca "$DEST")"
  # 23-nov-2026 (Renxi: «Pre-crossing position after calibration»): PRE_X y PRE_Y sustituyen a la marca vano_antes como
  # posición de pre-cruce; el rumbo de pre-cruce es EJE. Sin ellas, todo queda como estaba.
  if [ -n "${PRE_X:-}" ] && [ -n "${PRE_Y:-}" ]; then AX=$PRE_X; AY=$PRE_Y; PRE_PUESTA=1; else PRE_PUESTA=0; fi
  [ -n "${AX:-}" ] && [ -n "${BX:-}" ] || fin "FALTAN_MARCAS (vano_antes o $DEST en $M)"
  # (18-dic) id de la sesión, carga al empezar, ayudante de lectura y si vale el objetivo rápido. Nada de esto mueve nada.
  [ -n "${ID_TRAVESIA:-}" ] && { [ -f "$RUN/ID_TRAVESIA.txt" ] || printf '%s\n' "$ID_TRAVESIA" > "$RUN/ID_TRAVESIA.txt"; }
  PREVIAS_OK=0; NAV_ACABO=1; carga_apunta inicio
  say "travesía ${ID_TRAVESIA:-sin id de sesión} · carga del ordenador al empezar: $(cut -d' ' -f1-3 /proc/loadavg 2>/dev/null) ($(nproc 2>/dev/null) núcleos)"
  ayudante_arranca
  IR_IGUAL=$(ir_igual)
  [ "$AYUDANTE" = 1 ] && [ "${IR_RAPIDO:-1}" = 1 ] && [ "$IR_IGUAL" != 1 ] && say "objetivo rápido NO: $(basename "$SUMMIT_AB") no trae literales las líneas con las que se manda el objetivo → summit_ab.sh ir, como siempre"
  say "=== A → PUERTA → $DEST · robusto · desde $(pos_r)yaw $(yaw_r)° · eje ${EJE}° ==="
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

  # (18-dic) COLOCADO_A_MANO=1: sólo con cruce por Nav2 y con las tres tolerancias puestas. Si falta algo, no se hace nada.
  COLOCADO=${COLOCADO_A_MANO:-0}
  if [ "$COLOCADO" = 1 ]; then
    [ "${CRUCE_MODO:-laser}" = nav2 ] || fin "COLOCADO_A_MANO sólo vale con CRUCE_MODO=nav2 (el cruce por láser reintenta volviendo a navegar) · no se ha movido nada" 4
    for v in "${TOL_AX:-}" "${TOL_LAT:-}" "${TOL_RUM:-}"; do
      [[ "$v" =~ ^[0-9]+([.][0-9]+)?$ ]] && python3 -c "import sys; sys.exit(0 if float('$v') > 0 else 1)" || fin "COLOCADO_A_MANO sin tolerancia: hacen falta TOL_AX y TOL_LAT (metros) y TOL_RUM (GRADOS), mayores que 0; no tienen valor por defecto · no se ha movido nada" 4
    done
  fi
  # (18-dic) PUNTO DE PASO optativo: PASO_X y PASO_Y (metros, marco del mapa), los dos y numéricos, o ninguno; PASO_YAW
  # (grados) optativo. SIN valor por defecto: sin las variables el guion hace lo de siempre. Mal dado, no se mueve nada.
  if [ -n "${PASO_X:-}${PASO_Y:-}${PASO_YAW:-}" ]; then
    NUMP='^-?[0-9]+([.][0-9]+)?$'
    { [[ "${PASO_X:-}" =~ $NUMP ]] && [[ "${PASO_Y:-}" =~ $NUMP ]] && { [ -z "${PASO_YAW:-}" ] || [[ "$PASO_YAW" =~ $NUMP ]]; }; } \
      || fin "PASO_MAL_DADO: PASO_X y PASO_Y (metros, marco del mapa) van los dos y son números; PASO_YAW (grados) es optativo · no se ha movido nada" 4
    [ "$COLOCADO" = 1 ] && say "punto de paso ($PASO_X, $PASO_Y): no se usa con COLOCADO_A_MANO (no hay Nav2 hasta la parada)"
  fi
  PREVIAS_OK=1      # (18-dic) a partir de aquí, si acaba sin llegar y FOTO_FALLO=1, hay foto de costmaps antes de FIN

  # --- 1) Nav2 hasta vano_antes, y alineación ---
  CRUZADO=0; INTENTO=0; CORTE_HECHO=0; PASO_HECHO=0
  [ -n "${CORTE_MARCA:-}" ] && rm -f "$CORTE_MARCA" "$CORTE_MARCA.acuse" "$CORTE_MARCA.tmp"
  while [ $CRUZADO = 0 ]; do
    INTENTO=$((INTENTO+1)); [ $INTENTO -le 3 ] || fin "NO_CRUZA tras 3 intentos sin empezar a moverse (SIN_VANO): mirar la puerta y la pose"
    if [ "$COLOCADO" = 1 ]; then
      # (18-dic) el robot lo ha traído una persona con el mando: aquí NO se navega ni se alinea, sólo se LEE dónde está
      say "--- 1m) COLOCADO A MANO: sin Nav2 hasta la parada y sin alinear · punto pedido ($AX, $AY, ${EJE}°)"
      donde_lee
      donde_calcula "${DL_X:-nan}" "${DL_Y:-nan}" "${DL_YAW:-nan}" "$AX" "$AY" "$EJE" > "$RUN/colocado.txt" 2>&1; rcol=$?
      while IFS= read -r l; do say "$l"; done < "$RUN/colocado.txt"
      [ $rcol = 0 ] || PREVIAS_OK=0      # sin foto: no se ha movido nada y la persona va a repetir
      [ $rcol = 0 ] || fin "NO_COLOCADO (salida $rcol de la lectura): el robot no está dentro de la tolerancia del punto de pre-cruce · no se ha movido nada · corregir con el mando y repetir" 4
    fi
    if [ "$COLOCADO" != 1 ]; then    # ↓ pasos 1 y 2 de siempre, sin tocar
    if [ $INTENTO = 1 ] || [ "${VOLVER_NAV:-0}" = 1 ]; then
      OK=0
      # (23-dic-2026, decisión de Adrián) A CUÁNTO del objetivo se da por llegado cuando Nav2 NO da SUCCEEDED. Con CRUCE_MODO=nav2:
      # 0,30 m en el punto de paso y 0,20 m en la parada; con cruce por láser sigue 0,12 m en los dos (lo que pide cruza_vano).
      # Por qué: con la variante de llegada (0,10 m · 0,10 rad) Nav2 llega al punto pero no acaba el giro final y aborta a los
      # 10 s («Failed to make progress»): pasó en 4 de los 5 objetivos abortados de T43, T46 y T51, con Nav2 diciendo que le
      # quedaban 0,06–0,10 m (el quinto fue un reintento desde 0,15 m). La pose que decide aquí es la última de /robot/amcl_pose
      # (AMCL la renueva cada 0,05 m o 0,1 rad) y no la que usa Nav2: en T51 difirieron 0,07 m (0,08 m para Nav2, 0,15 m aquí)
      # y con 0,12 m no pasó. El punto de paso sólo aparta el camino del armario: ahí no se mide nada.
      # No cambia qué se le manda al robot ni el límite de alineación; sólo cuándo se repite un objetivo abortado.
      TOL_PASO=0.12; TOL_VANO=0.12
      [ "${CRUCE_MODO:-laser}" = nav2 ] && { TOL_PASO=0.30; TOL_VANO=0.20; }
      for k in 1 2; do
        # (18-dic-2026) PUNTO DE PASO optativo, INACTIVO sin PASO_X y PASO_Y. Un objetivo de Nav2 más, antes del de
        # vano_antes, para que el camino de A a la parada no pase pegado a la esquina del armario (con el inflado 0,15 de
        # B1 el planificador la roza: b1_llegada_20261218/tramo_A_parada/TRAMO_A_PARADA.md). Mismos topes que el objetivo
        # de vano_antes (120 s, 0,12 m) y los mismos 2 intentos, compartidos: un intento fallido del paso gasta uno. Se
        # hace una sola vez por travesía, y sólo si el robot está más lejos de la parada que el propio punto de paso
        # (colocado a mano junto a la puerta, o al volver tras una alineación fallida, no se retrocede a buscarlo).
        if [ -n "${PASO_X:-}" ] && [ -n "${PASO_Y:-}" ] && [ "${PASO_HECHO:-0}" = 0 ]; then
          read -r QX QY <<<"$(pos)"
          if [ -n "${QX:-}" ] && python3 -c "import sys, math; sys.exit(0 if math.hypot($QX-($AX), $QY-($AY)) > math.hypot($PASO_X-($AX), $PASO_Y-($AY)) else 1)"; then
            PASO_RUMBO=${PASO_YAW:-$(python3 -c "import math; print('%.1f' % math.degrees(math.atan2($AY-($PASO_Y), $AX-($PASO_X))))")}
            say "--- 1p) Nav2 hasta el punto de paso ($PASO_X, $PASO_Y, ${PASO_RUMBO}°) · intento $k"
            navega paso "$PASO_X" "$PASO_Y" "$PASO_RUMBO" 120 "$TOL_PASO"; r=$?
            [ $r = 2 ] && fin "LASER_MUDO en Nav2 hacia el punto de paso"
            [ $r = 0 ] || { say "    limpio costmaps y reintento"; limpia_costmaps; sleep 3; continue; }
          else say "    punto de paso ($PASO_X, $PASO_Y): no se usa (el robot ya está más cerca de la parada que él, o sin pose)"; fi
          PASO_HECHO=1
        fi
        say "--- 1) Nav2 hasta vano_antes ($AX, $AY, ${EJE}°) · intento $k"
        navega vano_antes "$AX" "$AY" "$EJE" 120 "$TOL_VANO"; r=$?
        [ $r = 2 ] && fin "LASER_MUDO en Nav2 hacia la puerta"
        [ $r = 0 ] && { OK=1; break; }
        say "    limpio costmaps y reintento"; limpia_costmaps; sleep 3
      done
      [ $OK = 1 ] || fin "NO_LLEGA_A_LA_PUERTA (2 intentos de Nav2)"
    fi
    AJ_ROT=""; if [ "${AJUSTE_NODO:-0}" = 1 ]; then AJ_ROT=" · con ajuste_parada.py"; [ "${AJUSTE_AXIAL:-0}" = 1 ] && [ "${CRUCE_MODO:-laser}" = nav2 ] && AJ_ROT="$AJ_ROT y ajuste a lo largo del eje"; fi
    say "--- 2) alineo con el eje ${EJE}°$AJ_ROT"
    if ! alinea_parada "$EJE" 1.5; then
      YN=$(yaw); E=$(python3 -c "print('%.1f' % ((($EJE)-($YN)+180)%360-180))" 2>/dev/null || echo 99)
      # (22-dic-2026, decisión de Adrián) El 3,5° es lo que tolera cruza_vano (cruce por LÁSER). Con CRUCE_MODO=nav2 ese cruce no
      # se usa: el límite pasa a 5,7° = la tolerancia de rumbo con la que Nav2 da por llegada la parada (yaw_goal_tolerance 0,10 rad).
      # En 30 de 31 intentos del 17 y el 21-dic alinear() agotó sus 25 s con 2–3 pulsos, y AMCL (lo que se lee aquí) sólo publica
      # cada 5,7° de giro. alinear() NO cambia. Con el cruce por láser sigue el 3,5°.
      TOL_AL=3.5; MOT_AL="cruza_vano lo tolera"
      [ "${CRUCE_MODO:-laser}" = nav2 ] && { TOL_AL=5.7; MOT_AL="tolerancia de rumbo de Nav2 (0,10 rad)"; }
      python3 -c "import sys; sys.exit(0 if abs(${E:-99}) <= $TOL_AL else 1)" || { say "    sin alinear (error ${E}°, límite ${TOL_AL}°): vuelvo a vano_antes"; VOLVER_NAV=1; continue; }
      say "    error ${E}° ≤ ${TOL_AL}°: $MOT_AL, sigo"
    fi
    fi                               # ↑ fin de los pasos 1 y 2 (COLOCADO_A_MANO los salta)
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
    si_para_pedido                                # (candidato C) con un PARA pedido no se lanza el cruce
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
  say "    $(dt) cruzado · en $(pos_r)yaw $(yaw_r)°"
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

ir_rapido)
  # (18-dic) Lo MISMO que `summit_ab.sh ir X Y YAW SEG` le manda al robot, con menos programas alrededor. Lo llama
  # navega() dentro de la guarda de láser (vigilado), igual que a summit_ab.sh ir. Las líneas del objetivo, el tope
  # y la cancelación por SIGINT están copiadas de summit_ab.sh y ir_igual() comprueba que siguen siendo las suyas.
  # Lo que NO hace: leer la pose y la batería con un programa ros2 antes de mandar; cuatro `ros2 topic echo` grabando
  # por objetivo (lo graba el ayudante, en los mismos ficheros y sólo mientras dura el objetivo); esperar de 5 en 5 s.
  shift; X=${1:?x}; Y=${2:?y}; YAW=${3:?yaw}; SEG=${4:-180}; TS=$(date +%Y%m%d_%H%M%S)
  read QZ QW <<<"$(python3 -c "import math,sys; y=math.radians(float(sys.argv[1])); print('%.6f %.6f'%(math.sin(y/2),math.cos(y/2)))" "$YAW")"
  OUT=$AB/ir_${X}_$TS; mkdir -p "$OUT"
  echo "=== NAVEGAR a $X ($X, $Y, ${YAW}°) · máx $SEG s · $(date '+%H:%M:%S') · $OUT ===" | tee "$OUT/resumen.txt"
  echo "desde:       $(ayu_lee larga || echo 'sin lectura del ayudante')" | tee -a "$OUT/resumen.txt"
  echo "batería:     (objetivo rápido: no se lee)" | tee -a "$OUT/resumen.txt"
  [ -f "$HOME/summit_captura_persistente.sh" ] && { bash "$HOME/summit_captura_persistente.sh" marca "A→B: goal $X" >/dev/null 2>&1 & }
  CAN1=""; CAN2=""
  if command -v candump >/dev/null 2>&1; then
    timeout $((SEG+5)) candump -L can0,080:7FF > "$OUT/sync.log" 2>/dev/null & CAN1=$!
    timeout $((SEG+5)) candump -L can0,360:7FC > "$OUT/statusword.log" 2>/dev/null & CAN2=$!
  fi
  : > "$OUT/status.txt"; : > "$OUT/amcl.csv"
  printf '%s\n' "$OUT" > "$AYU_DIR/graba.tmp" && mv "$AYU_DIR/graba.tmp" "$AYU_DIR/graba"     # el ayudante graba aquí hasta que se borre
  T0=$(date +%s)
  timeout $SEG ros2 action send_goal --feedback /robot/navigate_to_pose nav2_msgs/action/NavigateToPose \
    "{pose: {header: {frame_id: robot_map}, pose: {position: {x: $X, y: $Y}, orientation: {z: $QZ, w: $QW}}}}" > "$OUT/goal.txt" 2>&1 &
  GOAL=$!
  # Ctrl-C: SIGINT al cliente de la acción, que es quien cancela el goal en Nav2 (nunca mandar otro goal vacío)
  trap 'echo; echo "Ctrl-C: cancelando el goal"; kill -INT $GOAL 2>/dev/null; sleep 2' INT
  K=0
  while kill -0 $GOAL 2>/dev/null; do sleep 0.5; K=$((K+1)); [ $((K % 10)) = 0 ] || continue
    D=$(tail -c 3000 "$OUT/goal.txt" 2>/dev/null | grep -oE 'distance_remaining: [0-9.]+' | tail -1 | awk '{printf "%.2f m", $2}'); R=$(tail -c 3000 "$OUT/goal.txt" 2>/dev/null | grep -oE 'number_of_recoveries: [0-9]+' | tail -1 | awk '{print $2}')
    ST=$(tail -1 "$OUT/status.txt" 2>/dev/null | awk '{print $2}'); P=$(tail -1 "$OUT/amcl.csv" 2>/dev/null | awk -F, 'NF>=2{printf "(%.2f, %.2f)", $1, $2}')
    QS=$(awk -F'#' '{d=$2; if (substr(d,3,2) substr(d,1,2)=="0617") q++} END{print q+0}' "$OUT/statusword.log" 2>/dev/null)
    echo "$(date +%H:%M:%S) +$(( $(date +%s)-T0 ))s  estado=${ST:-?}  quedan=${D:-?}  recuperaciones=${R:-0}  pose=${P:-?}  quickstop=${QS:-0}" | tee -a "$OUT/resumen.txt"
  done; wait $GOAL 2>/dev/null; sleep 2; trap - INT
  rm -f "$AYU_DIR/graba"
  [ -n "$CAN1" ] && kill "$CAN1" 2>/dev/null; [ -n "$CAN2" ] && kill "$CAN2" 2>/dev/null
  {
  echo "--- resultado: $(grep -oE 'Goal (finished|accepted|rejected)[^\n]*|status: [A-Z]+' "$OUT/goal.txt" | tail -2 | tr '\n' ' ')"
  echo "--- transiciones: $(awk '{print $2}' "$OUT/status.txt" | uniq | sed 's/1/ACCEPTED/;s/2/EXECUTING/;s/4/SUCCEEDED/;s/5/CANCELED/;s/6/ABORTED/' | tr '\n' '>')"
  echo "--- llegada:     $(ayu_lee larga || echo 'sin lectura del ayudante')   (goal: $X, $Y, ${YAW}°)"
  [ -s "$OUT/sync.log" ] && awk '{split($1,t,/[()]/); if(p&&t[2]-p<0.005)d++; n++; p=t[2]} END{printf "--- SYNC: %d tramas · dobles %d\n", n, d}' "$OUT/sync.log"
  [ -s "$OUT/statusword.log" ] && echo "--- Quick Stop (0x0617) por nodo: $(awk -F'#' '{d=$2; if (substr(d,3,2) substr(d,1,2)=="0617") print substr($1,length($1)-2)}' "$OUT/statusword.log" | sort | uniq -c | tr '\n' ' ' | sed 's/^$/ninguno/')"
  echo "--- (objetivo rápido: recuperaciones del registro de Nav2 y esfuerzo por rueda no se resumen aquí; quedan effort.csv y el registro de Nav2 de la travesía)"
  } | tee -a "$OUT/resumen.txt" ;;

donde)
  # (18-dic) SIN MOVER: dónde está el robot respecto al punto de pre-cruce pedido (PRE_X PRE_Y EJE si vienen; si no, la
  # marca vano_antes y el eje del guion). Pide a AMCL una actualización sin movimiento, como el corte, y lee con los
  # programas ros2 de siempre. Se puede repetir las veces que haga falta mientras la persona corrige con el mando.
  if [ -f "$PIDF" ] && kill -0 "$(cat "$PIDF")" 2>/dev/null; then echo "hay una travesía en marcha: no leo"; exit 5; fi
  read AX AY _ <<<"$(marca vano_antes)"
  if [ -n "${PRE_X:-}" ] && [ -n "${PRE_Y:-}" ]; then AX=$PRE_X; AY=$PRE_Y; fi
  [ -n "${AX:-}" ] || { echo "no sé el punto de pre-cruce: ni PRE_X PRE_Y ni la marca vano_antes en $M"; exit 3; }
  echo "=== dónde está el robot · $(date '+%F %H:%M:%S') · SIN MOVER · láser de hace $(edad scan) s ==="
  donde_lee
  donde_calcula "${DL_X:-nan}" "${DL_Y:-nan}" "${DL_YAW:-nan}" "$AX" "$AY" "$EJE"; exit $? ;;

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
