date '+%F %T %Z'
echo '== registro del bucle de gpuedge (sin la lista de cerrojos)'
cut -c1-520 $A/bucle_gpuedge_F8.log | sed -n '2,$p'
echo '== registro de aperturas de D4 (sólo hora, evento y huellas; no hay contenido de D4 en él)'
test -e $A/d4/registro_aperturas_D4.jsonl && cut -c1-420 $A/d4/registro_aperturas_D4.jsonl || echo 'todavía no existe'
echo '== el tar: su acceso'
stat -c 'acceso %x' $V/*.tar
