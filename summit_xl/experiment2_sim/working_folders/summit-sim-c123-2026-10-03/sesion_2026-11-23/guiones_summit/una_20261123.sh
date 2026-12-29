#!/bin/bash
# Una travesía A→B del Summit con corte alineado, en un solo comando (23-nov-2026). Se lanza desde el Mac:
#   ssh -t gpuedge 'bash ~/summit_sesiones/una_20261123.sh T10 2'      (id, y cuántas van hoy)
# Arma la sombra (decisor de prueba: no llama al modelo y no manda nada al robot), pide ENTER, lanza la travesía
# y, al acabar, trae el registro y pasa el manifiesto. El ENTER lo da Adrián con Natan junto al marco.
set -u
ID=${1:?id, p. ej. T10}; N=${2:?cuantas van hoy, p. ej. 2}
cd ~/summit_sim2d_v2/R/F34_summit_real_C3 || exit 1
bash sombra_robot.sh corre --id "$ID" --condicion C3 --decisor prueba --corte alineado
rc=$?; [ $rc = 0 ] || { echo; echo ">>> LA SOMBRA NO SE ARMÓ (rc=$rc): NO se lanza la travesía. Pega esto a Claude."; exit 4; }
while :; do
  echo; read -r -p ">>> $ID · robot QUIETO en A y Natan con la seta. ENTER lanza la travesía · Ctrl-C la cancela: " _
  ssh -t summit-wifi 'CORTE_MARCA=$HOME/ab/CORTE_ALINEADO.json bash ~/summit_ab_robusto.sh lanza B'
  rc=$?; [ $rc = 0 ] && break
  echo; echo ">>> la travesía NO salió (rc=$rc). Si pone DRIVES_NO_LISTOS, ENTER reintenta. Si pone AMCL_SIN_LOCALIZAR, Ctrl-C y localiza."
done
sleep 5
bash ~/summit_sesiones/tras_travesia_20261123.sh "$ID" "$N"
echo; echo ">>> $ID terminada. Vuelta a A con el mando; la siguiente: bash ~/summit_sesiones/una_20261123.sh T$(printf %02d $((10#${ID#T}+1))) $((N+1))"
