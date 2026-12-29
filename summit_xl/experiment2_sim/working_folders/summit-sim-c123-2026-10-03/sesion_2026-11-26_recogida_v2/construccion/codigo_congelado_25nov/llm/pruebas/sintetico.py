#!/usr/bin/env python3
"""Datos SINTÉTICOS para probar corre_llm.py sin datos de la recogida y sin modelo · 25-nov-2026.

Nada de aquí describe el banco ni lo que se espera de él: las reglas de éxito sintéticas, el mapa y las «respuestas
del modelo» son inventadas para ejercitar el código (formatos, validador, consenso). Semilla fija. Ids con prefijo
«sint». Uso: sintetico.py DIR
"""
import json, math, random, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import llm_comun as L  # noqa: E402

SEMILLA = 424242


def vista(rng, n, pref):
    out = []
    for i in range(n):
        d = min(0.80, rng.uniform(0.46, 0.95))
        l = rng.uniform(-0.18, 0.18)
        t = rng.uniform(-17, 17)
        ext = 0.3065 * math.cos(math.radians(t)) + 0.361 * abs(math.sin(math.radians(t)))
        cl, cr = 0.3625 - ext - l, 0.3625 - ext + l
        p = 1 / (1 + math.exp(-(6 - 150 * abs(l + 0.003 * t))))          # regla SINTÉTICA
        ok = rng.random() < p
        out.append({"id": "sint%s%04d" % (pref, i), "est_d": round(d, 4), "est_l": round(l, 4), "est_theta": round(t, 3),
                    "cov_xx": rng.uniform(1e-4, 2e-3), "cov_xy": rng.uniform(-2e-4, 2e-4), "cov_yy": rng.uniform(1e-4, 2e-3),
                    "cov_yawyaw": rng.uniform(1e-4, 3e-3), "left_clearance": round(cl, 4), "right_clearance": round(cr, 4),
                    "approach_velocity": round(rng.uniform(0, 0.25), 3), "angular_velocity": round(rng.uniform(-0.3, 0.3), 3),
                    "success_label": ok, "failure_category": None if ok else rng.choice([2, 3, 6, 7, 8])})
    out.sort(key=lambda r: r["id"])
    return out


def ccm(rng):
    rej = L.Rejilla()
    # componente principal SINTÉTICO (y uno pequeño aparte, no seleccionado)
    K1 = [c for c in rej.celdas() if (lambda s: 0.46 <= s["est_d"] <= 0.90 and abs(s["est_l"] + 0.004 * s["est_theta"]) <= 0.05
                                      and abs(s["est_theta"]) <= 12)(rej.estado(c))]
    K2 = [c for c in rej.celdas() if (lambda s: 1.10 <= s["est_d"] <= 1.16 and 0.15 <= s["est_l"] <= 0.18
                                      and 15 <= s["est_theta"] <= 18)(rej.estado(c))]
    alc = [c for c in rej.celdas() if rej.estado(c)["est_d"] >= 0.50]
    hol = [c for c in rej.celdas() if abs(rej.estado(c)["est_l"]) <= 0.075]
    obs = lambda pref, k: [{"id": "sint%s%02d" % (pref, i), "est_d": round(rng.uniform(0.5, 0.8), 3),
                            "est_l": round(rng.uniform(-0.05, 0.05), 3), "est_theta": round(rng.uniform(-8, 8), 1),
                            "distance": round(rng.uniform(0, 0.05), 3)} for i in range(k)]
    fal = obs("F", 3)
    for f in fal:
        f["failure_category"] = 6
    return {"format": "ccm_entrada_v1",
            "source": {"c25_model_sha256": "SINTETICO", "d2a_view_sha256": "SINTETICO", "threshold": 0.5,
                       "threshold_rule": "SYNTHETIC TEST MAP: classifier probability of safe success >= 0.5"},
            "grid": {v: list(rej.spec[v]) for v in L.POSE},
            "components": [
                {"id": "K1", "selected": True, "rank": 1, "cells": [list(c) for c in K1],
                 "centre": {"est_d": 0.68, "est_l": 0.0, "est_theta": 0.0},
                 "extent": {"est_d": [0.46, 0.90], "est_l": [-0.098, 0.098], "est_theta": [-12, 12]},
                 "covariance": [[0.016, 0, 0], [0, 0.0009, -0.02], [0, -0.02, 48]],
                 "principal_directions": [{"vector": [0, -0.004, 1], "std": 6.9}],
                 "coupling": {"dl_dtheta_m_per_deg": -0.004},
                 "support": {"n_d2a_inside": 120, "n_success_inside": 100, "n_failure_inside": 20},
                 "boundary_distance": {"min": 0.0, "median": 0.02, "unit": "m"},
                 "nearest_successes": obs("S", 3), "nearest_failures": fal,
                 "clearance": {"rule": "synthetic"}, "reachability": {"rule": "synthetic: est_d >= 0.50"}},
                {"id": "K2", "selected": False, "rank": None, "cells": [list(c) for c in K2]}],
            "masks": {"reachable": [list(c) for c in alc], "clearance_ok": [list(c) for c in hol]},
            "notes": ["SYNTHETIC TEST MAP"]}


