#!/bin/bash
# Lanza las dos llamadas de calibración de C3 para el Summit físico (23-nov-2026). La clave se lee del fichero; no se imprime.
cd "$(dirname "$(readlink -f "$0")")" || exit 1
export EXP2_GPTOSS_CLAVE="$(cat /home/ros/.config/exp2/gptoss_clave)"
[ -n "$EXP2_GPTOSS_CLAVE" ] || { echo "sin clave"; exit 2; }
echo "== calibra summit fisico inicio $(date -u '+%F %T') GMT"
nice -n 5 /usr/bin/python3 -B corre_summit_fisico.py calibra --real
echo "== calibra summit fisico fin $(date -u '+%F %T') GMT (rc=$?)"
