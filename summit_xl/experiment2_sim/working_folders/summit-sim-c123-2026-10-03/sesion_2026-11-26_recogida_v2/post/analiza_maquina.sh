#!/bin/bash
# Corre en la máquina (anfitrión). analiza_rc.py sobre TODOS los abiertos de los bancos v2 (corridas/RC_*.jsonl del banco;
# la D4 está en D4_reserva_sellada/ y no se toca). Mundo y mapa del banco 1 (como el humo).
#   bash analiza_maquina.sh gpuedge|a6000
set -eu
M=$1
case "$M" in
  gpuedge) A=$HOME/summit_sesiones/prep_20261124_ajuste; P=rvg; N=4;;
  a6000)   A=$HOME/summit_banco_a6/prep_20261124_ajuste; P=rva; N=8;;
esac
cd $A/rv_guiones; mkdir -p ../rv_analisis
ARGS=""
for k in $(seq 1 $N); do for f in ../${P}_$k/corridas/RC_*.jsonl; do ARGS="$ARGS ../${P}_$k:$(basename $f .jsonl)"; done; done
echo "trabajos: $(echo $ARGS | wc -w)"
MUNDO_B1=../${P}_1/mapa_fino/mapa_25mm_vano.yaml MAPA_NAV=../${P}_1/mapa_robot/rbk_2026_09_17_16_23_20.yaml \
  nice -n 10 python3 analiza_rc.py ../rv_analisis/rv_$M.rc.jsonl $ARGS
sha256sum ../rv_analisis/rv_$M.rc.jsonl
