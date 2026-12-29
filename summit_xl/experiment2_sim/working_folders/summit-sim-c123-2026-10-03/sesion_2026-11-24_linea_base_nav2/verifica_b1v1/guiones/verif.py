#!/usr/bin/env python3
"""verifica-b1v1 (24-nov-2026): etiqueta propia de «éxito seguro» desde la VERDAD del simulador, sin usar analiza_b1.py
ni huella_b1.py. Holgura: muestreo del borde de la huella (paso 5 mm para buscar, 1 mm e interpolación x4 para afinar)
contra los cuadrados de 2,5 cm de las celdas ocupadas (distancia punto-cuadrado), y solape por centro de celda dentro
de la huella o esquina de huella dentro de una celda.

  python3 verif.py SALIDA.jsonl DIR_CORRIDAS_O_BANCO:TRABAJO ...   (BANCO = carpeta con corridas/ y log/)
"""
import glob, json, math, os, re, sys
import numpy as np
from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
MUNDO = os.path.join(AQUI, "..", "mundo", "mapa_25mm_vano.png")
RES, OX, OY = 0.025, -3.16, -8.69
HL, HW = 0.361, 0.3065
Y_UMBRAL = -4.275; Y_PASA = Y_UMBRAL - 0.30
B = (0.362, -6.076)

img = np.array(Image.open(MUNDO).convert("L"), dtype=float)
occ = np.flipud((255.0 - img) / 255.0 > 0.65)
ii, jj = np.nonzero(occ)
CEL = np.c_[OX + (jj + 0.5) * RES, OY + (ii + 0.5) * RES]
CEL = CEL[(CEL[:, 0] > -1.5) & (CEL[:, 0] < 4.0) & (CEL[:, 1] > -8.0) & (CEL[:, 1] < -2.0)]
H = RES / 2


def borde(paso):
    pts = []
    for (a, b) in [((HL, -HW), (HL, HW)), ((HL, HW), (-HL, HW)), ((-HL, HW), (-HL, -HW)), ((-HL, -HW), (HL, -HW))]:
        n = max(2, int(math.hypot(b[0] - a[0], b[1] - a[1]) / paso) + 1)
        u = np.linspace(0, 1, n)[:, None]
        pts.append(np.array(a) + u * (np.array(b) - np.array(a)))
    return np.vstack(pts)


BORDE5, BORDE1 = borde(0.005), borde(0.001)


def holg(x, y, yaw_deg, bd):
    c, s = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
    near = CEL[np.hypot(CEL[:, 0] - x, CEL[:, 1] - y) < 0.9]
    if len(near) == 0:
        return 9.0
    # centro de celda dentro de la huella -> solape
    dx, dy = near[:, 0] - x, near[:, 1] - y
    lx, ly = dx * c + dy * s, -dx * s + dy * c
    if np.any((np.abs(lx) <= HL) & (np.abs(ly) <= HW)):
        return 0.0
    P = np.c_[x + bd[:, 0] * c - bd[:, 1] * s, y + bd[:, 0] * s + bd[:, 1] * c]
    ax = np.abs(P[:, None, 0] - near[None, :, 0]) - H
    ay = np.abs(P[:, None, 1] - near[None, :, 1]) - H
    d = np.hypot(np.maximum(ax, 0), np.maximum(ay, 0))
    return float(d.min())


def esquinas_ymax(x, y, yaw_deg):
    c, s = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
    return max(y + ex * s + ey * c for ex, ey in [(HL, -HW), (HL, HW), (-HL, HW), (-HL, -HW)])


def holg_traza(V):
    if not V:
        return 9.0
    gruesa = [holg(v[1], v[2], v[3], BORDE5) for v in V]
    i0 = int(np.argmin(gruesa)); best = min(gruesa)
    if best == 0.0:
        return 0.0
    # afinar en los 3 mínimos locales más bajos
    orden = np.argsort(gruesa)[:6]
    for i in set(int(k) for k in orden) | {i0}:
        for j in range(max(0, i - 2), min(len(V) - 1, i + 2)):
            a, b = V[j], V[j + 1]; dyaw = (b[3] - a[3] + 180) % 360 - 180
            for k in range(5):
                u = k / 4
                best = min(best, holg(a[1] + u * (b[1] - a[1]), a[2] + u * (b[2] - a[2]), a[3] + u * dyaw, BORDE1))
    return best


RX = re.compile(r"^\[(\w+)\] \[(\d+\.\d+)\] \[([^\]]+)\]: (.*)")
SIS = ("Segmentation fault", "process has died", "terminate called", "Timed out while waiting for action server")


def logs(dirlog):
    ev = []
    for f in glob.glob(dirlog + "/*.log"):
        for l in open(f, errors="replace"):
            m = RX.match(l)
            if m and any(s in m.group(4) for s in SIS):
                ev.append(float(m.group(2)))
    return ev


def main():
    out = sys.argv[1]; res = []
    for arg in sys.argv[2:]:
        banco, trab = arg.split(":")
        C = os.path.join(banco, "corridas"); ev = logs(os.path.join(banco, "log", trab))
        for l in open(os.path.join(C, trab + ".jsonl")):
            r = json.loads(l); s = r["sorteo"]; est = r.get("estado")
            o = dict(trial_id=r["trial_id"], d=s["d"], l=s["l"], th=s["th"], estado=est, semilla=s["semilla"])
            if est not in ("SUCCEEDED", "ABORTED", "CANCELED", "CHOQUE", "TIEMPO"):
                o.update(excluido=True, motivo=est); res.append(o); continue
            sis = any(r["t_envio"] - 0.2 <= t <= r["t_fin_pared"] + 0.2 for t in ev)
            tr = json.load(open(os.path.join(C, trab + ".trazas", r["trial_id"] + ".json")))
            V = [v for v in tr["verdad"] if v[0] >= r["t_envio"]]
            t_pasa = next((v[0] - r["t_envio"] for v in V if esquinas_ymax(v[1], v[2], v[3]) <= Y_PASA), None)
            choque = est == "CHOQUE" or any(v[4] for v in V)
            dB = math.hypot(r["fin_verdad"][0] - B[0], r["fin_verdad"][1] - B[1])
            h = holg_traza(V)
            exito = (t_pasa is not None and t_pasa <= 30.0 and est == "SUCCEEDED" and r["t_s"] <= 45.0 and dB <= 0.30
                     and not choque and h >= 0.010)
            o.update(t_pasa=None if t_pasa is None else round(t_pasa, 2), choque=choque, dB=round(dB, 3), holgura=round(h, 4),
                     exito=bool(exito), sistema=sis and not exito, excluido=bool(sis and not exito),
                     ini_err_amcl=r.get("ini_err_amcl"), sorteo={k: s[k] for k in ("err_d", "err_l", "err_th", "latencia_s", "k_v", "k_w", "retardo_s")})
            res.append(o)
    with open(out, "w") as f:
        for o in res:
            f.write(json.dumps(o) + "\n")
    print("escrito", out, len(res))


if __name__ == "__main__":
    main()
