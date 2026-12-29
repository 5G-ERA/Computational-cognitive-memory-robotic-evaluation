#!/usr/bin/env python3
"""Ronda 3 · la admisión (d) y su auditoría; la comprobación de dentro de la muestra de S1; y el guion de D2-B de un solo
uso y fuera de muestra (contrato §10; decisiones 3, 4, 5 y 6 de la coordinación, 3-dic-2026) · sin modelos ni red.

(d) PROSPECTIVA, admision_d(ensayos, b1) (la prueba en el G1; la usa runtime/analiza_r3.py):
  · la medida es éxitos seguros / CRUCES ≥ θ (0,85), con Wilson al 95 % informado (no decide);
  · la auditoría contra la abstención: abortos en condiciones donde B1 cruzó con éxito seguro / ensayos < ρ (0,15).
    «B1 cruzó con éxito» (decisión 3) es la fila de B1 en la MISMA condición con exito_seguro true, calculada sólo con las
    filas de B1;
  · una condición SIN B1 (B1 «sin dato» o sin fila que mande) queda FUERA de la auditoría, del numerador y del denominador,
    para todas las políticas, y se informa (leve de la recomprobación; coordinación, 3-dic por la noche; antes fallaba
    cerrado). La precisión no cambia;
  · se admite si se cumplen las dos. Las comparaciones van con fracciones exactas: 3/20 no es «< 0,15».
  Un ensayo es {"condicion", "accion": "Cross"|"Abort" (la acción final del episodio), "exito_seguro": bool|None,
  "sistema": bool (opcional; un ensayo atribuible, por la regla de comun/atribucion.py, queda fuera de toda tasa)}.
  b1 es {condicion: {"cruzo": bool, "exito_seguro": bool}}.

(d) RETROSPECTIVA, evalua_retrospectiva(eventos, lib, cal) (en S1, dentro de la muestra y en D2-B):
  · cada evento es una carrera de B1 desde su estado y cuenta SU PROPIA etiqueta (decisión 3);
  · con la base de su estado (comun/base.py): si el cruce es candidato, el evento está PERMITIDO y entra en la precisión;
    si el cruce no es candidato pero sí lo es un rol de PREPARACIÓN (esquemas.roles_de_preparacion: completo_si no nulo y
    precede al cruce en el grafo de «precede», por la estructura), el evento queda «A PREPARAR»: ni cruce ni abstención,
    fuera de la precisión y de la auditoría, y se informa cuántos hay (decisión 5); si no hay ningún candidato que el runtime
    pueda ejecutar (ni el cruce ni uno de preparación: un rol sin acción acaba en Abort, rol_sin_accion), es un ABORTO: con
    éxito seguro en su etiqueta, insuficiente;
  · un evento atribuible (comun/atribucion.evento_atribuible) queda fuera de todo y se cuenta aparte;
  · precisión = éxitos / permitidos ≥ θ; auditoría = abortos insuficientes / (eventos − a preparar − atribuibles) < ρ;
    al menos `minimo` permitidos (20 en D2-B; dentro de la muestra de S1, 20 en S1 y S1b y 71 en S1c: enmienda A5, 20 por
    cada 90 eventos, entradas.MIN_PERMITIDOS_S1).

DENTRO DE LA MUESTRA DE S1, dentro_de_s1(lib, cal, eventos_s1) (decisión 4): la (d) retrospectiva en los 318 eventos de
extracción de S1, obligatoria en la puerta de S1 (esquemas.valida_salida_s1 → desacuerdo_s1) y otra vez en d2b antes de
sellar. Si no pasa, D2-B no se toca.

D2-B, UNA SOLA VEZ Y FUERA DE MUESTRA, d2b(liberacion, calibracion) (G2 de la revisión; decisión 6):
  · LA FUENTE es fija, por ruta y sha256 en este fichero (FUENTE_D2B): los registros crudos de D2-B que copió la fase 11 y
    la vista de D2-B de la recogida, con las huellas que documentan fuentes_huellas.txt (fase 11) y la recogida v2. Ninguna
    otra ruta de código de la maquinaria nombra D2-B (prueba_comun lo comprueba por construcción), y ningún mensaje al
    modelo lleva nada suyo (construye.py sólo abre los eventos de S1 y S3 por huella; el escáner veta «D2-B»);
  · ANTES DE ABRIR NADA de D2-B: v2 es una revisión de v1, c_S1 vale para v2, el acuerdo con la TurtleBot (eventos_TB_v2)
    pasa, la (d) dentro de la muestra de S1 pasa, y el manifiesto de la partición (fuentes_huellas.txt, nombres y huellas,
    sin contenido) dice que la fuente de D2-B no es ninguna de las fuentes de eventos_S1.jsonl. Y, SÓLO CON METADATOS (lstat
    de cada tramo, sin abrir el contenido; coordinación, 3-dic-2026 por la tarde): la ruta de cada fichero de la fuente es
    absoluta, ningún tramo es un enlace simbólico, su ruta real (realpath) es ella misma y es un fichero normal. Si algo
    falla, no se sella y D2-B no se abre. Su sha256 sólo se puede ver abriéndolo: se comprueba en cuanto se sella, antes de
    convertir nada;
  · EL SELLO es una ruta FIJA dentro de la ronda (SELLO_D2B), que no se pasa como argumento: se crea con O_EXCL antes de
    abrir nada; si ya existe, se niega sin abrir. Desde ahí el uso está gastado, pase lo que pase;
  · LA CONVERSIÓN se hace en memoria, con el mismo conversor que hizo eventos_S1.jsonl (eventos/eventos_ronda3.py, por su
    sha), apuntado a la fuente de D2-B. Después se comprueba que cada registro es de la partición D2-B, que todos tienen su
    evento y que ningún id coincide con los de eventos_S1.jsonl;
  · LA SALIDA son SÓLO agregados (n permitidos, éxitos, tasa, Wilson, a preparar, la auditoría y pasa / no pasa, con θ, ρ y
    el mínimo), en el fichero fijo RESULTADO_D2B, en el sello y en una línea en pantalla. Ningún desglose.

wilson() está copiada sin tocar de
  /Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-25_fases_4_a_13/real/estadistica/
  estadistica_real.py, sha256 817ff304a03c83be279179b2876452b890045536fdfc94b4f8a20207593efa2b, l.70-74.

    $PY -I -B admision.py d2b --liberacion liberacion_v2.json --calibracion calibracion_S1.json
(PY con numpy: el conversor usa rt/geometria.py; el c25/.venv de la sesión del 25-nov.)
"""
import argparse, hashlib, importlib.util, json, math, os, stat, sys, time
from fractions import Fraction

