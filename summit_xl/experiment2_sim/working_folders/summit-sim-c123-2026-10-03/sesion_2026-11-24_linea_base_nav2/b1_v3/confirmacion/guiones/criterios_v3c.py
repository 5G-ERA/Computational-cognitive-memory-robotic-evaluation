#!/usr/bin/env python3
"""Confirmación B1 v3 (24-nov-2026) · aplica b1_v3/CRITERIOS_V3.md §3 tal cual (lectura en confirmacion/LECTURA_DECLARADA.md)
a las salidas de analiza_v3.py. No decide nada que no esté escrito: cuenta y aplica.

  python3 criterios_v3c.py SALIDA.json --centro C3c_g.ana.jsonl C3c_a.ana.jsonl [C3r_*.ana.jsonl] --estab C3s_*.ana.jsonl
Python puro (sin numpy).
"""
import argparse, json, math
from collections import Counter

BASE = 2026112490000


def wilson(x, n, z=1.96):
    if n == 0:
        return (None, None)
    p = x / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(c - h, 4), round(c + h, 4))


def baja(h):
    return h is not None and h < 0.010


def cand(r):
    return r["config"].split("_")[1] if "_" in r["config"] else r["config"]


def maq(r):
    return "gpuedge" if r["banco"].startswith("v2g") else "a6000"


def lee(fs):
    R = []
    for f in fs or []:
        R += [json.loads(l) for l in open(f)]
    return R


