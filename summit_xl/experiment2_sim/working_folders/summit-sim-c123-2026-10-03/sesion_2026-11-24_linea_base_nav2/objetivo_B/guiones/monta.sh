#!/bin/bash
# Monta una copia del banco para el encargo «objetivo-B» (24-nov-2026):  bash monta.sh K   -> objB_K, dominio DDS 59+K
# Copia ~/summit_sesiones/prep_20261124_ajuste/principal SIN corridas/, log/ ni params/ y cambia ruta, dominio y BANCO_ID.
# Parches sobre la copia (nunca sobre principal):
#   celda.py     apunta t0_pared (hora de pared del envío del objetivo) y, con FIN_CRUCE=1, cancela el objetivo cuando la
#                huella entera lleva 0,30 m pasada el umbral (4 esquinas con y <= -4,575, con la VERDAD del simulador)
#   corre_alt.sh arranca reg.py (registro pasivo) junto a celda.py y lo mata por PID al acabar
set -eu
K=$1; D=$((59 + K)); A=$HOME/summit_sesiones/prep_20261124_ajuste; T=$A/objB_$K; G=$2
[ -e $T ] && { echo "ya existe $T"; exit 1; }
mkdir $T
rsync -a --exclude corridas --exclude log --exclude params --exclude corridas_par --exclude __pycache__ --exclude 'tanda_p.*' $A/principal/ $T/
mkdir -p $T/corridas $T/log $T/params
cd $T; mv cyclone_p49.xml cyclone_o$D.xml
sed -i "s#ajuste/principal#ajuste/objB_$K#g; s#ROS_DOMAIN_ID=49#ROS_DOMAIN_ID=$D#g; s#BANCO_ID=pral49#BANCO_ID=objB$D#g; s#cyclone_p49.xml#cyclone_o$D.xml#g" banco.sh corre_alt.sh sonda_plan.sh
cp $G/reg.py $G/ana.py $T/
python3 - <<'PY'
t = open("celda.py").read()
a = 'res = gh.get_result_async(); t0 = time.time(); tm = 0.0'
assert t.count(a) == 1; t = t.replace(a, a + '; d["t0_pared"] = round(t0, 2)')
a = '            if res.done():\n'
assert t.count(a) == 1
t = t.replace(a, '            if FIN_CRUCE and self.verdad and huella_pasada(*self.verdad):\n'
                 '                gh.cancel_goal_async(); d["estado"] = "FIN_CRUCE"; break\n' + a)
a = 'ESTADOS = {4: "SUCCEEDED", 5: "CANCELED", 6: "ABORTED"}\n'
assert t.count(a) == 1
t = t.replace(a, a + 'import os\nFIN_CRUCE = os.environ.get("FIN_CRUCE") == "1"\n\n\n'
              'def huella_pasada(x, y, yaw):\n'
              '    s, c = math.sin(math.radians(yaw)), math.cos(math.radians(yaw))\n'
              '    return max(y + a * s + b * c for a, b in ((0.361, -0.3065), (0.361, 0.3065), (-0.361, 0.3065), (-0.361, -0.3065))) <= PLANO_Y - 0.30\n')
open("celda.py", "w").write(t)
t = open("corre_alt.sh").read()
a = '( cd $B && nice -n 10 python3 $B/$CELDA'
assert t.count(a) == 1
t = t.replace(a, 'nice -n 10 python3 $B/reg.py $C/$NOMBRE.reg.csv ${REG:-} > $C/$NOMBRE.reg.log 2>&1 < /dev/null & REGPID=$!\n' + a)
a = '{ echo "--- mensajes de Nav2 en la celda'
assert t.count(a) == 1
t = t.replace(a, 'kill $REGPID 2>/dev/null\n' + a)
open("corre_alt.sh", "w").write(t)
PY
grep -c "ROS_DOMAIN_ID=$D" banco.sh corre_alt.sh sonda_plan.sh | tr '\n' ' '; echo "· montado $T (dominio $D)"
