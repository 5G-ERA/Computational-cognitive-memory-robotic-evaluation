#!/bin/bash
# 23-dic-2026 · tanda «respuesta real de la base» del banco 2D del Summit (SÓLO SIMULACIÓN; sin robot ni modelos; nunca se escribe «cruza»).
# El guion B del kit (caf3ed1c…, kit_nuevo2.sh) de A a la parada, con la base girando una FRACCIÓN de lo ordenado
# (k_w; medido en el robot 0,27–0,33 en los giros sobre el sitio de T43, T46 y T51; en el vault desde el 4-sep: 20–36 %)
# y el láser como se vio navegando el 22-dic (T51: 6,2–7,7 barridos/s y un hueco de más de 0,8 s cada 30 s).
#   bash tanda_kw.sh humo | 1 | 2
set -u
B=$HOME/summit_sesiones/prep_20261124_ajuste/ekf_1; cd $B
R=kitbanco/corridas; V=ekf_laser/variantes; mkdir -p $R
S0="--hz-scan 10"; S1="--hz-scan 7 --huecos 0.05"; S2="--hz-scan 4 --huecos 0.10"
pon_filtro() { cp $V/$1/rf2o.yaml ekf_laser/rf2o.yaml && cp $V/$1/ekf_laser.yaml ekf_laser/ekf_laser.yaml; }
trap 'pon_filtro desplegado; bash $B/banco.sh para > /dev/null 2>&1' EXIT
SK="--skid --skid-kw 0.30 --skid-kw-suave 0.60 --skid-cv 0.9"      # el mejor ajuste a lo grabado (ajusta_skid.py, 23-dic)
SKB="--skid --skid-kw 0.15 --skid-kw-suave 0.60 --skid-cv 0.9"     # «mal sitio»: como el segundo intento de T51 (giró 0,12 de lo ordenado)
corre() { # NOMBRE MODO FILTRO "MODELO" "LASER" N
  pon_filtro $3 || { echo "no hay variante $3"; return; }
  echo "$(date '+%T') >>> $1 · modo $2 · filtro $3 ($(sha256sum ekf_laser/rf2o.yaml ekf_laser/ekf_laser.yaml | cut -c1-8 | tr '\n' ' ')) · base «$4» · láser «$5» · $6 travesías"
  KIT=nuevo2 N=$6 KW=1.0 TRAS=kitbanco/tras_kit_kw.sh SIM_MAS="$4 $5" bash $B/corre_skid.sh "$1" $2 - "" 120 > $R/$1.salida 2>&1
  grep -a -h "^FILA\|^ajuste\|^mide\|^--- filtro" corridas/$1.arranque.txt | cut -c1-460
  echo "$(date '+%T') <<< $1"
}
case "${1:-}" in
humo)
  MIDE_KW=1 corre sk_humo activo desplegado "$SK" "$S1" 1 ;;
1)
  rm -f $R/FIN_SK1
  MIDE_KW=1 corre sk_act_S1 activo desplegado "$SK" "$S1" ${N:-4}
  corre sk_hoy_S1   hoy    desplegado "$SK" "$S1" ${N:-4}
  corre sk_act_S2   activo desplegado "$SK" "$S2" ${N:-4}
  corre sk_hoy_S2   hoy    desplegado "$SK" "$S2" ${N:-4}
  corre sk_wz_S1    activo wz_alta    "$SK" "$S1" ${N:-4}
  corre sk_act_S0   activo desplegado "$SK" "$S0" ${N:-4}
  corre sk_hoy_S0   hoy    desplegado "$SK" "$S0" ${N:-4}
  date > $R/FIN_SK1 ;;
2)
  rm -f $R/FIN_SK2
  corre skb_act_S1  activo desplegado "$SKB" "$S1" ${N:-4}
  corre skb_hoy_S1  hoy    desplegado "$SKB" "$S1" ${N:-4}
  corre skb_act_S2  activo desplegado "$SKB" "$S2" ${N:-4}
  corre skb_hoy_S2  hoy    desplegado "$SKB" "$S2" ${N:-4}
  date > $R/FIN_SK2 ;;
*) echo "uso: $0 humo | 1 | 2" ;;
esac
