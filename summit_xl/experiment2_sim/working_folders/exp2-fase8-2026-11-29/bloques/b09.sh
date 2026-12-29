# gpuedge, para cada carpeta de la tabla (en el Mac, lo mismo con la ruta del Mac y el python de c25/.venv)
$PY -I -B -c 'import sys; sys.path.insert(0, sys.argv[1]); from rt import procedencia as PR; print(PR.arbol(sys.argv[2]))' $RT CARPETA
sha256sum $V/c3_preparado/ccm_entrada_v2.json $V/vistas/vista_D2-A.jsonl $RT/rango_D2A_p99.json
sha256sum $MT/DESVIACION_MANTLE.md $MT/AUTORIZACION_ADRIAN_2026-11-28_regla_B.md $MT/regla_B/DESVIACION_REGLA_B.md $K/INFORME_K25.md \
  $K/C2/escalera_C2_E1/ESCALERA_C2.json $K/C2/escalera_C2_reglaB/ESCALERA_C2.json $K/C3/escalera_C3/ESCALERA_C3.json \
  $A/llm/llm_comun.py $A/llm/llm_comun.py.antes_20261128r
