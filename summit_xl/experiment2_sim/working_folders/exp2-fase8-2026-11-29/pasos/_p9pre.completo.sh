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
# ---- paso
date '+%F %T %Z'
echo '== gpuedge'
pgrep -af ros2-daemon; echo "rc de pgrep ros2-daemon: $? (1 = vacío)"
pgrep -af bucle_rt.py; echo "rc de pgrep bucle_rt.py: $? (1 = ninguno)"
ps -o pid,lstart,comm -p 943642,943644
ps -o pid,pcpu,etime,comm -p 3517
uptime
ls -la $A/bucle* 2>&1 | head -12
echo '== A6000'
ssh -n $AX "date '+%F %T %Z'; pgrep -af 'ros2[-]daemon'; echo rc_pgrep_ros2=\$?; docker ps --format '{{.Names}} {{.Status}}'; echo fin_docker_ps; pgrep -af 'bucle[_]rt'; echo rc_pgrep_bucle=\$?; uptime; test -e ~/summit_banco_a6/prep_20261124_ajuste/rt_D4_sellado && echo 'EXISTE rt_D4_sellado en la A6000' || echo 'no existe rt_D4_sellado en la A6000'; test -e ~/summit_banco_a6/prep_20261124_ajuste/actas/acta_evaluacion.json && sha256sum ~/summit_banco_a6/prep_20261124_ajuste/actas/acta_evaluacion.json ~/summit_banco_a6/prep_20261124_ajuste/rt_runtime/congelado.json"
