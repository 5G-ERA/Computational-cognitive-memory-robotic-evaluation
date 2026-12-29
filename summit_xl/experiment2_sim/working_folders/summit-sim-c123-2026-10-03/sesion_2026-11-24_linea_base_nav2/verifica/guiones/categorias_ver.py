#!/usr/bin/env python3
"""Desenlace de cada intento por condición de salida, del análisis independiente (corridas/NOMBRE.analisis.json).
  A éxito completo: llega a B (SUCCEEDED) sin choque            B cruza la puerta y CHOCA después
  C cruza el plano y se PARA después (ABORTED con el centro pasado el plano)   D se PARA antes del plano (ABORTED)
  E choca en la puerta (algún punto de la huella dentro de la banda del muro)
  python3 categorias_ver.py NOMBRE [NOMBRE ...]"""
import sys, json, os, statistics as st
B = os.path.dirname(os.path.abspath(__file__)); filas = []
for n in sys.argv[1:]:
    for r in json.load(open(os.path.join(B, "corridas", n + ".analisis.json"))):
        r["celda"] = n; filas.append(r)
PLANO_Y = -4.275


def cat(r):
    if r["choque_sim"]:
        return "E" if r["choque_pose"][1] > -4.80 else "B"
    if r["estado_accion"] == "SUCCEEDED":
        return "A"
    return "C" if r["fin"][1] <= PLANO_Y else "D"


ORDEN = ["c100", "c080", "Lm15", "Lm10", "Lm05", "Lp05", "Lp10", "Lp15"]
print("| salida | n | A llega a B sin choque | B cruza y choca después | C cruza el plano y se para | D se para antes del plano | E choca en la puerta | pasa el plano (A+B+C) | cruza (arnés) | cruza (borrador, sin ningún choque) | borrador cumplido antes del choque o de la parada |")
print("|---|---|---|---|---|---|---|---|---|---|---|")
for c in ORDEN + ["TODO"]:
    g = [r for r in filas if c == "TODO" or r["arnes"]["inicio"] == c]
    if not g:
        continue
    k = {x: sum(cat(r) == x for r in g) for x in "ABCDE"}
    print("| %s | %d | %d | %d | %d | %d | %d | %d | %d | %d | %d |" % (c, len(g), k["A"], k["B"], k["C"], k["D"], k["E"], k["A"] + k["B"] + k["C"],
          sum(r["cruza_arnes"] for r in g), sum(r["cruza_borrador"] for r in g), sum(r["cruza_borrador"] or r["cruza_borrador_choque_posterior"] for r in g)))
pas = [r for r in filas if r.get("en_plano_x") is not None]
print()
print("Intentos que pasan el plano de la puerta: %d de %d" % (len(pas), len(filas)))
for nom, k in (("jamba izquierda (-x)", "holg_jamba_izq"), ("jamba derecha (+x)", "holg_jamba_der")):
    v = sorted(r[k] for r in pas if r[k] is not None)
    print("  holgura a la %s: mínima %.3f · p25 %.3f · mediana %.3f · máxima %.3f m · por debajo de 0,02 m (el padding): %d de %d" % (nom, v[0], v[len(v) // 4], st.median(v), v[-1], sum(x < 0.02 for x in v), len(v)))
v = sorted(min(r["holg_jamba_izq"], r["holg_jamba_der"]) for r in pas)
print("  holgura a la jamba más cercana: mínima %.3f · mediana %.3f m · por debajo de 0,02 m: %d de %d · por debajo de 0,03 m: %d de %d" % (v[0], st.median(v), sum(x < 0.02 for x in v), len(v), sum(x < 0.03 for x in v), len(v)))
x = [r["en_plano_x"] for r in pas]; y = [r["en_plano_yaw"] for r in pas]
print("  al pasar el plano: x del centro de %.3f a %.3f (mediana %.3f; centro del hueco del mundo 1,725) · rumbo de %.1f a %.1f grados (mediana %.1f; normal -90)" % (min(x), max(x), st.median(x), min(y), max(y), st.median(y)))
ok = [r for r in filas if r["t_borrador"] is not None]
t1 = [r["t_arnes"] for r in ok]; t2 = [r["t_borrador"] for r in ok]; t3 = [r["en_plano_t"] for r in ok]
print("  tiempos desde que se manda el objetivo (n %d): centro en el plano %.1f/%.1f/%.1f s · criterio del arnés %.1f/%.1f/%.1f s · criterio del borrador %.1f/%.1f/%.1f s (mín/mediana/máx)" % (len(ok), min(t3), st.median(t3), max(t3), min(t1), st.median(t1), max(t1), min(t2), st.median(t2), max(t2)))
A = [r for r in filas if cat(r) == "A"]
print("  llegar a B (los %d de la categoría A): %.1f/%.1f/%.1f s" % (len(A), min(r["dur_accion"] for r in A), st.median(r["dur_accion"] for r in A), max(r["dur_accion"] for r in A)))
esq = [r for r in filas if r["fin"][1] < -5.3 or (r["choque_sim"] and r["choque_pose"][1] < -5.3)]
h = sorted(r["holg_min"] for r in esq)
print("  intentos que llegan a la esquina de detrás (%d): holgura mínima a la esquina %s" % (len(esq), " ".join("%.3f" % x for x in h)))
print("    chocan %d · pasan a menos de 1 cm %d · a menos de 2 cm %d · a 2 cm o más %d" % (sum(r["choque_sim"] for r in esq), sum((not r["choque_sim"]) and r["holg_min"] < 0.01 for r in esq),
      sum((not r["choque_sim"]) and 0.01 <= r["holg_min"] < 0.02 for r in esq), sum((not r["choque_sim"]) and r["holg_min"] >= 0.02 for r in esq)))
D = [r for r in filas if cat(r) == "D"]
print("  paradas antes del plano (%d): camino recorrido %.2f a %.2f m · el frente queda de %.2f a %.2f m antes de la cara del muro (y -4,175) · holgura mínima %.3f a %.3f m" % (
    len(D), min(r["camino"] for r in D), max(r["camino"] for r in D), min(-4.175 - (r["fin"][1] - 0.361) for r in D) * -1 if False else min((r["fin"][1] - 0.361) + 4.175 for r in D),
    max((r["fin"][1] - 0.361) + 4.175 for r in D), min(r["holg_min"] for r in D), max(r["holg_min"] for r in D)))
print("    mensajes: " + "; ".join("%s×%d" % (m, sum(m in r["msg"] for r in D)) for m in ("Failed to make progress", "Controller patience exceeded", "failed to create plan")))
