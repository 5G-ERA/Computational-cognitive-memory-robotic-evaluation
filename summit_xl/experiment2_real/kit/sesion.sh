#!/bin/bash
# Sesión del Summit XL físico, Experimento 2 · 24-nov-2026. Un solo punto de entrada; se lanza desde el Mac:
#   ssh -t gpuedge 'bash ~/summit_sesiones/20261218/sesion.sh ORDEN ...'
#
#   prepara                    trae lo de ayer del robot (registros de Nav2 y carpetas ~/ab), sube el guion del robot,
#                              comprueba sin mover y guarda UNA foto de los parámetros de Nav2
#   una laser                  una travesía: punto de pre-cruce del guion + cruce guiado por láser
#   una nav2                   una travesía: punto de pre-cruce del guion + cruce con Nav2 básico
#   una laser|nav2 AXIAL LATERAL RUMBO_RAD   lo mismo con la posición de pre-cruce puesta (respecto al eje del vano del registro)
#   una_llm laser|nav2 [AXIAL LATERAL RUMBO_RAD]   (17-dic) como `una`, pero el robot DECIDE EN LA PARADA: tras el acuse
#                              espera, parado, hasta DECISION_ESPERA s (180 si no se dice) a que una PERSONA escriba la
#                              decisión con `cruza` o `no_cruza` desde otra terminal. Sin decisión NO cruza y acaba parado.
#   registro                   (17-dic) con el robot esperando: trae el registro de la sombra de esa parada (sólo copia)
#   cruza | no_cruza           (17-dic) escribe la decisión de la travesía que está esperando (cruza pide un ENTER)
#   recoge [Tnn]               (18-dic) repite la recogida de una travesía ya lanzada (por defecto, la última lanzada):
#                              la liga por su id y su hora de lanzamiento, no por «la última carpeta». Sólo copia y lee
#   donde [AXIAL LATERAL RUMBO_RAD]   (18-dic) SIN MOVER: dónde está el robot respecto al punto de pre-cruce, en el marco
#                              del kit y en el del gemelo, y cuánto falta. Con TOL_AX TOL_LAT (m) TOL_RUM (GRADOS) delante
#                              dice además si está DENTRO o FUERA. Para colocarlo a mano con el mando; se repite a voluntad
#   estado                     la tabla de lo grabado hoy
#   foto                       vuelve a guardar la foto de parámetros (sólo con el robot parado)
#   inflacion RADIO            ÚNICA orden que cambia un parámetro de Nav2 (radio de inflación del costmap global, en
#                              caliente). No forma parte de la sesión: sólo si Adrián lo decide; queda apuntado y con foto
#
# Lo que arregla respecto al 23-nov: el número de travesía se elige solo (no se gastan números); no se lanza con una
# travesía en marcha, ni sin sombra armada, ni sin ENTER; SIN ACUSE DEL CORTE NO SE CRUZA (SIN_ACUSE_PARA=1); los
# parámetros se leen UNA vez y con el robot parado (leerlos durante la sesión dejó mudo el láser en T18); tras cada
# travesía se guardan el registro de Nav2 del robot, una ficha FICHA_<ID>.json y una línea en RESUMEN_SESION.tsv.
# FOTO_COSTMAP=1 delante de `prepara` prueba la foto de costmaps sin mover; delante de `una`, la hace en la travesía.
# Con SECO=1 dice lo que haría y NO se conecta al robot.
# No llama a ningún modelo y no cambia nada de cómo cruza Nav2. El ENTER que mueve el robot lo da Adrián, con Natan junto a la seta.
#
# 18-dic-2026 (nada de esto ha corrido en el robot; sólo en el banco de palo):
#  · la grabadora (sombra) se PARA si se cancela el ENTER y si la travesía acaba sin corte, en vez de vivir 300 s;
#  · desde el ENTER, Ctrl-C NO mata la recogida; si se cierra la terminal, la recogida sigue sola (logs/recogida_Tnn.log);
#  · cada lanzamiento queda apuntado en logs/lanzamiento_Tnn.json (id, hora del robot, carga, arranque de Nav2);
#  · FOTO_FALLO (1 si no se dice): foto de costmaps cuando la travesía acaba sin llegar. FOTO_FALLO=0 la quita;
#  · AYUDANTE=0 o IR_RAPIDO=0 delante de `una` apagan el ayudante de lectura o el objetivo rápido (queda como el 17-dic);
#    NAV2_GUARDA=0 delante de `una`: el guion del robot no guarda el registro de Nav2 al acabar (lo pide la recogida);
#  · PASO_X=… PASO_Y=… [PASO_YAW=…] delante de `una`: PUNTO DE PASO, un objetivo de Nav2 más antes del de la parada.
#    Inactivo sin las variables y SIN valor por defecto (propuesto en b1_llegada_20261218: 1.65 · -1.80). No con COLOCADO_A_MANO.
#  · COLOCADO_A_MANO=1 TOL_AX=… TOL_LAT=… TOL_RUM=… delante de `una nav2` o `una_llm nav2`: el robot NO navega de A a la
#    parada ni se alinea; lo lleva una persona con el mando (orden `donde` para verlo) y el guion sólo comprueba que
#    está dentro de la tolerancia. Las tres tolerancias son obligatorias y NO tienen valor por defecto.
set -u
AQUI=$(dirname "$(readlink -f "$0")"); H=${SUMMIT_HOST:-summit-wifi}
DIA=${DIA:-$(date +%Y%m%d)}; LOTE=sombra_$DIA
RAIZ=${SESION_RAIZ:-/home/ros/summit_sesiones/sombra}; S=$RAIZ/$LOTE
AYER=${AYER:-20261124}; LOGS_DESDE=${LOGS_DESDE:-}
SOMBRA_SH=${SOMBRA_SH:-/home/ros/summit_sim2d_v2/R/F34_summit_real_C3/sombra_robot.sh}
SECO=${SECO:-0}; CARGA_MAX=${CARGA_MAX:-9.0}
export SUMMIT_HOST=$H DIA SESION_RAIZ=$RAIZ SOMBRA_SH        # los leen tras_travesia.sh y despliega.sh
# UNA sola cadena: la interpreta la shell del robot (con varios argumentos ssh los junta y se pierden las comillas)
R() { ssh -n -o BatchMode=yes -o ConnectTimeout=8 "$H" "$1"; }

