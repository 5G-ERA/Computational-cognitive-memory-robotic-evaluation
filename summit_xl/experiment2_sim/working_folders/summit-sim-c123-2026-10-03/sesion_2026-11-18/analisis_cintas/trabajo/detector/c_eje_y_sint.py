import json, glob, os, math, pickle, numpy as np
import geo
T = pickle.load(open("travesias.pkl", "rb")); CX, CY = -3.90, 1.25
print("== A. Eje del carril en el mapa sacado SOLO de posiciones + laterales (sin usar el yaw del SLAM) ==")
print("   Para cada eje supuesto alfa: P_i = pos_i - lat_i*normal_izq(alfa); se ajusta una recta libre a P_i.")
print("   Autoconsistente = la recta ajustada tiene direccion alfa.")
def ajusta(rows, alfa):
    a = math.radians(alfa); P = np.array([[r["x"] + r["lat"] * math.sin(a), r["y"] - r["lat"] * math.cos(a)] for r in rows])
    c0 = P.mean(0); _, sv, vt = np.linalg.svd(P - c0); d = vt[0]
    ang = math.degrees(math.atan2(d[1], d[0])) % 180
    return ang, ((P - c0) @ np.array([-d[1], d[0]])).std(ddof=2), c0
def fijo(rows):
    al = 150.0
    for _ in range(50): al = ajusta(rows, al)[0]
    return al
for nombre in ("base", "a9"):
    rows = T[nombre]["rows"]; print("  -- lecturas a %s" % ("f=1200" if nombre == "base" else "f=900 (reconvertidas)"))
    for alfa in (135.0, 145.0, 151.0, 155.0):
        ang, sd, c0 = ajusta(rows, alfa); print("     alfa supuesto %.0f -> recta ajustada %.1f deg, sd perp %.3f m" % (alfa, ang, sd))
    al = fijo(rows); ang, sd, c0 = ajusta(rows, al)
    # direccion desde el centro del vano del mapa hasta el centroide
    dv = math.degrees(math.atan2(CY - c0[1], CX - c0[0])) % 360
    print("     punto fijo: %.1f deg (sd perp %.3f m) | direccion centroide->centro del vano del mapa: %.1f deg | dist %.2f m" % (al, sd, dv, math.hypot(CX - c0[0], CY - c0[1])))
    runs = sorted(set(r["run"] for r in rows))
    print("     dejando fuera una travesia: " + "; ".join("sin %s %.1f" % (ru, fijo([r for r in rows if r["run"] != ru])) for ru in runs))
    r5 = [r for r in rows if r["run"] == "173814"]; print("     solo 173814 (5 lecturas, 0.75 m a lo largo): %.1f" % fijo(r5))
    ult = [[r for r in rows if r["run"] == ru][-1] for ru in runs] + [r for r in rows if r["run"] == "173814"][1:-1]
    print("     solo lecturas con |giro|<=3.5 (n=%d): %.1f" % (len([r for r in rows if abs(r["giro"]) <= 3.5]), fijo([r for r in rows if abs(r["giro"]) <= 3.5])))

print("\n== B. Largo de las cintas (1,00 m) y perpendicularidad cinta-jambas en las fotos, segun la focal ==")
R = pickle.load(open("rectas_fotos.pkl", "rb")); D = geo.D
def suelo(u, v, f, th, h, psi, cx=640.0, cy=360.0):
    """Punto del suelo (adelante, izquierda) en el marco del CARRIL, camara en el origen, a partir del pixel."""
    x, y = (u - cx) / f, (v - cy) / f
    t, p = math.radians(th), math.radians(psi)
    fwd = np.array([math.cos(p) * math.cos(t), math.sin(p) * math.cos(t), -math.sin(t)]); right = np.array([math.sin(p), -math.cos(p), 0.0]); down = np.cross(fwd, right)
    ray = fwd + x * right + y * down; k = -h / ray[2]; return ray[:2] * k
ends = {}
for ruta in sorted(glob.glob(os.path.join(D, "fotos_poses", "*.jpg"))):
    L, _ = geo.rectas_foto(ruta)
    if L is None: continue
    b = os.path.basename(ruta); ends[b] = [(s, bb, float(Q[:, 1].min()), float(Q[:, 1].max())) for s, bb, Q in L]
