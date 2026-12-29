# ---- Ronda 2, parte C: RELANZAR el bucle (fase13b_g1sim.py v2) tras una parada o con fallos del sistema (ADENDA_PRUEBA_R2.md 1).
# No borra nada: el bucle se salta lo hecho y repite los fallos del sistema y lo pendiente. Con más de 5 fallos del sistema en total
# (contando los de antes) el bucle se para con el código 5 y se pregunta a Adrián.
PY=~/summit_sesiones/prep_20261124_ajuste/venv_c25/bin/python
cd ~/exp2_g1_ronda2_prueba || exit 1
sha256sum -c --quiet MANIFIESTO_DESPLIEGUE_PRUEBA.txt || { echo "PARAR: el despliegue no casa con su manifiesto"; exit 1; }
echo "manifiesto del despliegue: casa"
[ -s salidas/ronda2/ensayos.jsonl ] || { echo "PARAR: no hay salidas/ronda2/ensayos.jsonl: para empezar es el paso 3"; exit 33; }
"$PY" -I -B - <<'FIN_PY' || { echo "PARAR: lo que hay en salidas/ronda2 no es sólo de la prueba de verdad"; exit 34; }
import glob, json
cab = [json.load(open(f)) for f in sorted(glob.glob("salidas/ronda2/cabecera_*.json"))]
F = [json.loads(l) for l in open("salidas/ronda2/ensayos.jsonl") if l.strip()]
assert cab and all(c.get("conjunto") == "ronda2" and c.get("seco") is False for c in cab), "una cabecera no es de ronda2 o es en seco"
assert all(f.get("conjunto") == "ronda2" and f.get("seco") is False for f in F), "hay filas en seco o de otro conjunto"
sis = [f for f in F if (f.get("episodio") or {}).get("sistema")]
hechos = {(f["condicion"]["id"], f["politica"]) for f in F if not (f.get("episodio") or {}).get("sistema")}
print("antes de relanzar: %d filas, %d hechas, %d fallos del sistema; quedan %d de 192" % (len(F), len(hechos), len(sis), 192 - len(hechos)))
for f in sis:
    print("  fallo del sistema: %s %s %s · %s" % (f["hora"], f["condicion"]["id"], f["politica"], str(f["episodio"].get("motivo_fin"))[:90]))
FIN_PY
h lee --n 1 >/dev/null 2>&1 || { echo "PARAR: el gemelo no contesta en /odom: no se relanza; se mira a mano con Adrián (ADENDA_PRUEBA_R2.md 1)"; exit 35; }
{ cd ~/Documents/g1_pila_parada || exit 1
  echo "pila: $(git log -1 --format='%h %ci')"
  git status --short
  echo "huella del diff de lo seguido sin goto.log: $(git diff HEAD -- . ':(exclude)goto.log' | sha256sum | cut -c1-16) (vacío = e3b0c44298fc1c14)"
} | tee ~/exp2_g1_ronda2_prueba/ejecucion/salidas/PILA_ANTES_relanza_$(date +%H%M%S).txt
( cd ~/Documents/g1_pila_parada && [ "$(git log -1 --format=%h)" = "d880bab" ] && git diff --quiet HEAD -- . ':(exclude)goto.log' ) || {
  echo "PARAR: la pila no es d880bab sin cambios de código (como en la fase 11)"; exit 30; }
CARGA=~/exp2_g1_ronda2_prueba/ejecucion/salidas/CARGA.txt
echo "## relanzamiento (paso 3b) $(date '+%F %T %Z')" >> "$CARGA"
( while true; do echo "== $(date '+%F %T %Z')"; uptime; nvidia-smi --query-gpu=index,utilization.gpu,memory.used --format=csv,noheader
    docker stats --no-stream --format '{{.Name}} cpu {{.CPUPerc}} mem {{.MemUsage}}' g1sim 2>/dev/null; sleep 30; done ) >> "$CARGA" 2>&1 &
MUESTRA=$!
echo "$MUESTRA" > ~/exp2_g1_ronda2_prueba/ejecucion/salidas/MUESTRA.pid
cd ~/exp2_g1_ronda2_prueba || exit 1
nice -n 10 "$PY" -I -B fase13b_g1sim.py --conjunto ronda2
rc=$?
kill "$MUESTRA" 2>/dev/null; rm -f ~/exp2_g1_ronda2_prueba/ejecucion/salidas/MUESTRA.pid
"$PY" -I -B - <<'FIN_PY'
import collections, json
F = [json.loads(l) for l in open("salidas/ronda2/ensayos.jsonl") if l.strip()]
vistos = collections.defaultdict(list)
for f in F:
    vistos[(f["condicion"]["id"], f["politica"])].append((f["hora"], "sistema" if (f.get("episodio") or {}).get("sistema") else "válido"))
hechos = sum(any(x[1] == "válido" for x in v) for v in vistos.values())
print("tras relanzar: %d de 192 hechas; los ensayos con más de una fila, con su hora:" % hechos)
for k, v in sorted(vistos.items()):
    if len(v) > 1:
        print("  %s %s: %s" % (k[0], k[1], " → ".join("%s %s" % x for x in v)))
FIN_PY
cd ~/exp2_g1_ronda2_prueba/ejecucion
echo "# relanzamiento acabado con código $rc · $(date '+%T') · muestras de carga: $(grep -c '^== ' "$CARGA")"
exit $rc
