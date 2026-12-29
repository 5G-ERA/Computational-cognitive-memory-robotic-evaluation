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
echo '== estado ANTES (test -e de rutas nombradas; nada se lista)'
for r in $A/actas $F8 $RT/congelado.json $A/d4/registro_aperturas_D4.jsonl $A/rt_D4_sellado $A/paquete_a6000 $A/bucle_F8.out $A/DEVUELTO_F8.tar $A/devoluciones_a6000.jsonl $A/d4/EVALUACION_FINAL_CONGELADA.json $A/d4/resultados_D4_sellados $A/rva_1/rt_D4_sellado $A/rvg_1/rt_D4_sellado; do if test -e $r; then echo "EXISTE   $r"; else echo "no existe $r"; fi; done
echo '== mkdir'
mkdir -p $A/actas $F8
stat -c '%A %U %y %n' $A/actas $F8
