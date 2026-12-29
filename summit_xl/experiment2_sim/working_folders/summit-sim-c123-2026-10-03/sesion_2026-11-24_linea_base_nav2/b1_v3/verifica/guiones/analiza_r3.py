#!/usr/bin/env python3
"""Revisor v3 en contra de A1 (24-nov-2026) · análisis PROPIO desde la verdad. No importa huella_b1.py ni analiza_v3.py.

Base: b1_v2/verifica/guiones/analiza_rev.py (holgura por ejes separadores + distancias punto-segmento, 10 subpasos).
Añade, según verifica/CRITERIOS_REVISOR.md §2:
  · zonas re-implementadas desde el TEXTO de CRITERIOS_V3 §1 (y_E = -4,090, y_S = -4,440; (a) huella en la banda,
    (b) desde que el frente alcanza y_E hasta que la parte de atrás sale por y_S; unión; antes / cruce / detrás);
  · holgura mínima por zona, con la pose del mínimo (s, l, θ) y la CELDA más cercana en esa pose;
  · profundidad de solape (cuánto entra lo ocupado en la huella) si la holgura es 0;
  · el detector de choque del simulador re-ejecutado sobre las poses interpoladas (copia del método de
    sim2d.huella_toca: 40 puntos por lado, 160 en el perímetro, celda ocupada sí/no);
  · éxito v3 propio (huella pasada ≤ 30 s desde t_envio, llega a B ≤ 45 s y ≤ 0,30 m, sin choque, holgura del cruce
    ≥ 1 cm) y, aparte, «choque del revisor» = choque o solape en cualquier zona.

  python3 analiza_r3.py MUNDO.yaml SALIDA.jsonl BANCO_DIR:TRABAJO [...]
"""
import glob, json, math, os, re, sys
import numpy as np, yaml
from PIL import Image

OX, OY = 1.7375, -4.275
HL, HW = 0.361, 0.3065
B_XY = (0.362, -6.076)
Y_E, Y_S = -4.090, -4.440
SUB = 10
RX = re.compile(r"^\[(\w+)\] \[(\d+\.\d+)\] \[([^\]]+)\]: (.*)")
LIT_SIS = ("Segmentation fault", "process has died", "terminate called", "Timed out while waiting for action server")
LOC = np.array([[HL, HW], [HL, -HW], [-HL, -HW], [-HL, HW]])


def rect(x, y, yaw_deg):
    a = math.radians(yaw_deg); ca, sa = math.cos(a), math.sin(a)
    return np.c_[x + LOC[:, 0] * ca - LOC[:, 1] * sa, y + LOC[:, 0] * sa + LOC[:, 1] * ca]


def punto_seg(P, A, B):
    d = B - A; t = np.clip(((P - A) @ d) / (d @ d), 0, 1); Q = A + t[:, None] * d
    return np.hypot(P[:, 0] - Q[:, 0], P[:, 1] - Q[:, 1])


