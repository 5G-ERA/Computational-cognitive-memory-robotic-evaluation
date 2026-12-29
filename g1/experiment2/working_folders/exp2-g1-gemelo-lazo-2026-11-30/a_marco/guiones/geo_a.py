#!/usr/bin/env python3
"""Geometría de mapas para el constructor A · 30-nov-2026. Sólo numpy. Nada del cuerpo del G1.

Tres mapas de la misma puerta, cada uno como lista de RECTÁNGULOS ocupados (cx, cy, hx, hy) alineados con sus ejes:
  nav   = mapa de Nav2 del Summit (septiembre), celdas de 0,05 m, en el mapa del Summit   [rt/geometria.MapaNav]
  ref   = summit/ref_map_g1.json (junio), puntos en rejilla de 0,05 m, en el mapa del G1   [un cuadrado de 0,05 por punto]
  mundo = lab.world, cajas de colisión, en el mundo del gemelo (= mapa del G1)

Un marco de la puerta es (ox, oy, psi): origen y dirección de cruce. Mismo convenio que marco_g1.Marco y que
rt/geometria.a_puerta: d + antes de la puerta, l + a la izquierda, θ + girando a la izquierda.
El marco de la puerta del Summit en SU mapa es (O_x, O_y, −90°) [C rt/geometria.py:16 y 22-27].
"""
import json, math, os, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun_a as K
import numpy as np


# ------------------------------------------------------------------------------------------------ carga de mapas
def rects_mundo():
    C, ncol, nplug = K.lee_cajas()
    assert all(c["yaw"] == 0.0 and c["roll"] == 0.0 and c["pitch"] == 0.0 for c in C), "hay cajas giradas"
    return np.array([[c["cx"], c["cy"], c["sx"] / 2.0, c["sy"] / 2.0] for c in C], float), C


def rects_ref():
    P = np.array(json.load(open(K.REFMAP))["points"], float)
    return np.c_[P, np.full(len(P), 0.025), np.full(len(P), 0.025)]


def rects_nav():
    sys.path.insert(0, K.RT)
    from rt import geometria as G            # librería congelada: sólo se importa
    mp = G.MapaNav(K.NAV)
    h = mp.res / 2.0
    return np.c_[mp.c, np.full(len(mp.c), h), np.full(len(mp.c), h)], G, mp


def marco_summit(G):
    return (G.O[0], G.O[1], -90.0)


# ------------------------------------------------------------------------------------------------ marcos
def a_puerta(F, X, Y):
    c, s = math.cos(math.radians(F[2])), math.sin(math.radians(F[2]))
    dx, dy = np.asarray(X) - F[0], np.asarray(Y) - F[1]
    return -(dx * c + dy * s), -dx * s + dy * c


def de_puerta(F, D, L):
    c, s = math.cos(math.radians(F[2])), math.sin(math.radians(F[2]))
    D, L = np.asarray(D), np.asarray(L)
    return F[0] - D * c - L * s, F[1] - D * s + L * c


def mueve(F, a_lo_largo=0.0, de_lado=0.0, giro=0.0):
    """Marco nuevo: origen corrido `a_lo_largo` m en d (+ = hacia A, antes de la puerta) y `de_lado` m en l (+ = a la
    izquierda) del marco F, y eje girado `giro` grados (+ = a la izquierda)."""
    x, y = de_puerta(F, a_lo_largo, de_lado)
    return (float(x), float(y), F[2] + giro)


def diferencia(F, Fref):
    """Origen de F en el marco Fref (d, l) y diferencia de eje (grados)."""
    d, l = a_puerta(Fref, F[0], F[1])
    return float(d), float(l), K.env(F[2] - Fref[2])


# ------------------------------------------------------------------------------------------------ ocupación
def cerca(R, x, y, radio):
    return R[np.hypot(R[:, 0] - x, R[:, 1] - y) < radio]


