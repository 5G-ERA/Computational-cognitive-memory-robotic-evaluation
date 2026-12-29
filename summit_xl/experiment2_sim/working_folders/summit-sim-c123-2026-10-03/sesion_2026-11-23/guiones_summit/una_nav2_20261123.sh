#!/bin/bash
# Una travesía A→B del Summit con corte alineado y CRUCE CON NAV2 BÁSICO, en un solo comando (23-nov-2026).
# Renxi, 23-nov: «basic nav2 with nothing optimizing the door crossing». Se lanza desde el Mac:
#   ssh -t gpuedge 'bash ~/summit_sesiones/una_nav2_20261123.sh T11 3'      (id, y cuántas van hoy)
# Igual que una_20261123.sh hasta el corte alineado; después cruza Nav2 con mapa y AMCL (CRUCE_MODO=nav2), sin cruza_vano.
set -u
ID=${1:?id, p. ej. T11}; N=${2:?cuantas van hoy, p. ej. 3}
ssh -n -o BatchMode=yes -o ConnectTimeout=8 summit-wifi 'grep -q CRUCE_MODO ~/summit_ab_robusto.sh' \
  || { echo ">>> el robot NO lleva el guion con el cruce de Nav2: lanza antes  bash ~/summit_sesiones/20261123/despliega.sh"; exit 3; }
cd ~/summit_sim2d_v2/R/F34_summit_real_C3 || exit 1
bash sombra_robot.sh corre --id "$ID" --condicion C3 --decisor prueba --corte alineado
rc=$?; [ $rc = 0 ] || { echo; echo ">>> LA SOMBRA NO SE ARMÓ (rc=$rc): NO se lanza la travesía. Pega esto a Claude."; exit 4; }
echo; echo ">>> $ID · CRUCE CON NAV2 BÁSICO: puede pararse o rozar en el marco. Natan PEGADO a la seta."
read -r -p ">>> robot QUIETO en A. ENTER lanza la travesía · Ctrl-C la cancela: " _
ssh -t summit-wifi 'CRUCE_MODO=nav2 CORTE_MARCA=$HOME/ab/CORTE_ALINEADO.json bash ~/summit_ab_robusto.sh lanza B'
sleep 5
bash ~/summit_sesiones/tras_travesia_20261123.sh "$ID" "$N"
echo; echo ">>> $ID terminada. Apunta si CRUZÓ y si rozó. Vuelta a A con el mando; la siguiente:"
echo "    ssh -t gpuedge 'bash ~/summit_sesiones/una_nav2_20261123.sh T$(printf %02d $((10#${ID#T}+1))) $((N+1))'"
