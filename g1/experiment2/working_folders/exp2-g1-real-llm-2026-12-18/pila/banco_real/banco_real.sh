#!/bin/bash
# BANCO DEL G1 REAL SIN MODELO · las órdenes del Mac, una por paso · 21-dic-2026 · BORRADOR: NO SE HA CORRIDO NUNCA.
# Lo lanza una PERSONA (Adrián) en el Mac. Ningún agente lo lanza. Sin modelo, sin conductor, sin relevo.
# Sólo hace ssh/scp a gpuedge y guarda en $B lo que sale; lo que mueve el robot pide ENTER EN LA ESTACIÓN (g1_paso.sh) y
# va con Natan en la seta. Plan y criterios: ../../BANCO_G1_REAL_SIN_MODELO.md; juez: banco_real_juzga.py (escrito antes).
#
#   bash banco_real.sh seco                      NO mueve: SECO=1 g1_paso.sh arranca BR_SECO (imprime las variables)
#   bash banco_real.sh arranca LABEL [X Y YAW]   TERMINAL 1 · MUEVE (ENTER en la estación): anda a la parada (o al objetivo) y ESPERA
#   bash banco_real.sh mira LABEL                NO mueve: ¿espera?, ¿cuánto?
#   bash banco_real.sh trae LABEL                NO mueve: copia estado.json y latido.json al Mac
#   bash banco_real.sh relee LABEL               NO mueve: copia otra vez latido.json (la «relee» del conductor)
#   bash banco_real.sh latidos LABEL [N]         TERMINAL 3 · NO mueve: copia latido.json cada 60 s, N veces (14 por defecto)
#   bash banco_real.sh cruza LABEL               TERMINAL 2 · MUEVE (ENTER en la estación; Natan PEGADO a la seta)
#   bash banco_real.sh aborta LABEL              NO mueve: la espera termina sin cruzar
#   bash banco_real.sh tarde LABEL               NO mueve: intenta «cross» cuando la espera YA acabó: tiene que decir STOP
#   bash banco_real.sh ids LABEL                 NO mueve si todo va bien: id ajeno por g1_paso.sh; luego decisiones con id
#                                                ajeno y sin id escritas en el canal (banco_decide.sh); Natan en la seta
#   bash banco_real.sh fin LABEL                 NO mueve: copia run/acuse/fin/latido, y mira que no queda nada vivo
#   bash banco_real.sh personas LABEL cruzo=si|no se_movio=si|no [quien=Natan] [nota=…]   lo que dice quien miró el robot
#                                                (se_movio: ¿se movió tras pararse y antes de la decisión o del fin de la espera,
#                                                o tras un abort?)
#   bash banco_real.sh juzga                     el juez sobre lo copiado (no toca nada)
#   SECO_MAC=1 bash banco_real.sh …              imprime la orden y no la lanza
set -u
ORD=${1:-}; LABEL=${2:-}
AQUI=$(cd "$(dirname "$0")" && pwd)
B=${BANCO_REAL_DIR:-/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-real-llm-2026-12-18/banco_real_20261221}
K=g1_sesiones/20261221_banco                          # en gpuedge, relativo a ~
PY=/usr/bin/python3
SCP="scp -q -o ConnectTimeout=8 -o BatchMode=yes"
[ -n "$ORD" ] || { sed -n 2,23p "$0"; exit 2; }
case "$ORD" in seco|juzga) ;; *)
  [ -n "$LABEL" ] || { echo "PARAR: falta LABEL"; exit 2; }
  case "$LABEL" in BR_[0-9][0-9]|BR_[0-9][0-9]_R) ;; *) echo "PARAR: LABEL es BR_01…BR_05 (o BR_0N_R, la única repetición)"; exit 2;; esac;;
esac
mkdir -p "$B" || exit 3
corre() {   # corre FICHERO_DE_SALIDA orden…  : la orden, con su salida en pantalla y en el fichero
  local f=$1; shift
  if [ "${SECO_MAC:-0}" = "1" ]; then echo "SECO_MAC> $* > $f"; return 0; fi
  { echo "--- $(date '+%Y-%m-%d %H:%M:%S %Z') · $*"; "$@" 2>&1; echo "rc=$?"; } | tee -a "$f"
}
ident() {   # el id de la parada, del estado.json copiado al Mac
  $PY -I -B -c 'import json,sys; print(json.load(open(sys.argv[1]))["id"])' "$B/canal/$LABEL/estado.json" 2>/dev/null \
    || { echo "PARAR: no hay estado.json de $LABEL en el Mac: primero «trae ${LABEL}»" >&2; return 3; }
}
case "$ORD" in
seco)
  corre "$B/BR_SECO.seco.txt" ssh gpuedge "SECO=1 bash ~/$K/g1_paso.sh arranca BR_SECO < /dev/null"
  corre "$B/BR_SECO.seco_ls.txt" ssh gpuedge "ls -d ~/$K/canal/BR_SECO";;