def ocupado(R, X, Y, tol=1e-9):
    """¿Cae cada punto (X, Y) dentro de algún rectángulo? Por trozos, para no llenar la memoria."""
    X = np.asarray(X, float).ravel(); Y = np.asarray(Y, float).ravel(); out = np.zeros(len(X), bool)
    for i in range(0, len(X), 4000):
        x = X[i:i + 4000, None]; y = Y[i:i + 4000, None]
        out[i:i + 4000] = np.any((np.abs(x - R[None, :, 0]) <= R[None, :, 2] + tol) & (np.abs(y - R[None, :, 1]) <= R[None, :, 3] + tol), axis=1)
    return out


def dist_a_rects(R, X, Y):
    """Distancia de cada punto al rectángulo más cercano (0 dentro)."""
    X = np.asarray(X, float).ravel(); Y = np.asarray(Y, float).ravel(); out = np.zeros(len(X))
    for i in range(0, len(X), 4000):
        x = X[i:i + 4000, None]; y = Y[i:i + 4000, None]
        dx = np.maximum(np.abs(x - R[None, :, 0]) - R[None, :, 2], 0.0); dy = np.maximum(np.abs(y - R[None, :, 1]) - R[None, :, 3], 0.0)
        out[i:i + 4000] = np.hypot(dx, dy).min(axis=1)
    return out


def rejilla_puerta(R, F, dv, lv):
    """Ocupación en una rejilla del marco de la puerta: matriz [len(dv), len(lv)] de bool."""
    DD, LL = np.meshgrid(dv, lv, indexing="ij")
    X, Y = de_puerta(F, DD, LL)
    return ocupado(R, X, Y).reshape(DD.shape)


def dibuja(occ, dv, lv, marcas=()):
    """Rejilla de caracteres: filas = d (de la primera a la última de dv), columnas = l (de lv). marcas: (d, l, letra)."""
    out = []
    pd = abs(dv[1] - dv[0]) / 2.0; pl = abs(lv[1] - lv[0]) / 2.0
    for i, d in enumerate(dv):
        fila = ["#" if o else "." for o in occ[i]]
        for (md, ml, ch) in marcas:
            if abs(d - md) <= pd + 1e-9:
                j = int(np.argmin(np.abs(lv - ml)))
                if abs(lv[j] - ml) <= pl + 1e-9:
                    fila[j] = ch
        out.append("%+5.2f %s" % (d, "".join(fila)))
    regla = "".join("|" if abs(v * 2 - round(v * 2)) < 1e-6 else " " for v in lv)
    out.append("      " + regla + "   (| = cada 0,5 m de l; l de %+.2f a %+.2f)" % (lv[0], lv[-1]))
    return out


# ------------------------------------------------------------------------------------------------ hueco y paso
def perfil_libre(R, F, dv, lc=0.0, lmax=2.2, paso=0.005):
    """Para cada d: intervalo libre en l que contiene lc. Devuelve lista de (d, l_der, l_izq) o (d, None, None) si lc está
    ocupado. l_der = borde derecho (l menor), l_izq = borde izquierdo (l mayor); ±inf si no hay pared hasta lmax."""
    lv = np.arange(-lmax, lmax + 1e-9, paso); out = []
    occ = rejilla_puerta(R, F, np.asarray(dv, float), lv)
    i0 = int(np.argmin(np.abs(lv - lc)))
    for k, d in enumerate(dv):
        o = occ[k]
        if o[i0]:
            out.append((float(d), None, None)); continue
        izq = np.nonzero(o[i0:])[0]; der = np.nonzero(o[:i0][::-1])[0]
        li = float(lv[i0 + izq[0]] - paso / 2) if len(izq) else float("inf")
        ld = float(lv[i0 - 1 - der[0]] + paso / 2) if len(der) else float("-inf")
        out.append((float(d), ld, li))
    return out


