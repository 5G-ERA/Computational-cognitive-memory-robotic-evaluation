date '+%F %T %Z'
nice -n 15 $PY -B $RT/despliega_a6000.py lista --acta $ACTA --acta-sha $SHA --salida $A/actas/DESPLIEGUE_A6000.txt
echo "== rc de lista: $?"
DSHA=$(sha256sum $A/actas/DESPLIEGUE_A6000.txt | cut -c1-64); echo $DSHA           # Adrián lo apunta
echo '== cabecera y recuento de la lista'
grep -c '' $A/actas/DESPLIEGUE_A6000.txt
grep '^#' $A/actas/DESPLIEGUE_A6000.txt | head -30
echo '== rutas con nombre vetado en la lista (tiene que salir 0)'
grep -v '^#' $A/actas/DESPLIEGUE_A6000.txt | grep -c -i -E 'reserva|sellad|D4_|/d4/|registro_aperturas|privado|vistas/|datos/' || true
