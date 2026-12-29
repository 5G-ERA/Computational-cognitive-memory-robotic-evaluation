#!/bin/bash
# A6000 · monta una copia del banco para «b1v1» (24-nov-2026):  bash monta_a6.sh K  -> b1v1a_K
# Copia a6_0 (sólo lectura; sin corridas/, log/, params/), cambia la ruta, parchea sim2d.py y pone ensayo.py y corre_b1.sh.
# Cada copia corre en su contenedor (red propia), así que el dominio sigue siendo el 49 de a6_0.
set -eu
K=$1; A=$HOME/summit_banco_a6/prep_20261124_ajuste; T=$A/b1v1a_$K; G=$A/b1v1_guiones
[ -e $T ] && { echo "ya existe $T"; exit 1; }
mkdir $T
rsync -a --exclude corridas --exclude log --exclude params --exclude __pycache__ --exclude 'tanda_p.*' --exclude 'prueba.*' $A/a6_0/ $T/
mkdir -p $T/corridas $T/log $T/params
cd $T; sed -i "s#ajuste/a6_0#ajuste/b1v1a_$K#g" banco.sh corre_alt.sh sonda_plan.sh
python3 $G/parche_sim.py sim2d.py > /dev/null
cp $G/ensayo.py $G/huella_b1.py $T/
sed "s#__K__#$K#g; s#__D__#49#g; s#b1v1_\$K#b1v1a_\$K#g; s#cyclone_b\$D.xml#cyclone_p49.xml#g; s#BANCO_ID=b1v1_\$D#BANCO_ID=pral49#g" $G/corre_b1.sh > $T/corre_b1.sh
sed -i "s#ajuste/b1v1_\$K#ajuste/b1v1a_\$K#g" $T/corre_b1.sh
sed "s#b1v1_\$K#b1v1a_\$K#g" $G/cola.sh > $T/cola.sh
echo "montado $T · $(grep -c "b1v1a_$K" banco.sh) rutas en banco.sh · corre_b1: $(grep -m1 '^B=' corre_b1.sh)"