vivo() { R true 2>/dev/null || { echo ">>> el robot no responde por SSH (enciéndelo; la WiFi tarda)"; exit 1; }; }
quieto() {   # 0 si en el robot no corre ninguna travesía; si no (o si no puede preguntarlo), lo dice y devuelve 1
  local n
  n=$(R 'pgrep -f "[s]ummit_ab_robusto.sh corre" | wc -l' 2>/dev/null) || { echo ">>> no pude preguntar al robot si hay una travesía en marcha (SSH)"; return 1; }
  [ "$n" = 0 ] || { echo ">>> hay una travesía en marcha en el robot: espera a que acabe (o páralo: ssh $H 'bash ~/summit_ab_robusto.sh para')"; return 1; }
}
carga() { R "cut -d' ' -f1 /proc/loadavg" 2>/dev/null; }
reloj() {    # el reloj del robot contra el de gpuedge: con otra fecha no se encuentra la travesía nueva al recogerla
  local r g d; r=$(R 'date +%s' 2>/dev/null) || r=""; g=$(date +%s)
  case "$r" in ''|*[!0-9]*) echo ">>> no pude leer el reloj del robot"; return 1;; esac
  d=$(( r > g ? r - g : g - r ))
  if [ "$d" -gt 3600 ] && [ "${FUERZA_RELOJ:-0}" != 1 ]; then
    echo ">>> el reloj del robot ($(R "date '+%F %T'")) y el de gpuedge ($(date '+%F %T')) difieren $d s: ponlo en hora antes (o FUERZA_RELOJ=1 delante)"; return 1
  fi
  [ "$d" -gt 120 ] && echo ">>> AVISO: el reloj del robot va $d s distinto del de gpuedge (no para; se apunta)"
  return 0
}
# (18-dic) para la sombra DEL ROBOT (SIGINT a su orquestador) y espera a que se vaya. No toca el túnel de gpuedge
# (sombra_robot.sh para también lo cierra). Si no había sombra, no pasa nada.
para_sombra() {
  local i n
  R "${SOMBRA_PARA_REMOTO:-bash ~/exp2_sombra/R/F34_summit_real_C3/sombra_en_robot.sh para}" 2>&1 | tail -1
  for i in 1 2 3 4 5 6 7 8 9 10; do
    n=$(R 'pgrep -f "[c]orre_sombra_robot.py" | wc -l' 2>/dev/null) || n=""
    [ "$n" = 0 ] && { echo ">>> sombra parada: el siguiente lanzamiento no se la encuentra viva"; return 0; }
    sleep 2
  done
  echo ">>> AVISO: la sombra sigue viva tras 20 s (o no pude preguntarlo): bash $SOMBRA_SH para"; return 1
}
# (18-dic) lo que se sabe de un lanzamiento, en un fichero por travesía: la recogida (también la repetida) sale de aquí
apunta_lanzamiento() {   # apunta_lanzamiento LANZADA(0|1) T0
  LZ_F="$S/logs/lanzamiento_$ID.json" LZ_ID="$ID" LZ_NN="$NN" LZ_MODO="$MODO" LZ_PEDIDA="$PEDIDA" LZ_POSE="$POSE" LZ_ANTES="$ANTES" LZ_ORDEN="$ORDEN" \
  LZ_LANZADA="$1" LZ_T0="$2" LZ_CARGA="${CARGA3:-}" LZ_NAV2="${NAV2_INI:-}" LZ_ENVR="$ENVR" LZ_KIT="$AQUI" python3 -c '
import json, os, time, datetime
e = os.environ; f = e["LZ_F"]
d = {"id": e["LZ_ID"], "n_de_hoy": e["LZ_NN"], "modo": e["LZ_MODO"], "pedida": e["LZ_PEDIDA"], "pose": e["LZ_POSE"], "antes": e["LZ_ANTES"],
     "orden": e["LZ_ORDEN"], "lanzada": e["LZ_LANZADA"] == "1", "t0_robot_s": e["LZ_T0"], "carga_del_robot_al_lanzar": e["LZ_CARGA"],
     "nav2_arrancado": e["LZ_NAV2"], "entorno_del_guion": e["LZ_ENVR"], "kit": e["LZ_KIT"],
     "hora_gpuedge": datetime.datetime.now().astimezone().isoformat(timespec="seconds"), "hora_gpuedge_s": int(time.time())}
open(f + ".tmp", "w").write(json.dumps(d, ensure_ascii=False, indent=1)); os.replace(f + ".tmp", f)'
}
mayor_t() { sed -n -E 's#^.*/T0*([0-9]+)$#\1#p' | sort -n | tail -1; }   # de una lista de carpetas …/Tnn, el nn mayor

siguiente_id() {   # el mayor Tnn visto en gpuedge (todos los lotes) y en el robot (todos los lotes), más uno
  local a b l
  a=$(ls -d "$RAIZ"/sombra_2026*/T[0-9]* 2>/dev/null | mayor_t)
  if [ "$SECO" = 1 ]; then b=""; else   # sin la lista del robot NO se da número: repetir uno ligaría la travesía a otra sombra
    l=$(R 'ls -d ~/exp2_sombra/R/F5b_exploracion/corridas/sombra/sombra_2026*/T[0-9]* 2>/dev/null; echo FIN_DE_LISTA') || return 1
    case "$l" in *FIN_DE_LISTA) ;; *) return 1;; esac
    b=$(printf '%s\n' "$l" | mayor_t)
  fi
  a=${a:-0}; b=${b:-0}; printf 'T%02d\n' $(( (a > b ? a : b) + 1 ))
}

