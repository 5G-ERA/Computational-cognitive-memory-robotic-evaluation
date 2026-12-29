#!/usr/bin/env python3
"""CONTRASTE, 26-nov-2026. Dónde estaba DE VERDAD el Summit XL real dentro de la puerta, según el láser.

En cada CSV de holgura de cruza_vano, holg_izq y holg_der son medidas del láser en vivo: distancia del 3.er punto más
cercano al rectángulo de la huella (cruza_vano_v2.py L74-81). e_lat, en cambio, es el desvío respecto al eje que el guion
dejó congelado a 0,6 m y llevó en odometría: no es una medida dentro de la puerta.
En la fila donde hi + hd es mínimo (el robot entre las jambas), (hi − hd)/2 es el desvío lateral real respecto al centro
del hueco (+ = robot hacia la derecha; − = hacia la izquierda), válido si el robot va casi paralelo. Sólo lee.
Uso: python3 -I holguras_puerta_contraste.py  (lee la lista RUNS de puerta_laser_vs_amcl.py)
"""
import csv, math, re, statistics as st, os

AQUI = os.path.dirname(os.path.abspath(__file__))
B = "/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03"
ENV = {"G": B + "/sesion_2026-11-26_recogida_v2/real_medidas/copias_gpuedge",
       "R10": B + "/datos_summit_real_20261110/sombra_20261110/robusto",
       "R17": B + "/datos_summit_real_20261117/sombra_20261117/robusto",
       "R23": B + "/datos_summit_real_20261123/sombra_20261123/robusto"}
src = open(os.path.join(AQUI, "puerta_laser_vs_amcl.py")).read()
RUNS = eval("[" + re.search(r"RUNS = \[(.*?)\n\]", src, re.S).group(1) + "]", ENV)
ANCHO_ROBOT, PUERTA_CINTA = 0.613, 0.742


def fl(x):
    try: return float(x)
    except Exception: return float("nan")


des = []
for rid, S, E, f, _ in RUNS:
    if E is None: continue
    filas = [r for r in csv.DictReader(open(f)) if not math.isnan(fl(r["holg_izq"])) and not math.isnan(fl(r["holg_der"]))]
    r = min(filas, key=lambda r: fl(r["holg_izq"]) + fl(r["holg_der"]))
    hi, hd = fl(r["holg_izq"]), fl(r["holg_der"])
    d = (hi - hd) / 2; des.append(d)
    print("%-13s dist %.2f · hi %4.0f mm · hd %4.0f mm · desvío láser %+5.1f mm · e_lat del guion %+5.1f mm · hueco láser %.3f m (cinta %.3f)"
          % (rid, fl(r["dist"]), 1000 * hi, 1000 * hd, 1000 * d, 1000 * fl(r["e_lat"]), hi + hd + ANCHO_ROBOT, PUERTA_CINTA))
print("desvío láser: media %+.1f mm · σ %.1f mm · n %d" % (1000 * st.mean(des), 1000 * st.stdev(des), len(des)))
