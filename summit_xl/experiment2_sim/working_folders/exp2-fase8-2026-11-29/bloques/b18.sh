ssh -n $AX "cd ~/summit_banco_a6/prep_20261124_ajuste && { nohup nice -n 15 $PV -I -B rt_runtime/bucle_rt.py --maquina a6000 --bancos 8 \
    --etiqueta F8 --lotes D4 --acta actas/acta_evaluacion.json --acta-sha $SHA > bucle_F8.out 2>&1 < /dev/null & } ; echo lanzado"
