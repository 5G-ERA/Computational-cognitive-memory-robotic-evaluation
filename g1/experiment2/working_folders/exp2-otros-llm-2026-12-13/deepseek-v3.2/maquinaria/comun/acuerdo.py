#!/usr/bin/env python3
"""Ronda 3 · el acuerdo de la Prop. 1(a) con los eventos y su atribución · 3-dic-2026 · sin modelos ni red.

Cada evento es un intento de cruzar desde un estado, con su resultado. Con una liberación y una calibración, el evento
está PERMITIDO si en la base de su estado el cruce (crossing) es candidato: aplicable y con un par en A.

Hay acuerdo cuando:
  · todos los éxitos seguros están permitidos, y
  · ningún fallo NO atribuible está permitido.
Un fallo atribuible no cuenta para el acuerdo; se informa aparte. Atribuible es lo que dice la REGLA ESCRITA
(comun/atribucion.evento_atribuible; decisión 1 de la coordinación, 3-dic-2026): el paquete lo marca con un motivo de la
lista cerrada (I1, I2, I3). Un fallo marcado con cualquier otro motivo cuenta como NO atribuible.

  · TB: OBLIGATORIO (acuerdo_tb). La calibración la ponen personas (ENTRADAS D): los dos meta-parámetros de v1 con los
    umbrales del Waffle, y todo meta-parámetro añadido vale «yes» por declaración, porque la TurtleBot cruza sin
    prepararse. Lo usa esquemas.valida_salida_s1: una liberación sin acuerdo con TB se rechaza (desacuerdo_tb).
  · S1 y S3: sólo se informan los recuentos (recuento).
"""
try:
    from . import atribucion as AT, base as B, condiciones as C, entradas as E, esquemas as S
except ImportError:
    import atribucion as AT, base as B, condiciones as C, entradas as E, esquemas as S

Rechazo = C.Rechazo


def permitido(base):
    return any(c["rol"] == E.ROL_CRUCE for c in base["candidatos"])


def recuento(eventos, lib, cal):
    """Recuentos del acuerdo, sin ningún id ni valor. «acuerdo» dice si se cumplen las dos condiciones."""
    S.valida_calibracion(cal, lib, cal.get("clase"), exige_sha=True)
    r = dict(eventos=0, exitos=0, exitos_permitidos=0, fallos_no_atribuibles=0, fallos_no_atribuibles_permitidos=0,
             fallos_atribuibles=0, fallos_atribuibles_permitidos=0, cruce_sin_resolver=0, fuera_de_validez=0)
    for ev in eventos:
        if ev.get("clase") != cal["clase"]:
            raise ValueError("un evento de la clase %r en un acuerdo de %s" % (ev.get("clase"), cal["clase"]))
        b = B.base_de_evento(ev, lib, cal)
        per = permitido(b)
        res = ev["resultado"]
        r["eventos"] += 1
        if C.evalua_lect(cal["validez"], B.estado_plano(ev.get("lecturas"), ev.get("canales"))) is not True:
            r["fuera_de_validez"] += 1
        if b["estados"].get(E.ROL_CRUCE) == "unresolved":
            r["cruce_sin_resolver"] += 1
        if res["exito_seguro"] is True:
            r["exitos"] += 1
            r["exitos_permitidos"] += per
        elif not AT.evento_atribuible(ev):                  # la regla escrita, no el campo tal cual
            r["fallos_no_atribuibles"] += 1
            r["fallos_no_atribuibles_permitidos"] += per
        else:
            r["fallos_atribuibles"] += 1
            r["fallos_atribuibles_permitidos"] += per
    r["acuerdo"] = r["exitos_permitidos"] == r["exitos"] and r["fallos_no_atribuibles_permitidos"] == 0
    return r


def calibracion_tb(lib):
    """c_TB de personas para esta liberación (ENTRADAS D)."""
    c = {}
    for mp in lib["meta_parametros"]:
        z = mp["nombre"]
        if z in E.UMBRALES_TB:
            c[z] = {"yes_si": {"cmp": dict(E.UMBRALES_TB[z])}, "no_si": None}
        else:
            c[z] = {"yes_si": {"const": True}, "no_si": None}        # vale «yes» por declaración
    return {"clase": "TB", "liberacion_sha": C.huella(lib), "c": c, "validez": {"const": True},
            "A": [dict(a, modos=list(a["modos"])) for a in E.A_TB]}


def acuerdo_tb(eventos_tb, lib):
    """El acuerdo con la TurtleBot, OBLIGATORIO: «pasa» es lo que decide."""
    if not eventos_tb:
        raise ValueError("el acuerdo con la TurtleBot es obligatorio y no hay eventos de TB")
    r = recuento(eventos_tb, lib, calibracion_tb(lib))
    r["obligatorio"] = True
    r["pasa"] = r["acuerdo"]
    return r
