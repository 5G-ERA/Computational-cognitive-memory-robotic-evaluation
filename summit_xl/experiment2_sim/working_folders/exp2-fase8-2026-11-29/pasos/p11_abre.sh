date '+%F %T %Z'
nice -n 15 $PY -B $A/d4/lector_d4.py abre --acta $ACTA --acta-sha $SHA --congelado $MAN \
  --sha-d4 d8086dfb4d0d6d6b1346828fc962220a89a551d739eec70bf23d013299f22c36 \
  --motivo "Adrián, $(date '+%F %H:%M %Z'), §13.1 de la fase 8"
echo "== rc de abre: $?"
date '+%F %T %Z'
echo '== aperturas (nombres, un nivel)'
ls $A/d4/resultados_D4_sellados 2>&1 | head
echo '== registro de aperturas: número, hora y resultado'
grep -o '"n": [0-9]*, "hora": "[^"]*"\|"resultado": "[^"]*"' $A/d4/registro_aperturas_D4.jsonl | paste - - 
