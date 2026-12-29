#!/usr/bin/env python3
"""RONDA 2 (opción (b) de Adrián, 1-dic): 10 posiciones NUEVAS de calibración con B1 en el G1 SIMULADO. Es calibracion_g1.py de la fase 11
(sha256 913986a5…de51) con UN cambio, declarado antes de correr nada: --excluye quita de las candidatas (robustas, transición y fallos
seguros) las celdas a menos de 0,5 pasos de rejilla (distancia de Chebyshev en pasos: 0,15 m, 0,04 m, 4°) de los puntos del fichero:
las 10 posiciones de la fase 11 y las 24 condiciones de la prueba de la ronda 2. El centro se calcula como antes, con todas las
robustas; la regla 3 + 5 + 2, las direcciones y el muestreo, igual. Sin el cambio, una semilla nueva repetía de 6 a 8 de las 10.

Lo que sigue es el docstring de la fase 11, sin tocar:

Calibración compartida con B1 en el G1 SIMULADO (fase 11 del protocolo del 24-nov, §16) · elige las 10 posiciones y fija la regla
de ampliación · 1-dic-2026.

Es calibracion_b1.py del 25-nov (fuentes/calibracion_b1_25nov.py, sha 5e549b65…8a68) con cuatro cambios, declarados antes de correr
ningún ensayo de calibración:
  1. 10 posiciones y no 15. Renxi, 29-nov (I182): «With limited trials again, let's say 10». El 4 + 8 + 3 de §16.2 pasa a 3 + 5 + 2,
     el reparto que ya proponía el plan del 29-nov para el Summit físico («3 de éxito claro, 5 de frontera y 2 de fallo seguro»).
  2. Las 5 transiciones: una por eje, con el signo sorteado (cerca o lejos; izquierda o derecha; rumbo + o −), y las dos acopladas
     lateral-rumbo, una de cada tipo y con el signo sorteado. Así quedan las cuatro coberturas de §16.2 («near and far longitudinal,
     left and right lateral, positive and negative orientation, coupled lateral-orientation») con un lado de cada eje.
  3. Sólo posiciones con d ≤ 0,80 m: en el G1 simulado se decide con el robot puesto donde se le pide (DISENO.md de la fase 10, 5), y
     la vista de las políticas sólo tiene d ≤ 0,80 (rango probado). Las clases de celda se calculan con la rejilla entera (las vecinas
     de d 0,95 cuentan para saber si una celda de d 0,80 es robusta); el centro, las candidatas y las direcciones, sólo con d ≤ 0,80.
  4. Parada, SIN ampliación (adenda del 1-dic, tras la revisión en contra): se corren las 10 de la lista, repitiendo la que falle por
     el sistema; con las 10 válidas se para. Si hay éxitos seguros y fallos, «hechas»; si las 10 dan lo mismo, se para y se pregunta a
     Adrián y a Renxi: la ampliación de §16.3 no se hace sola (el presupuesto de Renxi es 10). Más de 5 fallos del sistema, se para.
  También se recortan a d ≤ 0,80 las celdas con éxito que sirven para buscar los fallos seguros (con_exito); aquí no cambia nada.
Lo demás es la regla del 25-nov tal cual: clases de celda (robusta: s = 1 y todas sus vecinas de cara con s = 1; transición:
0 < s < 1, completada con celdas de borde si faltan; fallo seguro: s = 0 y sólo categorías seguras de comun/categorias.py), centro =
media de las robustas, muestreo de punto más lejano, fallos seguros a ≤ 2 pasos de una celda con éxito, orden sorteado.

ENTRADA: los registros de B1 de la recogida v2 del Summit simulado, sólo D2-A, D2-B y D3 (copias en fuentes/, con su huella). D4 nunca.
De cada registro sólo: commanded_position_values, success_label, failure_category y excluido. Nada de la vista de las políticas.

  calibracion_g1.py selecciona fuentes/registros_D2-A.rc.jsonl fuentes/registros_D2-B.rc.jsonl fuentes/registros_D3.rc.jsonl \\
      --semilla 2026120111 --plan plan_calibracion.json --condiciones condiciones_calibracion.json
  calibracion_g1.py siguiente plan_calibracion.json HECHOS.jsonl      → la siguiente de la lista, o PARA con el motivo
"""
import argparse
import json
import math
import os
import random
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "comun"))
import categorias as CAT  # noqa: E402  la tabla única (O-4)

