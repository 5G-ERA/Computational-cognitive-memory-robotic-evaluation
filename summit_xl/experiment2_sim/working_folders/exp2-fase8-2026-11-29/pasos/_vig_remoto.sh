#!/bin/bash
# Una línea de estado de los dos bucles. Sólo cuenta eventos de sus registros. Se copia a gpuedge:/tmp/f8_vig.sh
A=$HOME/summit_sesiones/prep_20261124_ajuste; AX=icra@<lan-ip>
c() { grep -c "\"evento\": \"$2\"" "$1" 2>/dev/null; }
G=$A/bucle_gpuedge_F8.log
ga=$(ssh -n -o ConnectTimeout=15 -o BatchMode=yes $AX 'f=$HOME/summit_banco_a6/prep_20261124_ajuste/bucle_a6000_F8.log; for e in fin PARA lote_sustituido guardados lanza; do printf "%s " "$(grep -c "\"evento\": \"$e\"" $f 2>/dev/null)"; done' 2>/dev/null)
[ -z "$ga" ] && ga="x x x x x"
set -- $ga
echo "G_fin=$(c $G fin) G_para=$(c $G PARA) G_sust=$(c $G lote_sustituido) G_guardados=$(c $G guardados) G_lanza=$(c $G lanza) A_fin=$1 A_para=$2 A_sust=$3 A_guardados=$4 A_lanza=$5"
