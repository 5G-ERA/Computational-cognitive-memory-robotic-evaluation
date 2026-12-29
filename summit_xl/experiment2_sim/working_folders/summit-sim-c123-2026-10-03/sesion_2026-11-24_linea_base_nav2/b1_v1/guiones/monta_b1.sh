#!/bin/bash
# Monta una copia del banco para el encargo «b1v1» (24-nov-2026):  bash monta_b1.sh K   -> b1v1_K, dominio DDS 79+K (80..91)
# Copia ~/summit_sesiones/prep_20261124_ajuste/principal SIN corridas/, log/ ni params/ (sólo lectura de principal) y cambia
# ruta, dominio y BANCO_ID en la copia. Parchea sim2d.py de la copia (parche_sim.py) y añade ensayo.py y corre_b1.sh.
set -eu
K=$1; D=$((79 + K)); A=$HOME/summit_sesiones/prep_20261124_ajuste; T=$A/b1v1_$K; G=$A/b1v1_guiones
[ "$D" -ge 80 ] && [ "$D" -le 91 ] || { echo "dominio $D fuera de 80..91"; exit 1; }
[ -e $T ] && { echo "ya existe $T"; exit 1; }
mkdir $T
rsync -a --exclude corridas --exclude log --exclude params --exclude corridas_par --exclude corridas_par_B --exclude __pycache__ --exclude 'tanda_p.*' $A/principal/ $T/
mkdir -p $T/corridas $T/log $T/params
cd $T; mv cyclone_p49.xml cyclone_b$D.xml
sed -i "s#ajuste/principal#ajuste/b1v1_$K#g; s#ROS_DOMAIN_ID=49#ROS_DOMAIN_ID=$D#g; s#BANCO_ID=pral49#BANCO_ID=b1v1_$D#g; s#cyclone_p49.xml#cyclone_b$D.xml#g" banco.sh corre_alt.sh sonda_plan.sh
python3 $G/parche_sim.py sim2d.py > /dev/null
cp $G/ensayo.py $G/huella_b1.py $T/
sed "s#__K__#$K#g; s#__D__#$D#g" $G/corre_b1.sh > $T/corre_b1.sh
echo "$(grep -c "ROS_DOMAIN_ID=$D" banco.sh corre_alt.sh | tr '\n' ' ') · montado $T (dominio $D)"
