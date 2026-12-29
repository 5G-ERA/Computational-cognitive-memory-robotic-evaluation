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
DSHA=ba58f57046b98349cdda8e42fe11b33a68e0abff5eae6d89eaacb571776d7cf5                    # paso 8b: la huella de la lista del despliegue (medida en gpuedge a las 16:22:34 GMT)
PSHA=e14b9ebd6b4051011ced2239c0d8790bdd3ed0b8eae59d089876dc9ba991b109                    # paso 9b: la huella del paquete de la A6000 (= «paquete_sha256» de la fila del registro)
TSHA=71599fb2c7079c96a7abfdebeaf5a03e103884b0f37243fd068730c1cc1deaab                    # paso 9d: la huella del tar devuelto por la A6000 (igual en las dos máquinas)
# ---- paso
date '+%F %T %Z'
nice -n 15 $PY -B $RT/devuelve_a6000.py recibe --acta $ACTA --acta-sha $SHA --tar $A/DEVUELTO_F8.tar --tar-sha $TSHA
echo "== rc de recibe: $?"
date '+%F %T %Z'
echo '== llegaron los sellados de la A6000 (test -d, sin listar)'
for k in 1 2 3 4 5 6 7 8; do test -d $A/rva_$k/rt_D4_sellado && echo "está rva_$k/rt_D4_sellado" || echo "FALTA rva_$k/rt_D4_sellado"; done
test -e $A/devoluciones_a6000.jsonl && cut -c1-300 $A/devoluciones_a6000.jsonl | tail -2
