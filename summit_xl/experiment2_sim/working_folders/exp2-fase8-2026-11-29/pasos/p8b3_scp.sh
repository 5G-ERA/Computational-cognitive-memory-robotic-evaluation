scp -p $A/actas/DESPLIEGUE_A6000.txt $RT/despliega_a6000.py $AX:summit_banco_a6/prep_20261124_ajuste/actas/
echo "== rc de scp: $?"
sha256sum $RT/despliega_a6000.py; ssh -n $AX "sha256sum ~/summit_banco_a6/prep_20261124_ajuste/actas/despliega_a6000.py"   # los dos iguales