class Mundo:
    def __init__(self, ruta):
        y = yaml.safe_load(open(ruta)); img = np.array(Image.open(os.path.join(os.path.dirname(ruta), y["image"])).convert("L"), dtype=float)
        p = img / 255.0 if y.get("negate", 0) else (255.0 - img) / 255.0
        occ = p > y["occupied_thresh"]
        H = img.shape[0]; r = float(y["resolution"]); ox, oy = y["origin"][:2]
        ii, jj = np.nonzero(occ)
        self.c = np.c_[ox + (jj + 0.5) * r, oy + (H - 1 - ii + 0.5) * r]
        self.h = r / 2; self.r = r; self.ox, self.oy = ox, oy
        self.solido = np.flipud(occ)            # como sim2d: fila 0 = y del origen
        self.alto, self.ancho = self.solido.shape

    def por_celda(self, x, y, yaw_deg, radio=0.60):
        """Distancia de la huella a cada celda cercana (0 si solapa) y profundidad de solape por celda."""
        sel = np.hypot(self.c[:, 0] - x, self.c[:, 1] - y) < radio
        C = self.c[sel]
        if len(C) == 0:
            return C, np.zeros(0), np.zeros(0)
        h = self.h; a = math.radians(yaw_deg); u = np.array([math.cos(a), math.sin(a)]); v = np.array([-u[1], u[0]])
        R = rect(x, y, yaw_deg)
        # solape por ejes separadores (ejes x, y, u, v)
        sep = (C[:, 0] + h < R[:, 0].min()) | (C[:, 0] - h > R[:, 0].max()) | (C[:, 1] + h < R[:, 1].min()) | (C[:, 1] - h > R[:, 1].max())
        for ax, half in ((u, HL), (v, HW)):
            cc = (C - np.array([x, y])) @ ax; ext = h * (abs(ax[0]) + abs(ax[1]))
            sep |= (cc + ext < -half) | (cc - ext > half)
        n = len(C); D = np.full(n, 1e9)
        SQ = [np.array([dx, dy]) for dx, dy in ((-h, -h), (h, -h), (h, h), (-h, h))]
        for k in range(4):                      # vértices de los cuadrados contra las aristas del rectángulo
            A = R[k]; Bp = R[(k + 1) % 4]
            for s in SQ:
                D = np.minimum(D, punto_seg(C + s, A, Bp))
        for e in R:                             # vértices del rectángulo contra las aristas de los cuadrados
            for k in range(4):
                A = C + SQ[k]; Bq = C + SQ[(k + 1) % 4]; d = Bq - A
                t = np.clip(np.einsum("ij,ij->i", e - A, d) / np.einsum("ij,ij->i", d, d), 0, 1); Q = A + t[:, None] * d
                D = np.minimum(D, np.hypot(e[0] - Q[:, 0], e[1] - Q[:, 1]))
        D[~sep] = 0.0
        # profundidad: lo que entran los vértices de las celdas en la huella, o las esquinas de la huella en las celdas
        prof = np.zeros(n)
        if (~sep).any():
            Ci = C[~sep]; pi = np.zeros(len(Ci))
            for s in SQ:
                P = Ci + s - np.array([x, y]); lx = P @ u; ly = P @ v
                pi = np.maximum(pi, np.minimum(HL - np.abs(lx), HW - np.abs(ly)))
            for e in R:
                pi = np.maximum(pi, np.minimum(h - np.abs(e[0] - Ci[:, 0]), h - np.abs(e[1] - Ci[:, 1])))
            prof[~sep] = np.maximum(pi, 0)
        return C, D, prof

    def detector_sim(self, x, y, yaw_deg):
        """sim2d.huella_toca: 40 puntos por lado (linspace 0..1), celda ocupada del mundo sí/no (fuera del mapa = sí)."""
        pts = []
        for k in range(4):
            (ax, ay), (bx, by) = [(0.361, -0.3065), (0.361, 0.3065), (-0.361, 0.3065), (-0.361, -0.3065)][k], \
                                 [(0.361, -0.3065), (0.361, 0.3065), (-0.361, 0.3065), (-0.361, -0.3065)][(k + 1) % 4]
            for s in np.linspace(0, 1, 40):
                pts.append((ax + s * (bx - ax), ay + s * (by - ay)))
        pts = np.array(pts); a = math.radians(yaw_deg); c, s_ = math.cos(a), math.sin(a)
        wx = x + pts[:, 0] * c - pts[:, 1] * s_; wy = y + pts[:, 0] * s_ + pts[:, 1] * c
        ii = ((wy - self.oy) / self.r).astype(int); jj = ((wx - self.ox) / self.r).astype(int)
        dentro = (ii >= 0) & (ii < self.alto) & (jj >= 0) & (jj < self.ancho)
        r = np.ones(len(ii), bool); r[dentro] = self.solido[ii[dentro], jj[dentro]]
        return bool(r.any())