def cara_hacia_A(R, F, lv, d_desde=0.9, d_hasta=-0.6, paso=0.005):
    """Para cada l: la d mayor (lo primero que se toca viniendo de A) en la que hay pared, buscando de d_desde hacia
    d_hasta. nan si no hay."""
    dv = np.arange(d_desde, d_hasta - 1e-9, -paso)
    occ = rejilla_puerta(R, F, dv, np.asarray(lv, float))
    out = np.full(len(lv), np.nan)
    for j in range(len(lv)):
        k = np.nonzero(occ[:, j])[0]
        if len(k):
            out[j] = dv[k[0]] + paso / 2
    return out


# ------------------------------------------------------------------------------------------------ casado
class Campo:
    """Campo de distancias a un conjunto de rectángulos, en una rejilla (para casar rápido)."""

    def __init__(self, R, x0, x1, y0, y1, res=0.01):
        self.x0, self.y0, self.res = x0, y0, res
        self.xs = np.arange(x0, x1 + 1e-9, res); self.ys = np.arange(y0, y1 + 1e-9, res)
        XX, YY = np.meshgrid(self.xs, self.ys, indexing="ij")
        self.D = dist_a_rects(R, XX, YY).reshape(XX.shape)

    def en(self, X, Y, fuera=9.0):
        i = np.rint((np.asarray(X) - self.x0) / self.res).astype(int); j = np.rint((np.asarray(Y) - self.y0) / self.res).astype(int)
        ok = (i >= 0) & (i < self.D.shape[0]) & (j >= 0) & (j < self.D.shape[1])
        out = np.full(np.shape(X), fuera, float)
        out[ok] = self.D[i[ok], j[ok]]
        return out


def puntos_de(R, paso=0.05):
    """Puntos de muestra dentro de cada rectángulo, separados `paso` (para rectángulos de 0,05: su centro)."""
    P = []
    for cx, cy, hx, hy in R:
        nx = max(1, int(round(2 * hx / paso))); ny = max(1, int(round(2 * hy / paso)))
        xs = cx - hx + (np.arange(nx) + 0.5) * (2 * hx / nx); ys = cy - hy + (np.arange(ny) + 0.5) * (2 * hy / ny)
        XX, YY = np.meshgrid(xs, ys, indexing="ij"); P.append(np.c_[XX.ravel(), YY.ravel()])
    return np.concatenate(P)