PASO = {"d": 0.15, "l": 0.04, "t": 4.0}            # la rejilla de la recogida (§7.1), comprobada en los tres ficheros
D_MAX = 0.80
N_ROB, N_TRA, N_FAL = 3, 5, 2
MAX_SISTEMA = 5
SEGURAS = CAT.CAT_SEGURAS
VETO_RUTA = ("reserva", "sellad", "d4_", "/d4", "held", "h_val", "h_conf", "ids_privados", "solo_auditoria", "validacion_d3",
             "privado", "etiquetas", "referencia", "historia")
PARTES = {"D2-A", "D2-B", "D3"}


def u(x):
    return (x[0] / PASO["d"], x[1] / PASO["l"], x[2] / PASO["t"])


def clave(d, l, t):
    return (round(d, 3), round(l, 3), round(t, 2))


def lee_registros(rutas):
    celdas = {}
    for ruta in rutas:
        if any(v in ruta.lower() for v in VETO_RUTA):
            sys.exit("no se leen registros de D4 ni nada vetado: %s" % ruta)
        for linea in open(ruta):
            if not linea.strip():
                continue
            r = json.loads(linea)
            if r.get("particion") not in PARTES or "D4" in str(r.get("subconjunto") or ""):
                sys.exit("registro fuera de D2-A/D2-B/D3: %s" % r.get("trial_id"))
            c = r["commanded_position_values"]
            k = clave(c["d"], c["l"], c["th"])
            e = celdas.setdefault(k, dict(validos=0, exitos=0, cats=[], factible=True))
            if r.get("failure_category") == "salida_infactible" or r.get("factible") is False:
                e["factible"] = False
                continue
            if r.get("excluido"):
                continue
            e["validos"] += 1
            if r.get("success_label"):
                e["exitos"] += 1
            else:
                e["cats"].append(r.get("failure_category"))
    return {k: v for k, v in celdas.items() if v["factible"] and v["validos"] > 0}


def vecinas(k, celdas):
    d, l, t = k
    out = []
    for dd, dl, dt in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
        v = clave(d + dd * PASO["d"], l + dl * PASO["l"], t + dt * PASO["t"])
        if v in celdas:
            out.append(v)
    return out


def clases(celdas):
    s = {k: v["exitos"] / v["validos"] for k, v in celdas.items()}
    rob = [k for k in celdas if s[k] == 1 and all(s[v] == 1 for v in vecinas(k, celdas))]
    mix = [k for k in celdas if 0 < s[k] < 1]
    borde = [k for k in celdas if s[k] in (0, 1) and any((s[v] == 1) != (s[k] == 1) or 0 < s[v] < 1 for v in vecinas(k, celdas))]
    seg = [k for k in celdas if s[k] == 0 and celdas[k]["cats"] and all(c in SEGURAS for c in celdas[k]["cats"])]
    return s, sorted(rob), sorted(mix), sorted(set(borde) - set(rob)), sorted(seg)


def en_decision(k):
    return k[0] <= D_MAX + 1e-9


def centro(rob, s):
    base = rob or [k for k in s if s[k] == 1 and en_decision(k)]
    if not base:
        return None
    U = [u(k) for k in base]
    return tuple(sum(x[i] for x in U) / len(U) for i in range(3))


def dist(a, b):
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(u(a), u(b))))


def cheb(a, b):
    return max(abs(x - y) for x, y in zip(u(a), u(b)))


def fps(cands, primero, n, rng):
    """muestreo de punto más lejano, determinista con desempate sembrado."""
    if not cands:
        return []
    elegidos = [primero]
    while len(elegidos) < min(n, len(cands)):
        resto = [c for c in cands if c not in elegidos]
        m = max(min(dist(c, e) for e in elegidos) for c in resto)
        empate = sorted(c for c in resto if abs(min(dist(c, e) for e in elegidos) - m) < 1e-9)
        elegidos.append(rng.choice(empate))
    return elegidos


