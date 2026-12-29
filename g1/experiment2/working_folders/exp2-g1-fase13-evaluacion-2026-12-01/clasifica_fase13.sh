#!/bin/bash
# Clasifica la fase 13 con el clasificador de la fase 10, comprobando ANTES las huellas del clasificador, de las dos medidas de
# distancia y del mundo de las paredes (ADENDA_FASE13_2.md 3, L-k). En el Mac.
#   clasifica_fase13.sh CARPETA_DEL_CONJUNTO SALIDA.jsonl
D=${1:?uso: clasifica_fase13.sh CARPETA_DEL_CONJUNTO SALIDA.jsonl}; S=${2:?falta SALIDA.jsonl}
F10=/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-fase10-sim-2026-11-30
H=/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-gemelo-lazo-2026-11-30
comprueba() { [ "$(shasum -a 256 "$1" | cut -c1-64)" = "$2" ] || { echo "PARAR: $1 no es el fijado"; exit 1; }; }
comprueba "$F10/analiza_fase10_rapido.py" 5d76a71bcacd1ab7cf11bedb38316b50a959c7d3a37f9adb227092fe9e29f176
comprueba "$F10/dist_marco_rapido.py" c3f3519cdb7ee3b98f121c5f01e4d3bbef27cc901fbf9cf2515816b4dd135a4e
comprueba "$H/humo_run2/dist_marco.py" 9338eb3f0fdfa1ed0fc5efc9dcccc71d074e8e3899d965f332a0aefd4beb1862
comprueba "$H/fuentes_gpuedge/gemelo_g1_sim/lab.world" 842cc78c5d64e4a6cd2b4ca7cd5ced136b45e554913755b2fc601923e5ca3d38
echo "clasificador, medidas y mundo: casan"
exec nice -n 15 /usr/bin/python3 -I -B "$F10/analiza_fase10_rapido.py" "$D" "$S"
