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
$PY -I -B -c 'import sys, json, os; sys.path.insert(0, sys.argv[1]); from rt import config as CF, acta as AC, procedencia as PR; v, sal = sys.argv[2], sys.argv[3]; assert PR.sha(v) == AC.VISTA_D2A_SHA; ya = os.path.exists(sal); r = None if ya else CF.rangos_desde_vista([json.loads(l) for l in open(v) if l.strip()], pct=99.0); ya or open(sal, "x").write(json.dumps(dict(rango=r["rango"], procedimiento=r["procedimiento"], n=r["n"], vista_sha256=AC.VISTA_D2A_SHA), sort_keys=True) + "\n"); ya or os.chmod(sal, 0o444); print(PR.sha(sal), json.load(open(sal))["n"], "ya estaba: no se reescribe" if ya else "generado")' $RT $V/vistas/vista_D2-A.jsonl $RT/rango_D2A_p99.json
stat -c '%A %n' $RT/rango_D2A_p99.json                                          # -r--r--r--
