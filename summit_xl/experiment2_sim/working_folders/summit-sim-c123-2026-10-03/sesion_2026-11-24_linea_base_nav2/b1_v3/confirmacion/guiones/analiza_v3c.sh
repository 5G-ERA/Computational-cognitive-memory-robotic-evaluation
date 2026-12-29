#!/bin/bash
# Confirmación B1 v3 (24-nov-2026) · copia de confirmacion_A1/guiones/analiza_c1.sh con analiza_v3.py (HOLGURA_ZONA=cruce)
# y resumen_v3.py: analiza todos los trabajos de una TANDA (C3c, C3r, C3s, C3p) de una máquina. Se corre en
# prep_20261124_ajuste de cada máquina (en la A6000, dentro de un contenedor con MUNDO_B1).
#   bash v2_guiones/analiza_v3c.sh gpuedge|a6000 TANDA
set -eu
M=$1; TANDA=$2; P=g; [ "$M" = a6000 ] && P=a
ARGS=""
for K in 1 2 3 4 5 6 7 8; do
  T=v2_guiones/tandas/${TANDA}_${M}_b$K.txt; [ -f $T ] || continue
  while read -r NOMBRE CAND LISTA; do [ -n "$NOMBRE" ] && [ -s v2${P}_$K/corridas/$NOMBRE.jsonl ] && ARGS="$ARGS v2${P}_$K:$NOMBRE"; done < $T
done
HOLGURA_ZONA=cruce python3 v2_guiones/analiza_v3.py v2_guiones/${TANDA}_$M.ana.jsonl $ARGS
RESUMEN_ZONA=cruce python3 v2_guiones/resumen_v3.py . v2_guiones/${TANDA}_$M.ana.jsonl > v2_guiones/${TANDA}_$M.resumen.txt
python3 v2_guiones/sitio_choque.py v2_guiones/${TANDA}_$M.ana.jsonl . > v2_guiones/${TANDA}_$M.sitios.jsonl
cat v2_guiones/${TANDA}_$M.resumen.txt
echo "sitios (choques y holguras < 1 cm): $(wc -l < v2_guiones/${TANDA}_$M.sitios.jsonl)"
