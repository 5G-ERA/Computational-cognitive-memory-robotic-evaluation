date '+%F %T %Z'
grep -v '^#' $A/actas/DESPLIEGUE_A6000.txt | sed 's/^enlace  //; s/ -> .*//; s/^[0-9a-f]\{64\}  //' > /tmp/despliegue_rutas.txt
wc -l /tmp/despliegue_rutas.txt
rsync -a --files-from=/tmp/despliegue_rutas.txt /home/ros/summit_sesiones/ $AX:summit_banco_a6/
echo "== rc de rsync: $?"
date '+%F %T %Z'
