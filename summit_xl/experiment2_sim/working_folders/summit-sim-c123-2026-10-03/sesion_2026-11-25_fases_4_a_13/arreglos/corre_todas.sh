#!/bin/bash
# Corre TODAS las baterías de c25, ccm, runtime y real en el Mac, con nice -n 15 y BLAS a 1 hilo.
#   bash corre_todas.sh DIR_SALIDA VENV_REAL
# VENV_REAL: entorno de real/ (real/prepara_entorno.sh); fuera de _agentes.
set -u
O=${1:?dir de salida}; VR=${2:?venv de real}
B=$(cd "$(dirname "$0")/.." && pwd)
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
corre c25            c25      .venv/bin/python prueba_c25.py
corre ccm            ccm      /usr/bin/python3 prueba_ccm.py
corre ccm_integracion ccm     ../c25/.venv/bin/python3 prueba_integracion_c25.py
corre mismo_H        ccm      ../c25/.venv/bin/python3 ../arreglos/comprueba_mismo_H.py
corre llm_adaptador  llm      /usr/bin/python3 pruebas/prueba_adaptador.py
corre rt_runtime     runtime  /usr/bin/python3 pruebas/prueba_runtime.py
corre rt_c25_real    runtime  ../c25/.venv/bin/python pruebas/prueba_c25_real.py
corre rt_plan_lazo   runtime  /usr/bin/python3 pruebas/prueba_plan_lazo.py
for t in adaptacion calibracion comun condiciones estadistica potencia puesta_en_marcha; do
  corre "real_$t" "real/$t" "$VR/bin/python3.13" test_$t.py
done
date '+%F %T %Z' >> "$O/RESUMEN.txt"
