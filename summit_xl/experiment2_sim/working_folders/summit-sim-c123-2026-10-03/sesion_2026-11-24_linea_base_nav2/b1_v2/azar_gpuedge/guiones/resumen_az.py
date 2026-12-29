#!/usr/bin/env python3
"""Encargo «azar_gpuedge» (24-nov-2026): resumen por condición y comparaciones con las reglas de CRITERIOS.md §3.
  python3 resumen_az.py DIR_MEDIDAS COND [COND ...] --pares X:Y [X:Y ...]
Lee DIR/COND.medidas.jsonl (salida de mide_az.py). Escribe a la salida estándar y a DIR/resumen.json.
"""
import json, math, sys
from collections import Counter
import numpy as np
from scipy.stats import fisher_exact

DES = dict(cmd_nav=20.0, fp_l=10.0, fp_g=1.0, paso=50.0, scan=3.0)
UMB = dict(cmd_nav=18.0, fp_l=9.0, fp_g=0.9, paso=45.0, scan=2.7)
NPERM = 10000


def carga(d, c):
    return [json.loads(l) for l in open("%s/%s.medidas.jsonl" % (d, c))]


def validos(F):
    return [f for f in F if not f.get("excluido")]


def vals(F, clave, sub):
    return np.array([f[clave][sub] for f in F if f.get(clave) and f[clave].get(sub) is not None], float)


def tB(F):
    return np.array([f["t_s"] for f in F if f.get("estado") == "SUCCEEDED"], float)


def ritmos(F, k):
    out = []
    for f in F:
        r = f.get("ritmo", {}).get(k)
        if r:
            v = r.get("hz_sello") if k == "scan" else r.get("hz")
            if v is not None:
                out.append(v)
    return np.array(out, float)


def q(v, esc=1.0, fmt="%.2f"):
    if not len(v):
        return "—"
    v = np.asarray(v) * esc
    return ("med " + fmt + " · DT " + fmt + " · rango " + fmt + " (" + fmt + " a " + fmt + ")") % (
        np.median(v), v.std(ddof=1) if len(v) > 1 else 0.0, v.max() - v.min(), v.min(), v.max())


def perm(a, b, est, rng):
    obs = est(a, b); z = np.concatenate([a, b]); n = len(a); c = 0
    for _ in range(NPERM):
        rng.shuffle(z)
        if abs(est(z[:n], z[n:])) >= abs(obs) - 1e-12:
            c += 1
    return obs, (c + 1) / (NPERM + 1)


def compara(X, Y, nx, ny):
    rng = np.random.default_rng(1); R = {}
    ex, nxv = sum(bool(f["exito"]) for f in X), len(X); ey, nyv = sum(bool(f["exito"]) for f in Y), len(Y)
    p = fisher_exact([[ex, nxv - ex], [ey, nyv - ey]])[1]
    R["tasa"] = dict(x="%d/%d" % (ex, nxv), y="%d/%d" % (ey, nyv), p=round(p, 4), cambia=bool(p < 0.05))
    lx, ly = vals(X, "d00", "l"), vals(Y, "d00", "l")
    if len(lx) > 2 and len(ly) > 2 and lx.std() > 0 and ly.std() > 0:
        obs, p = perm(lx, ly, lambda a, b: math.log(a.std(ddof=1) / b.std(ddof=1)), rng)
        rat = math.exp(obs)
        R["dispersion_l"] = dict(sd_x_cm=round(lx.std(ddof=1) * 100, 3), sd_y_cm=round(ly.std(ddof=1) * 100, 3), cociente=round(rat, 3),
                                 p=round(p, 4), cambia=bool((rat >= 1.5 or rat <= 1 / 1.5) and p < 0.05))
    else:
        R["dispersion_l"] = dict(nota="sin datos suficientes o dispersión nula", sd_x_cm=round(lx.std() * 100, 3) if len(lx) else None,
                                 sd_y_cm=round(ly.std() * 100, 3) if len(ly) else None, cambia=False)
    if len(lx) > 1 and len(ly) > 1:
        obs, p = perm(lx, ly, lambda a, b: np.median(a) - np.median(b), rng)
        R["mediana_l"] = dict(dif_cm=round(obs * 100, 3), p=round(p, 4), cambia=bool(abs(obs) >= 0.005 and p < 0.05))
    tx, ty = tB(X), tB(Y)
    if len(tx) > 1 and len(ty) > 1:
        obs, p = perm(tx, ty, lambda a, b: np.median(a) - np.median(b), rng)
        R["mediana_tB"] = dict(dif_s=round(obs, 3), p=round(p, 4), cambia=bool(abs(obs) >= 0.5 and p < 0.05))
    R["cambia"] = any(v.get("cambia") for v in R.values() if isinstance(v, dict))
    return R


