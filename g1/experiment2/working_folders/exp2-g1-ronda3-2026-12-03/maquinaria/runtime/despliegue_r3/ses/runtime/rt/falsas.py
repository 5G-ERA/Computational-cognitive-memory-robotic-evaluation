#!/usr/bin/env python3
"""¿Este artefacto o este rango está MARCADO como falso o sintético? · RONDA 4, 26-nov-2026 (REVISION_RONDA3 §2.2).

Una sola regla, que usan politica_de_trabajo.py, congela.py, prueba_carga.py y rt/carga.py (para que no diverjan):
  · por la RUTA (resuelta con realpath, así un enlace no la esconde): «falsa»/«falso», «sintétic»/«sintetic»,
    «synthetic», «fake» o «rt_humo» en cualquier parte de la ruta, sin distinguir mayúsculas;
  · por el CONTENIDO de un .json (o de un dict ya cargado):
      - una clave de primer nivel «falsa», «falso», «sintetico», «sintetica», «sintético», «sintética», «synthetic» o
        «fake» con valor verdadero;
      - las palabras FALSA, FALSO, SINTÉTICO o SINTÉTICA (y sin tilde, y en plural) EN MAYÚSCULAS en cualquier texto del
        fichero (se busca sobre el JSON vuelto a escribir con ensure_ascii=False, así un «\\u00c9» no lo esconde).
  · RONDA 7 (26-nov, REVISION_RONDA6 menor 2): también el contenido de un .jsonl, línea a línea (las listas de los
    lotes), con la misma regla, y además las claves de las listas de los humos («politica_humo», «tanda_humo»).
Las mayúsculas son a propósito: «false» de JSON o una palabra en minúscula de un modelo no cuentan. Toda política o rango
de PRUEBA se marca así al escribirlo (campo «falsa»: true y la palabra FALSA), y una política o rango de verdad no lleva
nada de esto. No abre nada más que el fichero que se le da.
"""
import json, os, re

RUTA = re.compile(r"(?i)(fals[ao]|sint[eé]tic|synthetic|fake|rt_humo)")
TEXTO = re.compile(r"\b(FALS[AO]S?|SINT[EÉ]TIC[AO]S?)\b")
CLAVES = ("falsa", "falso", "sintetico", "sintetica", "sintético", "sintética", "synthetic", "fake")
# RONDA 7: las listas de los humos (genera_humo*.py) llevan estas claves; en un .jsonl, cualquiera de ellas lo marca
HUMO = ("politica_humo", "tanda_humo")


def en_dict(d):
    """Motivo (texto) si el dict está marcado como falso o sintético; None si no."""
    if isinstance(d, dict):
        for k in CLAVES:
            if d.get(k):
                return "clave «%s» = %r" % (k, d[k])
    m = TEXTO.search(json.dumps(d, ensure_ascii=False))
    return "lleva la palabra «%s»" % m.group(1) if m else None


def marca(ruta):
    """Motivo (texto) si la ruta o el contenido del fichero lo marcan como falso o sintético; None si no."""
    real = os.path.realpath(ruta)
    for r in (ruta, real):
        m = RUTA.search(r)
        if m:
            return "la ruta %s lleva «%s»" % (r, m.group(1))
    if real.endswith(".json") and os.path.isfile(real):
        try:
            d = json.load(open(real, encoding="utf-8"))
        except (OSError, ValueError) as e:
            return "no se puede leer como JSON (%s)" % e
        m = en_dict(d)
        if m:
            return "%s %s" % (real, m)
    if real.endswith(".jsonl") and os.path.isfile(real):              # RONDA 7 (REVISION_RONDA6 menor 2): también las listas
        try:
            for i, l in enumerate(open(real, encoding="utf-8"), 1):
                if not l.strip():
                    continue
                d = json.loads(l)
                m = en_dict(d) or (("clave «%s» (lista del humo)" % next(k for k in HUMO if k in d)) if isinstance(d, dict) and
                                   any(k in d for k in HUMO) else None)
                if m:
                    return "%s línea %d %s" % (real, i, m)
        except (OSError, ValueError) as e:
            return "no se puede leer como JSON por líneas (%s)" % e
    return None
