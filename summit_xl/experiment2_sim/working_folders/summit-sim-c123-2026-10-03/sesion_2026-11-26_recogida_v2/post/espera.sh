#!/bin/bash
# sale con 0 cuando los dos bucles han escrito fin o PARA; si no, a los $1 segundos con 1
t0=$(date +%s)
while true; do
  g=$(ssh -n gpuedge 'grep -cE "\"evento\": \"(fin|PARA)\"" ~/summit_sesiones/prep_20261124_ajuste/bucle_gpuedge_RV.log' 2>/dev/null)
  a=$(ssh -n a6000-torre 'grep -cE "\"evento\": \"(fin|PARA)\"" ~/summit_banco_a6/prep_20261124_ajuste/bucle_a6000_RV.log' 2>/dev/null)
  [ "${g:-0}" -ge 1 ] && [ "${a:-0}" -ge 1 ] && { date; exit 0; }
  [ $(( $(date +%s) - t0 )) -ge $1 ] && { date; echo "g=$g a=$a"; exit 1; }
  sleep 60
done
