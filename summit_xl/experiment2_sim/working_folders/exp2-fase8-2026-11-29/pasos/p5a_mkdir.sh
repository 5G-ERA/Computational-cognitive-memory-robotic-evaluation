date '+%F %T %Z'
echo '== estado ANTES (test -e de rutas nombradas; nada se lista)'
for r in $A/actas $F8 $RT/congelado.json $A/d4/registro_aperturas_D4.jsonl $A/rt_D4_sellado $A/paquete_a6000 $A/bucle_F8.out $A/DEVUELTO_F8.tar $A/devoluciones_a6000.jsonl $A/d4/EVALUACION_FINAL_CONGELADA.json $A/d4/resultados_D4_sellados $A/rva_1/rt_D4_sellado $A/rvg_1/rt_D4_sellado; do if test -e $r; then echo "EXISTE   $r"; else echo "no existe $r"; fi; done
echo '== mkdir'
mkdir -p $A/actas $F8
stat -c '%A %U %y %n' $A/actas $F8