class Casado:
    """Casa un mapa del G1/gemelo (rectángulos Rg, en su marco) con el de Nav2 del Summit (Rs, en el suyo).
    Un marco candidato F = (ox, oy, psi) del gemelo dice: «el marco de la puerta del Summit, puesto aquí».
    Coste = media de las dos direcciones de la distancia al vecino más cercano, recortada a `tope` m:
       · cada punto del gemelo a menos de `ventana` m del origen F, llevado al marco de la puerta → distancia a la pared
         del Summit más cercana;   · cada celda del Summit a menos de `ventana` m de su origen → distancia a la pared del
         gemelo más cercana."""

    def __init__(self, Rg, Rs, Fs, F0, ventana=2.0, tope=0.30, paso_puntos=0.05):
        self.Fs, self.ventana, self.tope = Fs, ventana, tope
        # Summit en su marco de puerta (d, l): rectángulos alineados (su marco está alineado con su mapa)
        ds, ls = a_puerta(Fs, Rs[:, 0], Rs[:, 1])
        Rs_p = np.c_[ds, ls, Rs[:, 3], Rs[:, 2]]             # en (d, l): medio lado en d = hy, en l = hx (eje −y)
        m = np.hypot(ds, ls) < ventana + 1.0
        self.campo_s = Campo(Rs_p[m], -ventana - 0.8, ventana + 0.8, -ventana - 0.8, ventana + 0.8)
        self.Ps = np.c_[ds, ls][np.hypot(ds, ls) < ventana]   # celdas del Summit dentro de la ventana (d, l)
        Rg_c = cerca(Rg, F0[0], F0[1], ventana + 1.8)
        self.campo_g = Campo(Rg_c, F0[0] - ventana - 1.6, F0[0] + ventana + 1.6, F0[1] - ventana - 1.6, F0[1] + ventana + 1.6)
        self.Pg = puntos_de(Rg_c, paso_puntos)

    def coste(self, F, partes=False):
        d, l = a_puerta(F, self.Pg[:, 0], self.Pg[:, 1])
        m = np.hypot(d, l) < self.ventana
        if m.sum() < 20:
            return 9.0
        c1 = np.minimum(self.campo_s.en(d[m], l[m]), self.tope).mean()
        x, y = de_puerta(F, self.Ps[:, 0], self.Ps[:, 1])
        c2 = np.minimum(self.campo_g.en(x, y), self.tope).mean()
        return (c1, c2, int(m.sum()), len(self.Ps)) if partes else 0.5 * (c1 + c2)

    def busca(self, F0, giros, largos, lados):
        """Mejor marco en la rejilla (giro °, a lo largo m, de lado m) alrededor de F0."""
        mejor = (9.0, None, None)
        for g in giros:
            for a in largos:
                for b in lados:
                    F = mueve(F0, a, b, g); c = self.coste(F)
                    if c < mejor[0]:
                        mejor = (c, F, (float(g), float(a), float(b)))
        return mejor

    def afina(self, F0):
        """De grueso a fino alrededor de F0. Devuelve (coste, F)."""
        c, F, _ = self.busca(F0, np.arange(-12, 12.01, 1.0), np.arange(-0.6, 0.601, 0.05), np.arange(-0.6, 0.601, 0.05))
        c, F, _ = self.busca(F, np.arange(-1.5, 1.51, 0.25), np.arange(-0.08, 0.0801, 0.02), np.arange(-0.08, 0.0801, 0.02))
        c, F, _ = self.busca(F, np.arange(-0.3, 0.301, 0.05), np.arange(-0.02, 0.0201, 0.005), np.arange(-0.02, 0.0201, 0.005))
        return c, F

    def banda(self, F, c0, sube=1.10):
        """Cuánto se puede mover cada componente (las otras quietas) sin que el coste pase de sube × c0."""
        out = {}
        for nombre, paso, tope, f in (("a_lo_largo_m", 0.005, 0.6, lambda v: mueve(F, v, 0, 0)), ("de_lado_m", 0.005, 0.6, lambda v: mueve(F, 0, v, 0)),
                                      ("giro_deg", 0.1, 20.0, lambda v: mueve(F, 0, 0, v))):
            lim = []
            for sg in (-1, 1):
                v = 0.0
                while abs(v) < tope and self.coste(f(v + sg * paso)) <= sube * c0:
                    v += sg * paso
                lim.append(round(v, 3))
            out[nombre] = lim
        return out


# ------------------------------------------------------------------------------------------------ medidas de la puerta
def grosor_material(R, F, la, lb, d_desde=0.60, d_hasta=-0.60, paso=0.005):
    """Para cada l del tramo: de la cara que mira a A hasta donde acaba el material seguido (m). Devuelve la lista."""
    lv = np.arange(la, lb + 1e-9, 0.01); dv = np.arange(d_desde, d_hasta - 1e-9, -paso)
    occ = rejilla_puerta(R, F, dv, lv); out = []
    for j in range(len(lv)):
        k = np.nonzero(occ[:, j])[0]
        if not len(k):
            continue
        i = k[0]
        while i + 1 < len(dv) and occ[i + 1, j]:
            i += 1
        out.append((i - k[0] + 1) * paso)
    return out


