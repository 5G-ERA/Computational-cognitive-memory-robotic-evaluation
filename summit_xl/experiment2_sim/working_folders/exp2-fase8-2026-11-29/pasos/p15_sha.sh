date '+%F %T %Z'
chmod a-w $F8/filas_*.jsonl $F8/filas_*.jsonl.procedencia.json $F8/INFORME_FASE8.json
sha256sum $ACTA $RT/congelado.json $MAN $AP/EVALUACION_131.json $F8/filas_gpuedge.jsonl $F8/filas_a6000.jsonl $F8/INFORME_FASE8.json \
  $A/d4/registro_aperturas_D4.jsonl $A/DEVUELTO_F8.tar $A/devoluciones_a6000.jsonl
echo "== rc: $?"
