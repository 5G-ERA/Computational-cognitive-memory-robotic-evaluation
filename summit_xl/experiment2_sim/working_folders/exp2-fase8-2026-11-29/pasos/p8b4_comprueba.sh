date '+%F %T %Z'
ssh -n $AX "cd ~/summit_banco_a6/prep_20261124_ajuste && $PA -I -B actas/despliega_a6000.py comprueba \
    --lista actas/DESPLIEGUE_A6000.txt --lista-sha $DSHA"                            # rc 0: todo casa
echo "== rc de comprueba: $?"
date '+%F %T %Z'
