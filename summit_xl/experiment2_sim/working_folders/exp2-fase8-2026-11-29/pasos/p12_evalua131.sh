date '+%F %T %Z'
nice -n 15 $PY -I -B $A/d4/evalua_131.py --acta $ACTA --acta-sha $SHA --apertura $AP \
  --motivo "Adrián, $(date '+%F %H:%M %Z'), §13.1 de la fase 8"
echo "== rc de evalua_131: $?"
date '+%F %T %Z'
test -e $AP/EVALUACION_131.json && { stat -c '%A %s bytes %n' $AP/EVALUACION_131.json; sha256sum $AP/EVALUACION_131.json; } || echo 'NO HAY EVALUACION_131.json'
