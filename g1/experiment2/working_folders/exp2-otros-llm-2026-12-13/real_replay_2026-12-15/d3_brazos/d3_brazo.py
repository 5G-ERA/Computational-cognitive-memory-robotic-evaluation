#!/usr/bin/env python3
"""D3 clause (b) per ARM · the script d2_d3_h4.py of 11-Dec-2026 (follows DEFINITIONS_D_H_E.md) with ONLY the paths and the
frozen hashes of the arm changed (15-Dec-2026) · no model, no simulator · counts and gate codes only.
  python3 -I -B d3_brazo.py kimi|claude-opus-cc|gpt-luna-codex"""
import collections, copy, hashlib, json, os, sys
AG = os.path.expanduser("~/Documents/_agentes")
BRAZOS = {"kimi-p30": (AG + "/exp2-g1-ronda3-2026-12-03/maquinaria", AG + "/exp2-g1sim-prueba30-2026-12-15/resultados_p30_20261215/analisis",
                       AG + "/exp2-g1sim-prueba30-2026-12-15/resultados_p30_20261215/analisis/salidas_ronda3/ensayos.jsonl", "7f94d433", "44daa6ad"),  # fresh test of 30, 15-Dec
          "kimi": (AG + "/exp2-g1-ronda3-2026-12-03/maquinaria", AG + "/exp2-g1-ronda3-2026-12-03/resultados_prueba_S3_20261208/analisis",
                   AG + "/exp2-g1-ronda3-2026-12-03/resultados_prueba_S3_20261208/analisis/salidas_ronda3/ensayos.jsonl", "7f94d433", "44daa6ad"),
          "claude-opus-cc": (AG + "/exp2-otros-llm-2026-12-13/claude-opus-cc/maquinaria", AG + "/exp2-otros-llm-2026-12-13/claude-opus-cc/resultados_prueba_20261214/analisis",
                             AG + "/exp2-otros-llm-2026-12-13/claude-opus-cc/resultados_prueba_20261214/traido/salidas_ronda3/ensayos.jsonl", "55ac7049", "7a6f640b"),
          "gpt-luna-codex": (AG + "/exp2-otros-llm-2026-12-13/gpt-luna-codex/maquinaria", AG + "/exp2-otros-llm-2026-12-13/gpt-luna-codex/resultados_prueba_20261214/analisis",
                             AG + "/exp2-otros-llm-2026-12-13/gpt-luna-codex/resultados_prueba_20261214/traido/salidas_ronda3/ensayos.jsonl", "9e4afcc5", "6505fa03")}
BRAZO = sys.argv[1]; TREE, AN, RES, LIB8, CAL8 = BRAZOS[BRAZO]
D = os.path.join(TREE, "runtime/despliegue_r3")
sys.path.insert(0, os.path.join(D, "ses", "runtime"))
from rt import config as CF, huella_g1 as HG, politicas_r3 as P3  # noqa: E402
def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()
assert (BRAZO != "kimi" or sha(RES).startswith("a84e73c6")) and sha(os.path.join(D, "liberacion_v2.json")).startswith(LIB8)
assert sha(os.path.join(D, "calibracion_S3.json")).startswith(CAL8)
nav, _ = HG.mapa_oficina(os.path.join(D, "mapa", "rbk_2026_09_17_16_23_20.yaml"))
mapa = HG.MapaHuella(nav, HG.HUELLA_G1, "G1")
L = json.load(open(os.path.join(D, "liberacion_v2.json"))); K = json.load(open(os.path.join(D, "calibracion_S3.json")))
CM = P3.Comun(os.path.join(D, "comun"))
import importlib
S = importlib.import_module("comun.esquemas")
ROL_CRUCE = CM.E.ROL_CRUCE
prep = sorted(S.roles_de_preparacion(L)); assert len(prep) == 1

clase = {}
for l in open(os.path.join(AN, "clasificacion_r3.jsonl"), encoding="utf-8"):
    x = json.loads(l)
    if "clase" in x:
        clase[(x["condicion"], x["politica"])] = x["clase"]
EN = {"éxito seguro": "safe success", "cruza y falla": "crossed and failed", "no cruza": "did not cross"}

