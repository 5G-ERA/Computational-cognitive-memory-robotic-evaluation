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
import hashlib, json, math, os, re, subprocess, sys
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


def bootstrap_celdas(f, celda, claves, n_boot, semilla, estrato=None):
    """Bootstrap por celdas (las filas de una celda van juntas). RONDA 21 (D3′, «la máquina entra como bloque»): con `estrato` (la
    máquina de cada fila) de más de un valor, las celdas se remuestrean DENTRO de cada máquina (cuántas de cada una, fijo); una celda
    en dos máquinas es un error (plan_lazo reparte celdas enteras). Con un solo estrato (o sin él), lo de siempre, número a número."""
    celda = np.asarray(celda); U = np.unique(celda); rng = np.random.default_rng(semilla)
    idx_de = {u: np.where(celda == u)[0] for u in U}; M = {k: [] for k in claves}
    grupos = None
    if estrato is not None and len(set(estrato)) > 1:
        est = list(estrato); de = {}
        for i, u in enumerate(celda.tolist()):
            if de.setdefault(u, est[i]) != est[i]:
                raise ValueError("bootstrap por celdas con la máquina como bloque: la celda %s está en dos máquinas (%s y %s)" % (u, de[u], est[i]))
        grupos = [np.array([u for u in U if de[u] == m]) for m in sorted(set(est))]
    for _ in range(n_boot):
        if grupos is None:
            idx = np.concatenate([idx_de[u] for u in rng.choice(U, len(U), replace=True)])
        else:
            idx = np.concatenate([idx_de[u] for g in grupos for u in rng.choice(g, len(g), replace=True)])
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
#   «Collision or safety-stop rate» → choque_o_parada: en el cruce, en un tramo de B1 cancelado (choque_previo) o, desde
#                               la RONDA 7 (I169), al colocar el robot en la posición objetivo de C2/C3 (choque_al_colocar).
#   «Abort rate»              → abortado: no cruzó (por la política, una guarda o el máximo de recolocaciones).
MEDIDAS_13_2 = ("exito_seguro", "t_cruce", "holgura_min", "n_recolocaciones", "n_replanificaciones",
                "n_recuperaciones", "n_oscilaciones", "choque_o_parada", "abortado")
NO_APLICA_13_2 = {"alignment time": "no hay alineación (I161/I162): el robot se pone en cada posición por teletransporte "
                                    "o a mano, y eso no es parte del método ni de los datos"}


def choque_al_colocar(ep):
    """RONDA 7 (I169, Renxi 26-nov: «un choque al ir al objetivo cuenta como choque»): alguna colocación en una posición
    objetivo de C2/C3 chocó (supervisor: colocaciones[].motivo «choque», que incluye el choque del teletransporte)."""
    return any((c or {}).get("motivo") == "choque" or (c or {}).get("choque_tele") for c in ep.get("colocaciones") or [])


