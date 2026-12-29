#!/bin/bash
# Sube al Summit el A→B robusto y comprueba que lo que corre es lo probado. 29-oct-2026. Se lanza desde gpuedge:
#   bash ~/summit_sesiones/20261029/despliega.sh
# No mueve el robot. Termina con la comprobación sin mover (seco) del propio robot.
set -u
H=summit-wifi; D=$(dirname "$(readlink -f "$0")")
ssh -o ConnectTimeout=8 -o BatchMode=yes $H true 2>/dev/null || { echo "el robot no responde por SSH: enciéndelo y espera (la WiFi tarda hasta 10 min)"; exit 1; }
echo "=== huellas esperadas (probadas en el banco el 29-oct) ==="
for f in summit_ab_robusto.sh cruza_vano_v2.py; do printf "  %-22s %s\n" $f "$(sha256sum $D/$f | cut -c1-16)"; done
scp -q $D/summit_ab_robusto.sh $D/cruza_vano_v2.py $H: && echo "=== subidos ===" || { echo "scp falló"; exit 1; }
echo "=== huellas en el robot ==="
ssh $H 'for f in summit_ab_robusto.sh cruza_vano_v2.py cruza_vano.py summit_ab.sh scan_latido.py summit_ab_holgura.sh; do printf "  %-22s %s\n" $f "$( [ -f ~/$f ] && sha256sum ~/$f | cut -c1-16 || echo FALTA)"; done'
echo "  (cruza_vano.py del 18-sep = 4b0ac4d702ef7274 · summit_ab_holgura.sh = 8b3bdb0c6eac508c)"
echo "=== marcas del robot frente a las del banco ==="
ssh $H 'cat ~/ab/marcas.txt' > /tmp/marcas_robot_29oct.txt
diff <(awk '{print $1,$2,$3,$4}' /tmp/marcas_robot_29oct.txt) <(awk '{print $1,$2,$3,$4}' ~/ab/marcas.txt) && echo "  iguales a las del banco (17-sep)" || echo "  ↑ DISTINTAS: el banco probó con las de abajo; mira cuál vale"
echo "=== comprobación sin mover, en el robot ==="
ssh $H 'bash ~/summit_ab_robusto.sh seco B'