foto() {   # UNA lectura de parámetros, con el robot parado (foto_params.sh lo sube despliega.sh)
  quieto || return 1
  mkdir -p "$S"
  local f; f=$S/PARAMS_SESION_$(date +%H%M%S).json
  R 'bash ~/foto_params.sh' > "$f" 2>/dev/null
  python3 - "$f" <<'PY' || { echo ">>> la foto de parámetros no vale (queda en $f): NO pasa a ser la vigente"; return 1; }
import json, sys
d = json.load(open(sys.argv[1]))
for k, v in d.items():
    print('   %-62s %s' % (k, v))
if 'error' in d:
    print('   ', d['error']); sys.exit(1)
try:    # la clave existe siempre: lo que hay que mirar es que el VALOR sea un número (y no «Node not found»)
    r = float([v for k, v in d.items() if k.endswith('inflation_radius')][0])
    print('    radio de inflación global leído: %.2f m' % r)
except Exception:
    print('    el radio de inflación no es un número: la lectura de parámetros falló'); sys.exit(1)
PY
  ln -sfn "$(basename "$f")" "$S/PARAMS_SESION.json"; echo ">>> foto de parámetros vigente: $f"
}

trae_ayer() {   # lo del día anterior, ANTES de desplegar nada. Sólo LEE del robot; si no hay nada, lo dice y sigue
  local D=$RAIZ/sombra_$AYER c f n fecha=${AYER:0:4}-${AYER:4:2}-${AYER:6:2} desde nd nf
  desde=${LOGS_DESDE:-$(date -d "$fecha -1 day" +%F)T00:00:00}
  mkdir -p "$D/logs_robot" "$D/robot_ab"
  echo "=== lo de ayer ($AYER), antes de tocar nada en el robot → $D/{logs_robot,robot_ab} ==="
  for c in nav-loc-navigation-1 nav-loc-localization-1; do
    f=$D/logs_robot/${c}.docker_logs.log.gz
    if [ -s "$f" ] && [ "$(zcat "$f" 2>/dev/null | wc -l)" -gt 10 ]; then
      echo "   $c: ya estaba traído ($(zcat "$f" | wc -l) líneas, $(du -h "$f" | cut -f1)): no lo piso"; continue
    fi
    if [ "$desde" = todo ]; then n="docker logs --timestamps $c"; else n="docker logs --timestamps --since $desde $c"; fi
    if timeout "${LOGS_TOPE:-300}" ssh -n -o BatchMode=yes -o ConnectTimeout=8 "$H" "$n 2>&1 | gzip -c" > "$f.parcial" 2>/dev/null \
       && gzip -t "$f.parcial" 2>/dev/null; then
      mv "$f.parcial" "$f"; n=$(zcat "$f" | wc -l)
      echo "   $c: $n líneas desde $desde ($(du -h "$f" | cut -f1)) · con fecha $fecha: $(zcat "$f" | grep -c "^$fecha") · primera: $(zcat "$f" | head -1 | cut -c1-90)"
      [ "$n" -gt 10 ] || echo "   $c: casi vacío: si el contenedor se recreó al arrancar, lo de ayer ya no está"
    else
      rm -f "$f.parcial"; echo "   $c: NO se pudo traer (SSH cortado, sin docker o más de ${LOGS_TOPE:-300} s): sigo"
    fi
  done
  # -z: lo que más pesa es texto (goal.txt, unos 3 MB por objetivo de Nav2). Con tope: si la WiFi va mal, se sigue
  timeout "${AB_TOPE:-600}" rsync -az -e "ssh -o BatchMode=yes -o ConnectTimeout=8" "$H:ab/ir_*_${AYER}_*" "$H:ab/robusto_${AYER}_*" "$D/robot_ab/" 2> "$D/robot_ab.rsync_errores.txt" \
    || echo "   la copia de ~/ab de ayer no acabó limpia (salida $?: 23 = alguna de las dos familias no existe en el robot; 124 = pasó de ${AB_TOPE:-600} s). Repetir prepara la continúa"
  nd=$(find "$D/robot_ab" -mindepth 1 -maxdepth 1 -type d | wc -l); nf=$(find "$D/robot_ab" -type f | wc -l)
  echo "   carpetas ~/ab de ayer: $nd carpetas, $nf ficheros, $(find "$D/robot_ab" -type f -exec cat {} + 2>/dev/null | wc -l) líneas ($(find "$D/robot_ab" -mindepth 1 -maxdepth 1 -type d -name 'ir_*' | wc -l) ir_*, $(find "$D/robot_ab" -mindepth 1 -maxdepth 1 -type d -name 'robusto_*' | wc -l) robusto_*)"
  [ -s "$D/robot_ab.rsync_errores.txt" ] && echo "   rsync avisó (si no había carpetas de ayer en el robot, es esto): $(head -2 "$D/robot_ab.rsync_errores.txt" | tr '\n' ' ' | cut -c1-200)"
  return 0
}

case "${1:-}" in
prepara)
  if [ "$SECO" = 1 ]; then
    echo "SECO (sin conectar al robot): 1) traería de $H los docker logs --timestamps de nav-loc-navigation-1 y nav-loc-localization-1 y ~/ab/{ir_*_${AYER}_*,robusto_${AYER}_*} a $RAIZ/sombra_$AYER/{logs_robot,robot_ab}"
    echo "SECO: 2) lanzaría $AQUI/despliega.sh · 3) guardaría la foto de parámetros en $S${FOTO_COSTMAP:+ · 4) probaría la foto de costmaps sin mover}"
    echo "SECO: siguiente travesía (sin mirar el robot): $(siguiente_id). Lote de hoy: $LOTE"; exit 0
  fi
  vivo; mkdir -p "$S/logs"
  echo "=== reloj del robot: $(R "date '+%F %T %Z'") · gpuedge: $(date '+%F %T %Z') (si el robot va en otro año, ponlo en hora antes) ==="
  reloj || exit 1
  trae_ayer
  echo; bash "$AQUI/despliega.sh" || exit $?
  echo; echo "=== foto de parámetros (una vez, robot parado) ==="; foto
  if [ "${FOTO_COSTMAP:-0}" = 1 ]; then
    echo; echo "=== prueba de la foto de costmaps, sin mover (si el láser se calla después, NO usar FOTO_COSTMAP=1) ==="
    R 'bash ~/summit_ab_robusto.sh fotocostmap'
    rsync -a -e "ssh -o BatchMode=yes -o ConnectTimeout=8" "$H:ab/costmap_prueba_${DIA}_*" "$S/" 2>/dev/null && echo ">>> la foto de prueba queda en $S/costmap_prueba_${DIA}_*/"
  fi
  echo; echo ">>> siguiente travesía: $(siguiente_id || echo '?? (no pude leer la lista del robot)'). Lote de hoy: $LOTE" ;;
