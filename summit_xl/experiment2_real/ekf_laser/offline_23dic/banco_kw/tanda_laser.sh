#!/bin/bash
# tanda_laser.sh · 23-dic-2026 · banco 2D ekf_1 (SÓLO SIMULACIÓN; sin robot ni modelos; nunca se escribe «cruza»).
# ¿Desde qué ritmo de láser deja el filtro de ayudar? Tanda 1: a 7 barridos/s el error de AMCL con filtro fue menor que con
# las ruedas; a 4 barridos/s con un 10 % de pérdidas fue mayor (una travesía con 0,43 m). Aquí: un nivel intermedio y una
# repetición del peor con otra semilla. Espera a que no haya otra tanda; acaba con kitbanco/corridas/FIN_LAS.
set -u
B=$HOME/summit_sesiones/prep_20261124_ajuste/ekf_1; cd $B
R=kitbanco/corridas; V=ekf_laser/variantes; mkdir -p $R; rm -f $R/FIN_LAS
sleep 20; while ps -eo args | grep -q -E "[t]anda_(kw|reinicio).sh"; do sleep 15; done
pon_filtro() { cp $V/$1/rf2o.yaml ekf_laser/rf2o.yaml && cp $V/$1/ekf_laser.yaml ekf_laser/ekf_laser.yaml; }
trap 'pon_filtro desplegado; bash $B/banco.sh para > /dev/null 2>&1' EXIT
SK="--skid --skid-kw 0.30 --skid-kw-suave 0.60 --skid-cv 0.9"
S15="--hz-scan 5.5 --huecos 0.07"; S2="--hz-scan 4 --huecos 0.10"
corre() { # NOMBRE MODO "LASER" N SEMILLA
  pon_filtro desplegado
  echo "$(date '+%T') >>> $1 · modo $2 · filtro desplegado ($(sha256sum ekf_laser/rf2o.yaml ekf_laser/ekf_laser.yaml | cut -c1-8 | tr '\n' ' ')) · láser «$3» · $4 travesías · semilla $5"
  SEM=$5 KIT=nuevo2 N=$4 KW=1.0 TRAS=kitbanco/tras_kit_kw.sh SIM_MAS="$SK $3" bash $B/corre_skid.sh "$1" $2 - "" 120 > $R/$1.salida 2>&1
  grep -a -h "^FILA\|^--- filtro" corridas/$1.arranque.txt | sed -E "s/ · verdad al acabar \([^)]*\)//" | cut -c1-330
  echo "$(date '+%T') <<< $1"
}
corre sk_act_S15  activo "$S15" 4 20261223
corre sk_hoy_S15  hoy    "$S15" 4 20261223
corre sk_act_S2b  activo "$S2"  4 20261224
corre sk_hoy_S2b  hoy    "$S2"  4 20261224
date > $R/FIN_LAS
