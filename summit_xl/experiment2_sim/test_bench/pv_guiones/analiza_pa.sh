#!/bin/bash
# 10-dic-2026 · Etiqueta con analiza_rc.py (copia idéntica al de la recogida) los ensayos de uno o más lotes de la prueba.
# Como analiza_maquina.sh, con los nombres tomados de los ficheros de lote. La salida de analiza_rc.py va a un .log que
# NO se imprime; aquí sólo salen recuentos y la huella.
#   bash analiza_pa.sh gpuedge|a6000 SALIDA.rc.jsonl LOTE [LOTE…]
set -eu
M=$1; OUT=$2; shift 2
case "$M" in
  gpuedge) A=$HOME/summit_sesiones/prep_20261124_ajuste; P=pvg; N=4;;
  a6000)   A=$HOME/summit_banco_a6/prep_20261124_ajuste; P=pva; N=8;;
esac
cd $A/pv_guiones; mkdir -p ../pv_analisis
[ -e ../pv_analisis/$OUT ] && { echo "ya existe $OUT"; exit 1; }
ARGS=""; falta=0; dobles=0
for L in "$@"; do
  while read -r nom resto; do
    hit=""; n=0
    for k in $(seq 1 $N); do [ -f ../${P}_$k/corridas/$nom.jsonl ] && { hit="../${P}_$k:$nom"; n=$((n+1)); }; done
    [ $n -gt 1 ] && dobles=$((dobles+1))
    [ -n "$hit" ] && ARGS="$ARGS $hit" || falta=$((falta+1))
  done < lotes/$L.txt
done
[ $dobles -eq 0 ] || { echo "hay $dobles ensayos con salida en dos bancos"; exit 1; }
MUNDO_B1=../${P}_1/mapa_fino/mapa_25mm_vano.yaml MAPA_NAV=../${P}_1/mapa_robot/rbk_2026_09_17_16_23_20.yaml \
  nice -n 10 python3 analiza_rc.py ../pv_analisis/$OUT $ARGS > ../pv_analisis/$OUT.log 2>&1 || { echo "analiza_rc.py falló: $(tail -1 ../pv_analisis/$OUT.log | cut -c1-160)"; exit 1; }
chmod a-w ../pv_analisis/$OUT
echo "$M · lotes $# · trabajos $(echo $ARGS | wc -w) · sin salida $falta · registros $(wc -l < ../pv_analisis/$OUT) · sha $(sha256sum ../pv_analisis/$OUT | cut -c1-64)"