def fila_lazo(ep, etiqueta_cruce, cat10=None):
    """ep: episodio del supervisor (+ choque_previo / holgura_min_previa de la verdad de los tramos cancelados, si los
    hay); etiqueta_cruce: lo que analiza_v3.analiza da para el tramo de cruce (o None si no cruzó).
    RONDA 7 (REVISION_RONDA6 R3): cat10 = la decisión de rt/cat10.decide para ESTE ensayo (la misma regla que la guarda
    del lote): «excluido» sale sólo de ahí. Sin ella no se hace la fila (antes salía de analiza_v3 o de runtime.sistema,
    otra regla que la de la guarda). Una «salida_infactible» de analiza_v3 sigue fuera, como en la recogida, sin ser cat. 10.
    RONDA 7 (I169): un choque al colocar en la posición objetivo cuenta en choque_o_parada; el tiempo de cruce es el de
    analiza_v3 sobre el ÚLTIMO tramo, que empieza cuando B1 arranca en la posición objetivo (planta_ros: coloca → t0)."""
    if not isinstance(cat10, dict) or "excluido" not in cat10:
        raise ValueError("fila_lazo: falta la decisión de cat. 10 (rt/cat10.decide): RONDA 7, una sola regla de exclusión")
    ab = ep["resultado"] == "Abort"; ec = etiqueta_cruce or {}
    ch_col = choque_al_colocar(ep)
    choque = bool(ec.get("choque")) or bool(ep.get("choque_previo")) or ch_col
    hs = [x for x in (ec.get("minimum_clearance"), ep.get("holgura_min_previa")) if x is not None]
    infact = ec.get("failure_category") == "salida_infactible"
    # RONDA 8 (menor 4): la política que falla (excepción en decide; rt/supervisor la convierte en Abort con
    # «fallo_politica») NO es un fallo del sistema: cuenta como no cruzar de esa política, con su categoría propia
    fpol = bool(ep.get("fallo_politica"))
    return dict(trial_id=ep.get("trial_id"), celda=ep.get("celda"), politica=ep["politica"].split("_")[0], fallo_politica=int(fpol),
                exito_seguro=int((not ab) and bool(ec.get("success_label")) and not ep.get("choque_previo") and not ch_col),
                t_cruce=ec.get("crossing_time"), holgura_min=min(hs) if hs else None,
                n_recolocaciones=ep["n_recolocaciones"], n_replanificaciones=ec.get("replanning_count"),
                n_recuperaciones=ec.get("recovery_count"), n_oscilaciones=ec.get("oscillation_count"),
                choque_o_parada=int(choque), choque_al_colocar=int(ch_col), abortado=int(ab), motivo_fin=ep["motivo_fin"],
                categoria=10 if cat10["excluido"] else ("fallo_politica" if fpol and not ec else ec.get("failure_category")),
                excluido=bool(cat10["excluido"]) or infact,
                motivo_exclusion=cat10.get("motivo") if cat10["excluido"] else ("salida_infactible" if infact else None))


def _solo_desde_informe(prueba, que):
    """RONDA 8 (V3): lazo y pareadas sólo se llaman desde informe_fase8.py (que comprueba antes el conjunto entero, una vez,
    con las procedencias de analiza_runtime), o desde una batería de pruebas/ con _prueba=True.
    RONDA 9 (REVISION_RONDA8 V4): por la RUTA RESUELTA, no por el nombre: el informe_fase8.py de ESTE runtime (el que está
    al lado de este rt/, y que comprueba su sha y el de rt/*.py contra el congelado) o una batería de ESTE runtime/pruebas."""
    import inspect
    f = os.path.realpath(inspect.stack()[2].filename)
    if f == os.path.realpath(os.path.join(AQUI, "..", "informe_fase8.py")):
        return
    if prueba and os.path.dirname(f) == os.path.realpath(os.path.join(AQUI, "..", "pruebas")):
        return
    raise RuntimeError("metricas.%s sólo se llama desde informe_fase8.py (RONDA 8, V3: de las filas a los números sólo por "
                       "ahí, con las procedencias y el conjunto entero); llamado desde %s" % (que, f))


def _sin_repetidos(filas, que):
    c = {}
    for f in filas:
        k = (f["politica"], f["trial_id"]); c[k] = c.get(k, 0) + 1
    rep = sorted(k for k, v in c.items() if v > 1)
    if rep:
        raise ValueError("metricas.%s: (política, trial_id) repetidos %s: un ensayo, una fila (RONDA 8)" % (que, rep[:5]))


