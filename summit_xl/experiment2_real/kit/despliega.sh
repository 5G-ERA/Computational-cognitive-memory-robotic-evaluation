#!/bin/bash
# Sube al Summit el A→B robusto y lo que usa, y comprueba que lo que queda en el robot es lo de este kit. 24-nov-2026
# (sale del despliega.sh del 29-oct). Se lanza desde gpuedge (lo llama `sesion.sh prepara`):
#   bash ~/summit_sesiones/20261218/despliega.sh
# No mueve el robot. Termina con la comprobación sin mover (seco) del propio robot.
set -u
H=${SUMMIT_HOST:-summit-wifi}; D=$(dirname "$(readlink -f "$0")")
SUBE="summit_ab_robusto.sh cruza_vano_v2.py foto_params.sh foto_costmap_puerta.py ayudante_ros.py ajuste_parada.py"   # (18-dic) + el ayudante de lectura · (24-dic) + el programa de alineacion del guion C
ssh -n -o ConnectTimeout=8 -o BatchMode=yes "$H" true 2>/dev/null || { echo "el robot no responde por SSH: enciéndelo y espera (la WiFi tarda hasta 10 min)"; exit 1; }
if [ "$(ssh -n -o BatchMode=yes "$H" 'pgrep -f "[s]ummit_ab_robusto.sh corre" | wc -l')" != 0 ]; then echo "hay una travesía en marcha en el robot: no subo nada"; exit 1; fi
echo "=== huellas de este kit (lo del 18-dic —ayudante de lectura, objetivo rápido, foto al fallar, colocado a mano— sólo ha corrido en el banco de palo; en el robot, no) ==="
for f in $SUBE; do printf "  %-24s %s\n" "$f" "$(sha256sum "$D/$f" | cut -c1-16)"; done
# shellcheck disable=SC2086
( cd "$D" && scp -q -o BatchMode=yes $SUBE "$H:" ) && echo "=== subidos ===" || { echo "scp falló"; exit 1; }
echo "=== huellas en el robot ==="
MAL=0
for f in $SUBE; do
  r=$(ssh -n -o BatchMode=yes "$H" "sha256sum ~/$f 2>/dev/null | cut -c1-64"); l=$(sha256sum "$D/$f" | cut -c1-64)
  if [ "$r" = "$l" ]; then printf "  %-24s %s igual\n" "$f" "${r:0:16}"; else printf "  %-24s %s DISTINTO del kit\n" "$f" "${r:0:16}"; MAL=1; fi
done
[ $MAL = 0 ] || { echo "lo subido no coincide con el kit: NO sigas; repite el despliegue"; exit 1; }
# shellcheck disable=SC2016
ssh -n -o BatchMode=yes "$H" 'for f in cruza_vano.py summit_ab.sh scan_latido.py summit_ab_holgura.sh; do printf "  %-24s %s\n" $f "$( [ -f ~/$f ] && sha256sum ~/$f | cut -c1-16 || echo FALTA)"; done'
echo "  (cruza_vano.py del 18-sep = 4b0ac4d702ef7274 · summit_ab_holgura.sh = 8b3bdb0c6eac508c)"
echo "=== marcas del robot frente a las del banco ==="
T=$(mktemp)
ssh -n -o BatchMode=yes "$H" 'cat ~/ab/marcas.txt' > "$T"
if diff <(awk '{print $1,$2,$3,$4}' "$T") <(awk '{print $1,$2,$3,$4}' ~/ab/marcas.txt); then echo "  iguales a las del banco (17-sep)"; else echo "  ↑ DISTINTAS: el banco probó con las de abajo; mira cuál vale"; fi
rm -f "$T"
echo "=== comprobación sin mover, en el robot ==="
ssh -n -o BatchMode=yes "$H" 'bash ~/summit_ab_robusto.sh seco B'
