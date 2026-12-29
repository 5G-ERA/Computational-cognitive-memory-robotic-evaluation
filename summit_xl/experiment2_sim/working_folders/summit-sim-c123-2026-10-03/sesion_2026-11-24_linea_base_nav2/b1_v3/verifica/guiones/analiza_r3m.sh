#!/bin/bash
# Revisor v3 (24-nov-2026) · analiza una TANDA de una máquina con analiza_v3.py (HOLGURA_ZONA=cruce) y resumen_v3.py
# (RESUMEN_ZONA=cruce), sin tocarlos. Copia de b1_v3/confirmacion/guiones/analiza_v3c.sh con r3_guiones y r3{g,a}_K.
#   bash r3_guiones/analiza_r3m.sh gpuedge|a6000 TANDA     (en prep_20261124_ajuste; en la A6000 dentro de un contenedor)
set -eu
M=$1; TANDA=$2; P=g; [ "$M" = a6000 ] && P=a
ARGS=""
for K in 1 2 3 4 5 6 7 8; do
  T=r3_guiones/tandas/${TANDA}_${M}_b$K.txt; [ -f $T ] || continue
  while read -r NOMBRE CAND LISTA; do [ -n "$NOMBRE" ] && [ -s r3${P}_$K/corridas/$NOMBRE.jsonl ] && ARGS="$ARGS r3${P}_$K:$NOMBRE"; done < $T
done
HOLGURA_ZONA=cruce python3 r3_guiones/analiza_v3.py r3_guiones/${TANDA}_$M.ana.jsonl $ARGS
RESUMEN_ZONA=cruce python3 r3_guiones/resumen_v3.py . r3_guiones/${TANDA}_$M.ana.jsonl > r3_guiones/${TANDA}_$M.resumen.txt
cat r3_guiones/${TANDA}_$M.resumen.txt
