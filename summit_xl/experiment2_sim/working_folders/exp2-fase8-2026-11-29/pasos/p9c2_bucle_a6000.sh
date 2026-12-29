date '+%F %T %Z'
ssh -n $AX "cd ~/summit_banco_a6/prep_20261124_ajuste && { nohup nice -n 15 $PV -I -B rt_runtime/bucle_rt.py --maquina a6000 --bancos 8 \
    --etiqueta F8 --lotes D4 --acta actas/acta_evaluacion.json --acta-sha $SHA > bucle_F8.out 2>&1 < /dev/null & } ; echo lanzado"
echo "== rc del ssh de lanzamiento: $?"
sleep 50
ssh -n $AX "date '+%F %T %Z'; pgrep -af 'bucle[_]rt' | cut -c1-160; echo '-- registro (sin la línea del cerrojo)'; cut -c1-330 ~/summit_banco_a6/prep_20261124_ajuste/bucle_a6000_F8.log 2>/dev/null | grep -v '\"cerrojo\"' | tail -8; echo '-- salida'; tail -2 ~/summit_banco_a6/prep_20261124_ajuste/bucle_F8.out | cut -c1-300; docker ps --format '{{.Names}} {{.Status}}' | head -10"
