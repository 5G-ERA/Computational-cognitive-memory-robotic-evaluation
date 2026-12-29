#!/usr/bin/python3 -I
"""Constructor B · medida en seco (30-nov-2026): ¿dónde está la puerta del GEMELO vista en el marco de la puerta calibrado?

La calibración aprobada (origen y eje) se midió con el G1 REAL. El gemelo es otro objeto: sus paredes son las cajas de
gemelo_g1_sim/lab.world. Aquí se leen esas cajas (sólo <collision>), se pasan al marco de la puerta A→B y se pinta la zona
de la puerta. Al lado, lo mismo con el mapa de Nav2 del Summit en SU marco (el que usan las holguras de las políticas).
No decide nada: enseña si los dos dibujos se parecen. Sin ROS, sin red.

    /usr/bin/python3 -I -B mide_mundo.py > ../salidas/mide_mundo.txt
"""
import sys
sys.dont_write_bytecode = True
import math, os, re, site
if site.getusersitepackages() not in sys.path:
    sys.path.append(site.getusersitepackages())

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.join(RAIZ, "guiones"))
import marco_g1                                                    # noqa: E402

MUNDO = os.path.join(RAIZ, "fuentes_gpuedge", "gemelo_g1_sim", "lab.world")
RT = "/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-25_fases_4_a_13/runtime"
NAV = ("/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-24_linea_base_nav2/"
       "detras_puerta/banco/mapas/rbk_2026_09_17_16_23_20.yaml")
sys.path.insert(0, RT)
from rt import geometria as G                                      # noqa: E402

PASO = 0.05
D_LIM, L_LIM = (-1.30, 1.30), (-1.20, 1.20)


def cajas():
    t = open(MUNDO).read()
    pat = re.compile(r'<collision name="(c_w\d+)"><pose>([-\d.e ]+)</pose><geometry><box><size>([-\d.e ]+)</size>')
    out = []
    for nom, pose, size in pat.findall(t):
        p = [float(v) for v in pose.split()]; s = [float(v) for v in size.split()]
        out.append((nom, p[0], p[1], p[5], s[0], s[1]))
    return out


def pinta(ocupada, marcas):
    """ocupada(d, l) → bool. Filas: d de arriba (lado B, d negativa) abajo (lado A). Columnas: l de izquierda (+) a derecha (−)."""
    filas = []
    nd = int(round((D_LIM[1] - D_LIM[0]) / PASO)); nl = int(round((L_LIM[1] - L_LIM[0]) / PASO))
    for i in range(nd + 1):
        d = D_LIM[0] + i * PASO; fila = ""
        for j in range(nl + 1):
            l = L_LIM[1] - j * PASO
            ch = "#" if ocupada(d, l) else "."
            for (md, ml, c) in marcas:
                if abs(d - md) <= PASO / 2 and abs(l - ml) <= PASO / 2:
                    ch = c
            fila += ch
        filas.append("%+5.2f  %s" % (d, fila))
    return filas


def main():
    M = marco_g1.marco("AB")
    C = cajas()
    yaws = sorted({round(c[3], 3) for c in C})
    print("lab.world: %d cajas de pared; giros distintos: %s" % (len(C), yaws))
    print("marco:", M)
    c_, s_ = math.cos(math.radians(M.psi)), math.sin(math.radians(M.psi))

    def en_caja(x, y):
        for (_, cx, cy, yaw, sx, sy) in C:
            if abs(x - cx) <= sx / 2 and abs(y - cy) <= sy / 2:      # todas las cajas van sin giro (se comprueba arriba)
                return True
        return False

    def ocup_gemelo(d, l):
        x, y, _ = M.de_puerta(d, l, 0.0)
        return en_caja(x, y)

    mapa = G.MapaNav(NAV); h = mapa.res / 2
    import numpy as np

    def ocup_summit(d, l):
        x, y, _ = G.de_puerta(d, l, 0.0)
        return bool(np.any((np.abs(mapa.c[:, 0] - x) <= h) & (np.abs(mapa.c[:, 1] - y) <= h)))

    dc = M.a_puerta(-3.90, 1.25, 135.0); pp = M.a_puerta(-3.299, 0.649, 135.0)
    marcas = [(0.0, 0.0, "O"), (dc[0], dc[1], "C"), (pp[0], pp[1], "P")]
    print("\nLeyenda: # pared · . libre · O origen del marco de la puerta · C centro del vano de la pila (DOOR_C) · "
          "P punto previo nominal de la pila")
    print("Filas: d (m), arriba el lado B (d negativa), abajo el lado A. Columnas: l de %+.2f (izquierda) a %+.2f (derecha), paso %.2f m.\n"
          % (L_LIM[1], L_LIM[0], PASO))
    A = pinta(ocup_gemelo, marcas); B = pinta(ocup_summit, [(0.0, 0.0, "O")])
    print("%-58s | %s" % ("GEMELO (lab.world) en el marco calibrado del G1", "SUMMIT (mapa de Nav2) en su propio marco"))
    for a, b in zip(A, B):
        print("%-58s | %s" % (a, b[7:]))

    # hueco a lo largo de l, fila a fila de d: primera pared a cada lado de l = 0 (o del centro del hueco si l = 0 está tapado)
    print("\nHueco libre que contiene l = 0, por filas de d (borde izquierdo, borde derecho, ancho, centro):")
    print("   d      GEMELO                               SUMMIT")
    for i in range(int(round((0.60 - (-1.10)) / PASO)) + 1):
        d = -1.10 + i * PASO; txt = []
        for oc in (ocup_gemelo, ocup_summit):
            if oc(d, 0.0):
                txt.append("l = 0 tapado                      "); continue
            li = 0.0
            while li < 1.5 and not oc(d, li + 0.01):
                li += 0.01
            ld = 0.0
            while ld > -1.5 and not oc(d, ld - 0.01):
                ld -= 0.01
            if li >= 1.5 or ld <= -1.5:
                txt.append("abierto (sin pared a < 1,5 m)     ")
            else:
                txt.append("[%+.2f, %+.2f] ancho %.2f centro %+.2f" % (li, ld, li - ld, (li + ld) / 2))
        print("  %+5.2f  %s   %s" % (d, txt[0], txt[1]))


if __name__ == "__main__":
    main()
