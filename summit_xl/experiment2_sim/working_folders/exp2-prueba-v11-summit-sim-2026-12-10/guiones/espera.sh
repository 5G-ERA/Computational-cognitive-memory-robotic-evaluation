#!/bin/bash
# espera a que las dos máquinas tengan >= N lotes terminados (o PARA / fin)
N=$1
while true; do
  g=$(ssh -o ConnectTimeout=8 gpuedge 'python3 ~/summit_sesiones/20261210_prueba_v11/progreso.py ~/summit_sesiones/20261210_prueba_v11/bucle_PA11_a.out' 2>/dev/null)
  a=$(ssh -o ConnectTimeout=8 a6000-torre 'python3 ~/summit_banco_a6/20261210_prueba_v11/progreso.py ~/summit_banco_a6/20261210_prueba_v11/bucle_PA11_a.out' 2>/dev/null)
  ok=$(python3 -c "
import json,sys
try:
    g=json.loads(sys.argv[1]); a=json.loads(sys.argv[2])
    print(int((g['terminados']>=$N or g['fin'] or g['PARA']) and (a['terminados']>=$N or a['fin'] or a['PARA'])))
except Exception: print(0)" "$g" "$a")
  [ "$ok" = 1 ] && { echo "gpuedge $g"; echo "a6000   $a"; date '+%H:%M:%S %Z'; exit 0; }
  sleep 120
done
