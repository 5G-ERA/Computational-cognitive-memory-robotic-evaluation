#!/usr/bin/env python3
"""Análisis del encargo «objetivo-B» (24-nov-2026). Cruza corridas/CELDA.jsonl (celda.py) con corridas/CELDA.reg.csv (reg.py).

Todo sale de la VERDAD del simulador y del PNG del mundo (mapa_25mm_vano), no de la localización.
  pasa      la huella entera (4 esquinas) con y <= -4,575 (0,30 m pasado el centro del muro, y -4,275) sin choque antes
  llega     NavigateToPose SUCCEEDED
  holgura   distancia de la huella SIN padding al centro de la celda ocupada más cercana, menos media celda (1,25 cm)
            puerta: centro del robot a menos de 0,45 m del plano · detrás: centro más de 0,45 m pasado el plano
  categorías  A llega a B · B pasa y choca después · C se para con el centro ya pasado el plano (haya completado el paso o no) ·
            D se para antes del plano · E choca antes de completar el paso · F fin de cruce (objetivo cancelado al completar el paso)
  h_esq     holgura mínima sólo contra las celdas de la esquina de detrás (a menos de 0,15 m de 1,76 -5,37)
  python3 ana.py [-v] CELDA [CELDA ...]     (-v: una línea por intento)
"""
import json, math, os, sys, numpy as np, yaml
from PIL import Image

B = os.path.dirname(os.path.abspath(__file__)); C = B + "/corridas"
PLANO = -4.275; HL, HW = 0.361, 0.3065; ESQ = (1.76, -5.37)
ESQUINAS = np.array([(HL, -HW), (HL, HW), (-HL, HW), (-HL, -HW)])


def mundo():
    ry = B + "/mapa_fino/mapa_25mm_vano.yaml"; y = yaml.safe_load(open(ry))
    img = np.array(Image.open(os.path.join(os.path.dirname(ry), y["image"])).convert("L"), dtype=np.float32)
    sol = np.flipud((255.0 - img) / 255.0 > y.get("occupied_thresh", 0.65)); res = float(y["resolution"]); ox, oy = y["origin"][:2]
    ii, jj = np.nonzero(sol); p = np.c_[ox + (jj + 0.5) * res, oy + (ii + 0.5) * res]
    return p[(p[:, 0] > -1) & (p[:, 0] < 3.5) & (p[:, 1] > -7.5) & (p[:, 1] < -2.5)], res


OCC, RES = mundo()
OCC_ESQ = OCC[np.hypot(OCC[:, 0] - ESQ[0], OCC[:, 1] - ESQ[1]) < 0.15]


def holgura(x, y, yaw, occ):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); dx = occ[:, 0] - x; dy = occ[:, 1] - y
    lx = dx * c + dy * s; ly = -dx * s + dy * c
    d = np.hypot(np.maximum(np.abs(lx) - HL, 0), np.maximum(np.abs(ly) - HW, 0))
    return max(0.0, float(d.min()) - RES / 2)


def y_max_esquinas(x, y, yaw):
    s, c = math.sin(math.radians(yaw)), math.cos(math.radians(yaw))
    return float((y + ESQUINAS[:, 0] * s + ESQUINAS[:, 1] * c).max())


def lee_reg(celda):
    ruta = "%s/%s.reg.csv" % (C, celda)
    if not os.path.exists(ruta):
        return None, None
    with open(ruta) as f:
        cab = f.readline().strip().split(",")
        filas = [l.split(",") for l in f if l.count(",") == len(cab) - 1]
    return cab, np.array(filas, dtype=float) if filas else np.zeros((0, len(cab)))


