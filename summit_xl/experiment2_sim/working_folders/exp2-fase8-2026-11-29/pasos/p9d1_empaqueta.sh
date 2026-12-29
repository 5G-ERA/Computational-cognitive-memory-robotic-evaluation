date '+%F %T %Z'
echo '== antes: el bucle de la A6000 ha dicho fin y no quedan contenedores'
ssh -n $AX "pgrep -af 'bucle[_]rt' | cut -c1-80; echo rc_bucle=\$?; docker ps --format '{{.Names}}' | wc -l; tail -1 ~/summit_banco_a6/prep_20261124_ajuste/bucle_a6000_F8.log | cut -c1-200"
ssh -n $AX "cd ~/summit_banco_a6/prep_20261124_ajuste && $PV -I -B rt_runtime/devuelve_a6000.py empaqueta \
    --acta actas/acta_evaluacion.json --acta-sha $SHA --etiqueta F8 --salida DEVUELTO_F8.tar"
echo "== rc de empaqueta: $?"
date '+%F %T %Z'
