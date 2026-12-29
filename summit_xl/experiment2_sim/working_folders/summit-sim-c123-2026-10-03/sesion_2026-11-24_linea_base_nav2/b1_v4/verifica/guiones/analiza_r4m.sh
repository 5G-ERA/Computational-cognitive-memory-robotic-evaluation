#!/bin/bash
# Revisor B1 v4 (25-nov-2026) · copia de b1_v4/confirmacion/guiones/analiza_v4c.sh SIN sitio/segunda, con r4_guiones y
# r4{g,a}_K: analiza_v3.py (HOLGURA_ZONA=cruce) y resumen_v3.py sin tocar, para comparar con mi análisis propio.
#   bash r4_guiones/analiza_r4m.sh gpuedge|a6000 TANDA     (en prep_20261124_ajuste; en la A6000 dentro de un contenedor)
set -eu
M=$1; TANDA=$2; P=g; [ "$M" = a6000 ] && P=a
ARGS=""
for K in 1 2 3 4 5 6 7 8; do
  T=r4_guiones/tandas/${TANDA}_${M}_b$K.txt; [ -f $T ] || continue
  while read -r NOMBRE CAND LISTA; do [ -n "$NOMBRE" ] && [ -s r4${P}_$K/corridas/$NOMBRE.jsonl ] && ARGS="$ARGS r4${P}_$K:$NOMBRE"; done < $T
done
HOLGURA_ZONA=cruce python3 r4_guiones/analiza_v3.py r4_guiones/${TANDA}_$M.ana.jsonl $ARGS
RESUMEN_ZONA=cruce python3 r4_guiones/resumen_v3.py . r4_guiones/${TANDA}_$M.ana.jsonl > r4_guiones/${TANDA}_$M.resumen.txt
cat r4_guiones/${TANDA}_$M.resumen.txt
