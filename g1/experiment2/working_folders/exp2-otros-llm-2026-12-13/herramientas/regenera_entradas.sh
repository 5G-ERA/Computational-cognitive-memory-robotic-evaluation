#!/bin/zsh
# Regenera, desde el código y los eventos (sin modelo, sin red), las tres entradas de suficiencia que el mensaje de S1e
# necesita, en vez de abrir las de maquinaria/tandas/real/entradas_*/ del original (prohibido: carpeta «real»). Cada una
# tiene que salir con la huella fijada; si no, se dice y no se usa.
set -u
N=/Users/adrianlendinezibanez/Documents/_agentes/exp2-otros-llm-2026-12-13
R3=/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda3-2026-12-03
PY_RT=/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-25_fases_4_a_13/c25/.venv/bin/python3
D=$N/entradas_regeneradas
mkdir -p $D
echo "inicio $(date '+%Y-%m-%d %H:%M:%S %Z')"
t0=$(date +%s)
nice -n 15 $PY_RT -I -B $R3/maquinaria/comun/suficiencia_v1.py $R3/eventos/eventos_S1.jsonl > $D/.s1_stdout.json 2> $D/s1_stderr.txt
echo "suficiencia_v1.py rc=$? $(( $(date +%s) - t0 )) s"
nice -n 15 /usr/bin/python3 -I -B - <<'PY'
import json, sys
sys.dont_write_bytecode = True
sys.path.insert(0, "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda3-2026-12-03/maquinaria")
from comun import condiciones as CC
D = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-otros-llm-2026-12-13/entradas_regeneradas"
h = CC.escribe_canonico(D + "/suficiencia_S1.json", json.load(open(D + "/.s1_stdout.json")))
print("suficiencia_S1.json sha256 %s · %s" % (h, "IGUAL a la fijada a9bfadc2…" if h.startswith("a9bfadc2605a4da9") else "DISTINTA de la fijada a9bfadc2…"))
PY
rm -f $D/.s1_stdout.json
t0=$(date +%s)
SUFICIENCIA_S1_REGENERADA=$D/suficiencia_S1.json nice -n 15 $PY_RT -I -B $N/herramientas/genera_suficiencia_S1c.py genera $D/suficiencia_S1c.json > $D/genera_S1c.log 2>&1
echo "genera_suficiencia_S1c.py rc=$? $(( $(date +%s) - t0 )) s"
t0=$(date +%s)
nice -n 15 $PY_RT -I -B $N/herramientas/genera_suficiencia_S1e.py genera $D/suficiencia_S1e.json > $D/genera_S1e.log 2>&1
echo "genera_suficiencia_S1e.py rc=$? $(( $(date +%s) - t0 )) s"
shasum -a 256 $D/suficiencia_S1.json $D/suficiencia_S1c.json $D/suficiencia_S1e.json
echo "fin $(date '+%Y-%m-%d %H:%M:%S %Z')"
