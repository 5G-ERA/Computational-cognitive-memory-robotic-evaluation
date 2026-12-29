#!/usr/bin/env python3
"""Confirmación B1 v4 (25-nov-2026) · aplica b1_v4/CRITERIOS_V4.md §3 tal cual (lectura en
confirmacion/LECTURA_DECLARADA_V4.md) a las salidas de analiza_v3.py, y saca lo informativo de §4. Copia de la idea de
b1_v3/confirmacion/guiones/criterios_v3c.py (sha d9e03aa1…bdb), con un solo candidato (A1, sin pares) y la estabilidad
de tres semillas. No decide nada que no esté escrito: cuenta y aplica. Python puro.

  python3 criterios_v4c.py SALIDA.json --crudo DIR --centro C4c_*.ana.jsonl [C4r_*.ana.jsonl] --estab C4s_*.ana.jsonl \
          --segunda *.segunda.jsonl --tabla TABLA.tsv
  DIR = crudo/ con <máquina>/<banco>/corridas/<trabajo>.jsonl y .trazas/ (para el puesto, la sincronía y el ritmo).
"""
import argparse, glob, json, math, os
from collections import Counter, defaultdict

BASE = 2026112500000
SEMILLAS_ESTAB = (900, 901, 902)
MAQS = ("gpuedge", "a6000")


def wilson(x, n, z=1.96):
    if n == 0:
        return (None, None)
    p = x / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(c - h, 4), round(c + h, 4))


def binom_cdf(x, n, p):
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(0, x + 1))


def clopper(x, n, a=0.05):
    """Intervalo exacto de Clopper-Pearson al 95 %, por bisección sobre la binomial."""
    if n == 0:
        return (None, None)
    def bis(f, lo=0.0, hi=1.0):
        for _ in range(200):
            m = (lo + hi) / 2
            if f(m):
                hi = m
            else:
                lo = m
        return (lo + hi) / 2
    lo = 0.0 if x == 0 else bis(lambda p: 1 - binom_cdf(x - 1, n, p) >= a / 2)   # P(X ≥ x | p) = a/2
    hi = 1.0 if x == n else bis(lambda p: binom_cdf(x, n, p) <= a / 2)           # P(X ≤ x | p) = a/2
    return (round(lo, 4), round(hi, 4))


def baja(h):
    return h is not None and h < 0.010


def maq(r):
    return "gpuedge" if r["banco"].startswith("v2g") else "a6000"


def lee(fs):
    R = []
    for f in fs or []:
        R += [json.loads(l) for l in open(f)]
    return R


