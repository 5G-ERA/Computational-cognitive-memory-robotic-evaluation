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
# variables de sesión de la fase 8 (29-nov-2026)
SHA=0061dea0db3ed781cb7340f6c3733b6b3171686f38c433a1a58f37fef3ee847b                     # paso 7: la huella del acta, leída del ancla del vault
# ---- paso
date '+%F %T %Z'
nice -n 15 $PY -B $RT/despliega_a6000.py lista --acta $ACTA --acta-sha $SHA --salida $A/actas/DESPLIEGUE_A6000.txt
echo "== rc de lista: $?"
DSHA=$(sha256sum $A/actas/DESPLIEGUE_A6000.txt | cut -c1-64); echo $DSHA           # Adrián lo apunta
echo '== cabecera y recuento de la lista'
grep -c '' $A/actas/DESPLIEGUE_A6000.txt
grep '^#' $A/actas/DESPLIEGUE_A6000.txt | head -30
echo '== rutas con nombre vetado en la lista (tiene que salir 0)'
grep -v '^#' $A/actas/DESPLIEGUE_A6000.txt | grep -c -i -E 'reserva|sellad|D4_|/d4/|registro_aperturas|privado|vistas/|datos/' || true
