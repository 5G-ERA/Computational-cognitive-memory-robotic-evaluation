#!/bin/bash
# 10-dic-2026 · Lo mismo que prepara_pv.sh, en la A6000: copia de los guiones de la recogida del 26-nov (rv_guiones →
# pv_guiones) con sólo cambios de nombre: carpeta de guiones, prefijo de los bancos (rva_ → pva_) y base del dominio de red
# (190 → 150). No toca rv_guiones ni los rva_K. No corre ningún ensayo.
set -eu
A=$HOME/summit_banco_a6/prep_20261124_ajuste; G=$A/rv_guiones; P=$A/pv_guiones
[ -e $P ] && { echo "ya existe $P"; exit 1; }
mkdir -p $P/params $P/listas $P/lotes $P/colas
for f in analiza_rc.py analiza_v3.py ensayo.py ensayo_rc.py ensayo_v2.py huella_b1.py parche_sim.py plan_rc.py salud_rc.py; do cp -p $G/$f $P/$f; done
cp -p $G/params/A1.yaml $G/params/MANIFIESTO.json $P/params/
sed 's#rv_guiones#pv_guiones#g; s#\brva_#pva_#g' $G/bucle_rc.py > $P/bucle_rc.py   # \b: sin él, «reserva_» pasaba a «resepva_» (corregido el 10-dic antes de correr nada)
sed 's#rv_guiones#pv_guiones#g' $G/corre_rc.sh > $P/corre_rc.sh
sed 's#rv_guiones#pv_guiones#g' $G/cola_rc.sh > $P/cola_rc.sh
sed 's#rv_guiones#pv_guiones#g; s#COPIA=rva_\$K; D=\$((190 + K))#COPIA=pva_$K; D=$((150 + K))#' $G/monta_rc.sh > $P/monta_rc.sh
grep -q 'COPIA=pva_$K; D=$((150 + K))' $P/monta_rc.sh || { echo "monta_rc.sh: no se pudo cambiar el nombre del banco"; exit 1; }
for f in analiza_rc.py analiza_v3.py ensayo.py ensayo_rc.py ensayo_v2.py huella_b1.py parche_sim.py plan_rc.py salud_rc.py params/A1.yaml params/MANIFIESTO.json; do
  [ "$(sha256sum < $G/$f)" = "$(sha256sum < $P/$f)" ] || { echo "  DISTINTO $f"; exit 1; }
done; echo "11 ficheros idénticos"
for f in bucle_rc.py corre_rc.sh cola_rc.sh monta_rc.sh; do echo "  $f: $(diff $G/$f $P/$f | grep -c '^>') líneas cambiadas de $(wc -l < $P/$f)"; done
for f in bucle_rc.py monta_rc.sh; do diff $G/$f $P/$f | grep '^>' | cut -c1-170 | sed "s#^#  [$f] #"; done
