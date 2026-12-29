#!/bin/bash
# Tras una travesía con corte alineado (24-nov-2026; sale de tras_travesia_20261123.sh). Espera a que acabe, trae el
# registro, guarda la marca y el acuse, guarda el registro de Nav2 del robot, pasa el manifiesto, escribe la ficha
# FICHA_<ID>.json y apunta una línea en RESUMEN_SESION.tsv. Sólo copia y lee; no manda nada al robot y no usa ros2 en él.
#   tras_travesia.sh ID N MODO "PEDIDA" T0 ["PRE_X=… PRE_Y=… EJE=…"]
# T0 = segundos de época DEL RELOJ DEL ROBOT al lanzar. ANTES (entorno) = la última carpeta ~/ab/robusto_* que había en
# el robot antes de lanzar: si la más nueva sigue siendo ésa, NO hubo travesía y no se liga nada a esta sombra.
set -u
ID=${1:?id}; N=${2:-}; MODO=${3:-?}; PEDIDA=${4:-?}; T0=${5:-}; POSE=${6:-}; PAR=${PAR:-A_a_B_nominal}
AQUI=$(dirname "$(readlink -f "$0")"); H=${SUMMIT_HOST:-summit-wifi}
DIA=${DIA:-$(date +%Y%m%d)}; LOTE=sombra_$DIA; RAIZ=${SESION_RAIZ:-/home/ros/summit_sesiones/sombra}; S=$RAIZ/$LOTE
SOMBRA_SH=${SOMBRA_SH:-/home/ros/summit_sim2d_v2/R/F34_summit_real_C3/sombra_robot.sh}
MANIF=${MANIFIESTO_PY:-/home/ros/summit_sim2d_v2/R/F34_summit_real_C3/manifiesto_corte.py}
ANTES=${ANTES:-}
RR() { timeout "${2:-15}" ssh -n -o BatchMode=yes -o ConnectTimeout=8 "$H" "$1"; }    # una sola cadena, como en sesion.sh
mkdir -p "$S/marcas" "$S/robusto" "$S/logs"
AVISOS=()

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

# 2) cuál es la travesía de esta sombra: la carpeta robusto_* más nueva del robot, si es POSTERIOR a la que había al lanzar
L=$(RR 'ls -d ~/ab/robusto_2026* 2>/dev/null | tail -1') || L=""
RB=""
if [ -z "$L" ]; then echo ">>> no encuentro ninguna travesía en el robot"; AVISOS+=("sin carpeta de travesía en el robot")
elif [ "$L" = "$ANTES" ]; then echo ">>> NO HUBO TRAVESÍA NUEVA (la última del robot sigue siendo $(basename "$L")): no ligo nada a $ID"; AVISOS+=("no se lanzó ninguna travesía")
elif [ -f "$S/robusto/$(basename "$L")/ID_SOMBRA.txt" ] && [ "$(cat "$S/robusto/$(basename "$L")/ID_SOMBRA.txt")" != "$ID" ]; then
  echo ">>> la última travesía del robot ($(basename "$L")) ya está ligada a $(cat "$S/robusto/$(basename "$L")/ID_SOMBRA.txt"): no la ligo a $ID"; AVISOS+=("la última travesía ya era de otra sombra")
else
  echo "travesía: $L"
  timeout 180 rsync -az -e "ssh -o BatchMode=yes -o ConnectTimeout=8" "$H:ab/$(basename "$L")" "$S/robusto/" 2>/dev/null || AVISOS+=("no pude copiar la carpeta de la travesía")
  RB=$S/robusto/$(basename "$L")
  [ -f "$RB/log.txt" ] || { echo ">>> la copia de la travesía no trae log.txt"; AVISOS+=("travesía sin log.txt"); }
  grep -E "PUESTA|2b\)|acuse|ACUSE|3n\)|foto de costmaps|=== FIN|DRIVES|NO_" "$RB/log.txt" 2>/dev/null
fi

# 3) marca y acuse del corte: sólo si ESTA travesía llegó al corte (si no, lo que hay en el robot es de otra)
if [ -n "$RB" ] && grep -q -- "--- 2b) corte de la sombra" "$RB/log.txt" 2>/dev/null; then
  timeout 40 scp -q -o BatchMode=yes -o ConnectTimeout=8 "$H:ab/CORTE_ALINEADO.json" "$S/marcas/$ID.json" 2>/dev/null
  timeout 40 scp -q -o BatchMode=yes -o ConnectTimeout=8 "$H:ab/CORTE_ALINEADO.json.acuse" "$S/marcas/$ID.json.acuse" 2>/dev/null
fi

# 4) registro de Nav2 del contenedor del robot desde el arranque de la travesía (para saber POR QUÉ aborta)
if [ -n "$RB" ] && [ -n "$T0" ]; then
  RR "docker logs --timestamps --since $T0 nav-loc-navigation-1 2>&1 | tail -n 20000 | gzip -c" 60 2>/dev/null | gunzip -c > "$RB/nav2_contenedor.log" 2>/dev/null
  echo "registro de Nav2: $(wc -l < "$RB/nav2_contenedor.log") líneas · $(sed -E 's/\x1b\[[0-9;]*m//g' "$RB/nav2_contenedor.log" | grep -c -i -E "abort|collision|feasible|patience|failed|recover") con aborto, colisión o recuperación"
fi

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
  --params "$PF" --registro "$VAL" --t0 "$T0" --avisos "$AV" || echo ">>> la ficha de $ID no se pudo escribir"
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