def lazo(filas, n_boot=2000, semilla=20261125, _prueba=False):
    """Resumen por política de §13.2 con IC95 por celdas. Excluidos de sistema (cat. 10) fuera del denominador (§5.2),
    contados aparte.
    RONDA 8: sólo desde informe_fase8.py; se niega ante un (política, trial_id) repetido; los excluidos se cuentan por
    categoría: excluidos_sistema = cat. 10, excluidos_infactible = salida_infactible, excluidos_otros = el resto (p. ej.
    sin episodio); fallos_politica = las que fallaron (cuentan en n, como no cruzar)."""
    _solo_desde_informe(_prueba, "lazo"); _sin_repetidos(filas, "lazo")
    out = {}
    for pol in sorted({f["politica"] for f in filas}):
        F = [f for f in filas if f["politica"] == pol]; V = [f for f in F if not f["excluido"]]
        X = [f for f in F if f["excluido"]]
        r = dict(n=len(V), excluidos_sistema=sum(1 for f in X if f.get("categoria") == 10),
                 excluidos_infactible=sum(1 for f in X if f.get("categoria") == "salida_infactible"),
                 excluidos_otros=sum(1 for f in X if f.get("categoria") not in (10, "salida_infactible")),
                 fallos_politica=sum(1 for f in V if f.get("fallo_politica")))
        for k in MEDIDAS_13_2:
            x = np.array([f[k] for f in V if f[k] is not None], float)
            r[k] = dict(media=float(x.mean()) if len(x) else None, mediana=float(np.median(x)) if len(x) else None, n=int(len(x)))
        r["motivos_aborto"] = {}
        for f in V:
            if f["abortado"]:
                r["motivos_aborto"][f["motivo_fin"].split(" (")[0]] = r["motivos_aborto"].get(f["motivo_fin"].split(" (")[0], 0) + 1
        if V and all(f["celda"] is not None for f in V):
            cel = [f["celda"] for f in V]
            est = [f.get("_maquina") for f in V]                     # RONDA 21 (D3′): la máquina como bloque (la pone informe_fase8)
            est = est if all(x is not None for x in est) else None
            r["ic95_celdas"] = bootstrap_celdas(lambda idx: {k: float(np.mean([V[i][k] for i in idx])) for k in ("exito_seguro", "abortado", "choque_o_parada")},
                                                cel, ("exito_seguro", "abortado", "choque_o_parada"), n_boot, semilla, estrato=est)
            r["ic95_celdas_bloques"] = sorted(set(est)) if est and len(set(est)) > 1 else None   # RONDA 21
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


# RONDA 18 (corrección del agente principal, 27-nov-2026 19:54; runtime_humo/RONDA18.md). Manda el protocolo de Renxi del 24-nov
# (Draft Protocol for Summit Sim2Real test, sha 56a875eb…78fe), §21, literal: «Declare C3-A versus C2.5-A as the primary
# comparison. Apply Holm correction to secondary pairwise comparisons.» Lo de antes (RONDA 16: 3 principales y las de B1 fuera de la
# familia) queda en metricas.py.antes_20261127l.
# RONDA 19 · D1 (agente principal POR DELEGACIÓN de Adrián, 28-nov-2026 09:31; runtime/DECISIONES_LITERAL_ANCLA.md, sha
# b7b47361…35b2; RONDA 21: 2f037b80…1a5a, con D3′): la familia ya NO es una corrección pendiente de Renxi, es la decisión D1: «En simulación no hay comparación
# primaria; las 6 comparaciones por parejas entre B1, C2, C2.5 y C3 son secundarias con Holm sobre las 6 (protocolo del 24-nov §13,
# §18, §21; I168, I103).» (PARES_SECUNDARIOS, m = 6, α = 0,05). La I174 (Renxi, 12:54: «i trust AI in data analysis, so let
# follow») se sigue citando como ACEPTACIÓN DE USAR HOLM. Lo de la ronda 18 queda en metricas.py.antes_20261128b.
# m1 de la revisión 18: «fuente» acaba en la cita del §21; la decisión va en «decision» (D1) y lo que es lectura del agente, en
# «lectura_del_agente», cada cosa con su autor.
PARES_SECUNDARIOS = (("C2", "B1"), ("C2.5", "B1"), ("C3", "B1"), ("C2.5", "C2"), ("C3", "C2.5"), ("C3", "C2"))
PRIMARIA_REAL = ("C3-A", "C2.5-A")          # §21 del protocolo del 24-nov: fase real; NO se calcula en la simulación
ALFA_HOLM = 0.05
PROTOCOLO_24NOV = ("Draft Protocol for Summit Sim2Real test (Renxi, 24-nov-2026; "
                   "sha256 56a875eb58a6a016a96cc81600926dddd6f905ec7fd9b53a8489ef167b1a78fe)")
CITA_21 = "«Declare C3-A versus C2.5-A as the primary comparison. Apply Holm correction to secondary pairwise comparisons.»"
# RONDA 23: el fichero literal cambia de sha (el agente principal arregló m-10 en la viñeta de D3′; D1 no cambia): c92927b7…48a3
# RONDA 24: vuelve a cambiar (lleva además la sección del cambio de modelo externo y de la regla B de C2, siete viñetas añadidas al
# final; D1 no cambia ni una letra): 5d85a41f…9c74
DECISIONES_LITERAL_SHA = "5d85a41f20d0d5256dfd349d57c26c80617d5eaf42839d5ef1f26b8f1d529c74"   # = rt/acta.DECISIONES_LITERAL
AUTOR_DELEGACION = "agente principal por delegación de Adrián, 28-nov 09:31"
TEXTO_D1 = ("D1 · En simulación no hay comparación primaria; las 6 comparaciones por parejas entre B1, C2, C2.5 y C3 son secundarias "
            "con Holm sobre las 6 (protocolo del 24-nov §13, §18, §21; I168, I103).")
