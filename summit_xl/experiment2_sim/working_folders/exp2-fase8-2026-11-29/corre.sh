#!/bin/bash
# corre.sh ID : corre pasos/ID.sh en gpuedge con las variables del bloque 1 del procedimiento firmado
# (+ sesion.sh si existe). Guarda la salida entera en salidas/ID.out, con su hora y su rc.
D=/Users/adrianlendinezibanez/Documents/_agentes/exp2-fase8-2026-11-29
id="$1"
[ -f "$D/pasos/$id.sh" ] || { echo "no existe pasos/$id.sh"; exit 2; }
[ -e "$D/salidas/$id.out" ] && { echo "salidas/$id.out ya existe: no se repite un paso sin mirar"; exit 3; }
{ echo '#!/bin/bash'; cat "$D/bloques/b01.sh"; [ -f "$D/sesion.sh" ] && cat "$D/sesion.sh"; echo '# ---- paso'; cat "$D/pasos/$id.sh"; } > "$D/pasos/_$id.completo.sh"
scp -q "$D/pasos/_$id.completo.sh" "gpuedge:/tmp/f8_$id.sh" || { echo "scp falló"; exit 4; }
{ echo "# $id · inicio $(date '+%F %T %Z') (Mac)"; ssh -n gpuedge "bash /tmp/f8_$id.sh" 2>&1; rc=$?; echo "# $id · fin $(date '+%F %T %Z') (Mac) · rc=$rc"; } > "$D/salidas/$id.out"
tail -1 "$D/salidas/$id.out"
