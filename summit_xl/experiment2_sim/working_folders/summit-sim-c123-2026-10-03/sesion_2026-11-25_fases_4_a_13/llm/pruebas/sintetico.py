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
    # regla A (27-nov): la región que se salía del mapa (θ ±15 con K1 en ±12) ya no es EXPANSION_NO_SOPORTADA: se recorta
    # y pasa (está en recortadas_c3(), «theta15_antes_expansion»)
    x = json.loads(json.dumps(b)); x["component_id"] = "K9"; m["DESACUERDO_MAPA"] = x
    x = json.loads(json.dumps(b)); x["region"]["all"][0]["box"]["est_d"] = [0.46, 0.84]; m["NO_ALCANZABLE"] = x
    x = json.loads(json.dumps(b)); x["region"]["all"][1]["lin"]["value"] = 0.05; m["HOLGURA"] = x
    x = json.loads(json.dumps(b)); x["target_pose"] = {"est_d": 0.58, "est_l": 0.0, "est_theta": 0.0}; m["INTERFAZ"] = x
    return m


POSE3 = ("est_d", "est_l", "est_theta")


def c3_caja(lh, t, component_id="K1", pose=(0.70, 0.0, 0.0), robusta=None):
    """Regla A (27-nov): una salida de C3 cuya región es una CAJA (d 0,56–0,84, |l| ≤ lh, |θ| ≤ t) sobre el componente
    K1, que es oblicuo (|l + 0,004 θ| ≤ 0,05, |θ| ≤ 12): la caja se sale de él por las esquinas. lh 0,01 y t 11 → 30 de
    1035 celdas fuera (2,9 %); lh 0,04 y t 8 → 300 de 2295 (13,1 %). Robusta y cruce dentro de K1."""
    p = dict(zip(POSE3, pose))
    return {"component_id": component_id,
            "region": {"box": {"est_d": [0.56, 0.84], "est_l": [-lh - 1e-9, lh + 1e-9], "est_theta": [-t, t]}},
            "robust_subregion": robusta or {"box": {"est_d": [0.66, 0.74], "est_l": [-0.01 - 1e-9, 0.01 + 1e-9],
                                                    "est_theta": [-3, 3]}},
            "preferred_pose": dict(p), "target_pose": dict(p),
            "position_heading_relationship": {"description": "synthetic", "relation": None},
            "crossing_switch": {"all": [{"lin": {"terms": {"est_l": 1.0, "est_theta": 0.004}, "abs": True, "op": "<=",
                                                 "value": 0.02}}, {"box": {"est_theta": [-5, 5]}}]},
            "abort_when": {"const": False},
            "evidence": [{"claim": "synthetic", "ccm_refs": ["K1"]}], "limitations": ["synthetic"]}


def ccm_u():
    """Regla A: mapa SINTÉTICO con el componente seleccionado en U (irregular) y uno NO seleccionado en el hueco:
    K1 (seleccionado) = brazos l ∈ [−0,15, −0,08] ∪ [0,08, 0,15] con d ∈ [0,50, 0,90] y fondo d ∈ [0,50, 0,58] con
    l ∈ [−0,15, 0,15]; K3 (no seleccionado) = hueco l ∈ [−0,06, 0,06], d ∈ [0,62, 0,90]; los dos con |θ| ≤ 10. Sin
    máscaras de alcance ni de holgura (no se comprueban: aquí sólo se mira el recorte)."""
    rej = L.Rejilla()
    e = rej.estado
    brazo = lambda s: 0.08 - 1e-9 <= abs(s["est_l"]) <= 0.15 + 1e-9 and 0.50 - 1e-9 <= s["est_d"] <= 0.90 + 1e-9
    fondo = lambda s: abs(s["est_l"]) <= 0.15 + 1e-9 and 0.50 - 1e-9 <= s["est_d"] <= 0.58 + 1e-9
    K1 = [c for c in rej.celdas() if abs(e(c)["est_theta"]) <= 10 and (brazo(e(c)) or fondo(e(c)))]
    K3 = [c for c in rej.celdas() if abs(e(c)["est_theta"]) <= 10 and abs(e(c)["est_l"]) <= 0.06 + 1e-9
          and 0.62 - 1e-9 <= e(c)["est_d"] <= 0.90 + 1e-9]
    return {"format": "ccm_entrada_v1",
            "source": {"c25_model_sha256": "SINTETICO", "d2a_view_sha256": "SINTETICO", "threshold": 0.5,
                       "threshold_rule": "SYNTHETIC TEST MAP (U-shaped selected component)"},
            "grid": {v: list(rej.spec[v]) for v in L.POSE},
            "components": [{"id": "K1", "selected": True, "rank": 1, "cells": [list(c) for c in K1],
                            "nearest_successes": [], "nearest_failures": []},
                           {"id": "K3", "selected": False, "rank": None, "cells": [list(c) for c in K3]}],
            "masks": {"reachable": None, "clearance_ok": None}, "notes": ["SYNTHETIC TEST MAP"]}


