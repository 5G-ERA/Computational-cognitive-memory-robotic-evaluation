# ---- Recoger y dejarlo todo como estaba (se corre SIEMPRE al final, aunque un paso anterior haya parado)
h quieto --aun-asi; { pgrep -f "[g]1_sim_adapter.py" && echo "OJO: QUEDA UNA TRAVESÍA VIVA (números arriba)"; } || echo "ninguna travesía viva"
find "$DS"/ -maxdepth 1 -name '2*_ours_B.json' -newer salidas/ESTADO_ANTES.txt -exec cp {} salidas/ \;
ls -l salidas/2*_ours_B.json 2>/dev/null || echo "ningún registro de hoy copiado"
if grep -q '^g1sim | Up' salidas/ESTADO_ANTES.txt; then docker restart g1sim; else docker stop g1sim; fi
docker ps -a --format '{{.Names}} | {{.Status}}' | grep -E '^g1sim'
{ pgrep -u "$USER" -f "[g]1_sim_adapter|[h]umo_gemelo|[h]umo_travesia" && echo "OJO: QUEDA ALGO NUESTRO VIVO (números arriba)"; } || echo "nada nuestro vivo"
echo "# paso 4 acabado · $(date '+%T')"
