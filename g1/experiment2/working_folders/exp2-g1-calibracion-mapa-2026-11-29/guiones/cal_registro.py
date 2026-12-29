#!/usr/bin/env python3
"""[PROPUESTA] Calibración de mapa y coordenadas del G1 · paso 2: CASAR los dos mapas de la misma puerta · 29-nov-2026.
Busca el giro y el desplazamiento que mejor ponen las celdas del láser del G1 (0,2 m, de los 21 cortes abiertos) encima del
mapa de Nav2 del Summit (0,05 m). De ahí salen, sin suponer nada de la pila: (a) a qué sentido del G1 corresponde el del
Summit; (b) dónde cae el origen del Summit en el mapa del G1; (c) el eje. Sólo lectura fuera de mi carpeta.
Lee salidas/medida_g1.json y el mapa copiado de gpuedge. Escribe salidas/registro_mapas.json."""
import json, math, os, statistics, sys
sys.dont_write_bytecode = True
import numpy as np

AQUI = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-calibracion-mapa-2026-11-29"
PRU = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-prueba-pequena-2026-11-29"
sys.path.insert(0, PRU + "/guiones")
import g1_cortes as GC                      # noqa: E402
sys.path.insert(0, GC.BASE + "/sesion_2026-11-25_fases_4_a_13/runtime")
from rt import geometria as G               # noqa: E402

MG = json.load(open(AQUI + "/salidas/medida_g1.json"))
DC = np.array(MG["DOOR_C"]); AX = MG["DOOR_AXIS"]; OC = MG["OC"]
U = np.array([math.cos(math.radians(AX)), math.sin(math.radians(AX))]); N = np.array([-U[1], U[0]])
PASO, LIM, CAP = 0.025, 6.0, 0.30


def env(a):
    return (a + 180.0) % 360.0 - 180.0


def campo():
    mp = G.MapaNav(AQUI + "/mapa_summit/rbk_2026_09_17_16_23_20.yaml")
    P = np.c_[mp.c[:, 1] - G.O[1], mp.c[:, 0] - G.O[0]]              # (d, l) de cada celda ocupada
    P = P[(np.abs(P[:, 0]) < LIM + 0.5) & (np.abs(P[:, 1]) < LIM + 0.5)]
    g = np.arange(-LIM, LIM + 1e-9, PASO); D = np.empty((len(g), len(g)), np.float32)
    for a in range(len(g)):
        D[a] = np.sqrt(((g[a] - P[:, 0])[None, :] ** 2 + (g[:, None] - P[None, :, 1]) ** 2).min(1))
    return D, P, g


D, PS, GR = campo()


def mira(d, l):
    i = np.rint((d + LIM) / PASO).astype(int); j = np.rint((l + LIM) / PASO).astype(int)
    ok = (i >= 0) & (i < len(GR)) & (j >= 0) & (j < len(GR))
    out = np.full(d.shape, 9.0, np.float32); out[ok] = D[i[ok], j[ok]]
    return out


def a_summit(Gc, alfa, OG):
    """Punto del mapa del G1 → (d, l) del marco de la puerta del Summit, si el cruce del Summit apunta a alfa en el mapa del G1."""
    f = np.array([math.cos(math.radians(alfa)), math.sin(math.radians(alfa))]); nf = np.array([-f[1], f[0]])
    q = Gc[None, :, :] - OG[:, None, :]
    return -(q @ f), q @ nf


def puntua(Gc, alfa, OG):
    d, l = a_summit(Gc, alfa, OG)
    return np.minimum(mira(d, l), CAP).mean(1)


def busca(Gc, alfas, centro=(0.0, 0.0), radio=1.5, paso=0.05):
    aa = np.arange(centro[0] - radio, centro[0] + radio + 1e-9, paso); bb = np.arange(centro[1] - radio, centro[1] + radio + 1e-9, paso)
    A, B = np.meshgrid(aa, bb, indexing="ij"); OG = DC + A.reshape(-1, 1) * U + B.reshape(-1, 1) * N
    mejor = None; perfil = []
    for al in alfas:
        s = puntua(Gc, al, OG); k = int(s.argmin()); perfil.append((float(al), float(s[k])))
        if mejor is None or s[k] < mejor[0]:
            mejor = (float(s[k]), float(al), float(A.reshape(-1)[k]), float(B.reshape(-1)[k]))
    return mejor, perfil


def ajusta(Gc, familia):
    """familia: centro de alfa (135 = el Summit cruza como A→B; −45 = como B→A). Grueso ±45° y fino."""
    m, perfil = busca(Gc, np.arange(familia - 45.0, familia + 45.01, 3.0))
    m2, _ = busca(Gc, np.arange(m[1] - 4.0, m[1] + 4.01, 0.5), centro=(m[2], m[3]), radio=0.12, paso=0.01)
    OG = DC + m2[2] * U + m2[3] * N
    d, l = a_summit(Gc, m2[1], OG[None, :]); dist = mira(d, l)[0]
    return dict(alfa=m2[1], a=m2[2], b=m2[3], OGx=float(OG[0]), OGy=float(OG[1]), coste=m2[0], n=len(Gc),
                a_010=float((dist <= 0.10).mean()), a_015=float((dist <= 0.15).mean()), a_020=float((dist <= 0.20).mean())), perfil


