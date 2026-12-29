#!/bin/bash
# Monta una copia del banco para el encargo «banco · detrás de la puerta» (24-nov-2026):  bash monta_dp.sh K  -> dp_K, dominio DDS 100+K
# Copia ~/summit_sesiones/prep_20261124_ajuste/principal SIN corridas/, log/ ni params/ (sólo lectura de principal); cambia ruta,
# dominio, BANCO_ID y el cyclone en banco.sh, corre_alt.sh y sonda_plan.sh (receta de objB y b1v1). Parchea sim2d.py (parche_sim.py
# de b1v1: semilla, latencia y «fricción»), copia ensayo.py y huella_b1.py (arnés b1v1) y pone en celda.py el objetivo B del robot
# (rumbo 148,5°, el de marcas.txt y el que mandó summit_ab.sh hoy) en lugar de −173,2°.
set -eu
K=$1; D=$((100 + K)); A=$HOME/summit_sesiones/prep_20261124_ajuste; T=$A/dp_$K; G=$A/dp_guiones
[ "$D" -ge 100 ] && [ "$D" -le 109 ] || { echo "dominio $D fuera de 100..109"; exit 1; }
[ -e $T ] && { echo "ya existe $T"; exit 1; }
mkdir $T
rsync -a --exclude corridas --exclude log --exclude params --exclude corridas_par --exclude corridas_par_B --exclude __pycache__ --exclude 'tanda_p.*' $A/principal/ $T/
mkdir -p $T/corridas $T/log $T/params $T/mundos
cd $T; mv cyclone_p49.xml cyclone_d$D.xml
sed -i "s#ajuste/principal#ajuste/dp_$K#g; s#ROS_DOMAIN_ID=49#ROS_DOMAIN_ID=$D#g; s#BANCO_ID=pral49#BANCO_ID=dp_$D#g; s#cyclone_p49.xml#cyclone_d$D.xml#g" banco.sh corre_alt.sh sonda_plan.sh
python3 $G/parche_sim.py sim2d.py > /dev/null
cp $G/ensayo.py $G/huella_b1.py $T/; cp $G/mundos/*.png $G/mundos/*.yaml $T/mundos/
python3 - <<'PY'
t = open("celda.py").read(); a = "B_XY = (0.362, -6.076); B_YAW = -173.2"
assert t.count(a) == 1; open("celda.py", "w").write(t.replace(a, "B_XY = (0.362, -6.076); B_YAW = 148.5"))
PY
sed "s#__K__#$K#g; s#__D__#$D#g" $G/corre_dp.sh > $T/corre_dp.sh
echo "$(grep -c "ROS_DOMAIN_ID=$D" banco.sh corre_alt.sh sonda_plan.sh | tr '\n' ' ') · B_YAW $(grep -o 'B_YAW = [-0-9.]*' celda.py | head -1) · montado $T (dominio $D)"
