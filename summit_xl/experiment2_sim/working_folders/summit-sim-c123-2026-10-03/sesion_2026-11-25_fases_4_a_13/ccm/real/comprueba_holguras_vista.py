#!/usr/bin/env python3
"""¿El mapa copiado al Mac da las MISMAS holguras que vio C2.5? · 25-nov-2026.

Recalcula analiza_rc.Celdas(MAPA_NAV).lados() en la pose estimada de cada fila de la vista de D2-A y la compara con
left_clearance / right_clearance de la vista. Sólo imprime agregados (n, coincidencias, diferencia máxima): ningún valor
de ninguna fila.

  MUNDO_B1=… MAPA_NAV=… python comprueba_holguras_vista.py --guiones DIR --vista VISTA_D2-A.jsonl --salida RES.json
"""
import argparse, json, os, sys

ap = argparse.ArgumentParser()
ap.add_argument("--guiones", required=True); ap.add_argument("--vista", required=True); ap.add_argument("--salida", required=True)
a = ap.parse_args()
sys.path.insert(0, os.path.abspath(a.guiones))
import analiza_rc, huella_b1  # noqa: E402

C = analiza_rc.Celdas(os.environ["MAPA_NAV"])
n = igual = solo_none_distinto = 0
dmax = 0.0
for l in open(a.vista):
    if not l.strip():
        continue
    r = json.loads(l); n += 1
    li, ri = C.lados(*huella_b1.de_puerta(r["est_d"], r["est_l"], r["est_theta"]))
    ok = True
    for calc, vis in ((li, r.get("left_clearance")), (ri, r.get("right_clearance"))):
        if calc is None or vis is None:
            if (calc is None) != (vis is None):
                ok = False; solo_none_distinto += 1
            continue
        dmax = max(dmax, abs(calc - vis))
        if abs(calc - vis) > 1e-9:
            ok = False
    igual += ok
res = {"filas": n, "filas_iguales_en_los_dos_lados": igual, "lados_con_none_distinto": solo_none_distinto,
       "dif_max_abs_m": dmax, "mapa": os.environ["MAPA_NAV"]}
json.dump(res, open(a.salida, "w"), indent=1)
print(json.dumps(res))
