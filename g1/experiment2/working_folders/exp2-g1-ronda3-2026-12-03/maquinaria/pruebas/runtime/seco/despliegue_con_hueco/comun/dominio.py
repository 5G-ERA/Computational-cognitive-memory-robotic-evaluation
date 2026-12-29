#!/usr/bin/env python3
"""Ronda 3 · el dominio del objetivo de «Target» (G1 de la revisión del código; decisión 7 de la coordinación) · 3-dic-2026.

Sin modelos ni red. La región en el marco de la puerta (d, l, θ) donde se admite una pose objetivo, la MISMA para C2 y C3:
  · está en comun/dominio_objetivo.json, con "aprobado" (true / false), su fuente (la última aprobación de Adrián, por ruta y
    sha), todas sus aprobaciones (el dominio, a4535715…; y el tope de d a 0,82 m, 75a53aed…, tras el grave G-A de la
    recomprobación) y de dónde sale la región (rango_D2A_p99.json, por sha, con el tope de d cambiado);
  · fuera de ella, la pose objetivo se rechaza y la frontera acaba en Abort, registrado: en C3, en la puerta
    (comun/puerta.py, objetivo_fuera_de_dominio); en C2 y C3, en la guarda común del runtime (rt/politicas_r3, fuera_de_dominio);
  · los bordes cuentan como dentro;
  · con "aprobado": false, los mensajes no la llevan (plantillas/construye.py) y los lanzadores y el bucle se niegan a correr
    de verdad. La puerta y la guarda la aplican igual (en seco).

  carga(ruta=None)        → el objeto, validado (Rechazo «dominio_mal_formado» si no tiene la forma)
  dentro(objetivo, region) → bool; objetivo = {"d", "l", "theta_deg"} o (d, l, θ)
  texto_region(region)    → «d from 0.4765 to 0.82 m, l from -0.1876 to 0.1953 m and theta_deg from -17.62 to 17.26 degrees»
"""
import json
import math
import os

try:
    from . import condiciones as C, entradas as E
except ImportError:
    import condiciones as C, entradas as E

Rechazo = C.Rechazo
RUTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), E.DOMINIO_FICHERO)
EJES = ("d", "l", "theta_deg")
CLAVES = {"aprobado", "fuente", "aprobaciones", "region", "de", "texto", "nota"}


def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def valida(obj):
    if not isinstance(obj, dict) or set(obj) != CLAVES:
        raise Rechazo("dominio_mal_formado", "claves %s; se esperan %s" % (sorted(obj) if isinstance(obj, dict) else obj,
                                                                           sorted(CLAVES)))
    if not isinstance(obj["aprobado"], bool):
        raise Rechazo("dominio_mal_formado", "«aprobado» es true o false")
    r = obj["region"]
    if not isinstance(r, dict) or set(r) != set(EJES):
        raise Rechazo("dominio_mal_formado", "la región lleva d, l y theta_deg")
    for k in EJES:
        lh = r[k]
        if not (isinstance(lh, list) and len(lh) == 2 and all(_num(x) for x in lh) and lh[0] < lh[1]):
            raise Rechazo("dominio_mal_formado", "región.%s: [bajo, alto] con bajo < alto" % k)
    def bien(f):
        return isinstance(f, dict) and isinstance(f.get("sha256"), str) and len(f["sha256"]) == 64 \
            and isinstance(f.get("ruta"), str)
    if not bien(obj["fuente"]):
        raise Rechazo("dominio_mal_formado", "la fuente lleva su ruta y su sha256")
    ap = obj["aprobaciones"]
    if not (isinstance(ap, list) and ap and all(bien(a) for a in ap)) or ap[-1]["sha256"] != obj["fuente"]["sha256"]:
        raise Rechazo("dominio_mal_formado", "las aprobaciones, con su ruta y su sha256; la última es la fuente")
    return obj


def carga(ruta=None):
    with open(ruta or RUTA, encoding="utf-8") as fh:
        return valida(json.load(fh))


def _tres(objetivo):
    if isinstance(objetivo, dict):
        return objetivo.get("d"), objetivo.get("l"), objetivo.get("theta_deg")
    return tuple(objetivo)


def dentro(objetivo, region):
    """¿Está la pose dentro de la región (bordes incluidos)? Una pose con un valor no numérico no lo está."""
    try:
        v = _tres(objetivo)
    except TypeError:
        return False
    if len(v) != 3 or not all(_num(x) for x in v):
        return False
    return all(region[k][0] <= x <= region[k][1] for k, x in zip(EJES, v))


def _n(x):
    s = repr(float(x))
    return s[:-2] if s.endswith(".0") else s


def texto_region(region):
    return "d from %s to %s m, l from %s to %s m and theta_deg from %s to %s degrees" % (
        _n(region["d"][0]), _n(region["d"][1]), _n(region["l"][0]), _n(region["l"][1]), _n(region["theta_deg"][0]),
        _n(region["theta_deg"][1]))