DECISION_D1 = ("decisión D1 (%s; NO es palabra de Renxi), runtime/DECISIONES_LITERAL_ANCLA.md (sha256 %s): «%s»" % (
    AUTOR_DELEGACION, DECISIONES_LITERAL_SHA, TEXTO_D1))
CORRECCION_HOLM = ("la familia de 3 comparaciones principales (C2.5−C2, C3−C2.5, C3−C2) que se le explicó a Renxi en la I174 (el literal "
                   "la atribuye a «su protocolo v0.1 §16»; ningún documento v0.1 con Holm en su §16 se ha encontrado: m2 de la revisión 18) "
                   "queda SUSTITUIDA por la decisión D1 (%s): en la simulación no hay primaria y las 6 por parejas entre B1, C2, C2.5 y C3 "
                   "son secundarias, con Holm sobre las 6 (α 0,05)" % AUTOR_DELEGACION)
LECTURA_HOLM = ("lectura del agente, no lo dice la I174 (ni el §21 ni D1): que la primaria del §21, C3-A vs C2.5-A, sea de la fase real y "
                "aquí sólo se declare (las versiones «-A» se recalibran en el robot real, §17 y §18); y una familia por cada cálculo del "
                "§13.2 (aquí uno: la simulación)")

# RONDA 19 · D2 (agente principal por delegación de Adrián, 28-nov 09:31): «Los subconjuntos del §8 se dan como descriptivos: posición
# no vista (80 celdas), sesgo de localización no visto (11), rumbo no visto (10); la anchura de puerta no varía y se declara.» El §8
# del protocolo del 24-nov: «Create held-out subsets for: Unseen position combinations · Unseen door widths · Unseen orientation
# errors · Unseen localisation biases». Las celdas son las de las listas PÚBLICAS de la partición (sin desenlaces), fijadas aquí por
# valor y por el sha de su fichero (sesion_2026-11-26_recogida_v2/plan/rv_final/, medido en el Mac el 28-nov-2026 09:4x CET): el
# fichero se reconstruye de la tupla («\n» entre celdas y al final) y su sha tiene que ser el fijado (comprueba_subconjuntos_8). Se
# imprimen APARTE, rotulados «descriptivo, §8»: n de celdas y de ensayos y las métricas del §13.1 y del §13.2 de cada uno, SIN
# PRUEBAS NI HOLM. No se abre nada nuevo: el §13.1 por subconjunto lo calcula d4/evalua_131.py sobre su vista, y el §13.2
# informe_fase8.py sobre sus filas (la vía de D4 de siempre).
SUBCONJUNTOS_8 = (
    dict(id="posicion_no_vista", nombre="posición no vista", protocolo="Unseen position combinations",
         fichero="sesion_2026-11-26_recogida_v2/plan/rv_final/celdas_D4_posicion_no_vista.txt",
         sha256="4330513e07cd0a5e410164df93b2cad0a5a59702e6a46101c46d3da963ab71d2",
         celdas=(30, 31, 32, 39, 40, 41, 48, 49, 50, 54, 55, 56, 63, 64, 65, 72, 74, 114, 115, 116, 123, 124, 125, 132, 133, 134, 138,
                 139, 140, 147, 148, 149, 156, 157, 158, 165, 166, 167, 174, 175, 176, 183, 184, 185, 189, 190, 191, 198, 199, 200, 207,
                 208, 209, 249, 250, 251, 258, 259, 260, 267, 268, 269, 324, 325, 326, 333, 334, 335, 342, 343, 344, 384, 385, 386, 393,
                 394, 395, 402, 403, 404)),
    dict(id="sesgo_localizacion_no_visto", nombre="sesgo de localización no visto", protocolo="Unseen localisation biases",
         fichero="sesion_2026-11-26_recogida_v2/plan/rv_final/celdas_D4_sesgo_loc_no_visto.txt",
         sha256="4a6c281d3f6ab745d167a460fe405d93ae5b2afa5ed4aeaa424a4fab07978446",
         celdas=(102, 119, 154, 161, 195, 230, 257, 261, 316, 349, 369)),
    dict(id="rumbo_no_visto", nombre="rumbo no visto", protocolo="Unseen orientation errors",
         fichero="sesion_2026-11-26_recogida_v2/plan/rv_final/celdas_D4_rumbo_no_visto.txt",
         sha256="8d0a5d66cadc20c969475bc3761848daaade1de8474f3853bbfdd028778f195d",
         celdas=(0, 24, 36, 62, 178, 210, 295, 303, 365, 400)))
