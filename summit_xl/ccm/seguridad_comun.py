"""Capa de seguridad común del Summit: la misma para C1, C2 y C3, fuera de toda condición. 3-oct-2026.

Son las dos paradas que cruza_vano.py llevaba dentro, con los mismos umbrales, sacadas de la habilidad (Renxi, 30-sep:
la rutina de cruce no puede llevar la decisión). Cada vez que para, lo dice: el v5.4 cuenta el rescate de la
seguridad (SMGD exige NoSafetyShieldRescue), así que una parada de aquí es un dato, no un detalle.

- OBSTACULO: ≥ 5 retornos en el pasillo frontal en dos barridos seguidos (un atípico suelto no para).
- SIN_HOLGURA: la holgura robusta de algún lado por debajo de 15 mm en dos barridos seguidos.

Hoy corre en el mismo proceso que la habilidad, en el banco. La independencia de verdad (otro proceso, y la seta por
hardware) queda pendiente para el robot: está escrito para poder moverlo sin tocar la habilidad.
"""
import math

from evidencia_vano import holgura_lado, pasillo_frontal

PASILLO_N, HOLGURA_MIN = 5, 0.015


class SeguridadComun:
    def __init__(self):
        self.front_prev = 0
        self.sin_holg = 0
        self.intervenciones = []

    def revisa(self, pts, t):
        """Devuelve None si deja seguir, o el motivo de la parada (y lo apunta)."""
        n = pasillo_frontal(pts)
        if n >= PASILLO_N and self.front_prev >= PASILLO_N:
            return self._para("OBSTACULO", t, {"n_front": n})
        self.front_prev = n
        hi, hd = holgura_lado(pts, +1), holgura_lado(pts, -1)
        vals = [h for h in (hi, hd) if not math.isnan(h)]
        if vals and min(vals) < HOLGURA_MIN:
            self.sin_holg += 1
            if self.sin_holg >= 2:
                return self._para("SIN_HOLGURA", t, {"holgura_min_m": round(min(vals), 4)})
        else:
            self.sin_holg = 0
        return None

    def _para(self, motivo, t, det):
        self.intervenciones.append({"t": t, "motivo": motivo, **det})
        return motivo
