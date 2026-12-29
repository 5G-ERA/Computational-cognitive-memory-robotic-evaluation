#!/usr/bin/env python3
"""Revisor B1 v4 (25-nov-2026) · análisis PROPIO del desenlace v3, sin importar analiza_v3.py ni huella_b1.py.

Lee las corridas (una línea JSON por ensayo), sus trazas y, si existen, los registros de Nav2 del trabajo. Implementa
desde el texto de CRITERIOS_V3 §1–§2 (no desde el código):
  · mundo: png + yaml (resolución, origen, occupied_thresh, negate 0), celda ocupada si (255 − v)/255 > umbral;
  · huella 0,722 × 0,613 m sin padding, eje largo en el rumbo, centrada en la pose de la verdad;
  · holgura = distancia exacta huella–cuadrado de cada celda ocupada, por otra vía que huella_b1.py: solape por ejes
    separadores (SAT) y, si no hay solape, mínimo de vértice–segmento en los dos sentidos (exacto para convexos);
  · poses: verdad a 25 Hz con 4 subpasos lineales (rumbo por el camino corto) + la última;
  · cruce: (a) min_y ≤ y_E y max_y ≥ y_S, o (b) desde que min_y ≤ y_E hasta que max_y < y_S; antes/detrás fuera;
  · éxito seguro v3: huella pasada (max_y de las esquinas ≤ O_y − 0,30) a ≤ 30 s del envío, SUCCEEDED a ≤ 45 s y
    fin a ≤ 0,30 m de B, sin choque (estado CHOQUE o bandera de choque en la verdad), holgura del cruce ≥ 0,010 m
    (0,0 cuenta como baja; sin poses de cruce no hay holgura de cruce).
  python3 analiza_rev4.py MUNDO.yaml SALIDA.jsonl RUTA/corridas/TRABAJO.jsonl [...]
"""
import glob, json, math, os, re, sys
import numpy as np
from PIL import Image

OY = -4.275; OX = 1.7375
Y_E, Y_S = -4.090, -4.440
HL, HW = 0.361, 0.3065
B = (0.362, -6.076)
RX = re.compile(r"^\[(\w+)\] \[(\d+\.\d+)\] \[([^\]]+)\]: (.*)")


def lee_yaml(ruta):
    d = {}
    lineas = open(ruta).read().splitlines()
    for i, l in enumerate(lineas):
        if ":" in l and not l.startswith(" ") and not l.startswith("-"):
            k, v = l.split(":", 1); d[k.strip()] = v.strip()
    o = [float(l[1:].strip()) for l in lineas if l.startswith("- ")][:2]   # «- -3.16» → -3.16
    if not o:
        o = [float(x) for x in d["origin"].strip("[]").split(",")[:2]]
    return d, o


