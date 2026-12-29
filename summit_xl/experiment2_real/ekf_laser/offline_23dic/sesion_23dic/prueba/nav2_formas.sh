# nav2_formas.sh · 23-dic · corre EN EL ROBOT (sólo lee). Para cada carpeta de travesía dada, saca las FORMAS de los mensajes
# del registro de Nav2 guardado por el kit, con TODOS los números tapados (ni poses ni tiempos): recuento por forma.
for r in "$@"; do
  d=$(ls -d "$HOME/ab/robusto/$r" "$HOME/ab/$r" 2>/dev/null | head -n 1)
  [ -n "$d" ] || { echo "== $r: no encuentro la carpeta"; continue; }
  f="$d/nav2_contenedor.log.gz"; g="$d/nav2_contenedor.log"
  if [ -s "$f" ]; then Z="zcat"; A="$f"; elif [ -s "$g" ]; then Z="cat"; A="$g"; else echo "== $r ($(tr -d '\r\n ' < "$d/ID_TRAVESIA.txt" 2>/dev/null)): sin registro de Nav2 (ficheros nav2*: $(ls "$d" | grep -c -i nav2))"; continue; fi
  echo "== $r ($(tr -d '\r\n ' < "$d/ID_TRAVESIA.txt" 2>/dev/null)): $($Z "$A" | wc -l) líneas"
  $Z "$A" | LC_ALL=C sed -E 's/^[^ ]+ //; s/\x1b\[[0-9;]*m//g; s/\[[0-9]+\.[0-9]+\] //; s/-?[0-9]+([.,][0-9]+)?(e-?[0-9]+)?/N/g' \
    | LC_ALL=C grep -a -v -E "Control loop missed" | LC_ALL=C cut -c1-150 | sort | uniq -c | sort -rn | head -n 22
  echo "   avisos de ritmo: $($Z "$A" | grep -a -c 'Control loop missed')"
done