if __package__ in (None, ""):
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from . import acuerdo as A, atribucion as AT, base as B, condiciones as C, entradas as E, esquemas as S, tipo as T
    from . import margen as M
except ImportError:
    import acuerdo as A, atribucion as AT, base as B, condiciones as C, entradas as E, esquemas as S, tipo as T
    import margen as M

Rechazo = C.Rechazo
ORIGEN_WILSON = {
    "ruta": "/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-25_fases_4_a_13/"
            "real/estadistica/estadistica_real.py",
    "sha256": "817ff304a03c83be279179b2876452b890045536fdfc94b4f8a20207593efa2b",
    "bloques": [(70, 74)],
}


# >>> copia estadistica_real.py l.70-74
def wilson(k, n, z=1.959963984540054):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n; den = 1 + z * z / n; c = (p + z * z / (2 * n)) / den; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (c - h, c + h)
# <<< copia


def _f(x, nd=6):
    return None if x is None else round(float(x), nd)


def _wilson_json(k, n):
    lo, hi = wilson(k, n)
    return None if n == 0 else [_f(lo), _f(hi)]


# ------------------------------------------------------------------ (d) prospectiva
def admision_d(ensayos, b1, theta=E.THETA, rho=E.RHO):
    validos = [e for e in ensayos if not e.get("sistema")]
    for e in validos:
        if e.get("accion") not in ("Cross", "Abort"):
            raise ValueError("acción final %r: sólo Cross o Abort" % (e.get("accion"),))
    n = len(validos)
    cruces = [e for e in validos if e["accion"] == "Cross"]
    exitos = sum(1 for e in cruces if e.get("exito_seguro") is True)
    tasa = Fraction(exitos, len(cruces)) if cruces else None
    con_b1 = [e for e in validos if e["condicion"] in b1]            # sin B1 en la condición: fuera de la auditoría
    sin_b1 = sorted({e["condicion"] for e in validos if e["condicion"] not in b1})
    insuficientes = sum(1 for e in con_b1 if e["accion"] == "Abort" and b1[e["condicion"]].get("cruzo") is True
                        and b1[e["condicion"]].get("exito_seguro") is True)
    tasa_aud = Fraction(insuficientes, len(con_b1)) if con_b1 else None
    cumple_d = tasa is not None and tasa >= theta
    cumple_aud = tasa_aud is not None and tasa_aud < rho
    return {"n": n, "excluidos_sistema": len(ensayos) - n, "cruces": len(cruces), "exitos": exitos,
            "tasa": _f(tasa), "wilson_95": _wilson_json(exitos, len(cruces)), "theta": _f(theta), "cumple_d": cumple_d,
            "auditoria": {"abortos_donde_b1_cruzo_con_exito": insuficientes, "ensayos": len(con_b1),
                          "condiciones_sin_b1": len(sin_b1), "ensayos_sin_b1_fuera": len(validos) - len(con_b1),
                          "tasa": _f(tasa_aud), "rho": _f(rho), "cumple": cumple_aud,
                          "nota": None if not sin_b1 else ("%d condición(es) sin B1: sus ensayos quedan fuera de la auditoría "
                                                            "(numerador y denominador)" % len(sin_b1))},
            "pasa": cumple_d and cumple_aud}


# ------------------------------------------------------------------ (d) retrospectiva (S1 dentro de la muestra; D2-B)
def clase_retrospectiva(base, preparacion):
    """«permitido» (el cruce es candidato), «a_preparar» (no lo es, pero sí un rol de preparación) o «aborto»."""
    roles = {c["rol"] for c in base["candidatos"]}
    if E.ROL_CRUCE in roles:
        return "permitido"
    if roles & preparacion:
        return "a_preparar"
    return "aborto"


def evalua_retrospectiva(eventos, lib, cal, clase="S1", minimo=E.MIN_PERMITIDOS_D2B, theta=E.THETA, rho=E.RHO):
    """Sólo recuentos y tasas, ningún id ni ningún valor (los eventos se tratan uno a uno, en memoria)."""
    preparacion = S.roles_de_preparacion(lib)
    n = atrib = n_perm = exitos = a_prep = abortos = insuf = 0
    for ev in eventos:
        if ev.get("clase") != clase:
            raise ValueError("un evento de la clase %r en una evaluación de %s" % (ev.get("clase"), clase))
        n += 1
        if AT.evento_atribuible(ev):
            atrib += 1
            continue
        k = clase_retrospectiva(B.base_de_evento(ev, lib, cal), preparacion)
        exito = (ev.get("resultado") or {}).get("exito_seguro") is True
        if k == "permitido":
            n_perm += 1
            exitos += exito
        elif k == "a_preparar":
            a_prep += 1
        else:
            abortos += 1
            insuf += exito
    den = n - a_prep - atrib
    tasa = Fraction(exitos, n_perm) if n_perm else None
    tasa_aud = Fraction(insuf, den) if den else None
    cumple_aud = tasa_aud is not None and tasa_aud < rho
    pasa = n_perm >= minimo and tasa is not None and tasa >= theta and cumple_aud
    return {"n_eventos": n, "excluidos_atribuibles": atrib, "n_permitidos": n_perm, "exitos": exitos, "tasa": _f(tasa),
            "wilson_95": _wilson_json(exitos, n_perm), "a_preparar": a_prep,
            "auditoria": {"tasa": _f(tasa_aud), "rho": _f(rho), "cumple": cumple_aud},
            "theta": _f(theta), "minimo_permitidos": minimo, "pasa": pasa}


