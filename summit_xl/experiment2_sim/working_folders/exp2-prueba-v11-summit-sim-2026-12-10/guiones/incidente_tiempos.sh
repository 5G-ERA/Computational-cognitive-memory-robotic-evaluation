#!/bin/bash
# Sólo metadatos (nombres y horas de fichero): qué ensayos tenía abierto cada banco alrededor del incidente. Sin contenido.
# bash incidente_tiempos.sh PREFIJO_BANCO N
P=$1; N=$2; cd $(dirname $0)/..
date '+ahora %T'
for k in $(seq 1 $N); do
  C=${P}_$k/corridas
  echo "--- ${P}_$k"
  for f in $(ls -t $C/*.arranque.txt 2>/dev/null | head -4); do
    n=$(basename $f .arranque.txt); a=$(stat -c %y $f | cut -c12-19); j="-"; [ -e $C/$n.jsonl ] && j=$(stat -c %y $C/$n.jsonl | cut -c12-19); s=0; [ -s $C/$n.jsonl ] && s=1
    echo "  $n arranque.txt $a · jsonl $j (con datos $s)"
  done
done
