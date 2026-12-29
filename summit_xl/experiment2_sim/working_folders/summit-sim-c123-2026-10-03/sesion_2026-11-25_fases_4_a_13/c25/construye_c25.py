#!/usr/bin/env python3
"""C2.5 · fase 5 (§10.1–§10.4): entrena en D2-A, ELIGE en D3 con una regla escrita antes, y congela · 25-nov-2026.

  nice -n 15 .venv/bin/python construye_c25.py --d2a VISTA_D2-A.jsonl --d3 VISTA_D3.jsonl --salida DIR_CONGELADO

Datos (§23): D2-A entrena; D3 elige y calibra; D2-B no se usa en C2.5 (la tabla de §23 dice «No»); D4 nunca.

REGLA DE SELECCIÓN (§10.3, «priority given to limiting unsafe false positives»), versión SEL_C25_V1:
  1. Cada candidato de candidatos.py se ajusta en D2-A con la semilla fija. Su puntuación cruda se calcula en D3.
  2. Para cada calibración (ninguna —sólo familias probabilistas—, sigmoide, isotónica) se obtienen probabilidades
     calibradas FUERA DE PLIEGUE en D3: GroupKFold de 5 por celda (campo «grupo» si la vista lo trae; si no, la celda de
     la rejilla de §7.1 más cercana a la pose estimada), el calibrador se ajusta en 4 pliegues y se aplica al quinto.
     Un pliegue con una sola clase invalida esa combinación.
  3. La RESTRICCIÓN es FPR_unsafe de §19 (ecuación 48 del .docx): «unsafe or failed accepted cases / all accepted
     cases» = FP / (TP + FP), sin mirar categorías (arreglo O-1 b del 25-nov; hasta entonces era FP inseguros / fallos
     inseguros, una lectura nuestra de cuando creíamos perdida la ecuación; hoy es sólo métrica secundaria).
  4. Umbrales t ∈ {0,50; 0,51; …; 0,99} sobre la probabilidad calibrada (nunca se acepta un estado con p < 0,5).
     Factible = FPR_unsafe ≤ ALFA y al menos un verdadero positivo. Para cada (candidato, calibración), t* = el menor t
     factible: la sensibilidad no crece con t, así que es el factible de más sensibilidad (FPR_unsafe no es monótona
     en t, por eso se recorren todos los t de menor a mayor y se toma el primero que cumple).
  5. R* = la mayor sensibilidad entre los factibles. Banda = sensibilidad ≥ R* − sqrt(R*(1−R*)/n_éxitos_D3) (un error
     típico: contra el ruido de elegir entre ~200 combinaciones con ~160 ensayos).
  6. Dentro de la banda, orden lexicográfico: menor tasa restringida → mayor precisión equilibrada → menor Brier →
     familia más simple → menor complejidad → calibración más simple → índice del candidato. Gana el primero.
  7. Si NADIE es factible: el de menor tasa restringida con TP ≥ 1 (luego mayor sensibilidad, Brier, simplicidad), y el
     congelado lleva «alfa_no_alcanzado: true» — hay que decírselo a Renxi antes de usarlo. Si ninguno acepta nada con
     p ≥ 0,5, no se congela y sale con error.
  8. Congelado: el modelo ajustado en D2-A (el mismo del paso 1), el calibrador reajustado con TODO D3, y t*.
"""
import _hilos  # noqa: F401  (antes que numpy)
import argparse, json, math, os, platform, sys, warnings

import numpy as np
import sklearn, scipy, joblib
from sklearn.model_selection import GroupKFold

import c25_comun as K
import candidatos as CA
from c25_modelo import METODOS_CAL, C25Congelado, Calibrador, guarda

REGLA = "SEL_C25_V1"
ALFA = 0.05                 # [H, para Renxi] tope de FPR_unsafe (aceptados que fallan / aceptados) en D3; el protocolo no da número
RESTRICCION = "FPR_unsafe"  # docx §19 ec. 48 (O-1 b)
UMBRALES = np.round(np.arange(0.50, 0.995, 0.01), 2)
N_PLIEGUES = 5
ARCHIVOS_CODIGO = ("_hilos.py", "c25_comun.py", "candidatos.py", "c25_modelo.py", "construye_c25.py", "evalua_c25.py",
                   "recalibra_c25.py", "rec_c25.py", "../comun/categorias.py")