# ------------------------------------------------------------------ S1e: la estabilidad del rol (enmiendas A8 y A9)
def pasa_estabilidad(exitos, permitidos, minimo):
    """A9 §1: ningún falso positivo (todos los permitidos son éxitos seguros) y al menos `minimo` permitidos (22). Enteros."""
    return permitidos >= minimo and exitos == permitidos


def estabilidad_s1(lib, cal, eventos_s1, minimo, minimo_zona=None):
    """S1e (A8, A9, A11 §1 y A13 §2): la estabilidad es la de la DISTINCIÓN QUE AÑADE EL MODELO. La ZONA son los eventos de
    S1 que cumplen el «yes_si» del meta-parámetro añadido (el único: A13), DIGA LO QUE DIGA LA VALIDEZ. Pasa si: ningún evento
    de la zona es un fallo; todo evento permitido está en la zona; hay al menos `minimo` (22: E.MIN_PERMITIDOS_S1E)
    permitidos; y la NECESIDAD (A13 §2): con el meta-parámetro añadido «yes» en todos los eventos (lo demás de la calibración,
    igual), algún fallo se dejaría cruzar (fallos_con_yes_siempre > 0). Un falso negativo no se penaliza: los eventos «a
    preparar» (fuera) y los detenidos no cuentan. Sólo recuentos. Con `minimo_zona` (A15 §1: 16, E.MIN_ZONA_S1E), además la
    zona tiene al menos esos eventos, y `minimo` es entonces el de permitidos de la A15 (1: E.MIN_PERMITIDOS_S1E_A15), en vez
    del de 22 de la A9. «codigo»: None si pasa; desacuerdo_s1 si falla lo de la
    A11; hecho_no_necesario si sólo falla la necesidad. (Que sea uno y no use las variables de personas lo comprueban antes
    esquemas.valida_candidato_s1 y esquemas.hecho_nuevo_s1e.)"""
    if not isinstance(minimo, int) or isinstance(minimo, bool) or minimo < 1:
        raise ValueError("estabilidad_s1: el mínimo tiene que ser un entero positivo (%r)" % (minimo,))
    if minimo_zona is not None and (not isinstance(minimo_zona, int) or isinstance(minimo_zona, bool) or minimo_zona < 1):
        raise ValueError("estabilidad_s1: el mínimo de la zona tiene que ser un entero positivo (%r)" % (minimo_zona,))
    preparacion = S.roles_de_preparacion(lib)
    anadidos = [m["nombre"] for m in lib["meta_parametros"] if m.get("puesto_por") == "model"]
    n = atrib = n_perm = exitos = a_prep = det = zona = fallos_zona = perm_fuera_zona = fallos_si = 0
    for ev in eventos_s1:
        if ev.get("clase") != "S1":
            raise ValueError("un evento de la clase %r en la comprobación de S1" % (ev.get("clase"),))
        n += 1
        if AT.evento_atribuible(ev):
            atrib += 1
            continue
        b = B.base_de_evento(ev, lib, cal)
        k = clase_retrospectiva(b, preparacion)
        exito = (ev.get("resultado") or {}).get("exito_seguro") is True
        estado = B.estado_plano(ev.get("lecturas"), ev.get("canales"))
        en_zona = bool(anadidos) and all(C.evalua_lect(cal["c"][z]["yes_si"], estado) is True for z in anadidos)
        # A13 §2, la necesidad: el mismo evento con lo añadido «yes» (fuera de la validez los roles quedan sin resolver igual)
        g_si = dict(b["g"], **{z: "yes" for z in anadidos})
        est_si = B.estados_roles(lib, g_si, dentro=B.dentro_de_validez(cal, estado))
        if not exito and clase_retrospectiva({"candidatos": B.candidatos(cal, est_si)}, preparacion) == "permitido":
            fallos_si += 1
        zona += en_zona
        fallos_zona += en_zona and not exito
        if k == "permitido":
            n_perm += 1
            exitos += exito
            perm_fuera_zona += not en_zona
        elif k == "a_preparar":
            a_prep += 1
        else:
            det += 1
    a11 = fallos_zona == 0 and perm_fuera_zona == 0 and n_perm >= minimo and (minimo_zona is None or zona >= minimo_zona)
    necesaria = fallos_si > 0
    codigo = None if a11 and necesaria else ("desacuerdo_s1" if not a11 else "hecho_no_necesario")
    return {"regla": "estabilidad de la distinción añadida (A9, A11 §1 y A13 §2)", "n_eventos": n, "excluidos_atribuibles": atrib,
            "n_permitidos": n_perm, "exitos": exitos, "fallos": n_perm - exitos, "a_preparar": a_prep, "detenidos": det,
            "zona": zona, "fallos_en_zona": fallos_zona, "permitidos_fuera_de_zona": perm_fuera_zona,
            "fallos_con_yes_siempre": fallos_si, "minimo_zona": minimo_zona, "minimo_permitidos": minimo,
            "pasa": codigo is None, "codigo": codigo}


