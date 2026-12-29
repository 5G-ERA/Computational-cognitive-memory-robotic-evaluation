#!/usr/bin/env python3
"""Ronda 3 · v2 es una revisión heredada de v1 («typed», contrato §2) · 3-dic-2026 · sin modelos ni red.

valida_revision(v1, v2) comprueba:
  · las dos son liberaciones válidas (esquemas.valida_liberacion: reglas sólo sobre Z, sin ciclos en «precede»…);
  · v1 está entera dentro de v2: cada meta-parámetro, rol, relación y envolvente de v1 aparece en v2 con el mismo JSON
    canónico (claves ordenadas), también su texto. Si falta, «v1_quitado»; si cambia, «v1_cambiado»;
  · lo añadido: los meta-parámetros nuevos llevan puesto_por: model; los roles, relaciones y envolventes nuevos se
    admiten. Endurecer el cruce se hace añadiendo un «precede» hacia él, sin tocar su regla (rule revision);
  · hay al menos un meta-parámetro nuevo: es lo que define esta revisión («new meta-parameter plus the roles and rules
    that use it», documento de Renxi, caso Hidden distinction).

v1 entra como parámetro: hay que pasar la MISMA v1 que fue en el mensaje (por defecto, entradas.LIBERACION_V1).
"""
try:
    from . import condiciones as C, entradas as E, esquemas as S
except ImportError:
    import condiciones as C, entradas as E, esquemas as S

Rechazo = C.Rechazo

IDENTIDAD = {
    "meta_parametros": lambda x: x["nombre"],
    "roles": lambda x: x["nombre"],
    "relaciones": lambda x: (x["tipo"], x["antes"], x["despues"]),
    "envolventes": lambda x: (x["rol"], x["participante"]),
}


def valida_revision(v1, v2):
    """Devuelve lo añadido: {"meta_parametros": [...], "roles": [...], "relaciones": [...], "envolventes": [...]}."""
    S.valida_liberacion(v1)
    S.valida_liberacion(v2)
    if v1["version"] != "v1":
        raise Rechazo("version_invalida", "la de partida tiene que ser v1")
    if v2["version"] != "v2":
        raise Rechazo("version_invalida", "la revisión tiene que ser v2")
    anadidos = {}
    for campo, ident in IDENTIDAD.items():
        en_v2 = {ident(x): x for x in v2[campo]}
        de_v1 = set()
        for x in v1[campo]:
            k = ident(x)
            de_v1.add(k)
            if k not in en_v2:
                raise Rechazo("v1_quitado", "%s: falta %r de v1" % (campo, k))
            if C.canon(en_v2[k]) != C.canon(x):
                raise Rechazo("v1_cambiado", "%s: %r no es igual al de v1" % (campo, k))
        anadidos[campo] = [x for x in v2[campo] if ident(x) not in de_v1]
    for mp in anadidos["meta_parametros"]:
        if mp["puesto_por"] != "model":
            raise Rechazo("anadido_no_del_modelo", "meta-parámetro añadido «%s» con puesto_por %r"
                          % (mp["nombre"], mp["puesto_por"]))
    if not anadidos["meta_parametros"]:
        raise Rechazo("sin_meta_parametro_nuevo", "v2 no añade ningún meta-parámetro")
    return anadidos


def es_v1_de_personas(v1):
    """True si v1 es la de entradas.py (ENTRADAS A), por su JSON canónico."""
    return C.canon(v1) == C.canon(E.LIBERACION_V1)