def oof_calibrado(s, y, g, metodo, probabilista):
    p = np.full(len(y), np.nan)
    n_g = len(set(g))
    gkf = GroupKFold(n_splits=min(N_PLIEGUES, n_g))
    for tr, te in gkf.split(s, y, g):
        if len(set(y[tr])) < 2:
            return None
        cal = Calibrador(metodo, probabilista).ajusta(s[tr], y[tr])
        p[te] = cal.aplica(s[te])
    return p


def tasa_restringida(m, sobre=RESTRICCION):
    """La tasa que §10.3 limita: FPR_unsafe del .docx (ec. 48). Ya no depende de las categorías."""
    return m["FPR_unsafe"]


def clave_banda(r):
    c = r["cand"]
    return (r["tasa"], -r["m"]["precision_equilibrada"], r["m"]["brier"], CA.ORDEN_FAMILIA[c["familia"]],
            c["complejidad"], METODOS_CAL.index(r["cal"]), c["indice"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--d2a", required=True); ap.add_argument("--d3", required=True)
    ap.add_argument("--salida", required=True)
    ap.add_argument("--solo-familias", default=None, help="SÓLO PARA PRUEBAS: lista separada por comas")
    a = ap.parse_args()
    for r, debe in ((a.d2a, "d2-a"), (a.d3, "d3")):
        if "d2-b" in os.path.basename(r).lower():
            sys.exit("C2.5 no usa D2-B (§23)")
    if os.path.abspath(a.d2a) == os.path.abspath(a.d3):
        sys.exit("D2-A y D3 son el mismo fichero")
    os.makedirs(a.salida, exist_ok=True)
    inicio = K.hora()
    warnings.filterwarnings("ignore")

    F2, ex2 = K.lee_vista(a.d2a); F3, ex3 = K.lee_vista(a.d3)
    if set(r["id"] for r in F2) & set(r["id"] for r in F3):
        sys.exit("D2-A y D3 comparten ids")
    X2, X3 = K.rasgos(F2), K.rasgos(F3)
    y2, _ = K.etiquetas_y_cat(F2); y3, cat3 = K.etiquetas_y_cat(F3)
    g3 = K.grupos(F3)
    if len(set(y2)) < 2 or len(set(y3)) < 2:
        sys.exit("D2-A o D3 con una sola clase: C2.5 no se puede construir; se informa, no se fuerza")
    n_ins3 = sum(1 for yy, c in zip(y3, cat3) if yy == 0 and K.insegura(c))      # informativo (lectura secundaria)
    sobre = RESTRICCION

    cands = CA.candidatos()
    if a.solo_familias:
        fam = set(a.solo_familias.split(",")); cands = [c for c in cands if c["familia"] in fam]
    filas_sel, modelos, invalidos = [], {}, []
    for c in cands:
        try:
            mod = CA.construye(c).fit(X2, y2)
            s3 = CA.puntuacion(mod, c, X3)
        except Exception as e:                                         # se registra, no se esconde
            invalidos.append(dict(clave=c["clave"], motivo="ajuste: %s" % str(e)[:160])); continue
        modelos[c["clave"]] = (mod, s3)
        for metodo in METODOS_CAL:
            if metodo == "ninguna" and not c["probabilista"]:
                continue
            p = oof_calibrado(s3, y3, g3, metodo, c["probabilista"])
            if p is None:
                invalidos.append(dict(clave=c["clave"], cal=metodo, motivo="pliegue con una sola clase")); continue
            mejor = None
            for t in UMBRALES:
                m = K.metricas(y3, (p >= t).astype(int), p, cat3)
                tasa = tasa_restringida(m, sobre)
                if m["TP"] >= 1 and (not math.isnan(tasa)) and tasa <= ALFA:
                    mejor = (float(t), m, tasa); break
            # para el plan B (paso 7) guardamos también el umbral de menor tasa con TP ≥ 1
            plan_b = None
            for t in UMBRALES:
                m = K.metricas(y3, (p >= t).astype(int), p, cat3); tasa = tasa_restringida(m, sobre)
                if m["TP"] >= 1 and not math.isnan(tasa):
                    k = (tasa, -m["sensibilidad"])
                    if plan_b is None or k < plan_b[0]:
                        plan_b = (k, float(t), m, tasa)
            filas_sel.append(dict(cand=c, cal=metodo, factible=mejor is not None,
                                  t=mejor[0] if mejor else None, m=mejor[1] if mejor else None,
                                  tasa=mejor[2] if mejor else None,
                                  plan_b=None if plan_b is None else dict(t=plan_b[1], m=plan_b[2], tasa=plan_b[3])))

    fact = [r for r in filas_sel if r["factible"]]
    alfa_no = False
    if fact:
        R = max(r["m"]["sensibilidad"] for r in fact)
        n_pos = int(y3.sum()); se = math.sqrt(R * (1 - R) / n_pos) if n_pos else 0.0
        banda = [r for r in fact if r["m"]["sensibilidad"] >= R - se - 1e-12]
        gan = sorted(banda, key=clave_banda)[0]
        sel = dict(R_max=R, error_tipico=se, en_banda=len(banda), factibles=len(fact))
    else:
        alfa_no = True
        pb = [dict(r, t=r["plan_b"]["t"], m=r["plan_b"]["m"], tasa=r["plan_b"]["tasa"]) for r in filas_sel if r["plan_b"]]
        if not pb:
            sys.exit("Ningún candidato acepta ningún éxito de D3 con p ≥ 0,5: no se congela C2.5; se informa a Renxi")
        gan = sorted(pb, key=lambda r: (r["tasa"], -r["m"]["sensibilidad"], r["m"]["brier"],
                                        CA.ORDEN_FAMILIA[r["cand"]["familia"]], r["cand"]["complejidad"],
                                        METODOS_CAL.index(r["cal"]), r["cand"]["indice"]))[0]
        sel = dict(R_max=None, error_tipico=None, en_banda=0, factibles=0)

    c = gan["cand"]; mod, s3 = modelos[c["clave"]]
    cal = Calibrador(gan["cal"], c["probabilista"]).ajusta(s3, y3)            # paso 8: con todo D3
    obj = C25Congelado(mod, c, cal, gan["t"], K.FEATURES_VERSION)
    ruta_obj = os.path.join(a.salida, "c25_congelado.joblib"); guarda(obj, ruta_obj)
    p3_final = obj.probabilidad(X3)
    m3_final = K.metricas(y3, obj.decide(X3), p3_final, cat3)

    # tabla de selección completa (transparencia; nada se elige fuera de la regla)
    with open(os.path.join(a.salida, "seleccion_D3.jsonl"), "w") as f:
        for r in filas_sel:
            f.write(json.dumps(K.json_limpio(dict(
                clave=r["cand"]["clave"], familia=r["cand"]["familia"], escalado=r["cand"]["escalado"],
                hp=r["cand"]["hp"], calibracion=r["cal"], factible=r["factible"], umbral=r["t"], tasa_restringida=r["tasa"],
                metricas_oof=r["m"], plan_b=r["plan_b"])), ensure_ascii=False) + "\n")
    json.dump(invalidos, open(os.path.join(a.salida, "invalidos.json"), "w"), indent=1, ensure_ascii=False)

    aqui = os.path.dirname(os.path.abspath(__file__))
    man = dict(
        protocolo="§10.1–§10.4 · C2.5 fijo · regla %s" % REGLA, construido=inicio, terminado=K.hora(),
        rasgos=dict(version=K.FEATURES_VERSION, definiciones=[dict(nombre=n, unidad=u, def_=d) for n, u, d in K.FEATURES],
                    nota="los rasgos NO se nombran como pose de pre-cruce dentro de C2.5 (§10.1)"),
        escalado=dict(metodo=c["escalado"], params=_params_escalado(mod)),
        arquitectura=dict(familia=c["familia"], hp=c["hp"], clave=c["clave"], puntuacion="predict_proba" if c["probabilista"] else "decision_function"),
        parametros_modelo=_params_modelo(mod, c),
        calibracion=dict(metodo=cal.metodo, params=cal.params, ajustada_en="D3 completo"),
        umbral=dict(valor=gan["t"], regla=REGLA, alfa=ALFA, restriccion_sobre=sobre, definicion=K.DEF_FPR_UNSAFE,
                    fallos_inseguros_D3=n_ins3, categorias=K.CAT.declaracion(), alfa_no_alcanzado=alfa_no,
                    nota_H=("el mismo τ define la decisión de C2.5 (f ≥ τ ⇒ cross) y el alto éxito del CCM "
                            "(H_τ = {z : f(z) ≥ τ}, docx Step 11.1)")),
        seleccion=dict(sel, candidatos=len(cands), combinaciones=len(filas_sel), invalidos=len(invalidos),
                       ganador_metricas_oof_D3=gan["m"], d3_tras_congelar_en_muestra=m3_final,
                       aviso="las métricas en D3 están sesgadas al alza: D3 eligió. Las de verdad salen de D4 (§13.1)."),
        registros_entrenamiento=dict(fichero=os.path.abspath(a.d2a), sha256=K.sha256_fichero(a.d2a), n=len(F2),
                                     excluidos=ex2, exitos=int(y2.sum()), ids=[r["id"] for r in F2]),
        registros_seleccion=dict(fichero=os.path.abspath(a.d3), sha256=K.sha256_fichero(a.d3), n=len(F3), excluidos=ex3,
                                 exitos=int(y3.sum()), grupos=len(set(g3)),
                                 agrupacion="campo grupo" if "grupo" in F3[0] else "celda de rejilla más cercana a la pose estimada"),
        semillas=dict(SEMILLA_C25=CA.SEMILLA_C25, pliegues="GroupKFold determinista, %d" % N_PLIEGUES),
        software=dict(python=platform.python_version(), numpy=np.__version__, scipy=scipy.__version__,
                      sklearn=sklearn.__version__, joblib=joblib.__version__, plataforma=platform.platform()),
        codigo={f: K.sha256_fichero(os.path.join(aqui, f)) for f in ARCHIVOS_CODIGO if os.path.exists(os.path.join(aqui, f))},
        congelado=dict(fichero="c25_congelado.joblib", sha256=K.sha256_fichero(ruta_obj)),
        seleccion_tabla_sha256=K.sha256_fichero(os.path.join(a.salida, "seleccion_D3.jsonl")),
        limites="C2.5 es un clasificador numérico fijo: no da pose objetivo ni región conexa (§10.4, §25).")
    json.dump(K.json_limpio(man), open(os.path.join(a.salida, "C25_CONGELADO.json"), "w"), indent=1, ensure_ascii=False)
    os.chmod(ruta_obj, 0o444)
    print(json.dumps(K.json_limpio(dict(ganador=c["clave"], calibracion=cal.metodo, umbral=gan["t"], alfa_no_alcanzado=alfa_no,
                                        restriccion_sobre=sobre, factibles=sel["factibles"], en_banda=sel["en_banda"],
                                        oof_D3=dict((k, gan["m"][k]) for k in ("sensibilidad", "especificidad",
                                                     "FPR_unsafe", "tasa_fp_inseguros_por_categoria",
                                                     "tasa_falsos_positivos", "brier"))),
                     ), ensure_ascii=False))


def _params_escalado(mod):
    e = mod.named_steps["escala"]
    if hasattr(e, "mean_"):
        return dict(media=e.mean_.tolist(), escala=e.scale_.tolist())
    if hasattr(e, "center_"):
        return dict(centro=e.center_.tolist(), escala=e.scale_.tolist())
    return {}


def _params_modelo(mod, c):
    m = mod.named_steps["modelo"]
    if c["familia"] == "logistica":
        nombres = mod.named_steps["poli"].get_feature_names_out(list(K.NOMBRES)).tolist()
        e2 = mod.named_steps["escala2"]
        return dict(terminos=nombres, coef=m.coef_[0].tolist(), intercepto=float(m.intercept_[0]),
                    escala2_media=e2.mean_.tolist(), escala2_escala=e2.scale_.tolist())
    if c["familia"] == "gp":
        return dict(nucleo_aprendido=str(m.kernel_), log_verosimilitud_marginal=float(m.log_marginal_likelihood_value_))
    if c["familia"] == "svm":
        return dict(n_vectores_soporte=m.n_support_.tolist(), intercepto=m.intercept_.tolist(),
                    nota="coeficientes duales y vectores en el joblib")
    return dict(n_estimadores=len(m.estimators_), nota="árboles en el joblib")


if __name__ == "__main__":
    main()
