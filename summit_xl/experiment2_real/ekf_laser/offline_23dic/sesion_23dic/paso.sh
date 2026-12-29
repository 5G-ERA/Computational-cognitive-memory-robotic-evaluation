#!/bin/bash
# paso.sh · 23-dic-2026 · corre DESDE EL MAC un paso de HOJA_SESION_23DIC.md en la máquina del laboratorio,
# tapa direcciones y guarda la salida en salidas/ con la hora del Mac. Sólo los pasos que son de Claude.
#   bash paso.sh 2 | 2s | 5 | 6 | 7 | 7b | 9 | cpu Tnn | lee Tnn            SI_ADRIAN=1 bash paso.sh 3
# 2, 2s, 5, 6, 7b, 9, cpu y lee sólo leen. 7 da la pose en A (no mueve). 3 REINICIA el contenedor del filtro:
# sólo con el sí de Adrián en el momento. Ninguno mueve el robot.
D=$(dirname "$(readlink -f "$0")"); O="$D/salidas"; mkdir -p "$O"
R='$HOME/summit_sesiones/sesion_23dic'; K='$HOME/summit_sesiones/20261218'
ROBOT='ssh -n -o BatchMode=yes -o ConnectTimeout=5 summit-wifi'
case "$1" in
  2)  N=paso2_mira;     C="timeout 150 bash $R/filtro_tras_reloj.sh";;
  2s) N=paso2_sonda;    C="timeout 150 bash $R/filtro_tras_reloj.sh sonda";;
  3)  [ "$SI_ADRIAN" = 1 ] || { echo "El paso 3 reinicia el contenedor del filtro: sólo con el sí de Adrián en el momento →  SI_ADRIAN=1 bash paso.sh 3"; exit 2; }
      N=paso3_hazlo;    C="timeout 150 bash $R/filtro_tras_reloj.sh hazlo";;
  5)  N=paso5_arranque; C="timeout 150 bash $R/arranque_mira.sh";;
  6)  N=paso6_sonda;    C="timeout 150 bash $R/filtro_tras_reloj.sh sonda";;
  7)  N=paso7_poseA;    C="timeout 60 $ROBOT 'bash ~/summit_ab.sh pose A'";;
  7b) N=paso7b_kit;     C="timeout 120 $ROBOT 'bash ~/kit_ekf_laser/guiones/mira.sh sonda'";;
  9)  N=paso9_b1_mira;  C="timeout 120 bash $K/prueba_b1.sh mira";;
  m)  N=modelo_mira;    C="timeout 60 bash $R/amcl_modelo.sh mira";;
  mo) [ "$SI_ADRIAN" = 1 ] || { echo "El paso mo cambia el modelo de movimiento del localizador: sólo con el sí de Adrián →  SI_ADRIAN=1 bash paso.sh mo"; exit 2; }
      N=modelo_omni;    C="SI_ADRIAN=1 timeout 90 bash $R/amcl_modelo.sh omni";;
  md) [ "$SI_ADRIAN" = 1 ] || { echo "El paso md cambia el modelo de movimiento del localizador: sólo con el sí de Adrián →  SI_ADRIAN=1 bash paso.sh md"; exit 2; }
      N=modelo_dif;     C="SI_ADRIAN=1 timeout 90 bash $R/amcl_modelo.sh diferencial";;
  a5) N=alfa5_mira;     C="timeout 90 bash $R/amcl_alfa5.sh mira";;
  a5p) [ "$SI_ADRIAN" = 1 ] || { echo "El paso a5p cambia el ruido lateral del localizador: sólo con el sí de Adrián →  SI_ADRIAN=1 bash paso.sh a5p"; exit 2; }
      N=alfa5_pon005;   C="SI_ADRIAN=1 timeout 120 bash $R/amcl_alfa5.sh pon 0.05";;
  a5v) [ "$SI_ADRIAN" = 1 ] || { echo "El paso a5v devuelve el ruido lateral del localizador a fábrica: sólo con el sí de Adrián →  SI_ADRIAN=1 bash paso.sh a5v"; exit 2; }
      N=alfa5_vuelve02; C="SI_ADRIAN=1 timeout 120 bash $R/amcl_alfa5.sh pon 0.2";;
  cpu) case "$2" in T[0-9][0-9]*) ;; *) echo "falta la travesía: bash paso.sh cpu T52"; exit 2;; esac
      N=cpu_$2;         C="timeout 480 bash $R/cpu_durante.sh $2 420";;
  lee) case "$2" in T[0-9][0-9]*) ;; *) echo "falta la travesía: bash paso.sh lee T52"; exit 2;; esac
      N=lee_$2;         C="timeout 120 bash $R/lee_travesia.sh $2";;
  *) sed -n '2,6p' "$0"; exit 2;;
esac
F="$O/${N}_$(date +%H%M%S).txt"
ssh -o BatchMode=yes -o ConnectTimeout=8 -o ServerAliveInterval=5 -o ServerAliveCountMax=4 gpuedge "$C" 2>&1 \
  | LC_ALL=C sed -E 's/([0-9]{1,3}\.){3}[0-9]{1,3}/[IP]/g; s/([0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}/[MAC]/g' | tee "$F"
rc=${PIPESTATUS[0]}
echo "== paso $1 · rc=$rc · $(date '+%H:%M:%S') · guardado en $F" | tee -a "$F"
exit $rc
