#!/usr/bin/env bash
# C2 o C3 en REAL desde el Mac con gpt-oss-120b (A6000) · 25-nov-2026 · NO SE HA EJECUTADO.
# LLAMA AL MODELO: sólo con el sí de Adrián en el momento, con él delante, y con la A6000 libre (tablón).
# Mismo patrón que F41_procesado_comparativo/corre_mac.sh: abre el túnel Mac:18300 → gpuedge:18300 → servidor de la
# A6000, lee la clave de gpuedge sin imprimirla, lanza UNA condición (5 llamadas) y cierra el túnel.
#   ./corre_mac_llm.sh C2 PREP_C2 CORRIDA_C2 CONFIG SHA256_CONFIG AUTORIZACION.txt
#   ./corre_mac_llm.sh C3 PREP_C3 CORRIDA_C3 CONFIG SHA256_CONFIG AUTORIZACION.txt     (otra invocación, otra sesión)
# Después, sin modelo:  corre_llm.py valida / consenso / controles  --cond X --prep PREP --corrida CORRIDA
set -uo pipefail
[ $# -eq 6 ] || { echo "uso: $0 C2|C3 PREP CORRIDA CONFIG SHA256_CONFIG AUTORIZACION"; exit 2; }
COND=$1; PREP=$2; CORR=$3; CFG=$4; SHA=$5; AUT=$6
R=/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03
LLM="$R/sesion_2026-11-25_fases_4_a_13/llm"
LOG="$LLM/corre_${COND}_$(date +%Y%m%d_%H%M%S).log"
if lsof -nP -iTCP:18300 -sTCP:LISTEN >/dev/null 2>&1; then echo "el puerto 18300 del Mac ya está ocupado" | tee -a "$LOG"; exit 4; fi
TUNEL_SPEC=$(grep -o -- '-L [^ ]*' "$R/F19_ensayo_2/D2/lanza_real_mac.sh" | head -1)
[ -n "$TUNEL_SPEC" ] || { echo "sin especificación de túnel" | tee -a "$LOG"; exit 5; }
# shellcheck disable=SC2086
ssh -f -N -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 $TUNEL_SPEC gpuedge || { echo "sin túnel" | tee -a "$LOG"; exit 5; }
TUNEL=$(pgrep -f "ssh -f -N -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 $TUNEL_SPEC gpuedge" | head -1)
trap '[ -n "${TUNEL:-}" ] && kill "$TUNEL" 2>/dev/null' EXIT
EXP2_GPTOSS_CLAVE="$(ssh gpuedge 'cat /home/ros/.config/exp2/gptoss_clave')"; export EXP2_GPTOSS_CLAVE
[ -n "$EXP2_GPTOSS_CLAVE" ] || { echo "sin clave" | tee -a "$LOG"; exit 2; }
echo "inicio $(date '+%Y-%m-%d %H:%M:%S %Z') · $COND" | tee -a "$LOG"
nice -n 15 /usr/bin/python3 -B "$LLM/corre_llm.py" llama --cond "$COND" --prep "$PREP" --salida "$CORR" --modo real \
  --config "$CFG" --sha256-config "$SHA" --autorizacion "$AUT" 2>&1 | grep -v -i bearer | tee -a "$LOG"
echo "fin $(date '+%Y-%m-%d %H:%M:%S %Z') rc=${PIPESTATUS[0]}" | tee -a "$LOG"