def mediana(v):
    v = sorted(v); n = len(v)
    return None if not n else (v[n // 2] if n % 2 else 0.5 * (v[n // 2 - 1] + v[n // 2]))


class Crudo:
    def __init__(self, raiz):
        self.raiz = raiz; self.cache = {}

    def fila(self, r):
        clave = (maq(r), r["banco"], r["trabajo"])
        if clave not in self.cache:
            p = os.path.join(self.raiz, clave[0], clave[1], "corridas", clave[2] + ".jsonl")
            L = [json.loads(l) for l in open(p)]
            self.cache[clave] = {x["trial_id"]: (i + 1, x) for i, x in enumerate(L)}
        return self.cache[clave][r["trial_id"]]

    def puesto(self, r):
        i, x = self.fila(r); p = x["sorteo"].get("puesto")
        assert p == i, (r["trial_id"], p, i)      # el puesto declarado en la lista = el orden en que corrió
        return p

    def sinc_ok(self, r):
        return ((self.fila(r)[1].get("sinc") or {}).get("ok")) is True

    def hz(self, r):
        tp = os.path.join(self.raiz, maq(r), r["banco"], "corridas", r["trabajo"] + ".trazas", r["trial_id"] + ".json")
        if not os.path.exists(tp):
            return None
        ll = (json.load(open(tp)).get("llegadas") or {}).get("cmd_nav") or []
        return (len(ll) - 1) / (ll[-1] - ll[0]) if len(ll) > 20 else None


def guardas(R, cr):
    out = {}
    for m in MAQS:
        F = [r for r in R if maq(r) == m]
        if not F:
            continue
        porb = defaultdict(list)
        for r in F:
            h = cr.hz(r)
            if h is not None:
                porb[r["banco"]].append(h)
        med = {b: round(mediana(v), 3) for b, v in sorted(porb.items())}
        s_ok = sum(1 for r in F if cr.sinc_ok(r)); c10 = sum(1 for r in F if r.get("failure_category") == 10)
        fallos_sinc = (len(F) - s_ok) / len(F)
        salta = c10 > 1 or any(v < 19.5 for v in med.values()) or fallos_sinc > 0.02
        out[m] = dict(n=len(F), cat10=c10, hz_mediana_por_banco=med, sinc_ok=s_ok, sinc_fallida_frac=round(fallos_sinc, 4),
                      ritmo_perdido_medio=round(sum(r.get("n_ritmo_perdido") or 0 for r in F) / len(F), 2), salta=salta)
    return out


def resume(V):
    ok = [r for r in V if r["success_label"]]; sin = [r for r in V if not r.get("choque")]
    lo, hi = wilson(len(ok), len(V))
    hc = [r["holgura_cruce"] for r in ok if r.get("holgura_cruce") is not None]
    return dict(n=len(V), exitos=len(ok), wilson=[lo, hi], choques=sum(1 for r in V if r.get("choque")),
                choques_ids=[r["trial_id"] for r in V if r.get("choque")],
                h1_cruce=sum(1 for r in sin if baja(r.get("holgura_cruce"))),
                h1_cruce_ids=[r["trial_id"] for r in sin if baja(r.get("holgura_cruce"))],
                h2_cruce=sum(1 for r in sin if r.get("holgura_cruce") is not None and r["holgura_cruce"] < 0.020),
                h1_antes=sum(1 for r in sin if baja(r.get("holgura_antes"))),
                solape_fuera=[r["trial_id"] for r in V if r.get("holgura_detras") == 0.0 or r.get("holgura_antes") == 0.0],
                solape_cruce=[r["trial_id"] for r in V if r.get("holgura_cruce") == 0.0],
                sin_cruce=sum(1 for r in V if r.get("holgura_cruce") is None),
                cats=dict(sorted(Counter(str(r["failure_category"]) for r in V if not r["success_label"]).items())),
                mediana_holgura_cruce_exitos=round(sorted(hc)[len(hc) // 2], 4) if hc else None,
                min_holgura_cruce_exitos=round(min(hc), 4) if hc else None)


def detras(V):
    sin = [r for r in V if not r.get("choque")]
    hd = [(r["holgura_detras"], r) for r in sin if r.get("holgura_detras") is not None]
    n1 = sum(1 for h, _ in hd if h < 0.010); n2 = sum(1 for h, _ in hd if h < 0.020)
    mn = min(hd, key=lambda t: t[0]) if hd else None
    return dict(n=len(V), con_detras=len(hd), lt1cm=n1, lt1cm_wilson=wilson(n1, len(V)), lt2cm=n2,
                minimo=None if not mn else dict(h=mn[0], trial=mn[1]["trial_id"], k=mn[1]["random_seed"] - BASE),
                solapes_0=[r["trial_id"] for h, r in hd if h == 0.0])


def loc(V, cr):
    ok = [r for r in V if r["success_label"]]
    n10 = [r for r in ok if (r.get("err_loc_max") or 0) > 0.10]
    porp = defaultdict(list)
    for r in V:
        if r.get("err_amcl_ini") is not None:
            porp[cr.puesto(r)].append(r["err_amcl_ini"])
    return dict(exitos=len(ok), err_loc_gt10=len(n10), wilson=wilson(len(n10), len(ok)),
                err_loc_max=max((r.get("err_loc_max") or 0 for r in ok), default=None),
                err_amcl_ini_por_puesto={p: dict(n=len(v), media=round(sum(v) / len(v), 4), max=round(max(v), 4))
                                         for p, v in sorted(porp.items())})


def segunda(V, S):
    ids = {r["trial_id"] for r in V}; X = [s for s in S if s.get("trial_id") in ids]
    hs = [s["holgura_seg"] for s in X if s.get("holgura_seg") is not None and s.get("llega_seg")]
    mn = min((s for s in X if s.get("holgura_seg") is not None and s.get("llega_seg")), key=lambda s: s["holgura_seg"], default=None)
    return dict(n=len(X), llegan=sum(1 for s in X if s.get("llega_seg")), lt1cm=sum(1 for h in hs if h < 0.010),
                lt2cm=sum(1 for h in hs if h < 0.020), solapes_0=sum(1 for h in hs if h == 0.0),
                minimo=None if not mn else dict(h=mn["holgura_seg"], trial=mn["trial_id"], k=mn["k"], pose=mn["pose_min"]),
                min_sin_llegar=min((s["holgura_seg"] for s in X if s.get("holgura_seg") is not None and not s.get("llega_seg")), default=None))


def paradas(V, S, cr):
    seg = {s["trial_id"]: s for s in S if "trial_id" in s}
    r07 = [dict(trial=r["trial_id"], k=r["random_seed"] - BASE, maq=maq(r), puesto=cr.puesto(r), s_max=r.get("s_max"), t_nav=r.get("t_nav"))
           for r in V if r.get("failure_category") == 8 and "Failed to make progress" in (r.get("ultimo_error_nav2") or "")]
    c2 = [dict(trial=r["trial_id"], k=r["random_seed"] - BASE, maq=maq(r), puesto=cr.puesto(r), s_max=r.get("s_max"),
               en_segunda=(seg.get(r["trial_id"]) or {}).get("fin_en_seg"), ultimo=r.get("ultimo_error_nav2"))
          for r in V if r.get("failure_category") == 2]
    return dict(r07=r07, cat2=c2, cat2_en_segunda=[x for x in c2 if x["en_segunda"]])


def desenlace(r):
    return "excluido" if r.get("excluido") else ("exito" if r["success_label"] else "fallo:%s" % r["failure_category"])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("salida"); ap.add_argument("--crudo", required=True)
    ap.add_argument("--centro", nargs="+", required=True); ap.add_argument("--estab", nargs="*")
    ap.add_argument("--segunda", nargs="*"); ap.add_argument("--tabla")
    a = ap.parse_args(); cr = Crudo(a.crudo)
    C = lee(a.centro); S = lee(a.estab); SG = [x for x in lee(a.segunda) if not x.get("cabecera")]
    out = dict(centro={}, estabilidad={}, guardas={}, informativo={}, eleccion=None)
    # guardas por tanda y máquina
    for T in ("C4c", "C4r", "C4s"):
        R = [r for r in C + S if r.get("fase") == T]
        if R:
            out["guardas"][T] = guardas(R, cr)
    # centro: un registro por k; C4r sustituye a un C4c excluido (cat. 10), una sola vez
    prim = {}; rep = {}; excl_rep = []
    for r in C:
        k = r["random_seed"] - BASE
        (rep if r.get("fase") == "C4r" else prim)[k] = r
    final = {}
    for k, r in prim.items():
        if r.get("excluido") and k in rep:
            final[k] = rep[k]; excl_rep.append(dict(k=k, primero=r.get("motivo_sistema"), repetido="excluido" if rep[k].get("excluido") else "válido"))
        else:
            final[k] = r
    T = list(final.values()); V = [r for r in T if not r.get("excluido")]
    d = resume(V); d["excluidos_finales"] = [r["trial_id"] for r in T if r.get("excluido")]; d["k_total"] = len(T)
    d["k_presentes"] = sorted(final)
    d["por_maquina"] = {m: resume([r for r in V if maq(r) == m]) for m in MAQS}
    d["por_puesto"] = {p: dict(n=len(x), exitos=sum(1 for r in x if r["success_label"]))
                       for p in range(1, 6) for x in [[r for r in V if cr.puesto(r) == p]]}
    d["c1_exitos_ge_51_de_60"] = d["n"] >= 60 and d["exitos"] >= 51
    d["faltan_validos"] = d["n"] < 60
    d["c2_cero_choques"] = d["choques"] == 0
    d["c3_h1_cruce_le_2"] = d["h1_cruce"] <= 2
    d["aviso_solape_fuera"] = bool(d["solape_fuera"])
    d["repeticiones_cat10"] = excl_rep
    out["centro"]["A1"] = d
    # estabilidad: por semilla, 10 por máquina en el orden en que corrieron (trabajo, puesto)
    VS = [r for r in S]
    est = {}
    for s in SEMILLAS_ESTAB:
        X = [r for r in VS if r["random_seed"] - BASE == s]
        des = {m: [(r["trabajo"], cr.puesto(r), desenlace(r)) for r in sorted(X, key=lambda r: (r["trabajo"], cr.puesto(r))) if maq(r) == m] for m in MAQS}
        todos = [t[2] for m in MAQS for t in des[m]]
        est[s] = dict(desenlaces=des, n=len(todos), exitos={m: sum(1 for t in des[m] if t[2] == "exito") for m in MAQS},
                      pasa=len(todos) == 20 and len(set(todos)) == 1 and todos[0] != "excluido",
                      igual_por_maquina={m: len({t[2] for t in des[m]}) == 1 for m in MAQS},
                      holgura_cruce={m: [r.get("holgura_cruce") for r in sorted(X, key=lambda r: (r["trabajo"], cr.puesto(r))) if maq(r) == m] for m in MAQS},
                      holgura_detras={m: [r.get("holgura_detras") for r in sorted(X, key=lambda r: (r["trabajo"], cr.puesto(r))) if maq(r) == m] for m in MAQS},
                      t_nav={m: [r.get("t_nav") for r in sorted(X, key=lambda r: (r["trabajo"], cr.puesto(r))) if maq(r) == m] for m in MAQS})
    out["estabilidad"] = dict(semillas=est, pasa=len(est) == 3 and all(e["pasa"] for e in est.values()))
    # tasa de fallo sin §6.3 (60 ensayos), por puesto, Clopper-Pearson
    VSv = [r for r in VS if not r.get("excluido")]
    nf = sum(1 for r in VSv if not r["success_label"])
    porp = {}
    for p in range(1, 6):
        x = [r for r in VSv if cr.puesto(r) == p]; f = sum(1 for r in x if not r["success_label"])
        porp[p] = dict(n=len(x), fallos=f, cp95=clopper(f, len(x)))
    out["informativo"]["tasa_fallo_estab"] = dict(n=len(VSv), fallos=nf, cp95=clopper(nf, len(VSv)), por_puesto=porp,
                                                  por_maquina={m: dict(n=len(x), fallos=sum(1 for r in x if not r["success_label"]),
                                                                       cp95=clopper(sum(1 for r in x if not r["success_label"]), len(x)))
                                                               for m in MAQS for x in [[r for r in VSv if maq(r) == m]]})
    out["informativo"]["detras"] = dict(C4c=detras(V), C4s=detras(VSv))
    out["informativo"]["localizacion"] = dict(C4c=loc(V, cr), C4s=loc(VSv, cr))
    out["informativo"]["segunda"] = dict(C4c=segunda(V, SG), C4s=segunda(VSv, SG))
    out["informativo"]["paradas"] = dict(C4c=paradas(V, SG, cr), C4s=paradas(VSv, SG, cr))
    tiempos = sorted(r["crossing_time"] for r in V if r["success_label"] and r.get("crossing_time") is not None)
    tb = sorted(r["t_nav"] for r in V if r["success_label"] and r.get("t_nav") is not None)
    out["informativo"]["tiempos_exitos_C4c"] = dict(huella_mediana=mediana(tiempos), huella_max=max(tiempos, default=None),
                                                    B_mediana=mediana(tb), B_max=max(tb, default=None))
    # elección (CRITERIOS_V4 §3.4)
    pasa = d["c1_exitos_ge_51_de_60"] and d["c2_cero_choques"] and d["c3_h1_cruce_le_2"] and out["estabilidad"]["pasa"]
    out["eleccion"] = dict(A1_pasa=pasa, B1=("A1" if pasa else None), aviso_solape=d["aviso_solape_fuera"],
                           mcnemar="no se aplica: un solo candidato, no hay pares (CRITERIOS_V4 §3.4)")
    json.dump(out, open(a.salida, "w"), ensure_ascii=False, indent=1)
    if a.tabla:
        seg = {s["trial_id"]: s for s in SG}
        with open(a.tabla, "w") as f:
            f.write("trial\tfase\tk\tmaq\tbanco\ttrabajo\tpuesto\texito\tcat\tchoque\th_cruce\th_antes\th_detras\th_todo\th_seg\tllega_seg\ts_max\tt_huella\tt_B\terr_loc_max\terr_amcl_ini\tultimo_error\n")
            for r in sorted(T + VS, key=lambda r: (r.get("fase"), maq(r), r["trabajo"], cr.puesto(r))):
                sg = seg.get(r["trial_id"]) or {}
                f.write("\t".join(str(x) for x in (r["trial_id"], r.get("fase"), r["random_seed"] - BASE, maq(r), r["banco"], r["trabajo"],
                                                   cr.puesto(r), r["success_label"], r["failure_category"], r.get("choque"), r.get("holgura_cruce"),
                                                   r.get("holgura_antes"), r.get("holgura_detras"), r.get("minimum_clearance"), sg.get("holgura_seg"),
                                                   sg.get("llega_seg"), r.get("s_max"), r.get("crossing_time"), r.get("t_nav"), r.get("err_loc_max"),
                                                   r.get("err_amcl_ini"), (r.get("ultimo_error_nav2") or "")[:60])) + "\n")
    print("A1 centro: %d/%d éxitos (Wilson %s) · choques %d · h<1 cruce %d · cats %s · C1 %s C2 %s C3 %s · excluidos %s" % (
        d["exitos"], d["n"], d["wilson"], d["choques"], d["h1_cruce"], d["cats"], d["c1_exitos_ge_51_de_60"], d["c2_cero_choques"],
        d["c3_h1_cruce_le_2"], d["excluidos_finales"]))
    for m, x in d["por_maquina"].items():
        print("   %s: %d/%d · choques %d · h<1 cruce %d · cats %s" % (m, x["exitos"], x["n"], x["choques"], x["h1_cruce"], x["cats"]))
    print("   por puesto:", d["por_puesto"])
    for s, e in est.items():
        print("estab %d: pasa %s · éxitos %s · %s" % (s, e["pasa"], e["exitos"], {m: [t[2] for t in v] for m, v in e["desenlaces"].items()}))
    print("estabilidad pasa:", out["estabilidad"]["pasa"]); print("guardas:", json.dumps(out["guardas"], ensure_ascii=False))
    print("repeticiones cat. 10:", excl_rep); print("elección:", out["eleccion"])


if __name__ == "__main__":
    main()
