#!/bin/bash
# bash cuenta_zona.sh B  → etiqueta (si falta) los bloques 1…B en las dos máquinas, los trae y cuenta la zona SIN desenlaces
set -eu
B=$1; W=~/Documents/_agentes/exp2-prueba-v11-summit-sim-2026-12-10; mkdir -p $W/salida/rc; F=""
for b in $(seq 1 $B | while read x; do printf "%02d " $x; done); do
  for m in gpuedge a6000; do
    f=PA11_${m}_L$b.rc.jsonl
    if [ ! -s $W/salida/rc/$f ]; then
      if [ $m = gpuedge ]; then H=gpuedge; R=summit_sesiones/prep_20261124_ajuste; else H=a6000-torre; R=summit_banco_a6/prep_20261124_ajuste; fi
      ssh -o ConnectTimeout=8 $H "cd ~/$R/pv_guiones && { [ -s ../pv_analisis/$f ] || bash analiza_pa.sh $m $f PA11_${m}_L$b; }" | cut -c1-150
      scp -q $H:$R/pv_analisis/$f $W/salida/rc/
    fi
    F="$F $W/salida/rc/$f"
  done
done
python3 -I -B $W/guiones/evalua_pa.py zona $B $W/salida/plan_PA11.json - $F