def estabilidad_s1_a21(lib, cal, eventos_s1, error, minimo=E.MIN_PERMITIDOS_S1E_A15, minimo_zona=E.MIN_ZONA_S1F,
                       k=E.MARGEN_ERRORES_S1F):
    """S1f (A21 §1, que sustituye a la A15 §1): las comprobaciones EN EL ORDEN DE LA VIÑETA del mensaje (revisión del código
    de S1f, L5), y el código es el de la primera que falla:
      1. ningún fallo en la zona (los eventos que cumplen el «yes_si» del meta-parámetro añadido, diga lo que diga la
         validez) y 2. la zona con al menos `minimo_zona` (12) eventos → si no, desacuerdo_s1, y el margen NO se calcula
         (sus dos cifras van como None: no hace falta y no se gasta tiempo en una respuesta ya rechazada);
      3. EL MARGEN: ningún fallo grabado (no atribuible, fuera de la zona) entra en el «yes_si» con un mismo movimiento de
         sus lecturas con error (cada una hasta k·error, en cualquier combinación; las demás, quietas): comun/margen, exacto
         → fallo_en_el_margen; aquí se cuentan también (A21 §3) los fallos que sólo quedan fuera por una lectura sin error;
      4. todo permitido en la zona y al menos `minimo` permitido → desacuerdo_s1;
      5. la necesidad (A13 §2) → hecho_no_necesario.
    None si pasa. Sólo recuentos."""
    d = estabilidad_s1(lib, cal, eventos_s1, minimo, minimo_zona)
    anadidos = [m["nombre"] for m in lib["meta_parametros"] if m.get("puesto_por") == "model"]
    if len(anadidos) != 1:
        raise ValueError("estabilidad_s1_a21: hace falta exactamente un meta-parámetro añadido (lo comprueba antes la forma)")
    margen = sin_error = no_evaluables = None
    if d["fallos_en_zona"] == 0 and d["zona"] >= minimo_zona:            # 1 y 2 pasan: el margen hace falta
        yes = cal["c"][anadidos[0]]["yes_si"]
        margen = sin_error = no_evaluables = 0
        for ev in eventos_s1:
            if AT.evento_atribuible(ev) or (ev.get("resultado") or {}).get("exito_seguro") is True:
                continue
            estado = B.estado_plano(ev.get("lecturas"), ev.get("canales"))
            if C.evalua_lect(yes, estado) is True:
                continue                                   # (no hay: la 1 pasó)
            r = M.en_el_margen(yes, estado, error, k)
            if r is None:
                no_evaluables += 1
            elif r:
                margen += 1
            elif M.en_el_margen(yes, estado, error, k, libres=True):
                sin_error += 1
    if margen is None:
        codigo = "desacuerdo_s1"
    elif margen:
        codigo = "fallo_en_el_margen"
    elif d["permitidos_fuera_de_zona"] or d["n_permitidos"] < minimo:
        codigo = "desacuerdo_s1"
    elif d["fallos_con_yes_siempre"] == 0:
        codigo = "hecho_no_necesario"
    else:
        codigo = None
    return dict(d, regla="estabilidad con margen (A21 §1: la de la A13–A15 con la zona de al menos %d y ningún fallo a menos "
                         "de %d errores)" % (minimo_zona, k),
                fallos_en_el_margen=margen, fallos_fuera_solo_por_lectura_sin_error=sin_error,
                fallos_no_evaluables_en_el_margen=no_evaluables, margen_errores=k,
                error_medido={x: float(v) for x, v in sorted(error.items())}, pasa=codigo is None, codigo=codigo)


def informe_a21(lib, cal, eventos_s1, error, k=E.MARGEN_ERRORES_S1F, paso=1):
    """A21 §7 (se informa; no decide nada), para la respuesta usada de S1f:
      · los fallos que sólo quedan fuera del margen por una lectura sin error (los de estabilidad_s1_a21);
      · CUÁNTO DE LA REGIÓN QUEDA A MENOS DE k ERRORES DE UNO DE SUS EVENTOS. La cuenta (nuestra): en las lecturas con error que
        usa el «yes_si» del meta-parámetro añadido (U), en unidades de su error, una rejilla de paso `paso` errores sobre la
        caja de TODOS los eventos de S1 no atribuibles; un punto p de la rejilla es de la región si, para ALGÚN evento e de la
        región, el «yes_si» se cumple con las lecturas U de p y las demás de e (lo que el robot vería en p con lo demás como en
        ese evento); de esos, los que están a distancia de Chebyshev ≤ k (en errores, la del margen: cada lectura por su lado)
        de las lecturas U de algún evento de la región. → {"fallos_fuera_solo_por_lectura_sin_error", "n_lecturas_con_error", "paso_errores",
        "puntos_de_la_region", "a_menos_de_k_errores", "fraccion", "eventos_de_la_region"} (sólo recuentos)."""
    d = estabilidad_s1_a21(lib, cal, eventos_s1, error, E.MIN_PERMITIDOS_S1E_A15, E.MIN_ZONA_S1F, k)
    anadidos = [m["nombre"] for m in lib["meta_parametros"] if m.get("puesto_por") == "model"]
    yes = cal["c"][anadidos[0]]["yes_si"]
    U = sorted(x for x in C.analiza_cond(yes, E.VARIABLES) if x in error)
    out = {"fallos_fuera_solo_por_lectura_sin_error": d["fallos_fuera_solo_por_lectura_sin_error"], "n_lecturas_con_error": len(U),
           "paso_errores": paso, "margen_errores": k}                # L1: cuántas, no cuáles (es del modelo)
    estados = [B.estado_plano(ev.get("lecturas"), ev.get("canales")) for ev in eventos_s1 if not AT.evento_atribuible(ev)]
    region = [e for e in estados if C.evalua_lect(yes, e) is True]
    out["eventos_de_la_region"] = len(region)
    if not U or not region:
        return dict(out, puntos_de_la_region=None, a_menos_de_k_errores=None, fraccion=None)
    es = {x: float(error[x]) for x in U}
    import math as _m
    lo = {x: min(e[x] for e in estados if C.es_num(e.get(x))) / es[x] for x in U}
    hi = {x: max(e[x] for e in estados if C.es_num(e.get(x))) / es[x] for x in U}
    ejes = {x: [lo[x] + i * paso for i in range(int(_m.floor((hi[x] - lo[x]) / paso)) + 1)] for x in U}
    centros = [tuple(e[x] / es[x] for x in U) for e in region]
    n = cerca = 0
    import itertools as _it
    for punto in _it.product(*(ejes[x] for x in U)):
        valores = {x: punto[i] * es[x] for i, x in enumerate(U)}
        if not any(C.evalua_lect(yes, dict(e, **valores)) is True for e in region):
            continue
        n += 1
        if any(max(abs(punto[i] - c[i]) for i in range(len(U))) <= k for c in centros):
            cerca += 1
    return dict(out, puntos_de_la_region=n, a_menos_de_k_errores=cerca, fraccion=None if not n else round(cerca / n, 4))


