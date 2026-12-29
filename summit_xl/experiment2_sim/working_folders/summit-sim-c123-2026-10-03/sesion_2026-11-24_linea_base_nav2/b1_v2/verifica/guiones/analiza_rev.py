#!/usr/bin/env python3
"""Revisor en contra de A1 (24-nov-2026) · análisis PROPIO desde la verdad. No importa huella_b1.py ni analiza_v2.py.

Por ensayo:
  · holgura exacta huella (sin padding, 0,722 x 0,613) contra los cuadrados ocupados del mundo: solape por ejes separadores;
    si no solapan, mínimo de distancias punto-segmento entre vértices de uno y aristas del otro (en 2D, para segmentos
    que no se cortan, el mínimo está en un extremo). Verdad interpolada a 10 subpasos. Celdas a < 0,60 m del centro.
  · paso de la huella: las 4 esquinas a y <= -4,575, tiempo desde t_envio.
  · llegada: SUCCEEDED, tiempo desde t_envio <= 45 s, verdad final a <= 0,30 m de B.
  · choque: /sim/choque en la traza o estado CHOQUE; solape propio aparte.
  · lateral y rumbo de verdad al cruzar el umbral (centro en y = -4,275), tiempo a B.
  · cat. 10: estados sin ensayo, hueco de verdad > 1 s, AMCL a > 0,15 m al empezar, literales de sistema en la ventana.
  · guardas: sincronía, cmd_vel_nav Hz (de «llegadas»), avisos «missed its desired rate» en la ventana.

  python3 analiza_rev.py MUNDO.yaml SALIDA.jsonl BANCO_DIR:TRABAJO [...]
"""
import glob, json, math, os, re, sys
import numpy as np, yaml
from PIL import Image

OX, OY = 1.7375, -4.275
HL, HW = 0.361, 0.3065
B_XY = (0.362, -6.076)
SUB = 10
RX = re.compile(r"^\[(\w+)\] \[(\d+\.\d+)\] \[([^\]]+)\]: (.*)")
LIT_SIS = ("Segmentation fault", "process has died", "terminate called", "Timed out while waiting for action server")


class MundoRev:
    def __init__(self, ruta):
        y = yaml.safe_load(open(ruta)); img = np.array(Image.open(os.path.join(os.path.dirname(ruta), y["image"])).convert("L"), dtype=float)
        p = img / 255.0 if y.get("negate", 0) else (255.0 - img) / 255.0
        occ = p > y["occupied_thresh"]
        H = img.shape[0]; r = float(y["resolution"]); ox, oy = y["origin"][:2]
        ii, jj = np.nonzero(occ)
        self.c = np.c_[ox + (jj + 0.5) * r, oy + (H - 1 - ii + 0.5) * r]
        self.h = r / 2; self.n = len(self.c)

    def holgura(self, x, y, yaw_deg, radio=0.60):
        C = self.c[np.hypot(self.c[:, 0] - x, self.c[:, 1] - y) < radio]
        if len(C) == 0:
            return 0.20
        h = self.h; a = math.radians(yaw_deg); ca, sa = math.cos(a), math.sin(a)
        u = np.array([ca, sa]); v = np.array([-sa, ca])
        R = np.array([[x, y]]) + np.array([[HL, HW], [HL, -HW], [-HL, -HW], [-HL, HW]]) @ np.vstack([u, v])
        # solape por ejes separadores: ejes x, y, u, v
        sep = np.zeros(len(C), bool)
        rx0, rx1 = R[:, 0].min(), R[:, 0].max(); ry0, ry1 = R[:, 1].min(), R[:, 1].max()
        sep |= (C[:, 0] + h < rx0) | (C[:, 0] - h > rx1) | (C[:, 1] + h < ry0) | (C[:, 1] - h > ry1)
        for ax, half in ((u, HL), (v, HW)):
            cc = (C - np.array([x, y])) @ ax; ext = h * (abs(ax[0]) + abs(ax[1]))
            sep |= (cc + ext < -half) | (cc - ext > half)
        if not sep.all():
            return 0.0
        # vértices de los cuadrados contra las aristas del rectángulo
        SV = np.concatenate([C + np.array([dx, dy]) for dx in (-h, h) for dy in (-h, h)])
        best = 1e9
        for k in range(4):
            A = R[k]; Bp = R[(k + 1) % 4]; best = min(best, punto_seg(SV, A, Bp).min())
        # vértices del rectángulo contra las aristas de los cuadrados
        for e in R:
            for (dxa, dya, dxb, dyb) in ((-h, -h, h, -h), (h, -h, h, h), (h, h, -h, h), (-h, h, -h, -h)):
                A = C + np.array([dxa, dya]); Bq = C + np.array([dxb, dyb])
                best = min(best, punto_seg_v(e, A, Bq).min())
        return float(best)


def punto_seg(P, A, B):
    d = B - A; t = np.clip(((P - A) @ d) / (d @ d), 0, 1); Q = A + t[:, None] * d
    return np.hypot(P[:, 0] - Q[:, 0], P[:, 1] - Q[:, 1])


def punto_seg_v(p, A, B):
    d = B - A; t = np.clip(np.einsum("ij,ij->i", p - A, d) / np.einsum("ij,ij->i", d, d), 0, 1); Q = A + t[:, None] * d
    return np.hypot(p[0] - Q[:, 0], p[1] - Q[:, 1])


def esquinas_ymax(x, y, yaw_deg):
    a = math.radians(yaw_deg); ca, sa = math.cos(a), math.sin(a)
    return max(y + px * sa + py * ca for px, py in ((HL, HW), (HL, -HW), (-HL, -HW), (-HL, HW)))


