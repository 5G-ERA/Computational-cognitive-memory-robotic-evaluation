#!/usr/bin/env python3
"""Evaluación en simulación (fase 8, §13): offline (§13.1) y en lazo cerrado (§13.2) · 25-nov-2026.

§13.1 usa EXACTAMENTE las definiciones de c25/c25_comun.metricas y acuerdo (otra pieza de esta tanda), importadas, para
que C2, C2.5 y C3 se midan con la misma vara; si no se pueden importar, se para (no hay copia que pueda divergir).
§13.2 agrega los episodios del supervisor.

Unidad experimental: la CELDA (§8, §18): los intervalos son bootstrap por celdas (las 2 repeticiones van juntas) y las
comparaciones entre políticas son PAREADAS por ensayo (misma celda, misma semilla de molestias).

D4 (§8): sólo se abre con un manifiesto de congelado (sha de cada política, del clasificador y de la configuración del
runtime) que coincide con el disco, y cada apertura queda apuntada. Nada de lo que salga se usa para cambiar nada.
"""
import hashlib, json, math, os, subprocess, sys
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
C25 = os.path.normpath(os.path.join(AQUI, "..", "..", "c25"))


def _c25():
    sys.path.insert(0, C25)
    try:
        import c25_comun
        return c25_comun
    except Exception as ex:                                   # pragma: no cover
        sys.exit("metricas: no se puede importar c25/c25_comun.py (%s); §13.1 no se calcula con otra definición" % ex)


def hora():
    return subprocess.run(["date", "+%Y-%m-%d %H:%M:%S %Z"], capture_output=True, text=True).stdout.strip()


def sha(ruta):
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


# ------------------------------------------------------------------------------------------------ guarda de D4
def _lector_d4():
    """d4/lector_d4.py (O-8): la marca «EVALUACIÓN FINAL CONGELADA» y su comprobación son una sola, la del lector."""
    import importlib.util
    p = os.path.normpath(os.path.join(AQUI, "..", "..", "d4", "lector_d4.py"))
    try:
        spec = importlib.util.spec_from_file_location("lector_d4", p)
        m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
        return m
    except Exception as ex:
        sys.exit("metricas: sin d4/lector_d4.py (%s) no se abre nada de D4" % ex)


def abre_d4(ruta_d4, manifiesto, registro_accesos):
    """Episodios de LAZO CERRADO sobre condiciones de D4 (§13.2), en la carpeta cerrada del banco. La D4 de la recogida
    (sesion_2026-11-25_recogida_b1/D4_reserva_sellada) NO se abre aquí: sólo con d4/lector_d4.py (O-8, 25-nov).
    manifiesto: el de evaluación final de lector_d4 (marca «EVALUACIÓN FINAL CONGELADA»; B1, C2, C2.5 y C3 congeladas o
    fallidas con su escalera; runtime y código de evaluación; sha que casan). Si no, no se abre. Cada apertura y cada
    negativa quedan apuntadas en registro_accesos."""
    LD = _lector_d4()
    LD.rechaza_si_d4(ruta_d4, "runtime/rt/metricas.abre_d4")
    try:
        LD.comprueba_congelado(manifiesto)
    except LD.Denegada as e:
        LD.registra(registro_accesos, uso="lazo cerrado (metricas.abre_d4)", d4=str(ruta_d4), manifiesto=str(manifiesto),
                    resultado="denegada", razon=str(e))
        sys.exit("D4 no se abre: %s" % e)
    LD.registra(registro_accesos, uso="lazo cerrado (metricas.abre_d4)", d4=str(ruta_d4), manifiesto=str(manifiesto),
                sha_manifiesto=sha(manifiesto), resultado="abierta")
    return [json.loads(l) for l in open(ruta_d4) if l.strip()]