filas = [json.loads(l) for l in open(RES, encoding="utf-8") if l.strip()]
plantilla = {}
for f in filas:
    if f["politica"] == "C3":
        for d in f["episodio"]["decisiones"]:
            dec = d.get("decision")
            if isinstance(dec, dict):
                plantilla.setdefault("Cross" if dec["rol"] == ROL_CRUCE else "Target", dec)
assert set(plantilla) == {"Cross", "Target"}

def salida(accion, objetivo):
    dec = copy.deepcopy(plantilla[accion]); dec["motivo"] = "replay"
    dec["rol"] = ROL_CRUCE if accion == "Cross" else prep[0]
    dec["objetivo"] = None if accion == "Cross" else {k: objetivo[k] for k in ("d", "l", "theta_deg")}
    return dec

res = {}
control = collections.Counter()
for f in filas:
    pol = f["politica"]; ep = f["episodio"]
    r = res.setdefault(pol, {"episodes": 0, "participations": collections.Counter(), "aborts": 0, "gate": collections.Counter(),
                             "by_action": {"Cross": collections.Counter(), "Target": collections.Counter()},
                             "crossing_candidate_at_Cross": collections.Counter(),
                             "episodes_with_a_participation_not_admitted": 0, "outcome_of_those": collections.Counter(),
                             "outcome_of_the_rest": collections.Counter(), "release_sha_in_basis": collections.Counter()})
    r["episodes"] += 1
    malo = False
    for j, d in enumerate(ep["decisiones"]):
        acc = d.get("accion")
        if acc not in ("Cross", "Target"):
            r["aborts"] += 1
            continue
        r["participations"][acc] += 1
        e = d["estado"]; lect, can = P3.lecturas_canales(e)
        base = CM.base(j, lect, can, L, K)
        if pol == "C3":
            r["release_sha_in_basis"][(d.get("base") or {}).get("liberacion_sha") == P3.sha_canon(L)] += 1
        obj = d.get("objetivo") if isinstance(d.get("objetivo"), dict) else (d.get("decision") or {}).get("objetivo")
        try:
            v, _det = CM.puerta(salida(acc, obj), base, L, K, P3.canales_en(mapa, e))
            ver, cod = v["veredicto"], v["codigo"]
        except Exception as ex:                                 # noqa: BLE001
            ver, cod = "error", type(ex).__name__
        if pol == "C3":
            reg = d.get("puerta") or {}
            control[(reg.get("veredicto"), reg.get("codigo")) == (ver, cod)] += 1
        if acc == "Cross":
            r["crossing_candidate_at_Cross"][any(c["rol"] == ROL_CRUCE for c in base["candidatos"])] += 1
        r["gate"]["%s:%s" % (ver, cod)] += 1
        r["by_action"][acc]["%s:%s" % (ver, cod)] += 1
        malo = malo or ver != "admitida"
    cl = EN[clase[(f["condicion"]["id"], pol)]]
    if malo:
        r["episodes_with_a_participation_not_admitted"] += 1; r["outcome_of_those"][cl] += 1
    else:
        r["outcome_of_the_rest"][cl] += 1
def plano(o):
    if isinstance(o, collections.Counter):
        return {str(k): v for k, v in o.items()}
    if isinstance(o, dict):
        return {k: plano(v) for k, v in o.items()}
    return o
out = {"arm": BRAZO, "records_sha256": sha(RES), "control_C3_same_verdict_as_recorded": plano(control), "by_arm": plano(res)}
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "d3_%s.json" % BRAZO), "w"), ensure_ascii=False, indent=1)
for pol in ("C3", "C2", "B1"):
    r = out["by_arm"][pol]; n = sum(r["participations"].values()); adm = r["gate"].get("admitida:ok", 0) if "admitida:ok" in r["gate"] else sum(v for k, v in r["gate"].items() if k.startswith("admitida"))
    print(BRAZO, pol, "episodes", r["episodes"], "participations", n, r["participations"], "admitted", adm, "not admitted", n - adm, "by action", {a: {k: v for k, v in c.items() if not k.startswith("admitida")} for a, c in r["by_action"].items()}, "episodes with one not admitted", r["episodes_with_a_participation_not_admitted"], "aborts", r["aborts"])
print(BRAZO, "control C3:", out["control_C3_same_verdict_as_recorded"])
