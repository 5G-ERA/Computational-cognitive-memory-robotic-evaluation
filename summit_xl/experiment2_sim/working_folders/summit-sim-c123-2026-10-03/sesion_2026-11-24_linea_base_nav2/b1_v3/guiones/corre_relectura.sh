#!/bin/bash
# B1 v3 (24-nov-2026) · vuelve a analizar en el Mac lo ya corrido en b1_v2 (no corre ensayos) con analiza_v3.py, en los
# dos modos: HOLGURA_ZONA=todo (prueba de reproducción frente a los .ana.jsonl de v2) y cruce (criterio v3).
#   bash corre_relectura.sh PY
set -eu
PY=$1
B=/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-24_linea_base_nav2/b1_v2
V3=/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-24_linea_base_nav2/b1_v3
export MUNDO_B1=$V3/mundo/mapa_25mm_vano.yaml
args() {  # $1 = .ana.jsonl de v2 · $2 = raíz local de los bancos
  $PY -c "
import json, sys
vistos = []
for l in open('$1'):
    r = json.loads(l); c = (r['banco'], r['trabajo'])
    if c not in vistos: vistos.append(c)
raiz = '$2'
def dir_(b):
    if raiz.endswith('gpuedge_a6000'):   # revisión: rev_gK en crudo/gpuedge, rev_aK en crudo/a6000
        return raiz[:-len('gpuedge_a6000')] + ('gpuedge' if b.startswith('rev_g') else 'a6000') + '/' + b
    return raiz + '/' + b
print(' '.join('%s:%s' % (dir_(b), t) for b, t in vistos))"
}
while read -r T ANA RAIZ; do
  A=$(args $ANA $RAIZ)
  for Z in todo cruce; do
    D=$V3/repro; [ $Z = cruce ] && D=$V3/relectura
    HOLGURA_ZONA=$Z nice -n 15 $PY $V3/guiones/analiza_v3.py $D/$T.$Z.jsonl $A
  done
done <<LISTA
R1_gpuedge $B/ronda1/cribado/R1_gpuedge.ana.jsonl $B/ronda1/cribado/gpuedge
R1_a6000 $B/ronda1/cribado/R1_a6000.ana.jsonl $B/ronda1/cribado/a6000
C1_gpuedge $B/confirmacion_A1/resultados/C1_gpuedge.ana.jsonl $B/confirmacion_A1/crudo/gpuedge
C1_a6000 $B/confirmacion_A1/resultados/C1_a6000.ana.jsonl $B/confirmacion_A1/crudo/a6000
RVc_gpuedge_a6000 $B/verifica/resultados/RVc_v2.ana.jsonl $B/verifica/crudo/gpuedge_a6000
RVs $B/verifica/resultados/RVs_v2.ana.jsonl $B/verifica/crudo/gpuedge_a6000
RVs0 $B/verifica/resultados/RVs0_v2.ana.jsonl $B/verifica/crudo/gpuedge_a6000
LISTA
echo "fin $(date '+%T %Z')"