class MundoRev:
    def __init__(self, ruta):
        d, o = lee_yaml(ruta)
        assert d.get("negate", "0") == "0"
        res = float(d["resolution"]); thr = float(d["occupied_thresh"])
        img = np.asarray(Image.open(os.path.join(os.path.dirname(ruta), d["image"])).convert("L"), dtype=float)
        occ = (255.0 - img) / 255.0 > thr
        H = img.shape[0]
        fil, col = np.nonzero(occ)
        cx = o[0] + (col + 0.5) * res
        cy = o[1] + (H - 1 - fil + 0.5) * res          # la fila 0 de la imagen es la de arriba (y máxima)
        self.c = np.c_[cx, cy]; self.h = res / 2

    def holgura(self, x, y, yaw_g):
        C = self.c[np.hypot(self.c[:, 0] - x, self.c[:, 1] - y) < 0.85]
        if not len(C):
            return 9.0
        c, s = math.cos(math.radians(yaw_g)), math.sin(math.radians(yaw_g))
        ux, uy = np.array([c, s]), np.array([-s, c])
        P = np.array([x, y])
        R = np.array([P + a * HL * ux + b * HW * uy for a, b in ((1, 1), (1, -1), (-1, -1), (-1, 1))])   # 4 esquinas en orden
        h = self.h
        # solape por SAT: ejes ux, uy (huella) y ex, ey (celda)
        rel = C - P
        pu = rel @ ux; pv = rel @ uy
        ext_cu = h * (abs(c) + abs(s))                  # semiproyección del cuadrado en ux y en uy
        solape = (np.abs(pu) <= HL + ext_cu) & (np.abs(pv) <= HW + ext_cu)
        rx = np.abs(R[:, 0] - x).max(); ry = np.abs(R[:, 1] - y).max()
        solape &= (np.abs(rel[:, 0]) <= h + rx) & (np.abs(rel[:, 1]) <= h + ry)
        if solape.any():
            return 0.0
        # vértices de las celdas contra los 4 lados de la huella
        Vc = np.concatenate([C + np.array([dx, dy]) for dx in (-h, h) for dy in (-h, h)])
        dmin = 9.0
        for i in range(4):
            a, b = R[i], R[(i + 1) % 4]
            dmin = min(dmin, seg_dist(Vc, a, b).min())
        # esquinas de la huella contra los 4 lados de cada celda
        for e in R:
            for (dx0, dy0, dx1, dy1) in ((-h, -h, h, -h), (h, -h, h, h), (h, h, -h, h), (-h, h, -h, -h)):
                A = C + np.array([dx0, dy0]); Bq = C + np.array([dx1, dy1])
                dmin = min(dmin, seg_dist_pt(e, A, Bq).min())
        return float(dmin)


def seg_dist(Pts, a, b):
    ab = b - a; t = np.clip(((Pts - a) @ ab) / (ab @ ab), 0, 1)
    Q = a + t[:, None] * ab
    return np.hypot(Pts[:, 0] - Q[:, 0], Pts[:, 1] - Q[:, 1])


def seg_dist_pt(p, A, Bq):
    AB = Bq - A; t = np.clip(np.einsum("ij,ij->i", p - A, AB) / np.einsum("ij,ij->i", AB, AB), 0, 1)
    Q = A + t[:, None] * AB
    return np.hypot(p[0] - Q[:, 0], p[1] - Q[:, 1])


