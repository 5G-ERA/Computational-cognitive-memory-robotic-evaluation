#!/bin/bash
# Tras una travesía con corte alineado (24-nov-2026; sale de tras_travesia_20261123.sh). Espera a que acabe, trae el
# registro, guarda la marca y el acuse, guarda el registro de Nav2 del robot, pasa el manifiesto, escribe la ficha
# FICHA_<ID>.json y apunta una línea en RESUMEN_SESION.tsv. Sólo copia y lee; no manda nada al robot y no usa ros2 en él.
#   tras_travesia.sh ID N MODO "PEDIDA" T0 ["PRE_X=… PRE_Y=… EJE=…"]
# T0 = segundos de época DEL RELOJ DEL ROBOT al lanzar. ANTES (entorno) = la última carpeta ~/ab/robusto_* que había en
# el robot antes de lanzar: si la más nueva sigue siendo ésa, NO hubo travesía y no se liga nada a esta sombra.
#
# 18-dic-2026 (sólo banco de palo; en el robot no ha corrido):
#  · la travesía se busca POR SU ID (ID_TRAVESIA.txt en su carpeta del robot) y, si no lo lleva, por la hora de
#    lanzamiento (la primera carpeta sin id creada desde T0). La regla de «la más nueva» sólo queda si no hay ni id ni T0.
#    Así una recogida hecha tarde, con otra travesía ya lanzada, no liga la carpeta de otra (T28 del 17-dic);
#  · el registro de Nav2 se guarda SIEMPRE en logs/nav2_contenedor_<ID>.log: el que el guion del robot dejó en la carpeta
#    al acabar o, si no está, pedido al contenedor desde T0 y hasta el final de ESA travesía (no «las últimas líneas»);
#  · con PARA_SOMBRA=1 (lo pone sesion.sh al recoger justo tras la travesía), si no hubo corte acusado se para la sombra;
#  · Ctrl-C no corta la recogida (sólo copia y lee). Para matarla de verdad: Ctrl-\ ;
#  · carga del robot al lanzar, al empezar, al acabar y al recoger, a la ficha y a dos columnas nuevas al final del TSV.
set -u
trap '' INT     # (18-dic) se hereda: tampoco se cortan los ssh, rsync y scp de dentro. Cada paso tiene su tope de tiempo
ID=${1:?id}; N=${2:-}; MODO=${3:-?}; PEDIDA=${4:-?}; T0=${5:-}; POSE=${6:-}; PAR=${PAR:-A_a_B_nominal}
AQUI=$(dirname "$(readlink -f "$0")"); H=${SUMMIT_HOST:-summit-wifi}
DIA=${DIA:-$(date +%Y%m%d)}; LOTE=sombra_$DIA; RAIZ=${SESION_RAIZ:-/home/ros/summit_sesiones/sombra}; S=$RAIZ/$LOTE
SOMBRA_SH=${SOMBRA_SH:-/home/ros/summit_sim2d_v2/R/F34_summit_real_C3/sombra_robot.sh}
MANIF=${MANIFIESTO_PY:-/home/ros/summit_sim2d_v2/R/F34_summit_real_C3/manifiesto_corte.py}
ANTES=${ANTES:-}
RR() { timeout "${2:-15}" ssh -n -o BatchMode=yes -o ConnectTimeout=8 "$H" "$1"; }    # una sola cadena, como en sesion.sh
mkdir -p "$S/marcas" "$S/robusto" "$S/logs"
AVISOS=()
LZ=$S/logs/lanzamiento_$ID.json; NL=$S/logs/nav2_contenedor_$ID.log
echo ">>> recogida de $ID · $(date '+%T') · Ctrl-C no la corta (sólo copia y lee)"

# 1) esperar a que acabe (hasta 10 min: si se cortó el SSH la travesía sigue sola en el robot)
V=""; MUDO=0; REPITE="ANTES='$ANTES' bash $AQUI/tras_travesia.sh $ID '$N' $MODO '$PEDIDA' '$T0' '$POSE'"
for _ in $(seq 1 120); do
  V=$(RR 'pgrep -f "[s]ummit_ab_robusto.sh corre" | wc -l' 2>/dev/null) || V=""
  [ "$V" = 0 ] && break
  if [ -z "$V" ]; then      # el robot no contesta: se dice ya cómo repetir la recogida, y a los ~5 min se deja de esperar
    MUDO=$((MUDO+1)); [ $MUDO = 1 ] && echo ">>> el robot no contesta (WiFi). La travesía sigue sola en el robot. Si esto se queda colgado, Ctrl-C y cuando vuelva: $REPITE"
    [ $MUDO -ge 24 ] && break
  else MUDO=0; fi
  sleep 5
