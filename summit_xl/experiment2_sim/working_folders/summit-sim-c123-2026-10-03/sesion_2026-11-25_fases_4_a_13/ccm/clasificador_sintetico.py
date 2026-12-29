#!/usr/bin/env python3
"""C2.5 SINTÉTICO con la interfaz que espera ccm.py (CCM_LISTO.md §3) · SÓLO para pruebas · 25-nov-2026.

No es C2.5 ni se parece a lo que elegirá D3: es una función conocida para poder comprobar el CCM contra la verdad.
Configuración en JSON:
  regiones   : [{centro [d,l,θ], semi [sd,sl,sθ], acople (grados por metro: θ_c = θ + acople·(l − l_c)), peso}]
               p_región = peso / (1 + exp(k (q − 1))),  q = Σ ((x − c)/semi)²  con θ medido respecto a θ_c(l)
  base, k    : p mínima y pendiente
  penal      : {c, factor}: si min(left, right) < c, p ← p·factor (el clasificador «ve» la holgura)
  artefactos : bultos gaussianos sólo del clasificador (no de la verdad): peso·exp(−q)
  umbral     : t* (lo que en el real elige D3, §10.3)
  calibracion_d3 : {ece, n} o null (entonces ccm.py la calcula con --vista-d3)
"""
import hashlib, json, math

CAMPOS = ("est_d", "est_l", "est_theta", "left_clearance", "right_clearance", "cov_xx")


def _q(d, l, t, R):
    cd, cl, ct = R["centro"]; sd, sl, st = R["semi"]
    tc = ct + R.get("acople", 0.0) * (l - cl)
    return ((d - cd) / sd) ** 2 + ((l - cl) / sl) ** 2 + ((t - tc) / st) ** 2


def p_verdad(cfg, d, l, t, izq, der, con_artefactos=False):
    p = cfg["base"]
    for R in cfg["regiones"]:
        z = cfg["k"] * (_q(d, l, t, R) - 1.0)
        p += R["peso"] / (1.0 + math.exp(min(z, 700.0)))
    h = min(1.2 if izq is None else izq, 1.2 if der is None else der)
    if h < cfg["penal"]["c"]:
        p *= cfg["penal"]["factor"]
    if con_artefactos:
        for A in cfg.get("artefactos", []):
            p += A["peso"] * math.exp(-_q(d, l, t, A))
    return max(0.0, min(0.99, p))


class Sintetico:
    caracteristicas = list(CAMPOS)

    def __init__(self, cfg, sha):
        self.cfg = cfg; self.umbral = cfg["umbral"]; self.calibracion_d3 = cfg.get("calibracion_d3"); self.sha256 = sha

    def prob(self, filas):
        return [p_verdad(self.cfg, r["est_d"], r["est_l"], r["est_theta"], r["left_clearance"], r["right_clearance"], True)
                for r in filas]


def carga(ruta):
    raw = open(ruta, "rb").read()
    return Sintetico(json.loads(raw), hashlib.sha256(raw).hexdigest())
