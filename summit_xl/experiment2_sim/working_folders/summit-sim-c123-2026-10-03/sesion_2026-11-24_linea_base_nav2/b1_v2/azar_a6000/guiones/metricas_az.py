#!/usr/bin/env python3
"""Métricas y reglas de decisión del encargo «azar_a6000» (24-nov-2026), tal como están en CRITERIOS.md §3–§4.

  python3 metricas_az.py RAIZ SALIDA_DIR COND:BANCO:TRABAJO [COND:BANCO:TRABAJO ...]
     RAIZ = .../prep_20261124_ajuste ; BANCO = az_K ; TRABAJO = nombre del trabajo (corridas/TRABAJO.jsonl)
Usa analiza_az.analiza() para el desenlace (CRITERIOS de b1v1 sin cambios) y lee las trazas para lo demás.
El ensayo de humo (…_humo) se calcula y se escribe, pero NO entra en las 15 de cada condición.
"""
import json, math, os, sys
from collections import Counter
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analiza_az import analiza
from huella_b1 import O

NIV_D = (0.60, 0.40, 0.20, 0.00, -0.30, -0.60, -1.00)      # d (positiva antes del umbral); s = -d
REJ = np.round(np.arange(0.60, -1.0001, -0.01), 2)


def fisher(a, b, c, d):
    from math import comb
    n1, n2, k = a + b, c + d, a + c; n = n1 + n2
    pr = lambda x: comb(n1, x) * comb(n2, k - x) / comb(n, k)
    p0 = pr(a); lo, hi = max(0, k - n2), min(k, n1)
    return min(1.0, sum(pr(x) for x in range(lo, hi + 1) if pr(x) <= p0 * (1 + 1e-9)))


def cruce(V, dniv):
    """Primer instante en que la verdad cruza d = dniv (y - O_y <= dniv), interpolado. Devuelve (t, x, y, yaw) o None."""
    dd = V[:, 2] - O[1]
    idx = np.nonzero(dd <= dniv)[0]
    if not len(idx):
        return None
    i = int(idx[0])
    if i == 0:
        return tuple(V[0, :4])
    a, b = V[i - 1], V[i]; u = (a[2] - O[1] - dniv) / max(a[2] - b[2], 1e-9)
    dyaw = (b[3] - a[3] + 180) % 360 - 180
    return (a[0] + u * (b[0] - a[0]), a[1] + u * (b[1] - a[1]), a[2] + u * (b[2] - a[2]), a[3] + u * dyaw)


def interp_tf(TF, t):
    if not len(TF) or t < TF[0, 0] - 0.1 or t > TF[-1, 0] + 0.1:
        return None
    j = int(np.searchsorted(TF[:, 0], t))
    if j <= 0:
        return TF[0, 1:4]
    if j >= len(TF):
        return TF[-1, 1:4]
    a, b = TF[j - 1], TF[j]; u = (t - a[0]) / max(b[0] - a[0], 1e-9)
    dyaw = (b[3] - a[3] + 180) % 360 - 180
    return np.array([a[1] + u * (b[1] - a[1]), a[2] + u * (b[2] - a[2]), a[3] + u * dyaw])


