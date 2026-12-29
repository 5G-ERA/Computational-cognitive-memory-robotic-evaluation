date '+%F %T %Z'
nice -n 15 $PY -B $RT/devuelve_a6000.py recibe --acta $ACTA --acta-sha $SHA --tar $A/DEVUELTO_F8.tar --tar-sha $TSHA
echo "== rc de recibe: $?"
date '+%F %T %Z'
echo '== llegaron los sellados de la A6000 (test -d, sin listar)'
for k in 1 2 3 4 5 6 7 8; do test -d $A/rva_$k/rt_D4_sellado && echo "está rva_$k/rt_D4_sellado" || echo "FALTA rva_$k/rt_D4_sellado"; done
test -e $A/devoluciones_a6000.jsonl && cut -c1-300 $A/devoluciones_a6000.jsonl | tail -2
