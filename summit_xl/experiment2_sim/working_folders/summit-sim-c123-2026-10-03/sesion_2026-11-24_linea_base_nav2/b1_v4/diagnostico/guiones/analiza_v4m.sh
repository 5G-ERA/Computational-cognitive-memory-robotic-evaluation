#!/bin/bash
# Diagnóstico b1_v4 (25-nov-2026) · analiza una TANDA de una máquina con analiza_v3.py (HOLGURA_ZONA=cruce) y resumen_v3.py
# (RESUMEN_ZONA=cruce), sin tocarlos. Copia de b1_v3/verifica/guiones/analiza_r3m.sh con d4_guiones y d4{g,a}_K.
#   bash d4_guiones/analiza_v4m.sh gpuedge|a6000 TANDA     (en prep_20261124_ajuste; en la A6000 dentro de un contenedor)
set -eu
M=$1; TANDA=$2; P=g; [ "$M" = a6000 ] && P=a
ARGS=""
for K in 1 2 3 4 5 6 7 8; do
  T=d4_guiones/tandas/${TANDA}_${M}_b$K.txt; [ -f $T ] || continue
  while read -r NOMBRE CAND LISTA; do [ -n "$NOMBRE" ] && [ -s d4${P}_$K/corridas/$NOMBRE.jsonl ] && ARGS="$ARGS d4${P}_$K:$NOMBRE"; done < $T
done
HOLGURA_ZONA=cruce python3 d4_guiones/analiza_v3.py d4_guiones/${TANDA}_$M.ana.jsonl $ARGS
RESUMEN_ZONA=cruce python3 d4_guiones/resumen_v3.py . d4_guiones/${TANDA}_$M.ana.jsonl > d4_guiones/${TANDA}_$M.resumen.txt
cat d4_guiones/${TANDA}_$M.resumen.txt