def interp(V):
    out = []
    for i in range(len(V) - 1):
        a, b = V[i], V[i + 1]; dyaw = (b[3] - a[3] + 180) % 360 - 180
        for k in range(SUB):
            s = k / SUB; out.append((a[0] + s * (b[0] - a[0]), a[1] + s * (b[1] - a[1]), a[2] + s * (b[2] - a[2]), a[3] + s * dyaw))
    if V:
        out.append(tuple(V[-1][:4]))
    return out


def logs(d):
    ev = []
    for f in glob.glob(d + "/*.log"):
        for l in open(f, errors="replace"):
            m = RX.match(l)
            if m:
                ev.append((float(m.group(2)), os.path.basename(f), m.group(4)))
    return ev


def main():
    M = MundoRev(sys.argv[1]); out = sys.argv[2]; res = []
    for arg in sys.argv[3:]:
        banco, trab = arg.split(":"); C = os.path.join(banco, "corridas")
        ev = logs(os.path.join(banco, "log", trab))
        for l in open(os.path.join(C, trab + ".jsonl")):
            r = json.loads(l); s = r["sorteo"]; est = r.get("estado")
            o = dict(trial_id=r["trial_id"], banco=os.path.basename(banco), trabajo=trab, k=s["rep"], semilla=s["semilla"],
                     semilla_sim=s["semilla_sim"], k_v=s["k_v"], estado=est, excluido=False)
            if est in ("SALIDA_INFACTIBLE", "SIN_AJUSTE", "SIN_TELE", "SIN_SERVIDOR", "RECHAZADO") or est is None:
                o.update(excluido=True, motivo="estado %s" % est); res.append(o); continue
            tr = json.load(open(os.path.join(C, trab + ".trazas", r["trial_id"] + ".json")))
            te = r["t_envio"]; tf = r["t_fin_pared"]
            V = [v for v in tr["verdad"] if v[0] >= te - 0.05]
            P = interp(V)
            hol = min((M.holgura(p[1], p[2], p[3]) for p in P), default=9.0)
            t_pasa = next((round(p[0] - te, 2) for p in P if esquinas_ymax(p[1], p[2], p[3]) <= OY - 0.30), None)
            # cruce del umbral por el centro
            lat = rumbo = t_umb = None
            for a, b in zip(V, V[1:]):
                if a[2] > OY >= b[2]:
                    f = (a[2] - OY) / (a[2] - b[2]); lat = a[1] + f * (b[1] - a[1]) - OX
                    rumbo = ((a[3] + f * ((b[3] - a[3] + 180) % 360 - 180)) + 90 + 180) % 360 - 180; t_umb = a[0] + f * (b[0] - a[0]) - te
                    break
            t_llega = round(r["t0_pared"] - te + r["t_s"], 2)
            fin = V[-1][1:3] if V else r["fin_verdad"][:2]
            dB = math.hypot(fin[0] - B_XY[0], fin[1] - B_XY[1]); dBh = math.hypot(r["fin_verdad"][0] - B_XY[0], r["fin_verdad"][1] - B_XY[1])
            choque = est == "CHOQUE" or any(v[4] for v in V)
            llega = est == "SUCCEEDED" and t_llega <= 45.0 and dBh <= 0.30
            hueco = max((b[0] - a[0] for a, b in zip(V, V[1:])), default=99.0)
            W = [e for e in ev if te - 0.2 <= e[0] <= tf + 0.2]
            sis = [e for e in W if any(x in e[2] for x in LIT_SIS)]
            c10 = bool(sis) or hueco > 1.0 or (r.get("ini_err_amcl") or 0) > 0.15
            ll = (tr.get("llegadas") or {}).get("cmd_nav") or []
            hz = (len(ll) - 1) / (ll[-1] - ll[0]) if len(ll) > 20 else None
            exito = (t_pasa is not None and t_pasa <= 30.0) and llega and not choque and hol >= 0.010
            o.update(holgura=round(hol, 4), t_pasa=t_pasa, t_llega=t_llega if est == "SUCCEEDED" else None, d_fin_B=round(dBh, 3),
                     d_fin_B_traza=round(dB, 3), choque=choque, solape=hol == 0.0, llega=llega, exito=bool(exito) and not c10,
                     lat_umbral_cm=None if lat is None else round(100 * lat, 2), rumbo_umbral=None if rumbo is None else round(rumbo, 2),
                     t_umbral=None if t_umb is None else round(t_umb, 2), hueco_verdad=round(hueco, 2), excluido=c10,
                     motivo=(sis[0][2][:80] if sis else ("hueco" if hueco > 1.0 else ("amcl" if c10 else None))),
                     sinc_ok=(r.get("sinc") or {}).get("ok"), cmd_hz=None if hz is None else round(hz, 2),
                     ritmo=sum(1 for e in W if "missed its desired rate" in e[2]),
                     t_acepta=round(r["t0_pared"] - te, 3), n_verdad=len(V),
                     ultimo_error=next((e[2][:90] for e in reversed(W) if any(x in e[2] for x in ("Failed to make progress", "No valid trajectories", "failed to create plan", "Controller patience"))), None))
            res.append(o)
    with open(out, "w") as f:
        for o in res:
            f.write(json.dumps(o, ensure_ascii=False) + "\n")
    print("escrito %s · %d · celdas del mundo %d" % (out, len(res), M.n))


if __name__ == "__main__":
    main()
