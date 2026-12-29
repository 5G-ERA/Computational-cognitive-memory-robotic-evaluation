#!/usr/bin/env python3
"""Análisis PROPIO del revisor «verifica-B» (24-nov-2026) sobre *.mio.csv (registro.py). No usa ana.py ni celda.py salvo
para leer del .jsonl la etiqueta de salida de cada intento (orden de los intentos).
  python3 analiza_v.py MUNDO.yaml celda.mio.csv celda.jsonl [...pares]
Un intento = un id de objetivo de /robot/navigate_to_pose. Holgura = distancia geométrica de la huella (0,722 x 0,613 m, sin
padding) a las celdas ocupadas del MUNDO (el mapa contra el que choca el simulador), calculada aquí.
paso = primer instante con las 4 esquinas en y <= -4,575 (plano -4,275 menos 0,30)."""
import sys, json, math, csv, os
import numpy as np, yaml
from PIL import Image

HX, HY = 0.361, 0.3065; PLANO_Y = -4.275; B = (0.362, -6.076)
y = yaml.safe_load(open(sys.argv[1]))
img = np.array(Image.open(os.path.join(os.path.dirname(sys.argv[1]), y["image"])).convert("L"), dtype=np.float32)
occ = np.flipud((255.0 - img) / 255.0 > y.get("occupied_thresh", 0.65)); res = float(y["resolution"]); ox, oy = y["origin"][:2]
ii, jj = np.nonzero(occ); cx0 = ox + jj * res; cy0 = oy + ii * res      # esquina inferior izquierda de cada celda ocupada
m = (cx0 > -1.5) & (cx0 < 4.5) & (cy0 > -8.0) & (cy0 < -2.0); cx0, cy0 = cx0[m], cy0[m]
ESQ = np.array([(HX, -HY), (HX, HY), (-HX, HY), (-HX, -HY)])


def esquinas(x, yy, yawd):
    c, s = math.cos(math.radians(yawd)), math.sin(math.radians(yawd))
    return np.c_[x + ESQ[:, 0] * c - ESQ[:, 1] * s, yy + ESQ[:, 0] * s + ESQ[:, 1] * c]


def holgura(x, yy, yawd):
    k = (np.abs(cx0 - x) < 0.8) & (np.abs(cy0 - yy) < 0.8)
    if not k.any():
        return 9.0
    ax, ay = cx0[k], cy0[k]; c, s = math.cos(math.radians(yawd)), math.sin(math.radians(yawd)); d = 9.0
    for dx, dy in ((0, 0), (res, 0), (0, res), (res, res)):      # esquinas de celda contra el rectángulo
        px, py = ax + dx - x, ay + dy - yy; lx = px * c + py * s; ly = -px * s + py * c
        d = min(d, float(np.hypot(np.maximum(np.abs(lx) - HX, 0), np.maximum(np.abs(ly) - HY, 0)).min()))
    for wx, wy in esquinas(x, yy, yawd):                         # esquinas del rectángulo contra las celdas
        d = min(d, float(np.hypot(np.maximum(np.maximum(ax - wx, wx - ax - res), 0), np.maximum(np.maximum(ay - wy, wy - ay - res), 0)).min()))
    return d