for f in (900.0, 950.0, 1000.0, 1100.0, 1200.0):
    o = []
    for b, E in ends.items():
        (sL, bL, vaL, vbL), (sR, bR, vaR, vbR) = E; r = geo.formulas(sL, bL, sR, bR, f=f)
        g = lambda s, bb, v: suelo(s * v + bb, v, f, r["th"], r["h"], r["giro"])
        lf, ln, rf, rn = g(sL, bL, vaL), g(sL, bL, vbL), g(sR, bR, vaR), g(sR, bR, vbR)
        largo = (np.linalg.norm(lf - ln) + np.linalg.norm(rf - rn)) / 2
        dj = lf - rf; perp = math.degrees(math.atan2(dj[0], dj[1]))        # 0 = extremos lejanos a la misma distancia (jambas perpendiculares al carril)
        dn = ln - rn; perpn = math.degrees(math.atan2(dn[0], dn[1]))
        o.append((largo, perp, perpn, (lf[0] + rf[0]) / 2, (ln[0] + rn[0]) / 2))
    o = np.array(o); print("   f=%4.0f: largo medio de cinta %.3f m (sd %.3f) | sesgo extremos lejanos %+.1f deg (sd %.1f) | cercanos %+.1f deg | dist. camara->extremo lejano %.2f m, cercano %.2f m" % (f, o[:, 0].mean(), o[:, 0].std(), o[:, 1].mean(), o[:, 1].std(), o[:, 2].mean(), o[:, 3].mean(), o[:, 4].mean()))

print("\n== C. Modelo sintetico: que errores acoplan giro y descentrado (camara verdadera f=950, h=1.28, cabeceo 49) ==")
ft, ht, tht = 950.0, 1.28, 49.0
def lee(yc, psi, f_sup=1200.0, cx_sup=640.0, roll_real=0.0, k1=0.0, cx_real=640.0, W_sup=0.78):
    (sL, bL), (sR, bR) = geo.cintas_sint(yc, ht, psi, tht, roll_deg=roll_real, f=ft, cx=cx_real, k1=k1)
    r = geo.formulas(sL, bL, sR, bR, f=f_sup, cx=cx_sup, W=W_sup); return r["giro"], r["lat"], r["h"]
casos = [("detector perfecto (f=950)", dict(f_sup=950.0)), ("focal supuesta 1200", dict()), ("f=1200 + centro optico real +40 px", dict(cx_real=680.0)),
         ("f=1200 + alabeo real +2 deg", dict(roll_real=2.0)), ("f=1200 + alabeo real -2 deg", dict(roll_real=-2.0)), ("f=1200 + W supuesta 0.743", dict(W_sup=0.743)),
         ("f=1200 + distorsion k1=-0.05", dict(k1=-0.05)), ("f=1200 + distorsion k1=+0.05", dict(k1=0.05))]
print("   caso                                  | giro leido con (lat=0,+0.10,+0.30; giro real 0) | lateral leido con (giro=-16,-8,0,+8; lat real +0.25) | h")
for et, kw in casos:
    g = [lee(y, 0.0, **kw)[0] for y in (0.0, 0.10, 0.30)]; l = [lee(0.25, p, **kw)[1] for p in (-16.0, -8.0, 0.0, 8.0)]; gg = [lee(0.25, p, **kw)[0] for p in (-16.0, 8.0)]
    print("   %-38s| %+.2f %+.2f %+.2f  (d giro/d lat = %+.1f deg/m)   | %+.3f %+.3f %+.3f %+.3f (k = %+.2f m/rad) giro(-16)=%+.1f | %.2f" % (
        et, g[0], g[1], g[2], (g[2] - g[0]) / 0.30, l[0], l[1], l[2], l[3], (l[3] - l[0]) / (math.sin(math.radians(8)) - math.sin(math.radians(-16))), gg[0], lee(0, 0, **kw)[2]))
# flecha que produciria k1 en las cintas (para acotarlo con lo medido: |flecha| <= 0.3 px)
for k1 in (-0.05, -0.02, 0.02, 0.05):
    X = np.linspace(1.3, 2.3, 60); o = []
    for Y in (0.39, -0.39):
        uv = geo.proyecta(np.stack([X, np.full(60, Y), np.zeros(60)], 1), 0.0, ht, 0.0, tht, f=ft, k1=k1); v = uv[:, 1]; co = np.polyfit(v - v.mean(), uv[:, 0], 2); o.append(co[0] * (np.ptp(v) / 2) ** 2)
    print("   k1=%+.2f -> flecha de la cinta izq %+.2f px, der %+.2f px (medido en fotos: entre -0.30 y +0.30)" % (k1, o[0], o[1]))
print("\n   Pose 0 -> pose 1 (movido 10 cm a la derecha): que alabeo o que error haria falta para 3.6 deg sin girar")
for dro in (2.0, 5.0, 5.3): print("     cambio de alabeo real %+.1f deg -> cambio de giro leido %+.2f deg, de lateral %+.3f m" % (dro, lee(-0.10, 0.0, roll_real=dro)[0] - lee(0.0, 0.0)[0], lee(-0.10, 0.0, roll_real=dro)[1] - lee(0.0, 0.0)[1]))
