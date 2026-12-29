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
nice -n 15 $PY -B $RT/escribe_acta.py --salida $ACTA --tipo evaluacion \
  --nota "acta de evaluación de la fase 8 · Adrián, $(date '+%F %H:%M %Z')" \
  --rt $RT --runtime-config $RT/config_runtime_p99_D2A.json --rango $RT/rango_D2A_p99.json --rango-origen "D2-A p99" \
  --vista-d2a $V/vistas/vista_D2-A.jsonl \
  --banco $A/rvg_1 --banco $A/rvg_2 --banco $A/rvg_3 --banco $A/rvg_4 \
  --banco $A/rva_1 --banco $A/rva_2 --banco $A/rva_3 --banco $A/rva_4 --banco $A/rva_5 --banco $A/rva_6 --banco $A/rva_7 --banco $A/rva_8 \
  --guiones $A/rv_guiones \
  --holgura-zona cruce --py-rt $PY \
  --politica B1 \
  --politica C2.5=$A/c25/congelado_E0/c25_congelado.joblib \
  --c25-sha 2a7d854c970f293d284064cecdca606118cb6202efa2a7cac289cde8b289f5fd \
  --politica C2=$K/C2/corridas/C2_E0/politica_consenso_C2.json --prep C2=$V/c2_preparado/prep_C2_v2 \
  --mensajes-sha C2=fdb7dd9ee77cd728faf657fd70211d4a0ff61ab613aa863906b6bf26f61dd8c1 \
  --historica C2=$K/C2/escalera_C2_E1/ESCALERA_C2.json \
  --politica C3=$K/C3/corridas/C3_E0/politica_consenso_C3.json --prep C3=$L/recorte_C3/prep_C3_recorte \
  --ccm C3=$V/c3_preparado/ccm_entrada_v2.json \
  --mensajes-sha C3=574ccf37962bf13f9c292226e0b5f6e833f1992ea2414f5d9092e45c7e388548 \
  --llm-comun-validada C3=$A/llm/llm_comun.py.antes_20261128r \
  --historica C3=$L/real/C3/escalera_C3_E1/ESCALERA_C3.json \
  --documento-c3 $L/recorte_C3/DESVIACION_RECORTE_C3.md --documento-c3 $L/recorte_C3/real/INFORME_C3_RECORTE.md \
  --documento-c3 $L/recorte_C3/real/C3/escalera_C3/ESCALERA_C3.json \
  --documento-modelo $MT/DESVIACION_MANTLE.md --documento-modelo $K/INFORME_K25.md \
  --documento-modelo $MT/regla_B/DESVIACION_REGLA_B.md --documento-modelo $MT/AUTORIZACION_ADRIAN_2026-11-28_regla_B.md \
  --documento-modelo $K/C2/escalera_C2_reglaB/ESCALERA_C2.json --documento-modelo $K/C3/escalera_C3/ESCALERA_C3.json \
  --llm-comun-sha 91ef27af9a0d31e7d08a51be22b377ed69fc3ac12dd53cb86363c6ff4b23dcb6 \
  --d4-generado --d4-tar-sha d8086dfb4d0d6d6b1346828fc962220a89a551d739eec70bf23d013299f22c36 \
  --d4-ancla 49bc51cb31a8fadd140d0e4afb5ba23e4203e830982790f7cc8c7a8de762c447 --d4-ensayos 202 \
  --d4-etiqueta-guiones $A/rv_guiones --d4-etiqueta-mapas $A/actas/MAPAS_ETIQUETA.json --d4-etiqueta-python /usr/bin/python3 \
  --revisados $RT/revisados.json --procedimiento $RT/PROCEDIMIENTO_ACTA.md
echo "== rc de escribe_acta: $?"
date '+%F %T %Z'
test -e $ACTA && stat -c '%A %s bytes %y %n' $ACTA || echo 'NO HAY ACTA ESCRITA'
