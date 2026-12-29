nohup nice -n 15 $PY -B $RT/bucle_rt.py --maquina gpuedge --bancos 4 --etiqueta F8 --lotes D4 --acta $ACTA --acta-sha $SHA > $A/bucle_F8.out 2>&1 &
