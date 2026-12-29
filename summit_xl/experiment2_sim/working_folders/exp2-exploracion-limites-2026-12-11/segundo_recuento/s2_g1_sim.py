"""Section 2 · G1 simulation · second count. Reads only actions, states (estimated pose), times and classes.
Never reads model free text (decision.motivo, motivo, error, detalle, etc.)."""
import hashlib, json, statistics, sys, collections
sys.path.insert(0, "/Users/adrianlendinezibanez/Documents/_agentes/exp2-exploracion-limites-2026-12-11/segundo_recuento")
import cotas

A = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda3-2026-12-03/resultados_prueba_S3_20261208/analisis"
R_ENS = A + "/salidas_ronda3/ensayos.jsonl"
R_CLA = A + "/clasificacion_r3.jsonl"
h_ens = hashlib.sha256(open(R_ENS, "rb").read()).hexdigest()
h_cla = hashlib.sha256(open(R_CLA, "rb").read()).hexdigest()
assert h_ens.startswith("a84e73c6") and h_cla.startswith("b214af85")
ens = [json.loads(l) for l in open(R_ENS, encoding="utf-8") if l.strip()]
cla = [json.loads(l) for l in open(R_CLA, encoding="utf-8") if l.strip()]
hdr = [r for r in cla if "clase" not in r]
assert len(hdr) == 1 and hdr[0]["ensayos_sha256"] == h_ens
clas = {(r["condicion"], r["politica"]): r for r in cla if "clase" in r}
FALLA, NOCRUZA = "cruza y falla", "no cruza"
otras = {r["clase"] for r in clas.values()} - {FALLA, NOCRUZA}
assert len(otras) == 1
SEGURO = otras.pop()
out = {"hash_ensayos_ok": True, "hash_clasificacion_ok": True, "filas": len(ens), "clase_segura_longitud": len(SEGURO)}

filas = []
for f in ens:
    dec = f["episodio"]["decisiones"]
    acc = [d["accion"] for d in dec]
    i_cross = acc.index("Cross") if "Cross" in acc else None
    prep = i_cross is not None and "Target" in acc[:i_cross]
    c = clas[(f["condicion"]["id"], f["politica"])]
    est = dec[i_cross]["estado"] if i_cross is not None else None
    filas.append({
        "pol": f["politica"], "cond": f["condicion"]["id"], "acc": tuple(acc), "cruza": i_cross is not None,
        "prep": prep, "n_target_antes": acc[:i_cross].count("Target") if i_cross is not None else acc.count("Target"),
        "clase": c["clase"], "dmin": c["dmin_toda_m"],
        "pose": None if est is None else (est["est_d"], est["est_l"], est["est_theta"]),
        "t_pared": f["t_pared_s"],
        "dt_dec": None if i_cross is None else dec[i_cross]["t"] - dec[0]["t"],
        "t_dec_cruce_igual": None if i_cross is None else abs(f["episodio"]["cruce"]["t_decision"] - dec[i_cross]["t"]) < 1e-6,
        "resultado": f["episodio"]["resultado"],
    })

# consistency checks
out["cruce_y_clase_coherentes"] = all((x["cruza"] and x["clase"] in (SEGURO, FALLA)) or (not x["cruza"] and x["clase"] == NOCRUZA) for x in filas)
out["falla_iff_dmin_lt_5mm"] = sum((x["clase"] == FALLA) == (x["dmin"] < 0.005) for x in filas if x["cruza"])
out["cruces_total"] = sum(x["cruza"] for x in filas)
out["t_decision_del_cruce_igual_a_t_de_la_decision"] = collections.Counter(x["t_dec_cruce_igual"] for x in filas if x["cruza"])

# per policy, prepared / not prepared
tab = []
for pol in ("B1", "C2", "C3"):
    for prep in (True, False):
        g = [x for x in filas if x["pol"] == pol and x["cruza"] and x["prep"] == prep]
        s = sum(x["clase"] == SEGURO for x in g)
        tab.append({"pol": pol, "prep": prep, "cruces": len(g), "seguros": s, "fallos": len(g) - s, "cota": cotas.texto(s, len(g))})
    g = [x for x in filas if x["pol"] == pol and x["cruza"]]
    s = sum(x["clase"] == SEGURO for x in g)
    tab.append({"pol": pol, "prep": "all", "cruces": len(g), "seguros": s, "fallos": len(g) - s, "cota": cotas.texto(s, len(g))})
    tab.append({"pol": pol, "ensayos": sum(x["pol"] == pol for x in filas), "no_cruza": sum(x["pol"] == pol and not x["cruza"] for x in filas)})
out["por_politica"] = tab