# ------------------------------------------------------------------------------------------------ §13.1 offline
def offline(y, acepta_por_pol, p_c25=None, cat=None, celda=None, n_boot=2000, semilla=20261125):
    """y: etiquetas de D4 (1 éxito seguro) · acepta_por_pol: {"B1": [...], "C2": [...], "C2.5": [...], "C3": [...]} con
    1 = la decisión en el primer estado es Cross · p_c25: probabilidad calibrada de C2.5 · cat: categoría de fallo."""
    C = _c25(); out = {}
    for pol, a in acepta_por_pol.items():
        out[pol] = C.metricas(y, a, p=p_c25 if pol == "C2.5" else None, cat=cat)
        if celda is not None:
            out[pol]["ic95_celdas"] = bootstrap_celdas(lambda idx: C.metricas(np.asarray(y)[idx], np.asarray(a)[idx], cat=None if cat is None else [cat[i] for i in idx]),
                                                     celda, ("FPR_unsafe", "precision_equilibrada", "precision", "sensibilidad", "especificidad"), n_boot, semilla)
    for pol in ("C2", "C3"):
        if pol in acepta_por_pol and "C2.5" in acepta_por_pol:
            out["acuerdo_%s_C2.5" % pol] = C.acuerdo(acepta_por_pol[pol], acepta_por_pol["C2.5"])
    out["nota"] = "la confianza que dé el LLM en C2/C3 NO se trata como probabilidad calibrada (§13.1)"
    # O-1 b y O-4 (25-nov): la principal es FPR_unsafe del .docx; la lectura por categorías es secundaria y usa la
    # tabla única comun/categorias.py, que llega aquí por c25_comun (sin copia).
    out["definiciones"] = dict(FPR_unsafe=C.DEF_FPR_UNSAFE, principal="FPR_unsafe",
                               secundaria="tasa_fp_inseguros_por_categoria (FP con fallo inseguro / fallos inseguros)",
                               categorias=C.CAT.declaracion())
    return out


def bootstrap_celdas(f, celda, claves, n_boot, semilla):
    celda = np.asarray(celda); U = np.unique(celda); rng = np.random.default_rng(semilla)
    idx_de = {u: np.where(celda == u)[0] for u in U}; M = {k: [] for k in claves}
    for _ in range(n_boot):
        idx = np.concatenate([idx_de[u] for u in rng.choice(U, len(U), replace=True)])
        m = f(idx)
        for k in claves:
            if m.get(k) is not None and not (isinstance(m[k], float) and math.isnan(m[k])):
                M[k].append(m[k])
    return {k: ([float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))] if v else None) for k, v in M.items()}


# ------------------------------------------------------------------------------------------------ §13.2 lazo cerrado
# I161/I162: no hay alineación. Lo que mide cada medida de §13.2 (para Renxi, RUNTIME_LISTO §8):
#   «Safe crossing success»   → exito_seguro: cruzó desde la última posición, éxito de B1 (analiza_v3 sin tocar) y ningún
#                               choque de verdad en todo el ensayo; no cruzar NO es éxito.
#   «Alignment time»          → NO APLICA: no hay alineación; el robot se pone en las posiciones por teletransporte (sim) o
#                               a mano (real), y ese tiempo no es parte del método ni de los datos. No se informa.
#   «Crossing time»           → t_cruce: el de B1 desde la última posición (analiza_v3.crossing_time).
#   «Minimum clearance»       → holgura_min: la de verdad en el cruce y en los tramos de B1 cancelados antes de decidir.
#   «Re-staging count»        → n_recolocaciones: veces que la política pidió otra posición y el robot se puso en ella
#                               (0 para B1 y para C2.5 sin búsqueda).
#   «Replanning», «Recovery», «Oscillation» → los de B1 en el tramo de cruce (analiza_v3).
#   «Collision or safety-stop rate» → choque_o_parada: en el cruce o en un tramo de B1 cancelado (choque_previo).
#   «Abort rate»              → abortado: no cruzó (por la política, una guarda o el máximo de recolocaciones).
MEDIDAS_13_2 = ("exito_seguro", "t_cruce", "holgura_min", "n_recolocaciones", "n_replanificaciones",
                "n_recuperaciones", "n_oscilaciones", "choque_o_parada", "abortado")
NO_APLICA_13_2 = {"alignment time": "no hay alineación (I161/I162): el robot se pone en cada posición por teletransporte "
                                    "o a mano, y eso no es parte del método ni de los datos"}