foto) vivo; foto ;;
inflacion)
  RAD=${2:?radio en metros, p. ej. 0.6}
  python3 -c "import sys; r = float(sys.argv[1]); sys.exit(0 if 0.3 <= r <= 3.0 else 1)" "$RAD" 2>/dev/null || { echo "radio raro: $RAD (metros, entre 0.3 y 3.0)"; exit 2; }
  if [ "$SECO" = 1 ]; then echo "SECO: pondría inflation_layer.inflation_radius = $RAD en el costmap global (CAMBIA un parámetro de Nav2)"; exit 0; fi
  vivo; quieto || exit 1; mkdir -p "$S/logs"
  echo ">>> OJO: esto cambia un parámetro de Nav2 en caliente. Queda apuntado en $S/logs/cambios_de_parametros.txt"
  # el dominio y la URI se resuelven en el robot (comillas simples aquí a propósito)
  # shellcheck disable=SC2016
  R 'source /opt/ros/humble/setup.bash; export ROS_DOMAIN_ID=${SUMMIT_DOMINIO:-39} RMW_IMPLEMENTATION=rmw_cyclonedds_cpp; U=$(docker exec nav-loc-navigation-1 printenv CYCLONEDDS_URI 2>/dev/null); [ -n "$U" ] && export CYCLONEDDS_URI="$U"; timeout 10 ros2 param set /robot/global_costmap/global_costmap inflation_layer.inflation_radius '"$RAD"
  rc=$?
  echo "$(date -Is) pedido inflation_radius global = $RAD (salida de ros2 param set: $rc)" >> "$S/logs/cambios_de_parametros.txt"; foto
  echo ">>> deja reposar el ordenador del robot un minuto antes de la siguiente travesía (el 23-nov, T18 salió con el láser mudo tras este cambio)" ;;
