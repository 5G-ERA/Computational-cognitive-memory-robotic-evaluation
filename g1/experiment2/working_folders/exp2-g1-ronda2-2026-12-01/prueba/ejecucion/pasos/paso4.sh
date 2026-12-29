# ---- Recoger y dejarlo todo como estaba (se corre SIEMPRE al final, aunque un paso anterior haya parado)
# ADENDA_PRUEBA_R2.md 1: si el paso 3 o el 3b murieron sin parar la muestra de carga, se para aquí por su número (nunca pkill -f)
if [ -f salidas/MUESTRA.pid ]; then
  M=$(cat salidas/MUESTRA.pid)
  if ps -p "$M" -o args= 2>/dev/null | grep -q 'paso3'; then kill "$M" && echo "la muestra de carga ($M) seguía viva: parada"; else echo "la muestra apuntada ($M) ya no estaba"; fi
  rm -f salidas/MUESTRA.pid
else
  echo "ninguna muestra de carga pendiente"
fi
h quieto --aun-asi; { pgrep -f "[g]1_sim_adapter.py" && echo "OJO: QUEDA UNA TRAVESÍA VIVA (números arriba)"; } || echo "ninguna travesía viva"
find "$DS"/ -maxdepth 1 -name '2*_ours_B.json' -newer salidas/ESTADO_ANTES.txt -exec cp {} salidas/ \;
ls -l salidas/2*_ours_B.json 2>/dev/null || echo "ningún registro de hoy copiado"
if grep -q '^g1sim | Up' salidas/ESTADO_ANTES.txt; then docker restart g1sim; else docker stop g1sim; fi
docker ps -a --format '{{.Names}} | {{.Status}}' | grep -E '^g1sim'
{ pgrep -u "$USER" -f "[g]1_sim_adapter|[h]umo_gemelo|[h]umo_travesia" && echo "OJO: QUEDA ALGO NUESTRO VIVO (números arriba)"; } || echo "nada nuestro vivo"
echo "# paso 4 acabado · $(date '+%T')"