todo = []
for f_csv, f_js in zip(sys.argv[2::2], sys.argv[3::2]):
    js = [json.loads(l) for l in open(f_js)] if os.path.exists(f_js) else []
    filas = list(csv.DictReader(open(f_csv))); gids = []
    for r in filas:
        if r["gid"] and r["gid"] not in gids and r["estado"] in ("1", "2"):
            gids.append(r["gid"])
    for n, g in enumerate(gids):
        i0 = next(i for i, r in enumerate(filas) if r["gid"] == g)
        seg = []; fin_t = None; est = 0
        for r in filas[i0:]:
            if r["gid"] != g:
                break
            t = float(r["t"]); p = (float(r["x"]), float(r["y"]), float(r["yaw"]))
            if seg and math.dist(seg[-1][1][:2], p[:2]) > 0.2:
                break                                            # teletransporte del intento siguiente
            if fin_t is None and r["estado"] in ("4", "5", "6"):
                fin_t = t; est = int(r["estado"])
            if fin_t is not None and t > fin_t + 1.5:
                break
            seg.append((t, p, int(r["choque"]), float(r["holg_sim"])))
        t0 = seg[0][0]; t_choque = next((t for t, p, c, h in seg if c), None)
        t_paso = next((t for t, p, c, h in seg if esquinas(*p)[:, 1].max() <= PLANO_Y - 0.30), None)
        t_plano = next((t for t, p, c, h in seg if p[1] <= PLANO_Y), None)
        hp = hd = 9.0; dp = dd = None; hs = 9.0
        for t, p, c, h in seg:
            if p[1] > PLANO_Y + 0.45 + HX:
                continue
            g_ = holgura(*p); hs = min(hs, h)
            if t_paso is None or t < t_paso:
                if g_ < hp: hp, dp = g_, p
            elif g_ < hd: hd, dd = g_, p
        xf, yf, wf = seg[-1][1]
        choca = t_choque is not None
        if choca and (t_paso is None or t_choque < t_paso): clase = "CHOCA_ANTES"
        elif choca: clase = "CHOCA_DETRAS"
        elif est == 4 and math.dist((xf, yf), B) < 0.30: clase = "LLEGA"
        elif t_plano is None: clase = "PARA_ANTES_PLANO"
        elif t_paso is None: clase = "PARA_EN_PUERTA"
        else: clase = "PARA_DETRAS"
        pasa = t_paso is not None and not (choca and t_choque < t_paso)
        j = js[n] if n < len(js) else {}
        todo.append(dict(celda=os.path.basename(f_csv).replace(".mio.csv", ""), n=n + 1, inicio=j.get("inicio", "?"), clase=clase, pasa=pasa,
                         t_paso=None if t_paso is None else round(t_paso - t0, 1), t_fin=round((fin_t or seg[-1][0]) - t0, 1), est=est,
                         h_puerta=round(hp * 100, 1), h_detras=round(hd * 100, 1) if pasa else None, donde_detras=dd, h_sim_min=round(hs * 100, 1),
                         fin=(round(xf, 2), round(yf, 2), round(wf, 0)), dB=round(math.dist((xf, yf), B), 2), celda_py=j.get("estado", "?"),
                         yaw_paso=next((round(p[2], 0) for t, p, c, h in seg if t_paso and t >= t_paso), None)))
for d in todo:
    print("%-14s #%-2d %-9s %-17s pasa=%d t_paso=%-5s t_fin=%-5s est=%d h_puerta=%5.1f cm h_detras=%-5s (%s) h_sim_min=%5.1f fin=%s dB=%.2f yaw_paso=%s celda.py=%s" % (
        d["celda"], d["n"], d["inicio"], d["clase"], d["pasa"], d["t_paso"], d["t_fin"], d["est"], d["h_puerta"], d["h_detras"],
        "" if not d["donde_detras"] else "%.2f %.2f %.0f" % d["donde_detras"], d["h_sim_min"], d["fin"], d["dB"], d["yaw_paso"], d["celda_py"]))
json.dump(todo, open("resumen_mio.json", "w"), ensure_ascii=False, indent=0, default=str)
print()
for c in sorted(set(d["celda"] for d in todo)):
    s = [d for d in todo if d["celda"] == c]; cl = [d["clase"] for d in s]
    hp = [d["h_puerta"] for d in s if d["pasa"]]; hd = [d["h_detras"] for d in s if d["pasa"] and d["h_detras"] is not None]
    print("%-14s n=%-2d pasa=%-2d llega=%-2d choca_detras=%d choca_antes=%d para_antes=%d para_puerta=%d para_detras=%d · holg puerta min/med %s · detras min/med %s · <2cm detras %d" % (
        c, len(s), sum(d["pasa"] for d in s), cl.count("LLEGA"), cl.count("CHOCA_DETRAS"), cl.count("CHOCA_ANTES"), cl.count("PARA_ANTES_PLANO"),
        cl.count("PARA_EN_PUERTA"), cl.count("PARA_DETRAS"), "%.1f/%.1f" % (min(hp), float(np.median(hp))) if hp else "-",
        "%.1f/%.1f" % (min(hd), float(np.median(hd))) if hd else "-", sum(h < 2 for h in hd)))
