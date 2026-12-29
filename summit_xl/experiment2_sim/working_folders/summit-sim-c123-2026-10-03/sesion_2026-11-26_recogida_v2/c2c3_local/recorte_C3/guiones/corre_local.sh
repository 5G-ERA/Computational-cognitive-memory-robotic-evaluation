#!/usr/bin/env bash
# C2/C3 con gpt-oss-120b LOCAL (A6000 de la universidad) desde el Mac · 26-nov-2026 (decisión de Adrián, 21:55).
# Mismo patrón que F41_procesado_comparativo/corre_mac.sh (16-nov) y F19_ensayo_2/D2/lanza_real_mac.sh (21-oct): abre el
# túnel Mac:18300 → gpuedge:18300 (servicio exp2-gptoss-tunel de gpuedge) → A6000:8086, lee la clave de gpuedge SIN
# imprimirla, lanza UNA orden y cierra el túnel (por su PID). LLAMA AL MODELO (sonda, llama, tanda2): sólo con el sí de
# Adrián, apuntado en el fichero de --autorizacion.
#   corre_local.sh salud                                   (sin clave: GET /health; con clave: GET /v1/models; no genera)
#   corre_local.sh sonda  CONFIG SHA AUTORIZACION SALIDA                          (1 llamada; antes, /props del arnés)
#   corre_local.sh llama  COND PREP SALIDA CONFIG SHA AUTORIZACION                (5 llamadas)
#   corre_local.sh tanda2 COND PREP ESCALERA SALIDA CONFIG SHA AUTORIZACION       (5 llamadas nuevas, E1)
# COPIA del 27-nov-2026 para la escalera NUEVA de C3 con la regla A (región recortada al mapa; autorización de Adrián de
# las 11:23). Cambia respecto a c2c3_local/guiones/corre_local.sh: (1) guiones y logs en recorte_C3/; (2) sólo C3;
# (3) LLM_SEMILLA_BASE_C3=2026112790 en el entorno de todo lo que lanza (semillas nuevas: E0 …791–795, E1 …796–800).
set -uo pipefail
R=/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03
LLM="$R/sesion_2026-11-25_fases_4_a_13/llm"
ESC="$R/sesion_2026-11-25_fases_4_a_13/escalera/escalera.py"
G="$R/sesion_2026-11-26_recogida_v2/c2c3_local/recorte_C3/guiones"
LOGD="$R/sesion_2026-11-26_recogida_v2/c2c3_local/recorte_C3/logs"; mkdir -p "$LOGD"
export LLM_SEMILLA_BASE_C3=2026112790
ORDEN=${1:-}; shift || true
case "$ORDEN" in llama|tanda2) [ "${1:-}" = "C3" ] || { echo "esta copia es sólo para C3"; exit 2; } ;; esac
LOG="$LOGD/corre_local_${ORDEN}_$(date +%Y%m%d_%H%M%S).log"
case "$ORDEN" in
  salud) [ $# -eq 0 ] || { echo "uso: $0 salud"; exit 2; } ;;
  sonda) [ $# -eq 4 ] || { echo "uso: $0 sonda CONFIG SHA AUTORIZACION SALIDA"; exit 2; } ;;
  llama) [ $# -eq 6 ] || { echo "uso: $0 llama COND PREP SALIDA CONFIG SHA AUTORIZACION"; exit 2; } ;;
  tanda2) [ $# -eq 7 ] || { echo "uso: $0 tanda2 COND PREP ESCALERA SALIDA CONFIG SHA AUTORIZACION"; exit 2; } ;;
  *) echo "uso: $0 salud|sonda|llama|tanda2 …"; exit 2 ;;
