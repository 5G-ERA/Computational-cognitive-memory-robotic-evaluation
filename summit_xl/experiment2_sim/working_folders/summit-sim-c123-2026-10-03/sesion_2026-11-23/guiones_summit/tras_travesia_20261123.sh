#!/bin/bash
# Tras una travesía con corte alineado (10-nov-2026; copia para el 17-nov con el lote del dia y el par como tercer argumento): espera a que acabe, trae el registro, guarda la marca y el acuse
# antes de que la siguiente los borre, pasa el manifiesto y da el recuento. Sólo copia y lee; no manda nada al robot.
#   tras_travesia.sh T05 [intentadas]
set -u
ID=${1:?id}; N=${2:-}; PAR=${3:-A_a_B_nominal}
S=/home/ros/summit_sesiones/sombra/sombra_20261123
for i in $(seq 1 60); do
  V=$(timeout 10 ssh -o BatchMode=yes summit-wifi "pgrep -f \"[s]ummit_ab_robusto.sh corre\" | wc -l" 2>/dev/null)
  [ "${V:-1}" = 0 ] && break; sleep 5
done
L=$(timeout 10 ssh -o BatchMode=yes summit-wifi "ls -dt ~/ab/robusto_2026* | head -1")
echo "travesía: $L"; timeout 10 ssh -o BatchMode=yes summit-wifi "grep -E \"2b\\)|acuse|ACUSE|=== FIN|DRIVES|NO_\" $L/log.txt | cut -c1-110"
cd /home/ros/summit_sim2d_v2/R/F34_summit_real_C3 && bash sombra_robot.sh trae 2>&1 | tail -1
mkdir -p $S/marcas $S/robusto
scp -q summit-wifi:ab/CORTE_ALINEADO.json $S/marcas/$ID.json 2>/dev/null; scp -q summit-wifi:ab/CORTE_ALINEADO.json.acuse $S/marcas/$ID.json.acuse 2>/dev/null
rsync -a "summit-wifi:${L#/home/robot/}" $S/robusto/ 2>/dev/null
cd /home/ros/summit_sim2d_v2/R
M=""; [ -f $S/marcas/$ID.json ] && M="--marca $S/marcas/$ID.json"
python3 F34_summit_real_C3/manifiesto_corte.py $S/$ID --contexto summit_physical --par $PAR $M --cuenta $S/logs/sombra_20261123_${ID}_cuenta.json > /tmp/man_$ID.json; echo "rc_manifiesto=$?"
python3 - /tmp/man_$ID.json $S/$ID/MANIFIESTO_CORTE.json <<PY
import json,sys
d=json.load(open(sys.argv[1])); m=json.load(open(sys.argv[2]))
print(d["traversal_id"], d["estado"]); print(" derivados", d["derivados_s"])
malas={g:{k:v for k,v in c.items() if v is False} for g,c in d["comprobaciones"].items()}
print(" comprobaciones en False:", {g:v for g,v in malas.items() if v} or "ninguna")
print(" integridad:", d["comprobaciones"]["integridad"]["ordenes_de_la_sombra"], "| acuse:", d["comprobaciones"]["integridad"]["acuse"])
print(" validez:", {k:m["validez_percepcion"][k] for k in ("enclavamiento_del_vigilante_de_la_sombra","sigma_xy_m","sigma_yaw_rad")})
PY
python3 F34_summit_real_C3/manifiesto_corte.py --lote $S ${N:+--intentadas $N} | tr -d "\n"; echo
