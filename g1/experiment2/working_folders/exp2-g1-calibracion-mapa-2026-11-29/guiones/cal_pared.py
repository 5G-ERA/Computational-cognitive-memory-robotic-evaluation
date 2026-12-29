#!/usr/bin/env python3
"""[PROPUESTA] paso 3b: comprobación del EJE sin usar el mapa del Summit. Ajusta una recta a las celdas del láser del G1
que forman la pared de la puerta (a la derecha del vano yendo A→B) y da su normal. La selección se hace en coordenadas
de la PILA (s, w respecto a DOOR_C y a su eje de 135°), no en las calibradas. Sólo lee salidas/medida_g1.json y el mapa
copiado del Summit (para medir lo mismo en él). Escribe salidas/pared.json."""
import json, math, sys
sys.dont_write_bytecode = True
import numpy as np

AQUI = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-calibracion-mapa-2026-11-29"
PRU = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-prueba-pequena-2026-11-29"
sys.path.insert(0, PRU + "/guiones")
import g1_cortes as GC                      # noqa: E402
sys.path.insert(0, GC.BASE + "/sesion_2026-11-25_fases_4_a_13/runtime")
from rt import geometria as G               # noqa: E402

MG = json.load(open(AQUI + "/salidas/medida_g1.json")); REG = json.load(open(AQUI + "/salidas/registro_mapas.json"))
DC = np.array(MG["DOOR_C"]); AX = MG["DOOR_AXIS"]; OC = MG["OC"]
U = np.array([math.cos(math.radians(AX)), math.sin(math.radians(AX))]); N = np.array([-U[1], U[0]])


def env(a):
    return (a + 180.0) % 360.0 - 180.0


def recta(P, pesos=None):
    """Recta por mínimos cuadrados totales. Devuelve rumbo de la recta (grados, 0–180), desvío típico perpendicular y centro."""
    w = np.ones(len(P)) if pesos is None else np.asarray(pesos, float)
    c = (P * w[:, None]).sum(0) / w.sum(); Q = (P - c) * np.sqrt(w)[:, None]
    val, vec = np.linalg.eigh(Q.T @ Q); t = vec[:, 1]; n = vec[:, 0]
    return math.degrees(math.atan2(t[1], t[0])) % 180.0, math.sqrt(val[0] / w.sum()), c, n


def main():
    cnt = {}
    for st in ("AB", "BA"):
        for i, j, nv in MG["acumulado"][st]:
            cnt[(i, j)] = cnt.get((i, j), 0) + nv
    out = {}
    print("== pared de la puerta en las celdas del G1 (selección en coordenadas de la pila: w de −1,95 a −0,40; s de −0,45 a +0,45)")
    for minimo in (1, 3, 6, 10):
        P, W = [], []
        for (i, j), nv in cnt.items():
            g = np.array([i * OC, j * OC]); s, w = float((g - DC) @ U), float((g - DC) @ N)
            if nv >= minimo and -1.95 <= w <= -0.40 and -0.45 <= s <= 0.45:
                P.append(g); W.append(nv)
        P = np.array(P)
        for nom, pes in (("sin pesos", None), ("pesando por nº de cortes", W)):
            rumbo, sd, c, n = recta(P, pes)
            normal = [env(rumbo + 90.0), env(rumbo - 90.0)]; nb = min(normal, key=lambda a: abs(env(a - AX)))
            print("   vista en ≥%-2d cortes, %-25s n=%2d: la pared corre a %.1f°; su normal hacia B apunta a %.1f° (la pila: %.1f°; el casado: %.1f°); grosor típico ±%.3f m" % (
                minimo, nom, len(P), rumbo, nb, AX, REG["base"]["alfa"], sd))
            out["min%d_%s" % (minimo, "pesos" if pes else "sin")] = dict(n=len(P), rumbo_pared=rumbo, normal_hacia_B=nb, desv=sd)
    # lo mismo en el mapa del Summit: ¿el eje del Summit es la normal de esa pared?
    mp = G.MapaNav(AQUI + "/mapa_summit/rbk_2026_09_17_16_23_20.yaml"); d = mp.c[:, 1] - G.O[1]; l = mp.c[:, 0] - G.O[0]
    m = (l >= -2.30) & (l <= -0.30) & (np.abs(d) <= 0.20)
    rumbo, sd, c, n = recta(np.c_[l[m], d[m]])
    print("== la misma pared en el mapa del Summit (l de −2,30 a −0,30; |d| ≤ 0,20): n=%d; se desvía %.1f° de ser perpendicular al eje del Summit; centro en d = %+.3f; grosor típico ±%.3f m" % (
        int(m.sum()), env(rumbo if rumbo < 90 else rumbo - 180.0), c[1], sd))
    out["summit"] = dict(n=int(m.sum()), desvio_deg=env(rumbo if rumbo < 90 else rumbo - 180.0), centro_d=float(c[1]), desv=sd)
    json.dump(out, open(AQUI + "/salidas/pared.json", "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
