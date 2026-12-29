date '+%F %T %Z'
scp -rp $A/paquete_a6000 $AX:summit_banco_a6/prep_20261124_ajuste/rt_D4_sellado
echo "== rc de scp: $?"
ssh -n $AX "sha256sum ~/summit_banco_a6/prep_20261124_ajuste/rt_D4_sellado/EXPORTADO.json"   # = $PSHA
echo "PSHA de gpuedge: $PSHA"