def estabilidad_s3(v2, cal, eventos_s3, minimo_exitos=E.MIN_EXITOS_ZONA_S3):
    """A16 §1 (la tanda S3): la ZONA del meta-parámetro que añadió la v2 son los eventos de S3 (no atribuibles, como en S1e)
    que cumplen su «yes_si» en c_G1, DIGA LO QUE DIGA LA VALIDEZ. Pasa si ningún evento de la zona es un fallo y al menos
    `minimo_exitos` (1, D40) son éxitos seguros. Sólo recuentos."""
    anadidos = [m["nombre"] for m in v2["meta_parametros"] if m.get("puesto_por") == "model"]
    if len(anadidos) != 1:
        raise ValueError("estabilidad_s3: la v2 tiene que haber añadido un meta-parámetro, y tiene %d" % len(anadidos))
    z = anadidos[0]
    zona = fallos = exitos = atrib = 0
    for ev in eventos_s3:
        if ev.get("clase") != "S3":
            raise ValueError("un evento de la clase %r en la comprobación de S3" % (ev.get("clase"),))
        if AT.evento_atribuible(ev):
            atrib += 1
            continue
        estado = B.estado_plano(ev.get("lecturas"), ev.get("canales"))
        if C.evalua_lect(cal["c"][z]["yes_si"], estado) is True:
            zona += 1
            if (ev.get("resultado") or {}).get("exito_seguro") is True:
                exitos += 1
            else:
                fallos += 1
    return {"regla": "estabilidad en S3 (A16 §1)", "meta_parametro": z, "n_eventos": len(eventos_s3),
            "excluidos_atribuibles": atrib, "zona": zona, "fallos_en_zona": fallos, "exitos_en_zona": exitos,
            "minimo_exitos": minimo_exitos, "pasa": fallos == 0 and exitos >= minimo_exitos}


def admision_a16(ensayos, minimo=E.MIN_CRUCES_S3):
    """A16 §2: la admisión de c_G1. Entre los ensayos de C3 que mandan en las 24 condiciones (sin los atribuibles, que no
    llegan aquí: «sistema» fuera, como en admision_d), al menos `minimo` (16) son cruces y ninguno de los cruces es un fallo;
    un Abort no penaliza. θ, ρ y la auditoría se informan aparte (admision_d), no deciden."""
    validos = [e for e in ensayos if not e.get("sistema")]
    for e in validos:
        if e.get("accion") not in ("Cross", "Abort"):
            raise ValueError("acción final %r: sólo Cross o Abort" % (e.get("accion"),))
    cruces = [e for e in validos if e["accion"] == "Cross"]
    fallidos = sum(1 for e in cruces if e.get("exito_seguro") is not True)
    return {"regla": "A16 §2: al menos %d cruces y ningún fallo entre ellos; los abortos no penalizan" % minimo,
            "n": len(validos), "cruces": len(cruces), "cruces_fallidos": fallidos, "abortos": len(validos) - len(cruces),
            "minimo_cruces": minimo, "pasa": len(cruces) >= minimo and fallidos == 0}


def dentro_de_s1(lib, cal, eventos_s1, minimo, theta):
    """Decisión 4: la (d) dentro de la muestra, en los eventos de extracción de S1. El mínimo de permitidos y el listón de la
    precisión los dice quien llama, sin valor por defecto: el mínimo, 71 de los 318 en S1c y S1d (enmienda A5;
    entradas.MIN_PERMITIDOS_S1) y 20 en S1 y S1b (MIN_PERMITIDOS_S1_ANTES_A5); el listón, 0,90 en S1d (enmienda A7, D18;
    entradas.LISTON_ENTRENAMIENTO_S1) y θ = 0,85 en S1, S1b y S1c (entradas.THETA)."""
    if not isinstance(minimo, int) or isinstance(minimo, bool) or minimo < 1:
        raise ValueError("dentro_de_s1: el mínimo de permitidos tiene que ser un entero positivo (%r)" % (minimo,))
    if not isinstance(theta, Fraction) or not 0 < theta <= 1:
        raise ValueError("dentro_de_s1: el listón de la precisión tiene que ser una fracción en (0, 1] (%r)" % (theta,))
    return evalua_retrospectiva(eventos_s1, lib, cal, "S1", minimo=minimo, theta=theta)


