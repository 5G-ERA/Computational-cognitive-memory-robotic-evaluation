#!/usr/bin/env python3
"""UNA sola tabla de categorías de fallo para c25, ccm, runtime y real (O-4 de REVISION.md) · 25-nov-2026.

Sólo biblioteca estándar: la importan ccm.py (sin numpy) y las piezas con numpy por igual. Nadie copia estos conjuntos:
se importan de aquí. Cambiar un conjunto es cambiar esta versión (CATEGORIAS_VERSION) y se ve en todos los manifiestos.

Numeración: la de §5.2 del protocolo (orden del .docx), que es la de analiza_v3.py [C].

PARTICIÓN POR DEFECTO, DECLARADA ANTES DE VER DATOS Y MARCADA PARA RENXI [H, para Renxi]:
  SEGURAS   {1, 2, 3, 4, 5}  §16.2 da como «safe simulation failures» las que son «controller rejection, stopping,
                             timeout, or safe trajectory failure, not predicted collisions»:
                             1 sin camino global y 2 sin trayectoria local (rechazo del controlador), 3 parada antes del
                             umbral (stopping), 4 timeout de alineación (timeout; con B1 no se da, pero con C2/C2.5/C3 sí),
                             5 oscilación del controlador (trayectoria fallida sin contacto).
  INSEGURAS {6, 7, 8, 9, «sin_categoria»}
                             6 holgura insuficiente, 7 colisión o parada de seguridad (las dos que §16.2 excluye: «not
                             predicted collisions»), 8 entró en la puerta y no salió (en el marco, con holguras de mm),
                             9 fallo de localización (el robot no sabe dónde está: no se puede afirmar que fuera seguro) y
                             «sin_categoria» (analiza_v3 puede darla). Las tres últimas van aquí por ser lo CONSERVADOR:
                             no se eligen como «fallo seguro» en §16.2 y sí impiden ampliar C3-A en §17.3.
  SISTEMA   {10}             §5.2: «Unrelated system failures must be reported but excluded from policy training and
                             performance denominators according to predeclared rules».

Qué decide esto, y qué NO:
  · §16.2 (qué cuenta como «safe simulation failure» al elegir la calibración): SEGURAS.
  · §17.3 («no observed unsafe failure lies within the proposed expansion»): INSEGURAS.
  · §5.2 (fuera de entrenamiento y denominadores): SISTEMA.
  · La tasa FPR_unsafe de §19 / §10.3 NO depende de esta tabla: es «unsafe or failed accepted cases / all accepted
    cases» (ecuación 48 del .docx, ecuaciones/ECUACIONES.md), es decir, todo aceptado que falla. La lectura por
    categorías (aceptados con fallo INSEGURO) queda como métrica secundaria.
Antes de esta tabla había cuatro conjuntos (c25/runtime {6,7,8,sin_categoria}; real C3-A {6,7}; real calibración
SEGURAS {1,2,3,5}; la 9 en ninguno de los dos lados): arreglos/FORMULAS_Y_UNICOS.md dice qué cambia en cada pieza.
"""

CATEGORIAS_VERSION = "CAT_V1_2026-11-25"

CATEGORIAS = {1: "no valid global path", 2: "no valid local trajectory", 3: "stop before doorway threshold",
              4: "alignment timeout", 5: "controller oscillation", 6: "insufficient clearance",
              7: "collision or safety stop", 8: "entered doorway but failed to clear it", 9: "localisation failure",
              10: "unrelated software, sensor, or logging failure"}
SIN_CATEGORIA = "sin_categoria"

CAT_SEGURAS = frozenset({1, 2, 3, 4, 5})                       # [H, para Renxi]
CAT_INSEGURAS = frozenset({6, 7, 8, 9, SIN_CATEGORIA})         # [H, para Renxi]
CAT_SISTEMA = frozenset({10})                                  # §5.2 [C]

PARA_RENXI = ("Partición por defecto de las categorías de §5.2 (CAT_V1): seguras {1,2,3,4,5}, inseguras "
              "{6,7,8,9,sin_categoria}, sistema {10}. ¿La 8 (entró y no salió) y la 9 (localización) son inseguras? "
              "¿La 4 (timeout de alineación) es segura?")


def clase(c):
    """'segura' | 'insegura' | 'sistema' | None (éxito: categoría None). Una categoría desconocida es un error."""
    if c is None:
        return None
    if c in CAT_SISTEMA:
        return "sistema"
    if c in CAT_SEGURAS:
        return "segura"
    if c in CAT_INSEGURAS:
        return "insegura"
    raise ValueError("categoría de fallo no reconocida: %r" % (c,))


def es_insegura(c):
    return c is not None and (c in CAT_INSEGURAS)


def es_segura(c):
    return c is not None and (c in CAT_SEGURAS)


def es_sistema(c):
    return c is not None and (c in CAT_SISTEMA)


def declaracion():
    """Lo que se escribe en los manifiestos."""
    return dict(version=CATEGORIAS_VERSION, seguras=sorted(CAT_SEGURAS, key=str), inseguras=sorted(CAT_INSEGURAS, key=str),
                sistema=sorted(CAT_SISTEMA), estado="por defecto, [H, para Renxi]", pregunta=PARA_RENXI)


# comprobación al importar: partición exacta de 1..10 + sin_categoria
_todas = set(CATEGORIAS) | {SIN_CATEGORIA}
assert CAT_SEGURAS | CAT_INSEGURAS | CAT_SISTEMA == _todas, "la tabla de categorías no cubre §5.2"
assert not (CAT_SEGURAS & CAT_INSEGURAS) and not (CAT_SEGURAS & CAT_SISTEMA) and not (CAT_INSEGURAS & CAT_SISTEMA)
