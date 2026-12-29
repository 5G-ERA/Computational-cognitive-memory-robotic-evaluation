#!/usr/bin/env bash
# F41 desde el Mac: abre el tunel del canal (Mac:18300 -> gpuedge:18300 -> gpt-oss-120b en la A6000), lee la clave de
# gpuedge sin imprimirla, lanza corre_F41.py con los argumentos dados y cierra el tunel. Mismo patron que
# F31_extraccion_exploratoria/explora_mac.sh. LLAMA AL MODELO: solo con el si de Adrian en el momento.
#   ./corre_mac.sh genera --real      (1 llamada, modelo limpio)
#   ./corre_mac.sh corre --real       (42 llamadas; se puede reanudar)
set -uo pipefail
R=/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03
F41="$R/F41_procesado_comparativo"
cd "$R"
LOG="$F41/corre_$(date +%Y%m%d_%H%M%S).log"
if lsof -nP -iTCP:18300 -sTCP:LISTEN >/dev/null 2>&1; then echo "el puerto 18300 del Mac ya esta ocupado" | tee -a "$LOG"; exit 4; fi
TUNEL_SPEC=$(grep -o -- '-L [^ ]*' F19_ensayo_2/D2/lanza_real_mac.sh | head -1)
[ -n "$TUNEL_SPEC" ] || { echo "sin especificacion de tunel" | tee -a "$LOG"; exit 5; }
# shellcheck disable=SC2086
ssh -f -N -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 $TUNEL_SPEC gpuedge || { echo "sin tunel" | tee -a "$LOG"; exit 5; }
TUNEL=$(pgrep -f "ssh -f -N -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 $TUNEL_SPEC gpuedge" | head -1)
trap '[ -n "${TUNEL:-}" ] && kill "$TUNEL" 2>/dev/null' EXIT
EXP2_GPTOSS_CLAVE="$(ssh gpuedge 'cat /home/ros/.config/exp2/gptoss_clave')"; export EXP2_GPTOSS_CLAVE
[ -n "$EXP2_GPTOSS_CLAVE" ] || { echo "sin clave" | tee -a "$LOG"; exit 2; }
echo "inicio $(date '+%Y-%m-%d %H:%M:%S %Z') · corre_F41.py $*" | tee -a "$LOG"
cd "$F41"
nice -n 15 /usr/bin/python3 -B ${F41_GUION:-corre_F41.py} "$@" 2>&1 | grep -v -i bearer | tee -a "$LOG"
echo "fin $(date '+%Y-%m-%d %H:%M:%S %Z') rc=${PIPESTATUS[0]}" | tee -a "$LOG"
