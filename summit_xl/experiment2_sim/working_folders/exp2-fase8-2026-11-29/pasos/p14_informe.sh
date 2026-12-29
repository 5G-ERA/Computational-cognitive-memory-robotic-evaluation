date '+%F %T %Z'
nice -n 15 $PY -I -B $RT/informe_fase8.py --acta $ACTA --acta-sha $SHA --congelado $RT/congelado.json \
  --filas $F8/filas_gpuedge.jsonl --filas $F8/filas_a6000.jsonl --evaluacion-131 $AP/EVALUACION_131.json --salida $F8/INFORME_FASE8.json
echo "== rc de informe_fase8: $?"
date '+%F %T %Z'
