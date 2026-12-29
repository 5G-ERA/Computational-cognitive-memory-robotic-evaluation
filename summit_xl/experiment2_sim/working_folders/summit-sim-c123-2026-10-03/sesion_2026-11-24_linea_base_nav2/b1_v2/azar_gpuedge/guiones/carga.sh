#!/bin/bash
# Encargo «azar_gpuedge»: muestrea la carga de gpuedge cada 10 s mientras haya algún corre_az.sh vivo de la condición.
#   bash carga.sh COND   -> azg_guiones/carga_COND.txt  (hora, loadavg 1 min, % CPU ocupada de toda la máquina)
COND=$1; O=$HOME/summit_sesiones/prep_20261124_ajuste/azg_guiones/carga_$COND.txt
lee() { awk '/^cpu /{print $2+$3+$4+$6+$7+$8, $5}' /proc/stat; }
read b0 i0 < <(lee); sleep 3
while pgrep -u $(id -u) -f "corre_az.sh $COND " > /dev/null; do
  sleep 10; read b1 i1 < <(lee)
  echo "$(date '+%T') $(cut -d' ' -f1 /proc/loadavg) $(awk -v b=$((b1-b0)) -v i=$((i1-i0)) 'BEGIN{printf "%.1f", 100*b/(b+i)}')" >> $O
  b0=$b1; i0=$i1
done
