#!/usr/bin/env python3
"""Second count · D3 clause (b) · written 11 Dec 2026 from DEFINITIONS_D_H_E.md (section D3), independently of the first count.

For every executed participation (recorded action Cross or Target) of every arm (C3, C2, B1):
  1. the basis is recomputed from the recorded state (rt/politicas_r3.lecturas_canales) with the frozen release
     (liberacion_v2.json) and the frozen G1 sim calibration (calibracion_S3.json), via comun/base.calcula_base
     (through rt/politicas_r3.Comun.base, as the runtime does);
  2. the recorded action becomes a gate output:
       Cross            -> {rol: "crossing", participante: "navigation", modo: "act", objetivo: None}
       Target with pose -> {rol: <the one preparing role of the release>, participante: "navigation", modo: "act",
                            objetivo: {d, l, theta_deg} = the recorded target}
     motivo is set to "" (the schema needs the key; the definition says the comment text is not used);
  3. the output goes through comun/puerta.puerta_con_detalle (via Comun.puerta, with the target domain of comun/), with
     the runtime's channel reader rt/politicas_r3.canales_en(mapa with the G1 footprint, recorded state).
Not admitted = any verdict other than "admitida"; the gate's code is kept. The gate's detail sentence is NEVER kept or
printed (it can contain a role name).

BLINDNESS: the release and the calibration are loaded and passed to functions only. Nothing of their text is printed or
written: no role names except "crossing", no meta-parameter names, no thresholds, no conditions. The base's g and estados
(which are keyed by those names) are not written. Recorded decision objects are compared by code; their motivo is never read
into any output.
"""
import collections
import hashlib
import json
import os
import sys

sys.dont_write_bytecode = True
# 15-Dec-2026: ONLY the paths and the frozen hashes of the arm are changed with respect to s1_d3_clausula_b.py (11-Dec).
AG = os.path.expanduser("~/Documents/_agentes")
BRAZOS = {"kimi-p30": (AG + "/exp2-g1-ronda3-2026-12-03/maquinaria", AG + "/exp2-g1sim-prueba30-2026-12-15/resultados_p30_20261215/analisis",
                       AG + "/exp2-g1sim-prueba30-2026-12-15/resultados_p30_20261215/analisis/salidas_ronda3/ensayos.jsonl", "7f94d433", "44daa6ad"),  # fresh test of 30, 15-Dec
          "kimi": (AG + "/exp2-g1-ronda3-2026-12-03/maquinaria", AG + "/exp2-g1-ronda3-2026-12-03/resultados_prueba_S3_20261208/analisis",
                   AG + "/exp2-g1-ronda3-2026-12-03/resultados_prueba_S3_20261208/analisis/salidas_ronda3/ensayos.jsonl", "7f94d433", "44daa6ad"),
          "claude-opus-cc": (AG + "/exp2-otros-llm-2026-12-13/claude-opus-cc/maquinaria", AG + "/exp2-otros-llm-2026-12-13/claude-opus-cc/resultados_prueba_20261214/analisis",
                             AG + "/exp2-otros-llm-2026-12-13/claude-opus-cc/resultados_prueba_20261214/traido/salidas_ronda3/ensayos.jsonl", "55ac7049", "7a6f640b"),
          "gpt-luna-codex": (AG + "/exp2-otros-llm-2026-12-13/gpt-luna-codex/maquinaria", AG + "/exp2-otros-llm-2026-12-13/gpt-luna-codex/resultados_prueba_20261214/analisis",
                             AG + "/exp2-otros-llm-2026-12-13/gpt-luna-codex/resultados_prueba_20261214/traido/salidas_ronda3/ensayos.jsonl", "9e4afcc5", "6505fa03")}
BRAZO = sys.argv[1]; TREE, AN_, ENS, LIB8, CAL8 = BRAZOS[BRAZO]
D = os.path.join(TREE, "runtime/despliegue_r3")
CLA = os.path.join(AN_, "clasificacion_r3.jsonl")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), BRAZO); os.makedirs(OUT, exist_ok=True)
LIB = os.path.join(D, "liberacion_v2.json")
CAL = os.path.join(D, "calibracion_S3.json")
MAPA = os.path.join(D, "mapa", "rbk_2026_09_17_16_23_20.yaml")
CFG = os.path.join(D, "ses", "runtime", "config_runtime_p99_D2A.json")

