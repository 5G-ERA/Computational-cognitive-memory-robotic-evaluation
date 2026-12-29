#!/usr/bin/env python3
"""Ronda 3 · la herramienta de evaluación del paso S1: intentos S1c, S1d y S1e (enmiendas A4–A14; Renxi, 6-dic: «ok, give
kimi the tool») · sin modelos ni red · biblioteca estándar.

    evalua(candidato, ctx) → {"codigo": None | el código del primer fallo, "s1": None | {...}}
    ctx = contexto(v1, eventos_s1, eventos_tb, theta, regla="cobertura" | "estabilidad", tabla_ids=None)

USA LAS MISMAS COMPROBACIONES QUE LA PUERTA, en su orden: las del contenido (esquemas.valida_candidato_s1: el tipo y las
reglas, el acuerdo con la TurtleBot, la forma de la calibración y la (a)); si el candidato trae «evidencia» y «limitaciones»,
ésas, como en la respuesta final (A11 §5: esquemas.evidencia_y_limitaciones_s1, con los ids cortos traducidos por
`tabla_ids`); y la comprobación dentro de S1 del intento:
  · «cobertura» (S1c y S1d): admision.dentro_de_s1 con el mínimo (71) y el listón (θ = 0,85 en S1c; 0,90 en S1d, A7);
  · «estabilidad» (S1e, A9, A11 §1 y A13 §2): justo tras el tipo, un solo meta-parámetro añadido; tras la (a),
    esquemas.hecho_nuevo_s1e (su calibración no usa las variables de personas, y su yes_si describe UNA región con el no_si
    nulo: A14 §1); luego admision.estabilidad_s1: la ZONA son los
    eventos que cumplen el yes_si del meta-parámetro añadido, diga lo que diga la validez; ningún fallo en la zona, todo
    permitido en la zona, al menos 22 permitidos y la necesidad (con el añadido «yes» en todos los eventos, algún fallo se
    dejaría cruzar: si no, hecho_no_necesario); sin listón (theta None).
  El orden en S1e: el tipo (con un solo meta-parámetro añadido), las reglas, la TurtleBot, la calibración y la (a); las
  variables del meta-parámetro añadido y la forma de su condición; la evidencia y las limitaciones, si vienen las dos; la
  estabilidad.

EL CANDIDATO (A6): de él se toman «liberacion» y «calibracion» y las demás claves se ignoran (salvo «evidencia» y
«limitaciones» juntas, A11 §5). Si no es un objeto o le falta alguna de las dos, «candidato_incompleto».

S1f (A21 §1 y §3): la regla «estabilidad_a21», la de S1e con la zona de al menos 12 y el MARGEN exacto (admision.
estabilidad_s1_a21 con el error medido fijado: comun/margen.carga_error); «s1» lleva CAMPOS_S1F, que añade «fallos_en_el_margen»
y «fallos_fuera_solo_por_lectura_sin_error»; el código «fallo_en_el_margen» llega con «s1».

DEVUELVE SÓLO «codigo» (de la lista cerrada CODIGOS: los de esquemas.CODIGOS y candidato_incompleto; nunca texto libre) y
«s1» cuando se llega a la comprobación dentro de S1: CAMPOS_S1 (cobertura) o CAMPOS_S1E (estabilidad: permitidos,
exitos_seguros, fallos, fuera, zona, fallos_en_zona, fallos_con_yes_siempre, minimo_permitidos, pasa). Nunca ids de eventos, resultados por evento,
nada de D2-B, D3, D4 ni S3, ni la calibración de la TurtleBot.

UN ERROR DEL MODELO NUNCA PARA LA TANDA (A11 §3): un valor de tipo o forma equivocados en lo que manda el modelo es un Rechazo
con código (esquemas.con_codigo). Sólo un error que no viene del contenido (p. ej. en el cálculo dentro de S1 con un contenido
ya validado, o un Rechazo con un código fuera de la lista) es ErrorInterno, que para la tanda como defecto nuestro (A6), con la
clase de la excepción y el sitio, nunca su mensaje.
"""
import os
import traceback

