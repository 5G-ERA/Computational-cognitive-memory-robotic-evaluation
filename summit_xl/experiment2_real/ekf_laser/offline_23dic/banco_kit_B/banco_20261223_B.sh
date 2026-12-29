#!/bin/bash
# BANCO DE PALO del kit del 18-dic-2026. En una máquina Linux SIN ROS. Sin ROS, sin DDS, sin red, sin robot, sin gemelo, sin
# modelos. Corre los guiones DE VERDAD del kit (el de ayer, 17-dic, y el nuevo) contra un robot de palo: `ros2`, `ssh`,
# `rsync`, `scp`, `docker`, `pkill`, la sombra, el manifiesto y `rclpy` son de mentira (stubs_linux, stubs_ssh, stubs_py).
# El summit_ab.sh es la copia que hay en el banco 2D de gpuedge (24-nov): el del robot no se ha podido leer (apagado).
# Prueba la LÓGICA: qué se manda y en qué orden, qué se recoge y qué se para. NO prueba la navegación, ni los tiempos del
# robot, ni ROS de verdad.     SOLO="1 3" corre sólo esas secciones.
set -u
B=$(cd "$(dirname "$0")" && pwd); . "$B/comun.sh"; guardas
S=$B/corrida18_$(date +%Y%m%d_%H%M%S); mkdir -p "$S"; SOLO=" ${SOLO:-1 2 3 4 5 6 7 8} "; DIA=$(date +%Y%m%d)
echo "banco de palo del 18-dic · $(date '+%F %T %Z') · $S"
echo "$(uname -s) · bash ${BASH_VERSION} · python $(python3 -c 'import sys; print(sys.version.split()[0])') · carga $(cut -d' ' -f1-3 /proc/loadavg)"
echo "kit nuevo:  $(cd "$NUEVO" && sha256sum summit_ab_robusto.sh sesion.sh tras_travesia.sh ficha_travesia.py prueba_b1.sh ayudante_ros.py foto_costmap_puerta.py foto_params.sh parchea_b1.py que_hay_cargado.py b1_llegada_010_acuse1000.yaml b1_nav2_params.yaml | awk '{printf "%s %s · ", $2, substr($1,1,16)}')"
echo "kit de ayer: $(cd "$VIEJO" && sha256sum summit_ab_robusto.sh sesion.sh tras_travesia.sh ficha_travesia.py | awk '{printf "%s %s · ", $2, substr($1,1,16)}')"
echo "summit_ab.sh (copia del banco 2D): $(sha256sum "$AB_REAL" | cut -c1-16)"

# caso18 NOMBRE viejo|nuevo GUION_NAV SOMBRA(si|no) DECISION(-|printf:texto) CUANDO_S EXTRA -- VAR=valor…
#   GUION_NAV: qué contesta «Nav2» a cada objetivo, por orden y separado por comas (SUCCEEDED, ABORTED, ABORTED_CERCA, CUELGA)
#   Corre `summit_ab_robusto.sh corre B` directamente en la casa del robot de palo. Deja RB (la casa) y RC (el código).
caso18() {
  local nombre=$1 cual=$2 guion=$3 sombra=$4 decision=$5 cuando=$6 extra=$7; shift 8
  local KD=$NUEVO; [ "$cual" = viejo ] && KD=$VIEJO
  RB=$S/$nombre; robot_crea "$RB" "$KD" real
  echo "$guion" | tr ',' '\n' > "$RB/nav_guion.txt"
  local M=$RB/ab/CORTE_ALINEADO.json
  case "$extra" in
    ab_distinto) sed -i 's/Ctrl-C: cancelando el goal/Ctrl-C: cancelo el goal/' "$RB/summit_ab.sh";;      # una de las 7 líneas, cambiada
    sin_rclpy) echo 'export PYTHONPATH=/no_existe_de_palo' > "$RB/entorno_extra.sh";;
    pose:*) echo "${extra#pose:}" > "$RB/pose.txt";;
  esac
  latido_inicia "$RB"
  if [ "$sombra" = si ]; then ( while [ ! -f "$M" ] && [ ! -f "$RB/FIN_LATIDO" ]; do sleep 0.3; done; sleep 2; [ -f "$M" ] && echo '{"acuse": "de palo"}' > "$M.acuse" ) & fi
  if [ "$decision" != - ]; then
    ( while [ ! -f "$M.espera_decision" ] && [ ! -f "$RB/FIN_LATIDO" ]; do sleep 0.3; done
      [ -f "$M.espera_decision" ] || exit 0
      sleep "$cuando"; echo "$(date +%s) DECISION_ESCRITA" >> "$RB/movimientos.log"
      printf '%s' "${decision#printf:}" > "$M.decision.tmp"; mv "$M.decision.tmp" "$M.decision" ) &
  fi
  case "$extra" in
    mudo_obj1) ( while ! grep -q "OBJETIVO 1 " "$RB/movimientos.log" && [ ! -f "$RB/FIN_LATIDO" ]; do sleep 0.2; done; sleep 1; touch "$RB/LASER_MUDO" ) & ;;
    mata_ayudante) ( while ! grep -q " IR " "$RB/movimientos.log" && [ ! -f "$RB/FIN_LATIDO" ]; do sleep 0.2; done
                     p=$(jq1 "$RB/run/ayudante/estado.json" pid); case "$p" in ''|*[!0-9]*) ;; *) kill "$p" 2>/dev/null; echo "$p" > "$RB/ayudante_matado.txt";; esac ) & ;;
  esac
  ( cd "$RB" && env HOME="$RB" bash -c '. "$HOME/entorno_palo.sh"; exec env "$@"' _ RUN="$RB/run" LOG="$RB/run.log" CORTE_MARCA="$M" SIN_ACUSE_PARA=1 "$@" \
      bash "$RB/summit_ab_robusto.sh" corre B > "$RB/salida.txt" 2>&1 ); RC=$?
  latido_para "$RB"; wait 2>/dev/null
  echo "      [$nombre] rc $RC · objetivos $(grep -c " OBJETIVO [0-9]" "$RB/movimientos.log") · giros $(grep -c " GIRO " "$RB/movimientos.log") · programas ros2 $(wc -l < "$RB/ros2_llamadas.log") · $(finl "$RB/salida.txt" | cut -c1-120)"
}
rapidos() { ls -d "$1"/ab/ir_*/amcl.t.csv 2>/dev/null | wc -l; }     # objetivos que fueron por el camino rápido
# par NOMBRE [argumentos de caso18 desde GUION_NAV] → corre el kit de ayer y el nuevo y compara lo que se le manda al robot
par() {
  local n=$1; shift
  caso18 "v_$n" viejo "$@"; local RV=$RC DV=$RB
  caso18 "n_$n" nuevo "$@"; local RN=$RC DN=$RB a b c
  a=$(si diff <(manda "$DV") <(manda "$DN")); b=$(si diff <(mueve "$DV") <(mueve "$DN"))
  c=$([ -n "$(finl "$DV/salida.txt")" ] && [ "$(finl "$DV/salida.txt")" = "$(finl "$DN/salida.txt")" ] && echo 1 || echo 0)
  ok "1 · $n: al robot se le manda LO MISMO con el kit de ayer y con el nuevo (órdenes $a · lo que recibe el robot de palo $b · línea FIN $c · código $RV/$RN) y el nuevo fue por el objetivo rápido" \
     $([ "$a$b$c" = 111 ] && [ "$RV" = "$RN" ] && [ "$(rapidos "$DN")" -ge 1 ] && [ "$(manda "$DV" | grep -c "action send_goal")" -ge 1 ] && echo 1 || echo 0) \
     "· $(manda "$DN" | grep -c "action send_goal") objetivos, $(manda "$DN" | grep -c "topic pub") publicaciones, $(manda "$DN" | grep -c "service call") servicios · rápidos $(rapidos "$DN")"
  [ "$a" = 1 ] || { echo "      --- diferencia en las órdenes (ayer < · nuevo >):"; diff <(manda "$DV") <(manda "$DN") | head -12 | cut -c1-220 | sed 's/^/      /'; }
  [ "$b" = 1 ] || { echo "      --- diferencia en lo recibido:"; diff <(mueve "$DV") <(mueve "$DN") | head -8 | cut -c1-220 | sed 's/^/      /'; }
  [ "$c" = 1 ] || { echo "      ayer:  $(finl "$DV/salida.txt")"; echo "      nuevo: $(finl "$DN/salida.txt")"; }
}

if [[ "$SOLO" == *" 1 "* ]]; then
echo; echo "##### 1 · ARREGLO 1 (los ~26 s por objetivo): con el ayudante y el objetivo rápido, al robot se le manda lo mismo"
par nav2_ok          SUCCEEDED,SUCCEEDED         si - 0 - -- CRUCE_MODO=nav2
par laser_ok         SUCCEEDED,SUCCEEDED         si - 0 - --
par aborta_reintenta ABORTED,SUCCEEDED,SUCCEEDED si - 0 - -- CRUCE_MODO=nav2
par no_llega_puerta  ABORTED,ABORTED             si - 0 - -- CRUCE_MODO=nav2
par no_llega_a_B     SUCCEEDED,ABORTED           si - 0 - -- CRUCE_MODO=nav2
# (23-dic, candidato B) este par iba con 6°: por encima de 5,7° el candidato B manda otro pulso A PROPÓSITO (sección 8).
# Aquí va con 5°, donde tiene que mandar lo mismo que el kit del 17-dic.
par llega_torcido    SUCCEEDED,SUCCEEDED         si - 0 - -- CRUCE_MODO=nav2 PALO_YAW_ERR=5
par aborta_cerca     ABORTED_CERCA,SUCCEEDED     si - 0 - -- CRUCE_MODO=nav2
par laser_mudo       CUELGA                      si - 0 mudo_obj1 -- CRUCE_MODO=nav2
par tope_de_tiempo   CUELGA,CUELGA               si - 0 - -- CRUCE_MODO=nav2 PALO_TOPE_ESCALA=0.05
par decision_cruza   SUCCEEDED,SUCCEEDED         si printf:cruza 3 - -- CRUCE_MODO=nav2 DECISION_ESPERA=40
ok "1 · en «llega torcido» alinear() gira (hay publicaciones de giro) y son las mismas" $([ "$(grep -c " GIRO " "$S/v_llega_torcido/movimientos.log")" -ge 1 ] && echo 1 || echo 0) "· $(grep -c " GIRO " "$S/n_llega_torcido/movimientos.log") giros"
ok "1 · en «aborta cerca» los dos lo dan por llegado con la misma lectura" $(grep -q "lo doy por llegado" "$S/v_aborta_cerca/salida.txt" && grep -q "lo doy por llegado" "$S/n_aborta_cerca/salida.txt" && echo 1 || echo 0)
ok "1 · en «láser mudo» y en «tope de tiempo» el objetivo se corta igual (misma señal al cliente de la acción)" \
   $([ "$(grep -c OBJETIVO_CORTADO "$S/v_laser_mudo/movimientos.log")" = "$(grep -c OBJETIVO_CORTADO "$S/n_laser_mudo/movimientos.log")" ] && [ "$(grep -c OBJETIVO_CORTADO "$S/n_laser_mudo/movimientos.log")" -ge 1 ] && [ "$(grep -c OBJETIVO_CORTADO "$S/n_tope_de_tiempo/movimientos.log")" = 2 ] && echo 1 || echo 0)
V=$S/v_nav2_ok; N=$S/n_nav2_ok
igual_que_ayer() { [ "$(si diff <(manda "$V") <(manda "$1"))$(si diff <(mueve "$V") <(mueve "$1"))" = 11 ] && [ "$(finl "$V/salida.txt")" = "$(finl "$1/salida.txt")" ] && echo 1 || echo 0; }
caso18 n_sin_ayudante nuevo SUCCEEDED,SUCCEEDED si - 0 - -- CRUCE_MODO=nav2 AYUDANTE=0
ok "1 · AYUDANTE=0: como el 17-dic (sin ayudante, objetivos por summit_ab.sh ir con sus grabadores) y manda lo mismo" \
   $([ "$(igual_que_ayer "$RB")" = 1 ] && [ "$(rapidos "$RB")" = 0 ] && ! grep -q "ayudante de lectura" "$RB/salida.txt" && [ ! -e "$RB/rclpy_llamadas.log" ] && grep -q "topic echo --csv" "$RB/ros2_llamadas.log" && echo 1 || echo 0)
