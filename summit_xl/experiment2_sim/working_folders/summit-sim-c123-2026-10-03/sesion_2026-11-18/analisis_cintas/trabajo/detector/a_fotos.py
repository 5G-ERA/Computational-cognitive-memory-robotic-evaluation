import json, glob, os, math, numpy as np
import geo
D = geo.D
viv = {}
for l in open(os.path.join(D, "carril.jsonl")):
    d = json.loads(l); viv[d["fichero"]] = d
print("== 0. Comprobacion de convenio con el modelo directo (respuesta conocida) ==")
for yc, psi in ((0.10, 0.0), (0.0, 8.0), (-0.15, -6.0), (0.25, -12.0)):
    (sL, bL), (sR, bR) = geo.cintas_sint(yc, 1.25, psi, 45.0)
    r = geo.formulas(sL, bL, sR, bR)
    print("  verdad: lateral %+.3f (izq +) giro %+.1f (izq +) h 1.25 | formulas: lateral %+.3f giro %+.2f h %.3f th %.1f" % (yc, psi, r["lat"], r["giro"], r["h"], r["th"]))
print("\n== 1. Repeticion sobre las fotos (f=1200, W=0.78) frente a carril.jsonl ==")
R = {}
for ruta in sorted(glob.glob(os.path.join(D, "fotos_poses", "*.jpg"))):
    b = os.path.basename(ruta)
    r0 = geo.dc.analiza(ruta, 1200.0, 0.78, "")
    L, (H, Wd) = geo.rectas_foto(ruta)
    v = viv.get(b, {}).get("resultado", {})
    if not r0["ok"]:
        print("  %s  NO (%s) | en vivo ok=%s" % (b, r0["motivo"], v.get("ok"))); continue
    (sL, bL, QL), (sR, bR, QR) = L
    r = geo.formulas(sL, bL, sR, bR)
    assert abs(r["giro"] - r0["eje_respecto_camara_deg"]) < 1e-6 and abs(r["lat"] - r0["centro_carril_m"]) < 1e-9
    R[b] = (sL, bL, sR, bR, QL, QR, H)
    print("  %s %dx%d giro %+.2f (vivo %+.2f) lat %+.3f (vivo %+.3f) h %.3f (vivo %.3f) th %.2f | sL %.4f bL %.1f sR %.4f bR %.1f"
          % (b[7:17], Wd, H, r["giro"], v.get("eje_respecto_camara_deg", float("nan")), r["lat"], v.get("centro_carril_m", float("nan")),
             r["h"], v.get("altura_camara_m", float("nan")), r["th"], sL, bL, sR, bR))
print("\n== 1b. Ruido foto a foto en vivo (misma pose, 3 fotogramas) ==")
grupos = {}
for b, d in viv.items():
    if d["resultado"].get("ok"): grupos.setdefault(d["etiqueta"][:7], []).append(d["resultado"])
for k, g in grupos.items():
    gi = [x["eje_respecto_camara_deg"] for x in g]; la = [x["centro_carril_m"] for x in g]; hh = [x["altura_camara_m"] for x in g]
    print("  %-8s n=%d giro %+.2f (rango %.2f)  lat %+.3f (rango %.3f)  h %.3f (rango %.3f) th %.2f" % (k, len(g), np.mean(gi), np.ptp(gi), np.mean(la), np.ptp(la), np.mean(hh), np.ptp(hh), np.mean([x["cabeceo_abajo_deg"] for x in g])))
print("\n== 2. Sensibilidad sobre las fotos ==")
def tabla(nombre, variantes):
    print("  --", nombre)
    for et, kw in variantes:
        fila = []
        for b in sorted(R):
            sL, bL, sR, bR = R[b][:4]; r = geo.formulas(sL, bL, sR, bR, **kw); fila.append(r)
        print("   %-18s " % et + " | ".join("%+5.1f %+.3f %.2f" % (r["giro"], r["lat"], r["h"]) for r in fila))
print("   columnas (giro lat h) por foto:", " ".join(b[7:17] for b in sorted(R)))
tabla("focal", [("f=%d" % f, dict(f=float(f))) for f in (800, 900, 1000, 1100, 1200, 1300, 1400)])
tabla("centro optico cx", [("cx%+d" % d, dict(cx=640.0 + d)) for d in (-40, 0, 40)])
tabla("centro optico cy", [("cy%+d" % d, dict(cy=360.0 + d)) for d in (-40, 0, 40)])
tabla("alabeo corregido", [("roll%+d" % d, dict(roll_deg=float(d))) for d in (-2, 0, 2)])
tabla("W", [("W=%.3f" % w, dict(W=w)) for w in (0.743, 0.78)])
print("\n== 3. Focal que da una altura de camara dada (media de las fotos con carril) ==")
for W in (0.78, 0.743):
    for f in (700, 800, 850, 900, 950, 1000, 1100, 1200, 1300, 1400):
        rs = [geo.formulas(*R[b][:4], f=float(f), W=W) for b in sorted(R)]
        print("   W=%.3f f=%4d  h media %.3f  th media %.1f" % (W, f, np.mean([r["h"] for r in rs]), np.mean([r["th"] for r in rs])))
# focal exacta para h objetivo
def fh(target, W):
    lo, hi = 300.0, 3000.0
    for _ in range(60):
        mid = (lo + hi) / 2
        hm = np.mean([geo.formulas(*R[b][:4], f=mid, W=W)["h"] for b in R])
        if hm < target: lo = mid
        else: hi = mid
    return mid
for W in (0.78, 0.743):
    for t in (1.15, 1.20, 1.25, 1.30):
        f = fh(t, W); rs = {b: geo.formulas(*R[b][:4], f=f, W=W) for b in sorted(R)}; r12 = {b: geo.formulas(*R[b][:4]) for b in sorted(R)}
        print("   W=%.3f h=%.2f -> f=%.0f px ; cambio de giro (max abs) %.2f deg ; cambio de lateral (max abs) %.3f m ; th %.1f" % (
            W, t, f, max(abs(rs[b]["giro"] - r12[b]["giro"]) for b in R), max(abs(rs[b]["lat"] - r12[b]["lat"]) for b in R), np.mean([r["th"] for r in rs.values()])))
print("\n== 4. Curvatura de las cintas en la imagen (distorsion de lente): ajuste cuadratico u = a v^2 + s v + b ==")
for b in sorted(R):
    sL, bL, sR, bR, QL, QR, H = R[b]
    o = []
    for Q in (QL, QR):
        v = Q[:, 1]; vm = v.mean(); co = np.polyfit(v - vm, Q[:, 0], 2)
        Lpx = np.ptp(v); flecha = co[0] * (Lpx / 2) ** 2
        res1 = np.std(Q[:, 0] - np.polyval(np.polyfit(v - vm, Q[:, 0], 1), v - vm))
        o.append("flecha %+.2f px (largo %d, resid recta %.2f px)" % (flecha, Lpx, res1))
    print("   %s  izq %s | der %s" % (b[7:17], o[0], o[1]))
import pickle; pickle.dump({b: R[b][:4] for b in R}, open("rectas_fotos.pkl", "wb"))