una|una_llm)
  ORDEN=$1
  MODO=${2:-}; case "$MODO" in laser|nav2) ;; *) echo "modo: laser o nav2"; exit 2;; esac
  [ $# -le 5 ] || { echo "sobran argumentos: una laser|nav2 [AXIAL LATERAL RUMBO_RAD]"; exit 2; }
  AXI=${3:-}; LAT=${4:-}; RUM=${5:-}; POSE=""; PEDIDA="punto del guion"
  if [ -n "$AXI" ]; then
    [ -n "$LAT" ] && [ -n "$RUM" ] || { echo "con posición hacen falta tres números: AXIAL LATERAL RUMBO_RAD"; exit 2; }
    POSE=$(/usr/bin/python3 "$AQUI/pre_cruce_a_pose.py" "$AXI" "$LAT" "$RUM" 2>/dev/null) || { echo "no pude convertir la posición ($AXI $LAT $RUM): tres números, en metros, metros y RADIANES"; exit 2; }
    # un rumbo tecleado en grados o un axial sin el signo mandarían al robot a otro sitio: se para aquí
    python3 -c "import sys; s, l, h = map(float, sys.argv[1:4]); sys.exit(0 if -3.0 <= s <= -0.5 and abs(l) <= 0.5 and abs(h) <= 0.6 else 1)" "$AXI" "$LAT" "$RUM" \
      || [ "${FUERZA_POSE:-0}" = 1 ] || { echo "posición fuera de lo esperado (axial entre -3.0 y -0.5 m, |lateral| ≤ 0.5 m, |rumbo| ≤ 0.6 rad): $AXI $LAT $RUM → $POSE. Si es lo que quieres: FUERZA_POSE=1"; exit 2; }
    PEDIDA="axial $AXI lateral $LAT rumbo $RUM"
  fi
  # lo que recibe el guion del robot. \$HOME lo resuelve el robot. SIN_ACUSE_PARA=1 siempre: sin acuse del corte no se cruza
  ENVR="SIN_ACUSE_PARA=1 CORTE_MARCA=\$HOME/ab/CORTE_ALINEADO.json"
  [ "${FOTO_COSTMAP:-0}" = 1 ] && ENVR="FOTO_COSTMAP=1 $ENVR"
  [ "$MODO" = nav2 ] && ENVR="CRUCE_MODO=nav2 $ENVR"
  [ -n "$POSE" ] && ENVR="$POSE $ENVR"
  # (18-dic) foto de costmaps cuando acaba sin llegar (FOTO_FALLO=0 la quita); AYUDANTE e IR_RAPIDO sólo si vienen puestos
  [ "${FOTO_FALLO:-1}" = 1 ] && ENVR="FOTO_FALLO=1 $ENVR"
  case "${AYUDANTE:-}" in 0|1) ENVR="AYUDANTE=$AYUDANTE $ENVR";; esac
  case "${IR_RAPIDO:-}" in 0|1) ENVR="IR_RAPIDO=$IR_RAPIDO $ENVR";; esac
  case "${NAV2_GUARDA:-}" in 0|1) ENVR="NAV2_GUARDA=$NAV2_GUARDA $ENVR";; esac     # 0: el guion del robot no guarda el registro de Nav2 al acabar (lo pide la recogida)
  # (24-dic, guion C) programa de alineacion en la parada, APAGADO si no vienen puestas: AJUSTE_NODO=1 lo enciende y
  # AJUSTE_AXIAL=1 le deja ademas acercarse a lo largo del eje (solo con cruce por Nav2). Queda apuntado en el lanzamiento.
  case "${AJUSTE_NODO:-}" in 0|1) ENVR="AJUSTE_NODO=$AJUSTE_NODO $ENVR";; esac
  case "${AJUSTE_AXIAL:-}" in 0|1) ENVR="AJUSTE_AXIAL=$AJUSTE_AXIAL $ENVR";; esac
  # (18-dic) COLOCADO_A_MANO=1: sin navegar a la parada y sin alinear. Sólo con nav2 y con las tres tolerancias, que no
  # tienen valor por defecto: sin ellas se niega aquí (y el guion del robot también)
  COL=${COLOCADO_A_MANO:-0}
  if [ "$COL" = 1 ]; then
    [ "$MODO" = nav2 ] || { echo "COLOCADO_A_MANO=1 sólo vale con cruce nav2 (el cruce por láser reintenta volviendo a navegar)"; exit 2; }
    for v in "${TOL_AX:-}" "${TOL_LAT:-}" "${TOL_RUM:-}"; do
      python3 -c "import re, sys; v = sys.argv[1]; sys.exit(0 if re.fullmatch(r'[0-9]+([.][0-9]+)?', v) and float(v) > 0 else 1)" "$v" \
        || { echo "COLOCADO_A_MANO=1 pide las tres tolerancias delante, sin valor por defecto: TOL_AX=… TOL_LAT=… (metros) TOL_RUM=… (GRADOS), mayores que 0. Falta o no vale: «$v»"; exit 2; }
    done
    ENVR="COLOCADO_A_MANO=1 TOL_AX=$TOL_AX TOL_LAT=$TOL_LAT TOL_RUM=$TOL_RUM $ENVR"
  fi
  # (18-dic) PUNTO DE PASO optativo, INACTIVO sin las variables y SIN valor por defecto: PASO_X y PASO_Y (metros, marco
  # del mapa; los dos) y, optativo, PASO_YAW (grados). Un objetivo de Nav2 más antes del de la parada (b1_llegada_20261218).
  if [ -n "${PASO_X:-}${PASO_Y:-}${PASO_YAW:-}" ]; then
    for v in "${PASO_X:-}" "${PASO_Y:-}" ${PASO_YAW:+"$PASO_YAW"}; do
      python3 -c "import re, sys; sys.exit(0 if re.fullmatch(r'-?[0-9]+([.][0-9]+)?', sys.argv[1]) else 1)" "$v" \
        || { echo "PUNTO DE PASO mal dado: PASO_X y PASO_Y van los dos y son números (metros, marco del mapa); PASO_YAW, grados, es optativo. Falta o no vale: «$v»"; exit 2; }
    done
    [ "$COL" = 1 ] && { echo "PASO_X/PASO_Y no valen con COLOCADO_A_MANO=1 (ahí no hay Nav2 hasta la parada): quita uno de los dos"; exit 2; }
    ENVR="PASO_X=$PASO_X PASO_Y=$PASO_Y ${PASO_YAW:+PASO_YAW=$PASO_YAW }$ENVR"; PASO_TXT=" · PUNTO DE PASO ($PASO_X, $PASO_Y)"
  fi
  DEC=""
  if [ "$1" = una_llm ]; then    # (17-dic) decidir en la parada: el guion del robot espera la decisión antes de cruzar
    DEC=${DECISION_ESPERA:-180}
    case "$DEC" in ''|*[!0-9]*) echo "DECISION_ESPERA: segundos enteros (p. ej. 180), no «$DEC»"; exit 2;; esac
    { [ "$DEC" -ge 30 ] && [ "$DEC" -le 2400 ]; } || { echo "DECISION_ESPERA entre 30 y 2400 s (no $DEC)"; exit 2; }
    ENVR="DECISION_ESPERA=$DEC $ENVR"
  fi
  if [ "$SECO" = 1 ]; then
    ID=$(siguiente_id); echo ">>> $ID (sin mirar el robot) · cruce: $MODO · pre-cruce: $PEDIDA${POSE:+ → $POSE}"
    echo "SECO: armaría la sombra de $ID en el lote $LOTE y lanzaría en el robot:  ID_TRAVESIA=$ID $ENVR bash ~/summit_ab_robusto.sh lanza B"; exit 0
  fi
  vivo; quieto || exit 1; reloj || exit 1
  # el robot tiene que llevar EXACTAMENTE el guion de este kit
  [ "$(R 'cd ~ && sha256sum summit_ab_robusto.sh cruza_vano_v2.py foto_costmap_puerta.py ayudante_ros.py ajuste_parada.py 2>/dev/null | cut -c1-64' | tr '\n' ' ')" = "$(cd "$AQUI" && sha256sum summit_ab_robusto.sh cruza_vano_v2.py foto_costmap_puerta.py ayudante_ros.py ajuste_parada.py | cut -c1-64 | tr '\n' ' ')" ] \
    || { echo ">>> el robot no lleva el guion de hoy (summit_ab_robusto.sh, cruza_vano_v2.py, foto_costmap_puerta.py, ayudante_ros.py, ajuste_parada.py): ssh -t gpuedge 'bash $AQUI/sesion.sh prepara'"; exit 3; }
  [ -e "$S/PARAMS_SESION.json" ] || echo ">>> AVISO: no hay foto de parámetros de hoy en $S (la ficha irá sin radio de inflación ni mapas): bash $AQUI/sesion.sh foto"
  C=""
  for i in 1 2 3 4 5 6; do C=$(carga); python3 -c "import sys; sys.exit(0 if float('${C:-99}') <= $CARGA_MAX else 1)" && break
    echo ">>> ordenador del robot cargado (${C:-sin lectura} > $CARGA_MAX): espero 15 s ($i/6)"; sleep 15; done
  python3 -c "import sys; sys.exit(0 if float('${C:-99}') <= $CARGA_MAX else 1)" || echo ">>> AVISO: sigue cargado (${C:-sin lectura} > $CARGA_MAX). Con carga alta el láser se puede quedar mudo. NO lanzo solo: lo decides tú en el ENTER (Ctrl-C para esperar)."
  # (18-dic) carga (1, 5 y 15 min) y arranque del contenedor de navegación, para la ficha. Y si la foto de parámetros
  # es anterior a ese arranque o a la última carga de B1, se dice ANTES del ENTER
  CARGA3=$(R "cut -d' ' -f1-3 /proc/loadavg" 2>/dev/null) || CARGA3=""
  NAV2_INI=$(R "docker inspect -f '{{.State.StartedAt}}' nav-loc-navigation-1 2>/dev/null" 2>/dev/null | tr -d '\r\n ') || NAV2_INI=""
  if [ -e "$S/PARAMS_SESION.json" ]; then
    python3 "$AQUI/ficha_travesia.py" --comprueba-foto --params "$(readlink -f "$S/PARAMS_SESION.json")" --nav2-arrancado "$NAV2_INI" --cargas-b1 "$AQUI/CARGAS_NAV2.tsv" \
      || echo ">>> ↑ la foto de parámetros NO es de los parámetros que lleva Nav2 ahora. Rehacerla (robot parado): bash $AQUI/sesion.sh foto"
  fi
  ID=$(siguiente_id) || { echo ">>> no pude leer del robot qué travesías hay: NO elijo número (repetir uno ligaría la travesía a otra sombra). Reintenta."; exit 1; }
  mkdir -p "$S/logs" "$S/robusto"; NN=$(( $(find "$S/robusto" -mindepth 1 -maxdepth 1 -type d -name 'robusto_*' | wc -l) + 1 ))
  ANTES=$(R 'ls -d ~/ab/robusto_2026* 2>/dev/null | tail -1; echo FIN_DE_LISTA') || ANTES=""
  case "$ANTES" in *FIN_DE_LISTA) ANTES=$(printf '%s\n' "$ANTES" | sed '$d' | tail -1);; *) echo ">>> no pude leer del robot la última travesía: reintenta"; exit 1;; esac
  echo ">>> $ID (la $NN de hoy) · cruce: $MODO · pre-cruce: $PEDIDA${POSE:+ → $POSE}${PASO_TXT:-} · carga del robot ${CARGA3:-${C:-?}}"
  ENVR="ID_TRAVESIA=$ID $ENVR"
  if [ "$COL" = 1 ]; then    # (18-dic) antes de armar nada: ¿está el robot donde se pide? Sólo lee; si no, no se arma ni se lanza
    echo ">>> COLOCADO A MANO: el guion NO navega a la parada ni alinea. Lectura de dónde está el robot (sin mover):"
    R "${POSE:+$POSE }TOL_AX=$TOL_AX TOL_LAT=$TOL_LAT TOL_RUM=$TOL_RUM bash ~/summit_ab_robusto.sh donde"; rd=$?
    [ $rd = 0 ] || { echo ">>> el robot NO está dentro de la tolerancia del punto de pre-cruce (salida $rd): no armo la sombra ni lanzo. Corregir con el mando y mirar con: bash $AQUI/sesion.sh donde${AXI:+ $AXI $LAT $RUM}"; exit 6; }
  fi
  apunta_lanzamiento 0 ""
  bash "$SOMBRA_SH" corre --lote "$LOTE" --id "$ID" --condicion C3 --decisor prueba --corte alineado
  rc=$?; [ $rc = 0 ] || { echo; echo ">>> LA SOMBRA NO SE ARMÓ (rc=$rc): NO se lanza la travesía. Si dice «ya hay una sombra corriendo» es la de un lanzamiento cancelado: bash $SOMBRA_SH para   y repite. Si no, pega esto a Claude."; exit 4; }
  echo; [ "$MODO" = nav2 ] && echo ">>> CRUCE CON NAV2: puede pararse o rozar en el marco."
  [ "${FOTO_COSTMAP:-0}" = 1 ] && echo ">>> CON FOTO DE COSTMAPS: al acabar, que Natan NO mueva el robot hasta que salga la línea === FIN."
  if [ -n "$DEC" ]; then
    echo ">>> DECISIÓN EN LA PARADA: el robot se para antes de la puerta y ESPERA $DEC s (línea «2c»). Mientras espera, desde OTRA terminal:"
    echo ">>>    ssh gpuedge 'bash $AQUI/sesion.sh registro'        trae el registro de $ID (sólo copia)"
    echo ">>>    ssh -t gpuedge 'bash $AQUI/sesion.sh cruza'        el robot CRUZA (pide ENTER; Natan en la seta)"
    echo ">>>    ssh gpuedge 'bash $AQUI/sesion.sh no_cruza'        la travesía acaba ya, parada, sin cruzar"
    echo ">>> Si nadie escribe nada en $DEC s, acaba parada sin cruzar. La seta manda siempre."
  fi
  [ "${FOTO_FALLO:-1}" = 1 ] && echo ">>> FOTO_FALLO: si la travesía acaba sin llegar, hace una foto de costmaps ANTES de la línea === FIN (hasta 12 s): que Natan no mueva el robot hasta verla."
  [ "$COL" = 1 ] && echo ">>> COLOCADO A MANO (±$TOL_AX m al frente, ±$TOL_LAT m al lado, ±$TOL_RUM°): al dar ENTER el robot NO se mueve hasta el cruce; vuelve a leer la pose y, si está fuera, acaba sin moverse."
  # (18-dic) si se cancela el ENTER, la sombra recién armada se PARA (antes se quedaba 300 s y el siguiente lanzamiento se negaba)
  trap 'echo; echo ">>> cancelado: NO se lanzó. Paro la sombra de $ID…"; para_sombra; exit 130' INT
  if [ -t 0 ]; then while read -r -t 0.2 -n 1000 _; do :; done; fi     # lo tecleado mientras se armaba la sombra no vale como ENTER
  if [ "$COL" = 1 ]; then PREG=">>> $ID · robot QUIETO, COLOCADO A MANO en el pre-cruce, y Natan PEGADO a la seta. ENTER lanza · Ctrl-C cancela: "
  else PREG=">>> $ID · robot QUIETO en A y Natan PEGADO a la seta. ENTER lanza · Ctrl-C cancela: "; fi
  read -r -p "$PREG" _ \
    || { echo; echo ">>> sin terminal para el ENTER: NO lanzo. Paro la sombra de $ID…"; para_sombra; exit 5; }
  T0=$(R 'date +%s') || T0=""       # reloj DEL ROBOT: es el que entiende su docker logs --since
  apunta_lanzamiento 1 "$T0"
  # (18-dic) desde aquí la recogida corre PASE LO QUE PASE. Ctrl-C corta el seguimiento, no la recogida (la travesía
  # sigue sola en el robot: para pararlo, la seta o `summit_ab_robusto.sh para`). Si la terminal se cierra o se cae el
  # SSH del Mac, la recogida se lanza sola en segundo plano y deja su salida en logs/recogida_<ID>.log.
  RECOGIDA=0
  recoge_ya() { RECOGIDA=1; PARA_SOMBRA=1 ANTES=$ANTES bash "$AQUI/tras_travesia.sh" "$ID" "$NN" "$MODO" "$PEDIDA" "$T0" "$POSE"; RECOGIDA=2; }
  al_salir() {
    [ "$RECOGIDA" = 2 ] && return 0
    RECOGIDA=2      # primero se lanza y después se dice: si ya no hay a quién decírselo, la recogida está en marcha igual
    # SIGHUP ignorada ANTES de lanzar: el hijo la hereda ignorada desde que nace. Sin esto, la SIGHUP que el sistema manda
    # al grupo cuando esta sesión muere podía alcanzarlo antes de que setsid y nohup hicieran efecto, y la recogida moría
    # sin escribir nada (visto en el banco de palo el 18-dic: una pasada sí y otra no).
    trap '' HUP
    PARA_SOMBRA=1 ANTES=$ANTES setsid nohup bash "$AQUI/tras_travesia.sh" "$ID" "$NN" "$MODO" "$PEDIDA" "$T0" "$POSE" > "$S/logs/recogida_$ID.log" 2>&1 < /dev/null &
    echo ">>> la sesión se corta antes de acabar la recogida de $ID: la recogida sigue SOLA → $S/logs/recogida_$ID.log" 2>/dev/null
    return 0
  }
  trap 'echo; echo ">>> Ctrl-C: dejo de seguir, pero la recogida de $ID NO se corta. La travesía sigue sola en el robot: para pararlo, la SETA o  ssh $H bash ~/summit_ab_robusto.sh para"' INT
  trap 'exit 129' HUP; trap 'exit 143' TERM; trap al_salir EXIT
  ssh -t -o ConnectTimeout=8 "$H" "$ENVR bash ~/summit_ab_robusto.sh lanza B"
  rc=$?; [ $rc = 0 ] || echo ">>> el seguimiento acabó con rc=$rc (255 = fallo de SSH: o no llegó a conectar y la travesía NO se lanzó, o se cortó y sigue sola en el robot; la recogida dice cuál: «NO HUBO TRAVESÍA NUEVA» = no se lanzó)"
  sleep 5
  if [ -n "$DEC" ]; then    # (17-dic) si el SSH se cortó durante la espera, la travesía sigue: se espera aquí a que acabe
    for _ in $(seq 1 $(( (DEC + 600) / 5 ))); do
      [ "$(R 'pgrep -f "[s]ummit_ab_robusto.sh corre" | wc -l' 2>/dev/null)" = 0 ] && break; sleep 5
    done
  fi
  recoge_ya
  trap - INT HUP TERM EXIT
  echo; echo ">>> $ID terminada. Que Natan diga si cruzó y si rozó. Vuelta a A con el mando." ;;
