#!/usr/bin/env python3
"""Ronda 3 · la base de una frontera para C3 (contrato §4) · 3-dic-2026 · sin modelos ni red.

De las lecturas y los canales de un estado, con la liberación y la calibración de la clase, el código calcula:
  · g, el valor de cada meta-parámetro (contrato §3):
        fuera de «validez» → na; si cumple yes_si → yes; si no, y no_si es null o se cumple → no; en otro caso → na.
    Si a una condición le falta una variable (null o ausente), no se puede evaluar y cuenta como no cumplida para «yes»
    y para «no»: el valor sale na. Lo mismo con «validez»: sin poder evaluarla, todo na;
  · el estado de cada rol:
        FUERA DE VALIDEZ (o sin poder evaluarla), TODOS los roles unresolved (M7 de la revisión del código; decisión 11 de
            la coordinación, 3-dic-2026): ningún rol es candidato y la frontera acaba en Abort. Antes, un rol cuyo
            aplicable_si no nombraba ningún z (p. ej. {"const": true}) salía applicable fuera de validez;
        dentro, unresolved si su aplicable_si nombra algún z que vale na;
        si no, inapplicable si tiene un predecesor («precede») cuyo completo_si no se cumple
            (un completo_si que nombra un z con na no se cumple);
        si no, applicable o inapplicable según aplicable_si;
  · los candidatos: cada (rol, participante, modo) de A con el rol applicable, en el orden de A.

calcula_base(frontera, lecturas, canales, lib, cal) devuelve el objeto del contrato §4, con las huellas (JSON canónico)
de la liberación y de la calibración.
"""
import copy

try:
    from . import condiciones as C, entradas as E, esquemas as S
except ImportError:
    import condiciones as C, entradas as E, esquemas as S

Rechazo = C.Rechazo


def estado_plano(lecturas, canales):
    """Las doce variables del formato de eventos en un solo diccionario; lo que falta, None."""
    lecturas, canales = lecturas or {}, canales or {}
    s = {x: lecturas.get(x) for x in E.LECTURAS}
    s.update({x: canales.get(x) for x in E.CANALES})
    return s


def dentro_de_validez(cal, estado):
    """True sólo si «validez» se puede evaluar en el estado y se cumple."""
    return C.evalua_lect(cal["validez"], estado) is True


def valores_z(cal, estado):
    zs = list(cal["c"])
    if not dentro_de_validez(cal, estado):
        return {z: "na" for z in zs}
    g = {}
    for z in zs:
        regla = cal["c"][z]
        si = C.evalua_lect(regla["yes_si"], estado)
        if si is None:
            g[z] = "na"
        elif si:
            g[z] = "yes"
        elif regla["no_si"] is None or C.evalua_lect(regla["no_si"], estado) is True:
            g[z] = "no"
        else:
            g[z] = "na"
    return g


def estados_roles(lib, g, dentro=True):
    """dentro=False (fuera de validez): todos unresolved, sin mirar las reglas (M7)."""
    roles = {r["nombre"]: r for r in lib["roles"]}
    if not dentro:
        return {nombre: "unresolved" for nombre in roles}
    pred = S.predecesores(lib)
    out = {}
    for nombre, ro in roles.items():
        if any(g[z] == "na" for z in C.toca_z(ro["aplicable_si"])):
            out[nombre] = "unresolved"
        elif any(not C.cumple_z(roles[p]["completo_si"], g) for p in pred[nombre]):
            out[nombre] = "inapplicable"
        else:
            out[nombre] = "applicable" if C.evalua_z(ro["aplicable_si"], g) else "inapplicable"
    return out


def candidatos(cal, estados):
    return [{"rol": a["rol"], "participante": a["participante"], "modo": m}
            for a in cal["A"] if estados.get(a["rol"]) == "applicable" for m in a["modos"]]


def calcula_base(frontera, lecturas, canales, lib, cal, valida=True):
    """Lanza Rechazo si la liberación o la calibración no valen (con valida=True)."""
    if valida:
        S.valida_calibracion(cal, lib, cal.get("clase") if isinstance(cal, dict) else None, exige_sha=True)
    estado = estado_plano(lecturas, canales)
    g = valores_z(cal, estado)
    # g en el orden de los meta-parámetros de la liberación
    g = {m["nombre"]: g[m["nombre"]] for m in lib["meta_parametros"]}
    est = estados_roles(lib, g, dentro=dentro_de_validez(cal, estado))
    return {"frontera": frontera, "lecturas": copy.deepcopy(lecturas), "canales": copy.deepcopy(canales),
            "g": g, "estados": est, "candidatos": candidatos(cal, est),
            "liberacion_sha": C.huella(lib), "calibracion_sha": C.huella(cal)}


def base_de_evento(ev, lib, cal, valida=False):
    """La base del estado de un evento etiquetado (sin frontera)."""
    return calcula_base(None, ev.get("lecturas"), ev.get("canales"), lib, cal, valida=valida)
