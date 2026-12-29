#!/usr/bin/env python3
"""Exploration §2 · G1 simulation · the 72 trials of 8 Dec. Follows DEFINITION_exploration.md.
Reads actions, states, times and classes only; never the model's text. No model, no simulator."""
import collections, hashlib, json, os, statistics, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cotas as K
AN = os.path.expanduser("~/Documents/_agentes/exp2-g1-ronda3-2026-12-03/resultados_prueba_S3_20261208/analisis")
RES = os.path.join(AN, "salidas_ronda3/ensayos.jsonl"); CL = os.path.join(AN, "clasificacion_r3.jsonl")
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
assert sha(RES).startswith("a84e73c6")
clase, dmin = {}, {}
for l in open(CL, encoding="utf-8"):
    x = json.loads(l)
    if "clase" in x:
        clase[(x["condicion"], x["politica"])] = x["clase"]; dmin[(x["condicion"], x["politica"])] = x.get("dmin_toda_m")
filas = [json.loads(l) for l in open(RES, encoding="utf-8") if l.strip()]
BANDAS = (("below 5 mm", None, 0.005), ("5 to 10 mm", 0.005, 0.010), ("10 to 20 mm", 0.010, 0.020), ("20 to 50 mm", 0.020, 0.050), ("50 mm or more", 0.050, None))
def banda(d):
    if d is None: return "no distance recorded"
    for n, lo, hi in BANDAS:
        if (lo is None or d >= lo) and (hi is None or d < hi): return n
def med(xs): return None if not xs else [round(statistics.median(xs), 1), round(max(xs), 1), len(xs)]
out = {"trials": len(filas), "by_policy": {}}
for pol in ("B1", "C2", "C3"):
    g = collections.defaultdict(lambda: {"safe": 0, "failed": 0, "bands": collections.Counter()})
    estados = {"safe": [], "failed": []}; t_dec = []; t_pared = []; t_col = []; err_m = []; err_deg = []; ok_col = collections.Counter()
    seqs = collections.Counter(); prep_eps = 0
    for f in filas:
        if f["politica"] != pol: continue
        ep = f["episodio"]; acc = [d["accion"] for d in ep["decisiones"]]; seqs[" > ".join(acc)] += 1
        key = (f["condicion"]["id"], pol); cl = clase[key]; t_pared.append(f["t_pared_s"])
        prep_eps += "Target" in acc
        for c in ep["colocaciones"]:
            ok_col[str(c.get("ok"))] += 1
            if isinstance(c.get("t_coloca_s"), (int, float)): t_col.append(c["t_coloca_s"])
            if isinstance(c.get("error_m"), (int, float)): err_m.append(c["error_m"] * 1000)
            if isinstance(c.get("error_deg"), (int, float)): err_deg.append(c["error_deg"])
        if cl == "no cruza": continue
        assert acc[-1] == "Cross"
        tipo = "after a preparing step" if "Target" in acc else "direct"
        r = "safe" if cl == "éxito seguro" else "failed"
        g[tipo][r] += 1; g[tipo]["bands"][banda(dmin[key])] += 1
        dc = ep["decisiones"][-1]
        if pol == "C3": estados[r].append(tuple(dc["estado"][z] for z in ("est_d", "est_l", "est_theta")))
        t_dec.append(dc["t"] - ep["decisiones"][0]["t"])
    o = {"action_sequences": dict(seqs), "episodes_with_a_preparing_step": prep_eps, "crossings": {}}
    for tipo, v in sorted(g.items()):
        o["crossings"][tipo] = dict(K.fila(v["safe"], v["safe"] + v["failed"]), bands=dict(v["bands"]))
    tot_s = sum(v["safe"] for v in g.values()); tot = sum(v["safe"] + v["failed"] for v in g.values())
    o["crossings"]["all"] = K.fila(tot_s, tot)
    o["wall_time_s_median_max_n"] = med(t_pared); o["time_first_decision_to_crossing_decision_median_max_n"] = med(t_dec)
    o["placement_time_s_median_max_n"] = med(t_col); o["placement_ok"] = dict(ok_col)
    o["placement_error_mm_median_max_n"] = med(err_m); o["placement_error_deg_median_max_n"] = [None if not err_deg else round(statistics.median(err_deg), 2), None if not err_deg else round(max(err_deg), 2), len(err_deg)]
    if pol == "C3":
        s = estados["safe"]; fa = estados["failed"]
        rng = [(min(x[i] for x in s), max(x[i] for x in s)) for i in range(3)]
        o["start_state_of_safe_crossings_min_max"] = {n: [round(a, 4), round(b, 4)] for n, (a, b) in zip(("d_m", "l_m", "theta"), rng)}
        o["failed_crossings_inside_that_range"] = [{n: bool(a <= x[i] <= b) for i, (n, (a, b)) in enumerate(zip(("d_m", "l_m", "theta"), rng))} for x in fa]
        o["failed_crossings"] = len(fa)
    out["by_policy"][pol] = o
print(json.dumps(out, ensure_ascii=False, indent=1))