N_CELDAS_8 = {"posicion_no_vista": 80, "sesgo_localizacion_no_visto": 11, "rumbo_no_visto": 10}      # las de D2, letra por letra
ANCHURA_PUERTA_8 = dict(protocolo="Unseen door widths", subconjunto=None,
                        declaracion="la anchura de puerta NO se varió: puerta fija de 0,742 m en toda la recogida v2 "
                                    "(PLAN_RECOGIDA_V2.md, D-2 y D-3: «Anchura y posición de puerta fijas»); no hay subconjunto de "
                                    "anchura no vista y se declara (D2)")
TEXTO_D2 = ("D2 · Los subconjuntos del §8 se dan como descriptivos: posición no vista (80 celdas), sesgo de localización no visto (11), "
            "rumbo no visto (10); la anchura de puerta no varía y se declara.")
ROTULO_8 = "DESCRIPTIVO, §8 (D2, %s): sin pruebas ni Holm" % AUTOR_DELEGACION


def comprueba_subconjuntos_8():
    """RONDA 19 (D2): [motivo] vacío si cada subconjunto reconstruye el fichero publicado con su sha, trae las celdas que dice D2 y
    los tres son disjuntos."""
    malos = []; vistos = set()
    for S in SUBCONJUNTOS_8:
        b = ("\n".join(str(c) for c in S["celdas"]) + "\n").encode()
        if hashlib.sha256(b).hexdigest() != S["sha256"]:
            malos.append("%s: las celdas fijadas no reconstruyen %s (sha %s…)" % (S["id"], S["fichero"], S["sha256"][:16]))
        if len(set(S["celdas"])) != len(S["celdas"]) or len(S["celdas"]) != N_CELDAS_8[S["id"]]:
            malos.append("%s: %d celdas y D2 dice %d" % (S["id"], len(S["celdas"]), N_CELDAS_8[S["id"]]))
        if vistos & set(S["celdas"]):
            malos.append("%s: celdas que también están en otro subconjunto" % S["id"])
        vistos |= set(S["celdas"])
    return malos


def subconjuntos_8():
    """RONDA 19 (D2): la declaración de los subconjuntos (sin las celdas en el texto: id, nombre, fichero, sha, n de celdas) y la de
    la anchura. PARA (ValueError) si comprueba_subconjuntos_8 no pasa."""
    m = comprueba_subconjuntos_8()
    if m:
        raise ValueError("subconjuntos del §8: %s" % "; ".join(m))
    return dict(rotulo=ROTULO_8, decision=TEXTO_D2, autor=AUTOR_DELEGACION,
                subconjuntos=[dict(id=S["id"], nombre=S["nombre"], protocolo=S["protocolo"], fichero=S["fichero"], sha256=S["sha256"],
                                   n_celdas=len(S["celdas"])) for S in SUBCONJUNTOS_8],
                anchura_puerta=dict(ANCHURA_PUERTA_8))


_CELDA_ENTERA = re.compile(r"(0|[1-9][0-9]*)\Z")


def celda_8(x):
    """RONDA 20 (m1 de la revisión 19): la celda como texto canónico («30») si es un entero no negativo (int o entero de numpy, o un
    texto de dígitos sin ceros delante, que es lo que pone el lector: str(celda)); None si NO CASA: None, un bool, un float (30.0
    también), «None», «30.0», «1_2_3» (la celda de rejilla de c25_comun.grupos cuando una fila no trae «grupo»), un negativo…"""
    if x is None or isinstance(x, (bool, np.bool_)):
        return None
    if isinstance(x, (int, np.integer)):
        return str(int(x)) if int(x) >= 0 else None
    if isinstance(x, str) and _CELDA_ENTERA.match(x):
        return str(x)
    return None