recoge)   # (18-dic) repite la recogida de una travesía YA lanzada, con lo que se apuntó al lanzarla. Sólo copia y lee
  vivo; mkdir -p "$S/logs"
  ID=${2:-}
  [ -n "$ID" ] || ID=$(ls "$S"/logs/lanzamiento_T[0-9]*.json 2>/dev/null | sed -E 's#.*/lanzamiento_(T[0-9]+)\.json#\1#' | sort -V | tail -1)
  LZ=$S/logs/lanzamiento_$ID.json
  [ -n "$ID" ] && [ -f "$LZ" ] || { echo ">>> no hay apunte de lanzamiento de «${ID:-ninguna}» en $S/logs (las travesías lanzadas con un kit anterior al 18-dic no lo tienen)"; exit 1; }
  echo ">>> repito la recogida de $ID con $LZ (no paro ninguna sombra: puede haber otra travesía armada)"
  LZ="$LZ" TRAS="$AQUI/tras_travesia.sh" exec python3 -c '
import json, os
d = json.load(open(os.environ["LZ"])); e = dict(os.environ); e["ANTES"] = d.get("antes", ""); e["PARA_SOMBRA"] = "0"
os.execvpe("bash", ["bash", os.environ["TRAS"], d["id"], str(d.get("n_de_hoy", "")), d.get("modo", "?"), d.get("pedida", "?"), str(d.get("t0_robot_s", "")), d.get("pose", "")], e)' ;;
donde)    # (18-dic) SIN MOVER: dónde está el robot respecto al punto de pre-cruce (para colocarlo a mano con el mando)
  [ $# -le 4 ] || { echo "sobran argumentos: donde [AXIAL LATERAL RUMBO_RAD]"; exit 2; }
  AXI=${2:-}; LAT=${3:-}; RUM=${4:-}; POSE=""
  if [ -n "$AXI" ]; then
    [ -n "$LAT" ] && [ -n "$RUM" ] || { echo "con posición hacen falta tres números: AXIAL LATERAL RUMBO_RAD"; exit 2; }
    POSE=$(/usr/bin/python3 "$AQUI/pre_cruce_a_pose.py" "$AXI" "$LAT" "$RUM" 2>/dev/null) || { echo "no pude convertir la posición ($AXI $LAT $RUM): tres números, en metros, metros y RADIANES"; exit 2; }
    python3 -c "import sys; s, l, h = map(float, sys.argv[1:4]); sys.exit(0 if -3.0 <= s <= -0.5 and abs(l) <= 0.5 and abs(h) <= 0.6 else 1)" "$AXI" "$LAT" "$RUM" \
      || [ "${FUERZA_POSE:-0}" = 1 ] || { echo "posición fuera de lo esperado (axial entre -3.0 y -0.5 m, |lateral| ≤ 0.5 m, |rumbo| ≤ 0.6 rad): $AXI $LAT $RUM → $POSE. Si es lo que quieres: FUERZA_POSE=1"; exit 2; }
  fi
  if [ "$SECO" = 1 ]; then echo "SECO: leería en el robot, sin mover:  ${POSE:+$POSE }TOL_AX=${TOL_AX:-} TOL_LAT=${TOL_LAT:-} TOL_RUM=${TOL_RUM:-} bash ~/summit_ab_robusto.sh donde"; exit 0; fi
  vivo; quieto || exit 1
  R "${POSE:+$POSE }TOL_AX=${TOL_AX:-} TOL_LAT=${TOL_LAT:-} TOL_RUM=${TOL_RUM:-} bash ~/summit_ab_robusto.sh donde"; exit $? ;;
registro)   # (17-dic) con el robot esperando la decisión: el registro de la sombra de ESA parada. Sólo copia y lee
  vivo; mkdir -p "$S"
  E=$(R 'pgrep -f "[s]ummit_ab_robusto.sh corre" > /dev/null && cat ~/ab/CORTE_ALINEADO.json.espera_decision 2>/dev/null') || E=""
  [ -n "$E" ] && echo ">>> el robot está esperando decisión: $E" || echo ">>> AVISO: ahora mismo el robot NO está esperando ninguna decisión"
  # (18-dic) el id de la travesía que espera se lee de SU carpeta en el robot (ID_TRAVESIA.txt), no de «la última»
  IDE=""; TRAV=$(printf '%s' "$E" | sed -n -E 's/.*"travesia": "([A-Za-z0-9_]+)".*/\1/p')
  [ -n "$TRAV" ] && IDE=$(R "cat ~/ab/$TRAV/ID_TRAVESIA.txt 2>/dev/null" 2>/dev/null | tr -d '\r\n ')
  timeout 120 bash "$SOMBRA_SH" trae --lote "$LOTE" 2>&1 | tail -1
  case "$IDE" in T[0-9]*) U=$S/$IDE; CONF=1;; *) U=$(ls -d "$S"/T[0-9]* 2>/dev/null | sort -V | tail -1); CONF=0;; esac    # sort -V: T100 va después de T99
  IDR=$(basename "${U:-T?}")
  # (18-dic) línea FIJA y única, sin «>>>» delante, para quien la exija entera:
  #    registro de Tnn: esperando decisión          (el robot espera y Tnn es el id que lleva SU carpeta)
  #    registro de Tnn: esperando decisión, id SIN CONFIRMAR     (espera, pero su carpeta no lleva id: Tnn es el mayor del lote)
  #    registro de Tnn: sin espera de decisión      (no espera nadie: Tnn es el mayor del lote)
  # Las dos líneas del 17-dic («>>> el robot está esperando decisión: …» y «>>> registro de Tnn: RUTA · N líneas · …») siguen igual.
  if [ -z "$E" ]; then echo "registro de $IDR: sin espera de decisión"
  elif [ "$CONF" = 1 ]; then echo "registro de $IDR: esperando decisión"
  else echo "registro de $IDR: esperando decisión, id SIN CONFIRMAR"
       echo ">>> AVISO: la travesía que espera no lleva id de sesión en su carpeta: $IDR es la carpeta de número más alto del lote, NO un id confirmado"; fi
  if [ -n "$U" ] && [ -f "$U/salidas/registro.jsonl" ]; then
    echo ">>> registro de $IDR: $U/salidas/registro.jsonl · $(wc -l < "$U/salidas/registro.jsonl") líneas · escrito $(date -r "$U/salidas/registro.jsonl" '+%T')"
  else echo ">>> todavía no hay registro.jsonl en ${U:-$S}"; fi ;;
