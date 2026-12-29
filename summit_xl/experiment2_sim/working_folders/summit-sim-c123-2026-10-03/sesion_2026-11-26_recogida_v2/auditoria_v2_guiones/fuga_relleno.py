#!/usr/bin/env python3
"""El relleno a 120 s de D4: un ensayo cerrado ocupa ceil(ciclo/120)·120 s, y ese múltiplo se ve desde fuera
(huecos entre ensayos abiertos en cola_*.log). ¿Predice el desenlace? Se mide en los ABIERTOS con su ciclo real
(tiempos_s de arranque.txt; falta el arranque de bash antes de T0, despreciable) y en el humo (relleno real).
Sólo agregados."""
import collections, glob, json, math, os, re
V = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
reg = {}
for p in ("D2-A", "D2-B", "D3"):
    for l in open(os.path.join(V, "datos/analisis/registros_%s.rc.jsonl" % p)):
        r = json.loads(l); reg[r["trial_id"]] = r
pt = re.compile(r"tiempos_s arranque ([\d.]+) ensayo ([\d.]+) parada ([\d.]+)")
tab = collections.Counter(); ciclos = collections.defaultdict(list)
for f in glob.glob(os.path.join(V, "datos/*/rv[ga]_*/corridas/*.arranque.txt")):
    t = os.path.basename(f)[:-len(".arranque.txt")]; m = pt.search(open(f).read())
    if not m or t not in reg: tab["sin_tiempos"] += 1; continue
    c = sum(float(x) for x in m.groups()); k = math.ceil(c / 120)
    tab[(k, reg[t]["success_label"] is True)] += 1; ciclos[reg[t]["success_label"] is True].append(c)
out = dict(abiertos={"k=%d %s" % (k, "exito" if s else "fallo"): v for (k, s), v in sorted((x for x in tab.items() if isinstance(x[0], tuple)))},
           sin_tiempos=tab["sin_tiempos"],
           ciclo_s_min_max_exito=[round(min(ciclos[True]), 1), round(max(ciclos[True]), 1)],
           ciclo_s_min_max_fallo=[round(min(ciclos[False]), 1), round(max(ciclos[False]), 1)])
ph = re.compile(r"relleno: ciclo ([\d.]+) s -> (\d+) x")
hum = collections.Counter()
for f in glob.glob(os.path.join(V, "humo/*/rv[ga]_*/corridas/*.arranque.txt")):
    m = ph.search(open(f).read()); hum["k=%s" % (m.group(2) if m else "?")] += 1
out["humo_relleno"] = dict(hum)
print(json.dumps(out, indent=1, ensure_ascii=False))