def celdas_no_casan_8(celda):
    """RONDA 20 (m1 de la revisión 19): [motivo] vacío si TODAS las celdas de las filas casan con los subconjuntos del §8: cada una es
    un entero (celda_8), está en uno de los tres (D4 son las 101 celdas de sus listas, sin repetir) y ningún subconjunto sale vacío.
    Los motivos dicen cuántas filas y de qué tipo, nunca el valor. En una EVALUACIÓN, un motivo PARA (descriptivo_131 con
    evaluacion=True, y informe_fase8 en el §13.2); en una prueba sale escrito en «celdas_no_casan» y no para."""
    c = list(celda if celda is not None else []); can = [celda_8(x) for x in c]; motivos = []
    malos = {}
    for x, k in zip(c, can):
        if k is None:
            t = type(x).__name__ + ("" if x is None or not isinstance(x, str) else " que no es un entero")
            malos[t] = malos.get(t, 0) + 1
    if malos:
        motivos.append("%d filas con una celda que no casa (no es un entero no negativo: %s)" % (
            sum(malos.values()), ", ".join("%s %d" % kv for kv in sorted(malos.items()))))
    todas = set()
    for S in SUBCONJUNTOS_8:
        todas |= {str(k) for k in S["celdas"]}
    fuera = sum(1 for k in can if k is not None and k not in todas)
    if fuera:
        motivos.append("%d filas con una celda que no está en ninguno de los tres subconjuntos (D4 son las %d celdas de sus listas)" % (
            fuera, len(todas)))
    for S in SUBCONJUNTOS_8:
        s = {str(k) for k in S["celdas"]}
        if not any(k in s for k in can):
            motivos.append("%s: vacío (0 celdas presentes de las %d de su lista)" % (S["id"], len(S["celdas"])))
    return motivos


def indices_8(celda):
    """RONDA 19 (D2): {id: [índices]} de las filas cuya celda (texto o número) está en cada subconjunto. RONDA 20: la celda pasa por
    celda_8 (una que no casa no está en ninguno; antes «30.0» o None daban 0 sin decir nada: celdas_no_casan_8 lo dice)."""
    c = [celda_8(x) for x in celda]
    return {S["id"]: [i for i, x in enumerate(c) if x in {str(k) for k in S["celdas"]}] for S in SUBCONJUNTOS_8}


def descriptivo_131(y, acepta_por_pol, p_c25=None, cat=None, celda=None, evaluacion=False):
    """RONDA 19 (D2): el §13.1 de cada subconjunto del §8, DESCRIPTIVO (sin IC, sin pruebas, sin Holm): n de celdas presentes, n de
    ensayos (filas) y rt/metricas.offline sobre esas filas. Un subconjunto sin filas sale con n 0 y sin métricas.
    RONDA 20 (m1 de la revisión 19): con evaluacion=True (lo pasa d4/evalua_131.py en un acta de evaluación), si
    celdas_no_casan_8 da algún motivo (un subconjunto vacío, una celda None, de otro tipo o fuera de los tres) → PARA (ValueError);
    si no, los motivos salen en «celdas_no_casan» (lista vacía si todo casa)."""
    if celda is None or isinstance(celda, (str, bytes)) or not hasattr(celda, "__iter__"):   # RONDA 21 (m-d de la revisión 20)
        raise ValueError("descriptivo_131: hacen falta las celdas de las filas (una lista), no %s" % type(celda).__name__)
    info = subconjuntos_8(); I = indices_8(celda); y = list(y); out = {}
    nc = celdas_no_casan_8(celda)
    if evaluacion and nc:
        raise ValueError("subconjuntos del §8 en una EVALUACIÓN: %s: PARA (m1 de la revisión 19; no se informa un subconjunto vacío "
                         "ni con celdas que no casan)" % "; ".join(nc))
    for S in info["subconjuntos"]:
        ix = I[S["id"]]
        r = dict(S, n_celdas_presentes=len({str(celda[i]) for i in ix}), n_ensayos=len(ix))
        if ix:
            r["offline"] = offline([y[i] for i in ix], {k: [v[i] for i in ix] for k, v in acepta_por_pol.items()},
                                   p_c25=None if p_c25 is None else [p_c25[i] for i in ix], cat=None if cat is None else [cat[i] for i in ix])
        else:
            r["offline"] = None
        out[S["id"]] = r
    return dict(info, por_subconjunto=out, celdas_no_casan=nc)


