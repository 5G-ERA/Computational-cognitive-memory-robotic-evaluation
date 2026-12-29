#!/usr/bin/env python3
"""Integración con el artefacto REAL de C2.5 (c25_modelo.C25Congelado, sklearn) sobre datos SINTÉTICOS · 25-nov-2026.
Corre con el venv de c25 (tiene sklearn y joblib; no tiene PIL → mapa de prueba sin imagen):
  cd runtime && nice -n 15 ../c25/.venv/bin/python pruebas/prueba_c25_real.py
"""
import json, os, sys, tempfile
import numpy as np

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, R)
C25 = os.path.join(R, "..", "c25"); sys.path.insert(0, C25)
from rt import politicas as PO, supervisor as S, config as CF, carga as CA
import candidatos, c25_modelo

SEMILLA = 20261125


class MapaPlano:
    """Mapa de prueba: holgura constante (0,10 m). Sólo para la integración del clasificador."""
    def lados_puerta(self, d, l, t):
        return (0.10, 0.10)

    def holgura_barrido(self, P):
        return 0.10


def main():
    rng = np.random.default_rng(SEMILLA); n = 600
    d = rng.uniform(0.47, 0.80, n); l = rng.uniform(-0.19, 0.19, n); t = rng.uniform(-18, 18, n)
    sp = rng.uniform(0.01, 0.06, n); sth = rng.uniform(0.5, 3.0, n); cl = rng.uniform(0.02, 0.3, n); cr = rng.uniform(0.02, 0.3, n)
    X = np.c_[d, l, t, sp, sth, cl, cr]
    y = ((np.abs(l + 0.004 * t) < 0.05) & (d > 0.55)).astype(int) ^ (rng.uniform(size=n) < 0.05)      # INVENTADO
    cand = candidatos.candidatos()[2]                                    # logística grado 2, C = 1 (escalado estándar)
    mod = candidatos.construye(cand).fit(X, y)
    cal = c25_modelo.Calibrador("ninguna", True).ajusta(candidatos.puntuacion(mod, cand, X), y)
    C = c25_modelo.C25Congelado(mod, cand, cal, 0.5, "F_C25_V1")
    with tempfile.TemporaryDirectory() as td:
        f = os.path.join(td, "c25.joblib"); c25_modelo.guarda(C, f)
        cfg = CF.valores(); rango = dict(d=[0.47, 0.80], l=[-0.19, 0.19], th=[-18.0, 18.0])
        pol, usados, _ = CA.carga("C2.5", [f], cfg, rango, estricto=False)   # RONDA 5: artefacto inventado, sin C25_CONGELADO.json
        mp = MapaPlano(); res = []; n_obj = 0
        for i in range(40):
            e = dict(est_d=float(rng.uniform(0.5, 0.8)), est_l=float(rng.uniform(-0.15, 0.15)), est_theta=float(rng.uniform(-15, 15)),
                     cov_xx=4e-4, cov_xy=0.0, cov_yy=4e-4, cov_yawyaw=3e-4, left_clearance=0.10, right_clearance=0.10,
                     approach_velocity=0.0, angular_velocity=0.0)
            ctx = S.contexto(e, mp, cfg, rango)
            dec = pol.decide(e, ctx); Xe = PO.rasgos_c25([e]); dir_ = int(C.decide(Xe)[0])
            # I161/I162: sin búsqueda, C2.5 sólo dice Cross o Abort en la posición dada
            res.append((dec["accion"] == PO.CROSS) == bool(dir_) and dec["accion"] in (PO.CROSS, PO.ABORT))
            dec_b = pol.decide(e, S.contexto(e, mp, dict(cfg, c25_busqueda=True), rango))   # si Renxi pide la búsqueda
            if dec_b["accion"] == PO.TARGET:
                eo = PO.estado_en(dec_b["objetivo"], e, mp); n_obj += 1
                assert C.probabilidad(PO.rasgos_c25([eo]))[0] >= C.umbral
        print(json.dumps(dict(pasa=all(res), n=len(res), cross_coincide_con_decide=sum(res), objetivos_con_busqueda_p_ge_umbral=n_obj, sha_artefacto=list(usados.values())[0][:16])))
        sys.exit(0 if all(res) else 1)


if __name__ == "__main__":
    main()
