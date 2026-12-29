date '+%F %T %Z'
scp -p $AX:summit_banco_a6/prep_20261124_ajuste/DEVUELTO_F8.tar{,.sha256} $A/
echo "== rc de scp: $?"
TSHA=$(cut -c1-64 $A/DEVUELTO_F8.tar.sha256); sha256sum $A/DEVUELTO_F8.tar                  # iguales; Adrián lo apunta
echo "TSHA (del .sha256 que vino de la A6000): $TSHA"
ls -la $A/DEVUELTO_F8.tar $A/DEVUELTO_F8.tar.sha256
ssh -n $AX "sha256sum ~/summit_banco_a6/prep_20261124_ajuste/DEVUELTO_F8.tar"
