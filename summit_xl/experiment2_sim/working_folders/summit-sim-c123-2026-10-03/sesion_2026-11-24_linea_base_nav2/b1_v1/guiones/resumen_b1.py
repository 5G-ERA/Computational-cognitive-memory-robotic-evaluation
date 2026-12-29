#!/usr/bin/env python3
"""Tablas del encargo «b1v1» a partir de los registros de analiza_b1.py, con las reglas de CRITERIOS.md (§7 y §8).

  python3 resumen_b1.py d0 D0.jsonl            tabla por ajuste y retenidos
  python3 resumen_b1.py d1 D0.jsonl D1.jsonl   piloto por candidato y las cinco condiciones
"""
import json, math, sys
from collections import Counter, defaultdict
import numpy as np


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n; den = 1 + z * z / n; c = (p + z * z / (2 * n)) / den; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, c - h), min(1.0, c + h))


def fisher(a, b, c, d):
    """Prueba exacta de Fisher bilateral para [[a, b], [c, d]]."""
    from math import comb
    n1, n2, k = a + b, c + d, a + c; n = n1 + n2
    def pr(x):
        return comb(n1, x) * comb(n2, k - x) / comb(n, k)
    p0 = pr(a); lo, hi = max(0, k - n2), min(k, n1)
    return min(1.0, sum(pr(x) for x in range(lo, hi + 1) if pr(x) <= p0 * (1 + 1e-9)))


def lee(r):
    return [json.loads(l) for l in open(r)]


def med(v):
    v = [x for x in v if x is not None]
    return float(np.median(v)) if v else float("nan")


def fila_cfg(R):
    val = [r for r in R if not r.get("excluido")]; ex = [r for r in R if r.get("excluido")]
    k = sum(r["success_label"] for r in val); n = len(val); lo, hi = wilson(k, n)
    exi = [r for r in val if r["success_label"]]
    cats = Counter(str(r["failure_category"]) for r in val if not r["success_label"])
    return dict(n=n, excl=len(ex), exito=k, ic=(lo, hi), choques=sum(1 for r in val if r.get("choque")),
                holg_lt1=sum(1 for r in val if (r.get("minimum_clearance") if r.get("minimum_clearance") is not None else 9) < 0.010),
                holg_min=min([r["minimum_clearance"] for r in val if r.get("minimum_clearance") is not None], default=float("nan")),
                holg_med_exi=med([r["minimum_clearance"] for r in exi]), exi_lt2=sum(1 for r in exi if r["minimum_clearance"] < 0.020),
                t_pasa=med([r["crossing_time"] for r in exi]), t_llega=med([r["t_nav"] for r in exi]),
                recup=sum(r.get("recovery_count") or 0 for r in val), osc_med=med([r.get("oscillation_count") for r in val]),
                osc_max=max([r.get("oscillation_count") or 0 for r in val], default=0), replan_med=med([r.get("replanning_count") for r in val]),
                cats=dict(cats), err_loc_max=max([r.get("err_loc_max") or 0 for r in val], default=0),
                ritmo=sum(r.get("n_ritmo_perdido") or 0 for r in val))


