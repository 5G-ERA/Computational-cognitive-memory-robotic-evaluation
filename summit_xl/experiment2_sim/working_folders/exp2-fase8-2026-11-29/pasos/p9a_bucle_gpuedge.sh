date '+%F %T %Z'
nohup nice -n 15 $PY -B $RT/bucle_rt.py --maquina gpuedge --bancos 4 --etiqueta F8 --lotes D4 --acta $ACTA --acta-sha $SHA > $A/bucle_F8.out 2>&1 &
echo "lanzado el bucle de gpuedge, pid $!"
sleep 20
date '+%F %T %Z'
pgrep -af bucle_rt.py | cut -c1-200
echo '== registro del bucle'
cat $A/bucle_gpuedge_F8.log 2>/dev/null | cut -c1-400
echo '== salida del bucle'
tail -5 $A/bucle_F8.out | cut -c1-300
