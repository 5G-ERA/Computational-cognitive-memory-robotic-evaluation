date '+%F %T %Z'
nice -n 15 $PY -B $A/d4/lector_d4.py congela --acta $ACTA --acta-sha $SHA \
  --salida $A/d4/EVALUACION_FINAL_CONGELADA.json --autoriza "Adrián, $(date '+%F %H:%M %Z'), fase 8" \
  --sha-d4 d8086dfb4d0d6d6b1346828fc962220a89a551d739eec70bf23d013299f22c36 \
  --b1 $A/rv_guiones/params/A1.yaml \
  --c2 $K/C2/corridas/C2_E0/politica_consenso_C2.json \
  --c25 $A/c25/congelado_E0/c25_congelado.joblib \
  --c3 $K/C3/corridas/C3_E0/politica_consenso_C3.json \
  --runtime $RT/config_runtime_p99_D2A.json --evaluacion $RT/rt/metricas.py
echo "== rc de congela (manifiesto): $?"
MAN=$A/d4/EVALUACION_FINAL_CONGELADA.json; chmod a-w $MAN; sha256sum $MAN     # Adrián apunta este sha
stat -c '%A %s bytes %n' $A/d4/EVALUACION_FINAL_CONGELADA.json
