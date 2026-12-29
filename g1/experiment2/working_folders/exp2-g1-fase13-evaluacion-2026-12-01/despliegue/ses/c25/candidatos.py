#!/usr/bin/env python3
"""C2.5 · candidatos de §10.2 y sus rejillas de hiperparámetros, declarados ANTES de ver D2-A o D3 · 25-nov-2026.

Familias (§10.2, «illustrative candidates»): logística con interacciones y cuadráticos, SVM, bosque aleatorio, gradient
boosting y proceso gaussiano. Las rejillas son una decisión nuestra [H, para Renxi]: el protocolo no las da. Lo que sí
deja a D3 (§10.3): familia, hiperparámetros, escalado, calibración y umbral. El orden de SIMPLICIDAD (último desempate
de la regla de selección) es a priori: logística < proceso gaussiano < SVM < bosque < boosting; dentro de cada familia,
más regularización = más simple.
"""
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.gaussian_process import GaussianProcessClassifier
from sklearn.gaussian_process.kernels import RBF, ConstantKernel, Matern
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, PolynomialFeatures, RobustScaler, StandardScaler
from sklearn.svm import SVC

SEMILLA_C25 = 20261125          # semilla de todos los estimadores con azar (bosque, boosting, reinicios del GP)
N_RASGOS = 7
ORDEN_FAMILIA = {"logistica": 0, "gp": 1, "svm": 2, "bosque": 3, "boosting": 4}
ESCALADOS = ("estandar", "robusto")   # para las familias sensibles a la escala; los árboles no escalan (invariantes)


def _escalador(nombre):
    if nombre == "estandar":
        return StandardScaler()
    if nombre == "robusto":
        return RobustScaler()
    return FunctionTransformer()      # identidad


def candidatos():
    """Lista ordenada de dicts {clave, familia, escalado, hp, complejidad, probabilista}. El orden es determinista."""
    C = []
    for esc in ESCALADOS:
        for i, c in enumerate((0.01, 0.1, 1.0, 10.0, 100.0)):            # C pequeño = más regularizado = más simple
            C.append(dict(familia="logistica", escalado=esc, hp=dict(grado=2, C=c), complejidad=i, probabilista=True))
    for esc in ESCALADOS:
        for i, k in enumerate(("rbf_iso", "rbf_ard", "matern25_ard")):
            C.append(dict(familia="gp", escalado=esc, hp=dict(nucleo=k), complejidad=i, probabilista=True))
    for esc in ESCALADOS:
        for ic, c in enumerate((0.1, 1.0, 10.0, 100.0)):
            for ig, g in enumerate((0.03, 0.1, 0.3, 1.0)):
                C.append(dict(familia="svm", escalado=esc, hp=dict(C=c, gamma=g), complejidad=ic + ig,
                              probabilista=False))
    for idp, md in enumerate((3, 6, None)):
        for il, msl in enumerate((10, 3, 1)):
            for im, mf in enumerate(("sqrt", None)):
                C.append(dict(familia="bosque", escalado="ninguno",
                              hp=dict(n_estimators=500, max_depth=md, min_samples_leaf=msl, max_features=mf),
                              complejidad=idp + il + im, probabilista=True))
    for ine, ne in enumerate((100, 300)):
        for ilr, lr in enumerate((0.03, 0.1)):
            for idp, md in enumerate((2, 3)):
                C.append(dict(familia="boosting", escalado="ninguno",
                              hp=dict(n_estimators=ne, learning_rate=lr, max_depth=md, subsample=0.8),
                              complejidad=ine + ilr + idp, probabilista=True))
    for k, c in enumerate(C):
        hp = ",".join("%s=%s" % (a, b) for a, b in sorted(c["hp"].items()))
        c["clave"] = "%02d_%s_%s_%s" % (k, c["familia"], c["escalado"], hp)
        c["indice"] = k
    return C


def construye(c):
    f, hp = c["familia"], c["hp"]
    esc = _escalador(c["escalado"])
    if f == "logistica":
        return Pipeline([("escala", esc), ("poli", PolynomialFeatures(degree=hp["grado"], include_bias=False)),
                         ("escala2", StandardScaler()),
                         ("modelo", LogisticRegression(C=hp["C"], max_iter=20000, solver="lbfgs"))])
    if f == "gp":
        if hp["nucleo"] == "rbf_iso":
            k = ConstantKernel(1.0) * RBF(length_scale=1.0)
        elif hp["nucleo"] == "rbf_ard":
            k = ConstantKernel(1.0) * RBF(length_scale=[1.0] * N_RASGOS)
        else:
            k = ConstantKernel(1.0) * Matern(length_scale=[1.0] * N_RASGOS, nu=2.5)
        return Pipeline([("escala", esc), ("modelo", GaussianProcessClassifier(
            kernel=k, n_restarts_optimizer=2, random_state=SEMILLA_C25, max_iter_predict=200))])
    if f == "svm":
        return Pipeline([("escala", esc), ("modelo", SVC(C=hp["C"], gamma=hp["gamma"], kernel="rbf"))])
    if f == "bosque":
        return Pipeline([("escala", esc), ("modelo", RandomForestClassifier(
            n_estimators=hp["n_estimators"], max_depth=hp["max_depth"], min_samples_leaf=hp["min_samples_leaf"],
            max_features=hp["max_features"], random_state=SEMILLA_C25, n_jobs=1))])
    if f == "boosting":
        return Pipeline([("escala", esc), ("modelo", GradientBoostingClassifier(
            n_estimators=hp["n_estimators"], learning_rate=hp["learning_rate"], max_depth=hp["max_depth"],
            subsample=hp["subsample"], random_state=SEMILLA_C25))])
    raise ValueError(f)


def puntuacion(modelo, c, X):
    """Puntuación cruda: probabilidad de éxito para las familias probabilistas, función de decisión para la SVM."""
    if c["probabilista"]:
        return modelo.predict_proba(X)[:, 1]
    return modelo.decision_function(X)