def por_ensayo(raiz, cond, banco, trabajo):
    B = os.path.join(raiz, banco); C = os.path.join(B, "corridas")
    crudos = {json.loads(l)["trial_id"]: json.loads(l) for l in open(os.path.join(C, trabajo + ".jsonl"))}
    filas = []
    for rec in analiza(B, trabajo):
        r = crudos[rec["trial_id"]]; f = dict(cond=cond, trial_id=rec["trial_id"], humo=rec["trial_id"].endswith("_humo"),
                                              exito=rec["success_label"], cat=rec["failure_category"], excluido=rec.get("excluido", False),
                                              estado=rec["estado"], t_nav=rec.get("t_nav"), t_paso=rec.get("crossing_time"),
                                              holg_min=rec.get("minimum_clearance"), replan=rec.get("replanning_count"),
                                              osc=rec.get("oscillation_count"), ritmo_perdido=rec.get("n_ritmo_perdido"),
                                              err_loc_max=rec.get("err_loc_max"), ultimo_error=rec.get("ultimo_error_nav2"),
                                              s_max=rec.get("s_max"), dist_fin_B=rec.get("dist_fin_B"),
                                              n_scan_previos=r.get("n_scan_previos"), n_initialpose=r.get("n_initialpose"),
                                              ini_err_amcl=r.get("ini_err_amcl"), t_s=r.get("t_s"), t_s_pared=r.get("t_s_pared"),
                                              ini_verdad=r.get("ini_verdad"), ini_tf=r.get("ini_tf"))
        tp = os.path.join(C, trabajo + ".trazas", rec["trial_id"] + ".json")
        if not os.path.exists(tp):
            filas.append(f); continue
        tr = json.load(open(tp))
        V = np.array([v[:4] for v in tr["verdad"] if v[0] >= r["t0_pared"] - 0.05]); TF = np.array(tr["tf"]) if tr["tf"] else np.zeros((0, 4))
        niv = {}
        for dn in NIV_D:
            c = cruce(V, dn)
            if c is not None:
                niv["%+.2f" % dn] = dict(t=round(c[0] - r["t0_pared"], 3), l=round(c[1] - O[0], 4), th=round(((c[3] + 90 + 180) % 360) - 180, 2))
        f["niveles"] = niv
        f["perfil_l"] = [None if cruce(V, dn) is None else round(cruce(V, dn)[1] - O[0], 4) for dn in REJ]
        c0 = cruce(V, 0.0)
        if c0 is not None:
            e = interp_tf(TF, c0[0])
            if e is not None:
                f["err_umbral"] = dict(lat=round(float(e[0] - c0[1]), 4), lon=round(float(e[1] - c0[2]), 4),
                                       rumbo=round(float((e[2] - c0[3] + 180) % 360 - 180), 2))
        K = np.array(tr.get("ctrl", [])) if tr.get("ctrl") else np.zeros((0, 4))
        t_fin_nav = r["t0_pared"] + r["t_s"]
        if len(K):
            k = K[(K[:, 0] >= r["t0_pared"]) & (K[:, 0] <= t_fin_nav)]
            f["ctrl_hz_reloj"] = round(len(k) / max(r["t_s"], 1e-6), 2)
            f["ctrl_hz_pared"] = round(len(k) / max(r["t_s_pared"], 1e-6), 2)
        f["ritmo_real"] = round(r["t_s"] / max(r["t_s_pared"], 1e-6), 3)
        filas.append(f)
    return filas


def desv_perfil(F):
    P = np.array([[np.nan if v is None else v for v in f["perfil_l"]] for f in F])
    med = np.nanmedian(P, axis=0)
    for f, p in zip(F, P):
        ok = ~np.isnan(p) & ~np.isnan(med)
        f["desv_max_perfil"] = round(float(np.max(np.abs(p[ok] - med[ok]))), 4) if ok.any() else None


def perm_disp(x_ref, x, n=10000, semilla=1):
    """Brown–Forsythe por permutación, una cola: ¿dispersión de x_ref > la de x?"""
    a = np.abs(np.array(x_ref) - np.median(x_ref)); b = np.abs(np.array(x) - np.median(x))
    obs = a.mean() - b.mean(); z = np.r_[a, b]; g = np.random.default_rng(semilla); cnt = 0
    for _ in range(n):
        g.shuffle(z)
        if z[:len(a)].mean() - z[len(a):].mean() >= obs - 1e-12:
            cnt += 1
    return (cnt + 1) / (n + 1)


def rango(v):
    v = [x for x in v if x is not None]
    return (round(max(v) - min(v), 4) if v else None)