def celdas(filtro, minimo=1):
    cnt = {}
    for c in MG["cortes"]:
        if filtro(c):
            for i, j in c["celdas"]:
                cnt[(i, j)] = cnt.get((i, j), 0) + 1
    return np.array([[i * OC, j * OC] for (i, j), n in sorted(cnt.items()) if n >= minimo]), cnt


def main():
    res = {}
    print("== campo de distancias del mapa del Summit: %d celdas ocupadas a menos de %.1f m del origen; rejilla de %.3f m" % (len(PS), LIM, PASO))
    var = [("todos, vista en ≥3 cortes", lambda c: True, 3), ("todos, ≥1", lambda c: True, 1), ("todos, ≥6", lambda c: True, 6),
           ("sólo cortes A→B, ≥2", lambda c: c["sentido"] == "AB", 2), ("sólo cortes B→A, ≥2", lambda c: c["sentido"] == "BA", 2),
           ("11-nov, ≥2", lambda c: c["dia"] == "11-nov", 2), ("17-nov, ≥1", lambda c: c["dia"] == "17-nov", 1), ("18-nov, ≥2", lambda c: c["dia"] == "18-nov", 2)]
    print("   variante                  n   | el Summit cruza como A→B: alfa   a(eje)  b(lado) coste  ≤0,10 ≤0,15 ≤0,20 | como B→A: alfa   a      b     coste  ≤0,10 ≤0,15 ≤0,20")
    for nom, fil, mn in var:
        Gc, _ = celdas(fil, mn)
        rA, pA = ajusta(Gc, 135.0); rB, pB = ajusta(Gc, -45.0)
        res[nom] = dict(AB=rA, BA=rB)
        print("   %-25s %3d | %27.1f %+7.2f %+7.2f %.4f  %.2f  %.2f  %.2f | %14.1f %+6.2f %+6.2f %.4f  %.2f  %.2f  %.2f" % (
            nom, len(Gc), rA["alfa"], rA["a"], rA["b"], rA["coste"], rA["a_010"], rA["a_015"], rA["a_020"],
            rB["alfa"], rB["a"], rB["b"], rB["coste"], rB["a_010"], rB["a_015"], rB["a_020"]))
        if nom.startswith("todos, vista en ≥3"):
            print("      perfil del coste según alfa (mejor desplazamiento en cada uno), familia A→B: " + " ".join("%.0f:%.3f" % p for p in pA[::2]))
            print("      familia B→A: " + " ".join("%.0f:%.3f" % p for p in pB[::2]))
            # búsqueda sin familia: los 360°
            mg, pg = busca(Gc, np.arange(-180.0, 180.0, 5.0))
            orden = sorted(pg, key=lambda p: p[1])[:6]
            print("      los 360° (paso 5°), seis mejores alfa:coste → " + " ".join("%.0f:%.3f" % p for p in orden))
            res["global_360"] = orden
    base = res["todos, vista en ≥3 cortes"]
    fam = "AB" if base["AB"]["coste"] <= base["BA"]["coste"] else "BA"; r = base[fam]
    print("== familia que gana con la variante base: el Summit cruza como %s (coste %.4f frente a %.4f)" % (fam, base[fam]["coste"], base["BA" if fam == "AB" else "AB"]["coste"]))
    # sensibilidad local: cuánto se puede mover cada parámetro sin que el coste suba más de un 10 %
    Gc, cnt = celdas(lambda c: True, 3)
    OG0 = DC + r["a"] * U + r["b"] * N; c0 = float(puntua(Gc, r["alfa"], OG0[None, :])[0])
    f = np.array([math.cos(math.radians(r["alfa"])), math.sin(math.radians(r["alfa"]))]); nf = np.array([-f[1], f[0]])
    sens = {}
    for nom, vec in (("a lo largo del eje del Summit", f), ("de lado", nf)):
        xs = np.arange(-0.30, 0.3001, 0.01); cs = [float(puntua(Gc, r["alfa"], (OG0 + x * vec)[None, :])[0]) for x in xs]
        dentro = [float(x) for x, c in zip(xs, cs) if c <= 1.10 * c0]; sens[nom] = [min(dentro), max(dentro)]
        print("   coste +10 %% al mover el origen %s: de %+.2f a %+.2f m | perfil cada 5 cm: %s" % (nom, min(dentro), max(dentro), " ".join("%+.2f:%.3f" % (x, c) for x, c in list(zip(xs, cs))[::5])))
    xs = np.arange(-15.0, 15.01, 0.5); cs = []
    for x in xs:                                                         # giro alrededor del origen hallado, reajustando el desplazamiento
        m, _ = busca(Gc, [r["alfa"] + x], centro=(r["a"], r["b"]), radio=0.15, paso=0.01); cs.append(m[0])
    dentro = [float(x) for x, c in zip(xs, cs) if c <= 1.10 * c0]; sens["giro"] = [min(dentro), max(dentro)]
    print("   coste +10 %% al girar (reajustando el desplazamiento): de %+.1f° a %+.1f° | perfil cada 2,5°: %s" % (min(dentro), max(dentro), " ".join("%+.1f:%.3f" % (x, c) for x, c in list(zip(xs, cs))[::5])))
    # corte a corte, con el giro fijo: dónde pone cada corte el origen
    porc = []
    for c in MG["cortes"]:
        Gk = np.array([[i * OC, j * OC] for i, j in c["celdas"]])
        m, _ = busca(Gk, [r["alfa"]], centro=(r["a"], r["b"]), radio=0.40, paso=0.02)
        OGk = DC + m[2] * U + m[3] * N
        porc.append(dict(nombre=c["nombre"], sentido=c["sentido"], dia=c["dia"], eje=float((OGk - OG0) @ f), lado=float((OGk - OG0) @ nf), coste=m[0], n=len(Gk)))
    for st in ("AB", "BA"):
        F = [p for p in porc if p["sentido"] == st]
        print("   corte a corte (%s, n=%d), origen de cada corte menos el común: eje %+.2f · %+.2f · %+.2f m (desv. %.3f) | lado %+.2f · %+.2f · %+.2f m (desv. %.3f)" % (
            st, len(F), min(p["eje"] for p in F), statistics.median(p["eje"] for p in F), max(p["eje"] for p in F), statistics.pstdev(p["eje"] for p in F),
            min(p["lado"] for p in F), statistics.median(p["lado"] for p in F), max(p["lado"] for p in F), statistics.pstdev(p["lado"] for p in F)))
    print("   por corte (eje, lado): " + " ".join("%s:%+.2f,%+.2f" % (p["nombre"], p["eje"], p["lado"]) for p in porc))
    # dibujo: mapa del Summit en SU marco con las celdas del G1 encima
    print("== dibujo en el marco del Summit (entra por ABAJO, cruza hacia ARRIBA). # Summit ocupada; O/o celda del G1 a ≤0,15 m de una del Summit (O = vista en ≥6 cortes); X/x celda del G1 sin pareja; R = paradas del G1")
    d, l = a_summit(Gc, r["alfa"], OG0[None, :]); d, l = d[0], l[0]; dist = mira(d, l)
    nv = [cnt[(int(round(x / OC)), int(round(y / OC)))] for x, y in Gc]
    Rp = np.array([[c["x"], c["y"]] for c in MG["cortes"]]); dr, lr = a_summit(Rp, r["alfa"], OG0[None, :]); dr, lr = dr[0], lr[0]
    paso = 0.05; R = 2.6; nn = int(round(2 * R / paso)) + 1
    lienzo = [[" "] * nn for _ in range(nn)]
    def pos(dv, lv): return int(round((dv + R) / paso)), int(round((R - lv) / paso))
    for dv, lv in PS:
        if abs(dv) <= R and abs(lv) <= R:
            a, b = pos(dv, lv); lienzo[a][b] = "#"
    for dv, lv in zip(dr, lr):
        if abs(dv) <= R and abs(lv) <= R:
            a, b = pos(dv, lv); lienzo[a][b] = "R"
    for dv, lv, di, n in zip(d, l, dist, nv):
        if abs(dv) <= R and abs(lv) <= R:
            a, b = pos(dv, lv); lienzo[a][b] = ("O" if n >= 6 else "o") if di <= 0.15 else ("X" if n >= 6 else "x")
    a0, b0 = pos(0.0, 0.0)
    if lienzo[a0][b0] == " ": lienzo[a0][b0] = "+"
    for a in range(nn):
        dv = -R + a * paso
        if abs(dv) <= 2.3:
            print("   d=%+.2f %s" % (dv, "".join(lienzo[a]).rstrip()))
    giro_ext = {}
    for x in (-4.0, 4.0):                                                # el eje girado ∓4° con el desplazamiento reajustado
        m, _ = busca(Gc, [r["alfa"] + x], centro=(r["a"], r["b"]), radio=0.20, paso=0.01)
        OGg = DC + m[2] * U + m[3] * N
        giro_ext["%+.0f" % x] = dict(alfa=r["alfa"] + x, a=m[2], b=m[3], OGx=float(OGg[0]), OGy=float(OGg[1]), coste=m[0])
    res["base"] = dict(familia=fam, **r, sensibilidad_10pct=sens, por_corte=porc, giro_extremos=giro_ext, coste_base=c0)
    json.dump(res, open(AQUI + "/salidas/registro_mapas.json", "w"), indent=1, ensure_ascii=False)
    print("== resultado base: el cruce del Summit apunta a %.1f° en el mapa del G1 (la pila dice %.1f° para A→B); su origen cae en (%.3f, %.3f) = DOOR_C %+.2f m por el eje de la pila y %+.2f m de lado" % (
        r["alfa"], AX, r["OGx"], r["OGy"], r["a"], r["b"]))


if __name__ == "__main__":
    main()
