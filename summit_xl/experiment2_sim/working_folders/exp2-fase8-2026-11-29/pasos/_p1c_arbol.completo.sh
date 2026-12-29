#!/bin/bash
A=$HOME/summit_sesiones/prep_20261124_ajuste                    # la raíz del runtime en gpuedge
RT=$A/rt_runtime                                               # el runtime (congelado.json va aquí)
PY=$A/venv_c25/bin/python                                       # el PY_RT del acta (Python 3.10.12)
V=$HOME/summit_sesiones/sesion_2026-11-26_recogida_v2           # el material de la recogida, en SÓLO LECTURA
L=$V/c2c3_local
MT=$V/c2c3_mantle                                               # los papeles del modelo externo y de la regla B (RONDA 24)
K=$MT/kimi-k2.5/real                                            # las corridas de Kimi K2.5 (la C2 de la regla B y la C3) y sus escaleras
ACTA=$A/actas/acta_evaluacion.json                              # fuera del runtime (escribe_acta se niega dentro)
F8=$A/fase8                                                     # filas e informe del §13.2
AX=icra@<lan-ip>                                           # la A6000 vista desde gpuedge (RONDA 22; ver abajo)
PA=/usr/bin/python3.10                                          # el python del sistema de la A6000: sólo para «comprueba» (RONDA 22)
PV=venv_c25/bin/python                                          # el python del anfitrión de la A6000 para el bucle y la vuelta: el venv
                                                                # del PY_RT desplegado allí (relativo a la raíz; RONDA 22, m-6)
export PYTHONDONTWRITEBYTECODE=1
cd $A                                                           # TODAS las órdenes, desde aquí
# ---- paso
date '+%F %T %Z'
echo "== arbol de: \$K/C2/corridas/C2_E0"
$PY -I -B -c 'import sys; sys.path.insert(0, sys.argv[1]); from rt import procedencia as PR; print(PR.arbol(sys.argv[2]))' $RT $K/C2/corridas/C2_E0
echo "== arbol de: \$V/c2_preparado/prep_C2_v2"
$PY -I -B -c 'import sys; sys.path.insert(0, sys.argv[1]); from rt import procedencia as PR; print(PR.arbol(sys.argv[2]))' $RT $V/c2_preparado/prep_C2_v2
echo "== arbol de: \$K/C3/corridas/C3_E0"
$PY -I -B -c 'import sys; sys.path.insert(0, sys.argv[1]); from rt import procedencia as PR; print(PR.arbol(sys.argv[2]))' $RT $K/C3/corridas/C3_E0
echo "== arbol de: \$L/recorte_C3/prep_C3_recorte"
$PY -I -B -c 'import sys; sys.path.insert(0, sys.argv[1]); from rt import procedencia as PR; print(PR.arbol(sys.argv[2]))' $RT $L/recorte_C3/prep_C3_recorte
echo '== sha sueltos'
sha256sum $V/c3_preparado/ccm_entrada_v2.json $V/vistas/vista_D2-A.jsonl $RT/rango_D2A_p99.json
sha256sum $MT/DESVIACION_MANTLE.md $MT/AUTORIZACION_ADRIAN_2026-11-28_regla_B.md $MT/regla_B/DESVIACION_REGLA_B.md $K/INFORME_K25.md \
  $K/C2/escalera_C2_E1/ESCALERA_C2.json $K/C2/escalera_C2_reglaB/ESCALERA_C2.json $K/C3/escalera_C3/ESCALERA_C3.json \
  $A/llm/llm_comun.py $A/llm/llm_comun.py.antes_20261128r
