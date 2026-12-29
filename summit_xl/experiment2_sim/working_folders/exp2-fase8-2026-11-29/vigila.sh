#!/bin/bash
# Vigila los dos bucles de la fase 8 DESDE EL MAC. Sólo lee. Sale cuando:
#   0 · los dos han dicho «fin»            2 · hay un PARA nuevo (gpuedge > 0 o A6000 > 1, que ya traía uno)
#   3 · hay un lote sustituido             1 · se llega a la hora límite            4 · seis lecturas seguidas fallidas
D=/Users/adrianlendinezibanez/Documents/_agentes/exp2-fase8-2026-11-29
LIM=${1:?hora límite en segundos de época}; PASO=${2:-120}; fallos=0
while :; do
  l=$(ssh -n -o ConnectTimeout=20 -o BatchMode=yes gpuedge 'bash /tmp/f8_vig.sh' 2>/dev/null | grep '^G_fin=')
  echo "$(date '+%T %Z') · ${l:-(sin lectura)}" >> "$D/salidas/vigila.log"
  if [ -n "$l" ]; then
    fallos=0
    eval "$(echo "$l" | tr ' ' '\n' | grep -E '^[GA]_[a-z]+=[0-9x]+$')"
    if [ "$G_para" != 0 ] || { [ "$A_para" != x ] && [ "$A_para" -gt 1 ]; }; then echo "PARA nuevo: $l"; exit 2; fi
    if [ "$G_sust" != 0 ] || { [ "$A_sust" != x ] && [ "$A_sust" != 0 ]; }; then echo "lote sustituido: $l"; exit 3; fi
    if [ "$G_fin" = 1 ] && [ "$A_fin" = 1 ]; then echo "los dos bucles han dicho fin: $l"; exit 0; fi
  else
    fallos=$((fallos + 1)); [ $fallos -ge 6 ] && { echo "seis lecturas seguidas fallidas"; exit 4; }
  fi
  [ "$(date +%s)" -ge "$LIM" ] && { echo "hora límite: ${l:-sin lectura}"; exit 1; }
  sleep "$PASO"
done