def analiza(celda, verboso=False):
    js = [json.loads(l) for l in open("%s/%s.jsonl" % (C, celda))]
    cab, R = lee_reg(celda); k = {n: i for i, n in enumerate(cab)} if cab else {}
    sal = []
    for d in js:
        r = dict(inicio=d["inicio"], estado=d["estado"], t_s=d.get("t_s"), fin=d.get("fin"), dist_B=d.get("dist_a_B"))
        t0 = d.get("t0_pared")
        if R is None or t0 is None:
            sal.append(r); continue
        S = R[(R[:, k["t"]] >= t0 - 0.05) & (R[:, k["t"]] <= t0 + d["t_s"] + 2.3)]
        tc = None; tp = None; hp = hd = he = 9.0; t_he = None; yaw_p = v_p = None
        for i, f in enumerate(S):
            t, x, y, yaw = f[k["t"]], f[k["x"]], f[k["y"]], f[k["yaw"]]
            if abs(y - PLANO) < 2.0:
                h = holgura(x, y, yaw, OCC)
                if abs(y - PLANO) <= 0.45:
                    hp = min(hp, h)
                elif y < PLANO - 0.45:
                    hd = min(hd, h)
                    h2 = holgura(x, y, yaw, OCC_ESQ)
                    if h2 < he:
                        he = h2; t_he = t
            if tc is None and f[k["choque"]] > 0:
                tc = t
            if tp is None and tc is None and y_max_esquinas(x, y, yaw) <= PLANO - 0.30:
                tp = t; yaw_p = yaw
                if i > 0:
                    v_p = math.hypot(x - S[i - 1][k["x"]], y - S[i - 1][k["y"]]) / max(1e-3, t - S[i - 1][k["t"]])
        if d["estado"] == "CHOQUE" and tc is None and len(S):
            tc = S[-1][k["t"]]
        pasa = tp is not None; llega = d["estado"] == "SUCCEEDED"; choca = d["estado"] == "CHOQUE"
        if d["estado"] == "FIN_CRUCE":
            cat = "F"
        elif choca:
            cat = "B" if pasa else "E"
        elif llega:
            cat = "A"
        else:
            cat = "C" if (d.get("fin") and d["fin"][1] <= PLANO) else "D"   # C: se para con el centro ya pasado el plano · D: antes
        r.update(cat=cat, pasa=pasa, llega=llega, choca=choca, t_pasa=None if tp is None else round(tp - t0, 1),
                 yaw_pasa=yaw_p, v_pasa=None if v_p is None else round(v_p, 2), h_puerta=round(hp, 3), h_detras=round(hd, 3),
                 h_esq=round(he, 3), t_choque=None if tc is None else round(tc - t0, 1))
        # qué tenía el costmap local y DWB en el segundo y medio anterior al punto de menor holgura con la esquina
        if t_he is not None:
            V = S[(S[:, k["t"]] >= t_he - 1.5) & (S[:, k["t"]] <= t_he)]
            W = S[(S[:, k["y"]] < PLANO - 0.45)]
            r.update(n_esq_min=int(V[:, k["n_esq"]].min()), n_esq_max=int(V[:, k["n_esq"]].max()), n_izq_min=int(V[:, k["n_izq"]].min()),
                     d_let_min=round(float(np.nanmin(W[:, k["d_let"]])), 2) if len(W) else None,
                     ileg_max=int(V[:, k["ev_ileg"]].max()), ileg_of_max=int(V[:, k["ev_ileg_of"]].max()), ev_n=int(V[:, k["ev_n"]].max()),
                     ev_of_max=round(float(np.nanmax(V[:, k["ev_of"]])), 1) if np.isfinite(V[:, k["ev_of"]]).any() else None)
            # con el robot aún lejos (centro entre 0,45 y 0,70 m pasado el plano): ¿estaba marcada la esquina?
            L = S[(S[:, k["y"]] < PLANO - 0.45) & (S[:, k["y"]] > PLANO - 0.70)]
            r["n_esq_lejos"] = int(np.median(L[:, k["n_esq"]])) if len(L) else None
        sal.append(r)
        if verboso:
            print("  %-14s %-9s cat %s · pasa %s (%s s, rumbo %s, %s m/s) · h puerta %.3f · h detrás %.3f · h esquina %.3f · fin %s · %s s"
                  % (r["inicio"], r["estado"], cat, "sí" if pasa else "no", r["t_pasa"], r.get("yaw_pasa"), r.get("v_pasa"), hp, hd, he,
                     r["fin"], r["t_s"])
                  + (" · local: esquina lejos %s, último 1,5 s %s..%s celdas, izq mín %s, d_let mín %s · DWB: %s tray., descartadas máx %s (huella %s), OF elegida máx %s"
                     % (r.get("n_esq_lejos"), r.get("n_esq_min"), r.get("n_esq_max"), r.get("n_izq_min"), r.get("d_let_min"), r.get("ev_n"),
                        r.get("ileg_max"), r.get("ileg_of_max"), r.get("ev_of_max")) if "n_esq_min" in r else ""))
    return sal


def med(v):
    v = [a for a in v if a is not None and a < 8.9]
    return "  -  " if not v else "%.3f" % float(np.median(v))


def mini(v):
    v = [a for a in v if a is not None and a < 8.9]
    return "  -  " if not v else "%.3f" % min(v)


if __name__ == "__main__":
    args = sys.argv[1:]; verb = "-v" in args; args = [a for a in args if a != "-v"]
    print("%-22s %3s %4s %5s %6s %6s %5s %4s | h puerta mín/med | h detrás mín/med | h esquina mín/med | <2cm esq | t llega med"
          % ("celda", "n", "pasa", "llega", "ch.det", "ch.ant", "para", "fin"))
    for c in args:
        if verb:
            print(c)
        s = analiza(c, verb); n = len(s); p = [r for r in s if r.get("pasa")]
        cnt = lambda q: sum(1 for r in s if r.get("cat") == q)
        tl = [r["t_s"] for r in s if r.get("cat") == "A"]
        print("%-22s %3d %4d %5d %6d %6d %5d %4d |  %s / %s   |  %s / %s   |   %s / %s   | %2d de %2d | %s"
              % (c, n, len(p), cnt("A"), cnt("B"), cnt("E"), cnt("C") + cnt("D"), cnt("F"),
                 mini([r.get("h_puerta") for r in p]), med([r.get("h_puerta") for r in p]),
                 mini([r.get("h_detras") for r in p]), med([r.get("h_detras") for r in p]),
                 mini([r.get("h_esq") for r in p]), med([r.get("h_esq") for r in p]),
                 sum(1 for r in p if r.get("h_esq", 9) < 0.02), len(p), "%.1f" % float(np.median(tl)) if tl else "-"))
