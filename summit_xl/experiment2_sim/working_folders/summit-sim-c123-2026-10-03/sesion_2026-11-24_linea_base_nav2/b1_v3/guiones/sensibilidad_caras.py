#!/usr/bin/env python3
"""EXPLORATORIO (B1 v3): cuántos ensayos tendrían holgura < 1 cm «en el cruce» con otras caras o con el instante de
salida excluido. No cambia la definición de CRITERIOS_V3 (envolvente −4,09 / −4,44, salida incluida); sólo mide cuánto
depende el recuento de ella.  python3 sensibilidad_caras.py ANALISIS.cruce.jsonl:RAIZ ...
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("HOLGURA_ZONA", "cruce")
import analiza_v3 as A

CASOS = [("envolvente −4,09/−4,44 (la de v3)", -4.090, -4.440, True), ("envolvente, sin el instante de salida", -4.090, -4.440, False),
         ("cuerpo del muro −4,24/−4,39", -4.240, -4.390, True), ("jambas −4,19/−4,44", -4.190, -4.440, True)]


def zonas(P, ye, ys, incl):
    from huella_b1 import esquinas
    E = [esquinas(*p)[:, 1] for p in P]; ymin = [e.min() for e in E]; ymax = [e.max() for e in E]
    banda = [ymin[i] <= ye and ymax[i] >= ys for i in range(len(P))]
    i_in = next((i for i in range(len(P)) if ymin[i] <= ye), None)
    if i_in is not None:
        i_out = next((i for i in range(i_in + 1, len(P)) if ymax[i] < ys), len(P) - 1)
        for i in range(i_in, i_out + (1 if incl else 0)):
            banda[i] = True
    idx = [i for i, b in enumerate(banda) if b]
    return set(range(idx[0], idx[-1] + 1)) if idx else set()


cuenta = {c[0]: {} for c in CASOS}
for arg in sys.argv[1:]:
    f, raiz = arg.split(":")
    for r in map(json.loads, open(f)):
        if r.get("excluido") or r.get("choque"):
            continue
        b = r["banco"]
        bd = (raiz[:-len("gpuedge_a6000")] + ("gpuedge" if b.startswith("rev_g") else "a6000") + "/" + b) if raiz.endswith("gpuedge_a6000") else raiz + "/" + b
        C = os.path.join(bd, "corridas")
        run = next(e for e in map(json.loads, open(os.path.join(C, r["trabajo"] + ".jsonl"))) if e["trial_id"] == r["trial_id"])
        tr = json.load(open(os.path.join(C, r["trabajo"] + ".trazas", r["trial_id"] + ".json")))
        P = A.interpola([v for v in tr["verdad"] if v[0] >= run["t0_pared"] - 0.05]); H = [A.M.holgura(*p) for p in P]
        if min(H) >= 0.010:
            continue
        for nom, ye, ys, incl in CASOS:
            I = zonas(P, ye, ys, incl)
            if I and min(H[i] for i in I) < 0.010:
                cuenta[nom].setdefault(r.get("fase"), []).append(r["trial_id"])
for nom, d in cuenta.items():
    print("%-40s %s" % (nom, {k: len(v) for k, v in sorted(d.items())}))
    for k, v in sorted(d.items()):
        if k != "C1p":
            print("      %s: %s" % (k, ", ".join(v)))