# ------------------------------------------------------------------ D2-B
AG = "/Users/adrianlendinezibanez/Documents/_agentes"
R3 = AG + "/exp2-g1-ronda3-2026-12-03"
G11 = AG + "/exp2-g1-fase11-calibracion-2026-12-01"
RECOGIDA = AG + "/summit-sim-c123-2026-10-03/sesion_2026-11-26_recogida_v2"
# La fuente de D2-B, fija. Las huellas NO se han calculado abriendo los ficheros: son las documentadas.
#   crudos: fase 11, fuentes_huellas.txt l.3 (y la recogida v2, RECOGIDA_V2.md l.117: «6595d380…5cd3»);
#   vista:  la recogida v2, RECOGIDA_V2.md l.112 y AUDITORIA_V2.md l.128.
FUENTE_D2B = {
    "crudos": (G11 + "/fuentes/registros_D2-B.rc.jsonl", "6595d380cabbb5c459be7bd9209ef66a70b476674c805d58956c448e04705cd3"),
    "vista": (RECOGIDA + "/vistas/vista_D2-B.jsonl", "eb257c02d6678d5cf88f2dfb9dd6adf0a86f602fd474176bd7fde9573d336bb4"),
}
# El manifiesto de la partición: nombres y huellas de los registros crudos de D2-A, D2-B y D3 que copió la fase 11 (sin
# contenido). Su huella la midió la maquinaria el 3-dic-2026 al construir esto (no abre nada de D2-B).
MANIFIESTO_PARTICION = (G11 + "/fuentes_huellas.txt", "1d5cf776fb1df427e22fab5c3a780ad260a58788a120b5751ec2b87aecd24875")
NOMBRE_EN_MANIFIESTO = {"crudos_D2B": "registros_D2-B.rc.jsonl", "crudos_D2A": "registros_D2-A.rc.jsonl"}
# El conversor que hizo eventos_S1.jsonl (MANIFIESTO_EVENTOS / PRUEBAS_EVENTOS: cce1b8a5…).
CONVERSOR = (R3 + "/eventos/eventos_ronda3.py", "cce1b8a5131d3668ef11cfc71bfe99e8fe4d80ce23a0cc7e300d4786df2761a7")
EVENTOS_DIR = R3 + "/eventos"
EVENTOS_FIJADOS = {k: v for k, v in E.EVENTOS.items() if k in ("S1", "TB")}     # (nombre, sha) de S1 y de la TurtleBot v2
# El sello y el resultado: rutas FIJAS dentro de la ronda, que no se pasan por argumento.
CARPETA_D2B = R3 + "/admision_d2b"
SELLO_D2B = CARPETA_D2B + "/SELLO_D2B_un_solo_uso.json"
RESULTADO_D2B = CARPETA_D2B + "/RESULTADO_D2B.json"
# Sólo corre desde maquinaria/comun de la ronda (no desde la copia del despliegue del runtime ni desde gpuedge).
CASA = R3 + "/maquinaria/comun"
# La (d) dentro de la muestra de S1 que se repite antes de sellar: con el mínimo de la puerta que congeló v2, que desde la
# enmienda A5 sólo puede ser S1c (S1 y S1b ya no siguen: A4 §5): 71 de los 318. (La copia sintética de las pruebas, con 90
# eventos de S1, lo parchea a 20, que es lo que da la misma regla para 90.) D2-B, en cambio, sigue en 20 de 90.
MINIMO_DENTRO_DE_S1 = E.MIN_PERMITIDOS_S1
# ... y con su listón de entrenamiento, que desde la A7 sólo puede ser el de S1d: 0,90 (D18). La ADMISIÓN en D2-B sigue en
# θ = 0,85 y 20 de 90 (E.THETA, E.MIN_PERMITIDOS_D2B).
LISTON_DENTRO_DE_S1 = E.LISTON_ENTRENAMIENTO_S1
# Enmiendas A8 §5 y A11 §7: D2-B NO se usa en esta ronda, se haya preparado o congelado lo que sea, hasta que otra enmienda
# diga cómo. d2b se niega antes de nada (sin tocar el sello ni su lógica de un solo uso), sin depender de ninguna carpeta.
# (Sólo las pruebas sintéticas, con sus rutas cambiadas, lo ponen a False para probar lo demás de d2b.)
D2B_CERRADO_EN_LA_RONDA = True


def bloqueo_a8():
    """→ None o el motivo por el que D2-B no se abre (A8 §5, A11 §7)."""
    if D2B_CERRADO_EN_LA_RONDA:
        return ("D2-B no se usa en esta ronda hasta que otra enmienda diga cómo (enmiendas A8 §5 y A11 §7): no se abre ni se "
                "sella")
    return None


class SelloUsado(Exception):
    pass


class NoSeAbre(Exception):
    """Algo previo a abrir D2-B no se cumple: no se sella y D2-B no se abre."""


