#!/usr/bin/env python3
"""Análisis del encargo «banco · detrás de la puerta» (24-nov-2026). Todo con la VERDAD del simulador (trazas a 25 Hz) y el mundo de
cada condición. Por ensayo: cruza la puerta (huella entera 0,30 m pasada el umbral, criterio de b1v1), pasa el paso sofá–cajas (el
centro cruza la recta esquina–esquina entre sus extremos), llega a B, se para (dónde), choca (dónde y con qué), holgura mínima detrás
de la puerta, tiempo hasta el primer movimiento y rumbo máximo hacia +x.
  python3 analiza_dp.py SALIDA.jsonl COND:MUNDO.yaml:BANCO:TRABAJO [...]"""
import json, math, os, re, sys, glob
import numpy as np
sys.path.insert(0, os.path.expanduser("~/summit_sesiones/prep_20261124_ajuste/dp_guiones"))
from huella_b1 import Mundo, s_min_huella, esquinas, O

B_XY = (0.362, -6.076)
PASO = {"base": ((1.040, -5.190), (1.740, -5.390)), "cajas": ((1.040, -5.190), (1.915, -5.190)), "sofa": ((1.015, -4.915), (1.740, -5.390))}
RX = re.compile(r"^\[(\w+)\] \[(\d+\.\d+)\] \[([^\]]+)\]: (.*)")


def lado(p, a, b):   # >0 del lado de la puerta, <0 del lado de B
    return ((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]))


def cruza_segmento(p0, p1, a, b):
    d1, d2 = lado(p0, a, b), lado(p1, a, b)
    if d1 * d2 > 0 or d1 == d2:
        return False
    u = d1 / (d1 - d2); q = (p0[0] + u * (p1[0] - p0[0]), p0[1] + u * (p1[1] - p0[1]))
    t = ((q[0] - a[0]) * (b[0] - a[0]) + (q[1] - a[1]) * (b[1] - a[1])) / ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2)
    return -0.05 <= t <= 1.05


def con_que(m, x, y, yaw):
    """Celda ocupada del mundo más cercana a la huella: devuelve (x, y, etiqueta)."""
    E = esquinas(x, y, yaw); C = m.c[np.hypot(m.c[:, 0] - x, m.c[:, 1] - y) < 1.0]
    if len(C) == 0:
        return None
    from matplotlib.path import Path as P
    d = np.array([min(np.hypot(*(c - e)) for e in E) for c in C])
    dentro = P(E).contains_points(C)
    d[dentro] = 0
    c = C[d.argmin()]
    if c[1] > -4.46: et = "marco de la puerta"
    elif c[0] < 1.40: et = "sofá (lado −x)"
    elif c[1] < -5.15 and c[0] < 2.30: et = "cajas (lado +x)"
    elif c[0] > 2.05: et = "pared +x de detrás"
    else: et = "otro"
    return round(float(c[0]), 3), round(float(c[1]), 3), et


def lee_logs(dirlog):
    ev = []
    for f in glob.glob(dirlog + "/*.log"):
        nodo = os.path.basename(f)[:-4]
        for l in open(f, errors="replace"):
            mm = RX.match(l)
            if mm and mm.group(1) in ("WARN", "ERROR"):
                ev.append((float(mm.group(2)), nodo, mm.group(4)))
    return sorted(ev)


