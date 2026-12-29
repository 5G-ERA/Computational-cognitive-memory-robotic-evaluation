#!/usr/bin/env python3
"""EXPLORATORIO (B1 v3, 24-nov-2026; mirado después de saber los resultados; no decide nada).
Para cada ensayo válido de las salidas de analiza_v3.py (modo cruce): dónde está la pose de holgura mínima de cada
zona (s, l, θ en el marco de la puerta) y, en la del cruce, a cuántos mm queda la huella de las caras (max_y − y_S y
y_E − min_y). Reusa interpola, zonas, Mundo y esquinas de los guiones de v3, sin cambiarlos.
  python3 explora_v3.py SALIDA.jsonl ANALISIS.cruce.jsonl[:RAIZ_BANCOS] ...
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("HOLGURA_ZONA", "cruce")
import analiza_v3 as A
from huella_b1 import a_puerta, esquinas

out = open(sys.argv[1], "w")
for arg in sys.argv[2:]:
    f, raiz = arg.split(":")
    for r in map(json.loads, open(f)):
        if r.get("excluido"):
            continue
        b = r["banco"]
        if raiz.endswith("gpuedge_a6000"):
            bd = raiz[:-len("gpuedge_a6000")] + ("gpuedge" if b.startswith("rev_g") else "a6000") + "/" + b
        else:
            bd = raiz + "/" + b
        C = os.path.join(bd, "corridas"); run = None
        for l in open(os.path.join(C, r["trabajo"] + ".jsonl")):
            e = json.loads(l)
            if e["trial_id"] == r["trial_id"]:
                run = e; break
        tr = json.load(open(os.path.join(C, r["trabajo"] + ".trazas", r["trial_id"] + ".json")))
        V = [v for v in tr["verdad"] if v[0] >= run["t0_pared"] - 0.05]
        P = A.interpola(V); H = [A.M.holgura(*p) for p in P]; Z = A.zonas(P)
        sal = dict(trial_id=r["trial_id"], banco=b, fase=r.get("fase"), config=r["config"], seed=r["random_seed"],
                   cmd=r["commanded_position_values"], success_v3=r["success_label"], cat_v3=r["failure_category"],
                   choque=r.get("choque"), h_todo=r["minimum_clearance"], h_cruce=r["holgura_cruce"], h_detras=r["holgura_detras"],
                   h_antes=r["holgura_antes"], n_poses=dict((z, Z.count(z)) for z in ("antes", "cruce", "detras")))
        for z in ("antes", "cruce", "detras"):
            I = [i for i in range(len(P)) if Z[i] == z]
            if not I:
                continue
            i = min(I, key=lambda i: H[i]); x, y, yaw = P[i]; d, lat, th = a_puerta(x, y, yaw); ey = esquinas(x, y, yaw)[:, 1]
            sal["min_" + z] = dict(h=round(H[i], 5), s=round(-d, 3), l=round(lat, 3), th=round(th, 1),
                                   atras_menos_yS_mm=round(1000 * (ey.max() - A.Y_S), 1), yE_menos_frente_mm=round(1000 * (A.Y_E - ey.min()), 1))
        out.write(json.dumps(sal, ensure_ascii=False) + "\n")
out.close()