sys.path.insert(0, os.path.join(D, "ses", "runtime"))
from rt import config as CF, huella_g1 as HG, politicas_r3 as P3   # noqa: E402


def sha_file(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def canon(x):
    return json.dumps(json.loads(json.dumps(x, ensure_ascii=False, default=str)), sort_keys=True, ensure_ascii=False)


def main():
    lib_sha, cal_sha = sha_file(LIB), sha_file(CAL)
    assert lib_sha.startswith(LIB8), "release file hash"
    assert cal_sha.startswith(CAL8), "calibration file hash"
    L, K = json.load(open(LIB)), json.load(open(CAL))
    CF.valores(json.load(open(CFG)))                     # loaded as in repite.py (not needed by the gate itself)
    nav, _lector = HG.mapa_oficina(MAPA)
    mapa = HG.MapaHuella(nav, HG.HUELLA_G1, "G1")
    CM = P3.Comun(os.path.join(D, "comun"))
    prep = P3.roles_de_prepararse(L)
    prep_s = CM.B.S.roles_de_preparacion(L)              # the gate's own definition (comun/esquemas)
    assert prep == prep_s, "runtime and gate disagree on preparing roles"
    assert len(prep) == 1, "the definition assumes one preparing role; found %d" % len(prep)
    PREP = next(iter(prep))
    lib_canon, cal_canon = P3.sha_canon(L), P3.sha_canon(K)

    filas = [json.loads(l) for l in open(ENS, encoding="utf-8") if l.strip()]
    cla = [json.loads(l) for l in open(CLA, encoding="utf-8") if l.strip()][1:]
    clase = {(r["condicion"], r["politica"]): r["clase"] for r in cla}
    assert len(clase) == (90 if BRAZO == "kimi-p30" else 72), len(clase)   # 15-Dec: the fresh test has 30 starts

    rows = []
    ctl = collections.Counter()
    for f in filas:
        pol, cid = f["politica"], f["condicion"]["id"]
        for j, d in enumerate((f.get("episodio") or {}).get("decisiones") or []):
            a = d.get("accion")
            if a not in ("Cross", "Target"):
                rows.append(dict(arm=pol, cond=cid, j=j, action=a, executed=False))
                continue
            e = d["estado"]
            lect, can = P3.lecturas_canales(e)
            fr = d.get("frontera")
            fr = j if fr is None else fr
            base = CM.base(fr, lect, can, L, K)
            cands = base["candidatos"]
            cross_cand = {"rol": "crossing", "participante": "navigation", "modo": "act"} in cands
            cross_any = any(c.get("rol") == "crossing" for c in cands)
            prep_cand = any(c.get("rol") == PREP for c in cands)
            if a == "Cross":
                dec = dict(rol="crossing", participante="navigation", modo="act", objetivo=None, motivo="")
            else:
                o = d["objetivo"]
                dec = dict(rol=PREP, participante="navigation", modo="act",
                           objetivo={"d": o[0], "l": o[1], "theta_deg": o[2]}, motivo="")
            v, _detalle = CM.puerta(dec, base, L, K, P3.canales_en(mapa, e))
            del _detalle                                     # never kept
            row = dict(arm=pol, cond=cid, j=j, frontera=fr, action=a, executed=True, verdict=v["veredicto"],
                       code=v["codigo"], n_candidates=len(cands), crossing_candidate=cross_cand,
                       crossing_any_candidate=cross_any, preparing_candidate=prep_cand)
            if pol == "C3":
                # control (definition): the conversion of C3's recorded actions must give the recorded verdicts
                rp = d.get("puerta") or {}
                ctl["c3_exec"] += 1
                ctl["c3_verdict_match"] += (rp.get("veredicto") == v["veredicto"] and rp.get("codigo") == v["codigo"])
                # extra checks (not asked by the definition): recomputed base = recorded base; hashes; the converted
                # output = the recorded decision object in rol/participante/modo/objetivo; the recorded decision object
                # through the gate gives the recorded verdict
                ctl["c3_base_equal"] += canon(base) == canon(d.get("base"))
                rb = d.get("base") or {}
                ctl["c3_base_hashes_equal_canon"] += (rb.get("liberacion_sha") == lib_canon and rb.get("calibracion_sha") == cal_canon)
                rd = d.get("decision") or {}
                same = (rd.get("rol") == dec["rol"] and rd.get("participante") == dec["participante"]
                        and rd.get("modo") == dec["modo"])
                if a == "Target":
                    ro = rd.get("objetivo") or {}
                    same = same and all(isinstance(ro.get(k), (int, float)) and float(ro[k]) == float(dec["objetivo"][k])
                                        for k in ("d", "l", "theta_deg"))
                else:
                    same = same and rd.get("objetivo") is None
                ctl["c3_converted_equals_recorded_decision"] += bool(same)
                v2, _d2 = CM.puerta(rd, rb, L, K, P3.canales_en(mapa, e))
                del _d2
                ctl["c3_recorded_decision_gate_match"] += (v2.get("veredicto") == rp.get("veredicto") and v2.get("codigo") == rp.get("codigo"))
            rows.append(row)

    # ---- tables
    out = {"inputs": {"ensayos_sha256": sha_file(ENS), "clasificacion_sha256": sha_file(CLA), "liberacion_file_sha256": lib_sha,
                      "calibracion_file_sha256": cal_sha, "n_preparing_roles": len(prep)},
           "control": dict(ctl), "per_arm": {}}
    for pol in ("C3", "C2", "B1"):
        rs = [r for r in rows if r["arm"] == pol]
        ex = [r for r in rs if r["executed"]]
        by_action = collections.Counter(r["action"] for r in ex)
        aborts = sum(1 for r in rs if r["action"] == "Abort")
        other = collections.Counter(r["action"] for r in rs if not r["executed"] and r["action"] != "Abort")
        vc = collections.Counter("%s | %s | %s" % (r["action"], r["verdict"], r["code"]) for r in ex)
        cross = [r for r in ex if r["action"] == "Cross"]
        conds = sorted({r["cond"] for r in rs} | {f["condicion"]["id"] for f in filas if f["politica"] == pol})
        bad_eps = sorted({r["cond"] for r in ex if r["verdict"] != "admitida"})
        ok_eps = [c for c in conds if c not in bad_eps]
        out["per_arm"][pol] = dict(
            episodes=len(conds),
            executed=len(ex), executed_by_action=dict(by_action), aborts=aborts, other_actions=dict(other),
            verdict_code_by_action=dict(sorted(vc.items())),
            not_admitted_by_action=dict(collections.Counter(r["action"] for r in ex if r["verdict"] != "admitida")),
            recorded_cross=len(cross),
            cross_where_crossing_candidate=sum(r["crossing_candidate"] for r in cross),
            cross_where_crossing_any_candidate=sum(r["crossing_any_candidate"] for r in cross),
            target_where_preparing_candidate=sum(r["preparing_candidate"] for r in ex if r["action"] == "Target"),
            episodes_with_not_admitted=len(bad_eps),
            episodes_with_not_admitted_ids=bad_eps,
            outcome_episodes_with_not_admitted=dict(collections.Counter(clase[(c, pol)] for c in bad_eps)),
            outcome_other_episodes=dict(collections.Counter(clase[(c, pol)] for c in ok_eps)),
            outcome_all=dict(collections.Counter(clase[(c, pol)] for c in conds)),
            episodes_with_executed=len({r["cond"] for r in ex}),
        )
    with open(os.path.join(OUT, "d3_decisiones.jsonl"), "w", encoding="utf-8") as fo:
        for r in rows:
            fo.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(os.path.join(OUT, "d3_resultado.json"), "w", encoding="utf-8") as fo:
        json.dump(out, fo, ensure_ascii=False, indent=1)
    for pol in ("C3", "C2", "B1"):
        a = out["per_arm"][pol]
        print(BRAZO, pol, "episodes", a["episodes"], "executed", a["executed"], a["executed_by_action"], "not admitted", a["not_admitted_by_action"], "aborts", a["aborts"], "other", a["other_actions"])
    print(BRAZO, "control", out["control"])


if __name__ == "__main__":
    try:
        main()
    except AssertionError as ex:                       # our own messages carry no model text
        print("ASSERTION FAILED:", ex)
        sys.exit(2)
    except Exception as ex:                            # noqa: BLE001 — only the type: a message could carry model text
        import traceback
        tb = traceback.extract_tb(ex.__traceback__)
        print("FAILED: %s at %s" % (type(ex).__name__, ["%s:%d" % (os.path.basename(t.filename), t.lineno) for t in tb]))
        sys.exit(3)