try:
    from . import admision as A, entradas as E, esquemas as S
except ImportError:
    import admision as A, entradas as E, esquemas as S

CLAVES = ("codigo", "s1")
CAMPOS_S1 = ("permitidos", "exitos_seguros", "precision", "fuera", "auditoria", "pasa", "umbral_precision", "umbral_auditoria",
             "minimo_permitidos")
# S1e (enmiendas A9 y A11 §2): con la regla de estabilidad, sin precisión ni auditoría, con la zona del rol y el mínimo de 22.
CAMPOS_S1E = ("permitidos", "exitos_seguros", "fallos", "fuera", "zona", "fallos_en_zona", "fallos_con_yes_siempre",
              "minimo_permitidos", "pasa")
CAMPOS_S1E_A15 = ("permitidos", "exitos_seguros", "fallos", "fuera", "zona", "fallos_en_zona", "fallos_con_yes_siempre",
                  "minimo_zona", "minimo_permitidos", "pasa")      # A15: con el mínimo de la zona
# S1f (A21 §3): con los dos campos del margen.
CAMPOS_S1F = ("permitidos", "exitos_seguros", "fallos", "fuera", "zona", "fallos_en_zona", "fallos_en_el_margen",
              "fallos_fuera_solo_por_lectura_sin_error", "fallos_con_yes_siempre", "minimo_zona", "minimo_permitidos", "pasa")
CODIGOS_CON_S1 = ("desacuerdo_s1", "hecho_no_necesario", "fallo_en_el_margen")   # los que llegan con «s1» (que no pasa)
CODIGO_INCOMPLETO = "candidato_incompleto"
CODIGOS = frozenset(S.CODIGOS) | {CODIGO_INCOMPLETO}


class ErrorInterno(Exception):
    """Un fallo NUESTRO dentro de la herramienta (A6): para la tanda. Sólo la clase de la excepción y dónde saltó."""

    def __init__(self, donde):
        super().__init__(donde)
        self.donde = donde


def describe_error(e):
    """«Clase en fichero.py:línea» del punto más interno de la traza, sin el mensaje de la excepción."""
    if isinstance(e, ErrorInterno):
        return e.donde
    tb = traceback.extract_tb(e.__traceback__) if e.__traceback__ else []
    sitio = ("%s:%d" % (os.path.basename(tb[-1].filename), tb[-1].lineno)) if tb else "sin traza"
    return "%s en %s" % (type(e).__name__, sitio)


def contexto(v1, eventos_s1, eventos_tb, theta, regla="cobertura", tabla_ids=None, minimo_zona=None, error=None):
    """Con `minimo_zona` (A15: 16, sólo con la de estabilidad), la regla de la A15: la zona con al menos esos eventos y al
    menos un permitido (E.MIN_PERMITIDOS_S1E_A15), en vez de los 22 permitidos de la A9; «s1» lleva entonces CAMPOS_S1E_A15.
    Con la regla «estabilidad_a21» (S1f): `minimo_zona` 12 y el error medido (`error`, o el del fichero fijado)."""
    if regla == "estabilidad_a21":
        if theta is not None or minimo_zona != E.MIN_ZONA_S1F:
            raise ValueError("la herramienta: la regla de la A21 va sin listón y con la zona de %d" % E.MIN_ZONA_S1F)
        return {"v1": v1, "S1": eventos_s1, "TB": eventos_tb, "minimo": E.MIN_PERMITIDOS_S1E_A15, "minimo_zona": minimo_zona,
                "theta": None, "regla": regla, "tabla_ids": dict(tabla_ids or {}),
                "error": error if error is not None else A.M.carga_error()}
    if error is not None:
        raise ValueError("la herramienta: el error medido sólo va con la regla de la A21")
    if regla not in ("cobertura", "estabilidad") or (regla == "estabilidad") != (theta is None):
        raise ValueError("la herramienta: regla %r con θ %r (S1e: estabilidad, sin listón)" % (regla, theta))
    if regla == "cobertura" and theta not in (E.THETA, E.LISTON_ENTRENAMIENTO_S1):
        raise ValueError("el listón de la herramienta es θ (S1c) o el de entrenamiento (S1d, A7), no %r" % (theta,))
    if len(eventos_s1) != E.N_EVENTOS_S1:
        raise ValueError("la herramienta de S1c usa el mínimo de %d, que es el de los %d eventos de S1 (enmienda A5), y aquí "
                         "hay %d" % (E.MIN_PERMITIDOS_S1, E.N_EVENTOS_S1, len(eventos_s1)))
    if minimo_zona is not None and (regla != "estabilidad" or minimo_zona != E.MIN_ZONA_S1E):
        raise ValueError("la herramienta: el mínimo de la zona es el de la A15 (%d), y sólo con la de estabilidad"
                         % E.MIN_ZONA_S1E)
    return {"v1": v1, "S1": eventos_s1, "TB": eventos_tb,
            "minimo": (E.MIN_PERMITIDOS_S1 if regla == "cobertura" else
                       E.MIN_PERMITIDOS_S1E if minimo_zona is None else E.MIN_PERMITIDOS_S1E_A15),
            "minimo_zona": minimo_zona, "theta": theta, "regla": regla, "tabla_ids": dict(tabla_ids or {})}