done
[ "$V" = 0 ] || { echo ">>> AVISO: la travesía sigue en marcha o el robot no contesta: lo que sigue puede estar incompleto. Cuando acabe: $REPITE"; AVISOS+=("travesía sin terminar al recoger"); }

# 2) cuál es la travesía de ESTA sombra. (18-dic) Por su id; si ninguna carpeta lo lleva, la primera sin id creada desde
#    T0 (hora del robot al lanzar); y sólo sin id ni T0, la regla de antes: la más nueva, si es posterior a la que había.
BUSCA='for f in $(ls -d ~/ab/robusto_2026* 2>/dev/null); do
  [ -f "$f/ID_TRAVESIA.txt" ] && [ "$(tr -d "\r\n " < "$f/ID_TRAVESIA.txt")" = "$ID" ] && { echo "$f id"; exit 0; }
done
case "$T0" in ""|*[!0-9]*) exit 0;; esac
d=$(date -d "@$((T0-3))" +%Y%m%d_%H%M%S)
for f in $(ls -d ~/ab/robusto_2026* 2>/dev/null); do
  [ -f "$f/ID_TRAVESIA.txt" ] && continue
  b=${f##*/robusto_}; if [ "$b" \> "$d" ] || [ "$b" = "$d" ]; then echo "$f hora"; exit 0; fi
done; echo "NINGUNA"'
LC=$(RR "ID='$ID'; T0='$T0'; $BUSCA") || LC="FALLO"
L=""; COMO=""; RB=""
case "$LC" in
  *" id") L=${LC% id}; COMO="por su id";;
  *" hora") L=${LC% hora}; COMO="por la hora de lanzamiento (la carpeta no lleva id)";;
  NINGUNA) ;;
  FALLO) echo ">>> no pude preguntar al robot por la travesía de $ID (SSH)"; AVISOS+=("no se pudo buscar la travesía en el robot");;
  *) case "$T0" in ""|*[!0-9]*)      # sin id y sin hora de lanzamiento que valga: la regla de antes
       L=$(RR 'ls -d ~/ab/robusto_2026* 2>/dev/null | tail -1') || L=""
       if [ -n "$L" ] && [ "$L" = "$ANTES" ]; then L=""; else COMO="por ser la más nueva (sin id ni hora de lanzamiento)"; [ -n "$L" ] && AVISOS+=("travesía ligada por ser la más nueva: sin id ni hora de lanzamiento"); fi;;
     esac;;
esac
if [ -z "$L" ]; then
  case "$LC" in FALLO) ;; *) echo ">>> NO HUBO TRAVESÍA NUEVA de $ID en el robot (ninguna carpeta con su id ni creada desde su lanzamiento): no ligo nada a $ID"; AVISOS+=("no se lanzó ninguna travesía");; esac
elif [ -f "$S/robusto/$(basename "$L")/ID_SOMBRA.txt" ] && [ "$(cat "$S/robusto/$(basename "$L")/ID_SOMBRA.txt")" != "$ID" ]; then
  echo ">>> la travesía encontrada ($(basename "$L")) ya está ligada a $(cat "$S/robusto/$(basename "$L")/ID_SOMBRA.txt"): no la ligo a $ID"; AVISOS+=("la travesía encontrada ya era de otra sombra")
else
  echo "travesía: $L · ligada $COMO"
  timeout 180 rsync -az -e "ssh -o BatchMode=yes -o ConnectTimeout=8" "$H:ab/$(basename "$L")" "$S/robusto/" 2>/dev/null || AVISOS+=("no pude copiar la carpeta de la travesía")
  RB=$S/robusto/$(basename "$L")
  [ -f "$RB/log.txt" ] || { echo ">>> la copia de la travesía no trae log.txt"; AVISOS+=("travesía sin log.txt"); }
  grep -E "PUESTA|1m\)|colocación|faltan:|2b\)|acuse|ACUSE|3n\)|foto de costmaps|carga del ordenador|objetivo rápido|ayudante|=== FIN|DRIVES|NO_" "$RB/log.txt" 2>/dev/null
fi

