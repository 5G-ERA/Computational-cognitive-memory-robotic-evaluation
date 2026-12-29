#!/usr/bin/env python3
"""Exploration §3 · physical G1 · the 136 recorded events. Follows DEFINITION_exploration.md; events, labels,
attribution and cells as in e3_por_luz.py (plan of 9 Dec). Counts only."""
import collections, hashlib, json, os, sys
import numpy as np
from decimal import Decimal, ROUND_FLOOR
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cotas as K
G = os.path.expanduser("~/Documents/_agentes/exp2-g1-fisico-A3-A5-2026-12-06/eventos_G1_fisico.jsonl")
assert hashlib.sha256(open(G, "rb").read()).hexdigest().startswith("dbc42684")
NA = "na"
def tramo(x, paso):
    return int((Decimal(repr(float(x))) / Decimal(paso)).to_integral_value(rounding=ROUND_FLOOR))
ev = [json.loads(l) for l in open(G) if l.strip()]
vs = np.array([e["lecturas"].get("v_lineal") for e in ev if e["lecturas"].get("v_lineal") is not None], float)
cortes = tuple(np.quantile(vs, [1 / 3, 2 / 3]))
def vel(e):
    v = e["lecturas"].get("v_lineal")
    return NA if v is None else (0 if v <= cortes[0] else (1 if v <= cortes[1] else 2))
def hol(e):
    L = e["lecturas"]; h = L.get("holgura_min_m")
    if h is None and L.get("holgura_izq_m") is not None and L.get("holgura_der_m") is not None:
        h = min(L["holgura_izq_m"], L["holgura_der_m"])
    return NA if h is None else tramo(h, "0.10")
luces = collections.Counter(str(e.get("luz")) for e in ev)
out = {"events": len(ev), "by_light_all_events": dict(luces)}
def fila(xs, campo): return K.fila(sum(int(e[campo]) for e in xs), len(xs))
for nombre, campo in (("operator_label", "y_primaria"), ("detector_label", "y_sensibilidad")):
    evs = [e for e in ev if e.get(campo) is not None and not (e.get(campo) == 0 and e.get("atribuible") == 1)]
    o = {"events_used": len(evs), "by_light": {l: fila([e for e in evs if (e.get("luz") or NA) == l], campo) for l in sorted({(e.get("luz") or NA) for e in evs})}}
    luz_ok = [l for l in o["by_light"] if o["by_light"][l]["n"] == 89]
    assert len(luz_ok) == 1, o["by_light"]
    ad = [e for e in evs if (e.get("luz") or NA) == luz_ok[0]]
    o["adequate_light_value_found_by_n_89"] = True
    bandas = sorted({hol(e) for e in ad if hol(e) != NA})
    o["adequate_clearance_not_recorded"] = sum(hol(e) == NA for e in ad); o["adequate_speed_not_recorded"] = sum(vel(e) == NA for e in ad)
    o["adequate_by_clearance_band"] = {"%.1f to %.1f m" % (b * 0.1, b * 0.1 + 0.1): fila([e for e in ad if hol(e) == b], campo) for b in bandas}
    o["adequate_clearance_at_least"] = {"%.1f m" % (b * 0.1): fila([e for e in ad if hol(e) != NA and hol(e) >= b], campo) for b in bandas}
    o["adequate_by_speed_tercile"] = {str(t): fila([e for e in ad if vel(e) == t], campo) for t in (0, 1, 2)}
    o["adequate_speed_lowest_terciles"] = {"lowest": fila([e for e in ad if vel(e) == 0], campo), "lowest two": fila([e for e in ad if vel(e) in (0, 1)], campo),
                                           "all three": fila([e for e in ad if vel(e) in (0, 1, 2)], campo)}
    celdas = collections.defaultdict(list)
    for e in ad: celdas[(vel(e), hol(e))].append(int(e[campo]))
    sin_fallo = {c: v for c, v in celdas.items() if all(v)}
    o["adequate_cells"] = {"cells": len(celdas), "cells_with_no_failure": len(sin_fallo), "events_in_them": sum(len(v) for v in sin_fallo.values()),
                           "largest_cell_with_no_failure": max((len(v) for v in sin_fallo.values()), default=0),
                           "cells_with_no_safe_crossing": sum(1 for v in celdas.values() if not any(v)),
                           "bound_for_the_union_of_cells_with_no_failure": K.fila(sum(len(v) for v in sin_fallo.values()), sum(len(v) for v in sin_fallo.values()))}
    out[nombre] = o
out["speed_tercile_cut_points_from_all_events"] = [round(float(c), 3) for c in cortes]
print(json.dumps(out, ensure_ascii=False, indent=1))
