mkdir -p $A/actas $F8
printf '{"gpuedge": {"MUNDO_B1": "%s", "MAPA_NAV": "%s"}, "a6000": {"MUNDO_B1": "%s", "MAPA_NAV": "%s"}}\n' \
  $A/rvg_1/mapa_fino/mapa_25mm_vano.yaml $A/rvg_1/mapa_robot/rbk_2026_09_17_16_23_20.yaml \
  $A/rvg_1/mapa_fino/mapa_25mm_vano.yaml $A/rvg_1/mapa_robot/rbk_2026_09_17_16_23_20.yaml > $A/actas/MAPAS_ETIQUETA.json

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
