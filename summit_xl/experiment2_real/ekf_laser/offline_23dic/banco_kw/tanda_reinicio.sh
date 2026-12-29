#!/bin/bash
# tanda_reinicio.sh · 23-dic-2026 · banco 2D ekf_1 (SÓLO SIMULACIÓN). Dos celdas sobre el paso nuevo de hoy: reiniciar el filtro.
#   bash tanda_reinicio.sh        (espera a que no haya otra tanda; acaba con kitbanco/corridas/FIN_REI)
set -u
B=$HOME/summit_sesiones/prep_20261124_ajuste/ekf_1; cd $B
R=kitbanco/corridas; V=ekf_laser/variantes; mkdir -p $R; rm -f $R/FIN_REI
while ps -eo args | grep -q -E "[t]anda_kw.sh"; do sleep 15; done
pon_filtro() { cp $V/$1/rf2o.yaml ekf_laser/rf2o.yaml && cp $V/$1/ekf_laser.yaml ekf_laser/ekf_laser.yaml; }
trap 'pon_filtro desplegado; bash $B/banco.sh para > /dev/null 2>&1' EXIT
SK="--skid --skid-kw 0.30 --skid-kw-suave 0.60 --skid-cv 0.9"; S1="--hz-scan 7 --huecos 0.05"
corre() { # NOMBRE PRUEBA N
  pon_filtro desplegado
  echo "$(date '+%T') >>> $1 · prueba $2 · filtro desplegado ($(sha256sum ekf_laser/rf2o.yaml ekf_laser/ekf_laser.yaml | cut -c1-8 | tr '\n' ' ')) · $3 travesías"
  PRUEBA=$2 KIT=nuevo2 N=$3 KW=1.0 TRAS=kitbanco/tras_reinicio.sh SIM_MAS="$SK $S1" bash $B/corre_skid.sh "$1" activo - "" 120 > $R/$1.salida 2>&1
  grep -a -h -E "^FILA|^--- REINICIO|^--- FILTRO|^    |^--- filtro" corridas/$1.arranque.txt | sed -E "s/ · verdad al acabar \([^)]*\)//" | cut -c1-330
  echo "$(date '+%T') <<< $1"
}
corre rei_act_S1 reinicio 4
corre cae_act_S1 caida 1
date > $R/FIN_REI
