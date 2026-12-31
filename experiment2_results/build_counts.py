#!/usr/bin/env python3
# Reúne en un solo fichero los RECUENTOS del Experimento 2 (los del documento de resultados v7 del 15-dic,
# contados dos veces) para el repositorio público. Sólo agregados: ni respuestas de modelos, ni texto de
# versiones, ni filas por ensayo, ni poses. Nada tecleado: cada cifra se lee de una salida y lleva su huella.
# Uso: build_counts.py SALIDA.json
import io, os, sys, json, re, hashlib
A = os.path.expanduser("~/Documents/_agentes/")
O = A + "exp2-otros-llm-2026-12-13/"
RR = O + "real_replay_2026-12-15/"
SIG = O + "para_renxi/resultados_2026-12-15/significacion_v7/significacion.json"
REC = O + "para_renxi/resultados_2026-12-15/recalculo_v7/salida_recalculo_v7.txt"
P30 = A + "exp2-g1sim-prueba30-2026-12-15/resultados_p30_20261215/"
REP = {"kimi": A + "exp2-g1-ronda3-2026-12-03/resultados_prueba_S3_20261208/analisis/3_repite.txt",
       "claude-opus-cc": O + "claude-opus-cc/resultados_prueba_20261214/analisis/3_repite.txt",
       "gpt-luna-codex": O + "gpt-luna-codex/resultados_prueba_20261214/analisis/3_repite.txt",
       "kimi-p30": P30 + "analisis/3_repite.txt"}
KEYS = ["kimi", "claude-opus-cc", "gpt-luna-codex"]
NAME = {"kimi": "Kimi K2.5", "claude-opus-cc": "Claude Opus 5.5", "gpt-luna-codex": "GPT-6 Luna"}
SRC = {}
def sha(p, etiqueta=None):
    h = hashlib.sha256(open(p, "rb").read()).hexdigest()
    k = etiqueta or (os.path.basename(os.path.dirname(p)) + "/" + os.path.basename(p))
    assert k not in SRC or SRC[k] == h, k
    SRC[k] = h
    return h
def J(p): sha(p); return json.load(open(p, encoding="utf-8"))

sig = J(SIG)
def fila(lst, sub):
    r = [x for x in lst if sub in x["fila"]]; assert len(r) == 1, sub; return r[0]
SHORT = {"kimi": "Kimi", "claude-opus-cc": "Opus", "gpt-luna-codex": "GPT"}

# --- pruebas de admisión de las clases simuladas
summit = {}; g1_24 = {}
for k in KEYS:
    r = fila(sig["pruebas"], "Summit simulation · test · " + SHORT[k]); summit[k] = {"crossed": r["s"], "trials": r["n"]}
    r = fila(sig["pruebas"], "G1 simulation · 24 starts · " + SHORT[k]); g1_24[k] = {"success": r["s"], "counted": r["n"], "starts": 24}
r = fila(sig["pruebas"], "fresh test of 30"); g1_30 = {"success": r["s"], "counted": r["n"], "starts": 30}

# --- cruces por condición y comparación pareada (salida del recuento independiente)
sha(REC); txt = io.open(REC, encoding="utf-8").read()
SEC = {"kimi": "P1 S3 (G1 ronda3)", "claude-opus-cc": "P2 claude-opus-cc", "gpt-luna-codex": "P3 gpt-luna-codex", "kimi-p30": "P4 g1sim prueba30"}
def seccion(tit):
    i = txt.index("\n" + tit + "   (expected"); j = txt.find("\n=====", i + 10); return txt[i: j if j > 0 else len(txt)]
def cruces(tit, n):
    s = seccion(tit); out = {}
    for pol in ("B1", "C2", "C3"):
        m = re.search(r"\n\s+%s: (\d+) / (\d+)\n" % pol, s); assert m and int(m.group(2)) == n, (tit, pol); out[pol] = int(m.group(1))
    m = re.search(r"both=(\d+)\s+only C3=(\d+)\s+only C2=(\d+)\s+neither=(\d+)", s); assert m, tit
    out["paired"] = {"both": int(m.group(1)), "only_C3": int(m.group(2)), "only_C2": int(m.group(3)), "neither": int(m.group(4))}
    assert sum(out["paired"].values()) == n
    m = re.search(r"clase == 'no cruza' \(record not opened\): B1=(\d+), C2=(\d+), C3=(\d+)", s); assert m, tit
    out["no_attempt"] = {"B1": int(m.group(1)), "C2": int(m.group(2)), "C3": int(m.group(3))}
    return out
crossed = {k: cruces(SEC[k], 24) for k in KEYS}; crossed_30 = cruces(SEC["kimi-p30"], 30)
for k in KEYS:                                  # las mismas cifras en el fichero de significación
    r = [x for x in sig["c3_frente_a_c2"] if x["brazo"] == SHORT[k]][0]
    assert (r["C2"], r["C3"], r["solo_C3"], r["solo_C2"], r["ambos"], r["ninguno"]) == (crossed[k]["C2"], crossed[k]["C3"], crossed[k]["paired"]["only_C3"], crossed[k]["paired"]["only_C2"], crossed[k]["paired"]["both"], crossed[k]["paired"]["neither"]), k
