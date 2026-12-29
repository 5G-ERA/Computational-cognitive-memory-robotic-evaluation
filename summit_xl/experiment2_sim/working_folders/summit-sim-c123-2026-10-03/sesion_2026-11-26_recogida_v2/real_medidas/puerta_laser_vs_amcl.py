#!/usr/bin/env python3
"""AMCL del Summit XL REAL contra la puerta vista por el láser (cruza_vano), 26-nov-2026. Sólo lee.

Idea: la puerta no se mueve. En cada cruce por láser hay, con el robot PARADO:
  - antes del cruce: la pose de AMCL (log del guion) y lo que el láser mide de la puerta (fila 0 del CSV de holgura:
    e_lat = desvío lateral del eje de la puerta, e_rumbo = ángulo del eje respecto al robot);
  - después del cruce: la pose de AMCL y, en el CSV, el desvío del robot respecto al eje (llevado en odometría).
Con eso, el eje REAL de la puerta se expresa en el marco de AMCL dos veces por cruce (a ~1,1 m y ya en la puerta).
Si AMCL fuera exacto, saldría el mismo eje en todos los cruces y en los dos sitios. Lo que se mueve es error de AMCL
(más error de la detección láser, de mm, y deriva lateral de la odometría en 1,35 m).

Convenios (cruza_vano_v2.py L134-135): e_lat = (P - R)·n(psi), n = (-sin psi, cos psi), + = eje a la izquierda;
e_th = psi - yaw. Rumbos en grados en robot_map. Poses de AMCL redondeadas a 1 cm y 0,1° en los logs.
"""
import csv, math, json, statistics as st, os, sys

B = "/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03"
G = B + "/sesion_2026-11-26_recogida_v2/real_medidas/copias_gpuedge"
R10 = B + "/datos_summit_real_20261110/sombra_20261110/robusto"
R17 = B + "/datos_summit_real_20261117/sombra_20261117/robusto"
R23 = B + "/datos_summit_real_20261123/sombra_20261123/robusto"

# (id, S = AMCL antes (x, y, yaw), E = AMCL después o None, csv, de dónde sale S)
RUNS = [
    ("18-sep 16:43", (1.85, -3.38, -84.4), (1.76, -4.55, -92.4), G + "/sep/holgura_20260918_164321.csv", "vano_antes SUCCEEDED"),
    ("22-sep 17:02", (1.82, -3.21, -86.8), (1.75, -4.50, -92.0), G + "/sep/holgura_20260922_170203.csv", "vano_antes SUCCEEDED"),
    ("22-sep 17:23", (1.83, -3.21, -86.1), (1.77, -4.40, -91.5), G + "/sep/holgura_20260922_172303.csv", "vano_antes SUCCEEDED"),
    ("29-oct 17:56", (1.81, -3.22, -88.18), (1.77, -4.42, -90.4), G + "/oct29/robusto_20261029_175544/holgura_175659.csv", "vano_antes + rumbo de la alineación (odom+desfase)"),
    ("29-oct 18:07", (1.84, -3.21, -87.94), (1.78, -4.37, -90.3), G + "/oct29/robusto_20261029_180555/holgura_180708.csv", "vano_antes + rumbo de la alineación (odom+desfase)"),
    ("10-nov 16:33", (1.82, -3.20, -88.3), (1.77, -4.40, -90.8), R10 + "/robusto_20261110_163117/holgura_163326.csv", "AMCL en el corte (2b)"),
    ("10-nov 17:43", (1.82, -3.17, -87.5), (1.76, -4.36, -91.2), R10 + "/robusto_20261110_174227/holgura_174355.csv", "AMCL en el corte (2b)"),
    ("10-nov 17:56", (1.83, -3.18, -88.3), (1.77, -4.32, -91.5), R10 + "/robusto_20261110_175523/holgura_175649.csv", "AMCL en el corte (2b)"),
    ("10-nov 18:06", (1.81, -3.19, -87.8), (1.75, -4.40, -90.8), R10 + "/robusto_20261110_180527/holgura_180659.csv", "AMCL en el corte (2b)"),
    ("17-nov 17:21", (1.85, -3.34, -89.8), None, R17 + "/robusto_20261117_171941/holgura_172106.csv", "AMCL en el corte (2b); LASER_MUDO a 0,65 m"),
    ("23-nov 19:12", (1.83, -3.17, -88.2), (1.75, -4.36, -89.9), R23 + "/robusto_20261123_191021/holgura_191232.csv", "AMCL en el corte (2b)"),
    ("23-nov 19:17", (1.82, -3.15, -87.9), (1.75, -4.43, -90.5), R23 + "/robusto_20261123_191601/holgura_191726.csv", "AMCL en el corte (2b)"),
]
Y_PUERTA = -4.32          # plano de la puerta en robot_map (fila más estrecha del mapa: y -4.27…-4.47)
Y_PRE = -3.20             # altura del pre-cruce
X_MAPA, NORMAL_MAPA = 1.765, -89.0   # centro del hueco en el mapa del robot (fila más estrecha, celda 5 cm) y normal


def lee(f):
    with open(f) as fh:
        return [r for r in csv.DictReader(fh)]


def x_en(Q, psi, yref):
    """x donde la recta por Q con rumbo psi corta y = yref."""
    s, c = math.sin(math.radians(psi)), math.cos(math.radians(psi))
    return Q[0] + (yref - Q[1]) * c / s


