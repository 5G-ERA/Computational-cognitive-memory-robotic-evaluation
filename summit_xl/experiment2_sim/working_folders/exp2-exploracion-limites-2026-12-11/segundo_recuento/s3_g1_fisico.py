"""Section 3 · physical G1 · second count. Cells, labels and attribution as in e3_por_luz.py (re-implemented without numpy;
numpy's default quantile is the linear one, rebuilt here). Counts only."""
import collections, hashlib, json, math, sys
from decimal import Decimal, ROUND_FLOOR
sys.path.insert(0, "/Users/adrianlendinezibanez/Documents/_agentes/exp2-exploracion-limites-2026-12-11/segundo_recuento")
import cotas

G = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-fisico-A3-A5-2026-12-06/eventos_G1_fisico.jsonl"
assert hashlib.sha256(open(G, "rb").read()).hexdigest().startswith("dbc42684")
ev = [json.loads(l) for l in open(G, encoding="utf-8") if l.strip()]
NA = "na"


def cuantil_lineal(xs, q):
    xs = sorted(xs)
    h = (len(xs) - 1) * q
    lo = math.floor(h)
    hi = min(lo + 1, len(xs) - 1)
    return xs[lo] + (h - lo) * (xs[hi] - xs[lo])


vs = [e["lecturas"].get("v_lineal") for e in ev if e["lecturas"].get("v_lineal") is not None]
cortes = (cuantil_lineal(vs, 1 / 3), cuantil_lineal(vs, 2 / 3))
try:
    import numpy as np
    numpy_igual = tuple(np.quantile(np.array(vs, float), [1 / 3, 2 / 3])) == cortes
except ImportError:
    numpy_igual = "numpy no disponible"


def tramo(x, paso):
    return int((Decimal(repr(float(x))) / Decimal(paso)).to_integral_value(rounding=ROUND_FLOOR))


def holgura(e):
    L = e["lecturas"]
    h = L.get("holgura_min_m")
    if h is None and L.get("holgura_izq_m") is not None and L.get("holgura_der_m") is not None:
        h = min(L["holgura_izq_m"], L["holgura_der_m"])
    return h


def tercil(e):
    v = e["lecturas"].get("v_lineal")
    return NA if v is None else (0 if v <= cortes[0] else (1 if v <= cortes[1] else 2))


def celda(e):
    h = holgura(e)
    return (tercil(e), NA if h is None else tramo(h, "0.10"))


out = {"eventos": len(ev), "cortes_terciles_iguales_a_numpy": numpy_igual}
for nombre, campo in (("operador", "y_primaria"), ("detector", "y_sensibilidad")):
    evs = [e for e in ev if e.get(campo) is not None and not (e.get(campo) == 0 and e.get("atribuible") == 1)]
    r = {"eventos_usados": len(evs)}
    # E3 cross-check: conflicting pairs without / with lighting
    tab = collections.defaultdict(collections.Counter)
    for e in evs:
        y, a = int(e[campo]), int(e.get("atribuible") or 0)
        if y == 1:
            tab[celda(e)][("+", e.get("luz") or NA)] += 1
        elif a == 0:
            tab[celda(e)][("-", e.get("luz") or NA)] += 1
    sin = sum(sum(t[("+", l1)] for l1 in {l for _, l in t}) * sum(t[("-", l2)] for l2 in {l for _, l in t}) for t in tab.values())
    con = sum(t[("+", l)] * t[("-", l)] for t in tab.values() for l in {l for _, l in t})
    r["pares_conflicto_sin_luz"] = sin
    r["pares_conflicto_con_luz"] = con

    def fila(sel):
        g = [e for e in evs if sel(e)]
        s = sum(int(e[campo]) for e in g)
        return {"n": len(g), "seguros": s, "cota": cotas.texto(s, len(g))}

    def seguro(e):
        return int(e[campo]) == 1

    def fallo_no_atr(e):
        return int(e[campo]) == 0 and int(e.get("atribuible") or 0) == 0

    r["por_luz"] = {l: fila(lambda e, l=l: e.get("luz") == l) for l in ("adequate", "inadequate")}
    r["por_luz"]["todas"] = fila(lambda e: True)
    ad = [e for e in evs if e.get("luz") == "adequate"]
    r["adecuada_sin_holgura"] = sum(holgura(e) is None for e in ad)
    r["adecuada_sin_velocidad"] = sum(tercil(e) == NA for e in ad)
    bandas = sorted({tramo(holgura(e), "0.10") for e in ad if holgura(e) is not None})
    r["holgura_al_menos"] = {}
    for b in bandas:
        c = Decimal(b) * Decimal("0.10")
        r["holgura_al_menos"][str(c)] = fila(lambda e, b=b: e.get("luz") == "adequate" and holgura(e) is not None and tramo(holgura(e), "0.10") >= b)
    r["velocidad"] = {
        "tercil_1": fila(lambda e: e.get("luz") == "adequate" and tercil(e) in (0,)),
        "terciles_1_2": fila(lambda e: e.get("luz") == "adequate" and tercil(e) in (0, 1)),
        "terciles_1_2_3": fila(lambda e: e.get("luz") == "adequate" and tercil(e) in (0, 1, 2)),
        "toda_la_luz_adecuada_incl_sin_velocidad": fila(lambda e: e.get("luz") == "adequate"),
    }
    celdas = collections.defaultdict(list)
    for e in ad:
        celdas[celda(e)].append(e)
    sin_fallo = {c: v for c, v in celdas.items() if not any(fallo_no_atr(e) for e in v)}
    sin_fallo_def = {c: v for c, v in sin_fallo.items() if NA not in c}
    n1 = sum(len(v) for v in sin_fallo.values())
    s1 = sum(sum(seguro(e) for e in v) for v in sin_fallo.values())
    n2 = sum(len(v) for v in sin_fallo_def.values())
    s2 = sum(sum(seguro(e) for e in v) for v in sin_fallo_def.values())
    r["celdas_adecuada"] = {"celdas_ocupadas": len(celdas), "celdas_ocupadas_definidas": sum(NA not in c for c in celdas),
                            "celdas_sin_fallo_incl_na": len(sin_fallo), "eventos_en_ellas_incl_na": n1, "seguros_incl_na": s1,
                            "cota_incl_na": cotas.texto(s1, n1),
                            "celdas_sin_fallo_definidas": len(sin_fallo_def), "eventos_en_ellas_definidas": n2,
                            "seguros_definidas": s2, "cota_definidas": cotas.texto(s2, n2),
                            "tamanos_celdas_sin_fallo_definidas": sorted(len(v) for v in sin_fallo_def.values())}
    out[nombre] = r

out["check_20_de_89"] = (out["operador"]["por_luz"]["adequate"]["seguros"], out["operador"]["por_luz"]["adequate"]["n"]) == (20, 89)
out["check_74_de_89"] = (out["detector"]["por_luz"]["adequate"]["seguros"], out["detector"]["por_luz"]["adequate"]["n"]) == (74, 89)
out["check_E3_pares_420_211_161_86"] = (out["operador"]["pares_conflicto_sin_luz"], out["operador"]["pares_conflicto_con_luz"],
                                        out["detector"]["pares_conflicto_sin_luz"], out["detector"]["pares_conflicto_con_luz"]) == (420, 211, 161, 86)
json.dump(out, open("/Users/adrianlendinezibanez/Documents/_agentes/exp2-exploracion-limites-2026-12-11/segundo_recuento/s3_g1_fisico.json", "w"), indent=1)
print(json.dumps(out, indent=1))
