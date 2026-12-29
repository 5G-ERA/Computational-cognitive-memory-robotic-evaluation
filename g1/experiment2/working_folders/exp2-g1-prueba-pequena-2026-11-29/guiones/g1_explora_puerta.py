#!/usr/bin/env python3
"""¿Dónde está la puerta en el mapa del G1? Los cortes no lo traen como campo. Tres estimaciones con lo que sí traen:
  1. EJE: yaw + he_mapa del evento door_frozen (6 cortes).
  2. CENTRO por círculo: los puntos del primer door_engage de cada corte (los dos sentidos), ajuste de un círculo.
  3. CENTRO por simetría: punto medio entre la media de los cortes A→B y la de los B→A.
  4. Celdas del láser (mapa de la pila, rejilla de 0,2 m), sumadas en los 21 cortes: dibujo en el marco del eje.
Sólo lectura. No escribe ficheros."""
import math, sys
sys.dont_write_bytecode = True
import numpy as np
import g1_cortes as GC

C = GC.lee()


def sentido(c):
    e = [x for x in c["reg"]["eventos_hasta_el_corte"] if x["kind"] == "door_engage"]
    return e[0]["dir"], e


print("== 1. eje: yaw + he_mapa en door_frozen")
for c in C:
    p = c["reg"].get("parada")
    if p:
        ev = p["evento"]; s, _ = sentido(c)
        print("   %-11s %s yaw %7.1f he_mapa %6.1f suma %7.1f | he(cam) %5.1f" % (c["nombre"], s, ev["yaw"], ev["he_mapa"],
                                                                              ev["yaw"] + ev["he_mapa"], ev["he"]))
YAW_AB = 135.0
f = np.array([math.cos(math.radians(YAW_AB)), math.sin(math.radians(YAW_AB))])       # sentido de cruce A→B
n = np.array([-f[1], f[0]])                                                           # izquierda mirando A→B

print("== sentido: PairID del manifiesto frente a dir del evento y destino")
for c in C:
    s, E = sentido(c)
    par = c["man"].get("PairID", "")
    casa = ("A_a_B" in par) == (s == "AB")
    print("   %-11s dir=%s destino=%s PairID=%-14s engages=%d %s" % (c["nombre"], s, c["man"]["fuente"].get("destino"), par, len(E),
                                                                    "" if casa else "<-- NO CASA"))

P = {s: np.array([[c["reg"]["pose"]["x"], c["reg"]["pose"]["y"]] for c in C if sentido(c)[0] == s]) for s in ("AB", "BA")}
E1 = {s: np.array([[sentido(c)[1][0]["x"], sentido(c)[1][0]["y"]] for c in C if sentido(c)[0] == s]) for s in ("AB", "BA")}
print("== 3. simetría: medias de los cortes")
mA, mB = P["AB"].mean(0), P["BA"].mean(0); med = (mA + mB) / 2
print("   A→B n=%d media (%.3f, %.3f) desv (%.3f, %.3f)" % (len(P["AB"]), mA[0], mA[1], P["AB"].std(0)[0], P["AB"].std(0)[1]))
print("   B→A n=%d media (%.3f, %.3f) desv (%.3f, %.3f)" % (len(P["BA"]), mB[0], mB[1], P["BA"].std(0)[0], P["BA"].std(0)[1]))
print("   separación %.3f m; a lo largo del eje %.3f; de lado %.3f; punto medio (%.3f, %.3f)" % (
    np.linalg.norm(mB - mA), (mB - mA) @ f, (mB - mA) @ n, med[0], med[1]))

print("== 2. círculo sobre el primer door_engage (los dos sentidos)")
Q = np.vstack([E1["AB"], E1["BA"]])
A = np.c_[2 * Q, np.ones(len(Q))]; b = (Q ** 2).sum(1)
sol, *_ = np.linalg.lstsq(A, b, rcond=None)
cc = sol[:2]; R = math.sqrt(sol[2] + cc @ cc); dist = np.linalg.norm(Q - cc, axis=1)
print("   centro (%.3f, %.3f) radio %.3f; distancias mín %.3f máx %.3f desv %.3f (n=%d)" % (cc[0], cc[1], R, dist.min(), dist.max(), dist.std(), len(Q)))
for s in ("AB", "BA"):
    d = np.linalg.norm(E1[s] - cc, axis=1)
    print("   %s: n=%d distancia al centro media %.3f (mín %.3f, máx %.3f)" % (s, len(d), d.mean(), d.min(), d.max()))
print("   centro del círculo − punto medio: eje %.3f m, lado %.3f m" % ((cc - med) @ f, (cc - med) @ n))
# con la distancia al punto medio
for nom, O in (("punto medio", med), ("círculo", cc)):
    for s in ("AB", "BA"):
        d = np.linalg.norm(E1[s] - O, axis=1)
        print("   engage→%s %s: media %.3f desv %.3f" % (nom, s, d.mean(), d.std()))

print("== 4. celdas del láser sumadas (marco del eje: s a lo largo de A→B, w a la izquierda), origen = punto medio")
cel = {}
for c in C:
    for x, y in c["reg"]["laser"]["pts"]:
        k = (round(x, 1), round(y, 1)); cel[k] = cel.get(k, 0) + 1
K = np.array(list(cel.keys())); N = np.array(list(cel.values()))
s_ = (K - med) @ f; w_ = (K - med) @ n
print("   celdas distintas: %d; paso de rejilla visto: %s" % (len(K), sorted(set(np.round(np.diff(np.unique(K[:, 0])), 2)))[:3]))
print("   (cada carácter: nº de cortes que ven la celda, 9 = 9 o más; columnas w de +1.5 (izq.) a -1.5; filas s de -1.4 (lado A) a +1.4 (lado B))")
ws = np.arange(1.5, -1.5001, -0.1); ss = np.arange(-1.4, 1.4001, 0.1)
print("        w: " + "".join("%s" % ("|" if abs(w) < 0.05 else ("+" if abs(abs(w) - 0.5) < 0.05 or abs(abs(w) - 1.0) < 0.05 else " ")) for w in ws))
for s0 in ss:
    fila = ""
    for w0 in ws:
        m = (np.abs(s_ - s0) <= 0.05) & (np.abs(w_ - w0) <= 0.05)
        v = int(N[m].max()) if m.any() else 0
        fila += "." if v == 0 else str(min(v, 9))
    print("   s=%+.1f  %s" % (s0, fila))
print("   corte A→B (media) en s=%.2f w=%.2f; corte B→A (media) en s=%.2f w=%.2f" % ((mA - med) @ f, (mA - med) @ n, (mB - med) @ f, (mB - med) @ n))
print("   centro del círculo en s=%.2f w=%.2f" % ((cc - med) @ f, (cc - med) @ n))
