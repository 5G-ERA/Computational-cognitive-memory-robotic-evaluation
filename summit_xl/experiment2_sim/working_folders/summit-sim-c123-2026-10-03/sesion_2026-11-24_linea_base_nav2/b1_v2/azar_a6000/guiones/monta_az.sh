#!/bin/bash
# A6000, en el anfitrión · monta una copia del banco para «azar_a6000» (24-nov-2026):  bash monta_az.sh K  -> az_K, dominio 110+K
# Copia a6_0 (sólo lectura; sin corridas/, log/, params/), cambia ruta y dominio, hace configurable use_sim_time (USE_SIM),
# parchea sim2d.py (parche_sim.py de b1v1 y después parche_reloj.py) y pone ensayo_az.py, huella_b1.py y corre_az.sh.
set -eu
K=$1; D=$((110 + K)); A=$HOME/summit_banco_a6/prep_20261124_ajuste; T=$A/az_$K; G=$A/az_guiones
[ "$D" -ge 100 ] && [ "$D" -le 140 ] || { echo "dominio $D fuera de 100..140"; exit 1; }
[ -e $T ] && { echo "ya existe $T"; exit 1; }
mkdir $T
rsync -a --exclude corridas --exclude log --exclude params --exclude __pycache__ --exclude 'tanda_p.*' --exclude 'prueba.*' $A/a6_0/ $T/
mkdir -p $T/corridas $T/log $T/params
cd $T; sed -i "s#ajuste/a6_0#ajuste/az_$K#g; s#ROS_DOMAIN_ID=49#ROS_DOMAIN_ID=$D#g; s#use_sim_time:=false#use_sim_time:=\${USE_SIM:-false}#g" banco.sh
python3 $G/parche_sim.py sim2d.py; python3 $G/parche_reloj.py sim2d.py
cp $G/ensayo_az.py $G/huella_b1.py $T/
sed "s#__K__#$K#g; s#__D__#$D#g" $G/corre_az.sh > $T/corre_az.sh
echo "montado $T · dominio $D · banco.sh: $(grep -c "az_$K" banco.sh) rutas, $(grep -c "ROS_DOMAIN_ID=$D" banco.sh) dominio, $(grep -c 'USE_SIM' banco.sh) use_sim_time"