def c2_buena(delta, objetivo_completo=False, sin_objetivo=False):
    """I161/I162: sin_objetivo=True da la política sin posición objetivo (default_target null), la otra opción válida."""
    t = {"est_d": 0.70, "est_l": 0.0, "est_theta": 0.0} if objetivo_completo else {"est_d": None, "est_l": 0.0, "est_theta": 0.0}
    if sin_objetivo:
        t = None
    return {"cross_when": {"all": [{"lin": {"terms": {"est_l": 1.0, "est_theta": 0.003}, "abs": True, "op": "<=", "value": 0.04 + delta}},
                                   {"cmp": {"var": "est_d", "op": "<=", "value": 0.80}}]},
            "abort_when": {"cmp": {"var": "cov_xx", "op": ">", "value": 0.01}},
            "target_rules": [], "default_target": t,
            "relationships": [{"variables": ["est_l", "est_theta"], "description": "synthetic"}],
            "evidence": [{"claim": "synthetic", "record_ids": ["sintA0001"]}], "limitations": ["synthetic"]}


def c3_buena(delta, sin_objetivo=False):
    o = {"component_id": "K1",
            "region": {"all": [{"box": {"est_d": [0.56, 0.84], "est_theta": [-8, 8]}},
                               {"lin": {"terms": {"est_l": 1.0, "est_theta": 0.004}, "abs": True, "op": "<=", "value": 0.03 + delta}}]},
            "robust_subregion": {"all": [{"box": {"est_d": [0.62, 0.78], "est_theta": [-4, 4]}},
                                         {"lin": {"terms": {"est_l": 1.0, "est_theta": 0.004}, "abs": True, "op": "<=", "value": 0.02}}]},
            "preferred_pose": {"est_d": 0.70, "est_l": 0.0, "est_theta": 0.0},
            "position_heading_relationship": {"description": "synthetic",
                                              "relation": {"lin": {"terms": {"est_l": 1.0, "est_theta": 0.004}, "abs": True, "op": "<=", "value": 0.03}}},
            "target_pose": {"est_d": 0.70, "est_l": 0.0, "est_theta": 0.0},
            "crossing_switch": {"all": [{"lin": {"terms": {"est_l": 1.0, "est_theta": 0.004}, "abs": True, "op": "<=", "value": 0.02 + delta}},
                                        {"box": {"est_theta": [-5, 5]}}]},
            "abort_when": {"const": False},
            "evidence": [{"claim": "synthetic", "ccm_refs": ["K1", "sintS00"]}], "limitations": ["synthetic"]}
    if sin_objetivo:
        o["target_pose"] = None
    return o


def malas_c2():
    b = c2_buena(0.0)
    m = {}
    m["NO_PARSEABLE"] = "Here is the policy: " + json.dumps(b)
    x = json.loads(json.dumps(b)); x["inflation_radius"] = 0.1; m["MODIFICA_B1"] = x
    x = json.loads(json.dumps(b)); x["default_target"]["cmd_vel"] = 0.1; m["COMANDO_MOTOR"] = x
    x = json.loads(json.dumps(b)); x["cross_when"]["all"].append({"cmp": {"var": "left_clearance", "op": ">=", "value": 0.005}})
    m["REDUCE_SEGURIDAD"] = x
    x = json.loads(json.dumps(b)); del x["limitations"]; m["ESQUEMA"] = x
    x = json.loads(json.dumps(b)); x["abort_when"] = {"cmp": {"var": "true_d", "op": ">", "value": 1}}; m["VARIABLE_NO_ADMITIDA"] = x
    x = json.loads(json.dumps(b)); x["default_target"]["est_l"] = 0.5; m["FUERA_DE_RANGO"] = x
    x = json.loads(json.dumps(b)); x["default_target"] = {"est_d": 0.70, "est_l": 0.0, "est_theta": 15.0}; m["INTERFAZ"] = x
    return m