def main():
    raiz, sal = sys.argv[1], sys.argv[2]; os.makedirs(sal, exist_ok=True); todos = {}
    for arg in sys.argv[3:]:
        cond, banco, trabajo = arg.split(":")
        todos[cond] = por_ensayo(raiz, cond, banco, trabajo)
    with open(os.path.join(sal, "metricas.jsonl"), "w") as out:
        for cond, F in todos.items():
            V = [f for f in F if not f["humo"] and not f["excluido"]]
            desv_perfil(V)
            for f in F:
                out.write(json.dumps({k: v for k, v in f.items() if k != "perfil_l"}, ensure_ascii=False) + "\n")
    res = {}
    for cond, F in todos.items():
        V = [f for f in F if not f["humo"] and not f["excluido"]]
        l0 = [f["niveles"]["+0.00"]["l"] for f in V if "+0.00" in f.get("niveles", {})]
        th0 = [f["niveles"]["+0.00"]["th"] for f in V if "+0.00" in f.get("niveles", {})]
        tB = [f["t_nav"] for f in V if f["estado"] == "SUCCEEDED"]
        des = Counter("exito" if f["exito"] else "cat%s" % f["cat"] for f in V)
        hay = (len(des) > 1) or (rango(l0) or 0) > 0.005 or (rango(th0) or 0) > 0.5 or (rango(tB) or 0) > 0.5
        niv = {}
        for dn in NIV_D:
            k = "%+.2f" % dn; L = [f["niveles"][k]["l"] for f in V if k in f.get("niveles", {})]
            T = [f["niveles"][k]["th"] for f in V if k in f.get("niveles", {})]
            if L:
                niv[k] = dict(n=len(L), l_med=round(float(np.median(L)), 4), l_sd=round(float(np.std(L, ddof=1)) if len(L) > 1 else 0.0, 4),
                              l_rango=rango(L), th_med=round(float(np.median(T)), 2), th_rango=rango(T))
        eu = [f["err_umbral"] for f in V if "err_umbral" in f]
        res[cond] = dict(n=len(V), humo=[dict(id=f["trial_id"], exito=f["exito"], cat=f["cat"]) for f in F if f["humo"]],
                         excluidos=[f["trial_id"] for f in F if not f["humo"] and f["excluido"]],
                         exitos=sum(f["exito"] for f in V), desenlaces=dict(des), hay_variacion=bool(hay),
                         sigma_l0=round(float(np.std(l0, ddof=1)), 4) if len(l0) > 1 else None, rango_l0=rango(l0), rango_th0=rango(th0),
                         tB_med=round(float(np.median(tB)), 2) if tB else None, rango_tB=rango(tB), niveles=niv,
                         desv_perfil_med=round(float(np.median([f["desv_max_perfil"] for f in V if f.get("desv_max_perfil") is not None])), 4) if V else None,
                         desv_perfil_max=max([f["desv_max_perfil"] for f in V if f.get("desv_max_perfil") is not None], default=None),
                         err_umbral_lat=[round(min(e["lat"] for e in eu), 4), round(float(np.median([e["lat"] for e in eu])), 4), round(max(e["lat"] for e in eu), 4)] if eu else None,
                         err_umbral_rumbo=[round(min(e["rumbo"] for e in eu), 2), round(float(np.median([e["rumbo"] for e in eu])), 2), round(max(e["rumbo"] for e in eu), 2)] if eu else None,
                         holg_min=[round(min(f["holg_min"] for f in V if f["holg_min"] is not None), 4), round(float(np.median([f["holg_min"] for f in V if f["holg_min"] is not None])), 4)] if V else None,
                         ritmo_perdido_total=sum(f["ritmo_perdido"] or 0 for f in V),
                         n_scan_previos=sorted(Counter(f["n_scan_previos"] for f in V).items()),
                         n_initialpose=sorted(Counter(f["n_initialpose"] for f in V).items()),
                         ctrl_hz_reloj=[round(min(f["ctrl_hz_reloj"] for f in V if "ctrl_hz_reloj" in f), 2), round(max(f["ctrl_hz_reloj"] for f in V if "ctrl_hz_reloj" in f), 2)] if any("ctrl_hz_reloj" in f for f in V) else None,
                         ritmo_real=[round(min(f["ritmo_real"] for f in V if "ritmo_real" in f), 3), round(max(f["ritmo_real"] for f in V if "ritmo_real" in f), 3)] if any("ritmo_real" in f for f in V) else None,
                         replan=[min(f["replan"] for f in V if f["replan"] is not None), max(f["replan"] for f in V if f["replan"] is not None)] if V else None,
                         _l0=l0)
    if "T1" in res:
        r1 = res["T1"]
        for cond, r in res.items():
            if cond == "T1":
                continue
            p_f = fisher(r1["exitos"], r1["n"] - r1["exitos"], r["exitos"], r["n"] - r["exitos"])
            p_d = perm_disp(r1["_l0"], r["_l0"]) if len(r1["_l0"]) > 1 and len(r["_l0"]) > 1 else None
            reduce_ = bool(r["sigma_l0"] is not None and r1["sigma_l0"] and r["sigma_l0"] <= 0.5 * r1["sigma_l0"] and p_d is not None and p_d < 0.05)
            r["frente_a_T1"] = dict(fisher_p=round(p_f, 4), perm_p=None if p_d is None else round(p_d, 4),
                                    cociente_sigma=None if not (r["sigma_l0"] is not None and r1["sigma_l0"]) else round(r["sigma_l0"] / r1["sigma_l0"], 3),
                                    elimina=bool(r1["hay_variacion"] and not r["hay_variacion"]), reduce=reduce_)
    for r in res.values():
        r.pop("_l0")
    json.dump(res, open(os.path.join(sal, "resumen.json"), "w"), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
