#!/bin/bash
# Entorno de Python para real/ (el python3 del Mac no trae numpy/scipy/statsmodels/yaml). ~1 min, ~250 MB.
# Lo crea en el scratchpad que se le pase o en /tmp/real_venv; NO dentro de _agentes (no dejar venvs sueltos).
#   bash prepara_entorno.sh [DIR]   ->  luego:  DIR/bin/python3.13 estadistica/test_estadistica.py
set -eu
V=${1:-/tmp/real_venv}; D=$(cd "$(dirname "$0")" && pwd)
/opt/homebrew/bin/python3.13 -m venv "$V" && "$V/bin/python3.13" -m pip install -q -r "$D/requisitos.txt"
"$V/bin/python3.13" -c "import numpy, scipy, statsmodels, yaml; print('entorno listo:', '$V')"
