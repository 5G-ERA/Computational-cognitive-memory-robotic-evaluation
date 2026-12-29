date '+%F %T %Z'
nice -n 15 $PY -I -B $A/d4/lector_d4.py exporta --acta $ACTA --acta-sha $SHA --maquina a6000 --salida $A/paquete_a6000
echo "== rc de exporta: $?"
PSHA=$(sha256sum $A/paquete_a6000/EXPORTADO.json | cut -c1-64); echo $PSHA      # = «paquete_sha256» de la fila; Adrián lo apunta
echo '== fila listas_exportadas del registro de gpuedge (sólo su huella)'
grep -o '"resultado": "listas_exportadas".*' $A/d4/registro_aperturas_D4.jsonl | grep -o '"paquete_sha256": "[0-9a-f]*"'
echo '== nombres del paquete (un nivel) y tamaño'
ls $A/paquete_a6000 | head -30
du -sh $A/paquete_a6000 | cut -f1