def main():
    d = sys.argv[1]; args = sys.argv[2:]
    i = args.index("--pares") if "--pares" in args else len(args)
    conds, pares = args[:i], [p.split(":") for p in args[i + 1:]]
    T = {c: carga(d, c) for c in conds}; res = {"condiciones": {}, "pares": {}}
    for c, F in T.items():
        V = validos(F); exc = [f for f in F if f.get("excluido")]
        print("\n== %s · %d ensayos · %d válidos · %d excluidos %s" % (c, len(F), len(V), len(exc), Counter(str(f.get("cat")) for f in exc)))
        ex = sum(bool(f["exito"]) for f in V)
        cats = Counter(str(f["cat"]) for f in V if not f["exito"])
        print("   éxito seguro %d/%d · fallos %s · estados %s" % (ex, len(V), dict(cats), dict(Counter(f["estado"] for f in V))))
        for k in ("d40", "d00"):
            lv = vals(V, k, "l"); print("   l en %s (cm, %d llegan): %s" % (k, len(lv), q(lv, 100)))
            print("   θ en %s (°): %s" % (k, q(vals(V, k, "th"))))
            print("   t a %s (s): %s" % (k, q(vals(V, k, "t"))))
        print("   err TF−verdad lateral en d00 (cm): %s" % q(vals(V, "d00", "err_tf_l"), 100))
        print("   tiempo a B, SUCCEEDED (s): %s" % q(tB(V)))
        hm = np.array([f["holg_min"] for f in V if f.get("holg_min") is not None]); print("   holgura mínima (cm): %s" % q(hm, 100))
        print("   planes publicados: %s · avisos de ritmo perdido (suma): %d" % (q(np.array([f.get("n_planes", 0) for f in V], float), 1, "%.1f"),
                                                                             sum(f.get("n_ritmo_perdido") or 0 for f in V)))
        rr = {}
        for k in ("cmd_nav", "fp_l", "fp_g", "paso", "scan", "amcl", "cm_l", "cm_g"):
            v = ritmos(V, k)
            if len(v):
                rr[k] = dict(mediana=round(float(np.median(v)), 3), minimo=round(float(v.min()), 3), p10=round(float(np.percentile(v, 10)), 3))
                nota = (" · NO ALCANZADA" if k in UMB and rr[k]["mediana"] < UMB[k] else "") if k in UMB else ""
                print("   ritmo %-7s Hz: mediana %.2f · p10 %.2f · mín %.2f%s" % (k, rr[k]["mediana"], rr[k]["p10"], rr[k]["minimo"], nota))
        bancos = Counter(f["banco"] for f in V)
        if len(bancos) > 1:
            print("   por banco: " + " ".join("%s %d/%d" % (b, sum(bool(f["exito"]) for f in V if f["banco"] == b), n) for b, n in sorted(bancos.items())))
        prof = {}
        for dd in ("0.60", "0.40", "0.20", "0.00", "-0.20", "-0.40", "-0.60"):
            v = np.array([f["perfil_l"][dd] for f in V if dd in f.get("perfil_l", {})])
            if len(v) > 1:
                prof[dd] = dict(n=len(v), med_cm=round(float(np.median(v)) * 100, 2), sd_cm=round(float(v.std(ddof=1)) * 100, 2),
                                rango_cm=round(float(v.max() - v.min()) * 100, 2))
        print("   perfil l(d) entre ensayos: " + " · ".join("d %s: DT %.2f rango %.2f (n %d)" % (k, x["sd_cm"], x["rango_cm"], x["n"]) for k, x in prof.items()))
        lv = vals(V, "d00", "l"); tb = tB(V)
        rep = dict(mismo_desenlace=len({(bool(f["exito"]), str(f["cat"])) for f in V}) == 1,
                   rango_l_cm=round(float(lv.max() - lv.min()) * 100, 3) if len(lv) else None,
                   rango_tB_s=round(float(tb.max() - tb.min()), 3) if len(tb) else None)
        rep["repetible"] = bool(rep["mismo_desenlace"] and rep["rango_l_cm"] is not None and rep["rango_l_cm"] <= 1.0
                                and rep["rango_tB_s"] is not None and rep["rango_tB_s"] <= 1.0)
        print("   repetibilidad (§3): %s" % rep)
        res["condiciones"][c] = dict(n=len(F), validos=len(V), exitos=ex, fallos=dict(cats), ritmos=rr, perfil=prof, repetibilidad=rep,
                                     l_d00_cm=[round(x * 100, 2) for x in vals(V, "d00", "l")], tB=[round(x, 2) for x in tb])
    for x, y in pares:
        R = compara(validos(T[x]), validos(T[y]), x, y); res["pares"]["%s:%s" % (x, y)] = R
        print("\n-- %s frente a %s: %s" % (x, y, json.dumps(R, ensure_ascii=False)))
    json.dump(res, open(d + "/resumen.json", "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