esac
# SÓLO PRUEBAS EN SECO (prueba_ordenes_seco.py): con CORRE_LOCAL_SECO=DIR_RESPUESTAS (y, para la sonda, un sobre
# CORRE_LOCAL_SECO_CUERPO) no se abre túnel ni se lee la clave y todo va en --modo seco, que corrida.json apunta como
# «seco»: el acta de la fase 8 exige «real», así que una corrida así no puede pasar por buena.
if [ -n "${CORRE_LOCAL_SECO:-}" ]; then
  echo "SECO (sin túnel, sin clave, sin modelo) · $(date '+%Y-%m-%d %H:%M:%S %Z') · $ORDEN $*" | tee -a "$LOG"
  case "$ORDEN" in
    salud) echo "salud no existe en seco"; exit 2 ;;
    sonda) /usr/bin/python3 -B "$G/sonda_local.py" --config "$1" --salida "$4" --modo seco --cuerpo "$CORRE_LOCAL_SECO_CUERPO" \
             --mensajes "$R/sesion_2026-11-26_recogida_v2/c2_preparado/sonda/mensajes_sonda.json"; exit $? ;;
    llama) /usr/bin/python3 -B "$LLM/corre_llm.py" llama --cond "$1" --prep "$2" --salida "$3" --modo seco \
             --respuestas "$CORRE_LOCAL_SECO"; exit $? ;;
    tanda2) /usr/bin/python3 -B "$ESC" llm-tanda2 --cond "$1" --prep "$2" --escalera "$3" --salida "$4" --modo seco \
             --respuestas "$CORRE_LOCAL_SECO"; exit $? ;;
  esac
fi
if lsof -nP -iTCP:18300 -sTCP:LISTEN >/dev/null 2>&1; then echo "el puerto 18300 del Mac ya está ocupado" | tee -a "$LOG"; exit 4; fi
ssh -N -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 -L 127.0.0.1:18300:127.0.0.1:18300 gpuedge &
TUNEL=$!
trap 'kill "$TUNEL" 2>/dev/null' EXIT
for _ in $(seq 60); do lsof -nP -iTCP:18300 -sTCP:LISTEN >/dev/null 2>&1 && break; kill -0 "$TUNEL" 2>/dev/null || break; sleep 0.5; done
lsof -nP -iTCP:18300 -sTCP:LISTEN >/dev/null 2>&1 || { echo "sin túnel" | tee -a "$LOG"; exit 5; }
EXP2_GPTOSS_CLAVE="$(ssh gpuedge 'cat /home/ros/.config/exp2/gptoss_clave')"; export EXP2_GPTOSS_CLAVE
[ -n "$EXP2_GPTOSS_CLAVE" ] || { echo "sin clave" | tee -a "$LOG"; exit 2; }
echo "inicio $(date '+%Y-%m-%d %H:%M:%S %Z') · $ORDEN $*" | tee -a "$LOG"
case "$ORDEN" in
  salud)
    curl -s -m 10 -o /dev/null -w "GET /health → %{http_code}\n" http://127.0.0.1:18300/health | tee -a "$LOG"
    curl -s -m 10 -H @<(printf 'Authorization: Bearer %s\n' "$EXP2_GPTOSS_CLAVE") http://127.0.0.1:18300/v1/models \
      | /usr/bin/python3 -c 'import json,sys; d=json.load(sys.stdin); [print("GET /v1/models →", m.get("id"), {k: m.get("meta", {}).get(k) for k in ("n_ctx", "n_params", "size", "ftype")}) for m in d.get("data", [])]' \
      | tee -a "$LOG"; rc=${PIPESTATUS[0]} ;;
  sonda)
    nice -n 15 /usr/bin/python3 -B "$G/sonda_local.py" --config "$1" --sha256-config "$2" --autorizacion "$3" --salida "$4" \
      --mensajes "$R/sesion_2026-11-26_recogida_v2/c2_preparado/sonda/mensajes_sonda.json" --modo real 2>&1 \
      | grep -v -i bearer | tee -a "$LOG"; rc=${PIPESTATUS[0]} ;;
  llama)
    nice -n 15 /usr/bin/python3 -B "$LLM/corre_llm.py" llama --cond "$1" --prep "$2" --salida "$3" --modo real \
      --config "$4" --sha256-config "$5" --autorizacion "$6" 2>&1 | grep -v -i bearer | tee -a "$LOG"; rc=${PIPESTATUS[0]} ;;
  tanda2)
    nice -n 15 /usr/bin/python3 -B "$ESC" llm-tanda2 --cond "$1" --prep "$2" --escalera "$3" --salida "$4" --modo real \
      --config "$5" --sha256-config "$6" --autorizacion "$7" 2>&1 | grep -v -i bearer | tee -a "$LOG"; rc=${PIPESTATUS[0]} ;;
esac
echo "fin $(date '+%Y-%m-%d %H:%M:%S %Z') rc=$rc" | tee -a "$LOG"
exit "$rc"
