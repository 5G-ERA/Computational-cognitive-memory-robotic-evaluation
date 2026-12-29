#!/bin/bash
# UN episodio del Summit real con el modelo en línea · 18-dic-2026 · SIN ESTRENAR EN EL ROBOT.
# Lo lanza una PERSONA en su terminal del Mac (el conductor se niega si no hay terminal). No llama a ningún modelo (eso lo
# hace el relevo, que se autoriza y se lanza aparte) y no manda nada al robot: escribe las órdenes y pregunta.
# Los valores salen de la DECLARACIÓN firmada (DECLARACION_PLANTILLA.json rellena); aquí no hay ninguno por defecto.
# El lote NO sale de la fecha del Mac: lo dice el kit en cada parada (si la declaración trae «lote», tiene que ser ése).
#   bash corre_episodio.sh DECLARACION.json BRAZO C2|C3 CONDICION INTENTO CARPETA_DE_LA_SESION CARPETA_DEL_RELEVO
# (18-dic tarde) La plantilla de órdenes es la ordenes_kit_*.json de esta carpeta cuya huella es «plantilla_ordenes_sha256» de
# la declaración (ni una ni dos: exactamente una). Con la del kit 20261218, los modos salen de la declaración: «b1_variante»
# (con su lectura en CARPETA_DE_LA_SESION/b1_mira.txt), «punto_de_paso» y «colocado_a_mano»; null = apagado.
set -u
AQUI=$(cd "$(dirname "$0")" && pwd)
[ $# -ge 7 ] || { sed -n 2,10p "$0"; exit 2; }
D=$1; BRAZO=$2; POL=$3; COND=$4; INT=$5; SES=$6; REL=$7
shift 7
# (21-dic) detrás de los 7, SÓLO estas opciones del conductor, en pares: las que pide él mismo cuando para
# (--relevo-revisado QUIÉN tras dos fallos seguidos; --cierra-marca ETIQUETA [--declara-cruce X --declara-quien QUIÉN] para un
# ensayo cortado). Ninguna cambia un valor de la declaración.
EXTRA=()
while [ $# -gt 0 ]; do
  case "$1" in
    --relevo-revisado|--cierra-marca|--declara-cruce|--declara-quien)
      [ $# -ge 2 ] && [ -n "$2" ] || { echo "$1 pide un valor"; exit 2; }
      EXTRA+=("$1" "$2"); shift 2 ;;
    *) echo "detrás de los 7 argumentos sólo valen --relevo-revisado, --cierra-marca, --declara-cruce y --declara-quien (no «$1»)"; exit 2 ;;
  esac
done
[ -f "$D" ] || { echo "no existe la declaración $D"; exit 2; }
TBD=$(/usr/bin/python3 -I -B -c 'import json,sys; print(" ".join(k for k, x in json.load(open(sys.argv[1])).items() if x == "TBD"))' "$D")
[ -z "$TBD" ] || { echo "la declaración dice «TBD» en: $TBD (lo deciden y lo firman las personas; null = apagado)"; exit 2; }
v() { /usr/bin/python3 -I -B -c 'import json,sys; x=json.load(open(sys.argv[1])).get(sys.argv[2]); print("" if x is None else (",".join(str(i) for i in x) if isinstance(x, list) else x))' "$D" "$1"; }
LEC=$(v lectura); LAS=$(v laser); TOL=$(v tol_coloca); ESP=$(v espera_decision_s); MAR=$(v margen_espera_s); PRI=$(v primera_parada)
TOPE=$(v tope_relevo_s); LOTE=$(v lote); PSHA=$(v plantilla_ordenes_sha256)
for par in "lectura:$LEC" "laser:$LAS" "tol_coloca:$TOL" "espera_decision_s:$ESP" "margen_espera_s:$MAR" "tope_relevo_s:$TOPE" "plantilla_ordenes_sha256:$PSHA"; do
  [ -n "${par#*:}" ] || { echo "la declaración no tiene valor en «${par%%:*}»"; exit 2; }; done
ORD=""; N=0
for f in "$AQUI"/ordenes_kit_*.json; do
  [ "$(shasum -a 256 "$f" | cut -d' ' -f1)" = "$PSHA" ] && { ORD=$f; N=$((N+1)); }
done
[ "$N" = 1 ] || { echo "la huella «plantilla_ordenes_sha256» de la declaración casa con $N plantillas de $AQUI (tiene que ser una)"; exit 2; }
ETQ="${BRAZO}_${POL}_${COND}_i${INT}_$(date +%Y%m%d_%H%M%S)"
mkdir -p "$SES/filas" "$SES/registros"
set -- --brazo "$BRAZO" --politica "$POL" --condicion "$COND" --intento "$INT" --etiqueta "$ETQ" \
  --lectura "$LEC" --laser "$LAS" --tol-coloca "$TOL" --espera-decision-s "$ESP" --margen-espera-s "$MAR" --tope-relevo-s "$TOPE" \
  --ordenes "$ORD" --registros "$SES/registros" --salida "$SES/filas" --relevo "$REL" \
  --declaracion "$D"
[ -n "$PRI" ] && set -- "$@" --primera-parada="$PRI"      # con «=»: el axial es negativo y argparse lo tomaría por otra opción
[ -n "$LOTE" ] && set -- "$@" --lote "$LOTE"
B1V=$(v b1_variante); PASO=$(v punto_de_paso); COL=$(v colocado_a_mano)   # sólo en la declaración del kit 20261218; vacío = apagado
[ -n "$B1V" ] && set -- "$@" --b1-variante "$B1V" --b1-mira "$SES/b1_mira.txt"
[ -n "$PASO" ] && set -- "$@" --paso="$PASO"
[ -n "$COL" ] && set -- "$@" --colocado-a-mano="$COL"
CMP=$(v compensa_corto_m)                                # (22-dic) metros que la orden de una recolocación adelanta el punto; vacío = apagado
[ -n "$CMP" ] && set -- "$@" --compensa-corto "$CMP"
echo ">>> episodio $ETQ · plantilla $(basename "$ORD") · las órdenes que MUEVEN el robot las lanza una persona, con Natan en la seta"
exec /usr/bin/python3 -B -E "$AQUI/episodio_summit_llm.py" "$@" ${EXTRA[@]+"${EXTRA[@]}"}
