#!/usr/bin/env python3
"""C2.5 · métricas offline de §13.1 sobre una vista, con el modelo congelado (o adaptado) · 25-nov-2026.

  nice -n 15 .venv/bin/python evalua_c25.py --modelo DIR/c25_congelado.joblib --vista VISTA.jsonl [--salida X.json]
         [--acuerdo DECISIONES.jsonl]   # {"id":..., "acepta": 0|1} de C2 o C3 sobre los mismos ids (§13.1)
         [--d4-autorizado "motivo"]     # D4 se evalúa UNA vez, al final; nunca para revisar nada (§8)

Informa: precisión equilibrada, precisión, sensibilidad, especificidad, tasa de falsos positivos inseguros (FPR_unsafe del
docx, §19 ec. 48: aceptados que fallan / aceptados; «tasa_fp_inseguros» es el mismo número), tasa de falsos negativos,
Brier y ECE (10 cajas), con IC 95 % por bootstrap por celda (campo «grupo» o celda pseudo; 2000 remuestras, semilla
fija); y, como lectura secundaria, la tasa por categorías (comun/categorias.py). Sólo lee; no cambia el modelo.
"""
import _hilos  # noqa: F401  (antes que numpy)
import argparse, json, sys

import numpy as np

import c25_comun as K
from c25_modelo import carga

SEMILLA_BOOT = 20261128
B = 2000
CLAVES_IC = ("precision_equilibrada", "precision", "sensibilidad", "especificidad", "tasa_fp_inseguros",
             "tasa_falsos_negativos", "brier", "ece_10", "FPR_unsafe", "tasa_fp_inseguros_por_categoria")


def evalua(obj, filas):
    X = K.rasgos(filas); y, cat = K.etiquetas_y_cat(filas)
    p = obj.probabilidad(X); d = (p >= obj.umbral).astype(int)
    m = K.metricas(y, d, p, cat)
    g = K.grupos(filas); ug = np.unique(g); idx = {u: np.where(g == u)[0] for u in ug}
    rng = np.random.default_rng(SEMILLA_BOOT); M = {k: [] for k in CLAVES_IC}
    for _ in range(B):
        sel = np.concatenate([idx[u] for u in rng.choice(ug, size=len(ug), replace=True)])
        mb = K.metricas(y[sel], d[sel], p[sel], [cat[i] for i in sel])
        for k in CLAVES_IC:
            M[k].append(mb[k])
    ic = {}
    for k in CLAVES_IC:
        v = np.array([x for x in M[k] if x is not None and not np.isnan(x)])
        ic[k] = [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))] if len(v) else None
    return m, ic, d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modelo", required=True); ap.add_argument("--vista", required=True)
    ap.add_argument("--salida"); ap.add_argument("--acuerdo"); ap.add_argument("--d4-autorizado", default=None)
    a = ap.parse_args()
    filas, excl = K.lee_vista(a.vista, permite_d4=bool(a.d4_autorizado))
    obj = carga(a.modelo)
    m, ic, d = evalua(obj, filas)
    out = dict(hora=K.hora(), modelo=a.modelo, modelo_sha256=K.sha256_fichero(a.modelo), vista_sha256=K.sha256_fichero(a.vista),
               excluidos=excl, umbral=obj.umbral, metricas=m, ic95_bootstrap_por_celda=ic,
               d4_autorizado=a.d4_autorizado,
               nota="IC por bootstrap de celdas; la unidad es la celda, no el ensayo (§8, §18).")
    if a.acuerdo:
        dec = {}
        for l in open(a.acuerdo):
            if l.strip():
                r = json.loads(l); dec[r["id"]] = int(r["acepta"])
        comunes = [i for i, f in enumerate(filas) if f["id"] in dec]
        out["acuerdo_con_c25"] = K.acuerdo([dec[filas[i]["id"]] for i in comunes], d[comunes])
        out["acuerdo_con_c25"]["sin_decision_externa"] = len(filas) - len(comunes)
    s = json.dumps(K.json_limpio(out), indent=1, ensure_ascii=False)
    if a.salida:
        open(a.salida, "w").write(s + "\n")
    print(s)


if __name__ == "__main__":
    main()
