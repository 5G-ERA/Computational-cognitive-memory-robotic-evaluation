import json, glob, os, math, pickle, numpy as np
import geo
D = geo.D
CX, CY = -3.90, 1.25
E = []
for f in sorted(glob.glob(os.path.join(D, "2026*.json"))):
    d = json.load(open(f)); run = os.path.basename(f)[9:15]
    for e in d["events"]:
        if e.get("kind") == "door_tape":
            E.append(dict(run=run, **e))
runs = sorted(set(e["run"] for e in E))
print("lecturas door_tape: %d en %d travesias %s" % (len(E), len(runs), runs))

def reconv(e, f2, W2=0.78, th0=43.0, f1=1200.0, W1=0.78):
    """Reconstruye las rectas desde (giro, lateral, h_cam) a f1 suponiendo cabeceo aparente th0 (a f1) y recalcula a f2.
    h_cam viene redondeada a 1 cm y el cabeceo no esta en el evento: es una aproximacion (se valida con las fotos)."""
    psi = math.radians(e["giro"]); th = math.radians(th0); h = e["h_cam"]; c = e["lateral"]
    den = W1 * math.cos(th) / (h * math.cos(psi)); summ = 2 * c * den / W1 - 2 * math.tan(psi) * math.sin(th)
    sL, sR = (summ - den) / 2, (summ + den) / 2
    u0 = 640 + f1 * math.tan(psi) / math.cos(th); v0 = 360 - f1 * math.tan(th)
    r = geo.formulas(sL, u0 - sL * v0, sR, u0 - sR * v0, f=f2, W=W2)
    return r["giro"], r["lat"], r["h"]

# validacion de reconv con las fotos (alli si se conocen las rectas)
R = pickle.load(open("rectas_fotos.pkl", "rb")); err = []
for b, (sL, bL, sR, bR) in R.items():
    r12 = geo.formulas(sL, bL, sR, bR); r9 = geo.formulas(sL, bL, sR, bR, f=900.0)
    g, l, h = reconv(dict(giro=round(r12["giro"], 1), lateral=round(r12["lat"], 3), h_cam=round(r12["h"], 2)), 900.0)
    err.append((g - r9["giro"], l - r9["lat"]))
err = np.array(err); print("validacion de la reconversion 1200->900 con 8 fotos: error max giro %.2f deg, lateral %.3f m" % (np.abs(err[:, 0]).max(), np.abs(err[:, 1]).max()))

