#!/bin/bash
# Ronda 2, parte C · trae al Mac lo que hace falta para clasificar y comparar, con un manifiesto hecho en gpuedge y comprobado aquí
# (ADENDA_PRUEBA_R2.md 1, por REVISION_RONDA2_C.md L5). Se corre después del paso 4. No pisa nada: si ya existe la carpeta, se para.
# Uso (en el Mac): trae_resultados.sh
H=/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda2-2026-12-01/prueba
D=$H/resultados/gpuedge
[ -e "$D" ] && { echo "PARAR: ya existe $D: no se pisa"; exit 1; }
ssh -n -o ConnectTimeout=15 gpuedge 'cd ~/exp2_g1_ronda2_prueba && test -s salidas/ronda2/ensayos.jsonl && { find salidas/ronda2 ejecucion/salidas -type f | sort | xargs sha256sum > MANIFIESTO_RESULTADOS.txt; } && echo "manifiesto en gpuedge: $(wc -l < MANIFIESTO_RESULTADOS.txt) ficheros"' || { echo "PARAR: no se pudo hacer el manifiesto en gpuedge"; exit 2; }
mkdir -p "$D" || exit 3
ssh -n gpuedge 'cd ~/exp2_g1_ronda2_prueba && tar cf - MANIFIESTO_RESULTADOS.txt salidas/ronda2 ejecucion/salidas' | tar xf - -C "$D" || { echo "PARAR: la copia falló"; exit 4; }
( cd "$D" && shasum -a 256 -c MANIFIESTO_RESULTADOS.txt > ../COMPROBACION_TRAIDOS.txt 2>&1 ); rc=$?
echo "comprobación en el Mac: rc=$rc · $(grep -c ': OK$' "$H/resultados/COMPROBACION_TRAIDOS.txt") OK · $(grep -vc ': OK$' "$H/resultados/COMPROBACION_TRAIDOS.txt") distintos"
[ $rc -eq 0 ] || { echo "PARAR: lo traído no casa con el manifiesto de gpuedge"; exit 5; }
chmod -R a-w "$D"
echo "traído a $D, en sólo lectura · manifiesto $(shasum -a 256 "$D/MANIFIESTO_RESULTADOS.txt" | cut -c1-16)…"
