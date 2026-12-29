#!/usr/bin/env python3
"""Registros del G1 con las MISMAS cantidades con nombre que el Summit simulado (23-nov-2026, F42b).
Parte de registros_preliminar_luz.json (misma lista, misma particion, sin los bloques guardados) y añade, sobre la misma
ventana de arranque (primer metro andado), la pose respecto al eje del vano, la velocidad y la holgura.
Eje del vano de la pila: 135 grados; centro del vano en el mapa (-3.90, 1.25). Convenio como en el Summit simulado:
posicion axial negativa = antes del vano; rumbo relativo = rumbo del robot menos el sentido de avance por el eje."""
import json, math, statistics as st
DS = "/home/ros/Documents/g1_pila_comun/dataset"
CX, CY, EJE = -3.90, 1.25, 135.0
V1 = json.load(open("../preliminar_luz_20261123/registros_preliminar_luz.json"))
out = []
for r in V1["registros"]:
    import glob
    f = glob.glob("%s/%s_ours_?.json" % (DS, r["id"]))[0]
    d = json.load(open(f)); s = d["samples"]
    rec, w = 0.0, []
    for i, m in enumerate(s):
        if i: rec += math.hypot(m["x"] - s[i-1]["x"], m["y"] - s[i-1]["y"])
        w.append(m)
        if rec >= 1.0: break
    ang = math.radians(EJE if r["sentido"] == "A_a_B" else EJE - 180.0)      # sentido de avance por el eje
    ux, uy = math.cos(ang), math.sin(ang)
    def rel(m):
        dx, dy = m["x"] - CX, m["y"] - CY
        ax = dx * ux + dy * uy; lat = -dx * uy + dy * ux
        h = (math.radians(m["yaw"]) - ang + math.pi) % (2 * math.pi) - math.pi
        return ax, lat, h
    R = [rel(m) for m in w]
    dt = (w[-1]["t"] - w[0]["t"]) or None
    cl = [min(x for x in (m.get("clearance_m"), m.get("clearL_m"), m.get("clearR_m")) if isinstance(x, (int, float))) for m in w
          if any(isinstance(m.get(k), (int, float)) for k in ("clearance_m", "clearL_m", "clearR_m"))]
    q = {"pose_history_speed_mps": round(rec / dt, 3) if dt else None,
         "footprint_to_nearest_return_m": round(st.median(cl), 3) if cl else None,
         "relative_heading_rad": round(st.median(x[2] for x in R), 3),
         "lateral_position_m": round(st.median(x[1] for x in R), 3),
         "axial_position_centre_m": round(st.median(x[0] for x in R), 3)}
    r2 = dict(r); r2["cantidades"] = q; out.append(r2)
json.dump({"version": "registros_g1_v2 (F42b)", "eje_vano_grados": EJE, "centro_vano": [CX, CY], "registros": out},
          open("registros_g1_v2.json", "w"), ensure_ascii=False, indent=1)
for k in out[0]["cantidades"]:
    v = [r["cantidades"][k] for r in out if r["cantidades"][k] is not None]
    print("%-32s n=%d min %.2f med %.2f max %.2f" % (k, len(v), min(v), st.median(v), max(v)))
print(len(out), sum(r["particion"] == "prueba" for r in out))
