#!/usr/bin/env python3
"""Resume la sonda del costmap local por intento (24-nov-2026, pasada 2).
  python3 analiza_sonda.py corridas/NOMBRE     (lee NOMBRE.jsonl y NOMBRE.sonda.csv)
Por intento: cuánto tiempo estuvo el robot PARADO delante de la puerta (|v_cmd| < 0,01 y centro entre 0,2 y 0,8 m antes
del plano del muro, y = -4,275), y en esas muestras: a qué distancia por delante choca la huella con padding contra el
costmap local (0 = ya está tocando), dónde cae el contacto en el marco del robot (delante + / detrás -, izquierda + /
derecha -) y en el mapa (jamba x<1,375, jamba x>2,10, o EN MEDIO del hueco = celda fantasma), rumbo respecto a la
normal (-90°) y descentrado respecto al centro del hueco (x = 1,7375). Y la anchura libre del vano en el costmap local.
"""
import csv, json, sys, time, datetime, statistics as st
base = sys.argv[1]
filas = [dict((k, float(v)) for k, v in r.items()) for r in csv.DictReader(open(base + ".sonda.csv"))]
dia = datetime.date.fromtimestamp(filas[0]["pared_s"]) if filas else None
for l in open(base + ".jsonl"):
    d = json.loads(l)
    h, m, s = [int(v) for v in d["hora"].split(":")]
    fin = time.mktime(datetime.datetime(dia.year, dia.month, dia.day, h, m, s).timetuple()); ini = fin - d["t_s"] - 3
    F = [f for f in filas if ini <= f["pared_s"] <= fin]
    P = [f for f in F if abs(f["v_cmd"]) < 0.01 and abs(f["w_cmd"]) < 0.01 and -4.075 <= f["y"] or False]
    P = [f for f in F if abs(f["v_cmd"]) < 0.01 and -4.275 + 0.2 <= f["y"] <= -4.275 + 0.8]
    print("%s %s #%d · %s · sp_max %+.2f · %d muestras, %d parado delante de la puerta" % (d["celda"], d["inicio"], d["intento"], d["estado"], d["sp_max"], len(F), len(P)))
    if not P:
        continue
    toca = [f for f in P if f["d_choca"] >= 0]
    print("   parado: huella con padding choca por delante en %d de %d muestras · ya tocando (d=0) en %d · d mediana %.2f m"
          % (len(toca), len(P), sum(f["d_choca"] == 0 for f in toca), st.median(f["d_choca"] for f in toca) if toca else float("nan")))
    lado = {"jamba x<1,375": 0, "jamba x>2,10": 0, "en medio del hueco": 0}
    for f in toca:
        lado["jamba x<1,375" if f["wx"] < 1.40 else "jamba x>2,10" if f["wx"] > 2.075 else "en medio del hueco"] += 1
    print("   contacto en el mapa:", lado, "· en el robot: delante mediana %+.2f, izquierda mediana %+.2f" % (
        st.median(f["delante"] for f in toca) if toca else float("nan"), st.median(f["izquierda"] for f in toca) if toca else float("nan")))
    print("   rumbo respecto a la normal: mediana %+.1f° (mín %+.1f, máx %+.1f) · descentrado: mediana %+.3f m (mín %+.3f, máx %+.3f) · y mediana %.2f · vano libre en el costmap local: mín %.2f mediana %.2f m"
          % (st.median(f["yaw"] + 90 for f in P), min(f["yaw"] + 90 for f in P), max(f["yaw"] + 90 for f in P),
             st.median(f["x"] - 1.7375 for f in P), min(f["x"] - 1.7375 for f in P), max(f["x"] - 1.7375 for f in P),
             st.median(f["y"] for f in P), min(f["vano_local"] for f in P), st.median(f["vano_local"] for f in P)))
    # el primer momento en que se para: lo que tenía delante
    f0 = P[0]
    print("   primera parada: pose (%.3f, %.3f, %+.1f° de la normal) · choca a %.2f m por delante · contacto mapa (%.2f, %.2f) · robot (delante %+.2f, izq %+.2f) · vano local %.2f"
          % (f0["x"], f0["y"], f0["yaw"] + 90, f0["d_choca"], f0["wx"], f0["wy"], f0["delante"], f0["izquierda"], f0["vano_local"]))
