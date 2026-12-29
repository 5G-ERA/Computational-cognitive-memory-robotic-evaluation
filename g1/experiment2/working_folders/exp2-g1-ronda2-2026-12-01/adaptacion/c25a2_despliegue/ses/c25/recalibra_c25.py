#!/usr/bin/env python3
"""C2.5-A · recalibración de pocos datos de §17.2, declarada ANTES de tener datos reales · 25-nov-2026.

  nice -n 15 .venv/bin/python recalibra_c25.py --modelo DIR/c25_congelado.joblib --calibracion VISTA_D6.jsonl
         --salida DIR_ADAPTADO [--prefijo K] [--estabilidad VISTA_D3.jsonl]

MÉTODO DECLARADO (REC_C25_V1): «Bayesian updating» + «coordinate-offset correction» de la lista de §17.2, a la vez y con
priores fijados ahora:
    p_A(x) = σ( a + b · logit p_0(x − δ) ),   δ = (δ_d, δ_l, δ_θ) sólo en los tres rasgos de pose estimada
  · p_0 = probabilidad calibrada del C2.5 congelado (cualquier familia: el método no toca el interior del modelo).
  · Estimación MAP con priores normales centrados en «no cambiar nada»:
        a ~ N(0, 1²)   ·   log b ~ N(0, 0,5²), b ∈ [0,25, 4]   (b > 0: la recalibración nunca invierte el orden)
        δ_d ~ N(0, 0,10²) en ±0,20 m · δ_l ~ N(0, 0,05²) en ±0,10 m · δ_θ ~ N(0, 5²) en ±10°
    Los topes son los de C3-A en §17.3 (traslación ±0,20 / ±0,10 m, rumbo ±10°), para que C2.5-A y C3-A puedan mover lo
    mismo; las desviaciones típicas, la mitad del tope. [H, para Renxi: son ilustrativos del protocolo y míos.]
  · Búsqueda determinista: rejilla 9×9×9 de δ (pasos 0,05 m, 0,025 m, 2,5°) con (a, log b) optimizados dentro por L-BFGS-B
    para cada δ; después una rejilla fina 5×5×5 (paso/4) alrededor del mejor. Sin azar. Sirve para modelos escalonados
    (bosque, isotónica), donde el gradiente en δ es cero.
  · El UMBRAL se queda el congelado (no hay datos para reelegirlo con seguridad). C2.5-A sigue siendo un clasificador
    numérico: no construye región ni pose (§17.2).
  · Se informa además, SIN usarlo, M0 = sólo (a, b) con δ = 0, para ver qué parte del cambio es de desplazamiento.
  · --prefijo K (§20): usa los K primeros registros en orden de recogida (campo «orden» si lo hay; si no, el del fichero).
  · El núcleo (priores, topes, búsqueda) vive en rec_c25.py y es el MISMO que usa real/adaptacion/adaptacion.py
    (arreglo O-3 del 25-nov: antes había dos implementaciones con topes y optimizador distintos).
"""
import _hilos  # noqa: F401  (antes que numpy)
import argparse, json, math, os

import numpy as np

import c25_comun as K
import rec_c25 as REC
from c25_modelo import C25Adaptado, carga, guarda

METODO, PRIOR, TOPES, PASOS = REC.METODO, REC.PRIOR, REC.TOPES, REC.PASOS
_ajusta_ab = REC.ajusta_ab


def _z(base, X, dl):
    return REC.z_desplazado(base.probabilidad, X, dl)


def map_completo(base, X, y):
    return REC.map_completo(base.probabilidad, X, y)