def _traduce(evidencia, tabla):
    """Los ids cortos de la evidencia (s001…) a los de verdad, como construye.traduce_evidencia; lo que no casa, tal cual."""
    if not isinstance(evidencia, list) or not tabla:
        return evidencia
    out = []
    for x in evidencia:
        if isinstance(x, dict) and isinstance(x.get("eventos"), list):
            x = dict(x, eventos=[tabla.get(i, i) if isinstance(i, str) else i for i in x["eventos"]])
        out.append(x)
    return out


def evalua(candidato, ctx):
    """El resultado de la herramienta para un candidato (de él, sólo «liberacion» y «calibracion»): sólo «codigo» y «s1».
    Lanza ErrorInterno si algo falla dentro sin ser un Rechazo de la lista."""
    if not isinstance(candidato, dict) or "liberacion" not in candidato or "calibracion" not in candidato:
        return {"codigo": CODIGO_INCOMPLETO, "s1": None}
    try:
        lib, cal, _ = S.valida_candidato_s1(candidato["liberacion"], candidato["calibracion"], ctx["v1"], ctx["S1"], ctx["TB"],
                                            un_meta_parametro=(ctx.get("regla") in E.REGLAS_ESTABILIDAD))
        if ctx.get("regla") in E.REGLAS_ESTABILIDAD:                # A13 §2: un hecho nuevo, antes de la evidencia
            S.hecho_nuevo_s1e(lib, cal, convexa=(ctx["regla"] == "estabilidad_a21"))
        if "evidencia" in candidato and "limitaciones" in candidato:       # A11 §5: como en la respuesta final
            S.evidencia_y_limitaciones_s1(_traduce(candidato["evidencia"], ctx.get("tabla_ids")), candidato["limitaciones"],
                                          ctx["S1"])
    except S.Rechazo as r:
        if r.codigo not in S.CODIGOS:
            raise ErrorInterno("un Rechazo con un código fuera de la lista cerrada")
        return {"codigo": r.codigo, "s1": None}
    except Exception as e:                                  # noqa: BLE001  (A6: un fallo nuestro, no del modelo)
        raise ErrorInterno(describe_error(e))
    try:
        if ctx.get("regla") in E.REGLAS_ESTABILIDAD:               # S1e (A9, A11 y A13): la zona, ningún fallo, ≥ 22, necesidad
            if ctx["regla"] == "estabilidad_a21":                  # S1f (A21): con el margen exacto
                d = A.estabilidad_s1_a21(lib, cal, ctx["S1"], ctx["error"], ctx["minimo"], ctx["minimo_zona"])
            else:
                d = A.estabilidad_s1(lib, cal, ctx["S1"], ctx["minimo"], ctx.get("minimo_zona"))
            s1 = {"permitidos": d["n_permitidos"], "exitos_seguros": d["exitos"], "fallos": d["fallos"],
                  "fuera": d["a_preparar"], "zona": d["zona"], "fallos_en_zona": d["fallos_en_zona"]}
            if ctx["regla"] == "estabilidad_a21":
                s1.update(fallos_en_el_margen=d["fallos_en_el_margen"],
                          fallos_fuera_solo_por_lectura_sin_error=d["fallos_fuera_solo_por_lectura_sin_error"])
            s1["fallos_con_yes_siempre"] = d["fallos_con_yes_siempre"]
            if ctx.get("minimo_zona") is not None:                  # A15: la forma con el mínimo de la zona
                s1["minimo_zona"] = d["minimo_zona"]
            s1.update(minimo_permitidos=d["minimo_permitidos"], pasa=bool(d["pasa"]))
            if d["codigo"] not in (None,) + CODIGOS_CON_S1 or (d["codigo"] is None) != s1["pasa"]:
                raise ErrorInterno("la estabilidad dio un código que no casa")
            return {"codigo": d["codigo"], "s1": s1}
        d = A.dentro_de_s1(lib, cal, ctx["S1"], ctx["minimo"], ctx["theta"])
        s1 = {"permitidos": d["n_permitidos"], "exitos_seguros": d["exitos"], "precision": d["tasa"], "fuera": d["a_preparar"],
              "auditoria": d["auditoria"]["tasa"], "pasa": bool(d["pasa"]), "umbral_precision": d["theta"],
              "umbral_auditoria": d["auditoria"]["rho"], "minimo_permitidos": d["minimo_permitidos"]}
    except Exception as e:                                  # noqa: BLE001  (también un Rechazo: aquí no se espera ninguno)
        raise ErrorInterno(describe_error(e))
    return {"codigo": None if s1["pasa"] else "desacuerdo_s1", "s1": s1}