def direcciones(rng):
    r2 = 1 / math.sqrt(2)
    d = rng.choice([("-d", (-1, 0, 0)), ("+d", (1, 0, 0))])
    l = rng.choice([("-l", (0, -1, 0)), ("+l", (0, 1, 0))])
    t = rng.choice([("-t", (0, 0, -1)), ("+t", (0, 0, 1))])
    a = rng.choice([(0, r2, r2), (0, -r2, -r2)])
    b = rng.choice([(0, r2, -r2), (0, -r2, r2)])
    return dict([d, l, t, ("acoplada_1", a), ("acoplada_2", b)])


def proy(v, x, c):
    ux = u(x)
    return sum(v[i] * (ux[i] - c[i]) for i in range(3))


def excluida(k, puntos):
    """RONDA 2: a menos de 0,5 pasos (Chebyshev en pasos de rejilla) de algún punto excluido."""
    return any(max(abs(k[0] - p[0]) / PASO["d"], abs(k[1] - p[1]) / PASO["l"], abs(k[2] - p[2]) / PASO["t"]) < 0.5 for p in puntos)


def selecciona(celdas, semilla, excluir=()):
    rng = random.Random(semilla)
    s, rob_t, mix_t, borde_t, seg_t = clases(celdas)
    rob = [k for k in rob_t if en_decision(k)]
    mix = [k for k in mix_t if en_decision(k)]
    borde = [k for k in borde_t if en_decision(k)]
    seg = [k for k in seg_t if en_decision(k)]
    c = centro(rob, s)                               # el centro, con TODAS las robustas (como en la fase 11)
    quitadas = dict(robustas=sum(excluida(k, excluir) for k in rob), mixtas=sum(excluida(k, excluir) for k in mix),
                    borde=sum(excluida(k, excluir) for k in borde), fallos_seguros=sum(excluida(k, excluir) for k in seg))
    rob = [k for k in rob if not excluida(k, excluir)]           # RONDA 2: sólo las candidatas, no el centro
    mix = [k for k in mix if not excluida(k, excluir)]
    borde = [k for k in borde if not excluida(k, excluir)]
    seg = [k for k in seg if not excluida(k, excluir)]
    if c is None:
        return dict(estado="SIN_EXITOS", motivo="ninguna celda de B1 con s = 1 y d ≤ 0,80 en D2-A/D2-B/D3")
    dirs = direcciones(rng)
    r0 = min(rob, key=lambda k: (math.dist(u(k), c), k)) if rob else None
    robustos = fps(rob, r0, N_ROB, rng) if r0 else []
    tran_pool = list(mix) if len(mix) >= N_TRA else list(mix) + [k for k in borde if k not in mix]
    trans, por_dir = [], {}
    for nombre, v in dirs.items():
        cand = [k for k in tran_pool if k not in trans and k not in robustos]
        if not cand:
            break
        m = max(proy(v, k, c) for k in cand)
        k = rng.choice(sorted(x for x in cand if abs(proy(v, x, c) - m) < 1e-9))
        trans.append(k)
        por_dir[nombre] = k
    con_exito = [k for k in s if s[k] > 0 and en_decision(k)]
    fallos = []
    for radio in range(2, 20):
        cand = [k for k in seg if k not in trans and min(cheb(k, e) for e in con_exito) <= radio]
        if len(cand) >= N_FAL or radio == 19:
            if cand:
                f0 = min(cand, key=lambda k: (min(dist(k, e) for e in con_exito), k))
                fallos = fps(cand, f0, N_FAL, rng)
            break
    lista = [dict(d=k[0], l=k[1], t=k[2], clase="robusto") for k in robustos] + \
            [dict(d=k[0], l=k[1], t=k[2], clase="transicion", direccion=n) for n, k in por_dir.items()] + \
            [dict(d=k[0], l=k[1], t=k[2], clase="fallo_seguro") for k in fallos]
    rng.shuffle(lista)
    faltan = dict(robusto=N_ROB - len(robustos), transicion=N_TRA - len(trans), fallo_seguro=N_FAL - len(fallos))
    return dict(estado="OK" if not any(faltan.values()) else "INCOMPLETO", faltan=faltan, semilla=semilla, centro_pasos=c,
                direcciones=dirs, recuento=dict(celdas=len(celdas), robustas=len(rob), mixtas=len(mix), borde=len(borde),
                                               fallos_seguros=len(seg), robustas_toda_la_rejilla=len(rob_t)),
                excluidas_por_ronda2=quitadas,
                lista=lista)


