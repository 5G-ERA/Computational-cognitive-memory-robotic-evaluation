"""Evidencia del vano medida en el láser, sacada de controlador/cruza_vano.py (Renxi, 30-sep: descomponer). 3-oct-2026.

Funciones puras, sin ROS y sin decisión: miden y devuelven. Las tres primeras son las de cruza_vano.py con la misma
lógica y los mismos números (la regresión en el banco lo comprueba); la cuarta es nueva.

- detecta_vano(pts): la geometría del vano vista en vivo, (x_vano, y_centro, ancho, rumbo_del_eje) en el marco del
  robot, o None. Es la versión en vivo de la capacidad «geometría de la puerta».
- holgura_lado(pts, signo): holgura de un lado contra el RECTÁNGULO de la huella, 3.er punto más próximo.
- pasillo_frontal(pts): retornos en el pasillo de delante del morro.
- holgura_barrido(pts, vano, largo): NUEVA. La holgura de BARRIDO de verdad: la huella llevada a lo largo del eje del
  vano, desde la proyección del robot sobre el eje, y la menor distancia punto–rectángulo en todo ese recorrido
  (3.er punto más próximo en cada pose). Lo que cruza_vano.py medía era la holgura en la pose ACTUAL, no barrida.
  El tramo barrido es el RECORRIDO PREVISTO: por defecto, hasta que la cola de la huella sale del vano (medio largo
  + 0,12 m pasado el punto del vano, que es la mitad de la losa); con `largo`, como mucho esos metros desde el robot. Corregido el 3-oct: la
  primera versión barría un metro fijo pasado el vano y chocaba con el mueble de detrás de la puerta del banco,
  por donde el robot nunca pasa (daba 0,0 con 50 mm reales).
Los puntos van en el marco del robot (x adelante), con el origen en el centro de la huella.
"""
import math

import numpy as np

MEDIO_ANCHO, MEDIO_LARGO = 0.3065, 0.361
FRENTE = 0.25


def detecta_vano(p):
    reb = []
    for x0 in np.arange(0.0, 1.6, 0.05):
        m = (p[:, 0] >= x0 - 0.05) & (p[:, 0] < x0 + 0.10) & (np.abs(p[:, 1]) < 1.0)
        yi = p[m & (p[:, 1] > 0.05), 1]
        yd = -p[m & (p[:, 1] < -0.05), 1]
        if len(yi) >= 2 and len(yd) >= 2:
            li = float(np.sort(yi)[1]) if len(yi) > 2 else float(yi.min())
            ld = float(np.sort(yd)[1]) if len(yd) > 2 else float(yd.min())
            if 0.62 <= li + ld <= 1.0:
                reb.append((x0 + 0.025, (li - ld) / 2, li + ld))
    if len(reb) < 2:
        return None
    reb = np.array(reb)
    xv, yc, ancho = float(np.median(reb[:, 0])), float(np.median(reb[:, 1])), float(np.median(reb[:, 2]))
    m = (np.abs(p[:, 0] - xv) < 0.25) & (np.abs(p[:, 1] - yc) > ancho / 2 - 0.03) & (np.abs(p[:, 1] - yc) < ancho / 2 + 0.7)
    q = p[m]
    if (q[:, 1] > yc).sum() < 6 or (q[:, 1] < yc).sum() < 6:
        return None
    pend = 0.0
    for _ in range(3):
        A = np.stack([np.ones(len(q)), q[:, 1]], axis=1)
        c, pend = np.linalg.lstsq(A, q[:, 0], rcond=None)[0]
        res = np.abs(q[:, 0] - (c + pend * q[:, 1]))
        q = q[res <= max(0.03, np.percentile(res, 75))]
        if len(q) < 8:
            return None
    return xv, yc, ancho, -math.atan(pend)


def _dist_rect(q, medio_largo=MEDIO_LARGO, medio_ancho=MEDIO_ANCHO):
    return np.hypot(np.maximum(np.abs(q[:, 0]) - medio_largo, 0.0), np.maximum(np.abs(q[:, 1]) - medio_ancho, 0.0))


def holgura_lado(p, signo):
    m = (signo * p[:, 1] > 0.10) & (np.abs(p[:, 0]) < MEDIO_LARGO + 0.5) & (np.abs(p[:, 1]) < 1.0)
    if m.sum() < 6:
        return float("nan")
    return float(np.sort(_dist_rect(p[m]))[2])


def pasillo_frontal(p, frente=FRENTE):
    return int(((p[:, 0] > MEDIO_LARGO + 0.03) & (p[:, 0] < MEDIO_LARGO + frente)
                & (np.abs(p[:, 1]) < MEDIO_ANCHO - 0.03)).sum())


SALIDA_COLA = 0.12   # el punto del vano es la MITAD de la losa: medio fondo de jamba (0,15 m en el mapa del Summit) + 0,045 de margen


def holgura_barrido(p, vano, largo=None, paso=0.05):
    """Mínima holgura de la huella barrida por el eje del vano a lo largo del recorrido previsto.
    vano = salida de detecta_vano, o None. largo = metros máximos desde el robot (None: hasta que sale la cola).
    Devuelve (holgura_m, s_del_minimo) o (nan, nan) si no hay vano o no hay puntos cerca del recorrido."""
    if vano is None or len(p) < 6:
        return float("nan"), float("nan")
    xv, yc, _, rumbo = vano
    ux, uy = math.cos(rumbo), math.sin(rumbo)
    s0 = -(xv * ux + yc * uy)             # proyección del robot (origen) sobre el eje, relativa al punto del vano
    fin = MEDIO_LARGO + SALIDA_COLA
    if largo is not None:
        fin = min(fin, s0 + largo)
    peor, s_peor = float("inf"), float("nan")
    for s in np.arange(s0, fin + paso / 2, paso):     # de la proyección del robot al final del recorrido previsto
        cx, cy = xv + s * ux, yc + s * uy        # pose del centro sobre el eje, con el rumbo del eje
        dx, dy = p[:, 0] - cx, p[:, 1] - cy
        lx, ly = dx * ux + dy * uy, -dx * uy + dy * ux
        cerca = (np.abs(lx) < MEDIO_LARGO + 0.5) & (np.abs(ly) < MEDIO_ANCHO + 0.5)
        if cerca.sum() < 3:
            continue
        d = np.sort(_dist_rect(np.column_stack([lx[cerca], ly[cerca]])))[2]
        if d < peor:
            peor, s_peor = float(d), float(s)
    return (peor, s_peor) if math.isfinite(peor) else (float("nan"), float("nan"))
