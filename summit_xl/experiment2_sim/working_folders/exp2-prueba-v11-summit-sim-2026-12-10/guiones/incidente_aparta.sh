#!/bin/bash
# Aparta SIN ABRIR lo que dejó el segundo bucle (lote 25, arrancado por error el 10-dic y parado a los ~40 s) en los bancos.
# bash incidente_aparta.sh PREFIJO_BANCO N MAQUINA
P=$1; N=$2; M=$3; cd $(dirname $0)/..
for k in $(seq 1 $N); do
  B=${P}_$k; Z=$B/sustituidos/incidente_20261210_L25; n=0
  [ -f pv_guiones/colas/PA11_${M}_L25_i1_b$k.txt ] || continue
  while read -r nom resto; do
    for f in $B/corridas/$nom.jsonl $B/corridas/$nom.txt $B/corridas/$nom.arranque.txt $B/corridas/$nom.trazas $B/log/$nom $B/ros_log/$nom $B/params/ns_$nom.yaml; do
      [ -e $f ] && { mkdir -p $Z/$(basename $(dirname $f)); mv $f $Z/$(basename $(dirname $f))/; n=$((n+1)); }
    done
  done < pv_guiones/colas/PA11_${M}_L25_i1_b$k.txt
  [ -e $B/corridas/cola_PA11_${M}_L25_i1.log ] && { mkdir -p $Z/corridas; mv $B/corridas/cola_PA11_${M}_L25_i1.log $Z/corridas/; n=$((n+1)); }
  echo "$B: apartados $n"
done
mkdir -p pv_guiones/colas/incidente_20261210_L25 && mv pv_guiones/colas/PA11_${M}_L25_i1_b*.txt pv_guiones/colas/incidente_20261210_L25/ 2>/dev/null
echo "quedan con nombre de L25 en corridas: $(ls ${P}_?/corridas 2>/dev/null | grep -c "_L25_")"
