#!/bin/bash
# Una travesía A→B del Summit con la POSICIÓN DE PRE-CRUCE PUESTA (la que sale de la calibración) y cruce con Nav2 básico.
# 23-nov-2026. Renxi: «a simple test, we can go for c3 with pre-crossing potion set» · «(a), con nav2».
#   ssh -t gpuedge 'bash ~/summit_sesiones/una_c3_20261123.sh T17 7 AXIAL LATERAL RUMBO_RAD [PAR]'
# AXIAL (m, negativo = antes de la puerta), LATERAL (m) y RUMBO (rad) respecto al eje del vano, como en los registros.
set -u
ID=${1:?id}; N=${2:?cuantas van hoy}; AXI=${3:?axial m}; LAT=${4:?lateral m}; RUM=${5:?rumbo rad}; PAR=${6:-A_a_B_nominal}
POSE=$(/usr/bin/python3 ~/summit_sesiones/pre_cruce_a_pose.py "$AXI" "$LAT" "$RUM") || { echo "no pude convertir la posición"; exit 2; }
echo ">>> posición de pre-cruce pedida: axial $AXI m · lateral $LAT m · rumbo $RUM rad  →  $POSE"
ssh -n -o BatchMode=yes -o ConnectTimeout=8 summit-wifi 'grep -q PRE_PUESTA ~/summit_ab_robusto.sh' \
  || { echo ">>> el robot NO lleva el guion con la posición de pre-cruce: lanza antes  bash ~/summit_sesiones/20261123/despliega.sh"; exit 3; }
cd ~/summit_sim2d_v2/R/F34_summit_real_C3 || exit 1
bash sombra_robot.sh corre --id "$ID" --condicion C3 --decisor prueba --corte alineado
rc=$?; [ $rc = 0 ] || { echo; echo ">>> LA SOMBRA NO SE ARMÓ (rc=$rc): NO se lanza la travesía. Pega esto a Claude."; exit 4; }
echo; echo ">>> $ID · PRE-CRUCE PUESTO + NAV2 BÁSICO: puede pararse o rozar en el marco. Natan PEGADO a la seta."
read -r -p ">>> robot QUIETO en A. ENTER lanza la travesía · Ctrl-C la cancela: " _
ssh -t summit-wifi "$POSE CRUCE_MODO=nav2 CORTE_MARCA=\$HOME/ab/CORTE_ALINEADO.json bash ~/summit_ab_robusto.sh lanza B"
sleep 5
bash ~/summit_sesiones/tras_travesia_20261123.sh "$ID" "$N" "$PAR"
echo; echo ">>> $ID terminada. Apunta si CRUZÓ y si rozó."
