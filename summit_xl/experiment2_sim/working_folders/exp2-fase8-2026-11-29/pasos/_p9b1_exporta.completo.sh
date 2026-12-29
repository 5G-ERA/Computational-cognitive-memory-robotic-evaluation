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
nice -n 15 $PY -I -B $A/d4/lector_d4.py exporta --acta $ACTA --acta-sha $SHA --maquina a6000 --salida $A/paquete_a6000
echo "== rc de exporta: $?"
PSHA=$(sha256sum $A/paquete_a6000/EXPORTADO.json | cut -c1-64); echo $PSHA      # = «paquete_sha256» de la fila; Adrián lo apunta
echo '== fila listas_exportadas del registro de gpuedge (sólo su huella)'
grep -o '"resultado": "listas_exportadas".*' $A/d4/registro_aperturas_D4.jsonl | grep -o '"paquete_sha256": "[0-9a-f]*"'
echo '== nombres del paquete (un nivel) y tamaño'
ls $A/paquete_a6000 | head -30
du -sh $A/paquete_a6000 | cut -f1
