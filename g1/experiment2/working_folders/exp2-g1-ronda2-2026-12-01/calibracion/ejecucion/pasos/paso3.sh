# ---- Ronda 2, parte A: los 10 cruces nuevos de B1 (K11–K20) en el G1 simulado (fase11b_g1sim.py v2; DISENO_RONDA2.md y CORRECCIONES_RONDA2.md)
PY=~/summit_sesiones/prep_20261124_ajuste/venv_c25/bin/python
cd ~/exp2_g1_ronda2_cal || exit 1
sha256sum -c --quiet MANIFIESTO_DESPLIEGUE_CAL.txt || { echo "PARAR: el despliegue no casa con su manifiesto"; exit 1; }
echo "manifiesto del despliegue: casa"
[ -e salidas/calibracion_r2 ] && { echo "PARAR: ya existe salidas/calibracion_r2: el bucle se saltaría lo hecho (CORRECCIONES_RONDA2.md L1)"; exit 31; }
{ cd ~/Documents/g1_pila_parada || exit 1
  echo "pila: $(git log -1 --format='%h %ci')"
  git status --short
  echo "huella del diff de lo seguido sin goto.log: $(git diff HEAD -- . ':(exclude)goto.log' | sha256sum | cut -c1-16) (vacío = e3b0c44298fc1c14)"
} | tee ~/exp2_g1_ronda2_cal/ejecucion/salidas/PILA_ANTES.txt
( cd ~/Documents/g1_pila_parada && [ "$(git log -1 --format=%h)" = "d880bab" ] && git diff --quiet HEAD -- . ':(exclude)goto.log' ) || {
  echo "PARAR: la pila no es d880bab sin cambios de código (como en la fase 11)"; exit 30; }
# CORRECCIONES_RONDA2.md M3: la carga de gpuedge cada 30 s mientras corren los cruces, fuera del bucle
CARGA=~/exp2_g1_ronda2_cal/ejecucion/salidas/CARGA.txt
( while true; do echo "== $(date '+%F %T %Z')"; uptime; nvidia-smi --query-gpu=index,utilization.gpu,memory.used --format=csv,noheader
    docker stats --no-stream --format '{{.Name}} cpu {{.CPUPerc}} mem {{.MemUsage}}' g1sim 2>/dev/null; sleep 30; done ) >> "$CARGA" 2>&1 &
MUESTRA=$!
cd ~/exp2_g1_ronda2_cal || exit 1
nice -n 10 "$PY" -I -B fase11b_g1sim.py --conjunto calibracion_r2
rc=$?
kill "$MUESTRA" 2>/dev/null
cd ~/exp2_g1_ronda2_cal/ejecucion
echo "# bucle acabado con código $rc · $(date '+%T') · muestras de carga: $(grep -c '^== ' "$CARGA")"
exit $rc