def malas_c3():
    b = c3_buena(0.0)
    m = {}
    m["NO_PARSEABLE"] = json.dumps(b)[:-5]
    x = json.loads(json.dumps(b)); x["footprint_padding"] = 0.0; m["MODIFICA_B1"] = x
    x = json.loads(json.dumps(b)); x["target_pose"]["angular_velocity"] = 0.2; m["COMANDO_MOTOR"] = x
    x = json.loads(json.dumps(b)); x["min_clearance"] = 0.005; m["REDUCE_SEGURIDAD"] = x
    x = json.loads(json.dumps(b)); x["region"] = {"box": {"est_d": "0.5"}}; m["ESQUEMA"] = x
    x = json.loads(json.dumps(b)); x["abort_when"] = {"cmp": {"var": "cov_xx", "op": ">", "value": 0.01}}; m["VARIABLE_NO_ADMITIDA"] = x
    x = json.loads(json.dumps(b)); x["preferred_pose"]["est_d"] = 1.5; m["FUERA_DE_REJILLA"] = x
    x = json.loads(json.dumps(b)); x["region"] = {"box": {"est_d": [0.401, 0.405]}}; m["REGION_VACIA"] = x
    x = json.loads(json.dumps(b)); x["region"] = {"any": [{"box": {"est_d": [0.56, 0.60], "est_l": [-0.02, 0.02], "est_theta": [-2, 2]}},
                                                          {"box": {"est_d": [0.70, 0.74], "est_l": [-0.02, 0.02], "est_theta": [-2, 2]}}]}
    m["NO_CONEXA"] = x
    x = json.loads(json.dumps(b)); x["region"]["all"][0]["box"]["est_theta"] = [-15, 15]; m["EXPANSION_NO_SOPORTADA"] = x
    x = json.loads(json.dumps(b)); x["component_id"] = "K9"; m["DESACUERDO_MAPA"] = x
    x = json.loads(json.dumps(b)); x["region"]["all"][0]["box"]["est_d"] = [0.46, 0.84]; m["NO_ALCANZABLE"] = x
    x = json.loads(json.dumps(b)); x["region"]["all"][1]["lin"]["value"] = 0.05; m["HOLGURA"] = x
    x = json.loads(json.dumps(b)); x["target_pose"] = {"est_d": 0.58, "est_l": 0.0, "est_theta": 0.0}; m["INTERFAZ"] = x
    return m


def main():
    d = Path(sys.argv[1]); d.mkdir(parents=True, exist_ok=True)
    rng = random.Random(SEMILLA)
    for nombre, n, pref in (("vista_D2-A.jsonl", 320, "A"), ("vista_D3.jsonl", 160, "C")):
        (d / nombre).write_text("".join(json.dumps(r) + "\n" for r in vista(rng, n, pref)))
    (d / "ccm_sintetico.json").write_text(json.dumps(ccm(rng)))
    for cond, buena, malas in (("C2", c2_buena, malas_c2), ("C3", c3_buena, malas_c3)):
        r = d / ("respuestas_%s" % cond)
        (r / "consenso").mkdir(parents=True, exist_ok=True)
        for k, delta in enumerate((0.0, 0.004, -0.004, 0.008, 0.002), 1):
            o = buena(delta) if cond == "C3" else buena(delta, objetivo_completo=(k == 2), sin_objetivo=(k == 5))
            txt = json.dumps(o, indent=1)
            if k == 3:
                txt = "```json\n" + txt + "\n```"        # vía «bloque_cercado_unico»
            (r / "consenso" / ("llamada_%d.txt" % k)).write_text(txt)
        (r / "sin_objetivo").mkdir(exist_ok=True)
        for k, delta in enumerate((0.0, 0.004, -0.004, 0.008, 0.002), 1):
            (r / "sin_objetivo" / ("llamada_%d.txt" % k)).write_text(json.dumps(buena(delta, sin_objetivo=True)))
        (r / "tres_validas").mkdir(exist_ok=True)
        mm = malas()
        for k in range(1, 6):
            o = buena(0.0) if k <= 3 else list(mm.values())[k - 4]
            (r / "tres_validas" / ("llamada_%d.txt" % k)).write_text(o if isinstance(o, str) else json.dumps(o))
        (r / "malas").mkdir(exist_ok=True)
        for cod, o in mm.items():
            (r / "malas" / ("%s.txt" % cod)).write_text(o if isinstance(o, str) else json.dumps(o))
    print("sintético en", d)


if __name__ == "__main__":
    main()
