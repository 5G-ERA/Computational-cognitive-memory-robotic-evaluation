#!/usr/bin/env python3
"""Tabla por condición de salida a partir de los análisis independientes (corridas/NOMBRE.analisis.json).
  python3 resumen_ver.py NOMBRE [NOMBRE ...]"""
import sys, json, os, statistics as st
B = os.path.dirname(os.path.abspath(__file__)); filas = []
for n in sys.argv[1:]:
    for r in json.load(open(os.path.join(B, "corridas", n + ".analisis.json"))):
        r["celda"] = n; filas.append(r)
ORDEN = ["c100", "c080", "Lm15", "Lm10", "Lm05", "Lm02", "Lp02", "Lp05", "Lp10", "Lp15"]
conds = sorted({r["arnes"]["inicio"] for r in filas}, key=lambda c: ORDEN.index(c) if c in ORDEN else 99)


def med(v):
    v = [x for x in v if x is not None]; return "—" if not v else "%.1f" % st.median(v)


def rango(v):
    v = [x for x in v if x is not None]; return "—" if not v else "%.3f/%.3f" % (min(v), st.median(v))


def linea(nom, g):
    n = len(g); arn = sum(r["cruza_arnes"] for r in g); bor = sum(r["cruza_borrador"] for r in g); bs = sum(r["cruza_borrador_choque_posterior"] for r in g)
    ch = [r for r in g if r["choque_sim"]]; ab = [r for r in g if r["estado_accion"] == "ABORTED"]
    ok = [r for r in g if r["cruza_borrador"] or r["cruza_borrador_choque_posterior"]]
    print("| %-5s | %2d | %2d | %2d | %2d | %2d | %2d | %s | %s | %s | %s | %s | %s |" % (
        nom, n, arn, bor, bs, len(ab), len(ch), med([r["t_arnes"] for r in ok]), med([r["t_borrador"] for r in ok]),
        rango([r["holg_jamba_izq"] for r in ok]), rango([r["holg_jamba_der"] for r in ok]), rango([r["holg_min"] for r in ok]),
        ", ".join("%+.2f" % r["sp_fin"] for r in g if not (r["cruza_borrador"] or r["cruza_borrador_choque_posterior"])) or "—"))


print("| salida | n | cruza (arnés) | cruza (borrador) | borrador cumplido y choque después | ABORTED | choques | t arnés (s, mediana) | t borrador (s, mediana) | holgura jamba izq mín/mediana (m) | holgura jamba der mín/mediana (m) | holgura mínima en todo el intento mín/mediana (m) | sp_fin de los que no cruzan |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for c in conds:
    linea(c, [r for r in filas if r["arnes"]["inicio"] == c])
linea("TODO", filas)
print()
print("Desacuerdos entre el registro independiente y celda.py (estado, cruza, sp_fin a más de 3 cm):")
k = 0
for r in filas:
    a = r["arnes"]; est = "CHOQUE" if r["choque_sim"] else r["estado_accion"]
    if a["cruza"] != r["cruza_arnes"] or a["estado"] != est or abs(a["sp_fin"] - r["sp_fin"]) > 0.03:
        k += 1; print("  ", r["celda"], r["n"], a["inicio"], "celda.py:", a["estado"], a["cruza"], a["sp_fin"], "· independiente:", est, r["cruza_arnes"], r["sp_fin"])
print("   ninguno" if not k else "   %d" % k)
print()
print("Choques (pose verdadera, contra qué celda del mundo):")
for r in filas:
    if r["choque_sim"]:
        print("  ", r["celda"], r["n"], r["arnes"]["inicio"], "t %.1f s" % r["choque_t"], "pose", r["choque_pose"], "sp %+.2f" % r["choque_sp"], "contra", r["choque_contra"])
print()
print("Cruces con holgura mínima por debajo de 2 cm en algún punto del intento (sin choque del simulador):")
for r in filas:
    if not r["choque_sim"] and r["holg_min"] < 0.02:
        print("  ", r["celda"], r["n"], r["arnes"]["inicio"], "holgura %.3f m" % r["holg_min"], "pose", r["holg_min_pose"], "contra", r["holg_min_contra"], "· holgura del simulador", r["holg_sim_min"])
print()
print("Mensajes de Nav2 en los ABORTED:")
for r in filas:
    if r["estado_accion"] == "ABORTED":
        print("  ", r["celda"], r["n"], r["arnes"]["inicio"], "dur %.1f s" % r["dur_accion"], "camino %.2f m" % r["camino"], "fin", r["fin"], "sp_fin %+.2f" % r["sp_fin"], r["msg"])