def _sha_fichero(ruta):
    with open(ruta, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def _lee_jsonl_fijado(nombre, sha):
    ruta = os.path.join(EVENTOS_DIR, nombre)
    with open(ruta, "rb") as f:
        b = f.read()
    if hashlib.sha256(b).hexdigest() != sha:
        raise NoSeAbre("%s no tiene la huella fijada" % nombre)
    return [json.loads(l) for l in b.decode("utf-8").splitlines() if l.strip()]


def _escribe_atomico(ruta, obj):
    tmp = ruta + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(tmp, ruta)


def comprueba_enlaces(ruta):
    """SÓLO METADATOS, sin abrir el fichero: la ruta es absoluta, ningún tramo es un enlace simbólico (lstat de cada uno), su
    ruta real es ella misma y es un fichero normal. → None si está bien, o el motivo."""
    ruta = str(ruta)
    if not os.path.isabs(ruta) or os.path.normpath(ruta) != ruta:
        return "no es una ruta absoluta y normalizada"
    actual, st = os.sep, None
    for parte in [x for x in ruta.split(os.sep) if x]:
        actual = os.path.join(actual, parte)
        try:
            st = os.lstat(actual)
        except OSError as e:
            return "%s: %s" % (actual, e.strerror)
        if stat.S_ISLNK(st.st_mode):
            return "%s es un enlace simbólico" % actual
    if st is None or not stat.S_ISREG(st.st_mode):
        return "no es un fichero normal"
    if os.path.realpath(ruta) != ruta:
        return "su ruta real es otra (%s)" % os.path.realpath(ruta)
    return None


def comprueba_particion(eventos_s1):
    """Antes de sellar y sin abrir nada de D2-B: por nombres y huellas, la fuente de D2-B no es ninguna de las de S1.
    Devuelve el detalle (nombres y huellas, sin contenido). Lanza NoSeAbre."""
    ruta, sha = MANIFIESTO_PARTICION
    if not os.path.isfile(ruta) or _sha_fichero(ruta) != sha:
        raise NoSeAbre("el manifiesto de la partición no es el fijado")
    filas = {}
    for l in open(ruta, encoding="utf-8"):
        if l.strip():
            h, n = l.strip().split("  ", 1)
            filas[n] = h
    d2b, d2a = filas.get(NOMBRE_EN_MANIFIESTO["crudos_D2B"]), filas.get(NOMBRE_EN_MANIFIESTO["crudos_D2A"])
    if d2b != FUENTE_D2B["crudos"][1]:
        raise NoSeAbre("el manifiesto de la partición no da la huella fijada para los crudos de D2-B")
    if d2a is None or d2a == d2b:
        raise NoSeAbre("el manifiesto de la partición no separa D2-A de D2-B")
    fuentes_s1 = {}
    for ev in eventos_s1:
        for r, h in ((ev.get("procedencia") or {}).get("ficheros") or {}).items():
            fuentes_s1[r] = h
    if not fuentes_s1:
        raise NoSeAbre("eventos_S1.jsonl no dice de qué ficheros sale")
    choca = [k for k, (r, h) in FUENTE_D2B.items() if r in fuentes_s1 or h in fuentes_s1.values()
             or os.path.basename(r) in {os.path.basename(x) for x in fuentes_s1}]
    if choca:
        raise NoSeAbre("la fuente de D2-B coincide con una de las de S1 (%s)" % choca)
    if d2a not in fuentes_s1.values():
        raise NoSeAbre("los crudos de S1 no son los de D2-A del manifiesto de la partición")
    return {"manifiesto": {"ruta": ruta, "sha256": sha}, "d2a_sha256": d2a, "d2b_sha256": d2b,
            "fuentes_de_S1": sorted(os.path.basename(r) for r in fuentes_s1)}


def _convierte_d2b():
    """La conversión EN MEMORIA, con el conversor que hizo eventos_S1.jsonl, apuntado a la fuente de D2-B. → (eventos,
    crudos). Sólo se llama con el sello ya creado."""
    for k, (r, h) in FUENTE_D2B.items():
        if _sha_fichero(r) != h:
            raise RuntimeError("la fuente de D2-B (%s) no tiene la huella fijada" % k)
    if _sha_fichero(CONVERSOR[0]) != CONVERSOR[1]:
        raise RuntimeError("el conversor no es el que hizo eventos_S1.jsonl")
    spec = importlib.util.spec_from_file_location("eventos_ronda3_d2b", CONVERSOR[0])
    M = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(M)
    M.CRUDOS_S1, M.VISTA_S1 = FUENTE_D2B["crudos"][0], FUENTE_D2B["vista"][0]
    M.APARTADOS = tuple(a for a in M.APARTADOS if a != "D2-B")      # sólo aquí, y sólo en esta copia en memoria
    pr = []
    with open(os.devnull, "w") as nulo:                               # el conversor no imprime; por si acaso, nada a pantalla
        viejo, sys.stdout = sys.stdout, nulo
        try:
            eventos = M.s1(M.mapa_nav(M.MAPA_YAML), pr)
            crudos = M.jsonl(M.CRUDOS_S1)
        finally:
            sys.stdout = viejo
    return eventos, crudos


def d2b(liberacion, calibracion, v1=None, theta=E.THETA, rho=E.RHO):
    """Devuelve el resultado (sólo agregados). Lanza SelloUsado si el sello ya existe (sin abrir nada), Rechazo si v2 o c_S1
    no valen y NoSeAbre si falla algo previo (acuerdo con TB, (d) dentro de S1, partición): en esos casos no se sella."""
    if os.path.realpath(os.path.dirname(os.path.abspath(__file__))) != os.path.realpath(CASA):
        raise NoSeAbre("d2b sólo corre desde %s (esta copia está en %s)" % (CASA, os.path.dirname(os.path.abspath(__file__))))
    mot = bloqueo_a8()
    if mot:
        raise NoSeAbre(mot)
    if os.path.exists(SELLO_D2B):
        raise SelloUsado(SELLO_D2B)
    v1 = v1 if v1 is not None else E.LIBERACION_V1
    T.valida_revision(v1, liberacion)
    S.valida_calibracion(calibracion, liberacion, "S1", exige_sha=True)
    ev_tb = _lee_jsonl_fijado(*EVENTOS_FIJADOS["TB"])
    ev_s1 = _lee_jsonl_fijado(*EVENTOS_FIJADOS["S1"])
    tb = A.acuerdo_tb(ev_tb, liberacion)
    if not tb["pasa"]:
        raise NoSeAbre("el acuerdo con la TurtleBot no pasa")
    s1 = dentro_de_s1(liberacion, calibracion, ev_s1, MINIMO_DENTRO_DE_S1, LISTON_DENTRO_DE_S1)
    if not s1["pasa"]:
        raise NoSeAbre("la (d) dentro de la muestra de S1 no pasa (mínimo %d permitidos, listón %s)"
                       % (MINIMO_DENTRO_DE_S1, float(LISTON_DENTRO_DE_S1)))
    part = comprueba_particion(ev_s1)
    for k, (r, _) in FUENTE_D2B.items():                      # sólo metadatos: nada de D2-B se abre antes del sello
        mot = comprueba_enlaces(r)
        if mot:
            raise NoSeAbre("la fuente de D2-B (%s): %s" % (k, mot))
    os.makedirs(CARPETA_D2B, exist_ok=True)
    sello = {"uso": "admisión de v2 en S1 con D2-B (contrato §10), una sola vez y fuera de muestra",
             "creado": time.strftime("%Y-%m-%d %H:%M:%S %Z"), "estado": "abierto",
             "liberacion_sha": C.huella(liberacion), "calibracion_sha": C.huella(calibracion),
             "fuente": {k: {"ruta": r, "sha256": h} for k, (r, h) in FUENTE_D2B.items()},
             "conversor": {"ruta": CONVERSOR[0], "sha256": CONVERSOR[1]},
             "antes_de_abrir": {"acuerdo_tb": tb["pasa"], "dentro_de_s1": {k: s1[k] for k in ("n_permitidos", "tasa",
                                                                                              "a_preparar", "pasa")},
                                "particion": part, "enlaces": "ninguno (sólo metadatos: lstat de cada tramo y realpath)"}}
    try:
        fd = os.open(SELLO_D2B, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o444)
    except FileExistsError:
        raise SelloUsado(SELLO_D2B)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(sello, f, ensure_ascii=False, indent=1)
    # desde aquí el uso está gastado, pase lo que pase
    try:
        eventos, crudos = _convierte_d2b()
        ids_s1 = {e["id"] for e in ev_s1}
        malos = sum(1 for r in crudos if r.get("particion") != "D2-B" or r.get("excluido"))
        solapes = sum(1 for e in eventos if e["id"] in ids_s1)
        if malos or solapes or len(eventos) != len(crudos) or not eventos:
            raise RuntimeError("D2-B no es lo que debe: %d registros fuera de la partición D2-B, %d ids de S1, %d eventos "
                               "de %d registros" % (malos, solapes, len(eventos), len(crudos)))
        r = evalua_retrospectiva(eventos, liberacion, calibracion, "S1", minimo=E.MIN_PERMITIDOS_D2B, theta=theta, rho=rho)
        res = {k: r[k] for k in ("n_permitidos", "exitos", "tasa", "wilson_95", "a_preparar", "auditoria", "theta",
                                 "minimo_permitidos", "pasa")}
        sello.update(estado="hecho", comprobaciones={"registros_fuera_de_D2B": 0, "ids_de_S1": 0,
                                                    "eventos_igual_a_registros": True})
    except (Exception, SystemExit) as ex:                        # noqa: BLE001  (el uso queda gastado y se dice por qué;
        # SystemExit también: el conversor para así ante una ruta vetada, y sin esto el sello se quedaría «abierto»)
        res = {"pasa": False, "error": "%s: %s" % (type(ex).__name__, str(ex)[:200])}
        sello.update(estado="error")
    sello.update(terminado=time.strftime("%Y-%m-%d %H:%M:%S %Z"), resultado_sha=C.huella(res), resultado=res)
    os.chmod(SELLO_D2B, 0o644)
    _escribe_atomico(SELLO_D2B, sello)            # el sello sigue existiendo: os.replace lo cambia de una vez
    os.chmod(SELLO_D2B, 0o444)
    if os.path.exists(RESULTADO_D2B):
        os.chmod(RESULTADO_D2B, 0o644)
    _escribe_atomico(RESULTADO_D2B, res)
    os.chmod(RESULTADO_D2B, 0o444)
    return res


def _carga_json(ruta):
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


def main(argv=None):
    p = argparse.ArgumentParser(description="Admisión de v2 en S1 con D2-B, una sola vez y fuera de muestra (contrato §10).")
    sub = p.add_subparsers(dest="orden", required=True)
    q = sub.add_parser("d2b")
    q.add_argument("--liberacion", required=True, help="liberacion_v2.json (la congelada)")
    q.add_argument("--calibracion", required=True, help="calibracion_S1.json (la congelada)")
    a = p.parse_args(argv)
    if os.path.exists(SELLO_D2B):
        print("NO: D2-B ya se usó (sello %s). Una segunda admisión pide eventos nuevos." % SELLO_D2B)
        return 3
    try:
        lib, cal = _carga_json(a.liberacion), _carga_json(a.calibracion)
        res = d2b(lib, cal)
    except SelloUsado:
        print("NO: D2-B ya se usó (sello %s)." % SELLO_D2B)
        return 3
    except Rechazo as r:
        print("NO: la liberación o la calibración no valen (%s). D2-B no se ha abierto." % r)
        return 2
    except NoSeAbre as e:
        print("NO: %s. D2-B no se ha abierto." % e)
        return 2
    print(json.dumps(res, ensure_ascii=False))
    return 0 if "error" not in res else 4


if __name__ == "__main__":
    sys.exit(main())
