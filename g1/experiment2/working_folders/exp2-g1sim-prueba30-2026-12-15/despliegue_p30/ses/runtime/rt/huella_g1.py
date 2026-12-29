#!/usr/bin/env python3
"""Ronda 3 · la holgura con la CAJA DEL G1 sobre el mismo mapa de la oficina · 3-dic-2026 (revisión del plan, grave 4).

Hasta la ronda 2, el estado del G1, la guarda común y «colocable» medían con la huella del Summit (0,722 × 0,613 m), porque
rt/geometria.MapaNav.lados lleva esa huella en tres constantes del módulo (HL, HW, ESQ_LOC, l.17–18). Aquí NO se reinventa
nada: es el mismo cálculo que eventos/eventos_ronda3.py (sha256 cce1b8a5…, l.143–154 y l.219–223) usó para los eventos de S3:

  · rt/geometria.MapaNav.lados tal cual (copia literal de analiza_rc.Celdas.lados), sobre las mismas celdas del mapa de Nav2 de
    la oficina (rbk_2026_09_17_16_23_20) y con el mismo paso al mapa (rt/geometria.de_puerta);
  · sólo cambian, mientras dura la llamada, las tres constantes de la huella: las del cuerpo declarado. Al salir se restauran.

MapaHuella envuelve un MapaNav y DECLARA su caja (self.huella = (fondo, ancho)). La planta del G1 y rt/politicas.colocable piden un
mapa con la caja declarada: un MapaNav a secas (que mide con la del Summit sin decirlo) ya no vale. En el bucle de la ronda 3 se
usa UNA MapaHuella con HUELLA_G1 para el estado, la guarda común y «colocable», la misma para B1, C2 y C3.

Su memoria es suya y va por caja y pose: la de la ronda 2 (memo_holguras_nav.json) es de la huella del Summit y no se carga.

mapa_oficina(): el MapaNav con PIL (como hoy en gpuedge) o, si no hay PIL (el Mac), con el lector de PNG sin PIL de
eventos_ronda3.py (l.157–216, copiado). Las dos vías tienen que dar las mismas celdas: sha_celdas() lo compara el bucle con el acta.
"""
import contextlib
import hashlib
import os
import struct
import zlib

import numpy as np

from . import geometria as G

HUELLA_G1 = (0.30, 0.44)          # (fondo, ancho) m: la caja de colisión de g1_nav.urdf (paquete_calibracion.CUERPO, fase 11;
                                  # ENTRADAS_PERSONAS.md B, S3 «body box (0.30 × 0.44 m)»); la misma de eventos_S3.jsonl
HUELLA_SUMMIT = (round(2 * G.HL, 4), round(2 * G.HW, 4))      # (0,722, 0,613): SÓLO para la prueba de regresión con la ronda 2


# --- copia de eventos_ronda3.py l.143–154 (el módulo es aquí rt.geometria, el mismo que usa MapaNav.lados) ---------------------
@contextlib.contextmanager
def huella(fondo, ancho):
    """El MISMO cálculo de rt/geometria.MapaNav.lados con otra huella: sólo se cambian las tres constantes de la huella del
    módulo (HL, HW, ESQ_LOC, l.17–18) y se restauran al salir. lados() las lee en cada llamada."""
    viejo = (G.HL, G.HW, G.ESQ_LOC)
    hl, hw = fondo / 2.0, ancho / 2.0
    G.HL, G.HW = hl, hw
    G.ESQ_LOC = np.array([(hl, -hw), (hl, hw), (-hl, hw), (-hl, -hw)])
    try:
        yield
    finally:
        G.HL, G.HW, G.ESQ_LOC = viejo


class MapaHuella:
    """El mapa de Nav2 de la oficina con la holgura de UNA caja de cuerpo, declarada (self.huella = (fondo, ancho) en m).

    Da lo que piden la planta y el supervisor: lados_puerta(d, l, θ) → (holgura izquierda, holgura derecha), con memoria
    propia (por pose; la caja es fija en cada objeto), lados(x, y, yaw) en el mapa, res, ruta y sha()."""

    def __init__(self, mapa, huella_m, cuerpo):
        if not isinstance(mapa, G.MapaNav):
            raise TypeError("MapaHuella envuelve un rt/geometria.MapaNav, no %r" % type(mapa).__name__)
        fondo, ancho = (float(x) for x in huella_m)
        if not (0.0 < fondo < 2.0 and 0.0 < ancho < 2.0):
            raise ValueError("caja fuera de lo razonable: %r" % (huella_m,))
        self.mapa, self.huella, self.cuerpo = mapa, (fondo, ancho), str(cuerpo)
        self.res, self.ruta = mapa.res, mapa.ruta
        self._memo = {}

    def lados(self, x, y, yaw, radio=1.2):
        with huella(*self.huella):
            return self.mapa.lados(x, y, yaw, radio)

    def lados_puerta(self, d, l, th):
        """Como MapaNav.lados_puerta (l.101–108), con la caja declarada; la memoria es de este objeto y de su caja."""
        k = (float(d), float(l), float(th))
        if k not in self._memo:
            self._memo[k] = self.lados(*G.de_puerta(*k))
        return self._memo[k]

    def sha(self):
        return self.mapa.sha()

    def sha_celdas(self):
        return sha_celdas(self.mapa)

    def describe(self):
        return ("caja del %s, %.2f × %.2f m (fondo × ancho), sobre el mapa de Nav2 de la oficina %s (rt/geometria.MapaNav.lados "
                "con la huella del cuerpo; rt/huella_g1.py)" % (self.cuerpo, self.huella[0], self.huella[1],
                                                                os.path.basename(self.ruta)))

    def carga_memo(self, *a, **k):
        raise RuntimeError("sin memoria de disco: la de la ronda 2 (memo_holguras_nav.json) es de la huella del Summit")

    def __repr__(self):
        return "MapaHuella(%s, %.2f × %.2f m, %s)" % (self.cuerpo, self.huella[0], self.huella[1], os.path.basename(self.ruta))