def medidas_puerta(R, F, lc=None):
    """Las mismas medidas para cualquier mapa, en su marco de la puerta F. Todo en metros."""
    dv = np.round(np.arange(0.60, -1.60 - 1e-9, -0.01), 3)
    P0 = perfil_libre(R, F, dv, lc=0.0)

    def tramo(P, umbral):
        e = [(d, a, b) for (d, a, b) in P if a is not None and np.isfinite(a) and np.isfinite(b) and (b - a) < umbral and -0.45 <= d <= 0.60]
        if not e:
            return None
        mn = min(e, key=lambda t: t[2] - t[1])
        return dict(umbral=umbral, d_cara_entrada=round(max(t[0] for t in e) + 0.005, 3), d_cara_salida=round(min(t[0] for t in e) - 0.005, 3),
                    grosor=round(max(t[0] for t in e) - min(t[0] for t in e) + 0.01, 3), ancho_min=round(mn[2] - mn[1], 3), en_d=mn[0],
                    l_der=round(mn[1], 3), l_izq=round(mn[2], 3), centro_l=round((mn[1] + mn[2]) / 2, 3))
    e90 = tramo(P0, 0.90); e80 = tramo(P0, 0.80)
    lc = e90["centro_l"] if lc is None else lc
    P = perfil_libre(R, F, dv, lc=lc)
    # paso de detrás: desde el final del estrechamiento hasta que el ancho libre pasa de 1,30 m (o no hay pared)
    paso_, fin = [], None
    for (d, a, b) in P:
        if d > e90["d_cara_salida"]:
            continue
        if a is None:
            fin = d; break
        w = b - a
        if not np.isfinite(w) or w >= 1.30:
            fin = d; break
        paso_.append((d, a, b))
    anchos = [b - a for (_, a, b) in paso_]
    # pared de frente, a la izquierda del eje: primer d (más allá del marco) en que el borde izquierdo libre baja de lc + 0,20
    # (la pared izquierda del paso queda a lc + 0,30 o más: no la confunde)
    frente = None
    for (d, a, b) in P:
        if d > e90["d_cara_salida"] - 0.30:
            continue
        if a is None or b < lc + 0.20:
            frente = d; break
    return dict(estrechamiento_090=e90, estrechamiento_080=e80, l_centro_usado=lc,
                paso=dict(d_fin=None if fin is None else round(fin + 0.005, 3), n=len(paso_),
                          ancho_mediana=None if not anchos else round(float(np.median(anchos)), 3),
                          ancho_min=None if not anchos else round(float(min(anchos)), 3), ancho_max=None if not anchos else round(float(max(anchos)), 3),
                          l_der_mediana=None if not paso_ else round(float(np.median([a for (_, a, _) in paso_])), 3),
                          l_izq_mediana=None if not paso_ else round(float(np.median([b for (_, _, b) in paso_])), 3),
                          fondo_desde_la_cara_de_entrada=None if fin is None else round(e90["d_cara_entrada"] - (fin + 0.005), 3),
                          fondo_desde_el_final_del_marco=None if fin is None else round(e90["d_cara_salida"] - (fin + 0.005), 3)),
                pared_de_frente_izquierda_d=None if frente is None else round(frente + 0.005, 3),
                grosor_material_derecha=_resumen(grosor_material(R, F, -0.70, -0.40)), grosor_material_izquierda=_resumen(grosor_material(R, F, 0.42, 0.62)),
                perfil=[(d, None if a is None else (round(a, 3) if np.isfinite(a) else None), None if b is None else (round(b, 3) if np.isfinite(b) else None)) for (d, a, b) in P])


def _resumen(v):
    if not v:
        return None
    v = np.asarray(v, float)
    return dict(n=int(len(v)), min=round(float(v.min()), 3), mediana=round(float(np.median(v)), 3), max=round(float(v.max()), 3))


def rejilla_gruesa(R, F, dv, lv, sub=5):
    """Ocupación por casillas: una casilla está ocupada si lo está alguno de sus sub×sub puntos interiores."""
    pd = abs(dv[1] - dv[0]); pl = abs(lv[1] - lv[0])
    off = (np.arange(sub) + 0.5) / sub - 0.5
    occ = np.zeros((len(dv), len(lv)), bool)
    for a in off:
        for b in off:
            occ |= rejilla_puerta(R, F, np.asarray(dv) + a * pd, np.asarray(lv) + b * pl)
    return occ
