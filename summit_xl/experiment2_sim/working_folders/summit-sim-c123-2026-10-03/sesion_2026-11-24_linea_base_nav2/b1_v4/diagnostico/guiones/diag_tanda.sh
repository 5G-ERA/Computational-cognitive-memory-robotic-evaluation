#!/bin/bash
# Diagnóstico b1_v4 (25-nov-2026) · diag_v4.py sobre una TANDA de una máquina (en prep_20261124_ajuste).
#   FIGURAS=d4_guiones/fig_TANDA bash d4_guiones/diag_tanda.sh gpuedge|a6000 TANDA
set -eu
M=$1; TANDA=$2; P=g; [ "$M" = a6000 ] && P=a
ARGS=""
for K in 1 2 3 4 5 6 7 8; do
  T=d4_guiones/tandas/${TANDA}_${M}_b$K.txt; [ -f $T ] || continue
  while read -r NOMBRE CAND LISTA; do [ -n "$NOMBRE" ] && [ -s d4${P}_$K/corridas/$NOMBRE.jsonl ] && ARGS="$ARGS d4${P}_$K:$NOMBRE"; done < $T
done
python3 d4_guiones/diag_v4.py d4_guiones/${TANDA}_$M.diag.jsonl $ARGS
