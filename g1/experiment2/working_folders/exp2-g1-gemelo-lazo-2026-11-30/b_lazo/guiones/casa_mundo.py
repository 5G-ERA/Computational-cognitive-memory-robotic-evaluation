#!/usr/bin/python3 -I
"""Constructor B · medida en seco (30-nov-2026): ¿con qué origen y eje las PAREDES DEL GEMELO (lab.world) caen sobre el
mapa de Nav2 del Summit? Es la misma pregunta que contestó anoche la calibración del G1 real, hecha aquí al gemelo.

NO es una calibración nueva ni se aplica a nada: es un número para saber cuánto se parece el mundo del gemelo al marco
aprobado para el robot real. Sólo mapa y coordenadas; nada del cuerpo. Sin ROS, sin red.

Método: puntos del contorno de las cajas de lab.world a menos de R m de la puerta → marco candidato (ox, oy, psi) → distancia
de cada punto a la celda ocupada más cercana del mapa del Summit (en el marco del Summit), recortada a TOPE. Coste = media.
Sólo en un sentido (gemelo → Summit): el gemelo no tiene muebles y tiene la puerta «carvada», así que al Summit le sobran
celdas que el gemelo no tiene.

    /usr/bin/python3 -I -B casa_mundo.py > ../salidas/casa_mundo.txt
"""
import sys
sys.dont_write_bytecode = True
import math, os, re, site, json
if site.getusersitepackages() not in sys.path:
    sys.path.append(site.getusersitepackages())
import numpy as np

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

TOPE = 0.30
PASO_REJ = 0.01
LIM = 3.2


def contorno():
    t = open(MUNDO).read()
    pat = re.compile(r'<collision name="c_w\d+"><pose>([-\d.e ]+)</pose><geometry><box><size>([-\d.e ]+)</size>')
    P = []
    for pose, size in pat.findall(t):
        p = [float(v) for v in pose.split()]; s = [float(v) for v in size.split()]
        cx, cy, sx, sy = p[0], p[1], s[0], s[1]
        nx = max(2, int(round(sx / 0.025)) + 1); ny = max(2, int(round(sy / 0.025)) + 1)
        for x in np.linspace(cx - sx / 2, cx + sx / 2, nx):
            P.append((x, cy - sy / 2)); P.append((x, cy + sy / 2))
        for y in np.linspace(cy - sy / 2, cy + sy / 2, ny):
            P.append((cx - sx / 2, y)); P.append((cx + sx / 2, y))
    return np.array(P)


def rejilla_distancias(S):
    """Distancia (recortada) de cada nudo de una rejilla fina en el marco del Summit a la celda ocupada más cercana."""
    ax = np.arange(-LIM, LIM + 1e-9, PASO_REJ)
    D = np.empty((len(ax), len(ax)), np.float32)
    for i in range(0, len(ax), 40):
        dd = ax[i:i + 40][:, None, None]; ll = ax[None, :, None]
        D[i:i + 40] = np.sqrt((dd - S[None, None, :, 0]) ** 2 + (ll - S[None, None, :, 1]) ** 2).min(2)
    return ax, np.minimum(D, TOPE)


def coste(Pm, ox, oy, psi, ax, D):
    c, s = math.cos(math.radians(psi)), math.sin(math.radians(psi))
    dx, dy = Pm[:, 0] - ox, Pm[:, 1] - oy
    d = -(dx * c + dy * s); l = -dx * s + dy * c
    i = np.clip(np.rint((d + LIM) / PASO_REJ).astype(int), 0, len(ax) - 1)
    j = np.clip(np.rint((l + LIM) / PASO_REJ).astype(int), 0, len(ax) - 1)
    fuera = (np.abs(d) > LIM) | (np.abs(l) > LIM)
    v = D[i, j].astype(float); v[fuera] = TOPE
    return float(v.mean())


