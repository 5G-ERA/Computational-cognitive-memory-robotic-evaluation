#!/usr/bin/env python3
"""Geometría de la interfaz común (fase 7, §12) · 25-nov-2026.

Todo en información DEL ROBOT: mapa de Nav2 (rbk_2026_09_17_16_23_20, 5 cm) y pose ESTIMADA. Nunca el mundo ni la verdad.

  · marco de la puerta (§4) = el de huella_b1.py / ensayo.py [C]: origen (1,7375, −4,275), d = y − O_y (positivo antes de la
    puerta), l = x − O_x, θ = yaw + 90° (θ = 0 mirando a la puerta).
  · huella sin padding 0,722 × 0,613 m (HL, HW de huella_b1.py) [C].
  · lados(): copia LITERAL de analiza_rc.Celdas.lados (holgura izquierda/derecha de la vista de política), para que las
    holguras de un candidato se calculen igual que las de los registros. La igualdad se prueba en pruebas/ [M].
  · holgura_min(): min(izquierda, derecha) (incluye obstáculos delante y detrás, que caen a un lado u otro del eje).
"""
import math, os
import numpy as np

O = (1.7375, -4.275)
HL, HW = 0.361, 0.3065
ESQ_LOC = np.array([(HL, -HW), (HL, HW), (-HL, HW), (-HL, -HW)])
SEMI_DIAG = math.hypot(HL, HW)


def de_puerta(d, l, th):
    return O[0] + l, O[1] + d, -90.0 + th


def a_puerta(x, y, yaw):
    return y - O[1], x - O[0], (yaw + 90.0 + 180.0) % 360.0 - 180.0


def dif_ang(a, b):
    return (a - b + 180.0) % 360.0 - 180.0


def esquinas(x, y, yaw):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return np.c_[x + ESQ_LOC[:, 0] * c - ESQ_LOC[:, 1] * s, y + ESQ_LOC[:, 0] * s + ESQ_LOC[:, 1] * c]


def _yaml_simple(ruta):
    """Lector mínimo del yaml de map_server (image, resolution, origin, occupied_thresh). Sin PyYAML en el Mac."""
    try:
        import yaml
        return yaml.safe_load(open(ruta))
    except ImportError:
        return _yaml_manual(ruta)


def _yaml_manual(ruta):
    out, clave_lista = {}, None
    for l in open(ruta):
        l = l.rstrip("\n")
        if not l.strip():
            continue
        if l.lstrip().startswith("- ") and clave_lista:
            out[clave_lista].append(float(l.strip()[2:])); continue
        k, _, v = l.partition(":"); k = k.strip(); v = v.strip()
        if v == "":
            out[k] = []; clave_lista = k; continue
        clave_lista = None
        if v.startswith("["):
            out[k] = [float(x) for x in v.strip("[]").split(",")]
        else:
            try:
                out[k] = float(v) if any(ch in v for ch in ".e") else int(v)
            except ValueError:
                out[k] = v
    return out