def fila_lazo(ep, etiqueta_cruce):
    """ep: episodio del supervisor (+ choque_previo / holgura_min_previa de la verdad de los tramos cancelados, si los
    hay); etiqueta_cruce: lo que analiza_v3.analiza da para el tramo de cruce (o None si no cruzó)."""
    ab = ep["resultado"] == "Abort"; ec = etiqueta_cruce or {}
    choque = bool(ec.get("choque")) or bool(ep.get("choque_previo"))
    hs = [x for x in (ec.get("minimum_clearance"), ep.get("holgura_min_previa")) if x is not None]
    return dict(trial_id=ep.get("trial_id"), celda=ep.get("celda"), politica=ep["politica"].split("_")[0],
                exito_seguro=int((not ab) and bool(ec.get("success_label")) and not ep.get("choque_previo")),
                t_cruce=ec.get("crossing_time"), holgura_min=min(hs) if hs else None,
                n_recolocaciones=ep["n_recolocaciones"], n_replanificaciones=ec.get("replanning_count"),
                n_recuperaciones=ec.get("recovery_count"), n_oscilaciones=ec.get("oscillation_count"),
                choque_o_parada=int(choque), abortado=int(ab), motivo_fin=ep["motivo_fin"],
                categoria=ec.get("failure_category"), excluido=bool(ec.get("excluido")) or bool(ep.get("sistema")))


def lazo(filas, n_boot=2000, semilla=20261125):
    """Resumen por política de §13.2 con IC95 por celdas. Excluidos de sistema (cat. 10) fuera del denominador (§5.2),
    contados aparte."""
    out = {}
    for pol in sorted({f["politica"] for f in filas}):
        F = [f for f in filas if f["politica"] == pol]; V = [f for f in F if not f["excluido"]]
        r = dict(n=len(V), excluidos_sistema=len(F) - len(V))
        for k in MEDIDAS_13_2:
            x = np.array([f[k] for f in V if f[k] is not None], float)
            r[k] = dict(media=float(x.mean()) if len(x) else None, mediana=float(np.median(x)) if len(x) else None, n=int(len(x)))
        r["motivos_aborto"] = {}
        for f in V:
            if f["abortado"]:
                r["motivos_aborto"][f["motivo_fin"].split(" (")[0]] = r["motivos_aborto"].get(f["motivo_fin"].split(" (")[0], 0) + 1
        if V and all(f["celda"] is not None for f in V):
            cel = [f["celda"] for f in V]
            r["ic95_celdas"] = bootstrap_celdas(lambda idx: {k: float(np.mean([V[i][k] for i in idx])) for k in ("exito_seguro", "abortado", "choque_o_parada")},
                                                cel, ("exito_seguro", "abortado", "choque_o_parada"), n_boot, semilla)
        out[pol] = r
    return out


def mcnemar_exacto(a, b):
    """a, b: éxitos 0/1 pareados por ensayo. p bilateral exacto sobre los discordantes."""
    a = np.asarray(a, int); b = np.asarray(b, int); n01 = int(((a == 0) & (b == 1)).sum()); n10 = int(((a == 1) & (b == 0)).sum())
    n = n01 + n10
    if n == 0:
        return dict(n01=0, n10=0, p=1.0)
    k = min(n01, n10); p = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return dict(n01=n01, n10=n10, p=min(1.0, 2 * p))


def holm(ps):
    """ps: {nombre: p}. Devuelve {nombre: p ajustada (Holm)}."""
    orden = sorted(ps, key=ps.get); m = len(ps); out = {}; mx = 0.0
    for i, k in enumerate(orden):
        mx = max(mx, min(1.0, (m - i) * ps[k])); out[k] = mx
    return out


def pareadas(filas, pares=(("C3", "C2.5"), ("C3", "C2"), ("C2.5", "C2"), ("C2", "B1"), ("C2.5", "B1"), ("C3", "B1"))):
    """McNemar exacto pareado por trial_id (sin excluidos en ninguno de los dos) y Holm sobre todas. En simulación el
    protocolo no declara comparación primaria (la primaria es C3-A vs C2.5-A en real, §21): se informan todas con Holm."""
    por = {}
    for f in filas:
        if not f["excluido"]:
            por.setdefault(f["politica"], {})[f["trial_id"]] = f["exito_seguro"]
    ps, res = {}, {}
    for a, b in pares:
        nom = a.split("_")[0] + " vs " + b.split("_")[0]
        A = {k for k in por.get(a, {})}; B = {k for k in por.get(b, {})}; I = sorted(A & B)
        if not I:
            continue
        m = mcnemar_exacto([por[a][i] for i in I], [por[b][i] for i in I]); m["n"] = len(I)
        m["dif_exito"] = float(np.mean([por[a][i] for i in I]) - np.mean([por[b][i] for i in I]))
        res[nom] = m; ps[nom] = m["p"]
    for k, p in holm(ps).items():
        res[k]["p_holm"] = p
    return res
