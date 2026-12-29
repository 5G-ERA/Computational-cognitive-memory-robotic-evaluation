#!/bin/bash
# Lanza en gpuedge el paso N de la prueba de la ronda 2 (fase 13b), dentro de una sesión de tmux sin pantalla, y espera a que acabe.
# Uso (en el Mac): corre_paso.sh N     → deja la salida en ejecucion/salidas/pasoN.out y su código en pasoN.rc
H=/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda2-2026-12-01/prueba/ejecucion
N="$1"; [ -f "$H/pasos/paso$N.sh" ] || { echo "no existe pasos/paso$N.sh"; exit 2; }
[ -e "$H/salidas/paso$N.rc" ] && { echo "el paso $N ya se corrió (salidas/paso$N.rc): no se repite sin mirar"; exit 3; }
{ echo '#!/bin/bash'; cat "$H/pasos/comun.sh" "$H/pasos/paso$N.sh"; } > "$H/pasos/_paso$N.completo.sh"
scp -q "$H/pasos/_paso$N.completo.sh" "gpuedge:exp2_g1_ronda2_prueba/ejecucion/pasos/paso$N.sh" || { echo "scp falló"; exit 4; }
ssh -n gpuedge "rm -f ~/exp2_g1_ronda2_prueba/ejecucion/salidas/paso$N.rc; tmux new -d -s r2p_p$N 'bash ~/exp2_g1_ronda2_prueba/ejecucion/pasos/paso$N.sh > ~/exp2_g1_ronda2_prueba/ejecucion/salidas/paso$N.out 2>&1; echo \$? > ~/exp2_g1_ronda2_prueba/ejecucion/salidas/paso$N.rc'" || { echo "no se pudo lanzar"; exit 5; }
echo "paso $N lanzado $(date '+%F %T %Z')"
until ssh -n -o ConnectTimeout=10 gpuedge "test -e ~/exp2_g1_ronda2_prueba/ejecucion/salidas/paso$N.rc"; do sleep 10; done
scp -q "gpuedge:exp2_g1_ronda2_prueba/ejecucion/salidas/paso$N.out" "gpuedge:exp2_g1_ronda2_prueba/ejecucion/salidas/paso$N.rc" "$H/salidas/"
echo "paso $N acabado $(date '+%F %T %Z') · rc=$(cat "$H/salidas/paso$N.rc")"