def esq_y(x, y, yaw_g):
    c, s = math.cos(math.radians(yaw_g)), math.sin(math.radians(yaw_g))
    ys = [y + a * HL * s + b * HW * c for a, b in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
    return min(ys), max(ys)


def poses(V):
    out = []
    for i in range(len(V) - 1):
        a, b = V[i], V[i + 1]; dy = ((b[3] - a[3]) + 540.0) % 360.0 - 180.0
        for k in range(4):
            u = k / 4.0; out.append((a[1] + u * (b[1] - a[1]), a[2] + u * (b[2] - a[2]), a[3] + u * dy))
    if V:
        out.append((V[-1][1], V[-1][2], V[-1][3]))
    return out


def zonas(P):
    mm = [esq_y(*p) for p in P]
    en = [lo <= Y_E and hi >= Y_S for lo, hi in mm]
    i0 = next((i for i, (lo, _) in enumerate(mm) if lo <= Y_E), None)
    if i0 is not None:
        i1 = next((i for i in range(i0 + 1, len(P)) if mm[i][1] < Y_S), len(P) - 1)
        for i in range(i0, i1 + 1):
            en[i] = True
    idx = [i for i, e in enumerate(en) if e]
    if not idx:
        return ["antes"] * len(P)
    return ["cruce" if en[i] or idx[0] <= i <= idx[-1] else ("antes" if i < idx[0] else "detras") for i in range(len(P))]


def ultimo_error(logdir, t1, t2):
    ult = ""
    for f in glob.glob(os.path.join(logdir, "*.log")):
        for l in open(f, errors="replace"):
            m = RX.match(l)
            if m and t1 - 0.2 <= float(m.group(2)) <= t2 + 0.2:
                txt = m.group(4)
                if any(x in txt for x in ("Failed to make progress", "No valid trajectories", "Controller patience exceeded",
                                          "failed to create plan", "failed to generate a valid path")):
                    ult = (float(m.group(2)), txt) if not ult or float(m.group(2)) >= ult[0] else ult
    return ult[1][:90] if ult else None


def analiza(M, ruta):
    C = os.path.dirname(ruta); trab = os.path.basename(ruta)[:-6]; banco = os.path.dirname(C)
    logdir = os.path.join(banco, "log", trab); out = []
    for p, l in enumerate(open(ruta)):
        r = json.loads(l); est = r.get("estado")
        rec = dict(trial_id=r["trial_id"], trabajo=trab, banco=os.path.basename(banco), puesto_real=p + 1,
                   k=r["sorteo"]["rep"], semilla=r["sorteo"]["semilla"], estado=est)
        if est in (None, "SIN_AJUSTE", "SIN_TELE", "SIN_SERVIDOR", "RECHAZADO", "SALIDA_INFACTIBLE"):
            rec.update(sistema=True, exito=None); out.append(rec); continue
        tr = json.load(open(os.path.join(C, trab + ".trazas", r["trial_id"] + ".json")))
        V = [v for v in tr["verdad"] if v[0] >= r["t_envio"] - 0.05]
        choque = est == "CHOQUE" or any(v[4] for v in V)
        t_pasa = next((round(v[0] - r["t_envio"], 2) for v in V if esq_y(v[1], v[2], v[3])[1] <= OY - 0.30), None)
        s_max = max((-(v[2] - OY) for v in V), default=None)
        P = poses(V); Z = zonas(P); H = [M.holgura(*q) for q in P]
        hz = {z: min((h for h, zz in zip(H, Z) if zz == z), default=None) for z in ("antes", "cruce", "detras")}
        fin = r["fin_verdad"]; dB = math.hypot(fin[0] - B[0], fin[1] - B[1])
        llega = est == "SUCCEEDED" and r["t_s"] <= 45.0 and dB <= 0.30
        hueco = max((V[i + 1][0] - V[i][0] for i in range(len(V) - 1)), default=99)
        cruce_bajo = hz["cruce"] is not None and hz["cruce"] < 0.010
        exito = t_pasa is not None and t_pasa <= 30.0 and llega and not choque and not cruce_bajo
        i_min = int(np.argmin(H)) if H else None
        rec.update(sistema=hueco > 1.0 or (r.get("ini_err_amcl") or 0) > 0.15, exito=bool(exito), choque=choque,
                   t_pasa=t_pasa, llega=llega, dB=round(dB, 3), t_s=r["t_s"], s_max=round(s_max, 3) if s_max is not None else None,
                   h_cruce=None if hz["cruce"] is None else round(hz["cruce"], 4),
                   h_antes=None if hz["antes"] is None else round(hz["antes"], 4),
                   h_detras=None if hz["detras"] is None else round(hz["detras"], 4),
                   h_todo=round(min(H), 4) if H else None, ceros=sum(1 for h in H if h == 0.0),
                   pose_hmin=[round(v, 3) for v in P[i_min]] if H else None, zona_hmin=Z[i_min] if H else None,
                   err_amcl_ini=r.get("ini_err_amcl"), sinc_ok=(r.get("sinc") or {}).get("ok"), hueco=round(hueco, 2),
                   ultimo_error=ultimo_error(logdir, r["t_envio"], r["t_fin_pared"]) if os.path.isdir(logdir) else "sin_logs",
                   n_cmdnav=len((tr.get("llegadas") or {}).get("cmd_nav", [])))
        ll = (tr.get("llegadas") or {}).get("cmd_nav", [])
        if len(ll) > 2:
            dt = np.diff(ll); rec["hz_cmdnav_med"] = round(float(1.0 / np.median(dt)), 2)
        out.append(rec)
    return out


if __name__ == "__main__":
    M = MundoRev(sys.argv[1]); todos = []
    for ruta in sys.argv[3:]:
        todos += analiza(M, ruta)
    with open(sys.argv[2], "w") as f:
        for r in todos:
            f.write(json.dumps(r) + "\n")
    print("%d ensayos · éxitos %d · choques %d" % (len(todos), sum(1 for r in todos if r.get("exito")), sum(1 for r in todos if r.get("choque"))))