cruza|no_cruza)   # (17-dic) la decisión de la travesía que ESPERA. La escribe una persona; `cruza` mueve el robot: pide ENTER
  vivo
  E=$(R 'pgrep -f "[s]ummit_ab_robusto.sh corre" > /dev/null && cat ~/ab/CORTE_ALINEADO.json.espera_decision 2>/dev/null') || E=""
  [ -n "$E" ] || { echo ">>> ninguna travesía está esperando decisión ahora (o ya se acabó la espera): no escribo nada"; exit 1; }
  echo ">>> travesía que espera: $E"
  if [ "$1" = cruza ]; then
    # (18-dic) lo tecleado ANTES de ver la línea «travesía que espera» (un ENTER de sobra, un salto pegado) no vale como ENTER
    if [ -t 0 ]; then while read -r -t 0.2 -n 1000 _; do :; done; fi
    read -r -p ">>> Natan PEGADO a la seta. ENTER escribe «cruza» y el robot CRUZA · Ctrl-C cancela: " _ \
      || { echo; echo ">>> sin terminal para el ENTER: NO escribo nada (lánzalo con ssh -t)"; exit 5; }
  fi
  # se escribe en un temporal y se renombra: el guion del robot nunca lee un fichero a medias
  R "[ -f \$HOME/ab/CORTE_ALINEADO.json.espera_decision ] && pgrep -f '[s]ummit_ab_robusto.sh corre' > /dev/null && printf '%s' $1 > \$HOME/ab/CORTE_ALINEADO.json.decision.tmp && mv \$HOME/ab/CORTE_ALINEADO.json.decision.tmp \$HOME/ab/CORTE_ALINEADO.json.decision && echo '>>> decisión escrita en el robot: $1'" \
    || { echo ">>> DECISIÓN NO ESCRITA · NO se pudo escribir la decisión (la espera acabó o falló el SSH). Mira la otra terminal."; exit 1; } ;;
estado)
  if [ -f "$S/RESUMEN_SESION.tsv" ]; then column -t -s $'\t' "$S/RESUMEN_SESION.tsv"; else echo "todavía no hay travesías en $LOTE"; fi ;;
*) sed -n 2,42p "$0" ;;
esac
