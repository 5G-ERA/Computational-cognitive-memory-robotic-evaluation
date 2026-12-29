# -*- coding: utf-8 -*-
"""26-dic-2026. Sólo lectura. ¿Falla el cruce guiado por láser cuando la pose de salida está descolocada?
Une dos ficheros que YA existen (no relanza nada, no abre rollouts ni etiquetas):
  1. F31_extraccion_exploratoria/tabla_desarrollo.json (29-oct): 174 fronteras de desarrollo del Summit simulado, con la
     pose de salida respecto a la puerta (lateral, rumbo relativo, posición a lo largo del eje).
  2. sesion_2026-11-23/exitos_por_controlador/por_clave.json (23-nov): por frontera, éxitos (de 3) y motivos de cada celda;
     las seis celdas guiado_* son el cruce guiado por láser (18 rollouts por frontera).
Imprime sólo recuentos por tramos. Ninguna pose individual."""
import json, sys, collections
B = "/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/"
tabla = json.load(open(B + "F31_extraccion_exploratoria/tabla_desarrollo.json", encoding="utf-8"))
porc = {r["key"]: r for r in json.load(open(B + "sesion_2026-11-23/exitos_por_controlador/por_clave.json", encoding="utf-8"))}
assert len(tabla) == 174 and len(porc) == 174 and all(t["key"] in porc for t in tabla)
G = ["guiado_003_075", "guiado_003_125", "guiado_003_175", "guiado_008_075", "guiado_008_125", "guiado_008_175"]
filas = []
for t in tabla:
    p = porc[t["key"]]; a = t["A"]
    ex = sum(p["exitos"][c] for c in G); mot = [m for c in G for m in p["motivos"][c]]
    assert len(mot) == 18 and p["accepted_tabla"] == t["accepted"]
    filas.append(dict(lat=abs(a["lateral_position_m"]), rum=abs(a["relative_heading_rad"]), ax=a["axial_position_centre_m"],
                      prog="progress" in t["accepted"], ex=ex, mot=mot))
tot_p = sum(f["prog"] for f in filas); tot_e = sum(f["ex"] for f in filas)
print("fronteras 174 · con avance guiado aceptado %d · rollouts guiados con éxito %d de %d" % (tot_p, tot_e, 18 * len(filas)))
assert tot_p == 61 and tot_e == 694
def linea(nombre, fs):
    if not fs: print("  %-44s n 0" % nombre); return
    c = collections.Counter(m for f in fs for m in f["mot"]); n = 18 * len(fs)
    top = " · ".join("%s %d" % (k, v) for k, v in c.most_common(4))
    print("  %-44s salidas %3d · avance aceptado desde %3d · rollouts %4d de %4d · finales: %s" % (nombre, len(fs), sum(f["prog"] for f in fs), sum(f["ex"] for f in fs), n, top))
print("\nA · por posición a lo largo del eje (m; negativo = antes de la puerta)")
for lo, hi in [(-99, -1.6), (-1.6, -1.15), (-1.15, -0.85), (-0.85, -0.6), (-0.6, 0.0), (0.0, 99)]:
    linea("eje de %s a %s" % (lo, hi), [f for f in filas if lo <= f["ax"] < hi])
print("\nB · con el eje entre -1,6 y -0,6 m (donde el programa puede ver la puerta por delante): por descentrado lateral")
z = [f for f in filas if -1.6 <= f["ax"] < -0.6]
for lo, hi in [(0, 0.05), (0.05, 0.10), (0.10, 0.20), (0.20, 0.40), (0.40, 99)]:
    linea("|lateral| de %.2f a %.2f m" % (lo, hi), [f for f in z if lo <= f["lat"] < hi])
print("\nC · misma zona del eje: por rumbo respecto al eje de la puerta")
for lo, hi in [(0, 0.06), (0.06, 0.10), (0.10, 0.20), (0.20, 0.40), (0.40, 99)]:
    linea("|rumbo| de %.2f a %.2f rad" % (lo, hi), [f for f in z if lo <= f["rum"] < hi])
print("\nD · misma zona del eje: bien colocado frente a descolocado")
linea("|lateral| <= 0,10 m y |rumbo| <= 0,20 rad", [f for f in z if f["lat"] <= 0.10 and f["rum"] <= 0.20])
linea("lo demás", [f for f in z if not (f["lat"] <= 0.10 and f["rum"] <= 0.20)])
print("\nE · la ventana del robot real (eje -1,15 a -0,85 m), como el 23-nov")
w = [f for f in filas if -1.15 <= f["ax"] <= -0.85]
linea("bien colocado", [f for f in w if f["lat"] <= 0.10 and f["rum"] <= 0.20])
linea("descolocado", [f for f in w if not (f["lat"] <= 0.10 and f["rum"] <= 0.20)])
