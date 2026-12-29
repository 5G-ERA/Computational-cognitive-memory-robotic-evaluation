"""Verificador: la holgura de la tabla (Celdas.lados del mapa de Nav2 en la pose estimada) contra left/right_clearance
de la vista D2-A. Sólo recuentos y diferencias máximas; no imprime ninguna fila."""
import json, sys, os
sys.path.insert(0, sys.argv[1]); import analiza_rc, huella_b1
C = analiza_rc.Celdas(sys.argv[2]); out = {"filas": 0, "lados": 0, "dif_max_m": 0.0, "nulos_vista": 0, "nulos_desiguales": 0}
for linea in open(sys.argv[3]):
    r = json.loads(linea); out["filas"] += 1
    calc = C.lados(*huella_b1.de_puerta(r["est_d"], r["est_l"], r["est_theta"]))
    for x, y in zip(calc, (r["left_clearance"], r["right_clearance"])):
        out["lados"] += 1
        if y is None: out["nulos_vista"] += 1
        if (x is None) != (y is None): out["nulos_desiguales"] += 1; continue
        if x is not None: out["dif_max_m"] = max(out["dif_max_m"], abs(x - y))
print(json.dumps(out))