def analiza(cond, mundo, banco, trabajo, mundos={}):
    m = mundos.setdefault(mundo, Mundo(mundo)); a, b = PASO[cond]; out = []
    ev = lee_logs(os.path.join(banco, "log", trabajo))
    for l in open(os.path.join(banco, "corridas", trabajo + ".jsonl")):
        r = json.loads(l); s = r["sorteo"]; rec = dict(cond=cond, trial_id=r["trial_id"], estado=r.get("estado"), banco=os.path.basename(banco))
        if r.get("estado") in (None, "SIN_AJUSTE", "SIN_TELE", "SIN_SERVIDOR", "RECHAZADO", "SALIDA_INFACTIBLE"):
            rec["sistema"] = True; out.append(rec); continue
        tr = json.load(open(os.path.join(banco, "corridas", trabajo + ".trazas", r["trial_id"] + ".json")))
        t0, tf = r["t0_pared"], r["t_fin_pared"]
        V = [v for v in tr["verdad"] if t0 - 0.05 <= v[0] <= tf]
        x0, y0, yaw0 = V[0][1:4]
        t_mov = next((round(v[0] - t0, 2) for v in V if math.hypot(v[1] - x0, v[2] - y0) > 0.02 or abs((v[3] - yaw0 + 180) % 360 - 180) > 2), None)
        cmd = [c for c in tr["cmd"] if r["t_envio"] <= c[0] <= tf]
        t_cmd = next((round(c[0] - t0, 2) for c in cmd if abs(c[1]) > 0.01 or abs(c[2]) > 0.02), None)
        t_puerta = next((round(v[0] - t0, 2) for v in V if s_min_huella(v[1], v[2], v[3]) >= 0.30), None)
        t_paso = None
        for i in range(1, len(V)):
            if cruza_segmento(V[i - 1][1:3], V[i][1:3], a, b) and lado(V[i][1:3], a, b) < 0:
                t_paso = round(V[i][0] - t0, 2); break
        ch = next((v for v in V if v[4]), None)
        fin = r["fin_verdad"]; dB = math.hypot(fin[0] - B_XY[0], fin[1] - B_XY[1])
        detras = [v for v in V if v[2] < O[1] - 0.10]
        holg = min((m.holgura(v[1], v[2], v[3]) for v in detras[::2]), default=None)
        yaw_max = max(((v[3] + 180) % 360 - 180 for v in detras), default=None)
        W = [e for e in ev if r["t_envio"] - 0.2 <= e[0] <= tf + 0.2]
        ult = [e[2] for e in W if any(k in e[2] for k in ("No valid trajectories", "Failed to make progress", "failed to create plan", "Controller patience", "Aborting", "missed its desired rate"))]
        rec.update(sorteo={k: s[k] for k in ("err_d", "err_l", "err_th", "latencia_s", "k_v", "k_w", "retardo_s")},
                   ini_verdad=[round(V[0][1], 3), round(V[0][2], 3), round(V[0][3], 1)], ini_err_amcl=r.get("ini_err_amcl"),
                   t_s=r.get("t_s"), t_primer_mov=t_mov, t_primera_orden=t_cmd, cruza_puerta=t_puerta is not None, t_puerta=t_puerta,
                   pasa_paso=t_paso is not None, t_paso=t_paso, llega_B=(r.get("estado") == "SUCCEEDED" and dB <= 0.30), dist_fin_B=round(dB, 3),
                   choque=ch is not None, fin=[round(fin[0], 3), round(fin[1], 3), round(fin[2], 1)],
                   holgura_detras_cm=None if holg is None else round(100 * holg, 1), yaw_max_detras=None if yaw_max is None else round(yaw_max, 1),
                   mensajes_nav2=sorted(set(x[:60] for x in ult))[:6], n_ritmo_perdido=sum(1 for e in W if "missed its desired rate" in e[2]))
        if ch is not None:
            rec["choque_pose"] = [round(ch[1], 3), round(ch[2], 3), round(ch[3], 1)]; rec["choque_t"] = round(ch[0] - t0, 2)
            rec["choque_con"] = con_que(m, ch[1], ch[2], ch[3])
        # desenlace
        if ch is not None:
            rec["desenlace"] = "choca"
        elif rec["llega_B"]:
            rec["desenlace"] = "llega a B"
        elif not rec["cruza_puerta"]:
            rec["desenlace"] = "se para antes de cruzar la puerta"
        elif not rec["pasa_paso"]:
            rec["desenlace"] = "cruza y se para antes del paso"
        else:
            rec["desenlace"] = "pasa el paso y no llega a B"
        out.append(rec)
    return out


if __name__ == "__main__":
    todos = []
    for arg in sys.argv[2:]:
        cond, mundo, banco, trabajo = arg.split(":")
        todos += analiza(cond, mundo, banco, trabajo)
    with open(sys.argv[1], "w") as f:
        for r in todos:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("escrito %s · %d ensayos" % (sys.argv[1], len(todos)))
