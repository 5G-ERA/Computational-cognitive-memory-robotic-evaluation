#!/usr/bin/env python3
"""Dispersión con la misma semilla (k 100, sin §6.3, desde el centro): lateral en el umbral (cm), rumbo en y −4,5 (°),
tiempo de navegación, y desenlace, por grupo: A1 con AMCL (S1 serie, P1 y F1 en paralelo) frente a A1 sin AMCL (V1,
pose exacta). Lee los .diag.jsonl/.ana.jsonl/perfil*.jsonl de datos/<máquina>/.   python3 dispersion_v4.py DATOS"""
import glob, json, os, sys
import statistics as st
D = sys.argv[1]
for maq in ("gpuedge", "a6000"):
    P = {}
    for f in glob.glob(os.path.join(D, maq, "perfil*.jsonl")):
        for l in open(f):
            q = json.loads(l); P[q["id"]] = q
    G = {}
    for f in glob.glob(os.path.join(D, maq, "*.diag.jsonl")):
        for l in open(f):
            o = json.loads(l); tanda, cand = o["id"].split("_")[:2]
            if cand not in ("A1", "A1V") or o.get("rep") != 100 or tanda in ("T2", "T3"):
                continue
            g = "sin AMCL (V1)" if cand == "A1V" else ("AMCL serie (S1)" if tanda == "S1" else "AMCL paralelo (P1+F1)")
            G.setdefault(g, []).append(o)
    for g, L in sorted(G.items()):
        lu = [o["l_umbral_cm"] for o in L if o.get("l_umbral_cm") is not None]
        th = [P[o["id"]]["-4.5"][0] for o in L if o["id"] in P and P[o["id"]].get("-4.5")]
        tn = [o["t_s"] for o in L if o["estado"] == "SUCCEEDED"]
        par = sum(1 for o in L if o.get("t_log_progreso") is not None)
        print("%-8s %-22s n %3d · paradas %d · lateral umbral med %+.2f σ %.2f rango %.2f cm · rumbo(-4,5) med %+.1f σ %.1f rango %.1f° · t_nav éxito σ %.2f rango %.2f s" % (
            maq, g, len(L), par, st.median(lu), st.stdev(lu), max(lu) - min(lu), st.median(th), st.stdev(th), max(th) - min(th), st.stdev(tn), max(tn) - min(tn)))