# C3 sequences
c3 = [x for x in filas if x["pol"] == "C3"]
out["C3_secuencias"] = {"->".join(k): v for k, v in collections.Counter(x["acc"] for x in c3).items()}
out["C3_ensayos_con_Target_antes_del_cruce"] = sum(x["cruza"] and x["prep"] for x in c3)
out["C3_ensayos_con_algun_Target"] = sum("Target" in x["acc"] for x in c3)
out["C2_secuencias"] = {"->".join(k): v for k, v in collections.Counter(x["acc"] for x in filas if x["pol"] == "C2").items()}

# spread of C3 crossings' starting state
cr = [x for x in c3 if x["cruza"]]
seg = [x for x in cr if x["clase"] == SEGURO]
fal = [x for x in cr if x["clase"] == FALLA]
nom = ("est_d_m", "est_l_m", "est_theta_deg")
spread = {}
for j, n in enumerate(nom):
    spread[n] = {"min_todos": min(x["pose"][j] for x in cr), "max_todos": max(x["pose"][j] for x in cr),
                 "min_seguros": min(x["pose"][j] for x in seg), "max_seguros": max(x["pose"][j] for x in seg),
                 "fallos_dentro_del_rango_de_los_seguros": [min(x["pose"][j] for x in seg) <= y["pose"][j] <= max(x["pose"][j] for x in seg) for y in fal]}
out["C3_dispersion"] = spread
out["C3_fallos"] = len(fal)


# bands of dmin
def banda(v):
    if v is None:
        return "sin_dato"
    if v < 0.005:
        return "<5mm"
    if v < 0.010:
        return "5-10mm"
    if v < 0.020:
        return "10-20mm"
    if v < 0.050:
        return "20-50mm"
    return ">=50mm"


ORDEN = ("<5mm", "5-10mm", "10-20mm", "20-50mm", ">=50mm", "sin_dato")
bandas = {}
for etiqueta, sel in (("C3_cruces", lambda x: x["pol"] == "C3" and x["cruza"]),
                      ("C3_todos_los_ensayos", lambda x: x["pol"] == "C3"),
                      ("C2_cruces_preparados", lambda x: x["pol"] == "C2" and x["cruza"] and x["prep"]),
                      ("C2_cruces_sin_preparar", lambda x: x["pol"] == "C2" and x["cruza"] and not x["prep"]),
                      ("B1_cruces", lambda x: x["pol"] == "B1" and x["cruza"])):
    c = collections.Counter(banda(x["dmin"]) for x in filas if sel(x))
    bandas[etiqueta] = {b: c.get(b, 0) for b in ORDEN}
    d = [x["dmin"] for x in filas if sel(x) and x["dmin"] is not None]
    bandas[etiqueta]["min_m"] = min(d) if d else None
out["bandas_dmin"] = bandas

# time
tiempos = {}
for pol in ("B1", "C2", "C3"):
    tp = [x["t_pared"] for x in filas if x["pol"] == pol]
    dt = [x["dt_dec"] for x in filas if x["pol"] == pol and x["dt_dec"] is not None]
    tiempos[pol] = {"t_pared_s_n": len(tp), "t_pared_s_mediana": statistics.median(tp), "t_pared_s_max": max(tp),
                    "dt_decision_n": len(dt), "dt_decision_mediana": statistics.median(dt), "dt_decision_max": max(dt)}
    for prep in (True, False):
        dtp = [x["dt_dec"] for x in filas if x["pol"] == pol and x["dt_dec"] is not None and x["prep"] == prep]
        tpp = [x["t_pared"] for x in filas if x["pol"] == pol and x["cruza"] and x["prep"] == prep]
        if dtp:
            tiempos[pol]["prep_%s" % prep] = {"n": len(dtp), "dt_mediana": statistics.median(dtp), "dt_max": max(dtp),
                                             "t_pared_mediana": statistics.median(tpp), "t_pared_max": max(tpp)}
out["tiempos"] = tiempos


# addition 2: groups by starting state (1 cm, 1 degree)
def clave(p):
    return (round(p[0] * 100) / 100, round(p[1] * 100) / 100, round(p[2]))


grupos = {}
for etiqueta, sel in (("C3", lambda x: x["pol"] == "C3" and x["cruza"]),
                      ("C2_preparado", lambda x: x["pol"] == "C2" and x["cruza"] and x["prep"])):
    gg = collections.defaultdict(list)
    for x in filas:
        if sel(x):
            gg[clave(x["pose"])].append(x)
    lista = []
    for k, v in sorted(gg.items()):
        s = sum(x["clase"] == SEGURO for x in v)
        d = [x["dmin"] for x in v]
        lista.append({"estado_d_l_theta": k, "cruces": len(v), "seguros": s, "fallos": len(v) - s,
                      "dmin_min_m": min(d), "dmin_max_m": max(d)})
    grupos[etiqueta] = lista
out["grupos_por_estado_inicial"] = grupos

json.dump(out, open("/Users/adrianlendinezibanez/Documents/_agentes/exp2-exploracion-limites-2026-12-11/segundo_recuento/s2_g1_sim.json", "w"), indent=1, default=str)
print(json.dumps(out, indent=1, default=str))