def main():
    M = marco_g1.marco("AB")
    mapa = G.MapaNav(NAV)
    # celdas del Summit en SU marco de la puerta (d, l)
    Sd = mapa.c[:, 1] - G.O[1]; Sl = mapa.c[:, 0] - G.O[0]
    S = np.c_[Sd, Sl]; S = S[(np.abs(S[:, 0]) < LIM + 0.5) & (np.abs(S[:, 1]) < LIM + 0.5)]
    ax, D = rejilla_distancias(S.astype(np.float32))
    P = contorno()
    print("lab.world: %d puntos de contorno · mapa del Summit: %d celdas ocupadas en la ventana" % (len(P), len(S)))
    out = {}
    for R in (1.5, 2.0, 2.5):
        Pm = P[np.hypot(P[:, 0] - M.ox, P[:, 1] - M.oy) < R]
        c0 = coste(Pm, M.ox, M.oy, M.psi, ax, D)
        mejor = (c0, M.ox, M.oy, M.psi)
        for paso_xy, paso_psi, amp_xy, amp_psi in ((0.05, 1.0, 0.6, 14.0), (0.01, 0.25, 0.08, 1.5)):
            _, bx, by, bp = mejor
            for psi in np.arange(bp - amp_psi, bp + amp_psi + 1e-9, paso_psi):
                for ox in np.arange(bx - amp_xy, bx + amp_xy + 1e-9, paso_xy):
                    for oy in np.arange(by - amp_xy, by + amp_xy + 1e-9, paso_xy):
                        k = coste(Pm, ox, oy, psi, ax, D)
                        if k < mejor[0]:
                            mejor = (k, float(ox), float(oy), float(psi))
        k, ox, oy, psi = mejor
        # el origen encontrado, visto en el marco aprobado: cuánto se corre a lo largo (d) y de lado (l)
        dd, ll, _ = M.a_puerta(ox, oy, psi)
        # banda del 10 %: cuánto se puede mover cada componente sin que el coste suba más de un 10 %
        c_, s_ = math.cos(math.radians(psi)), math.sin(math.radians(psi))
        banda = {}
        for nombre, f in (("a lo largo", lambda t: (ox - t * c_, oy - t * s_, psi)), ("de lado", lambda t: (ox - t * s_, oy + t * c_, psi)),
                          ("giro", lambda t: (ox, oy, psi + t))):
            lim = []
            for sg in (-1, 1):
                t = 0.0; paso = 0.01 if nombre != "giro" else 0.25
                while abs(t) < (0.6 if nombre != "giro" else 12) and coste(Pm, *f(t + sg * paso), ax, D) <= 1.10 * k:
                    t += sg * paso
                lim.append(round(t, 2))
            banda[nombre] = lim
        print("\nradio %.1f m alrededor del origen aprobado (%d puntos):" % (R, len(Pm)))
        print("  coste con el marco aprobado (%.3f; %.3f; %.1f°): %.4f m" % (M.ox, M.oy, M.psi, c0))
        print("  mejor marco para el GEMELO: origen (%.3f; %.3f) eje %.2f° → coste %.4f m" % (ox, oy, psi, k))
        print("  ese origen, visto en el marco aprobado: d %+.3f m (más = hacia A) · l %+.3f m (más = a la izquierda) · giro del eje %+.2f°"
              % (dd, ll, psi - M.psi))
        print("  banda del 10 %% del coste: a lo largo %s m · de lado %s m · giro %s°" % (banda["a lo largo"], banda["de lado"], banda["giro"]))
        out["R%.1f" % R] = dict(puntos=int(len(Pm)), coste_marco_aprobado=round(c0, 4), mejor=dict(ox=round(ox, 3), oy=round(oy, 3), psi=round(psi, 2), coste=round(k, 4)),
                                origen_en_marco_aprobado=dict(d=round(dd, 3), l=round(ll, 3), giro=round(psi - M.psi, 2)), banda_10=banda)
    json.dump(out, open(os.path.join(os.path.dirname(AQUI), "salidas", "casa_mundo.json"), "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