caso18 n_sin_rapido nuevo SUCCEEDED,SUCCEEDED si - 0 - -- CRUCE_MODO=nav2 IR_RAPIDO=0
ok "1 · IR_RAPIDO=0: ayudante vivo pero los objetivos van por summit_ab.sh ir, y manda lo mismo" $([ "$(igual_que_ayer "$RB")" = 1 ] && [ "$(rapidos "$RB")" = 0 ] && grep -q "ayudante de lectura vivo" "$RB/salida.txt" && echo 1 || echo 0)
con_hora() { python3 -c "
import glob, sys
gs = glob.glob(sys.argv[1] + '/run/ayudante/ir_*/cmd_vel_nav.t.csv'); ok = len(gs) == int(sys.argv[2])
for g in gs:
    T = [l.split(',') for l in open(g) if l.strip()]; A = [l.split(',') for l in open(g.replace('cmd_vel_nav', 'amcl')) if l.strip()]
    ok = ok and len(T) >= 3 and all(len(t) == 7 for t in T) and [float(t[0]) for t in T] == sorted(float(t[0]) for t in T) and len(A) >= 1 and all(len(x) == 5 for x in A)
sys.exit(0 if ok else 1)" "$1" "$2" && echo 1 || echo 0; }
ok "1b · IR_RAPIDO=0: aun sin objetivo rápido, el ayudante deja cmd_vel_nav.t.csv y amcl.t.csv (con hora) de los 2 objetivos en la carpeta de la travesía" $(con_hora "$RB" 2)
caso18 n_ab_distinto nuevo SUCCEEDED,SUCCEEDED si - 0 ab_distinto -- CRUCE_MODO=nav2
ok "1 · si el summit_ab.sh de la máquina NO trae literal una de las 7 líneas copiadas: no hay objetivo rápido (lo dice) y manda lo mismo" $([ "$(igual_que_ayer "$RB")" = 1 ] && [ "$(rapidos "$RB")" = 0 ] && grep -q "objetivo rápido NO" "$RB/salida.txt" && echo 1 || echo 0)
ok "1b · y en ese caso también quedan los ficheros con hora de los 2 objetivos en la carpeta de la travesía" $(con_hora "$RB" 2)
caso18 n_sin_rclpy nuevo SUCCEEDED,SUCCEEDED si - 0 sin_rclpy -- CRUCE_MODO=nav2
ok "1 · si el ayudante no arranca (sin rclpy): lo dice, la travesía sigue con los programas ros2 de siempre y manda lo mismo" $([ "$(igual_que_ayer "$RB")" = 1 ] && [ "$(rapidos "$RB")" = 0 ] && grep -q "ayudante de lectura SIN pose" "$RB/salida.txt" && [ "$RC" = 0 ] && echo 1 || echo 0)
caso18 n_mata_ayudante nuevo SUCCEEDED,SUCCEEDED si - 0 mata_ayudante -- CRUCE_MODO=nav2
ok "1 · si el ayudante MUERE a media travesía: el objetivo siguiente va por summit_ab.sh ir, llega igual y manda lo mismo" $([ "$(igual_que_ayer "$RB")" = 1 ] && [ "$(rapidos "$RB")" = 1 ] && [ -s "$RB/ayudante_matado.txt" ] && [ "$RC" = 0 ] && echo 1 || echo 0) "· rápidos $(rapidos "$RB") de 2"
# el ayudante sólo escucha
ok "1 · el ayudante sólo crea suscripciones (el rclpy de mentira no tiene publicadores ni clientes: si los pidiera, fallaría)" \
   $([ -s "$N/rclpy_llamadas.log" ] && ! cut -d' ' -f4 "$N/rclpy_llamadas.log" | grep -v -E "^(init|Node|create_subscription|destroy_subscription|destroy_node|shutdown)$" | grep -q . && [ "$(jq1 "$N/run/ayudante/estado.json" error)" = None ] && echo 1 || echo 0) \
   "· $(cut -d' ' -f4- "$N/rclpy_llamadas.log" | grep create_subscription | awk '{print $3}' | sort -u | tr '\n' ' ')"
PA=$(jq1 "$N/run/ayudante/estado.json" pid)
ok "1 · al acabar la travesía el ayudante ya no está (pid $PA)" $([ -n "$PA" ] && ! kill -0 "$PA" 2>/dev/null && echo 1 || echo 0)
mkdir -p "$S/huerfano"; echo "1 1 0" > "$S/huerfano/pose.txt"
( sleep 2 ) & PP=$!
( export STUB_DIR=$S/huerfano PYTHONPATH=$B/stubs_py; exec python3 "$NUEVO/ayudante_ros.py" --dir "$S/huerfano" --padre $PP --tope 60 ) > "$S/huerfano/salida.txt" 2>&1 & PH=$!
sleep 6; ok "1 · si muere el guion que lo lanzó, el ayudante se va solo en pocos segundos" $(! kill -0 $PH 2>/dev/null && grep -q "murió el guion" "$S/huerfano/salida.txt" && echo 1 || echo 0) "· $(cat "$S/huerfano/salida.txt" | cut -c1-90)"
kill $PH 2>/dev/null; wait $PH 2>/dev/null
# programas ros2 por travesía y espera alrededor del objetivo, con 1 s de arranque artificial por programa ros2
echo "      programas ros2 por travesía (nav2, 2 objetivos) · ayer: $(wc -l < "$V/ros2_llamadas.log") [$(cuenta_ros2 "$V")]"
echo "      programas ros2 por travesía (nav2, 2 objetivos) · nuevo: $(wc -l < "$N/ros2_llamadas.log") [$(cuenta_ros2 "$N")]"
ok "1 · el kit nuevo lanza menos programas ros2 y ningún grabador «ros2 topic echo --csv»" $([ "$(wc -l < "$N/ros2_llamadas.log")" -lt "$(wc -l < "$V/ros2_llamadas.log")" ] && ! grep -q "topic echo --csv" "$N/ros2_llamadas.log" && echo 1 || echo 0)
caso18 t_ayer viejo SUCCEEDED,SUCCEEDED si - 0 - -- CRUCE_MODO=nav2 PALO_ROS2_ARRANQUE=1.0
caso18 t_nuevo nuevo SUCCEEDED,SUCCEEDED si - 0 - -- CRUCE_MODO=nav2 PALO_ROS2_ARRANQUE=1.0
tiempos() { python3 - "$1" <<'PY'
import re, sys, time, datetime
d = sys.argv[1]; hoy = datetime.date.today()
def hora(l):
    h, m, s = map(int, l[:8].split(':')); return time.mktime(datetime.datetime(hoy.year, hoy.month, hoy.day, h, m, s).timetuple())
L = open(d + '/salida.txt', errors='replace').read().splitlines(); M = [l.split(' ', 2) for l in open(d + '/movimientos.log')]
t_pide = [hora(l) for l in L if '--- 1) Nav2 hasta vano_antes' in l or '--- 3n) CRUCE CON NAV2' in l]
t_res = [hora(l) for l in L if re.search(r'^\S+     (vano_antes|B): [A-Z_]+ · en', l)]
t_obj = [float(m[0]) for m in M if m[1] == 'OBJETIVO']; t_fin = [float(m[0]) for m in M if m[1] == 'IR']
a = [o - p for p, o in zip(t_pide, t_obj)]; b = [r - f for f, r in zip(t_fin, t_res)]
print('%.0f %.0f %s' % (sum(a), sum(b), ' '.join('antes %.0f s, después %.0f s' % x for x in zip(a, b))))
PY
}
read -r AV DV2 RESTO_V <<<"$(tiempos "$S/t_ayer")"; read -r AN DN2 RESTO_N <<<"$(tiempos "$S/t_nuevo")"
echo "      con 1 s de arranque ARTIFICIAL por programa ros2 (el robot no es esto) · ayer: $RESTO_V · nuevo: $RESTO_N"
ok "1 · alrededor de cada objetivo el guion nuevo espera menos (suma antes+después: ayer $((AV+DV2)) s, nuevo $((AN+DN2)) s) y manda lo mismo" $([ $((AN+DN2)) -lt $((AV+DV2)) ] && [ "$(si diff <(manda "$S/t_ayer") <(manda "$S/t_nuevo"))" = 1 ] && echo 1 || echo 0)

echo; echo "##### 1b · HORAS en los grabadores (cmd_vel_nav y pose): ficheros PARALELOS; los de ayer no cambian de formato"
python3 - "$N" <<'PY' > "$S/horas.txt" 2>&1; RH=$?
import glob, os, sys
d = sys.argv[1]; gs = sorted(glob.glob(d + '/ab/ir_*'), key=lambda g: g.rsplit('_', 2)[-2:]); assert len(gs) == 2, gs      # por orden de hora
t_obj = [float(l.split()[0]) for l in open(d + '/movimientos.log') if ' OBJETIVO ' in l]; t_ir = [float(l.split()[0]) for l in open(d + '/movimientos.log') if ' IR ' in l]
for k, g in enumerate(gs):
    # la MISMA expresión con la que secuencias.py (análisis del 17-dic) lee cmd_vel_nav.csv
    V = [tuple(float(v) for v in l.split(",")) for l in open(g + "/cmd_vel_nav.csv") if l.strip() and l[0] in "-0123456789"]
    assert len(V) >= 3 and all(len(v) == 6 for v in V), ('cmd_vel_nav.csv', len(V))
    T = [tuple(float(v) for v in l.split(",")) for l in open(g + "/cmd_vel_nav.t.csv") if l.strip()]
    assert len(T) == len(V) and all(len(t) == 7 for t in T) and all(t[1:] == v for t, v in zip(T, V)), 'cmd_vel_nav.t.csv no casa con cmd_vel_nav.csv'
    ts = [t[0] for t in T]; assert ts == sorted(ts) and t_obj[k] - 2 <= ts[0] and ts[-1] <= t_ir[k] + 6, (ts[0], ts[-1], t_obj[k], t_ir[k])
    assert all(abs(t * 1000 - round(t * 1000)) < 1e-3 for t in ts), 'la hora no va en milésimas'
    A = [l.strip().split(',') for l in open(g + '/amcl.csv') if l.strip()]; AT = [l.strip().split(',') for l in open(g + '/amcl.t.csv') if l.strip()]
    assert len(A) >= 1 and all(len(a) == 3 for a in A) and len(AT) == len(A) and all(len(a) == 5 and a[1:4] == b for a, b in zip(AT, A)), 'amcl'
    assert all(l.startswith("array('d', [") for l in open(g + '/effort.csv')) and all(len(l.split()) == 2 for l in open(g + '/status.txt'))
    print('%s: cmd_vel_nav %d líneas de 6 valores + .t.csv de 7 (hora %.3f … %.3f) · amcl %d líneas de 3 + .t.csv de 5 · effort %d · status %d'
          % (os.path.basename(g), len(V), ts[0], ts[-1], len(A), sum(1 for _ in open(g + '/effort.csv')), sum(1 for _ in open(g + '/status.txt'))))
PY
sed 's/^/      /' "$S/horas.txt" | cut -c1-230
ok "1b · cmd_vel_nav.csv y amcl.csv siguen con el formato de ayer (se leen con la expresión de secuencias.py) y cmd_vel_nav.t.csv y amcl.t.csv llevan delante la hora de llegada, en milésimas, creciente y dentro del objetivo" $([ $RH = 0 ] && echo 1 || echo 0)

echo; echo "##### 1c · ARREGLO 6 en el guion del robot: foto de costmaps cuando acaba sin llegar (FOTO_FALLO=1)"
foto_fin() { [ -s "$1/run/costmap_fin.json" ] && echo 1 || echo 0; }
caso18 f_aborta nuevo ABORTED,ABORTED si - 0 - -- CRUCE_MODO=nav2 FOTO_FALLO=1
ok "1c · no llega a la puerta (Nav2 aborta dos veces): hay foto, ANTES de la línea FIN, con la ventana de la puerta y la del robot" \
   $([ "$(foto_fin "$RB")" = 1 ] && [ "$(grep -n "foto de costmaps (fin)" "$RB/salida.txt" | cut -d: -f1)" -lt "$(grep -n "=== FIN" "$RB/salida.txt" | cut -d: -f1)" ] && [ "$(jq1 "$RB/run/costmap_fin.json" robot_xy)" = "[2.5, 0.5]" ] && [ "$(jq1 "$RB/run/costmap_fin.json" global_robot.res)" = 0.05 ] && [ "$(jq1 "$RB/run/costmap_fin.json" global.res)" = 0.05 ] && echo 1 || echo 0) "· $(grep "foto de costmaps" "$RB/salida.txt" | cut -c10-150)"
caso18 f_sin_variable nuevo ABORTED,ABORTED si - 0 - -- CRUCE_MODO=nav2
ok "1c · sin FOTO_FALLO: no hay foto (como ayer)" $([ "$(foto_fin "$RB")" = 0 ] && echo 1 || echo 0)
caso18 f_llega nuevo SUCCEEDED,SUCCEEDED si - 0 - -- CRUCE_MODO=nav2 FOTO_FALLO=1
ok "1c · si llega: no hay foto de fallo" $([ "$(foto_fin "$RB")" = 0 ] && [ "$RC" = 0 ] && echo 1 || echo 0)
caso18 f_tope nuevo CUELGA,CUELGA si - 0 - -- CRUCE_MODO=nav2 FOTO_FALLO=1 PALO_TOPE_ESCALA=0.05
ok "1c · si el objetivo lo cortó el tope de tiempo (puede seguir vivo en Nav2): NO hay foto" $([ "$(foto_fin "$RB")" = 0 ] && echo 1 || echo 0)
caso18 f_sin_acuse nuevo SUCCEEDED no - 0 - -- CRUCE_MODO=nav2 FOTO_FALLO=1 CORTE_ESPERA=4
ok "1c · SIN_ACUSE: no hay foto (igual que ayer con FOTO_COSTMAP)" $([ "$(foto_fin "$RB")" = 0 ] && grep -q "FIN: SIN_ACUSE" "$RB/salida.txt" && echo 1 || echo 0)
caso18 f_no_b nuevo SUCCEEDED,ABORTED si - 0 - -- CRUCE_MODO=nav2 FOTO_FALLO=1
ok "1c · cruce con Nav2 que no llega a B: hay foto, centrada donde quedó el robot" $([ "$(foto_fin "$RB")" = 1 ] && [ "$(jq1 "$RB/run/costmap_fin.json" robot_xy)" = "[1.86, -3.52]" ] && echo 1 || echo 0)
caso18 f_sin_decision nuevo SUCCEEDED si - 0 - -- CRUCE_MODO=nav2 FOTO_FALLO=1 DECISION_ESPERA=5
ok "1c · SIN_DECISION en la parada: también hay foto (acaba sin llegar, robot parado)" $([ "$(foto_fin "$RB")" = 1 ] && grep -q "FIN: SIN_DECISION" "$RB/salida.txt" && echo 1 || echo 0)
ok "1c · la marca de espera de decisión no queda tras FIN" $([ ! -e "$RB/ab/CORTE_ALINEADO.json.espera_decision" ] && echo 1 || echo 0)
mkdir -p "$S/foto_py"; echo "1.86 -3.52 -89.0" > "$S/foto_py/pose.txt"
( export STUB_DIR=$S/foto_py PYTHONPATH=$B/stubs_py; python3 "$VIEJO/foto_costmap_puerta.py" "$S/foto_py/ayer.json" --espera 2; python3 "$NUEVO/foto_costmap_puerta.py" "$S/foto_py/hoy.json" --espera 2 ) > "$S/foto_py/salida.txt" 2>&1
ok "1c · foto_costmap_puerta.py SIN --robot escribe lo mismo que el de ayer (mismas claves, misma ventana de la puerta)" $(python3 -c "
import json, sys
a = json.load(open(sys.argv[1] + '/ayer.json')); b = json.load(open(sys.argv[1] + '/hoy.json'))
sys.exit(0 if set(a) == set(b) and a['global']['filas'] == b['global']['filas'] and a['global_hueco_por_fila'] == b['global_hueco_por_fila'] and a['global_columnas_de_paso'] == b['global_columnas_de_paso'] else 1)" "$S/foto_py" && echo 1 || echo 0)
fi

# ------------------------------------------------------------------------------------------------------------------
# De aquí en adelante: sesion.sh y compañía (el lado de gpuedge) contra el robot de palo, por el ssh de mentira.
monta() {   # monta NOMBRE viejo|nuevo → RB (robot), G (raíz de la sesión), KG (kit en «gpuedge»), L (lote de hoy)
  local KD=$NUEVO; [ "$2" = viejo ] && KD=$VIEJO
  RB=$S/$1/robot; G=$S/$1/gpuedge; KG=$S/$1/kit; mkdir -p "$S/$1" "$G"; cp -Rp "$KD" "$KG"
  robot_crea "$RB" "$KD" real; latido_inicia "$RB"; L=$G/sombra_$DIA; SL=$RB/exp2_sombra/R/F5b_exploracion/corridas/sombra/sombra_$DIA
}
desmonta() { espera_fin_robot 240; local P; P=$(cat "$RB/sombra.pid" 2>/dev/null); [ -n "$P" ] && kill -INT "$P" 2>/dev/null; latido_para "$RB"; wait 2>/dev/null; }
prepara_nav() { echo "$1" | tr ',' '\n' > "$RB/nav_guion.txt"; rm -f "$RB/nav_n"; echo "${2:-2.50 0.50 -89.0}" > "$RB/pose.txt"; }
ficha() { jq1 "$L/FICHA_$1.json" "$2"; }
lanzadas() { ls -d "$RB"/ab/robusto_2026* 2>/dev/null | wc -l; }

if [[ "$SOLO" == *" 2 "* ]]; then
echo; echo "##### 2 · ARREGLO 2: la sombra se para si se cancela el ENTER y si la travesía acaba sin corte"
monta e2a nuevo; prepara_nav SUCCEEDED,SUCCEEDED
O=$(ses una nav2 < /dev/null 2>&1); r=$?; echo "$O" > "$S/e2a/una1.txt"
ok "2a · ENTER sin terminal: no lanza (rc 5), PARA la sombra recién armada y no queda ninguna viva" $([ $r = 5 ] && echo "$O" | grep -q "sombra parada" && ! sombra_viva && [ "$(lanzadas)" = 0 ] && echo 1 || echo 0) "· $(tail -1 "$RB/sombra_fin.log" 2>/dev/null | cut -d' ' -f2-)"
O=$(ses una nav2 < /dev/null 2>&1); r=$?
ok "2a · el lanzamiento siguiente SÍ arma su sombra (no se la encuentra viva)" $([ $r = 5 ] && ! echo "$O" | grep -q "NO SE ARMÓ" && echo "$O" | grep -q "sombra de palo armada" && echo 1 || echo 0)
ses_pty "$S/e2a/ctrlc.txt" 90 'ENTER lanza|0.5|\x03' -- bash "$KG/sesion.sh" una nav2; r=$?
ok "2b · Ctrl-C en el ENTER (terminal de mentira): rc 130, no lanza, PARA la sombra" $([ $r = 130 ] && grep -q "cancelado: NO se lanzó" "$S/e2a/ctrlc.txt" && grep -q "sombra parada" "$S/e2a/ctrlc.txt" && ! sombra_viva && [ "$(lanzadas)" = 0 ] && echo 1 || echo 0)
ok "2b · los tres lanzamientos cancelados quedaron apuntados como NO lanzados" $([ "$(for f in "$L"/logs/lanzamiento_T*.json; do jq1 "$f" lanzada; done | tr '\n' ' ')" = "False False False " ] && echo 1 || echo 0) "· $(ls "$L/logs" | tr '\n' ' ')"
desmonta
monta e2a_ayer viejo; prepara_nav SUCCEEDED,SUCCEEDED
O=$(ses una nav2 < /dev/null 2>&1); r=$?; V1=$(sombra_viva && echo viva || echo parada)
O=$(ses una nav2 < /dev/null 2>&1); r2=$?
ok "2a · (reproduce el fallo del 17-dic con el kit de ayer) tras cancelar el ENTER la sombra sigue viva y el siguiente lanzamiento se niega" $([ $r = 5 ] && [ "$V1" = viva ] && [ $r2 = 4 ] && echo "$O" | grep -q "LA SOMBRA NO SE ARMÓ" && echo 1 || echo 0)
desmonta

monta e2c nuevo; prepara_nav ABORTED,ABORTED
O=$(echo | ses una nav2 2>&1); r=$?; echo "$O" > "$S/e2c/una1.txt"
ok "2c · travesía que acaba SIN corte (Nav2 aborta antes de la parada): la recogida PARA la sombra" $(echo "$O" | grep -q "travesía sin corte acusado: paro la sombra" && echo "$O" | grep -q ">>> sombra parada" && ! sombra_viva && [[ "$(ficha T01 fin)" == NO_LLEGA_A_LA_PUERTA* ]] && echo 1 || echo 0) "· $(tail -1 "$RB/sombra_fin.log" | cut -d' ' -f2-)"
RU=$(ls -d "$L"/robusto/robusto_* | tail -1)
ok "2c · ARREGLO 6: esa travesía sin llegar trae su foto de costmaps (FOTO_FALLO va puesto por sesion.sh) y la ficha no la pierde" $([ -s "$RU/costmap_fin.json" ] && grep -q "foto de costmaps (fin)" "$RU/log.txt" && echo 1 || echo 0)
prepara_nav SUCCEEDED,SUCCEEDED
O=$(echo | ses una nav2 2>&1); r=$?; echo "$O" > "$S/e2c/una2.txt"
ok "2c · la travesía siguiente (T02) arma su sombra, hace el corte con acuse y cruza; con acuse NO se manda parar la sombra" \
   $(echo "$O" | grep -q "sombra de palo armada para T02" && ! echo "$O" | grep -q "paro la sombra" && [[ "$(ficha T02 fin)" == "NAV2_BASICO · CRUZÓ · LLEGÓ"* ]] && [ "$(ficha T02 ligada_a_esta_sombra)" = True ] && grep -q "T02 terminó por acuse" "$RB/sombra_fin.log" && echo 1 || echo 0)
ok "2c · sin FOTO_FALLO=0, la travesía que llega no trae foto de fallo" $([ ! -e "$(ls -d "$L"/robusto/robusto_* | tail -1)/costmap_fin.json" ] && echo 1 || echo 0)
desmonta
monta e2c_ayer viejo; prepara_nav ABORTED,ABORTED
O=$(echo | ses una nav2 2>&1); V1=$(sombra_viva && echo viva || echo parada); prepara_nav SUCCEEDED,SUCCEEDED
O=$(echo | ses una nav2 2>&1); r2=$?
ok "2c · (reproduce el fallo con el kit de ayer) tras una travesía sin corte la sombra sigue viva y el lanzamiento siguiente se niega" $([ "$V1" = viva ] && [ $r2 = 4 ] && echo "$O" | grep -q "LA SOMBRA NO SE ARMÓ" && echo 1 || echo 0)
desmonta

fi
if [[ "$SOLO" == *" 2 "* || "$SOLO" == *" f3 "* ]]; then      # SOLO="f3": sólo el bloque del arreglo 3
echo; echo "##### 3 · ARREGLO 3: Ctrl-C o terminal cerrada en la terminal de la travesía no matan la recogida"
monta e3 nuevo; prepara_nav SUCCEEDED,SUCCEEDED
ses_pty "$S/e3/ctrlc.txt" 300 'ENTER lanza|0.5|\n' '=== A → PUERTA|1.0|\x03' '>>> recogida de|0.4|\x03' -- bash "$KG/sesion.sh" una nav2; r=$?
ok "3a · Ctrl-C durante la travesía y OTRO durante la recogida (terminal de mentira): la sesión acaba bien (rc 0), la travesía siguió sola y hay ficha ligada" \
   $([ $r = 0 ] && grep -q "Ctrl-C: dejo de seguir" "$S/e3/ctrlc.txt" && [ "$(ficha T01 ligada_a_esta_sombra)" = True ] && [[ "$(ficha T01 fin)" == "NAV2_BASICO · CRUZÓ · LLEGÓ"* ]] && grep -q "^T01" "$L/RESUMEN_SESION.tsv" && grep -q "T01 terminada" "$S/e3/ctrlc.txt" && [ -e "$S/e3/ctrlc.txt.paso3" ] && echo 1 || echo 0)
prepara_nav SUCCEEDED,SUCCEEDED
# con un «setsid» LENTO delante (0,7 s antes de hacer nada): así la SIGHUP del cierre de la sesión llega seguro antes de
# que setsid y nohup hayan hecho efecto, que es la carrera que mató la recogida en una pasada del 18-dic
ses_pty "$S/e3/hup.txt" 300 'ENTER lanza|0.5|\n' '=== A → PUERTA|1.0|@HUPG' -- env PATH="$B/stubs_lento:$B/stubs_ssh:$PATH" bash "$KG/sesion.sh" una nav2; r=$?
espera_fichero "$L/FICHA_T02.json" 240
ok "3b · terminal cerrada (SIGHUP a la sesión) durante la travesía: la sesión muere (rc 129) pero la recogida sigue SOLA y deja la ficha de T02 y su registro en logs/recogida_T02.log" \
   $([ $r = 129 ] && [ -s "$L/logs/recogida_T02.log" ] && [ "$(ficha T02 ligada_a_esta_sombra)" = True ] && [[ "$(ficha T02 fin)" == "NAV2_BASICO · CRUZÓ"* ]] && echo 1 || echo 0) "· $(grep -c . "$L/logs/recogida_T02.log" 2>/dev/null) líneas en recogida_T02.log"
desmonta
# Dos controles con el PEOR caso forzado. Sin forzarlo, la carrera cae de un lado o de otro (visto: el hijo sobrevive si la
# SIGHUP del cierre le llega antes de que suelte las trampas heredadas, y muere si le llega después y antes de setsid).
# Aquí la copia del kit espera 0,3 s tras lanzar la recogida, así la sesión muere con el hijo ya dentro del setsid lento.
#  A) esa copia SIN la línea «trap '' HUP»: la recogida tiene que morir.   B) esa copia CON la línea: tiene que seguir.
retrasa_salida() { sed -i '/setsid nohup bash "\$AQUI\/tras_travesia.sh"/a\    sleep 0.3' "$KG/sesion.sh"; [ "$(grep -c '^    sleep 0.3$' "$KG/sesion.sh")" = 1 ]; }
monta e3_sin_trap nuevo; prepara_nav SUCCEEDED,SUCCEEDED
retrasa_salida; RS=$?; sed -i "/^    trap '' HUP$/d" "$KG/sesion.sh"
ses_pty "$S/e3_sin_trap/hup.txt" 300 'ENTER lanza|0.5|\n' '=== A → PUERTA|1.0|@HUPG' -- env PATH="$B/stubs_lento:$B/stubs_ssh:$PATH" bash "$KG/sesion.sh" una nav2; r=$?
espera_fin_robot 240; sleep 6
ok "3b · control A (copia del kit con la salida retrasada 0,3 s y SIN la línea que ignora SIGHUP antes de lanzar): la recogida muere sin escribir nada" \
   $([ $RS = 0 ] && [ $r = 129 ] && [ ! -s "$L/logs/recogida_T01.log" ] && [ ! -e "$L/FICHA_T01.json" ] && ! grep -q "^    trap '' HUP$" "$KG/sesion.sh" && echo 1 || echo 0)
desmonta
monta e3_con_trap nuevo; prepara_nav SUCCEEDED,SUCCEEDED
retrasa_salida; RS=$?
ses_pty "$S/e3_con_trap/hup.txt" 300 'ENTER lanza|0.5|\n' '=== A → PUERTA|1.0|@HUPG' -- env PATH="$B/stubs_lento:$B/stubs_ssh:$PATH" bash "$KG/sesion.sh" una nav2; r=$?
espera_fichero "$L/FICHA_T01.json" 240
ok "3b · control B (la misma copia retrasada, CON la línea): la recogida sigue sola y deja la ficha" \
   $([ $RS = 0 ] && [ $r = 129 ] && [ -s "$L/logs/recogida_T01.log" ] && [ "$(ficha T01 ligada_a_esta_sombra)" = True ] && grep -q "^    trap '' HUP$" "$KG/sesion.sh" && echo 1 || echo 0)
desmonta
monta e3_ayer viejo; prepara_nav SUCCEEDED,SUCCEEDED
ses_pty "$S/e3_ayer/ctrlc.txt" 300 'ENTER lanza|0.5|\n' '=== A → PUERTA|1.0|\x03' -- bash "$KG/sesion.sh" una nav2; r=$?; espera_fin_robot 240; sleep 2
ok "3a · (reproduce el fallo con el kit de ayer) el mismo Ctrl-C mata la sesión y NO hay ficha de esa travesía" $([ $r != 0 ] && [ ! -e "$L/FICHA_T01.json" ] && [ "$(lanzadas)" = 1 ] && echo 1 || echo 0) "· rc $r"
desmonta

fi
if [[ "$SOLO" == *" 2 "* ]]; then
echo; echo "##### 4 · ARREGLO 4: la recogida se liga a ESTA travesía; el registro de Nav2 se guarda siempre"
monta e4 nuevo; prepara_nav SUCCEEDED,SUCCEEDED
O=$(echo | ses una nav2 2>&1); echo "$O" > "$S/e4/una1.txt"; prepara_nav SUCCEEDED,SUCCEEDED
O2=$(echo | ses una nav2 2>&1); echo "$O2" > "$S/e4/una2.txt"
C1=$(grep -l "^T01$" "$RB"/ab/robusto_2026*/ID_TRAVESIA.txt | xargs dirname | xargs basename)
ok "4a · cada travesía lleva su id en su carpeta del robot y se liga «por su id»" $([ -n "$C1" ] && echo "$O" | grep -q "travesía: .*$C1 · ligada por su id" && [ "$(ficha T01 id_en_la_carpeta)" = T01 ] && [ "$(ficha T02 id_en_la_carpeta)" = T02 ] && [ "$(cat "$L/robusto/$C1/ID_SOMBRA.txt")" = T01 ] && echo 1 || echo 0)
ok "4a · el lanzamiento quedó apuntado (id, hora del robot, carga y arranque de Nav2)" $([ "$(jq1 "$L/logs/lanzamiento_T01.json" lanzada)" = True ] && [ -n "$(jq1 "$L/logs/lanzamiento_T01.json" t0_robot_s)" ] && [ -n "$(jq1 "$L/logs/lanzamiento_T01.json" carga_del_robot_al_lanzar)" ] && echo 1 || echo 0)
O3=$(ses recoge T01 2>&1); echo "$O3" > "$S/e4/recoge.txt"
ok "4b · recogida REPETIDA de T01 con T02 ya hecha (orden nueva «recoge»): vuelve a ligar la carpeta de T01, no la más nueva, y no manda parar ninguna sombra" \
   $(echo "$O3" | grep -q "travesía: .*$C1 · ligada por su id" && [ "$(ficha T01 ligada_a_esta_sombra)" = True ] && ! echo "$O3" | grep -q "paro la sombra" && [ "$(ls -d "$L"/robusto/robusto_*/ | wc -l)" = 2 ] && [ "$(grep -c "^T0" "$L/RESUMEN_SESION.tsv")" = 2 ] && echo 1 || echo 0)
ok "4c · registro de Nav2 de cada travesía guardado en logs/, tomado del que dejó el guion del robot en su carpeta" $([ -s "$L/logs/nav2_contenedor_T01.log" ] && [ -s "$L/logs/nav2_contenedor_T02.log" ] && echo "$O" | grep -q "registro de Nav2 (guardado por el guion del robot al acabar)" && [ "$(ficha T01 registro_de_nav2.lineas)" -ge 5 ] && echo 1 || echo 0) "· $(grep -c . "$L/logs/nav2_contenedor_T01.log") líneas"
prepara_nav SUCCEEDED,SUCCEEDED; : > "$RB/docker_llamadas.log"
O=$(echo | ENTG env NAV2_GUARDA=0 bash "$KG/sesion.sh" una nav2 2>&1); echo "$O" > "$S/e4/una3.txt"
ok "4c · con NAV2_GUARDA=0 delante de «una» (el guion del robot no lo deja): se pide al contenedor DESDE el lanzamiento y HASTA el final de esa travesía" $(echo "$O" | grep -q "registro de Nav2 (pedido al contenedor desde [0-9]* hasta [0-9]*)" && grep -q -- "--since [0-9]* --until [0-9]* nav-loc-navigation-1" "$RB/docker_llamadas.log" && [ -s "$L/logs/nav2_contenedor_T03.log" ] && [ ! -e "$(ls -d "$L"/robusto/robusto_* | tail -1)/nav2_contenedor.log.gz" ] && echo 1 || echo 0)
prepara_nav SUCCEEDED,SUCCEEDED
O=$(echo | ENTG env PALO_SSH_FALLA='lanza B' bash "$KG/sesion.sh" una nav2 2>&1); echo "$O" > "$S/e4/una4.txt"
ok "4d · el SSH falla al lanzar (no hubo travesía): lo dice, no liga nada, PARA la sombra y AUN ASÍ guarda el registro de Nav2" \
   $(echo "$O" | grep -q "NO HUBO TRAVESÍA NUEVA de T04" && [ -s "$L/logs/nav2_contenedor_T04.log" ] && [ "$(ficha T04 ligada_a_esta_sombra)" = False ] && ! sombra_viva && [ "$(lanzadas)" = 3 ] && echo 1 || echo 0)
desmonta
# carpetas SIN id (travesías de un guion anterior): se liga por la hora de lanzamiento. Y el fallo de T28 con el kit de ayer
for cual in nuevo viejo; do
  monta e4t_$cual $cual
  for h in 100000 100500; do mkdir -p "$RB/ab/robusto_${DIA}_$h"; printf '10:00:01 === A → PUERTA → B · robusto · desde 2.50 0.50 yaw -89.0° · eje -89.0° ===\n10:00:40 === FIN: NO_LLEGA_A_LA_PUERTA (2 intentos de Nav2) · centro a -4.70 m del plano de la puerta · +39s ===\n' > "$RB/ab/robusto_${DIA}_$h/log.txt"; echo "NO_LLEGA" > "$RB/ab/robusto_${DIA}_$h/resultado.txt"; done
  T0=$(date -d "${DIA:0:4}-${DIA:4:2}-${DIA:6:2} 10:00:00" +%s)
  O=$(ENTG env DIA="$DIA" ANTES="$RB/ab/robusto_${DIA}_095000" bash "$KG/tras_travesia.sh" T28 1 nav2 "punto del guion" "$T0" "" 2>&1); echo "$O" > "$S/e4t_$cual/tras.txt"
  if [ $cual = nuevo ]; then
    ok "4e · recogida TARDÍA de una travesía sin id (lanzada a las 10:00:00) con otra posterior ya en el robot: liga la de las 10:00:00, por la hora" $(echo "$O" | grep -q "travesía: .*robusto_${DIA}_100000 · ligada por la hora de lanzamiento" && [ -d "$L/robusto/robusto_${DIA}_100000" ] && [ ! -d "$L/robusto/robusto_${DIA}_100500" ] && echo 1 || echo 0)
  else
    ok "4e · (reproduce T28 con el kit de ayer) la misma recogida tardía liga la carpeta MÁS NUEVA, que es de otra travesía" $(echo "$O" | grep -q "travesía: .*robusto_${DIA}_100500" && echo 1 || echo 0)
  fi
  desmonta
done

echo; echo "##### 5 · ARREGLO 5: carga del ordenador del robot en la ficha y en RESUMEN_SESION.tsv"
L=$S/e4/gpuedge/sombra_$DIA
ok "5a · la ficha lleva la carga al lanzar, al empezar, al acabar, por objetivo y al recoger" $(python3 -c "
import json, sys
c = json.load(open(sys.argv[1]))['carga']
ok = all(isinstance(c[k]['c1'], float) for k in ('al_lanzar', 'al_empezar', 'al_acabar', 'al_recoger')) and len(c['por_objetivo']) == 4 and isinstance(c['maxima_en_objetivos_c1'], float) and c['nucleos'] >= 1
sys.exit(0 if ok else 1)" "$L/FICHA_T01.json" && echo 1 || echo 0) "· $(python3 -c "import json,sys; c=json.load(open(sys.argv[1]))['carga']; print({k: c[k]['c1'] for k in ('al_lanzar','al_empezar','al_acabar','al_recoger')}, 'núcleos', c['nucleos'])" "$L/FICHA_T01.json")"
ok "5b · RESUMEN_SESION.tsv: las 7 columnas de ayer en su sitio y dos NUEVAS al final (carga_lanza, carga_fin)" $([ "$(head -1 "$L/RESUMEN_SESION.tsv")" = "$(printf 'id\thora\tcruce\tpre_cruce_pedido\tregistro\tplano_m\tfin\tcarga_lanza\tcarga_fin')" ] && [ "$(awk -F'\t' 'NR>1 && NF!=9' "$L/RESUMEN_SESION.tsv" | wc -l)" = 0 ] && echo 1 || echo 0)
mkdir -p "$S/e5/lote"; printf 'id\thora\tcruce\tpre_cruce_pedido\tregistro\tplano_m\tfin\nT20\t16:44\tnav2\tpunto del guion\tválido\t+1.95\tNAV2_BASICO · CRUZÓ · LLEGÓ a B\nT21\t17:00\tnav2\taxial -1.3 lateral 0.05 rumbo 0.02\tsin registro\t-\tNO_LLEGA_A_LA_PUERTA (2 intentos de Nav2)\n' > "$S/e5/lote/RESUMEN_SESION.tsv"
cp "$S/e5/lote/RESUMEN_SESION.tsv" "$S/e5/ayer.tsv"
python3 "$NUEVO/ficha_travesia.py" --id T31 --lote "$S/e5/lote" --robusto "$L/robusto/$(ls "$L/robusto" | head -1)" --modo nav2 --pedida "punto del guion" > "$S/e5/salida.txt" 2>&1
ok "5c · un RESUMEN_SESION.tsv de ayer (7 columnas) sigue leyéndose igual por nombre y por posición tras añadir una fila nueva; sus filas se rellenan con «-»" $(python3 -c "
import csv, sys
a = list(csv.DictReader(open(sys.argv[1]), delimiter='\t')); n = list(csv.DictReader(open(sys.argv[2]), delimiter='\t'))
pa = [l.rstrip('\n').split('\t') for l in open(sys.argv[1])]; pn = [l.rstrip('\n').split('\t') for l in open(sys.argv[2])]
ok = len(n) == 3 and all(all(n[i][k] == a[i][k] for k in a[i]) for i in range(2)) and all(pn[i][:7] == pa[i] for i in range(3)) and all(len(f) == 9 for f in pn) and pn[1][7:] == ['-', '-'] and n[2]['id'] == 'T31'
sys.exit(0 if ok else 1)" "$S/e5/ayer.tsv" "$S/e5/lote/RESUMEN_SESION.tsv" && echo 1 || echo 0)
mkdir -p "$S/e5/a" "$S/e5/n"; RU1=$L/robusto/$(ls "$L/robusto" | head -1)
python3 "$VIEJO/ficha_travesia.py" --id T01 --lote "$L" --robusto "$RU1" --modo nav2 --pedida "punto del guion" --registro válido --salida "$S/e5/a/F.json" --sin-tsv > /dev/null 2>&1
python3 "$NUEVO/ficha_travesia.py" --id T01 --lote "$L" --robusto "$RU1" --modo nav2 --pedida "punto del guion" --registro válido --salida "$S/e5/n/F.json" --sin-tsv > /dev/null 2>&1
ok "5d · la ficha nueva conserva TODOS los campos de la de ayer con el mismo valor (sobre la misma travesía); lo nuevo se añade" $(python3 -c "
import json, sys
a = json.load(open(sys.argv[1])); n = json.load(open(sys.argv[2])); vol = ('hora_ficha', 'avisos', 'registro_de_nav2')      # la hora a la que se escribe la ficha cambia de una a otra
dif = [k for k in a if k not in vol and a[k] != n.get(k)]
print('campos de ayer %d · distintos %s · nuevos %s' % (len(a), dif, sorted(set(n) - set(a))), file=sys.stderr); sys.exit(0 if not dif and set(a) <= set(n) else 1)" "$S/e5/a/F.json" "$S/e5/n/F.json" 2> "$S/e5/campos.txt" && echo 1 || echo 0) "· $(cut -c1-260 "$S/e5/campos.txt")"

echo; echo "##### 6 · ARREGLO 6: la foto de parámetros se rehace tras cargar B1 y la ficha avisa si es anterior"
monta e6 nuevo
O=$(ses foto 2>&1); F1=$(readlink "$L/PARAMS_SESION.json"); sleep 2
O=$(ENTG env ESPERA_NAV2=1 bash "$KG/prueba_b1.sh" aplica 2>&1); r=$?; echo "$O" > "$S/e6/aplica.txt"; F2=$(readlink "$L/PARAMS_SESION.json")
ok "6a · «prueba_b1.sh aplica»: apunta la carga en CARGAS_NAV2.tsv y REHACE la foto de parámetros (la vigente pasa a ser la nueva)" \
   $([ "$(grep -c "aplica" "$KG/CARGAS_NAV2.tsv" 2>/dev/null)" = 1 ] && [ -n "$F2" ] && [ "$F1" != "$F2" ] && echo "$O" | grep -q ">>> aplicado" && echo 1 || echo 0) "· $F1 → $F2"
ok "6a · lo que «aplica» sube al robot es lo que escribe parchea_b1.py (sin tocar)" $(cmp -s "$RB/deploy/config/override/navigation/nav.yaml" "$(ls "$KG"/nav_b1_*.yaml | tail -1)" && echo 1 || echo 0)
python3 "$KG/ficha_travesia.py" --comprueba-foto --params "$L/$F2" --nav2-arrancado "$(cat "$RB/nav2_arrancado.txt")" --cargas-b1 "$KG/CARGAS_NAV2.tsv" > "$S/e6/comprueba1.txt" 2>&1; r1=$?
python3 "$KG/ficha_travesia.py" --comprueba-foto --params "$L/$F1" --nav2-arrancado "$(cat "$RB/nav2_arrancado.txt")" --cargas-b1 "$KG/CARGAS_NAV2.tsv" > "$S/e6/comprueba2.txt" 2>&1; r2=$?
ok "6b · la foto rehecha está al día (rc 0) y la de antes de cargar B1 NO (rc 1, con aviso)" $([ $r1 = 0 ] && [ $r2 = 1 ] && grep -q "ANTERIOR" "$S/e6/comprueba2.txt" && echo 1 || echo 0)
sleep 2; O=$(ENTG env ESPERA_NAV2=1 FOTO_TRAS_CARGA=0 bash "$KG/prueba_b1.sh" revierte 2>&1); echo "$O" > "$S/e6/revierte.txt"
prepara_nav SUCCEEDED,SUCCEEDED
O=$(echo | ses una nav2 2>&1); echo "$O" > "$S/e6/una.txt"
ok "6c · con la foto SIN rehacer tras otra carga (revierte con FOTO_TRAS_CARGA=0): sesion.sh lo dice ANTES del ENTER y la ficha lo marca" \
   $(echo "$O" | grep -q "AVISO: LA FOTO DE PARÁMETROS ES ANTERIOR" && [ "$(ficha T01 foto_de_parametros_al_dia)" = False ] && python3 -c "import json, sys; sys.exit(0 if any('FOTO DE PARÁMETROS ES ANTERIOR' in a for a in json.load(open(sys.argv[1]))['avisos']) else 1)" "$L/FICHA_T01.json" && [ "$(grep -c . "$KG/CARGAS_NAV2.tsv")" = 2 ] && echo 1 || echo 0)
O=$(ses foto 2>&1); prepara_nav SUCCEEDED,SUCCEEDED; O=$(echo | ses una nav2 2>&1)
ok "6c · rehecha la foto, la travesía siguiente ya no avisa y la ficha dice que está al día" $(! echo "$O" | grep -q "ES ANTERIOR" && [ "$(ficha T02 foto_de_parametros_al_dia)" = True ] && echo 1 || echo 0)
desmonta
fi

if [[ "$SOLO" == *" 3 "* ]]; then
echo; echo "##### 7 · REVISIÓN (a): «cruza» no acepta un ENTER tecleado antes de tiempo"
for cual in nuevo viejo; do
  monta e7_$cual $cual; prepara_nav SUCCEEDED,SUCCEEDED
  ( echo | ses una_llm nav2 > "$S/e7_$cual/una.txt" 2>&1 ) & PU=$!
  espera_fichero "$RB/ab/CORTE_ALINEADO.json.espera_decision" 240
  ENTG env PALO_SSH_RETRASO=1 python3 "$B/pty_palo.py" --log "$S/e7_$cual/cruza.txt" --tope 90 --paso '|0.2|\n' --paso 'ENTER escribe|4|\n' -- bash "$KG/sesion.sh" cruza; r=$?
  wait $PU; T2=$(cut -d. -f1 "$S/e7_$cual/cruza.txt.paso2" 2>/dev/null); TW=$(grep "decision.tmp" "$RB/ssh_llamadas.log" | tail -1 | cut -d' ' -f1)
  if [ $cual = nuevo ]; then
    ok "7a · ENTER tecleado ANTES de que salga la pregunta: no vale; la decisión se escribe sólo tras el ENTER de verdad (4 s después) y la travesía cruza" \
       $([ $r = 0 ] && [ -n "$TW" ] && [ "$TW" -ge "$T2" ] && [[ "$(ficha T01 fin)" == "NAV2_BASICO · CRUZÓ · LLEGÓ"* ]] && echo 1 || echo 0) "· decisión escrita $((TW - T2)) s tras el ENTER de verdad"
    ok "7a · literal de éxito de «cruza», una sola vez y tal cual: «>>> decisión escrita en el robot: cruza»" $([ "$(tr -d '\r' < "$S/e7_$cual/cruza.txt" | grep -c -x ">>> decisión escrita en el robot: cruza")" = 1 ] && ! grep -q "DECISIÓN NO ESCRITA" "$S/e7_$cual/cruza.txt" && echo 1 || echo 0)
  else
    ok "7a · (reproduce el fallo con el kit de ayer) el ENTER tecleado antes SÍ vale: la decisión se escribe sin esperar al ENTER de verdad (la orden acaba antes de que llegue)" $([ -n "$TW" ] && { [ -z "$T2" ] || [ "$TW" -lt "$T2" ]; } && [[ "$(ficha T01 fin)" == "NAV2_BASICO · CRUZÓ"* ]] && echo 1 || echo 0) "· ENTER de verdad: ${T2:-no llegó a mandarse}"
  fi
  desmonta
done

echo; echo "##### 8 · REVISIÓN (b): «registro» ordena T100 después de T99 y dice de qué travesía es el registro y si espera"
for cual in nuevo viejo; do
  monta e8_$cual $cual
  for t in T99:3 T100:5; do mkdir -p "$SL/${t%:*}/salidas"; for i in $(seq 1 "${t#*:}"); do echo "{\"linea_de_palo\": $i}"; done > "$SL/${t%:*}/salidas/registro.jsonl"; done
  O=$(ses registro 2>&1); echo "$O" > "$S/e8_$cual/registro_sin_espera.txt"
  if [ $cual = nuevo ]; then
    ok "8a · con T99 y T100 en el lote y nadie esperando: es T100 (5 líneas), y la línea fija dice «registro de T100: sin espera de decisión»" $([ "$(echo "$O" | grep -c -x "registro de T100: sin espera de decisión")" = 1 ] && echo "$O" | grep -q "^>>> registro de T100: .*/T100/salidas/registro.jsonl · 5 líneas" && ! echo "$O" | grep -q "esperando decisión" && echo 1 || echo 0)
  else
    ok "8a · (reproduce el fallo con el kit de ayer) con T99 y T100 trae el de T99" $(echo "$O" | grep -q "^>>> registro de T99: " && echo 1 || echo 0)
    desmonta; continue
  fi
  prepara_nav SUCCEEDED,SUCCEEDED
  ( echo | ses una_llm nav2 > "$S/e8_$cual/una.txt" 2>&1 ) & PU=$!
  espera_fichero "$RB/ab/CORTE_ALINEADO.json.espera_decision" 240
  mkdir -p "$SL/T150/salidas"; echo '{"señuelo": 1}' > "$SL/T150/salidas/registro.jsonl"      # una carpeta de número más alto que NO es la que espera
  O=$(ses registro 2>&1); echo "$O" > "$S/e8_$cual/registro_esperando.txt"
  ok "8b · con T101 parada esperando (y un T150 de señuelo en el lote): línea fija «registro de T101: esperando decisión», una sola vez" $([ "$(echo "$O" | grep -c -x "registro de T101: esperando decisión")" = 1 ] && ! echo "$O" | grep -q "T150" && echo 1 || echo 0)
  ok "8b · siguen las dos líneas que busca el conductor de ayer: «>>> el robot está esperando decisión: {…}» y «>>> registro de T101: RUTA/T101/salidas/registro.jsonl · N líneas»" \
     $(echo "$O" | grep -q '^>>> el robot está esperando decisión: {"desde_s": [0-9]*, "espera_s": 180, "travesia": "robusto_' && echo "$O" | grep -q -E "^>>> registro de T101: /[^ ]*/T101/salidas/registro.jsonl · [0-9]+ líneas" && echo 1 || echo 0)
  ok "8b · «registro» no escribió nada en el robot ni movió nada (la travesía sigue esperando)" $([ -f "$RB/ab/CORTE_ALINEADO.json.espera_decision" ] && [ ! -e "$RB/ab/CORTE_ALINEADO.json.decision" ] && [ "$(grep -c " OBJETIVO " "$RB/movimientos.log")" = 1 ] && echo 1 || echo 0)
  echo "##### 9 · REVISIÓN (c): literales de «cruza» y la marca de espera no sobrevive a la travesía"
  O=$(echo | ENTG env PALO_SSH_FALLA='decision[.]tmp' bash "$KG/sesion.sh" cruza 2>&1); r=$?
  ok "9a · si la escritura de la decisión FALLA: rc 1, línea «>>> DECISIÓN NO ESCRITA · NO se pudo escribir la decisión …» y NUNCA el literal de éxito" $([ $r = 1 ] && echo "$O" | grep -q "^>>> DECISIÓN NO ESCRITA · NO se pudo escribir la decisión" && ! echo "$O" | grep -q "decisión escrita en el robot" && [ ! -e "$RB/ab/CORTE_ALINEADO.json.decision" ] && echo 1 || echo 0)
  O=$(ses no_cruza 2>&1); r=$?; wait $PU
  ok "9a · «no_cruza»: rc 0 y su literal «>>> decisión escrita en el robot: no_cruza»; la travesía acaba sin cruzar" $([ $r = 0 ] && [ "$(echo "$O" | grep -c -x ">>> decisión escrita en el robot: no_cruza")" = 1 ] && [[ "$(ficha T101 fin)" == DECISION_NO_CRUZA* ]] && echo 1 || echo 0)
  O=$(echo | ses cruza 2>&1); r=$?
  ok "9a · «cruza» sin nadie esperando: rc 1, «ninguna travesía está esperando», sin literal de éxito" $([ $r = 1 ] && echo "$O" | grep -q "ninguna travesía está esperando" && ! echo "$O" | grep -q "decisión escrita en el robot" && echo 1 || echo 0)
  desmonta
done
for cual in nuevo viejo; do
  monta e9_$cual $cual; prepara_nav SUCCEEDED,SUCCEEDED
  ( echo | ses una_llm nav2 > "$S/e9_$cual/una.txt" 2>&1 ) & PU=$!
  espera_fichero "$RB/ab/CORTE_ALINEADO.json.espera_decision" 240; sleep 1
  ENTG ssh robot_de_palo 'bash ~/summit_ab_robusto.sh para' > "$S/e9_$cual/para.txt" 2>&1; wait $PU
  if [ $cual = nuevo ]; then
    ok "9b · un PARA a mano durante la espera de la decisión: la travesía acaba PARADO_A_MANO y NO queda <marca>.espera_decision" $([ ! -e "$RB/ab/CORTE_ALINEADO.json.espera_decision" ] && [[ "$(ficha T01 fin)" == PARADO_A_MANO* ]] && echo 1 || echo 0)
    O=$(ses registro 2>&1)
    ok "9b · y «registro» después dice que nadie espera" $(echo "$O" | grep -q -x "registro de T01: sin espera de decisión" && echo 1 || echo 0)
  else
    ok "9b · (reproduce con el kit de ayer) tras el mismo PARA la marca de espera se queda en el robot" $([ -e "$RB/ab/CORTE_ALINEADO.json.espera_decision" ] && echo 1 || echo 0)
  fi
  desmonta
done
fi

if [[ "$SOLO" == *" 4 "* ]]; then
echo; echo "##### 10 · MODO NUEVO, inactivo por defecto: COLOCADO_A_MANO=1 y la orden «donde»"
TOL="TOL_AX=0.10 TOL_LAT=0.05 TOL_RUM=3"
monta e10 nuevo; echo "1.9375 -3.4000 -85.0" > "$RB/pose.txt"
O=$(ENTG env $TOL bash "$KG/sesion.sh" donde 2>&1); r=$?; echo "$O" > "$S/e10/donde1.txt"
ESP=$(python3 - <<'PY'
import math
x, y, yaw, px, py, pyaw = 1.9375, -3.4, -85.0, 1.86, -3.52, -89.0
print("real d %+.3f m · l %+.3f m · θ %+.1f° | pedido d %+.3f · l %+.3f · θ %+.1f°" % (y + 4.275, x - 1.7375, yaw + 90, py + 4.275, px - 1.7375, pyaw + 90))
t = math.radians(-96.6); c, s = math.cos(t), math.sin(t)
ax = lambda a, b: (a - 1.779) * c + (b + 4.217) * s
la = lambda a, b: -(a - 1.779) * s + (b + 4.217) * c
print("faltan: %+.3f m al frente (+ = hacia la puerta) · %+.3f m al lado (+ = a la IZQUIERDA mirando a la puerta) · %+.1f°" % (ax(px, py) - ax(x, y), la(px, py) - la(x, y), pyaw - yaw))
PY
)
ok "10a · «donde» (robot a mano en 1,9375 · −3,40 · −85°): da la pose en el marco del gemelo (d = y − O_y, l = x − O_x, θ = yaw + 90°) y lo que falta, y coinciden con la cuenta hecha aparte" \
   $(echo "$O" | grep -qF "$(echo "$ESP" | sed -n 1p)" && echo "$O" | grep -qF "$(echo "$ESP" | sed -n 2p)" && echo "$O" | grep -q "marco del kit (puerta 1.779, -4.217, eje -96.6°)" && echo 1 || echo 0) "· $(echo "$ESP" | sed -n 2p | cut -c1-60)…"
echo "$O" | sed 's/^/      | /' | cut -c1-240
ok "10a · fuera de tolerancia: lo dice («colocación: FUERA») y sale con 1" $([ $r = 1 ] && echo "$O" | grep -q "colocación: FUERA de la tolerancia (±0.10 m al frente, ±0.05 m al lado, ±3°)" && echo 1 || echo 0)
ok "10a · «donde» NO mueve nada: ni objetivos ni publicaciones; sólo pide a AMCL una actualización y lee" $([ ! -s "$RB/movimientos.log" ] && [ "$(manda "$RB" | grep -v request_nomotion_update | wc -l)" = 0 ] && [ "$(manda "$RB" | grep -c request_nomotion_update)" = 1 ] && echo 1 || echo 0)
O=$(ses donde 2>&1); r=$?
ok "10a · «donde» sin tolerancias: da la lectura, dice que no hay tolerancia y sale con 2 (no inventa un valor)" $([ $r = 2 ] && echo "$O" | grep -q "SIN TOLERANCIA puesta" && echo "$O" | grep -q "faltan:" && echo 1 || echo 0)
O=$(ENTG env $TOL bash "$KG/sesion.sh" donde -1.3 0.05 0.02 2>&1)
ok "10a · «donde AXIAL LATERAL RUMBO» usa la misma conversión que «una» (punto pedido 1.978, -2.931, -95.5°) y la misma guarda de lo tecleado" $(echo "$O" | grep -q "punto pedido: (1.978, -2.931) yaw -95.5°" && [ "$(ENTG env $TOL bash "$KG/sesion.sh" donde -1.3 0.05 20 2>&1 | grep -c "fuera de lo esperado")" = 1 ] && echo 1 || echo 0)
echo "1.87 -3.50 -88.0" > "$RB/pose.txt"; O=$(ENTG env $TOL bash "$KG/sesion.sh" donde 2>&1); r=$?
ok "10a · dentro de tolerancia: «colocación: DENTRO» y sale con 0" $([ $r = 0 ] && echo "$O" | grep -q "colocación: DENTRO" && echo 1 || echo 0)
: > "$RB/ssh_llamadas.log"
O=$(echo | ENTG env COLOCADO_A_MANO=1 bash "$KG/sesion.sh" una nav2 2>&1); r=$?
O2=$(echo | ENTG env COLOCADO_A_MANO=1 TOL_AX=0.10 TOL_LAT=0.05 TOL_RUM=abc bash "$KG/sesion.sh" una nav2 2>&1); r2=$?
O3=$(echo | ENTG env COLOCADO_A_MANO=1 $TOL bash "$KG/sesion.sh" una laser 2>&1); r3=$?
ok "10b · COLOCADO_A_MANO=1 sin las tres tolerancias (o con una que no es un número, o con cruce por láser): se NIEGA (rc 2) sin conectar con el robot" $([ "$r$r2$r3" = 222 ] && echo "$O" | grep -q "sin valor por defecto" && [ ! -s "$RB/ssh_llamadas.log" ] && echo 1 || echo 0)
prepara_nav SUCCEEDED,SUCCEEDED "2.50 0.50 -89.0"
O=$(echo | ENTG env COLOCADO_A_MANO=1 $TOL bash "$KG/sesion.sh" una nav2 2>&1); r=$?; echo "$O" > "$S/e10/una_fuera.txt"
ok "10c · robot FUERA de la tolerancia al lanzar: lo dice, NO arma la sombra y NO lanza (rc 6)" $([ $r = 6 ] && echo "$O" | grep -q "no armo la sombra ni lanzo" && ! sombra_viva && [ "$(lanzadas)" = 0 ] && [ ! -s "$RB/movimientos.log" ] && echo 1 || echo 0)
prepara_nav SUCCEEDED "1.87 -3.50 -88.0"
O=$(echo | ENTG env COLOCADO_A_MANO=1 $TOL bash "$KG/sesion.sh" una nav2 2>&1); r=$?; echo "$O" > "$S/e10/una_dentro.txt"; RU=$(ls -d "$L"/robusto/robusto_* | tail -1)
ok "10d · robot DENTRO: la travesía NO navega a la parada ni alinea (ningún objetivo a vano_antes, ningún giro), hace el corte con acuse y cruza con Nav2 con UN objetivo, a B" \
   $([ "$(grep -c " OBJETIVO " "$RB/movimientos.log")" = 1 ] && grep -q " OBJETIVO 1 .*position: {x: 1.60, y: -6.20}" "$RB/movimientos.log" && [ "$(grep -c " GIRO " "$RB/movimientos.log")" = 0 ] && grep -q "1m) COLOCADO A MANO" "$RU/log.txt" && ! grep -q -e "--- 1) Nav2 hasta vano_antes" -e "--- 2) alineo" "$RU/log.txt" && grep -q "acuse en" "$RU/log.txt" && [[ "$(ficha T01 fin)" == "NAV2_BASICO · CRUZÓ · LLEGÓ"* ]] && echo 1 || echo 0) "· $(manda "$RB" | grep -c "topic pub.*angular") publicaciones de giro"
ok "10d · la ficha lo apunta (colocado_a_mano, punto pedido y lectura)" $([ "$(ficha T01 colocado_a_mano)" = True ] && [ "$(ficha T01 objetivo_de_pre_cruce_mapa.x)" = 1.86 ] && [ "$(python3 -c "import json,sys; print(len(json.load(open(sys.argv[1]))['colocacion']))" "$L/FICHA_T01.json")" = 5 ] && echo 1 || echo 0)
prepara_nav SUCCEEDED "1.87 -3.50 -88.0"; NA=$(grep -c " OBJETIVO " "$RB/movimientos.log")
( echo | ENTG env COLOCADO_A_MANO=1 $TOL bash "$KG/sesion.sh" una_llm nav2 > "$S/e10/una_llm.txt" 2>&1 ) & PU=$!
espera_fichero "$RB/ab/CORTE_ALINEADO.json.espera_decision" 240; N0=$(grep -c " OBJETIVO " "$RB/movimientos.log")
O=$(echo | ses cruza 2>&1); wait $PU
ok "10e · con decisión en la parada (una_llm) y colocado a mano: espera SIN haber mandado ningún objetivo, y tras «cruza» manda uno, a B" $([ "$N0" = "$NA" ] && [ "$(grep -c " OBJETIVO " "$RB/movimientos.log")" = $((NA + 1)) ] && [ "$(grep -c " GIRO " "$RB/movimientos.log")" = 0 ] && grep -q "2c) DECISI" "$(ls -d "$L"/robusto/robusto_* | tail -1)/log.txt" && [[ "$(ficha T02 fin)" == "NAV2_BASICO · CRUZÓ · LLEGÓ"* ]] && echo 1 || echo 0) "· objetivos antes $NA, esperando $N0"
desmonta
caso18 c_sin_tol nuevo SUCCEEDED si - 0 "pose:1.87 -3.50 -88.0" -- CRUCE_MODO=nav2 COLOCADO_A_MANO=1 FOTO_FALLO=1
ok "10f · el guion del robot, por sí solo, también se niega sin tolerancias: FIN sin mover nada (rc 4), sin foto" $([ "$RC" = 4 ] && grep -q "FIN: COLOCADO_A_MANO sin tolerancia" "$RB/salida.txt" && [ ! -s "$RB/movimientos.log" ] && [ ! -e "$RB/run/costmap_fin.json" ] && echo 1 || echo 0)
caso18 c_fuera nuevo SUCCEEDED si - 0 - -- CRUCE_MODO=nav2 COLOCADO_A_MANO=1 TOL_AX=0.10 TOL_LAT=0.05 TOL_RUM=3 FOTO_FALLO=1
ok "10f · y si al leer él mismo la pose el robot está fuera: FIN NO_COLOCADO (rc 4), nada mandado a la base salvo ceros, sin foto" $([ "$RC" = 4 ] && grep -q "FIN: NO_COLOCADO" "$RB/salida.txt" && [ ! -s "$RB/movimientos.log" ] && [ "$(manda "$RB" | grep -c "action send_goal")" = 0 ] && [ "$(manda "$RB" | grep -c "angular")" = 0 ] && [ ! -e "$RB/run/costmap_fin.json" ] && echo 1 || echo 0)
caso18 c_laser nuevo SUCCEEDED si - 0 "pose:1.87 -3.50 -88.0" -- COLOCADO_A_MANO=1 TOL_AX=0.10 TOL_LAT=0.05 TOL_RUM=3
ok "10f · con cruce por láser el guion del robot se niega (rc 4) sin mover nada" $([ "$RC" = 4 ] && grep -q "sólo vale con CRUCE_MODO=nav2" "$RB/salida.txt" && [ ! -s "$RB/movimientos.log" ] && echo 1 || echo 0)
fi

if [[ "$SOLO" == *" 5 "* ]]; then
echo; echo "##### 11 · los dos bancos del 17-dic, repetidos contra el kit nuevo"
bash "$B/banco_17dic_repetido.sh" > "$S/banco_17dic_repetido.txt" 2>&1; r=$?
ok "11 · banco del guion del robot del 17-dic (19 comprobaciones) contra el kit nuevo" $([ $r = 0 ] && echo 1 || echo 0) "· $(grep "^RESULTADO" "$S/banco_17dic_repetido.txt")"
bash "$B/ordenes_17dic_repetido.sh" > "$S/ordenes_17dic_repetido.txt" 2>&1; r=$?
ok "11 · banco de las órdenes de sesion.sh del 17-dic (10 comprobaciones) contra el kit nuevo" $([ $r = 0 ] && echo 1 || echo 0) "· $(grep "^RESULTADO" "$S/ordenes_17dic_repetido.txt")"
fi

if [[ "$SOLO" == *" 6 "* ]]; then
echo; echo "##### 12 · AÑADIDOS DEL GEMELO (inactivos por defecto): variante de llegada de B1, punto de paso y foto ampliada"
VARI=b1_llegada_010_acuse1000.yaml
params_palo() {   # params_palo CASA XY YAW FPXY TRAZA ACUSE PLUGIN → lo que contestará «ros2 param get» en ese robot de palo
  printf 'general_goal_checker.xy_goal_tolerance\tDouble value is: %s\ngeneral_goal_checker.yaw_goal_tolerance\tDouble value is: %s\nFollowPath.xy_goal_tolerance\tDouble value is: %s\nFollowPath.debug_trajectory_details\tBoolean value is: %s\ndefault_server_timeout\tInteger value is: %s\nFollowPath.plugin\tString value is: %s\ngeneral_goal_checker.stateful\tBoolean value is: True\nFollowPath.trans_stopped_velocity\tDouble value is: 0.25\n' "$2" "$3" "$4" "$5" "$6" "$7" > "$1/params.tsv"; }
plano_dif() { python3 -c "
import sys, yaml
def plano(d, p=''):
    o = {}
    for k, v in d.items():
        q = p + '.' + str(k) if p else str(k)
        o.update(plano(v, q)) if isinstance(v, dict) else o.__setitem__(q, v)
    return o
a, b = plano(yaml.safe_load(open(sys.argv[1]))), plano(yaml.safe_load(open(sys.argv[2])))
print(' '.join('%s=%s' % (k.replace('.ros__parameters', ''), b[k]) for k in sorted(a) if a[k] != b.get(k)) or 'iguales')" "$1" "$2"; }
ESPV="bt_navigator.default_server_timeout=1000 controller_server.FollowPath.xy_goal_tolerance=0.1 controller_server.general_goal_checker.xy_goal_tolerance=0.1 controller_server.general_goal_checker.yaw_goal_tolerance=0.1"
# --- 12a) parchea_b1.py, directo. El «nav.yaml del robot» de palo es el B1 con la llegada del robot (yaw 0,1) para que haya algo que cambiar
P12=$S/e12_parche; mkdir -p "$P12"
python3 -c "
import sys
L = open(sys.argv[1]).read().split('\n'); assert L[330].strip() == 'yaw_goal_tolerance: 0.25', L[330]
L[330] = L[330].replace('0.25', '0.1'); open(sys.argv[2], 'w').write('\n'.join(L))" "$NUEVO/b1_nav2_params.yaml" "$P12/nav_robot.yaml"
python3 "$VIEJO/parchea_b1.py" "$P12/nav_robot.yaml" "$NUEVO/b1_nav2_params.yaml" "$P12/ayer.yaml" > "$P12/ayer.txt" 2>&1; ra=$?
python3 "$NUEVO/parchea_b1.py" "$P12/nav_robot.yaml" "$NUEVO/b1_nav2_params.yaml" "$P12/hoy.yaml" > "$P12/hoy.txt" 2>&1; rh=$?
ok "12a · parchea_b1.py SIN variante escribe, byte a byte, el mismo nav.yaml que el del 17-dic (y dice lo mismo)" $([ "$ra$rh" = 00 ] && cmp -s "$P12/ayer.yaml" "$P12/hoy.yaml" && cmp -s "$P12/ayer.txt" "$P12/hoy.txt" && grep -q "yaw_goal_tolerance .*0.1  ->  0.25" "$P12/hoy.txt" && echo 1 || echo 0)
python3 "$NUEVO/parchea_b1.py" "$P12/nav_robot.yaml" "$NUEVO/b1_nav2_params.yaml" "$P12/var.yaml" "$NUEVO/$VARI" > "$P12/var.txt" 2>&1; rv=$?
ok "12a · con $VARI (sha 698a2def…): rc 0, la salida difiere de la del congelado SÓLO en las 3 tolerancias (0,1) y el acuse (1000), y su cabecera dice que NO es el B1 congelado" \
   $([ $rv = 0 ] && [ "$(sha256sum "$NUEVO/$VARI" | cut -c1-64)" = 698a2defd6106934f3c38a8b3e7e652fe475de8afe8f570f7ad205a5ea453495 ] && [ "$(plano_dif "$P12/hoy.yaml" "$P12/var.yaml")" = "$ESPV" ] && head -1 "$P12/var.yaml" | grep -q "NO es el B1 congelado" && grep -q "difiere del congelado en 4 claves" "$P12/var.txt" && echo 1 || echo 0) "· $(plano_dif "$P12/hoy.yaml" "$P12/var.yaml" | cut -c1-190)"
sed 's/inflation_radius: 0.15/inflation_radius: 0.3/' "$NUEVO/$VARI" > "$P12/var_mala.yaml"; cp "$NUEVO/b1_nav2_params.yaml" "$P12/var_igual.yaml"
python3 "$NUEVO/parchea_b1.py" "$P12/nav_robot.yaml" "$NUEVO/b1_nav2_params.yaml" "$P12/mala.yaml" "$P12/var_mala.yaml" > "$P12/mala.txt" 2>&1; rm_=$?
python3 "$NUEVO/parchea_b1.py" "$P12/nav_robot.yaml" "$NUEVO/b1_nav2_params.yaml" "$P12/igual.yaml" "$P12/var_igual.yaml" > "$P12/igual.txt" 2>&1; ri=$?
python3 "$NUEVO/parchea_b1.py" "$P12/nav_robot.yaml" "$NUEVO/$VARI" "$P12/como_b1.yaml" > "$P12/como_b1.txt" 2>&1; rb=$?
ok "12a · una variante que además cambia el inflado, una idéntica al congelado, y la variante dada EN EL SITIO del B1: las tres se rechazan sin escribir salida" \
   $([ $rm_ != 0 ] && [ $ri != 0 ] && [ $rb != 0 ] && ! cmp -s "$NUEVO/$VARI" "$P12/var_mala.yaml" && [ ! -e "$P12/mala.yaml" ] && [ ! -e "$P12/igual.yaml" ] && [ ! -e "$P12/como_b1.yaml" ] && grep -q "cambia claves que no son de llegada" "$P12/mala.txt" && echo 1 || echo 0)
# --- 12b/c) prueba_b1.sh aplica: por defecto el congelado; la variante sólo con la variable
monta e12 nuevo; NAVR=$RB/deploy/config/override/navigation/nav.yaml; cp "$P12/nav_robot.yaml" "$NAVR"
O=$(ENTG env ESPERA_NAV2=1 FOTO_TRAS_CARGA=0 bash "$KG/prueba_b1.sh" aplica 2>&1); r=$?; echo "$O" > "$S/e12/aplica_congelado.txt"; cp "$NAVR" "$S/e12/subido_congelado.yaml"
ok "12b · «prueba_b1.sh aplica» SIN variable: carga el B1 CONGELADO (lo dice), sube lo mismo que subía el kit del 17-dic y lo apunta (ULTIMA_VARIANTE y quinta columna de CARGAS_NAV2.tsv)" \
   $([ $r = 0 ] && echo "$O" | grep -q "se carga el B1 CONGELADO" && cmp -s "$NAVR" "$P12/ayer.yaml" && grep -q "^B1_CONGELADO 49f9eac4" "$KG/ULTIMA_VARIANTE" && [ "$(tail -1 "$KG/CARGAS_NAV2.tsv" | cut -f3)" = aplica ] && tail -1 "$KG/CARGAS_NAV2.tsv" | cut -f5 | grep -q "^B1_CONGELADO 49f9eac4" && echo 1 || echo 0)
cp "$P12/nav_robot.yaml" "$NAVR"; sleep 1
O=$(ENTG env ESPERA_NAV2=1 FOTO_TRAS_CARGA=0 B1_VARIANTE=$VARI bash "$KG/prueba_b1.sh" aplica 2>&1); r=$?; echo "$O" > "$S/e12/aplica_variante.txt"
ok "12c · con B1_VARIANTE=$VARI: avisa de que NO es el congelado, sube B1 + las 4 claves de la variante y lo apunta con su huella" \
   $([ $r = 0 ] && echo "$O" | grep -q "OJO: se carga B1 + la VARIANTE DE LLEGADA $VARI" && [ "$(plano_dif "$S/e12/subido_congelado.yaml" "$NAVR")" = "$ESPV" ] && grep -q "^$VARI 698a2defd6106934f3c38a8b3e7e652fe475de8afe8f570f7ad205a5ea453495$" "$KG/ULTIMA_VARIANTE" && tail -1 "$KG/CARGAS_NAV2.tsv" | cut -f5 | grep -q "^$VARI 698a2def" && echo 1 || echo 0)
cp "$NAVR" "$S/e12/antes.yaml"; NC=$(grep -c . "$KG/CARGAS_NAV2.tsv"); UV=$(cat "$KG/ULTIMA_VARIANTE")
O1=$(ENTG env ESPERA_NAV2=1 FOTO_TRAS_CARGA=0 B1_VARIANTE=no_existe.yaml bash "$KG/prueba_b1.sh" aplica 2>&1); r1=$?
O2=$(ENTG env ESPERA_NAV2=1 FOTO_TRAS_CARGA=0 B1_VARIANTE=../kit/$VARI bash "$KG/prueba_b1.sh" aplica 2>&1); r2=$?
cp "$P12/var_mala.yaml" "$KG/b1_llegada_mala.yaml"
O3=$(ENTG env ESPERA_NAV2=1 FOTO_TRAS_CARGA=0 B1_VARIANTE=b1_llegada_mala.yaml bash "$KG/prueba_b1.sh" aplica 2>&1); r3=$?; rm -f "$KG/b1_llegada_mala.yaml"
ok "12c · una variante que no existe, una dada con ruta y una que cambia otra clave: no se sube nada (rc 1), el nav.yaml del robot no cambia y no se apunta ninguna carga" \
   $([ "$r1$r2$r3" = 111 ] && cmp -s "$NAVR" "$S/e12/antes.yaml" && [ "$(grep -c . "$KG/CARGAS_NAV2.tsv")" = "$NC" ] && [ "$(cat "$KG/ULTIMA_VARIANTE")" = "$UV" ] && echo "$O1" | grep -q "no encuentro la variante" && echo "$O2" | grep -q "sin ruta" && echo "$O3" | grep -q "el parche falló: no subo nada" && echo 1 || echo 0) "· rc $r1 $r2 $r3"
# --- 12d) mira dice qué hay cargado, por lo que lee del robot
DWB=dwb_core::DWBLocalPlanner
params_palo "$RB" 0.1 0.1 0.1 True 1000 $DWB;   M1=$(ENTG bash "$KG/prueba_b1.sh" mira 2>&1); echo "$M1" > "$S/e12/mira_variante.txt"
params_palo "$RB" 0.25 0.25 0.25 True 20 $DWB;  M2=$(ENTG bash "$KG/prueba_b1.sh" mira 2>&1); echo "$M2" > "$S/e12/mira_congelado.txt"
params_palo "$RB" 0.05 0.05 0.05 True 1000 $DWB; M3=$(ENTG bash "$KG/prueba_b1.sh" mira 2>&1)
params_palo "$RB" 0.25 0.1 0.25 True 20 teb_local_planner::TebLocalPlannerROS; M4=$(ENTG bash "$KG/prueba_b1.sh" mira 2>&1)
ok "12d · «mira» lee las claves de llegada y el acuse y dice QUÉ está cargado: la variante, el B1 congelado, ninguno de los dos, o que no es B1 (controlador que no es DWB)" \
   $(echo "$M1" | grep -q "CARGADO AHORA.*la VARIANTE DE LLEGADA $VARI (sha 698a2defd6106934" && ! echo "$M1" | grep "CARGADO AHORA" | grep -q "B1 CONGELADO" && echo "$M2" | grep -q "CARGADO AHORA.*B1 CONGELADO b1_nav2_params.yaml (sha 49f9eac43769dde8" && ! echo "$M2" | grep "CARGADO AHORA" | grep -q VARIANTE && echo "$M3" | grep -q "CARGADO AHORA.*NINGUNO" && echo "$M4" | grep -q "CARGADO AHORA: NO es B1" && echo "$M1" | grep -q "default_server_timeout: Integer value is: 1000" && echo "$M1" | grep -q "lo último que cargó o revirtió este kit desde gpuedge: $VARI 698a2def" && echo 1 || echo 0)
echo "$M1" | grep -E "leído del robot|CARGADO AHORA|lo último" | sed 's/^/      | /' | cut -c1-230
sleep 1; O=$(ENTG env ESPERA_NAV2=1 FOTO_TRAS_CARGA=0 bash "$KG/prueba_b1.sh" revierte 2>&1)
ok "12d · tras «revierte» lo último apuntado deja de ser la variante (REVERTIDO) y el robot vuelve a tener el nav.yaml de antes de la última «aplica»" $(grep -q "^REVERTIDO" "$KG/ULTIMA_VARIANTE" && [ "$(tail -1 "$KG/CARGAS_NAV2.tsv" | cut -f3)" = revierte ] && tail -1 "$KG/CARGAS_NAV2.tsv" | cut -f5 | grep -q "^REVERTIDO" && cmp -s "$NAVR" "$P12/nav_robot.yaml" && echo 1 || echo 0)
# --- 12e) la foto de parámetros trae las claves de llegada y el acuse, y la ficha las apunta
params_palo "$RB" 0.1 0.1 0.1 True 1000 $DWB
O=$(ses foto 2>&1); FJ=$L/$(readlink "$L/PARAMS_SESION.json")
ok "12e · la foto de parámetros trae ahora controlador, tolerancias de llegada, stateful, velocidad de parada, traza y plazo de acuse (8 claves más) y conserva las 13 de ayer" \
   $(python3 -c "
import json, sys
d = json.load(open(sys.argv[1]))
n = ['controller_server FollowPath.plugin', 'controller_server general_goal_checker.xy_goal_tolerance', 'controller_server general_goal_checker.yaw_goal_tolerance', 'controller_server general_goal_checker.stateful', 'controller_server FollowPath.xy_goal_tolerance', 'controller_server FollowPath.trans_stopped_velocity', 'controller_server FollowPath.debug_trajectory_details', 'bt_navigator default_server_timeout']
v = ['global_costmap/global_costmap plugins', 'global_costmap/global_costmap footprint', 'global_costmap/global_costmap footprint_padding', 'global_costmap/global_costmap inflation_layer.inflation_radius', 'global_costmap/global_costmap inflation_layer.cost_scaling_factor', 'local_costmap/local_costmap plugins', 'local_costmap/local_costmap footprint_padding', 'behavior_server simulate_ahead_time', 'map_server yaml_filename', 'map_server_nav yaml_filename', 'amcl laser_sigma_hit', 'amcl z_rand', 'amcl max_beams']
sys.exit(0 if all(k in d for k in n + v) and d[n[1]] == '0.1' and d[n[7]] == '1000' and 'dwb' in d[n[0]].lower() and 'leido' in d and 'carga' in d and len(d) == 23 else 1)" "$FJ" && echo 1 || echo 0)
prepara_nav SUCCEEDED,SUCCEEDED; O=$(echo | ses una nav2 2>&1); echo "$O" > "$S/e12/una_foto.txt"
ok "12e · la ficha de la travesía apunta con qué llegada y qué acuse corrió (parametros_de_llegada)" $([ "$(ficha T01 parametros_de_llegada.comprobador_xy_m)" = 0.1 ] && [ "$(ficha T01 parametros_de_llegada.comprobador_yaw_rad)" = 0.1 ] && [ "$(ficha T01 parametros_de_llegada.followpath_xy_m)" = 0.1 ] && [ "$(ficha T01 parametros_de_llegada.acuse_default_server_timeout_ms)" = 1000.0 ] && [ "$(ficha T01 punto_de_paso)" = None ] && echo 1 || echo 0) "· xy $(ficha T01 parametros_de_llegada.comprobador_xy_m) · acuse $(ficha T01 parametros_de_llegada.acuse_default_server_timeout_ms)"
python3 -c "
import json, sys
d = json.load(open(sys.argv[1])); d = {k: v for k, v in d.items() if not k.startswith('controller_server') and not k.startswith('bt_navigator')}
json.dump(d, open(sys.argv[1], 'w'), ensure_ascii=False, indent=1)" "$FJ"
O=$(ses recoge T01 2>&1)
ok "12e · con una foto del formato de ayer (sin esas claves) la ficha sigue saliendo, con parametros_de_llegada vacío" $([ "$(ficha T01 parametros_de_llegada)" = None ] && [ "$(ficha T01 parametros.inflation_radius_m)" = 0.1 ] && [[ "$(ficha T01 fin)" == "NAV2_BASICO · CRUZÓ"* ]] && echo 1 || echo 0)
desmonta
# --- 12f) punto de paso (PASO_X, PASO_Y): inactivo sin las variables (lo cubren los pares de la sección 1)
objetivos() { grep " OBJETIVO " "$1/movimientos.log" | sed -E 's/^[0-9.]+ OBJETIVO [0-9]+ //'; }
monta e12p nuevo; prepara_nav SUCCEEDED,SUCCEEDED
O=$(echo | ses una nav2 2>&1); objetivos "$RB" > "$S/e12p/sin_paso.txt"; : > "$RB/movimientos.log"
prepara_nav SUCCEEDED,SUCCEEDED,SUCCEEDED
O=$(echo | ENTG env PASO_X=1.65 PASO_Y=-1.80 bash "$KG/sesion.sh" una nav2 2>&1); r=$?; echo "$O" > "$S/e12p/una_paso.txt"; objetivos "$RB" > "$S/e12p/con_paso.txt"; RU=$(ls -d "$L"/robusto/robusto_* | tail -1)
RUMBO=$(python3 -c "import math; print('%.1f' % math.degrees(math.atan2(-3.52 - (-1.80), 1.86 - 1.65)))")
ok "12f · PASO_X=1.65 PASO_Y=-1.80: UN objetivo más, el primero, a (1.65, -1.80) con rumbo hacia la parada ($RUMBO°); los dos siguientes son EXACTAMENTE los de una travesía sin paso; llega y cruza" \
   $([ $r = 0 ] && [ "$(wc -l < "$S/e12p/con_paso.txt")" = 3 ] && [ "$(wc -l < "$S/e12p/sin_paso.txt")" = 2 ] && sed -n 1p "$S/e12p/con_paso.txt" | grep -q "position: {x: 1.65, y: -1.80}" && cmp -s <(sed -n '2,3p' "$S/e12p/con_paso.txt") "$S/e12p/sin_paso.txt" && grep -q -- "--- 1p) Nav2 hasta el punto de paso (1.65, -1.80, ${RUMBO}°) · intento 1" "$RU/log.txt" && echo "$O" | grep -q "PUNTO DE PASO (1.65, -1.80)" && [[ "$(ficha T02 fin)" == "NAV2_BASICO · CRUZÓ · LLEGÓ"* ]] && echo 1 || echo 0)
sed -n 1p "$S/e12p/con_paso.txt" | sed 's/^/      | /' | cut -c1-200
ok "12f · la ficha apunta el punto de paso y cómo llegó a él" $([ "$(ficha T02 punto_de_paso.x)" = 1.65 ] && [ "$(ficha T02 punto_de_paso.y)" = -1.8 ] && [ "$(ficha T02 punto_de_paso.llegada.estado_nav2)" = SUCCEEDED ] && echo 1 || echo 0)
: > "$RB/movimientos.log"; prepara_nav ABORTED,SUCCEEDED,SUCCEEDED,SUCCEEDED
O=$(echo | ENTG env PASO_X=1.65 PASO_Y=-1.80 bash "$KG/sesion.sh" una nav2 2>&1); objetivos "$RB" > "$S/e12p/paso_falla1.txt"
ok "12f · si el objetivo del paso falla una vez: limpia costmaps y lo repite (gasta uno de los 2 intentos), luego parada y B: 4 objetivos, los 2 primeros al paso" \
   $([ "$(wc -l < "$S/e12p/paso_falla1.txt")" = 4 ] && [ "$(grep -c "position: {x: 1.65, y: -1.80}" "$S/e12p/paso_falla1.txt")" = 2 ] && [ "$(sed -n '1,2p' "$S/e12p/paso_falla1.txt" | grep -c "x: 1.65, y: -1.80")" = 2 ] && [[ "$(ficha T03 fin)" == "NAV2_BASICO · CRUZÓ · LLEGÓ"* ]] && echo 1 || echo 0)
: > "$RB/movimientos.log"; prepara_nav ABORTED,ABORTED
O=$(echo | ENTG env PASO_X=1.65 PASO_Y=-1.80 FOTO_FALLO=0 bash "$KG/sesion.sh" una nav2 2>&1); objetivos "$RB" > "$S/e12p/paso_falla2.txt"
ok "12f · si falla las dos veces: FIN NO_LLEGA_A_LA_PUERTA sin haber mandado nada a la parada ni a B" $([ "$(wc -l < "$S/e12p/paso_falla2.txt")" = 2 ] && [ "$(grep -c "x: 1.65, y: -1.80" "$S/e12p/paso_falla2.txt")" = 2 ] && [[ "$(ficha T04 fin)" == "NO_LLEGA_A_LA_PUERTA (2 intentos de Nav2)"* ]] && echo 1 || echo 0)
: > "$RB/movimientos.log"; prepara_nav SUCCEEDED,SUCCEEDED "1.80 -3.20 -89.0"
O=$(echo | ENTG env PASO_X=1.65 PASO_Y=-1.80 bash "$KG/sesion.sh" una nav2 2>&1); objetivos "$RB" > "$S/e12p/paso_cerca.txt"; RU=$(ls -d "$L"/robusto/robusto_* | tail -1)
ok "12f · con el robot ya más cerca de la parada que el punto de paso: no se manda (lo dice) y la travesía es la de siempre (2 objetivos)" $(cmp -s "$S/e12p/paso_cerca.txt" "$S/e12p/sin_paso.txt" && grep -q "punto de paso (1.65, -1.80): no se usa" "$RU/log.txt" && echo 1 || echo 0)
: > "$RB/ssh_llamadas.log"
O1=$(echo | ENTG env PASO_X=1.65 bash "$KG/sesion.sh" una nav2 2>&1); r1=$?
O2=$(echo | ENTG env PASO_X=1.65 PASO_Y='-1.80;date' bash "$KG/sesion.sh" una nav2 2>&1); r2=$?
O3=$(echo | ENTG env PASO_X=1.65 PASO_Y=-1.80 COLOCADO_A_MANO=1 TOL_AX=0.10 TOL_LAT=0.05 TOL_RUM=3 bash "$KG/sesion.sh" una nav2 2>&1); r3=$?
ok "12f · sólo una de las dos coordenadas, una que no es un número, o junto con COLOCADO_A_MANO: sesion.sh se NIEGA (rc 2) sin conectar con el robot" $([ "$r1$r2$r3" = 222 ] && [ ! -s "$RB/ssh_llamadas.log" ] && echo "$O1" | grep -q "PUNTO DE PASO mal dado" && echo "$O3" | grep -q "no valen con COLOCADO_A_MANO" && echo 1 || echo 0) "· rc $r1 $r2 $r3"
desmonta
caso18 p_solo_x nuevo SUCCEEDED,SUCCEEDED si - 0 - -- CRUCE_MODO=nav2 PASO_X=1.65 FOTO_FALLO=1
ok "12f · el guion del robot, por sí solo, con el paso mal dado: FIN PASO_MAL_DADO (rc 4) sin mover nada y sin foto" $([ "$RC" = 4 ] && grep -q "FIN: PASO_MAL_DADO" "$RB/salida.txt" && [ ! -s "$RB/movimientos.log" ] && [ "$(manda "$RB" | grep -c "action send_goal")" = 0 ] && [ ! -e "$RB/run/costmap_fin.json" ] && echo 1 || echo 0)
caso18 p_ir_lento nuevo SUCCEEDED,SUCCEEDED,SUCCEEDED si - 0 - -- CRUCE_MODO=nav2 PASO_X=1.65 PASO_Y=-1.80 IR_RAPIDO=0
ok "12f · con IR_RAPIDO=0 el objetivo del paso va por summit_ab.sh ir y es el mismo (3 objetivos, el primero al paso)" $([ "$RC" = 0 ] && [ "$(objetivos "$RB" | wc -l)" = 3 ] && objetivos "$RB" | sed -n 1p | grep -q "position: {x: 1.65, y: -1.80}" && echo 1 || echo 0)
fi

if [[ "$SOLO" == *" 7 "* ]]; then
echo; echo "##### 7 · (23-dic) A cuánto se da por llegado cuando Nav2 aborta: paso 0,30 m y parada 0,20 m con cruce por Nav2; 0,12 m con láser"
nobj() { grep -c " OBJETIVO [0-9]" "$1/movimientos.log"; }
alpaso() { grep " OBJETIVO [0-9]" "$1/movimientos.log" | grep -c "position: {x: 1.65, y: -1.80}"; }
dados() { grep -c "lo doy por llegado" "$1/salida.txt"; }
caso18 t_paso15 nuevo ABORTED_A15,SUCCEEDED,SUCCEEDED si - 0 - -- CRUCE_MODO=nav2 PASO_X=1.65 PASO_Y=-1.80
ok "7a · el paso aborta a 0,15 m: se da por llegado, sin reintento (3 objetivos, 1 al paso) y la travesía sigue hasta B" $([ "$RC" = 0 ] && [ "$(nobj "$RB")" = 3 ] && [ "$(alpaso "$RB")" = 1 ] && grep -q "paso: ABORTED" "$RB/salida.txt" && grep -q "está a 0.15 m: lo doy por llegado" "$RB/salida.txt" && echo 1 || echo 0) "· $(finl "$RB/salida.txt" | cut -c1-80)"
caso18 t_paso25 nuevo ABORTED_A25,SUCCEEDED,SUCCEEDED si - 0 - -- CRUCE_MODO=nav2 PASO_X=1.65 PASO_Y=-1.80
ok "7b · el paso aborta a 0,25 m: se da por llegado (3 objetivos, 1 al paso)" $([ "$RC" = 0 ] && [ "$(nobj "$RB")" = 3 ] && [ "$(alpaso "$RB")" = 1 ] && grep -q "está a 0.25 m: lo doy por llegado" "$RB/salida.txt" && echo 1 || echo 0)
caso18 t_paso35 nuevo ABORTED_A35,SUCCEEDED,SUCCEEDED,SUCCEEDED si - 0 - -- CRUCE_MODO=nav2 PASO_X=1.65 PASO_Y=-1.80
ok "7c · el paso aborta a 0,35 m: NO se da por llegado; limpia y reintenta (4 objetivos, 2 al paso)" $([ "$RC" = 0 ] && [ "$(nobj "$RB")" = 4 ] && [ "$(alpaso "$RB")" = 2 ] && [ "$(dados "$RB")" = 0 ] && grep -q "limpio costmaps y reintento" "$RB/salida.txt" && echo 1 || echo 0)
caso18 t_vano15 nuevo SUCCEEDED,ABORTED_A15,SUCCEEDED si - 0 - -- CRUCE_MODO=nav2 PASO_X=1.65 PASO_Y=-1.80
ok "7d · la parada aborta a 0,15 m: se da por llegada (3 objetivos) y sigue: alinea, corte y cruce" $([ "$RC" = 0 ] && [ "$(nobj "$RB")" = 3 ] && grep -q "vano_antes: ABORTED" "$RB/salida.txt" && grep -q "está a 0.15 m: lo doy por llegado" "$RB/salida.txt" && grep -q -- "--- 2b)" "$RB/salida.txt" && echo 1 || echo 0) "· $(finl "$RB/salida.txt" | cut -c1-80)"
caso18 t_vano25 nuevo SUCCEEDED,ABORTED_A25,SUCCEEDED,SUCCEEDED si - 0 - -- CRUCE_MODO=nav2 PASO_X=1.65 PASO_Y=-1.80
ok "7e · la parada aborta a 0,25 m: NO se da por llegada; reintenta la parada sin volver al paso (4 objetivos, 1 al paso)" $([ "$RC" = 0 ] && [ "$(nobj "$RB")" = 4 ] && [ "$(alpaso "$RB")" = 1 ] && [ "$(dados "$RB")" = 0 ] && echo 1 || echo 0)
caso18 t_vano25x2 nuevo SUCCEEDED,ABORTED_A25,ABORTED_A25 si - 0 - -- CRUCE_MODO=nav2 PASO_X=1.65 PASO_Y=-1.80 FOTO_FALLO=0
ok "7f · la parada aborta dos veces a 0,25 m: FIN NO_LLEGA_A_LA_PUERTA, sin corte ni cruce (3 objetivos)" $([ "$(nobj "$RB")" = 3 ] && grep -q "FIN: NO_LLEGA_A_LA_PUERTA" "$RB/salida.txt" && ! grep -q -- "--- 2b)" "$RB/salida.txt" && echo 1 || echo 0)
caso18 t_laser15 nuevo ABORTED_A15,SUCCEEDED si - 0 - --
ok "7g · con cruce por láser sigue 0,12 m: la parada a 0,15 m NO se da por llegada y se reintenta (2 objetivos a la parada y 1 a B)" $([ "$(nobj "$RB")" = 3 ] && [ "$(dados "$RB")" = 0 ] && grep -q "limpio costmaps y reintento" "$RB/salida.txt" && echo 1 || echo 0) "· $(finl "$RB/salida.txt" | cut -c1-80)"
caso18 t_laser10 nuevo ABORTED_A10,SUCCEEDED si - 0 - --
ok "7h · con cruce por láser, la parada a 0,10 m sí se da por llegada, como antes" $([ "$(dados "$RB")" = 1 ] && grep -q "está a 0.10 m: lo doy por llegado" "$RB/salida.txt" && echo 1 || echo 0)
fi

if [[ "$SOLO" == *" 8 "* ]]; then
echo; echo "##### 8 · (23-dic) CANDIDATO B: con cruce por Nav2 y el error de rumbo por encima de 5,7°, el pulso de alinear() va a 0,20 rad/s"
# «viejo» pasa a ser aquí el guion APROBADO (ba22d894…): se compara el candidato B contra él, no contra el kit del 17-dic.
VIEJO_17=$VIEJO; VIEJO=$K/kit_aprobado
giros() { grep " GIRO " "$1/movimientos.log" | awk '{print $3}' | tr '\n' ' '; }
ngiro() { grep " GIRO " "$1/movimientos.log" | awk -v w="$2" '$3 == w' | wc -l; }
objs() { grep " OBJETIVO [0-9]" "$1/movimientos.log" | cut -d' ' -f2-; }
maxabs() { grep " GIRO " "$1/movimientos.log" | awk '{v = $3 < 0 ? -$3 : $3; if (v > m) m = v} END {printf "%.3f", m}'; }
dif=$(diff "$VIEJO/summit_ab_robusto.sh" "$NUEVO/summit_ab_robusto.sh")
ok "8a · el candidato B sólo cambia UNA línea de código del guion aprobado (más 2 de comentario), la del pulso de alinear(), y pasa bash -n" \
   $([ "$(echo "$dif" | grep -c '^<')" = 1 ] && [ "$(echo "$dif" | grep -c '^>')" = 3 ] && [ "$(echo "$dif" | grep '^>' | grep -vc '^> *#')" = 1 ] && echo "$dif" | grep '^<' | grep -q 'W=\$(python3 -c' && echo "$dif" | grep '^>' | grep -v '^> *#' | grep -q 'W=\$(python3 -c' && bash -n "$NUEVO/summit_ab_robusto.sh" && echo 1 || echo 0) \
   "· aprobado $(sha256sum "$VIEJO/summit_ab_robusto.sh" | cut -c1-16) · B $(sha256sum "$NUEVO/summit_ab_robusto.sh" | cut -c1-16)"
caso18 a_t8 viejo SUCCEEDED,SUCCEEDED si - 0 - -- CRUCE_MODO=nav2 PALO_YAW_ERR=8; RA=$RC; DA=$RB
caso18 b_t8 nuevo SUCCEEDED,SUCCEEDED si - 0 - -- CRUCE_MODO=nav2 PALO_YAW_ERR=8; RN=$RC; DN=$RB
echo "      aprobado: $(giros "$DA")"; echo "      B:        $(giros "$DN")"
ok "8b · llega 8° torcido, cruce por Nav2: el aprobado empieza con -0.168 y B con -0.200; B manda UN solo pulso a 0,200 (queda en 4,6°) y luego proporcionales; mismos objetivos, mismo FIN y código" \
   $([ "$(giros "$DA" | cut -d' ' -f1)" = -0.168 ] && [ "$(giros "$DN" | cut -d' ' -f1)" = -0.200 ] && [ "$(ngiro "$DN" -0.200)" = 1 ] && [ "$(ngiro "$DA" -0.200)" = 0 ] && [ "$RA" = "$RN" ] && [ "$RN" = 0 ] && [ "$(objs "$DA")" = "$(objs "$DN")" ] && [ "$(finl "$DA/salida.txt")" = "$(finl "$DN/salida.txt")" ] && echo 1 || echo 0) "· código $RA/$RN"
caso18 b_tm8 nuevo SUCCEEDED,SUCCEEDED si - 0 - -- CRUCE_MODO=nav2 PALO_YAW_ERR=-8
echo "      B:        $(giros "$RB")"
ok "8c · torcido al otro lado (-8°): el pulso de B es +0.200 (el signo sigue al error) y sólo uno" $([ "$(giros "$RB" | cut -d' ' -f1)" = 0.200 ] && [ "$(ngiro "$RB" 0.200)" = 1 ] && [ "$(grep " GIRO " "$RB/movimientos.log" | awk '$3 < 0' | wc -l)" = 0 ] && [ "$RC" = 0 ] && echo 1 || echo 0)
caso18 b_t6 nuevo SUCCEEDED,SUCCEEDED si - 0 - -- CRUCE_MODO=nav2 PALO_YAW_ERR=6
echo "      B:        $(giros "$RB")"
ok "8d · justo por encima del límite (6°), con un robot que gira TODO lo mandado: un pulso a -0.200 lo deja en 2,6° sin pasarse (ningún giro de signo contrario) y acaba alineado" \
   $([ "$(giros "$RB" | cut -d' ' -f1)" = -0.200 ] && [ "$(ngiro "$RB" -0.200)" = 1 ] && [ "$(grep " GIRO " "$RB/movimientos.log" | awk '$3 > 0' | wc -l)" = 0 ] && grep -q "alineado en" "$RB/salida.txt" && [ "$RC" = 0 ] && echo 1 || echo 0)
caso18 a_t5 viejo SUCCEEDED,SUCCEEDED si - 0 - -- CRUCE_MODO=nav2 PALO_YAW_ERR=5; RA=$RC; DA=$RB
caso18 b_t5 nuevo SUCCEEDED,SUCCEEDED si - 0 - -- CRUCE_MODO=nav2 PALO_YAW_ERR=5; RN=$RC; DN=$RB
ok "8e · por debajo del límite (5°): B manda EXACTAMENTE lo mismo que el aprobado (órdenes, lo que recibe el robot de palo, FIN y código) y ningún pulso a 0,200" \
   $([ "$(si diff <(manda "$DA") <(manda "$DN"))" = 1 ] && [ "$(si diff <(mueve "$DA") <(mueve "$DN"))" = 1 ] && [ "$(finl "$DA/salida.txt")" = "$(finl "$DN/salida.txt")" ] && [ "$RA" = "$RN" ] && [ "$(ngiro "$DN" -0.200)" = 0 ] && [ "$(grep -c " GIRO " "$DN/movimientos.log")" -ge 1 ] && echo 1 || echo 0) "· giros $(giros "$DN")"
caso18 a_l8 viejo SUCCEEDED,SUCCEEDED si - 0 - -- PALO_YAW_ERR=8; RA=$RC; DA=$RB
caso18 b_l8 nuevo SUCCEEDED,SUCCEEDED si - 0 - -- PALO_YAW_ERR=8; RN=$RC; DN=$RB
ok "8f · con cruce por LÁSER y 8° torcido B no cambia nada: mismas órdenes que el aprobado, primer pulso -0.168, ninguno a 0,200" \
   $([ "$(si diff <(manda "$DA") <(manda "$DN"))" = 1 ] && [ "$(si diff <(mueve "$DA") <(mueve "$DN"))" = 1 ] && [ "$RA" = "$RN" ] && [ "$(giros "$DN" | cut -d' ' -f1)" = -0.168 ] && [ "$(ngiro "$DN" -0.200)" = 0 ] && echo 1 || echo 0) "· giros $(giros "$DN")"
caso18 a_t20 viejo SUCCEEDED,SUCCEEDED si - 0 - -- CRUCE_MODO=nav2 PALO_YAW_ERR=20; DA=$RB
caso18 b_t20 nuevo SUCCEEDED,SUCCEEDED si - 0 - -- CRUCE_MODO=nav2 PALO_YAW_ERR=20; DN=$RB
echo "      aprobado: $(giros "$DA")"; echo "      B:        $(giros "$DN")"
ok "8g · muy torcido (20°): ningún pulso pasa de 0,200 rad/s ni con el aprobado ni con B; los primeros pulsos son iguales (-0.200) y B nunca manda menos que el aprobado en el mismo paso mientras el error pasa de 5,7°" \
   $([ "$(maxabs "$DA")" = 0.200 ] && [ "$(maxabs "$DN")" = 0.200 ] && [ "$(giros "$DA" | cut -d' ' -f1-4)" = "-0.200 -0.200 -0.200 -0.200" ] && [ "$(giros "$DN" | cut -d' ' -f1-4)" = "-0.200 -0.200 -0.200 -0.200" ] && [ "$(ngiro "$DN" -0.200)" -ge "$(ngiro "$DA" -0.200)" ] && echo 1 || echo 0) "· a 0,200: aprobado $(ngiro "$DA" -0.200), B $(ngiro "$DN" -0.200)"
VIEJO=$VIEJO_17
fi

echo; echo "procesos del banco que quedan vivos: $(pgrep -fc "[s]ummit_ab_robusto.sh corre|[s]can_latido.py|[c]orre_sombra_robot.py|[a]yudante_ros.py")"
echo "RESULTADO: $PASA pasan, $FALLA fallan · $(date '+%F %T %Z') · carga $(cut -d' ' -f1-3 /proc/loadavg)"
[ "$FALLA" = 0 ]