def eje(R, e_lat, e_th):
    psi = R[2] + e_th
    n = (-math.sin(math.radians(psi)), math.cos(math.radians(psi)))
    Q = (R[0] + e_lat * n[0], R[1] + e_lat * n[1])
    return Q, psi


out = []
for rid, S, E, f, fuente in RUNS:
    filas = lee(f)
    quietas = [r for r in filas if float(r["dist"]) <= 0.002 and r["e_lat"] not in ("", "nan", "None")]
    el0 = st.median(float(r["e_lat"]) for r in quietas); et0 = st.median(float(r["e_rumbo_deg"]) for r in quietas)
    QS, psiS = eje(S, el0, et0)
    d = {"id": rid, "fuente_S": fuente, "n_filas_quietas": len(quietas), "e_lat0_m": round(el0, 4), "e_rumbo0_deg": round(et0, 2),
         "eje_desde_pre": {"rumbo_deg": round(psiS, 2), "x_en_pre": round(x_en(QS, psiS, Y_PRE), 3), "x_en_puerta": round(x_en(QS, psiS, Y_PUERTA), 3)}}
    if E is not None:
        u = filas[-1]; elE = float(u["e_lat"]); etE = float(u["e_rumbo_deg"]); dist = float(u["dist"])
        QE, psiE = eje(E, elE, etE)
        mov = math.hypot(E[0] - S[0], E[1] - S[1])
        d.update({"e_lat_fin_m": round(elE, 4), "e_rumbo_fin_deg": round(etE, 2), "modo_fin": u["modo"],
                  "eje_desde_puerta": {"rumbo_deg": round(psiE, 2), "x_en_puerta": round(x_en(QE, psiE, Y_PUERTA), 3)},
                  "salto_rumbo_eje_deg": round(psiE - psiS, 2),
                  "salto_x_eje_en_puerta_m": round(x_en(QE, psiE, Y_PUERTA) - x_en(QS, psiS, Y_PUERTA), 3),
                  "odom_dist_m": round(dist, 3), "amcl_desplaz_m": round(mov, 3), "amcl_menos_odom_m": round(mov - dist, 3),
                  "giro_amcl_deg": round(E[2] - S[2], 1)})
    out.append(d)


def resumen(v, nom):
    v = [x for x in v if x is not None]
    return {"que": nom, "n": len(v), "media": round(st.mean(v), 3), "desv": round(st.stdev(v), 3) if len(v) > 1 else None,
            "min": round(min(v), 3), "max": round(max(v), 3)}


tot = [
    resumen([d["eje_desde_pre"]["rumbo_deg"] for d in out], "rumbo del eje real en AMCL, visto desde el pre-cruce (°)"),
    resumen([d["eje_desde_pre"]["x_en_pre"] for d in out], "x del eje real en AMCL a la altura del pre-cruce (m)"),
    resumen([d["eje_desde_pre"]["x_en_puerta"] for d in out], "x del eje real en AMCL en el plano de la puerta, extrapolado desde el pre-cruce (m)"),
    resumen([d.get("eje_desde_puerta", {}).get("rumbo_deg") for d in out], "rumbo del eje real en AMCL, visto ya en la puerta (°)"),
    resumen([d.get("eje_desde_puerta", {}).get("x_en_puerta") for d in out], "x del eje real en AMCL en el plano de la puerta, visto en la puerta (m)"),
    resumen([d.get("salto_rumbo_eje_deg") for d in out], "cambio del rumbo del eje entre pre-cruce y puerta (°) = cambio del error de rumbo de AMCL"),
    resumen([d.get("salto_x_eje_en_puerta_m") for d in out], "cambio de la x del eje en la puerta entre las dos vistas (m)"),
    resumen([d.get("amcl_menos_odom_m") for d in out], "desplazamiento de AMCL menos distancia de odometría en el cruce (m)"),
]
json.dump({"por_cruce": out, "totales": tot, "mapa": {"x_centro_hueco": X_MAPA, "normal": NORMAL_MAPA, "y_puerta": Y_PUERTA}},
          open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "puerta_laser_vs_amcl.json"), "w"), indent=1, ensure_ascii=False)
for d in out:
    print(d["id"], "| pre: e_lat %+.3f e_rumbo %+.2f -> eje rumbo %.2f x_pre %.3f x_puerta %.3f" % (
        d["e_lat0_m"], d["e_rumbo0_deg"], d["eje_desde_pre"]["rumbo_deg"], d["eje_desde_pre"]["x_en_pre"], d["eje_desde_pre"]["x_en_puerta"]), end="")
    if "eje_desde_puerta" in d:
        print(" | puerta: e_lat %+.4f e_rumbo %+.2f (%s) -> eje rumbo %.2f x_puerta %.3f | dRumbo %+.2f dX %+.3f | amcl %.3f odom %.3f" % (
            d["e_lat_fin_m"], d["e_rumbo_fin_deg"], d["modo_fin"], d["eje_desde_puerta"]["rumbo_deg"], d["eje_desde_puerta"]["x_en_puerta"],
            d["salto_rumbo_eje_deg"], d["salto_x_eje_en_puerta_m"], d["amcl_desplaz_m"], d["odom_dist_m"]))
    else:
        print()
for t in tot:
    print(t)