class MapaNav:
    """Celdas ocupadas del mapa de Nav2, como analiza_rc.Celdas."""

    def __init__(self, ruta):
        from PIL import Image
        y = _yaml_simple(ruta)
        img = np.array(Image.open(os.path.join(os.path.dirname(ruta), y["image"])).convert("L"), dtype=np.float32)
        sol = np.flipud((255.0 - img) / 255.0 > y.get("occupied_thresh", 0.65))
        self.res = float(y["resolution"]); ox, oy = y["origin"][:2]
        ii, jj = np.nonzero(sol); self.c = np.c_[ox + (jj + 0.5) * self.res, oy + (ii + 0.5) * self.res]
        self.ruta = ruta

    # --- copia literal de analiza_rc.Celdas.lados (guiones_final/analiza_rc.py, sha b7065b31…) -------------------------
    def lados(self, x, y, yaw, radio=1.2):
        h = self.res / 2; C = self.c[np.hypot(self.c[:, 0] - x, self.c[:, 1] - y) < radio]
        if len(C) == 0:
            return None, None
        cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        lyc = -(C[:, 0] - x) * sy + (C[:, 1] - y) * cy
        E = esquinas(x, y, yaw); res = []
        for lado in (lyc > 0, lyc < 0):
            S = C[lado]
            if len(S) == 0:
                res.append(None); continue
            V = np.concatenate([S + np.array([dx, dy]) for dx in (-h, h) for dy in (-h, h)])
            dx, dy = V[:, 0] - x, V[:, 1] - y; lx, ly = dx * cy + dy * sy, -dx * sy + dy * cy
            d1 = np.hypot(np.maximum(np.abs(lx) - HL, 0), np.maximum(np.abs(ly) - HW, 0)).min()
            d2 = min(np.hypot(np.maximum(np.abs(e[0] - S[:, 0]) - h, 0), np.maximum(np.abs(e[1] - S[:, 1]) - h, 0)).min() for e in E)
            res.append(round(float(min(d1, d2)), 4))
        return res[0], res[1]

    def lados_puerta(self, d, l, th):
        """Con memoria: la holgura sólo depende de la pose y del mapa, no del estado (permite recorrer la rejilla densa)."""
        k = (float(d), float(l), float(th))                 # clave exacta: la holgura de un estado real no se redondea
        if not hasattr(self, "_memo"):
            self._memo = {}
        if k not in self._memo:
            self._memo[k] = self.lados(*de_puerta(*k))
        return self._memo[k]

    def sha(self):
        import hashlib
        h = hashlib.sha256()
        for f in (self.ruta, os.path.join(os.path.dirname(self.ruta), _yaml_simple(self.ruta)["image"])):
            h.update(open(f, "rb").read())
        return h.hexdigest()

    def carga_memo(self, ruta):
        """Memoria de holguras en disco (json), válida sólo para el mismo mapa (sha)."""
        import json
        if os.path.exists(ruta):
            M = json.load(open(ruta))
            if M.get("sha_mapa") == self.sha():
                self._memo = {tuple(k): tuple(v) for k, v in M["memo"]}
                return len(self._memo)
        return 0

    def guarda_memo(self, ruta):
        import json
        json.dump(dict(sha_mapa=self.sha(), memo=[[list(k), list(v)] for k, v in getattr(self, "_memo", {}).items()]), open(ruta, "w"))

    # --- holgura de un BARRIDO de poses (vectorizada; misma métrica exacta rectángulo–cuadrado) --------------------------
    def holgura_barrido(self, P, radio_extra=0.25):
        """P: array (n, 3) de poses del mapa (x, y, yaw°). Devuelve la holgura mínima de la huella sin padding a las celdas
        ocupadas en todas las poses (distancia exacta rectángulo–cuadrado, 0 si se solapan)."""
        P = np.asarray(P, float)
        if len(P) == 0:
            return 9.0
        lo = P[:, :2].min(0) - SEMI_DIAG - radio_extra; hi = P[:, :2].max(0) + SEMI_DIAG + radio_extra
        m = (self.c[:, 0] > lo[0]) & (self.c[:, 0] < hi[0]) & (self.c[:, 1] > lo[1]) & (self.c[:, 1] < hi[1])
        C = self.c[m]
        if len(C) == 0:
            return 9.0
        h = self.res / 2
        V = np.concatenate([C + np.array([dx, dy]) for dx in (-h, h) for dy in (-h, h)])      # vértices de las celdas
        mejor = 9.0
        for i0 in range(0, len(P), 64):
            Q = P[i0:i0 + 64]
            cy = np.cos(np.radians(Q[:, 2]))[:, None]; sy = np.sin(np.radians(Q[:, 2]))[:, None]
            dx = V[None, :, 0] - Q[:, 0:1]; dy = V[None, :, 1] - Q[:, 1:2]
            lx = dx * cy + dy * sy; ly = -dx * sy + dy * cy
            d1 = np.hypot(np.maximum(np.abs(lx) - HL, 0), np.maximum(np.abs(ly) - HW, 0)).min()
            ex = Q[:, 0:1] + ESQ_LOC[None, :, 0] * cy - ESQ_LOC[None, :, 1] * sy                 # (n, 4)
            ey = Q[:, 1:2] + ESQ_LOC[None, :, 0] * sy + ESQ_LOC[None, :, 1] * cy
            ddx = np.maximum(np.abs(ex.reshape(-1, 1) - C[None, :, 0]) - h, 0)
            ddy = np.maximum(np.abs(ey.reshape(-1, 1) - C[None, :, 1]) - h, 0)
            d2 = np.hypot(ddx, ddy).min()
            mejor = min(mejor, float(d1), float(d2))
            if mejor <= 0.0:
                return 0.0
        return mejor