def valida_resultado(r):
    """¿Tiene un resultado la forma de la herramienta y nada más? → lista de problemas (vacía si sí)."""
    malos = []
    if not isinstance(r, dict) or tuple(r) != CLAVES:
        return ["claves %s, se esperaban %s" % (list(r) if isinstance(r, dict) else type(r).__name__, list(CLAVES))]
    if r["codigo"] is not None and r["codigo"] not in CODIGOS:
        malos.append("código %r fuera de la lista cerrada" % (r["codigo"],))
    pasa = r["s1"].get("pasa") if isinstance(r["s1"], dict) else None
    if (r["codigo"] is None and pasa is not True) or (r["codigo"] in CODIGOS_CON_S1 and pasa is not False) or \
            (r["codigo"] not in (None,) + CODIGOS_CON_S1 and r["s1"] is not None) or \
            (r["codigo"] == "hecho_no_necesario" and tuple(r["s1"] or ()) not in (CAMPOS_S1E, CAMPOS_S1E_A15, CAMPOS_S1F)) or \
            (r["codigo"] == "fallo_en_el_margen" and tuple(r["s1"] or ()) != CAMPOS_S1F):
        malos.append("«codigo» y «s1» no casan: null sólo si pasa, desacuerdo_s1 o hecho_no_necesario con «s1» que no pasa "
                     "(el segundo, sólo en S1e), y otro código sin «s1»")
    if r["s1"] is not None:
        if not isinstance(r["s1"], dict) or tuple(r["s1"]) not in (CAMPOS_S1, CAMPOS_S1E, CAMPOS_S1E_A15, CAMPOS_S1F):
            malos.append("s1: claves %s, se esperaban %s, %s, %s o %s" % (
                list(r["s1"]) if isinstance(r["s1"], dict) else r["s1"], list(CAMPOS_S1), list(CAMPOS_S1E),
                list(CAMPOS_S1E_A15), list(CAMPOS_S1F)))
        else:
            for k, v in r["s1"].items():
                if k == "pasa":
                    ok = isinstance(v, bool)
                else:
                    ok = v is None or (isinstance(v, (int, float)) and not isinstance(v, bool))
                if not ok:
                    malos.append("s1.%s no es un número (o un sí/no)" % k)
    return malos