def recortadas_c3():
    """Regla A: {nombre: (salida, mapa, código esperado)} — mapa «K» = ccm_sintetico.json, «U» = ccm_u.json."""
    b = c3_buena(0.0)
    x = json.loads(json.dumps(b)); x["region"]["all"][0]["box"]["est_theta"] = [-15, 15]   # el viejo EXPANSION_NO_SOPORTADA

    def caja_u(d0, pose, rob):
        return {"component_id": "K1",
                "region": {"box": {"est_d": [d0, 0.86], "est_l": [-0.12 - 1e-9, 0.12 + 1e-9], "est_theta": [-4, 4]}},
                "robust_subregion": rob, "preferred_pose": dict(zip(POSE3, pose)), "target_pose": dict(zip(POSE3, pose)),
                "position_heading_relationship": {"description": "synthetic", "relation": None},
                "crossing_switch": {"const": True}, "abort_when": {"const": False},
                "evidence": [{"claim": "synthetic", "ccm_refs": ["K1"]}], "limitations": ["synthetic"]}
    rob_fondo = {"box": {"est_d": [0.52, 0.56], "est_l": [-0.04 - 1e-9, 0.04 + 1e-9], "est_theta": [-2, 2]}}
    rob_brazo = {"box": {"est_d": [0.74, 0.78], "est_l": [0.10 - 1e-9, 0.10 + 1e-9], "est_theta": [-1, 1]}}
    return {"caja_3pc": (c3_caja(0.01, 11), "K", "OK"),
            "caja_13pc": (c3_caja(0.04, 8), "K", "OK"),
            "theta15_antes_expansion": (x, "K", "OK"),
            # hacia el componente NO seleccionado K3 (el hueco de la U): recortada, y se rechaza por lo que quede
            "u_brazos_no_conexa": (caja_u(0.66, (0.76, 0.10, 0.0), rob_brazo), "U", "NO_CONEXA"),
            "u_pose_en_el_hueco": (caja_u(0.52, (0.76, 0.0, 0.0), rob_fondo), "U", "INTERFAZ"),
            "u_recortada_pasa": (caja_u(0.52, (0.54, 0.0, 0.0), rob_fondo), "U", "OK")}


def main():
    d = Path(sys.argv[1]); d.mkdir(parents=True, exist_ok=True)
    rng = random.Random(SEMILLA)
    for nombre, n, pref in (("vista_D2-A.jsonl", 320, "A"), ("vista_D3.jsonl", 160, "C")):
        (d / nombre).write_text("".join(json.dumps(r) + "\n" for r in vista(rng, n, pref)))
    (d / "ccm_sintetico.json").write_text(json.dumps(ccm(rng)))
    (d / "ccm_u.json").write_text(json.dumps(ccm_u()))                       # regla A (27-nov)
    rc = d / "respuestas_C3" / "recortadas"
    rc.mkdir(parents=True, exist_ok=True)
    esperados = {}
    for nombre, (o, mapa, cod) in recortadas_c3().items():
        (rc / ("%s.txt" % nombre)).write_text(json.dumps(o))
        esperados[nombre] = {"mapa": mapa, "codigo": cod}
    (rc / "esperados.json").write_text(json.dumps(esperados, indent=1))
    rcc = d / "respuestas_C3" / "recorte_consenso"                           # 5 cajas que se salen de K1 (8–19 %)
    rcc.mkdir(parents=True, exist_ok=True)
    for k, (lh, t) in enumerate(((0.04, 8), (0.04, 7), (0.03, 8), (0.04, 9), (0.05, 8)), 1):
        (rcc / ("llamada_%d.txt" % k)).write_text(json.dumps(c3_caja(lh, t)))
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
