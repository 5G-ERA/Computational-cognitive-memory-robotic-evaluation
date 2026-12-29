#!/usr/bin/env python3
"""A5b · INFORMATIVO (fuera de lo pedido): la MISMA cuenta de holgura del Summit (rt/geometria.MapaNav.lados, su huella)
puesta sobre los otros dos mapas, directamente en la pose del G1 y SIN marco de la puerta · 30-nov-2026 (2ª pasada).

  nav2   = lo pedido en A5: mapa de Nav2 del Summit, entrando por el marco de la puerta (a5_casos.jsonl)
  junio  = summit/ref_map_g1.json (el mapa que carga la pila), celdas de 0,05 m, en la pose (x, y, yaw) del G1
  mundo  = cajas de lab.world troceadas en celdas de ~0,05 m, en la pose del G1 (es la verdad del simulador: §4 del
           protocolo no deja usarla como entrada; aquí sólo sirve para ver cuánto se parece)
Sólo cambia el mapa: la función y la huella son las del Summit. Nada del cuerpo del G1.
Uso: /usr/bin/python3 -I a5b_holgura_otros_mapas.py
"""
import json, os, sys, types
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun_a as K
import geo_a as GA
import numpy as np
sys.path.insert(0, K.RT)
from rt import geometria as G

Rr = GA.rects_ref(); Rw, _ = GA.rects_mundo()
junio = types.SimpleNamespace(c=Rr[:, :2].copy(), res=0.05)
mundo = types.SimpleNamespace(c=GA.puntos_de(Rw, 0.05), res=0.05)


def lados(m, p):
    return G.MapaNav.lados(m, p["x"], p["y"], p["yaw"])


C = [c for c in K.lee_jsonl(K.SAL + "/a5_casos.jsonl") if c["grupo"] in ("real_aprobado", "gemelo_propio") and c["lectura"] == "sitio"]
out = []; T = ["A5b · holgura de la huella del Summit, izquierda/derecha, según el mapa · " + K.ahora(),
               "%-14s %-13s %-2s | nav2 por el marco (A5) | mapa de junio en la pose | lab.world en la pose" % ("grupo", "nombre", "s")]
for c in C:
    j = lados(junio, c["pose"]); w = lados(mundo, c["pose"])
    out.append(dict(grupo=c["grupo"], nombre=c["nombre"], sentido=c["sentido"], nav2=[c["left_clearance"], c["right_clearance"]], junio=list(j), mundo=list(w)))
    T.append("%-14s %-13s %-2s | %s / %s | %s / %s | %s / %s" % (c["grupo"], c["nombre"], c["sentido"], c["left_clearance"], c["right_clearance"], j[0], j[1], w[0], w[1]))


def mn(v):
    v = [x for x in v if x is not None]
    return min(v) if v else None


T.append("")
res = {}
for g in ("real_aprobado", "gemelo_propio"):
    for s in ("AB", "BA"):
        F = [o for o in out if o["grupo"] == g and o["sentido"] == s]
        fila = {}
        for k in ("nav2", "junio", "mundo"):
            M = [mn(o[k]) for o in F]; M2 = [x for x in M if x is not None]
            fila[k] = dict(minimo=[round(min(M2), 3), round(float(np.median(M2)), 3), round(max(M2), 3)], bajo_0_01=sum(1 for x in M2 if x < 0.01), n=len(F))
        res["%s|%s" % (g, s)] = fila
        T.append("%-14s %s n=%2d · mín de los dos lados [mín, mediana, máx] y cuántos bajo 0,01: nav2 %s (%d) · junio %s (%d) · mundo %s (%d)" % (
            g, s, len(F), fila["nav2"]["minimo"], fila["nav2"]["bajo_0_01"], fila["junio"]["minimo"], fila["junio"]["bajo_0_01"], fila["mundo"]["minimo"], fila["mundo"]["bajo_0_01"]))
K.guarda("a5b_holgura_otros_mapas.json", dict(hecho=K.ahora(), guion="a5b_holgura_otros_mapas.py", filas=out, resumen=res,
                                              aviso="informativo; las cajas de lab.world con ancho que no es múltiplo de 0,05 se trocean en celdas algo menores"))
open(K.SAL + "/a5b_holgura_otros_mapas.txt", "w", encoding="utf-8").write("\n".join(T) + "\n")
print("\n".join(T))
