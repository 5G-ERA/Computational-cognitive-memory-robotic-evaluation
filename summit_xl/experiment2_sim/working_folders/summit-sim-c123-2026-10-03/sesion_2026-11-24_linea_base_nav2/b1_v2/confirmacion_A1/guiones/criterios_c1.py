#!/usr/bin/env python3
"""Confirmación de A1 (B1 v2, 24-nov-2026): aplica los criterios v2 tal cual (LECTURA_DECLARADA.md) a los .ana.jsonl
de las dos máquinas. Sólo cuenta; escribe un JSON con todo.

  python3 criterios_c1.py SALIDA.json C1_gpuedge.ana.jsonl C1_a6000.ana.jsonl
"""
import json, math, sys
from collections import Counter, defaultdict

SEGUROS = {1, 2, 3, 5, 8}


def wilson(x, n, z=1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    p = x / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)


def fisher(a, b, c, d):
    """Fisher exacta bilateral de [[a, b], [c, d]] (filas: grupos; columnas: éxito, fallo)."""
    n1, n2, m1 = a + b, c + d, a + c; N = n1 + n2
    def pr(x):
        return math.comb(n1, x) * math.comb(n2, m1 - x) / math.comb(N, m1)
    lo, hi = max(0, m1 - n2), min(m1, n1); p0 = pr(a)
    return min(1.0, sum(pr(x) for x in range(lo, hi + 1) if pr(x) <= p0 * (1 + 1e-9)))


def maq(r):
    return "gpuedge" if r["banco"].startswith("v2g") else "a6000"


def bloque(V):
    n = len(V); x = sum(1 for r in V if r["success_label"])
    ch = sum(1 for r in V if r.get("choque"))
    hb = sum(1 for r in V if (r.get("minimum_clearance") if r.get("minimum_clearance") is not None else 9) < 0.010 and not r.get("choque"))
    hb_ex = sum(1 for r in V if r["success_label"] and (r.get("minimum_clearance") or 9) < 0.020)
    cats = Counter(str(r["failure_category"]) for r in V if not r["success_label"])
    lo, hi = wilson(x, n)
    hol = sorted(r["minimum_clearance"] for r in V if r["success_label"])
    return dict(n=n, exitos=x, tasa=x / n if n else None, wilson=[lo, hi], choques=ch, holgura_baja=hb, exitos_bajo_2cm=hb_ex,
                categorias=dict(sorted(cats.items())), holgura_mediana_exitos=hol[len(hol) // 2] if hol else None,
                holgura_min_exitos=hol[0] if hol else None)


def main():
    out = sys.argv[1]; R = []
    for f in sys.argv[2:]:
        R += [json.loads(l) for l in open(f)]
    C = [r for r in R if r["trial_id"].startswith("C1c_")]; P = [r for r in R if r["trial_id"].startswith("C1p_")]
    exc = [dict(trial_id=r["trial_id"], maq=maq(r), cat=r["failure_category"], motivo=r.get("motivo_sistema")) for r in R if r.get("excluido")]
    Cv = [r for r in C if not r.get("excluido")]; Pv = [r for r in P if not r.get("excluido")]
    res = dict(n_registros=len(R), n_centro=len(C), n_piloto=len(P), excluidos=exc)
    res["centro"] = bloque(Cv); res["centro_por_maquina"] = {m: bloque([r for r in Cv if maq(r) == m]) for m in ("gpuedge", "a6000")}
    ce = res["centro"]
    res["crit_centro"] = dict(n_ge_60=ce["n"] >= 60, tasa_ge_85=(ce["tasa"] or 0) >= 0.85, choques_0=ce["choques"] == 0,
                              wilson_inf_ge_75=ce["wilson"][0] >= 0.75, holgura_baja_le_2=ce["holgura_baja"] <= 2)
    # piloto
    res["piloto"] = bloque(Pv); res["piloto_por_maquina"] = {m: bloque([r for r in Pv if maq(r) == m]) for m in ("gpuedge", "a6000")}
    fs = sum(1 for r in Pv if not r["success_label"] and r["failure_category"] in SEGUROS)
    res["piloto"]["fallos_seguros"] = fs
    por = defaultdict(lambda: [0, 0])
    for r in Pv:
        cp = r["commanded_position_values"]; por[("l", cp["l"])][0] += r["success_label"]; por[("l", cp["l"])][1] += 1
        por[("d", cp["d"])][0] += r["success_label"]; por[("d", cp["d"])][1] += 1
        por[("th", cp["th"])][0] += r["success_label"]; por[("th", cp["th"])][1] += 1
    res["niveles"] = {"%s=%+.2f" % k: v for k, v in sorted(por.items())}
    rej = defaultdict(lambda: [0, 0, 0])
    for r in Pv:
        cp = r["commanded_position_values"]; c = rej[(cp["d"], cp["l"], cp["th"])]
        c[0] += r["success_label"]; c[1] += 1; c[2] += bool(r.get("choque"))
    res["rejilla"] = {"%.2f,%+.2f,%+.0f" % k: v for k, v in sorted(rej.items())}
    l0 = por[("l", 0.0)]; tr = {}
    for lv in (-0.09, -0.18):
        q = por[("l", lv)]
        tr["piloto l0 vs l%+.2f" % lv] = dict(l0=l0, otro=q, p=fisher(l0[0], l0[1] - l0[0], q[0], q[1] - q[0]))
        tr["centro60 vs piloto l%+.2f (secundaria)" % lv] = dict(centro=[ce["exitos"], ce["n"]], otro=q,
                                                               p=fisher(ce["exitos"], ce["n"] - ce["exitos"], q[0], q[1] - q[0]))
    res["transicion"] = tr
    pmin = min(tr["piloto l0 vs l-0.09"]["p"], tr["piloto l0 vs l-0.18"]["p"])
    res["crit_piloto"] = dict(exitos_ge_10=res["piloto"]["exitos"] >= 10, fallos_seguros_ge_10=fs >= 10, transicion_p_lt_001=pmin < 0.01,
                              fisher_p_primaria=pmin)
    res["cumple_todo"] = all(res["crit_centro"].values()) and res["crit_piloto"]["exitos_ge_10"] and \
        res["crit_piloto"]["fallos_seguros_ge_10"] and res["crit_piloto"]["transicion_p_lt_001"]
    json.dump(res, open(out, "w"), ensure_ascii=False, indent=1)
    print(json.dumps({k: res[k] for k in ("n_registros", "n_centro", "n_piloto", "centro", "crit_centro", "crit_piloto", "transicion", "cumple_todo")},
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