# 3) marca y acuse del corte: sólo si ESTA travesía llegó al corte (si no, lo que hay en el robot es de otra)
#    (18-dic) el guion del robot deja al acabar una copia de SU marca y SU acuse en la carpeta de la travesía: se toman de
#    ahí. Sólo si no están (guion anterior) se piden al robot, y nunca se pisa una marca ya guardada de esta travesía.
if [ -n "$RB" ] && grep -q -- "--- 2b) corte de la sombra" "$RB/log.txt" 2>/dev/null; then
  if [ -f "$RB/CORTE_ALINEADO.json" ]; then
    cp "$RB/CORTE_ALINEADO.json" "$S/marcas/$ID.json"; [ -f "$RB/CORTE_ALINEADO.json.acuse" ] && cp "$RB/CORTE_ALINEADO.json.acuse" "$S/marcas/$ID.json.acuse"
  elif [ ! -f "$S/marcas/$ID.json" ]; then
    timeout 40 scp -q -o BatchMode=yes -o ConnectTimeout=8 "$H:ab/CORTE_ALINEADO.json" "$S/marcas/$ID.json" 2>/dev/null
    timeout 40 scp -q -o BatchMode=yes -o ConnectTimeout=8 "$H:ab/CORTE_ALINEADO.json.acuse" "$S/marcas/$ID.json.acuse" 2>/dev/null
  fi
fi

# 3b) (18-dic) sin corte acusado la sombra seguiría viva hasta 300 s y el siguiente lanzamiento se negaría: se para aquí.
#     Sólo cuando lo pide sesion.sh (recogida justo tras la travesía) y con el robot sin travesía en marcha.
if [ "${PARA_SOMBRA:-0}" = 1 ] && [ "$V" = 0 ]; then
  if [ -z "$RB" ] || ! grep -q -E "acuse en [0-9]+ s" "$RB/log.txt" 2>/dev/null; then
    echo ">>> travesía sin corte acusado: paro la sombra de $ID (si no, vive hasta 300 s y bloquea el siguiente lanzamiento)"
    RR "${SOMBRA_PARA_REMOTO:-bash ~/exp2_sombra/R/F34_summit_real_C3/sombra_en_robot.sh para}" 20 2>&1 | tail -1
    NS=""
    for _ in 1 2 3 4 5 6 7 8 9 10; do NS=$(RR 'pgrep -f "[c]orre_sombra_robot.py" | wc -l' 2>/dev/null) || NS=""; [ "$NS" = 0 ] && break; sleep 2; done
    [ "$NS" = 0 ] && echo ">>> sombra parada" || { echo ">>> AVISO: la sombra sigue viva tras 20 s (o no pude preguntarlo): bash $SOMBRA_SH para"; AVISOS+=("la sombra no se paró tras una travesía sin corte"); }
  fi
fi

# 4) registro de Nav2 del contenedor del robot, de ESTA travesía (para saber POR QUÉ aborta). (18-dic) SIEMPRE, también
#    sin carpeta de travesía. Primero el que el guion del robot guardó en su carpeta al acabar; si no está, se pide al
#    contenedor desde T0 y hasta el final de esa travesía (más 20 s), para que una recogida tardía no traiga otra cosa.
DE_DONDE=""
if [ -n "$RB" ] && [ -s "$RB/nav2_contenedor.log.gz" ] && gunzip -c "$RB/nav2_contenedor.log.gz" > "$RB/nav2_contenedor.log" 2>/dev/null && [ -s "$RB/nav2_contenedor.log" ]; then
  cp "$RB/nav2_contenedor.log" "$NL"; DE_DONDE="guardado por el guion del robot al acabar"
else
  DESDE=$T0
  [ -n "$DESDE" ] || DESDE=$(python3 -c "import json, sys; print(json.load(open(sys.argv[1])).get('t0_robot_s', ''))" "$LZ" 2>/dev/null)
  HASTA=""; [ -n "$RB" ] && [ -f "$RB/resultado.txt" ] && HASTA=$(( $(stat -c %Y "$RB/resultado.txt") + 20 ))
  if [ -z "$DESDE" ]; then DESDE=30m; HASTA=""; AVISOS+=("registro de Nav2 sin hora de lanzamiento: últimos 30 min"); fi
  RR "docker logs --timestamps --since $DESDE ${HASTA:+--until $HASTA} nav-loc-navigation-1 2>&1 | tail -n 60000 | gzip -c" 90 2>/dev/null | gunzip -c > "$NL" 2>/dev/null
  [ -n "$RB" ] && [ -s "$NL" ] && cp "$NL" "$RB/nav2_contenedor.log"
  DE_DONDE="pedido al contenedor desde $DESDE${HASTA:+ hasta $HASTA}"