def logloss(p, y):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modelo", required=True); ap.add_argument("--calibracion", required=True)
    ap.add_argument("--salida", required=True); ap.add_argument("--prefijo", type=int, default=None)
    ap.add_argument("--estabilidad", default=None, help="vista sobre la que contar decisiones que cambian (p. ej. D3)")
    a = ap.parse_args()
    os.makedirs(a.salida, exist_ok=True)
    base = carga(a.modelo)
    filas, excl = K.lee_vista(a.calibracion)
    if all("orden" in r for r in filas):
        filas = sorted(filas, key=lambda r: r["orden"])
    if a.prefijo:
        filas = filas[: a.prefijo]
    X = K.rasgos(filas); y, cat = K.etiquetas_y_cat(filas)
    f, dl, ab = map_completo(base, X, y)
    adap = C25Adaptado(base, ab[0], math.exp(ab[1]), dl, METODO)
    ab0, f0 = _ajusta_ab(_z(base, X, (0, 0, 0)), y)
    m0 = C25Adaptado(base, ab0[0], math.exp(ab0[1]), (0, 0, 0), "M0_solo_ab")
    p_base, p_ad, p_m0 = base.probabilidad(X), adap.probabilidad(X), m0.probabilidad(X)
    tag = "k%03d" % len(filas) if a.prefijo else "completo"
    ruta = os.path.join(a.salida, "c25A_%s.joblib" % tag); guarda(adap, ruta)
    out = dict(metodo=METODO, hora=K.hora(), modelo_base=a.modelo, modelo_base_sha256=K.sha256_fichero(a.modelo),
               calibracion=dict(fichero=os.path.abspath(a.calibracion), sha256=K.sha256_fichero(a.calibracion),
                                n=len(filas), exitos=int(y.sum()), fallos=int((y == 0).sum()), excluidos=excl,
                                prefijo=a.prefijo, ids=[r["id"] for r in filas],
                                aviso_16_3=None if (y.sum() >= 5 and (y == 0).sum() >= 5) else
                                "menos de 5 éxitos o 5 fallos: §16.3 no se cumple; el resultado lo sostienen los priores"),
               priores=PRIOR, topes=dict(d=TOPES["d"], l=TOPES["l"], th=TOPES["th"], a=TOPES["a"], b=[0.25, 4.0]),
               map=dict(a=float(ab[0]), b=math.exp(ab[1]), delta_d=dl[0], delta_l=dl[1], delta_theta=dl[2],
                        objetivo=f, en_tope=REC.en_tope(dl)),
               nucleo=dict(fichero="rec_c25.py", sha256=K.sha256_fichero(os.path.join(os.path.dirname(os.path.abspath(__file__)), "rec_c25.py"))),
               umbral=base.umbral, umbral_nota="el congelado, sin reelegir",
               ajuste_calibracion=dict(logloss_congelado=logloss(p_base, y), logloss_adaptado=logloss(p_ad, y),
                                       logloss_M0=logloss(p_m0, y), metricas_congelado=K.metricas(y, base.decide(X), p_base, cat),
                                       metricas_adaptado=K.metricas(y, adap.decide(X), p_ad, cat)),
               M0_informativo=dict(a=float(ab0[0]), b=math.exp(ab0[1]), objetivo=f0),
               adaptado=dict(fichero=os.path.basename(ruta), sha256=K.sha256_fichero(ruta)))
    if a.estabilidad:
        fs, _ = K.lee_vista(a.estabilidad); Xs = K.rasgos(fs)
        d0, d1 = base.decide(Xs), adap.decide(Xs)
        out["estabilidad"] = dict(vista_sha256=K.sha256_fichero(a.estabilidad), n=len(fs),
                                  decisiones_que_cambian=float((d0 != d1).mean()),
                                  acepta_congelado=float(d0.mean()), acepta_adaptado=float(d1.mean()))
    json.dump(K.json_limpio(out), open(os.path.join(a.salida, "C25A_%s.json" % tag), "w"), indent=1, ensure_ascii=False)
    print(json.dumps(K.json_limpio(dict(map=out["map"], n=len(filas), logloss=out["ajuste_calibracion"]["logloss_congelado"],
                                        logloss_adaptado=out["ajuste_calibracion"]["logloss_adaptado"],
                                        estabilidad=out.get("estabilidad"))), ensure_ascii=False))


if __name__ == "__main__":
    main()