def d0(ruta):
    R = lee(ruta); por = defaultdict(list)
    for r in R:
        por[r["config"]].append(r)
    print("| Ajuste | n válidos | excl. | Éxito seguro | IC 95 % | Choques | Holgura < 1 cm | Holgura mín (cm) | Mediana holgura éxitos (cm) | Éxitos < 2 cm | t paso med (s) | t a B med (s) | Recup. | Oscil. med / máx | Replanif. med | Error loc. máx (cm) | Fallos por categoría |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    filas = {}
    for c in sorted(por):
        f = fila_cfg(por[c]); filas[c] = f
        print("| %s | %d | %d | %d de %d | %.0f–%.0f %% | %d | %d | %.1f | %.1f | %d | %.1f | %.1f | %d | %.0f / %d | %.0f | %.1f | %s |" % (
            c, f["n"], f["excl"], f["exito"], f["n"], 100 * f["ic"][0], 100 * f["ic"][1], f["choques"], f["holg_lt1"], 100 * f["holg_min"],
            100 * f["holg_med_exi"], f["exi_lt2"], f["t_pasa"], f["t_llega"], f["recup"], f["osc_med"], f["osc_max"], f["replan_med"],
            100 * f["err_loc_max"], ", ".join("%s: %d" % kv for kv in sorted(f["cats"].items())) or "—"))
    # retención (CRITERIOS §7)
    seguros = {c: f for c, f in filas.items() if f["choques"] == 0 and f["holg_lt1"] == 0 and f["n"] > 0}
    def mejor_por_radio(cands):
        por_r = defaultdict(list)
        for c, f in cands.items():
            por_r[c.split("_")[0]].append((c, f))
        el = []
        for rad, L in por_r.items():
            L.sort(key=lambda cf: (-cf[1]["exito"], -(cf[1]["holg_med_exi"] if not math.isnan(cf[1]["holg_med_exi"]) else -1), cf[0] != rad + "_f04"))
            el.append(L[0])
        el.sort(key=lambda cf: (-cf[1]["exito"], -(cf[1]["holg_med_exi"] if not math.isnan(cf[1]["holg_med_exi"]) else -1), -int(cf[0][1:4])))
        return el[:3]
    ret = mejor_por_radio({c: f for c, f in seguros.items() if f["exito"] >= 8})
    regla = "éxito ≥ 8 de 10"
    if not ret:
        ret = mejor_por_radio({c: f for c, f in seguros.items() if f["exito"] >= 5}); regla = "ninguno llega a 8: seguros con ≥ 5 de 10"
    print("\nFísicamente seguros: %s" % (", ".join(sorted(seguros)) or "ninguno"))
    print("Retenidos (%s): %s" % (regla, ", ".join("%s (%d de %d)" % (c, f["exito"], f["n"]) for c, f in ret) or "ninguno"))
    json.dump(dict(retenidos=[c for c, _ in ret], regla=regla, seguros=sorted(seguros)), open(ruta + ".retenidos.json", "w"))


def d1(ruta0, ruta1):
    R0 = lee(ruta0); R1 = lee(ruta1); por = defaultdict(list)
    for r in R1:
        por[r["config"]].append(r)
    res = {}
    for c in sorted(por):
        R = por[c]; val = [r for r in R if not r.get("excluido")]
        inf = sum(1 for r in R if r.get("failure_category") == "salida_infactible"); sis = sum(1 for r in R if r.get("system_failure_flag"))
        print("\n### Candidato %s · %d ensayos válidos · %d salidas infactibles · %d fallos del sistema" % (c, len(val), inf, sis))
        cpos = lambda r: (r["commanded_position_values"]["d"], r["commanded_position_values"]["l"], r["commanded_position_values"]["th"])
        celdas = defaultdict(list)
        for r in val:
            celdas[cpos(r)].append(r)
        for th in (-18.0, 0.0, 18.0):
            print("\nRumbo %+.0f° · éxito seguro de n (choques entre corchetes)\n" % th)
            ls = sorted({k[1] for k in celdas} | {-0.18, -0.09, 0.0, 0.09, 0.18})
            print("| d \\ l | " + " | ".join("%+.2f" % l for l in ls) + " |"); print("|---" * (len(ls) + 1) + "|")
            for d in (0.45, 0.65, 0.80, 1.00, 1.20):
                cel = []
                for l in ls:
                    X = celdas.get((d, l, th), [])
                    if not X:
                        cel.append("infact." if any(cpos(r) == (d, l, th) and r.get("failure_category") == "salida_infactible" for r in R) else "—")
                    else:
                        k = sum(r["success_label"] for r in X); ch = sum(1 for r in X if r.get("choque"))
                        cel.append("%d/%d%s" % (k, len(X), " [%d]" % ch if ch else ""))
                print("| %.2f | " % d + " | ".join(cel) + " |")
        # condiciones (CRITERIOS §8)
        cen0 = [r for r in R0 if r["config"] == c and not r.get("excluido")]
        cen1 = [r for r in val if cpos(r) == (0.80, 0.0, 0.0)]
        cen = cen0 + cen1; kc = sum(r["success_label"] for r in cen); chc = sum(1 for r in cen if r.get("choque"))
        hc = sum(1 for r in cen if (r.get("minimum_clearance") if r.get("minimum_clearance") is not None else 9) < 0.010)
        c1 = kc >= 11 and len(cen) == 13 and chc == 0 if len(cen) == 13 else (kc / max(1, len(cen)) >= 11 / 13 and chc == 0)
        inseg = sum(1 for r in val if r.get("choque") or (r.get("minimum_clearance") if r.get("minimum_clearance") is not None else 9) < 0.010)
        c2 = chc == 0 and hc == 0 and inseg <= 0.05 * len(val)
        k_ex = sum(r["success_label"] for r in val); k_fv = sum(1 for r in val if r.get("failure_category") in (1, 2, 3, 5, 8))
        c3 = k_ex >= 10 and k_fv >= 10
        ejes = {}
        for nombre, fn in (("d", lambda r: r["commanded_position_values"]["d"]), ("|l|", lambda r: abs(r["commanded_position_values"]["l"])),
                           ("|θ|", lambda r: abs(r["commanded_position_values"]["th"]))):
            g = defaultdict(list)
            for r in val:
                g[fn(r)].append(r["success_label"])
            tasas = {k: (sum(v), len(v)) for k, v in g.items() if v}
            if len(tasas) < 2:
                continue
            hi = max(tasas, key=lambda k: tasas[k][0] / tasas[k][1]); lo = min(tasas, key=lambda k: tasas[k][0] / tasas[k][1])
            a, n1 = tasas[hi]; b, n2 = tasas[lo]; dif = a / n1 - b / n2; p = fisher(a, n1 - a, b, n2 - b)
            ejes[nombre] = dict(niveles={str(k): "%d/%d" % v for k, v in sorted(tasas.items())}, mejor=hi, peor=lo, dif=round(dif, 3), p=p, cumple=dif >= 0.40 and p < 0.01)
        c4 = any(e["cumple"] for e in ejes.values())
        print("\nCondiciones de §6.4 (CRITERIOS §8):")
        print("1. Desde el centro: %d de %d éxitos seguros (IC 95 %% %.0f–%.0f %%), %d choques → %s" % (kc, len(cen), *(100 * x for x in wilson(kc, len(cen))), chc, "cumple" if c1 else "NO cumple"))
        print("2. Holgura: centro %d choques y %d < 1 cm; piloto %d de %d inseguros (%.1f %%) → %s" % (chc, hc, inseg, len(val), 100 * inseg / max(1, len(val)), "cumple" if c2 else "NO cumple"))
        print("3. Éxitos %d, fallos seguros por posición %d → %s" % (k_ex, k_fv, "cumple" if c3 else "NO cumple"))
        for k, e in ejes.items():
            print("4. Eje %s: %s · mejor %s, peor %s, diferencia %.2f, Fisher p = %.2g → %s" % (k, e["niveles"], e["mejor"], e["peor"], e["dif"], e["p"], "cumple" if e["cumple"] else "no"))
        print("   → condición 4 %s" % ("cumple" if c4 else "NO cumple"))
        print("5. Huella y padding sin tocar (por construcción); radio frente al inscrito: sin resolver (Renxi)")
        cats = Counter(str(r["failure_category"]) for r in val if not r["success_label"])
        print("Fallos por categoría: %s" % dict(sorted(cats.items())))
        res[c] = dict(c1=c1, c2=c2, c3=c3, c4=c4, centro=[kc, len(cen)], inseguros=inseg, n=len(val), exitos=k_ex, fallos_validos=k_fv, ejes=ejes, cats=dict(cats))
    json.dump(res, open(ruta1 + ".condiciones.json", "w"), default=str, indent=1)


if __name__ == "__main__":
    if sys.argv[1] == "d0":
        d0(sys.argv[2])
    else:
        d1(sys.argv[2], sys.argv[3])
