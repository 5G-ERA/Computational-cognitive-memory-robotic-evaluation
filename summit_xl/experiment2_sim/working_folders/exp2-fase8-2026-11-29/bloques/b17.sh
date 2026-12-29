nice -n 15 $PY -I -B $A/d4/lector_d4.py exporta --acta $ACTA --acta-sha $SHA --maquina a6000 --salida $A/paquete_a6000
PSHA=$(sha256sum $A/paquete_a6000/EXPORTADO.json | cut -c1-64); echo $PSHA      # = «paquete_sha256» de la fila; Adrián lo apunta
scp -rp $A/paquete_a6000 $AX:summit_banco_a6/prep_20261124_ajuste/rt_D4_sellado
ssh -n $AX "sha256sum ~/summit_banco_a6/prep_20261124_ajuste/rt_D4_sellado/EXPORTADO.json"   # = $PSHA