EV = J(P30 + "analisis/EVALUACION_p30.json")
assert EV["starts"] == 30 and all(EV["per_policy"][p]["crossed"] == crossed_30[p] for p in ("B1", "C2", "C3"))
assert all(EV["per_policy"][p]["no_attempt"] == crossed_30["no_attempt"][p] for p in ("B1", "C2", "C3"))
assert (EV["C3_test"]["successes"], EV["C3_test"]["counted"]) == (g1_30["success"], g1_30["counted"])
assert EV["C3_against_C2_by_start"] == {"both crossed": crossed_30["paired"]["both"], "only C3": crossed_30["paired"]["only_C3"], "only C2": crossed_30["paired"]["only_C2"], "neither": crossed_30["paired"]["neither"]}

# --- acciones fuera de la versión (dos guiones; tienen que coincidir)
def fuera(tag):
    d = J(RR + "d3_brazos/d3_%s.json" % tag); b = J(RR + "d3_brazos/segundo/%s/d3_resultado.json" % tag)
    assert set(d["control_C3_same_verdict_as_recorded"]) == {"True"}
    out = {}
    for pol in ("C3", "C2"):
        r = d["by_arm"][pol]; n = sum(r["participations"].values()); f = sum(v for g, v in r["gate"].items() if not g.startswith("admitida"))
        assert b["per_arm"][pol]["executed"] == n and sum(b["per_arm"][pol]["not_admitted_by_action"].values()) == f, (tag, pol)
        out[pol] = {"outside": f, "actions": n, "by_action": {a: v for a, v in b["per_arm"][pol]["not_admitted_by_action"].items() if v}}
    return out
outside = {k: fuera(k) for k in KEYS}; outside_30 = fuera("kimi-p30")

# --- repetición de las decisiones de C3 contra su versión
def repite(p, tag):
    sha(p, "replay_summary_%s.txt" % tag); t = io.open(p, encoding="utf-8").read(); assert "\n0 diferencias" in t, p
    g = lambda c: int(re.search(r"%s (\d+)" % c, t).group(1))
    return {"C3_decisions": g("decisiones_C3"), "comparisons": g("comparaciones"), "differences": 0}
replay = {k: repite(REP[k], k) for k in KEYS}; replay_30 = repite(REP["kimi-p30"], "kimi-p30")

# --- estados reales grabados leídos contra cada versión, y control
real = {}
for k in KEYS:
    s = J(RR + "salida_%s.json" % k); g = J(RR + "salida_g1_%s.json" % k); c = J(RR + "control_%s.json" % k)
    ls = list(s["por_lectura"].values()); assert all(x["todos"] == ls[0]["todos"] for x in ls) and s["estados"] == 11
    lg = [{z: x["todos"][z]["n"] for z in ("dentro", "fuera", "sin_resolver")} for x in g["por_lectura"].values()]; assert all(x == lg[0] for x in lg) and g["eventos"] == 136
    tr = lambda d: {"inside": d["dentro"], "outside": d["fuera"], "unresolved": d["sin_resolver"]}
    real[k] = {"physical_summit_stops": dict(tr(ls[0]["todos"]), states=s["estados"]), "physical_g1_events": dict(tr(lg[0]), events=g["eventos"]),
               "control_summit_sim_events": dict(tr(c["S1"]), events=c["S1"]["eventos"]), "control_g1_sim_events": dict(tr(c["S3"]), events=c["S3"]["eventos"])}
    if k == "kimi":
        luz = {"events": g["eventos"], "crossed": g["cruzo_de_todos"], "adequate": {"crossed": g["luz"]["adequate"]["cruzo"], "events": g["luz"]["adequate"]["n"]},
               "inadequate": {"crossed": g["luz"]["inadequate"]["cruzo"], "events": g["luz"]["inadequate"]["n"]}}
    else:
        assert g["cruzo_de_todos"] == luz["crossed"] and g["luz"]["adequate"]["cruzo"] == luz["adequate"]["crossed"] and g["luz"]["inadequate"]["n"] == luz["inadequate"]["events"]

out = {
 "what": "Aggregate counts of Experiment 2 (final dataset of manuscript V12.90). Counts only: no model answer, no release text, no trial row.",
 "assembled": "by code from the analysis outputs of 15 December 2026. " + "Admission counts, the governed-against-ungoverned comparison, the real-record reading and the physical G1's events were counted twice, the second time blind and with separate code; actions outside the release, with two scripts; replay, from the run records.",
 "arms": [{"key": k, "model": NAME[k]} for k in KEYS],
 "summit_xl_simulation_test": summit,
 "g1_simulation_test": {"kimi": dict(g1_30, note="fresh test of 30 starts, declared before the run"), "claude-opus-cc": g1_24["claude-opus-cc"], "gpt-luna-codex": g1_24["gpt-luna-codex"]},
 "g1_simulation_24_starts_kimi_trial_rule": g1_24["kimi"],
 "g1_simulation_crossed_24_starts": crossed,
 "g1_simulation_crossed_30_starts_kimi": crossed_30,
 "actions_outside_the_release_24_starts": outside,
 "actions_outside_the_release_30_starts_kimi": outside_30,
 "c3_replay_24_starts": replay,
 "c3_replay_30_starts_kimi": replay_30,
 "real_records_read_against_the_releases": real,
 "physical_g1_recorded_events": luz,
 "sources_sha256": dict(sorted(SRC.items())),
}
io.open(sys.argv[1], "w", encoding="utf-8").write(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
print("ok", sys.argv[1], len(SRC), "fuentes")
