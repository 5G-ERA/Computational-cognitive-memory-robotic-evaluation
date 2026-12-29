#!/usr/bin/env python3
"""C2.5 · calibradores y el objeto congelado (lo que se carga para clasificar) · 25-nov-2026."""
import math

import joblib
import numpy as np
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression

from candidatos import puntuacion

EPS = 1e-6
METODOS_CAL = ("ninguna", "sigmoide", "isotonica")   # orden de simplicidad


def logit(p):
    p = np.clip(np.asarray(p, float), EPS, 1 - EPS)
    return np.log(p / (1 - p))


class Calibrador:
    """ninguna: la probabilidad del modelo tal cual (sólo familias probabilistas).
    sigmoide: Platt, p = σ(A·z + B) con z = logit(p_modelo) o la función de decisión (SVM); casi sin regularizar.
    isotonica: regresión isotónica creciente sobre la puntuación, recortada a [0,1] fuera de rango."""

    def __init__(self, metodo, probabilista):
        self.metodo, self.probabilista = metodo, probabilista
        self.params = {}

    def _z(self, s):
        return logit(s) if self.probabilista else np.asarray(s, float)

    def ajusta(self, s, y):
        y = np.asarray(y, int)
        if self.metodo == "ninguna":
            if not self.probabilista:
                raise ValueError("sin calibración sólo para familias probabilistas")
        elif self.metodo == "sigmoide":
            lr = LogisticRegression(C=1e6, max_iter=10000).fit(self._z(s).reshape(-1, 1), y)
            self.params = dict(A=float(lr.coef_[0, 0]), B=float(lr.intercept_[0]))
        elif self.metodo == "isotonica":
            iso = IsotonicRegression(y_min=0.0, y_max=1.0, increasing=True, out_of_bounds="clip").fit(
                np.asarray(s, float), y)
            self.params = dict(x=[float(v) for v in iso.X_thresholds_], y=[float(v) for v in iso.y_thresholds_])
            self._iso = iso
        else:
            raise ValueError(self.metodo)
        return self

    def aplica(self, s):
        s = np.asarray(s, float)
        if self.metodo == "ninguna":
            return np.clip(s, 0.0, 1.0)
        if self.metodo == "sigmoide":
            z = self.params["A"] * self._z(s) + self.params["B"]
            return 1.0 / (1.0 + np.exp(-z))
        return np.interp(s, self.params["x"], self.params["y"])  # = isotónica con out_of_bounds clip


class C25Congelado:
    """Lo que §10.4 congela: rasgos, escalado y modelo (en el pipeline), calibración y umbral."""

    def __init__(self, modelo, candidato, calibrador, umbral, features_version):
        self.modelo, self.candidato, self.calibrador = modelo, candidato, calibrador
        self.umbral, self.features_version = float(umbral), features_version

    def probabilidad(self, X):
        return self.calibrador.aplica(puntuacion(self.modelo, self.candidato, np.asarray(X, float)))

    def decide(self, X):
        """1 = «asociado a éxito» (C2.5 no da pose objetivo ni región: §3.2, §10.4)."""
        return (self.probabilidad(X) >= self.umbral).astype(int)


class C25Adaptado:
    """C2.5-A (§17.2): el congelado con una recalibración de pocos datos encima. Sigue siendo un clasificador numérico.
    p_A(x) = σ(a + b · logit p_0(x − δ)), δ = (δ_d, δ_l, δ_θ) sólo sobre los tres rasgos de pose; umbral el congelado."""

    def __init__(self, base, a, b, delta, metodo):
        self.base, self.a, self.b, self.delta, self.metodo = base, float(a), float(b), np.asarray(delta, float), metodo
        self.umbral = base.umbral

    def probabilidad(self, X):
        import rec_c25  # núcleo único de REC_C25_V1 (O-3): la misma fórmula que real/adaptacion
        return rec_c25.aplica(self.base.probabilidad, X, self.a, self.b, self.delta)

    def decide(self, X):
        return (self.probabilidad(X) >= self.umbral).astype(int)


def guarda(obj, ruta):
    joblib.dump(obj, ruta, compress=3)


def carga(ruta):
    return joblib.load(ruta)