def analiza(fz, W2=0.78, brazo=0.0, verb=True):
    rows = []
    for e in E:
        g, l, h = (e["giro"], e["lateral"], e["h_cam"]) if (fz == 1200.0 and W2 == 0.78) else reconv(e, fz, W2)
        rows.append(dict(run=e["run"], n=e["n"], t=e["t"], x=e["x"], y=e["y"], yaw=e["yaw"], giro=g, lat=l, h=h, eje=e["yaw"] - g))
    ej = np.array([r["eje"] for r in rows]); em = ej.mean()
    # pendiente giro~yaw dentro de cada travesia
    dy, dg = [], []
    for ru in runs:
        rr = [r for r in rows if r["run"] == ru]
        ym = np.mean([r["yaw"] for r in rr]); gm = np.mean([r["giro"] for r in rr])
        dy += [r["yaw"] - ym for r in rr]; dg += [r["giro"] - gm for r in rr]
    pend = float(np.dot(dy, dg) / np.dot(dy, dy))
    a = math.radians(em); ux, uy = math.cos(a), math.sin(a); nx, ny = -uy, ux
    for r in rows:
        r["lat_slam"] = (r["x"] - CX) * nx + (r["y"] - CY) * ny           # + = izquierda de la recta por el centro del vano con el eje medio
        r["s"] = -((r["x"] - CX) * ux + (r["y"] - CY) * uy)                # distancia al vano a lo largo del eje
        r["lat_cam"] = r["lat"] - brazo * math.sin(math.radians(r["giro"]))  # lateral del punto del SLAM si la camara va `brazo` por delante
        r["res"] = r["lat_cam"] - r["lat_slam"]
        an = math.radians(r["eje"]); r["px"] = r["x"] + r["lat_cam"] * math.sin(an); r["py"] = r["y"] - r["lat_cam"] * math.cos(an)
    res = np.array([r["res"] for r in rows])
    # acople del residuo con el giro
    gg = np.array([math.sin(math.radians(r["giro"])) for r in rows]); A = np.stack([gg, np.ones(len(gg))], 1)
    k, b0 = np.linalg.lstsq(A, res, rcond=None)[0]; rk = res - A @ [k, b0]
    # pares consecutivos
    pares = []
    for ru in runs:
        rr = [r for r in rows if r["run"] == ru]
        for p, q in zip(rr[:-1], rr[1:]):
            pares.append((ru, p["n"], q["n"], q["giro"] - p["giro"], q["lat_cam"] - p["lat_cam"], q["lat_slam"] - p["lat_slam"], math.hypot(q["x"] - p["x"], q["y"] - p["y"]), q["eje"] - p["eje"]))
    dd = np.array([p[4] - p[5] for p in pares])
    if verb:
        print("\n===== f=%.0f W=%.3f brazo=%.2f =====" % (fz, W2, brazo))
        print(" run    n   t     x      y     yaw   giro   lat    h    eje=yaw-giro  dist_vano  lat_slam  lat-lat_slam")
        for r in rows:
            print(" %s %d %5.1f %+.3f %+.3f %6.1f %+5.1f %+.3f %.2f   %6.1f      %.2f     %+.3f    %+.3f" % (r["run"], r["n"], r["t"], r["x"], r["y"], r["yaw"], r["giro"], r["lat"], r["h"], r["eje"], r["s"], r["lat_slam"], r["res"]))
        print(" EJE yaw-giro: media %.2f  desv.tip %.2f  min %.1f max %.1f (n=%d) | por travesia: %s" % (em, ej.std(ddof=1), ej.min(), ej.max(), len(ej),
              "; ".join("%s %.1f(+-%.1f)" % (ru, np.mean([r["eje"] for r in rows if r["run"] == ru]), np.ptp([r["eje"] for r in rows if r["run"] == ru]) / 2) for ru in runs)))
        ult = np.array([[r for r in rows if r["run"] == ru][-1]["eje"] for ru in runs]); pri = np.array([[r for r in rows if r["run"] == ru][0]["eje"] for ru in runs])
        print(" eje primeras lecturas (giro grande): media %.2f sd %.2f | ultimas (giro pequeno): media %.2f sd %.2f | dif media %.2f" % (pri.mean(), pri.std(ddof=1), ult.mean(), ult.std(ddof=1), (pri - ult).mean()))
        print(" pendiente d(giro)/d(yaw) dentro de travesia: %.3f (1 = escala del giro igual a la del SLAM)" % pend)
        print(" lat - lat_slam (recta por el centro del vano, eje %.1f): media %+.3f sd %.3f min %+.3f max %+.3f" % (em, res.mean(), res.std(ddof=1), res.min(), res.max()))
        print(" ajuste residuo = k*sin(giro)+b: k=%+.3f m/rad  b=%+.3f m  residuo restante sd %.3f m" % (k, b0, rk.std(ddof=2)))
        print(" pares consecutivos (run, n->n, dgiro, dlat detector, dlat SLAM, |dpos|, d eje):")
        for p in pares: print("   %s %d->%d dgiro %+5.1f  dlat_det %+.3f  dlat_slam %+.3f  dif %+.3f  |dpos| %.2f  d_eje %+.1f" % (p[:6] + (p[4] - p[5],) + p[6:]))
        print(" dif (det - SLAM) en pares: media %+.3f  rms %.3f  max abs %.3f" % (dd.mean(), math.sqrt((dd ** 2).mean()), np.abs(dd).max()))
        # punto del eje: ajuste de recta libre
        Pm = np.array([[r["px"], r["py"]] for r in rows]); c0 = Pm.mean(0); _, sv, vt = np.linalg.svd(Pm - c0); d = vt[0]
        ang = math.degrees(math.atan2(d[1], d[0])) % 180
        perp = (Pm - c0) @ np.array([-d[1], d[0]])
        perp_f = (Pm - c0) @ np.array([nx, ny])
        print(" puntos del eje: recta libre a %.1f deg (largo cubierto %.2f m), sd perpendicular %.3f m | con direccion fija %.1f: sd %.3f m, rango %.3f m" % (ang, np.ptp((Pm - c0) @ d), perp.std(ddof=2), em, perp_f.std(ddof=1), np.ptp(perp_f)))
        print(" centro del vano respecto a la recta de los puntos del eje (dir. fija): %+.3f m (+ = vano a la izquierda)" % (-( (c0[0] - CX) * nx + (c0[1] - CY) * ny)))
    return dict(eje=em, sd_eje=ej.std(ddof=1), pend=pend, k=k, b=b0, rms_par=math.sqrt((dd ** 2).mean()), res_sd=res.std(ddof=1), rows=rows, pares=pares)

base = analiza(1200.0)
a9 = analiza(900.0)
print("\n===== barrido de focal (reconversion aproximada) =====")
print("  f     eje   sd_eje  pend   k(m/rad)  b(m)   rms pares(m)  sd(lat-lat_slam)")
for fz in (800, 850, 900, 950, 1000, 1100, 1200, 1300, 1400):
    r = analiza(float(fz), verb=False); print("  %4d %6.2f  %.2f   %.3f  %+.3f   %+.3f   %.3f        %.3f" % (fz, r["eje"], r["sd_eje"], r["pend"], r["k"], r["b"], r["rms_par"], r["res_sd"]))
print("  f=1200 con brazo de palanca camara-SLAM:")
for br in (-0.4, -0.2, 0.0, 0.1, 0.2):
    r = analiza(1200.0, brazo=br, verb=False); print("   brazo %+.1f: k %+.3f  rms pares %.3f" % (br, r["k"], r["rms_par"]))
r = analiza(1200.0, W2=0.743, verb=False); print("  f=1200 W=0.743: eje %.2f k %+.3f b %+.3f rms pares %.3f" % (r["eje"], r["k"], r["b"], r["rms_par"]))
# lateral al congelar y que diria el SLAM con el eje de la pila (135)
print("\n===== al congelar: lateral leido frente a geometria del mapa =====")
for ru in runs:
    rr = [x for x in base["rows"] if x["run"] == ru][-1]; r9 = [x for x in a9["rows"] if x["run"] == ru][-1]
    a = math.radians(135.0); l135 = (rr["x"] - CX) * (-math.sin(a)) + (rr["y"] - CY) * math.cos(a)
    print("  %s lateral leido %+.3f (f=900: %+.3f) | SLAM, recta por el centro del vano a %.1f: %+.3f | a 135: %+.3f | dist. al vano %.2f m" % (ru, rr["lat"], r9["lat"], base["eje"], rr["lat_slam"], l135, rr["s"]))
pickle.dump(dict(base=base, a9=a9), open("travesias.pkl", "wb"))
