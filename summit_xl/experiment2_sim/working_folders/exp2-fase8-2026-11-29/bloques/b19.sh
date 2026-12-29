ssh -n $AX "cd ~/summit_banco_a6/prep_20261124_ajuste && $PV -I -B rt_runtime/devuelve_a6000.py empaqueta \
    --acta actas/acta_evaluacion.json --acta-sha $SHA --etiqueta F8 --salida DEVUELTO_F8.tar"
scp -p $AX:summit_banco_a6/prep_20261124_ajuste/DEVUELTO_F8.tar{,.sha256} $A/
TSHA=$(cut -c1-64 $A/DEVUELTO_F8.tar.sha256); sha256sum $A/DEVUELTO_F8.tar                  # iguales; Adrián lo apunta
nice -n 15 $PY -B $RT/devuelve_a6000.py recibe --acta $ACTA --acta-sha $SHA --tar $A/DEVUELTO_F8.tar --tar-sha $TSHA