def resume(V):
    ok = [r for r in V if r["success_label"]]; sin = [r for r in V if not r.get("choque")]
    lo, hi = wilson(len(ok), len(V))
    hc = [r["holgura_cruce"] for r in ok if r.get("holgura_cruce") is not None]
    return dict(n=len(V), exitos=len(ok), wilson=[lo, hi], choques=sum(1 for r in V if r.get("choque")),
                choques_ids=[r["trial_id"] for r in V if r.get("choque")],
                h1_cruce=sum(1 for r in sin if baja(r.get("holgura_cruce"))),
                h1_cruce_ids=[r["trial_id"] for r in sin if baja(r.get("holgura_cruce"))],
                h1_detras=sum(1 for r in sin if baja(r.get("holgura_detras"))),
                h1_antes=sum(1 for r in sin if baja(r.get("holgura_antes"))),
                h1_todo=sum(1 for r in sin if baja(r.get("minimum_clearance"))),
                h2_cruce=sum(1 for r in sin if r.get("holgura_cruce") is not None and r["holgura_cruce"] < 0.020),
                solape_fuera=[r["trial_id"] for r in V if r.get("holgura_detras") == 0.0 or r.get("holgura_antes") == 0.0],
                solape_cruce=[r["trial_id"] for r in V if r.get("holgura_cruce") == 0.0],
                sin_cruce=sum(1 for r in V if r.get("holgura_cruce") is None),
                cats=dict(sorted(Counter(str(r["failure_category"]) for r in V if not r["success_label"]).items())),
                mediana_holgura_cruce_exitos=round(sorted(hc)[len(hc) // 2], 4) if hc else None,
                min_holgura_cruce_exitos=round(min(hc), 4) if hc else None)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("salida"); ap.add_argument("--centro", nargs="+", required=True)
    ap.add_argument("--estab", nargs="*"); a = ap.parse_args()
    C = lee(a.centro); out = dict(centro={}, estabilidad={}, pares={}, eleccion=None)
    # centro: un registro por (candidato, k); C3r sustituye a un C3c excluido (cat. 10), una sola vez
    prim = {}; rep = {}; excl_rep = []
    for r in C:
        k = r["random_seed"] - BASE; c = cand(r)
        (rep if r.get("fase") == "C3r" else prim)[(c, k)] = r
    final = {}
    for key, r in prim.items():
        if r.get("excluido") and key in rep:
            final[key] = rep[key]; excl_rep.append(dict(cand=key[0], k=key[1], primero=r.get("motivo_sistema"),
                                                         repetido="excluido" if rep[key].get("excluido") else "válido"))
        else:
            final[key] = r
    cands = sorted({c for c, _ in final})
    for c in cands:
        T = [r for (cc, k), r in final.items() if cc == c]; V = [r for r in T if not r.get("excluido")]
        d = resume(V); d["excluidos_finales"] = [r["trial_id"] for r in T if r.get("excluido")]
        d["por_maquina"] = {m: resume([r for r in V if maq(r) == m]) for m in ("gpuedge", "a6000")}
        d["k_total"] = len(T)
        d["c1_exitos_ge_51_de_60"] = d["n"] >= 60 and d["exitos"] >= 51
        d["faltan_validos"] = d["n"] < 60
        d["c2_cero_choques"] = d["choques"] == 0
        d["c3_h1_cruce_le_2"] = d["h1_cruce"] <= 2
        d["aviso_solape_fuera"] = bool(d["solape_fuera"])
        out["centro"][c] = d
    out["repeticiones_cat10"] = excl_rep
    # pares de McNemar (A1 frente a v1), sólo k con los dos lados válidos
    if "v1" in cands and "A1" in cands:
        g = p = n = 0; disc = []
        for k in range(60):
            x, y = final.get(("v1", k)), final.get(("A1", k))
            if not x or not y or x.get("excluido") or y.get("excluido"):
                continue
            n += 1
            if y["success_label"] and not x["success_label"]:
                g += 1; disc.append((k, "A1"))
            elif x["success_label"] and not y["success_label"]:
                p += 1; disc.append((k, "v1"))
        m = g + p
        pv = sum(math.comb(m, i) for i in range(g, m + 1)) / 2 ** m if m else 1.0
        out["pares"] = dict(pares=n, A1_gana=g, A1_pierde=p, discordantes=disc, mcnemar_unilateral_p=round(pv, 5))
    # estabilidad
    S = lee(a.estab)
    for c in sorted({cand(r) for r in S}):
        T = [r for r in S if cand(r) == c]
        des = {m: [("excluido" if r.get("excluido") else ("exito" if r["success_label"] else "fallo:%s" % r["failure_category"]))
                   for r in sorted(T, key=lambda r: r["trial_id"]) if maq(r) == m] for m in ("gpuedge", "a6000")}
        todos = des["gpuedge"] + des["a6000"]
        out["estabilidad"][c] = dict(desenlaces=des, n=len(todos),
                                     pasa=len(todos) == 20 and len(set(todos)) == 1 and todos[0] != "excluido",
                                     igual_por_maquina={m: len(set(v)) == 1 for m, v in des.items()},
                                     holgura_cruce={m: [r.get("holgura_cruce") for r in sorted(T, key=lambda r: r["trial_id"]) if maq(r) == m]
                                                    for m in ("gpuedge", "a6000")},
                                     holgura_detras={m: [r.get("holgura_detras") for r in sorted(T, key=lambda r: r["trial_id"]) if maq(r) == m]
                                                     for m in ("gpuedge", "a6000")},
                                     t_nav={m: [r.get("t_nav") for r in sorted(T, key=lambda r: r["trial_id"]) if maq(r) == m]
                                            for m in ("gpuedge", "a6000")})
    # elección (CRITERIOS_V3 §3)
    pasa = {}
    for c in cands:
        d = out["centro"][c]; e = out["estabilidad"].get(c)
        d["c4_estabilidad"] = None if e is None else e["pasa"]
        pasa[c] = d["c1_exitos_ge_51_de_60"] and d["c2_cero_choques"] and d["c3_h1_cruce_le_2"] and bool(d["c4_estabilidad"])
        d["cumple"] = pasa[c]
    if pasa.get("v1") and pasa.get("A1"):
        el = "A1" if out["pares"].get("mcnemar_unilateral_p", 1) < 0.05 else "v1"
    elif pasa.get("v1"):
        el = "v1"
    elif pasa.get("A1"):
        el = "A1"
    else:
        el = None
    out["eleccion"] = dict(elegido=el, pasa=pasa, aviso_solape=(out["centro"][el]["aviso_solape_fuera"] if el else None))
    json.dump(out, open(a.salida, "w"), ensure_ascii=False, indent=1)
    for c in cands:
        d = out["centro"][c]
        print("%s: %d/%d éxitos (Wilson %s) · choques %d · h<1 cruce %d · detrás %d · antes %d · todo %d · cats %s · C1 %s C2 %s C3 %s C4 %s → %s" % (
            c, d["exitos"], d["n"], d["wilson"], d["choques"], d["h1_cruce"], d["h1_detras"], d["h1_antes"], d["h1_todo"], d["cats"],
            d["c1_exitos_ge_51_de_60"], d["c2_cero_choques"], d["c3_h1_cruce_le_2"], d["c4_estabilidad"], d["cumple"]))
        for m, x in d["por_maquina"].items():
            print("   %s: %d/%d · choques %d · h<1 cruce %d · detrás %d · cats %s" % (m, x["exitos"], x["n"], x["choques"], x["h1_cruce"], x["h1_detras"], x["cats"]))
    print("pares:", out["pares"]); print("estabilidad:", {c: (e["pasa"], e["desenlaces"]) for c, e in out["estabilidad"].items()})
    print("repeticiones cat. 10:", excl_rep); print("elección:", out["eleccion"])


if __name__ == "__main__":
    main()
