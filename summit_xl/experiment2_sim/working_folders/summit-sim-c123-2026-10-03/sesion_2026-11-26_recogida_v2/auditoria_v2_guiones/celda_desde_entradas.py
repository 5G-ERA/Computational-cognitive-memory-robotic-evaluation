#!/usr/bin/env python3
"""¿Cuánto de la celda pedida se recupera desde las entradas de la vista (pose ESTIMADA en el instante de
clasificación)? No es un fallo de la vista (son las entradas del protocolo); se mide para decirlo. Sólo agregados."""
import json, os
V = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GD = [0.5, 0.65, 0.8, 0.95, 1.1]; GL = [round(-0.16 + 0.04 * i, 2) for i in range(9)]; GT = [-16 + 4 * i for i in range(9)]
near = lambda v, g: min(g, key=lambda x: abs(x - v))
out = {}
for p in ("D2-A", "D2-B", "D3"):
    R = [json.loads(l) for l in open(os.path.join(V, "datos/analisis/registros_%s.rc.jsonl" % p))]
    n = len(R); ok_lt = 0; ok_dlt = 0; dentro = 0
    for r in R:
        e = r["robot_estimated_position_values"]; c = r["commanded_position_values"]
        cl, ct, cd = near(c["l"], GL), near(c["th"], GT), near(c["d"], GD)
        a = near(e["l"], GL) == cl and near(e["t"], GT) == ct
        ok_lt += a; ok_dlt += a and near(e["d"], GD) == cd
        dentro += c["d"] <= 0.80 + 1e-9
    out[p] = dict(ensayos=n, lateral_y_rumbo_recuperados=ok_lt, celda_entera_recuperada=ok_dlt, salidas_con_d_le_080=dentro)
print(json.dumps(out, indent=1))