arranca)
  X=${3:-}; Y=${4:-}; YAW=${5:-}
  if [ -n "$X" ]; then
    corre "$B/$LABEL.arranca.txt" ssh -t gpuedge "bash ~/$K/g1_paso.sh arranca $LABEL $X $Y $YAW"
  else
    corre "$B/$LABEL.arranca.txt" ssh -t gpuedge "bash ~/$K/g1_paso.sh arranca $LABEL"
  fi;;
mira)
  corre "$B/$LABEL.mira.txt" ssh gpuedge "bash ~/$K/g1_paso.sh mira $LABEL < /dev/null";;
trae)
  mkdir -p "$B/canal/$LABEL"
  corre "$B/$LABEL.trae.txt" $SCP "gpuedge:$K/canal/$LABEL/estado.json" "gpuedge:$K/canal/$LABEL/latido.json" "$B/canal/$LABEL/";;
relee)
  mkdir -p "$B/canal/$LABEL"
  corre "$B/$LABEL.relee.txt" $SCP "gpuedge:$K/canal/$LABEL/latido.json" "$B/canal/$LABEL/latido.json";;
latidos)
  N=${3:-14}; mkdir -p "$B/latidos/$LABEL"
  i=1
  while [ "$i" -le "$N" ]; do
    n=$(printf '%02d' "$i")
    corre "$B/$LABEL.latidos.txt" $SCP "gpuedge:$K/canal/$LABEL/latido.json" "$B/latidos/$LABEL/latido_$n.json"
    i=$((i + 1))
    if [ "$i" -le "$N" ] && [ "${SECO_MAC:-0}" != "1" ]; then sleep 60; fi
  done;;
cruza)
  ID=$(ident) || exit 3
  corre "$B/$LABEL.cruza.txt" ssh -t gpuedge "bash ~/$K/g1_paso.sh decide $LABEL '$ID' cross";;
aborta)
  ID=$(ident) || exit 3
  corre "$B/$LABEL.aborta.txt" ssh gpuedge "bash ~/$K/g1_paso.sh decide $LABEL '$ID' abort < /dev/null";;
tarde)
  ID=$(ident) || exit 3
  corre "$B/$LABEL.tarde.txt" ssh -t gpuedge "bash ~/$K/g1_paso.sh decide $LABEL '$ID' cross"
  corre "$B/$LABEL.tarde_ls.txt" ssh gpuedge "ls ~/$K/canal/$LABEL";;
ids)
  ID=$(ident) || exit 3
  corre "$B/$LABEL.ids_paso.txt" ssh gpuedge "bash ~/$K/g1_paso.sh decide $LABEL '${ID}_OTRA' cross < /dev/null"
  for q in cross_otra_id cross_sin_id; do
    corre "$B/$LABEL.ids_$q.txt" ssh gpuedge "BANCO_SAL=\$HOME/$K bash ~/$K/banco_decide.sh $LABEL $q"
    [ "${SECO_MAC:-0}" = "1" ] || sleep 10
    corre "$B/$LABEL.ids_${q}_mira.txt" ssh gpuedge "bash ~/$K/g1_paso.sh mira $LABEL < /dev/null"
  done;;
fin)
  mkdir -p "$B/canal/$LABEL"
  for f in run.json acuse.json fin.json latido.json; do
    corre "$B/$LABEL.fin.txt" $SCP "gpuedge:$K/canal/$LABEL/$f" "$B/canal/$LABEL/$f"
  done
  corre "$B/$LABEL.mira_fin.txt" ssh gpuedge "ls ~/$K/canal/$LABEL; bash ~/$K/g1_paso.sh mira $LABEL < /dev/null; tail -n 3 ~/$K/RUNS_G1_LLM.tsv";;
personas)
  shift 2
  [ "${SECO_MAC:-0}" = "1" ] && { echo "SECO_MAC> personas $LABEL $*"; exit 0; }
  $PY -I -B - "$B/PERSONAS.json" "$LABEL" "$@" <<'PY'
import json, os, sys, time
ruta, label, kv = sys.argv[1], sys.argv[2], sys.argv[3:]
d = json.load(open(ruta)) if os.path.exists(ruta) else {}
if label in d:
    sys.exit("PARAR: %s ya tiene respuesta de las personas: no se pisa (si hay que corregirla, a mano y diciéndolo)" % label)
e = {"hora": time.strftime("%Y-%m-%d %H:%M:%S %Z")}
for x in kv:
    k, _, v = x.partition("=")
    if k not in ("cruzo", "se_movio", "quien", "nota") or not v:
        sys.exit("PARAR: %r no es cruzo=si|no, se_movio=si|no, quien=…, nota=…" % x)
    if k in ("cruzo", "se_movio") and v not in ("si", "no"):
        sys.exit("PARAR: %s es si o no" % k)
    e[k] = v
if "cruzo" not in e or "se_movio" not in e:
    sys.exit("PARAR: hacen falta cruzo= y se_movio=")
d[label] = e
tmp = ruta + ".tmp"
json.dump(d, open(tmp, "w"), ensure_ascii=False, indent=1); os.replace(tmp, ruta)
print("apuntado %s: %s" % (label, e))
PY
  ;;
juzga)
  $PY -B -E "$AQUI/banco_real_juzga.py" "$B";;
*) sed -n 2,23p "$0"; exit 2;;
esac
