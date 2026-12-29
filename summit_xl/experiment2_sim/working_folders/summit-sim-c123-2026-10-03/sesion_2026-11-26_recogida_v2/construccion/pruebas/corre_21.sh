#!/bin/bash
# Las 21 baterías de sesion_2026-11-25_fases_4_a_13 (las 13 de arreglos/corre_todas.sh + las 8 que corrían aparte el 25-nov),
# sobre la COPIA del código en ../codigo_congelado_25nov, con nice -n 15 y BLAS a 1 hilo. Sin modelo, sin datos de la recogida.
#   bash corre_21.sh DIR_SALIDA VENV_REAL
set -u
O=${1:?dir de salida}; VR=${2:?venv de real}
B=$(cd "$(dirname "$0")/../codigo_congelado_25nov" && pwd)
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1
mkdir -p "$O"
corre() {  # nombre dir orden...
  local n=$1 d=$2; shift 2
  local t0=$(date +%s)
  (cd "$B/$d" && nice -n 15 "$@") > "$O/$n.txt" 2>&1; local rc=$?
  local np=$(grep -c -E '^(PASA|OK)' "$O/$n.txt"); local nf=$(grep -c -E '^(NO PASA|FALLA)' "$O/$n.txt")
  printf '%-22s rc=%d  pasa=%s  no_pasa=%s  %ss\n' "$n" "$rc" "$np" "$nf" "$(( $(date +%s) - t0 ))" | tee -a "$O/RESUMEN.txt"
}
date '+%F %T %Z' > "$O/RESUMEN.txt"
corre c25             c25      .venv/bin/python prueba_c25.py
corre ccm             ccm      /usr/bin/python3 prueba_ccm.py
corre ccm_integracion ccm      ../c25/.venv/bin/python3 prueba_integracion_c25.py
corre mismo_H         ccm      ../c25/.venv/bin/python3 ../arreglos/comprueba_mismo_H.py
corre llm_adaptador   llm      /usr/bin/python3 pruebas/prueba_adaptador.py
corre llm             llm      /usr/bin/python3 pruebas/prueba_llm.py
corre rt_runtime      runtime  /usr/bin/python3 pruebas/prueba_runtime.py
corre rt_puente       runtime  /usr/bin/python3 -B pruebas/prueba_puente.py
corre rt_c25_real     runtime  ../c25/.venv/bin/python pruebas/prueba_c25_real.py
corre rt_plan_lazo    runtime  /usr/bin/python3 pruebas/prueba_plan_lazo.py
corre rt_planta_stub  runtime  /usr/bin/python3 -B pruebas/prueba_planta_ros_stub.py
for t in adaptacion calibracion comun condiciones estadistica potencia puesta_en_marcha; do
  corre "real_$t" "real/$t" "$VR/bin/python3.13" test_$t.py
done
corre real_adaptacion_c3 real/adaptacion "$VR/bin/python3.13" test_adaptacion_c3.py
corre lector_d4       d4       /usr/bin/python3 prueba_lector_d4.py
corre escalera        escalera /usr/bin/python3 prueba_escalera.py
date '+%F %T %Z' >> "$O/RESUMEN.txt"