def siguiente(plan, hechos):
    """hechos: los ensayos ya corridos [{d, l, t, exito, excluido}], en orden. Sin ampliación: la lista y nada más."""
    lista = [(x["d"], x["l"], x["t"], x.get("clase"), x.get("direccion")) for x in plan["lista"]]
    pos_lista = [x[:3] for x in lista]
    validas = [(h["d"], h["l"], h["t"]) for h in hechos if not h.get("excluido")]
    sistema = sum(1 for h in hechos if h.get("excluido"))
    if len(set(validas)) != len(validas):
        return dict(accion="PARA", motivo="una posición tiene dos ensayos válidos: no debería pasar")
    if any(v not in pos_lista for v in validas):
        return dict(accion="PARA", motivo="hay un ensayo válido fuera de la lista")
    if sistema > MAX_SISTEMA:
        return dict(accion="PARA", motivo="más de %d fallos del sistema" % MAX_SISTEMA, sistema=sistema)
    for x in lista:
        if x[:3] not in validas:                      # también la que sólo tiene intentos que fallaron por el sistema
            return dict(accion="CORRE", d=x[0], l=x[1], t=x[2], origen="lista inicial", clase=x[3], direccion=x[4])
    val = [h for h in hechos if not h.get("excluido")]
    ex = sum(1 for h in val if h["exito"])
    fa = len(val) - ex
    if ex and fa:
        return dict(accion="PARA", motivo="hechas las %d, con éxitos y fallos" % len(val), exitos=ex, fallos=fa, sistema=sistema)
    return dict(accion="PARA", motivo="las %d dan lo mismo (%s): se para y se pregunta a Adrián y a Renxi; la ampliación no se hace sola"
                % (len(val), "todas éxito" if ex else "todas fallo"), exitos=ex, fallos=fa, sistema=sistema)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="orden", required=True)
    a1 = sub.add_parser("selecciona")
    a1.add_argument("registros", nargs="+")
    a1.add_argument("--semilla", type=int, required=True)
    a1.add_argument("--plan", required=True)
    a1.add_argument("--condiciones", required=True)
    a1.add_argument("--excluye", required=True)          # RONDA 2
    a2 = sub.add_parser("siguiente")
    a2.add_argument("plan")
    a2.add_argument("hechos")
    a = ap.parse_args()
    if a.orden == "selecciona":
        ex = json.load(open(a.excluye))
        p = selecciona(lee_registros(a.registros), a.semilla, excluir=[tuple(x) for x in ex["puntos"]])
        p["fuentes"] = a.registros
        p["excluye"] = dict(fichero=a.excluye, n=len(ex["puntos"]), origen=ex.get("origen"))
        json.dump(p, open(a.plan, "w"), indent=1, ensure_ascii=False)
        if p.get("estado") != "OK":
            print(json.dumps(p, ensure_ascii=False))
            return 2
        cond = [dict(id="K%02d" % (i + 11), d=x["d"], l=x["l"], th=x["t"], orden=["B1"]) for i, x in enumerate(p["lista"])]   # K11–K20
        json.dump(dict(fase="11b · ronda 2: 10 posiciones nuevas de calibración con B1 en el G1 simulado", semilla=a.semilla, condiciones=cond),
                  open(a.condiciones, "w"), indent=1, ensure_ascii=False)
        print(json.dumps({k: p[k] for k in p if k not in ("lista", "fuentes")}, ensure_ascii=False))
        for i, x in enumerate(p["lista"]):
            print("K%02d" % (i + 11), x)
        return 0
    plan = json.load(open(a.plan))
    hechos = [json.loads(l) for l in open(a.hechos) if l.strip()]
    print(json.dumps(siguiente(plan, hechos), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
