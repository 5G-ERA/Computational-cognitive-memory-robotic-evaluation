#!/bin/bash
# tanda_C2.sh (VERSIÓN 2 del candidato C: guion kit_nuevo4.sh y programa ajuste_parada_v2.py) · 24-dic-2026 · banco 2D ekf_1 (SÓLO SIMULACIÓN; sin robot ni modelos; nunca se escribe «cruza»).
# El candidato C del guion del kit (alineación por un programa y, aparte, ajuste a lo largo del eje) frente al guion B,
# en las condiciones de la tanda de la guarda del 23-dic por la noche (gua_act_omni_a5_005): filtro activo, modelo omni
# y alpha5 0,05 en caliente, base «skid» ajustada a lo grabado y láser a 5,5 barridos/s con huecos.
# No es una medida del robot ni garantiza nada: n pequeño, modelo ajustado a ojo.
#   bash tanda_C2.sh humo | term | para | 1     (las celdas de la versión 1, c_B, c_nodo y c_axial, no se tocan ni se repiten)
set -u
B=$HOME/summit_sesiones/prep_20261124_ajuste/ekf_1; cd $B
R=kitbanco/corridas; V=ekf_laser/variantes; mkdir -p $R
pon_filtro() { cp $V/$1/rf2o.yaml ekf_laser/rf2o.yaml && cp $V/$1/ekf_laser.yaml ekf_laser/ekf_laser.yaml; }
trap 'pon_filtro desplegado; bash $B/banco.sh para > /dev/null 2>&1' EXIT
SK="--skid --skid-kw 0.30 --skid-kw-suave 0.60 --skid-cv 0.9"; S15="--hz-scan 5.5 --huecos 0.07"
corre() { # NOMBRE KIT NODO AXIAL N [MATA_S]
  pon_filtro desplegado
  echo "$(date '+%T') >>> $1 · guion $2 · programa $3 · axial $4 · $5 travesías · activo, omni, alpha5 0.05 · base «$SK» · láser «$S15»"
  AJ_NODO=$3 AJ_AXIAL=$4 MATA_AJUSTE=${6:-} MODELO_OMNI=1 ALFA5=0.05 SEM=${SEM:-20261224} KIT=$2 N=$5 KW=1.0 TRAS=kitbanco/tras_C2.sh SIM_MAS="$SK $S15" \
    bash $B/corre_skid.sh "$1" activo - "" 120 > $R/$1.salida 2>&1 < /dev/null
  grep -a -h "^FILA\|^GUION\|^MODELO\|^ALFA5\|^ajuste\|^--- filtro" corridas/$1.arranque.txt | LC_ALL=C cut -c1-900
  echo "$(date '+%T') <<< $1"
}
case "${1:-}" in
humo) rm -f $R/FIN_C2_humo; corre c2_humo nuevo4 1 1 1; date > $R/FIN_C2_humo ;;
term) rm -f $R/FIN_C2_term; corre c2_term nuevo4 1 1 1 term; date > $R/FIN_C2_term ;;
para) rm -f $R/FIN_C2_para; corre c2_para nuevo4 1 1 1 para; date > $R/FIN_C2_para ;;
1)
  rm -f $R/FIN_C2_1
  corre c2_nodo  nuevo4 1 0 ${N:-6}
  corre c2_axial nuevo4 1 1 ${N:-6}
  date > $R/FIN_C2_1 ;;
*) echo "uso: $0 humo | term | para | 1" ;;
esac