def nombre_par(a, b):
    return a.split("_")[0] + " vs " + b.split("_")[0]


def pareadas(filas, pares=PARES_SECUNDARIOS, _prueba=False):
    """McNemar exacto pareado por trial_id (sin excluidos en ninguno de los dos).
    RONDA 18 (§21 del protocolo del 24-nov); RONDA 19: la familia la fija D1 (por delegación de Adrián). Holm sobre la familia de las 6
    PARES_SECUNDARIOS (m = 6, α = 0,05): todas con «familia» = «secundaria», «p_holm» y «rechaza_holm». En la simulación no hay
    primaria (la del §21, C3-A vs C2.5-A, es de la fase real). Una de la familia que no se pudo hacer (sin ensayos comunes, o con
    una condición fallida en un acta de prueba) entra con p = 1 (no se puede rechazar): m sigue siendo 6. En una EVALUACIÓN eso
    no llega a informarse: informe_fase8.familia_incompleta para antes.
    RONDA 8: sólo desde informe_fase8.py, y se niega ante un (política, trial_id) repetido (antes se quedaba con la última)."""
    _solo_desde_informe(_prueba, "pareadas"); _sin_repetidos(filas, "pareadas")
    por = {}
    for f in filas:
        if not f["excluido"]:
            por.setdefault(f["politica"], {})[f["trial_id"]] = f["exito_seguro"]
    familia = {nombre_par(a, b) for a, b in PARES_SECUNDARIOS}
    res = {}
    for a, b in pares:
        nom = nombre_par(a, b)
        A = {k for k in por.get(a, {})}; B = {k for k in por.get(b, {})}; I = sorted(A & B)
        if not I:
            continue
        m = mcnemar_exacto([por[a][i] for i in I], [por[b][i] for i in I]); m["n"] = len(I)
        m["dif_exito"] = float(np.mean([por[a][i] for i in I]) - np.mean([por[b][i] for i in I]))
        m["familia"] = "secundaria" if nom in familia else "fuera"
        m["p_holm"] = None; m["rechaza_holm"] = None
        res[nom] = m
    ps = dict({k: 1.0 for k in familia}, **{k: v["p"] for k, v in res.items() if v["familia"] == "secundaria"})   # m = 6 siempre
    for k, p in holm(ps).items():
        if k in res:
            res[k]["p_holm"] = p; res[k]["rechaza_holm"] = bool(p <= ALFA_HOLM)
    return res


def familia_holm(PA):
    """RONDA 18 (§21 del protocolo del 24-nov); RONDA 19 (D1): la familia de Holm de un resultado de pareadas, para el informe: m = 6
    (las 6 secundarias por parejas), α, las hechas y las que no se pudieron hacer (entran con p = 1; en una evaluación PARA el informe).
    Sin primaria en la simulación (D1): «primaria» None y «primaria_real» la del §21, declarada y no calculada. m1 de la revisión 18:
    «fuente» acaba en la cita; la decisión, en «decision»; lo que es lectura del agente, en «lectura_del_agente»."""
    familia = [nombre_par(a, b) for a, b in PARES_SECUNDARIOS]
    return dict(m=len(familia), alfa=ALFA_HOLM, familia=familia,
                hechas=[k for k in familia if k in PA], no_hechas=[k for k in familia if k not in PA],
                primaria=None, primaria_real="%s vs %s" % PRIMARIA_REAL, cita_21=CITA_21,
                fuente="protocolo del 24-nov (%s) §21: %s" % (PROTOCOLO_24NOV, CITA_21),
                decision=DECISION_D1,
                aceptacion_holm="I174 (Renxi, 27-nov-2026 12:54): «i trust AI in data analysis, so let follow»: acepta usar Holm",
                correccion_del_agente=CORRECCION_HOLM,
                lectura_del_agente=LECTURA_HOLM)
