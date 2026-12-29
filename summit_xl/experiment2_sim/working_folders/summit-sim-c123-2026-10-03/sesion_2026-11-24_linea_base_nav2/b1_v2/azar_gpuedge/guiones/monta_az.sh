#!/bin/bash
# Encargo «azar_gpuedge» (24-nov-2026). Copia de monta_b1.sh con otro nombre y otros dominios:
#   bash monta_az.sh K   -> azg_K, dominio DDS 100+K (101..112)
# Copia principal SIN corridas/, log/ ni params/ (sólo lectura de principal), cambia ruta, dominio y BANCO_ID,
# parchea sim2d.py de la copia (parche_sim.py de b1v1, sin tocar) y pone ensayo.py, ensayo_az.py, huella_b1.py y corre_az.sh.
set -eu
K=$1; D=$((100 + K)); A=$HOME/summit_sesiones/prep_20261124_ajuste; T=$A/azg_$K; G=$A/azg_guiones
[ "$D" -ge 101 ] && [ "$D" -le 112 ] || { echo "dominio $D fuera de 101..112"; exit 1; }
[ -e $T ] && { echo "ya existe $T"; exit 1; }
mkdir $T
rsync -a --exclude corridas --exclude log --exclude params --exclude corridas_par --exclude corridas_par_B --exclude __pycache__ --exclude 'tanda_p.*' $A/principal/ $T/
mkdir -p $T/corridas $T/log $T/params
cd $T; mv cyclone_p49.xml cyclone_b$D.xml
sed -i "s#ajuste/principal#ajuste/azg_$K#g; s#ROS_DOMAIN_ID=49#ROS_DOMAIN_ID=$D#g; s#BANCO_ID=pral49#BANCO_ID=azg_$D#g; s#cyclone_p49.xml#cyclone_b$D.xml#g" banco.sh corre_alt.sh sonda_plan.sh
python3 $G/parche_sim.py sim2d.py > /dev/null
cp $G/ensayo.py $G/ensayo_az.py $G/huella_b1.py $T/
sed "s#__K__#$K#g; s#__D__#$D#g" $G/corre_az.sh > $T/corre_az.sh
echo "$(grep -c "ROS_DOMAIN_ID=$D" banco.sh corre_alt.sh | tr '\n' ' ') · montado $T (dominio $D)"
