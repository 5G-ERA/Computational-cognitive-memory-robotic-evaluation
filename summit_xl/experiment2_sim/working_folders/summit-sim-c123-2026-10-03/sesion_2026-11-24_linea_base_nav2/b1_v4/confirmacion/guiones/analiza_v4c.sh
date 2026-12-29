#!/bin/bash
# Confirmación B1 v4 (25-nov-2026) · copia de b1_v3/confirmacion/guiones/analiza_v3c.sh (sha ee9befe9…55b7) con
# analiza_v3.py (HOLGURA_ZONA=cruce) y resumen_v3.py sin tocar; cambia sitio_choque.py por sitio_v4.py (sólo la base de k)
# y añade segunda_v4.py (segunda estrechez, informativo). Analiza todos los trabajos de una TANDA (C4c, C4r, C4s) de una
# máquina. Se corre en prep_20261124_ajuste de cada máquina (en la A6000, dentro de un contenedor con MUNDO_B1).
#   bash v2_guiones/analiza_v4c.sh gpuedge|a6000 TANDA
set -eu
M=$1; TANDA=$2; P=g; [ "$M" = a6000 ] && P=a
ARGS=""
for K in 1 2 3 4 5 6 7 8; do
  T=v2_guiones/tandas/${TANDA}_${M}_b$K.txt; [ -f $T ] || continue
  while read -r NOMBRE CAND LISTA; do [ -n "$NOMBRE" ] && [ -s v2${P}_$K/corridas/$NOMBRE.jsonl ] && ARGS="$ARGS v2${P}_$K:$NOMBRE"; done < $T
done
HOLGURA_ZONA=cruce python3 v2_guiones/analiza_v3.py v2_guiones/${TANDA}_$M.ana.jsonl $ARGS
RESUMEN_ZONA=cruce python3 v2_guiones/resumen_v3.py . v2_guiones/${TANDA}_$M.ana.jsonl > v2_guiones/${TANDA}_$M.resumen.txt
python3 v2_guiones/sitio_v4.py v2_guiones/${TANDA}_$M.ana.jsonl . > v2_guiones/${TANDA}_$M.sitios.jsonl
python3 v2_guiones/segunda_v4.py v2_guiones/${TANDA}_$M.ana.jsonl . > v2_guiones/${TANDA}_$M.segunda.jsonl
cat v2_guiones/${TANDA}_$M.resumen.txt
echo "sitios (choques y holguras < 1 cm): $(wc -l < v2_guiones/${TANDA}_$M.sitios.jsonl) · segunda estrechez: $(($(wc -l < v2_guiones/${TANDA}_$M.segunda.jsonl) - 1)) ensayos"
