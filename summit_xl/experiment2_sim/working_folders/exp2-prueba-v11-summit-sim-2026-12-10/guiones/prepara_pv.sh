#!/bin/bash
# 10-dic-2026 · Prueba de la v1.1 en el Summit simulado. Monta en gpuedge una copia de los guiones de la recogida del
# 26-nov (rv_guiones → pv_guiones) con TRES cambios de nombre y nada más: la carpeta de guiones (rv_guiones → pv_guiones),
# el prefijo de los bancos (rvg_ → pvg_) y la base del dominio de red (180 → 170). Lo demás, byte a byte. No toca
# rv_guiones, los rvg_K ni nada de la recogida. No corre ningún ensayo.
set -eu
A=$HOME/summit_sesiones/prep_20261124_ajuste; G=$A/rv_guiones; P=$A/pv_guiones
[ -e $P ] && { echo "ya existe $P"; exit 1; }
mkdir -p $P/params $P/listas $P/lotes $P/colas
for f in analiza_rc.py analiza_v3.py ensayo.py ensayo_rc.py ensayo_v2.py huella_b1.py parche_sim.py plan_rc.py salud_rc.py; do cp -p $G/$f $P/$f; done
cp -p $G/params/A1.yaml $G/params/MANIFIESTO.json $P/params/
sed 's#rv_guiones#pv_guiones#g; s#rvg_#pvg_#g' $G/bucle_rc.py > $P/bucle_rc.py
sed 's#rv_guiones#pv_guiones#g' $G/corre_rc.sh > $P/corre_rc.sh
sed 's#rv_guiones#pv_guiones#g' $G/cola_rc.sh > $P/cola_rc.sh
sed 's#rv_guiones#pv_guiones#g; s#COPIA=rvg_\$K; D=\$((180 + K))#COPIA=pvg_$K; D=$((170 + K))#' $G/monta_rc.sh > $P/monta_rc.sh
grep -q 'COPIA=pvg_$K; D=$((170 + K))' $P/monta_rc.sh || { echo "monta_rc.sh: no se pudo cambiar el nombre del banco"; exit 1; }
echo "--- idénticos (sha de origen = sha de copia):"
for f in analiza_rc.py analiza_v3.py ensayo.py ensayo_rc.py ensayo_v2.py huella_b1.py parche_sim.py plan_rc.py salud_rc.py params/A1.yaml params/MANIFIESTO.json; do
  [ "$(sha256sum < $G/$f)" = "$(sha256sum < $P/$f)" ] && echo "  = $f" || { echo "  DISTINTO $f"; exit 1; }
done
echo "--- cambiados (líneas distintas / líneas del fichero):"
for f in bucle_rc.py corre_rc.sh cola_rc.sh monta_rc.sh; do
  echo "  $f: $(diff $G/$f $P/$f | grep -c '^>') / $(wc -l < $P/$f)"
done
echo "--- líneas cambiadas, tal cual quedan:"
for f in bucle_rc.py corre_rc.sh cola_rc.sh monta_rc.sh; do diff $G/$f $P/$f | grep '^>' | cut -c1-150 | sed "s#^#  [$f] #"; done
