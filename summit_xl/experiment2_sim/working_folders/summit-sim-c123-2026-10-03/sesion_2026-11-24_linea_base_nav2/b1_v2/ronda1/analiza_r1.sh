#!/bin/bash
# Cribado ronda 1 (B1 v2, 24-nov-2026) · analiza todos los trabajos R1 de una máquina con analiza_v2.py y resume con
# resumen_v2.py. Se corre en prep_20261124_ajuste de cada máquina (en la A6000, dentro de un contenedor con MUNDO_B1).
#   bash analiza_r1.sh gpuedge|a6000
set -eu
M=$1; P=g; [ "$M" = a6000 ] && P=a
ARGS=""
for K in 1 2 3 4 5 6 7 8; do
  T=v2_guiones/tandas/R1_${M}_b$K.txt; [ -f $T ] || continue
  while read -r NOMBRE CAND LISTA; do [ -n "$NOMBRE" ] && ARGS="$ARGS v2${P}_$K:$NOMBRE"; done < $T
done
python3 v2_guiones/analiza_v2.py v2_guiones/R1_$M.ana.jsonl $ARGS
python3 v2_guiones/resumen_v2.py . v2_guiones/R1_$M.ana.jsonl > v2_guiones/R1_$M.resumen.txt
cat v2_guiones/R1_$M.resumen.txt
