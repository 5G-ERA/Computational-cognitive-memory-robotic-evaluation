"""Comprueba que la definición de holgura de la tabla (analiza_rc.Celdas.lados en la pose estimada) reproduce
left/right_clearance de la vista de D2-A. Sólo imprime recuentos y la diferencia máxima."""
import json, sys
sys.path.insert(0, sys.argv[1]); import analiza_rc, huella_b1
C = analiza_rc.Celdas(sys.argv[2]); n = dif = nul = 0; malos = 0
for l in open(sys.argv[3]):
    r = json.loads(l); a = C.lados(*huella_b1.de_puerta(r["est_d"], r["est_l"], r["est_theta"])); b = (r["left_clearance"], r["right_clearance"])
    n += 1
    for x, y in zip(a, b):
        if x is None or y is None: nul += (x is None) != (y is None); continue
        dif = max(dif, abs(x - y)); malos += abs(x - y) > 1e-4
print(json.dumps({"filas": n, "dif_max_m": dif, "lados_con_diferencia_gt_1e-4": malos, "nulos_desiguales": nul}))