def interp(V):
    out = []
    for i in range(len(V) - 1):
        a, b = V[i], V[i + 1]; dyaw = (b[3] - a[3] + 180) % 360 - 180
        for k in range(SUB):
            s = k / SUB; out.append((a[0] + s * (b[0] - a[0]), a[1] + s * (b[1] - a[1]), a[2] + s * (b[2] - a[2]), a[3] + s * dyaw))
    if V:
        out.append(tuple(V[-1][:4]))
    return out


def zonas(P):
    """CRITERIOS_V3 §1, escrito de nuevo desde el texto."""
    ys = [rect(p[1], p[2], p[3])[:, 1] for p in P]
    lo = [float(v.min()) for v in ys]; hi = [float(v.max()) for v in ys]
    en = [lo[i] <= Y_E and hi[i] >= Y_S for i in range(len(P))]          # (a) alguna parte entre las caras
    i0 = next((i for i in range(len(P)) if lo[i] <= Y_E), None)            # (b) frente alcanza y_E …
    if i0 is not None:
        i1 = next((i for i in range(i0 + 1, len(P)) if hi[i] < Y_S), len(P) - 1)   # … hasta que la de atrás sale por y_S
        for i in range(i0, i1 + 1):
            en[i] = True
    idx = [i for i, b in enumerate(en) if b]
    if not idx:
        return ["antes"] * len(P)
    a, z = idx[0], idx[-1]
    return ["antes" if i < a else ("detras" if i > z else "cruce") for i in range(len(P))]


def logs(d):
    ev = []
    for f in glob.glob(d + "/*.log"):
        for l in open(f, errors="replace"):
            m = RX.match(l)
            if m:
                ev.append((float(m.group(2)), os.path.basename(f), m.group(4)))
    return ev


def pose_puerta(p):
    return round(-(p[2] - OY), 3), round(p[1] - OX, 3), round(((p[3] + 90 + 180) % 360) - 180, 1)