def sha_celdas(mapa_nav):
    """Huella de las celdas ocupadas (centros, float64, en el orden de np.nonzero): la misma con PIL o sin él."""
    c = np.ascontiguousarray(mapa_nav.c, dtype=np.float64)
    return hashlib.sha256(c.tobytes()).hexdigest()


# --- copia de eventos_ronda3.py l.157–216 (lee_png_gris y mapa_nav), con open() en lugar de su abre() con vetos ------------------
def lee_png_gris(ruta):
    """PNG de 8 bits en gris sin entrelazar → array (alto, ancho) float32, como np.array(Image.open(r).convert("L"), float32)."""
    with open(ruta, "rb") as f:
        b = f.read()
    if b[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("no es un PNG")
    i, idat, ihdr = 8, b"", None
    while i < len(b):
        n, = struct.unpack(">I", b[i:i + 4])
        t, d = b[i + 4:i + 8], b[i + 8:i + 8 + n]
        if t == b"IHDR":
            ihdr = struct.unpack(">IIBBBBB", d)
        elif t == b"IDAT":
            idat += d
        elif t == b"IEND":
            break
        i += 12 + n
    w, h, bits, color, comp, filt, inter = ihdr
    if (bits, color, comp, filt, inter) != (8, 0, 0, 0, 0):
        raise ValueError("sólo PNG gris de 8 bits sin entrelazar: %r" % (ihdr,))
    raw = zlib.decompress(idat)
    filas, prev = [], bytearray(w)
    for y in range(h):
        f, s = raw[y * (w + 1)], bytearray(raw[y * (w + 1) + 1:(y + 1) * (w + 1)])
        for x in range(w):
            a = s[x - 1] if x else 0
            up = prev[x]
            c = prev[x - 1] if x else 0
            if f == 0:
                continue
            if f == 1:
                p = a
            elif f == 2:
                p = up
            elif f == 3:
                p = (a + up) >> 1
            elif f == 4:
                q = a + up - c
                pa, pb, pc = abs(q - a), abs(q - up), abs(q - c)
                p = a if (pa <= pb and pa <= pc) else (up if pb <= pc else c)
            else:
                raise ValueError("filtro PNG desconocido %d" % f)
            s[x] = (s[x] + p) & 255
        filas.append(s)
        prev = s
    return np.array([list(r) for r in filas], dtype=np.float32)


def mapa_nav_sin_pil(ruta_yaml):
    """Un rt/geometria.MapaNav con las MISMAS celdas que su __init__ (l.73–80), sin PIL: la imagen se lee con lee_png_gris."""
    y = G._yaml_simple(ruta_yaml)
    img = lee_png_gris(os.path.join(os.path.dirname(ruta_yaml), y["image"]))
    sol = np.flipud((255.0 - img) / 255.0 > y.get("occupied_thresh", 0.65))
    m = object.__new__(G.MapaNav)
    m.res = float(y["resolution"])
    ox, oy = y["origin"][:2]
    ii, jj = np.nonzero(sol)
    m.c = np.c_[ox + (jj + 0.5) * m.res, oy + (ii + 0.5) * m.res]
    m.ruta = ruta_yaml
    return m


def mapa_oficina(ruta_yaml):
    """(MapaNav, lector): con PIL, rt/geometria.MapaNav tal cual (lo de hoy en gpuedge); sin PIL, mapa_nav_sin_pil."""
    try:
        import PIL                                                    # noqa: F401
    except ImportError:
        return mapa_nav_sin_pil(ruta_yaml), "sin PIL (lee_png_gris de eventos_ronda3.py)"
    return G.MapaNav(ruta_yaml), "PIL (rt/geometria.MapaNav)"