fi
if [ -s "$NL" ]; then
  echo "registro de Nav2 ($DE_DONDE): $(wc -l < "$NL") líneas · $(sed -E 's/\x1b\[[0-9;]*m//g' "$NL" | grep -c -i -E "abort|collision|feasible|patience|failed|recover") con aborto, colisión o recuperación · $NL"
else
  echo ">>> AVISO: el registro de Nav2 de $ID está VACÍO ($DE_DONDE). Repetir: bash $AQUI/sesion.sh recoge $ID"; AVISOS+=("registro de Nav2 vacío")
fi
CARGA_REC=$(RR "cut -d' ' -f1-3 /proc/loadavg" 2>/dev/null) || CARGA_REC=""

# 5) registro de la sombra y manifiesto del corte
timeout 180 bash "$SOMBRA_SH" trae --lote "$LOTE" 2>&1 | tail -1
[ "${PIPESTATUS[0]}" = 124 ] && { echo ">>> la traída del registro de la sombra pasó de 180 s (WiFi): repetir la recogida"; AVISOS+=("traída de la sombra cortada por tiempo"); }
VAL="sin registro"
if [ -d "$S/$ID" ]; then
  M=(); [ -f "$S/marcas/$ID.json" ] && M=(--marca "$S/marcas/$ID.json")
  ( cd "$(dirname "$(dirname "$MANIF")")" && python3 "$MANIF" "$S/$ID" --contexto summit_physical --par "$PAR" ${M[@]+"${M[@]}"} --cuenta "$S/logs/${LOTE}_${ID}_cuenta.json" ) > "$S/logs/manifiesto_salida_$ID.json"; echo "rc_manifiesto=$?"
  VAL=$(python3 - "$S/logs/manifiesto_salida_$ID.json" <<'PY'
import json, sys
try:
    d = json.load(open(sys.argv[1])); print("válido" if d["estado"].get("valido") else "NO válido")
    malas = {g: [k for k, v in c.items() if v is False] for g, c in d.get("comprobaciones", {}).items() if isinstance(c, dict)}
    print("   estado", d["estado"], "· comprobaciones en False:", {g: v for g, v in malas.items() if v} or "ninguna", file=sys.stderr)
except Exception as x:
    print("manifiesto ilegible")
PY
)
fi

# 6) ficha de la travesía y línea del resumen (ficha_travesia.py no toca el robot)
PF=""; [ -e "$S/PARAMS_SESION.json" ] && PF=$(readlink -f "$S/PARAMS_SESION.json")
AV=""; [ ${#AVISOS[@]} -gt 0 ] && AV=$(printf '%s|' "${AVISOS[@]}")
python3 "$AQUI/ficha_travesia.py" --id "$ID" --lote "$S" --robusto "$RB" --modo "$MODO" --pedida "$PEDIDA" --pose "$POSE" \
  --params "$PF" --registro "$VAL" --t0 "$T0" --avisos "$AV" --lanzamiento "$LZ" --cargas-b1 "$AQUI/CARGAS_NAV2.tsv" \
  --nav2-log "$NL" --como-ligada "$COMO" --carga-al-recoger "$CARGA_REC" || echo ">>> la ficha de $ID no se pudo escribir"
if [ -n "$RB" ] && [ -f "$S/FICHA_$ID.json" ] && python3 -c "import json, sys; sys.exit(0 if json.load(open(sys.argv[1]))['ligada_a_esta_sombra'] else 1)" "$S/FICHA_$ID.json"; then
  echo "$ID" > "$RB/ID_SOMBRA.txt"
fi
echo; echo "registro $ID: $VAL · ficha $S/FICHA_$ID.json"; column -t -s $'\t' "$S/RESUMEN_SESION.tsv" | tail -6
[ -n "$N" ] && [ -d "$S/$ID" ] && ( cd "$(dirname "$(dirname "$MANIF")")" && python3 "$MANIF" --lote "$S" --intentadas "$N" 2>/dev/null | tr -d "\n"; echo )

# 7) lo que el guion del robot deja por cada objetivo de Nav2 (pose y mando): se trae con la travesía. TRAE_IR=0 lo salta
if [ "${TRAE_IR:-1}" = 1 ]; then
  mkdir -p "$S/robot_ab"
  timeout 90 rsync -az -e "ssh -o BatchMode=yes -o ConnectTimeout=8" "$H:ab/ir_*_${DIA}_*" "$S/robot_ab/" 2>/dev/null
  echo "carpetas ir_* de hoy en $S/robot_ab: $(find "$S/robot_ab" -mindepth 1 -maxdepth 1 -type d | wc -l)"
fi
exit 0
