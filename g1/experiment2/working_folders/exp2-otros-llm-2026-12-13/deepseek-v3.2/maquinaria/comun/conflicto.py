#!/usr/bin/env python3
"""Ronda 3 · la prueba de conflicto de la Prop. 1(b), en S1 bajo v1, sin modelo (contrato §11) · 3-dic-2026.

Bajo v1, Z = {speed_controlled, clearance_sufficient}, y una calibración sólo puede anclar esos dos hechos de personas
con sus canales declarados (entradas.CANALES_DECLARADOS, la comprobación (a)): v_lineal y v_angular para la velocidad;
holgura_izq_m, holgura_der_m y laser_min_m para la holgura. Así que dos eventos con los mismos valores en TODOS esos canales
tienen los mismos valores de Z con CUALQUIER calibración de v1 que la puerta admita.

  · Agrupa los eventos por todos esos canales que la clase tiene (en S1, los cinco), cada uno llevado a la rejilla de su
    tolerancia (entradas.TOLERANCIA_CONFLICTO, decisión nuestra): la celda es el redondeo (mitad hacia arriba) de
    valor / tolerancia, con los valores leídos como decimales (repr), para que 0,145 / 0,01 sea 14,5 y no 14,4999…
  · Un láser null, o poco fiable, es DESCONOCIDO, y ese evento no entra en ningún grupo: poco fiable es el aviso de la
    procedencia del paquete de eventos (rayos sin retorno por debajo del rango mínimo del láser: el obstáculo puede estar
    más cerca que laser_min_m). Se cuenta aparte. Un evento al que le falta otro canal tampoco entra (sin_canal).
  · Todos los eventos de S1 son el mismo intento (B1 cruza desde el estado del evento).
  · Un grupo está en conflicto si tiene éxitos seguros y fallos NO atribuibles. Un fallo atribuible no entra; atribuible
    es lo que dice la regla escrita (comun/atribucion.evento_atribuible: marcado con un motivo de la lista cerrada I1–I4).
  · Se informa sólo con recuentos: grupos, grupos en conflicto y eventos en conflicto. Ningún id ni ningún valor.

Línea de órdenes: python3 -I conflicto.py EVENTOS.jsonl   → JSON con los recuentos.
"""
import json, os, sys
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP

if __package__ in (None, ""):
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from . import atribucion as AT, condiciones as C, entradas as E
except ImportError:
    import atribucion as AT, condiciones as C, entradas as E

LASER = "laser_min_m"


def celda(x, tolerancia):
    return int((Decimal(repr(float(x))) / Decimal(repr(float(tolerancia)))).to_integral_value(rounding=ROUND_HALF_UP))


def canales_de(clase):
    """Los canales declarados de los hechos de personas que la clase tiene, sin repetir y en orden."""
    out = []
    for canales in E.CANALES_DECLARADOS.values():
        out += [x for x in canales if x in E.VARIABLES_CLASE[clase] and x not in out]
    return out


def laser_poco_fiable(ev):
    """El aviso de la procedencia: rayos sin retorno en el barrido del instante (laser_aviso, laser_rayos_inf > 0)."""
    p = ev.get("procedencia") or {}
    return bool(p.get("laser_aviso")) or (C.es_num(p.get("laser_rayos_inf")) and p["laser_rayos_inf"] > 0)


def prueba_conflicto(eventos, clase="S1", tol=None):
    tol = tol or E.TOLERANCIA_CONFLICTO
    canales = canales_de(clase)
    grupos = defaultdict(lambda: {"exitos": 0, "fallos_no_atribuibles": 0, "fallos_atribuibles": 0})
    sin_canal = laser_desconocido = 0
    for ev in eventos:
        if ev.get("clase") != clase:
            raise ValueError("un evento de la clase %r en la prueba de %s" % (ev.get("clase"), clase))
        valores = dict(ev.get("lecturas") or {})
        valores.update(ev.get("canales") or {})
        if not all(C.es_num(valores.get(x)) for x in canales if x != LASER):
            sin_canal += 1
            continue
        if LASER in canales and (not C.es_num(valores.get(LASER)) or laser_poco_fiable(ev)):
            laser_desconocido += 1
            continue
        g = grupos[tuple(celda(valores[x], tol[x]) for x in canales)]
        res = ev["resultado"]
        if res["exito_seguro"] is True:
            g["exitos"] += 1
        elif not AT.evento_atribuible(ev):                  # la regla escrita, no el campo tal cual
            g["fallos_no_atribuibles"] += 1
        else:
            g["fallos_atribuibles"] += 1
    conflicto = [g for g in grupos.values() if g["exitos"] and g["fallos_no_atribuibles"]]
    return {"clase": clase, "bajo": "v1", "canales": canales, "eventos": len(eventos), "sin_canal": sin_canal,
            "laser_desconocido": laser_desconocido, "agrupados": sum(sum(g.values()) for g in grupos.values()),
            "grupos": len(grupos), "grupos_con_mas_de_un_evento": sum(1 for g in grupos.values() if sum(g.values()) > 1),
            "grupos_con_conflicto": len(conflicto),
            "eventos_en_conflicto": sum(g["exitos"] + g["fallos_no_atribuibles"] for g in conflicto),
            "exitos_en_conflicto": sum(g["exitos"] for g in conflicto),
            "fallos_no_atribuibles_en_conflicto": sum(g["fallos_no_atribuibles"] for g in conflicto),
            "fallos_atribuibles_agrupados": sum(g["fallos_atribuibles"] for g in grupos.values()),
            "tolerancias": {x: tol[x] for x in canales}, "hay_conflicto": bool(conflicto)}


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print("uso: python3 -I conflicto.py EVENTOS.jsonl")
        return 2
    with open(argv[0], encoding="utf-8") as f:
        eventos = [json.loads(l) for l in f if l.strip()]
    print(json.dumps(prueba_conflicto(eventos), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
