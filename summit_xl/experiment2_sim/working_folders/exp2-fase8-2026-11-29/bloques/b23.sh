nice -n 15 $PY -B $RT/analiza_runtime.py $F8/filas_gpuedge.jsonl --congelado=$RT/congelado.json --acta=$ACTA \
  --acta-sha=$SHA --manifiesto=$MAN --maquina=gpuedge
nice -n 15 $PY -B $RT/analiza_runtime.py $F8/filas_a6000.jsonl --congelado=$RT/congelado.json --acta=$ACTA \
  --acta-sha=$SHA --manifiesto=$MAN --maquina=a6000
