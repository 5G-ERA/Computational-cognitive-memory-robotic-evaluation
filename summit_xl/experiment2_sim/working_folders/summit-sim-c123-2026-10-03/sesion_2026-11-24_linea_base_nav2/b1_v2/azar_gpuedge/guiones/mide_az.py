#!/usr/bin/env python3
"""Encargo «azar_gpuedge» (24-nov-2026): métricas de trayectoria y frecuencias reales por ensayo.
  python3 mide_az.py ANALISIS.jsonl SALIDA.jsonl BANCO:TRABAJO [BANCO:TRABAJO ...]
ANALISIS = salida de analiza_b1.py para esos trabajos (desenlace y categoría); se une por trial_id.
Por ensayo: l y θ de la VERDAD cuando el centro cruza d = 0,40 y d = 0 (interpolado), tiempo desde el envío a esos
cruces, error TF − verdad lateral en el umbral, perfil l(d) cada 5 cm, y frecuencia real de cada tema registrado por
ensayo_az.py entre el envío y el fin de la navegación.
"""
import json, os, sys
import numpy as np

O = (1.7375, -4.275)
DS = [round(0.80 - 0.05 * i, 2) for i in range(37)]   # 0,80 … −1,00


def cruce(V, thr):
    """V: array [t, x, y, yaw]. Primer cruce de d = y − O_y hacia abajo de thr, interpolado. (t, l, th) o None."""
    d = V[:, 2] - O[1]
    i = np.nonzero(d <= thr)[0]
    if not len(i):
        return None
    i = int(i[0])
    if i == 0:
        a = b = V[0]; u = 0.0
    else:
        a, b = V[i - 1], V[i]; da, db = a[2] - O[1], b[2] - O[1]; u = (da - thr) / (da - db) if da != db else 0.0
    t = a[0] + u * (b[0] - a[0]); x = a[1] + u * (b[1] - a[1])
    dy = (b[3] - a[3] + 180) % 360 - 180; yaw = a[3] + u * dy
    return t, x - O[0], ((yaw + 90 + 180) % 360) - 180


def interp_tf(TF, t):
    if not len(TF) or t < TF[0, 0] or t > TF[-1, 0]:
        return None
    return float(np.interp(t, TF[:, 0], TF[:, 1]))


def ritmo(ts):
    ts = sorted(ts)
    if len(ts) < 3:
        return None, None
    return round((len(ts) - 1) / (ts[-1] - ts[0]), 3), round(max(b - a for a, b in zip(ts, ts[1:])), 3)


def main():
    ana = {r["trial_id"]: r for r in map(json.loads, open(sys.argv[1]))}
    out = []
    for arg in sys.argv[3:]:
        banco, trab = arg.split(":")
        for l in open(os.path.join(banco, "corridas", trab + ".jsonl")):
            r = json.loads(l); a = ana.get(r["trial_id"], {})
            f = dict(trial_id=r["trial_id"], banco=os.path.basename(banco), trabajo=trab, estado=r.get("estado"), t_s=r.get("t_s"),
                     exito=a.get("success_label"), cat=a.get("failure_category"), excluido=a.get("excluido"),
                     holg_min=a.get("minimum_clearance"), t_pasa=a.get("crossing_time"), n_ritmo_perdido=a.get("n_ritmo_perdido"),
                     replan=a.get("replanning_count"), osc=a.get("oscillation_count"), ultimo_error=a.get("ultimo_error_nav2"),
                     ini_err_amcl=r.get("ini_err_amcl"), ini_amcl=r.get("ini_amcl"), hora=r.get("hora"))
            p = os.path.join(banco, "corridas", trab + ".trazas", r["trial_id"] + ".json")
            if not os.path.exists(p):
                out.append(f); continue
            tr = json.load(open(p)); t_env = r["t_envio"]; t0 = r["t0_pared"]; tfin = t0 + r["t_s"]
            V = np.array([v[:4] for v in tr["verdad"] if v[0] >= t0 - 0.05], float)
            TF = np.array(tr["tf"], float) if tr["tf"] else np.zeros((0, 4))
            for thr, nom in ((0.40, "d40"), (0.0, "d00")):
                c = cruce(V, thr) if len(V) else None
                if c:
                    xt = interp_tf(TF, c[0]); xv = O[0] + c[1]
                    f[nom] = dict(t=round(c[0] - t_env, 3), l=round(c[1], 4), th=round(c[2], 2),
                                  err_tf_l=round(xt - xv, 4) if xt is not None else None)
            perfil = {}
            for dd in DS:
                c = cruce(V, dd) if len(V) else None
                if c:
                    perfil["%.2f" % dd] = round(c[1], 4)
            f["perfil_l"] = perfil
            rit = {}
            for k, v in tr.get("llegadas", {}).items():
                w = [x[0] for x in v if t0 <= x[0] <= tfin]
                hz, hueco = ritmo(w)
                rit[k] = dict(n=len(w), hz=hz, hueco=hueco)
                if k == "scan":
                    s = [x[1] for x in v if x[1] is not None and t0 <= x[0] <= tfin]
                    rit[k]["hz_sello"], rit[k]["hueco_sello"] = ritmo(s)
            f["ritmo"] = rit
            f["n_planes"] = len([q for q in tr["planes"] if t_env <= q <= tfin])
            out.append(f)
    with open(sys.argv[2], "w") as g:
        for f in out:
            g.write(json.dumps(f, ensure_ascii=False) + "\n")
    print("escrito", sys.argv[2], len(out))


if __name__ == "__main__":
    main()