def main():
    M = Mundo(sys.argv[1]); out = sys.argv[2]; res = []
    for arg in sys.argv[3:]:
        banco, trab = arg.split(":"); C = os.path.join(banco, "corridas")
        ev = logs(os.path.join(banco, "log", trab))
        for l in open(os.path.join(C, trab + ".jsonl")):
            r = json.loads(l); s = r["sorteo"]; est = r.get("estado")
            o = dict(trial_id=r["trial_id"], banco=os.path.basename(banco), trabajo=trab, k=s["rep"], semilla=s["semilla"],
                     d=s.get("d"), l=s.get("l"), th=s.get("th"), k_v=s["k_v"], estado=est, excluido=False)
            if est in ("SALIDA_INFACTIBLE", "SIN_AJUSTE", "SIN_TELE", "SIN_SERVIDOR", "RECHAZADO") or est is None:
                o.update(excluido=True, motivo="estado %s" % est); res.append(o); continue
            tr = json.load(open(os.path.join(C, trab + ".trazas", r["trial_id"] + ".json")))
            te = r["t_envio"]; tf = r["t_fin_pared"]
            V = [v for v in tr["verdad"] if v[0] >= te - 0.05]
            P = interp(V); Z = zonas(P)
            zmin = {z: (9.0, None, None, 0.0) for z in ("antes", "cruce", "detras")}; det_sim = []; prof_max = 0.0
            for p, z in zip(P, Z):
                Cc, D, prof = M.por_celda(p[1], p[2], p[3])
                if len(D) == 0:
                    continue
                i = int(np.argmin(D)); h = float(D[i]); pm = float(prof.max()) if len(prof) else 0.0
                if h < zmin[z][0] or (h == 0.0 and pm > zmin[z][3]):
                    zmin[z] = (h, p, (round(float(Cc[i, 0]), 4), round(float(Cc[i, 1]), 4)), pm)
                prof_max = max(prof_max, pm)
                if h < 0.03 and M.detector_sim(p[1], p[2], p[3]):
                    det_sim.append((round(p[0] - te, 2), z))
            hol = {z: (None if zmin[z][1] is None else round(zmin[z][0], 5)) for z in zmin}
            sitio = {z: (None if zmin[z][1] is None else dict(t=round(zmin[z][1][0] - te, 2), s_l_th=pose_puerta(zmin[z][1]), celda=zmin[z][2],
                                                           prof_cm=round(100 * zmin[z][3], 3))) for z in zmin}
            hol_todo = min([v for v in hol.values() if v is not None], default=9.0)
            t_pasa = next((round(p[0] - te, 2) for p in P if rect(p[1], p[2], p[3])[:, 1].max() <= OY - 0.30), None)
            lat = rumbo = None
            for a, b in zip(V, V[1:]):
                if a[2] > OY >= b[2]:
                    f = (a[2] - OY) / (a[2] - b[2]); lat = a[1] + f * (b[1] - a[1]) - OX
                    rumbo = ((a[3] + f * ((b[3] - a[3] + 180) % 360 - 180)) + 90 + 180) % 360 - 180
                    break
            t_llega = round(r["t0_pared"] - te + r["t_s"], 2)
            dBh = math.hypot(r["fin_verdad"][0] - B_XY[0], r["fin_verdad"][1] - B_XY[1])
            choque = est == "CHOQUE" or any(v[4] for v in V)
            solape = hol_todo == 0.0
            llega = est == "SUCCEEDED" and t_llega <= 45.0 and dBh <= 0.30
            hueco = max((b[0] - a[0] for a, b in zip(V, V[1:])), default=99.0)
            W = [e for e in ev if te - 0.2 <= e[0] <= tf + 0.2]
            sis = [e for e in W if any(x in e[2] for x in LIT_SIS)]
            c10 = bool(sis) or hueco > 1.0 or (r.get("ini_err_amcl") or 0) > 0.15
            ll = (tr.get("llegadas") or {}).get("cmd_nav") or []
            hz = (len(ll) - 1) / (ll[-1] - ll[0]) if len(ll) > 20 else None
            bajo_cruce = hol["cruce"] is not None and hol["cruce"] < 0.010
            exito = (t_pasa is not None and t_pasa <= 30.0) and llega and not choque and not bajo_cruce and not c10
            o.update(holgura_cruce=hol["cruce"], holgura_antes=hol["antes"], holgura_detras=hol["detras"], holgura_todo=round(hol_todo, 5),
                     sitio=sitio, prof_max_cm=round(100 * prof_max, 3), detector_sim_toca=det_sim[:5], n_detector_sim=len(det_sim),
                     t_pasa=t_pasa, t_llega=t_llega if est == "SUCCEEDED" else None, d_fin_B=round(dBh, 3), choque=choque, solape=solape,
                     choque_revisor=choque or solape, llega=llega, exito_v3=bool(exito), bajo_cruce=bajo_cruce,
                     lat_umbral_cm=None if lat is None else round(100 * lat, 2), rumbo_umbral=None if rumbo is None else round(rumbo, 2),
                     hueco_verdad=round(hueco, 2), excluido=c10,
                     motivo=(sis[0][2][:80] if sis else ("hueco" if hueco > 1.0 else ("amcl" if c10 else None))),
                     sinc_ok=(r.get("sinc") or {}).get("ok"), cmd_hz=None if hz is None else round(hz, 2), n_verdad=len(V),
                     n_zonas={z: Z.count(z) for z in ("antes", "cruce", "detras")},
                     ultimo_error=next((e[2][:90] for e in reversed(W) if any(x in e[2] for x in ("Failed to make progress", "No valid trajectories", "failed to create plan", "Controller patience"))), None))
            res.append(o)
    with open(out, "w") as f:
        for o in res:
            f.write(json.dumps(o, ensure_ascii=False) + "\n")
    print("escrito %s · %d ensayos · celdas del mundo %d" % (out, len(res), len(M.c)))


if __name__ == "__main__":
    main()
