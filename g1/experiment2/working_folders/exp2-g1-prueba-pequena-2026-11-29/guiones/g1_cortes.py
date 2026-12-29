#!/usr/bin/env python3
"""Lista fija de los 21 cortes abiertos del G1 (prueba pequeña, 29-nov-2026). Sólo lectura.
Los nombres van uno a uno: no se recorre ninguna carpeta."""
import json, os

BASE = "/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03"
AQUI = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-prueba-pequena-2026-11-29"
CORTES = (
    [("11-nov", BASE + "/datos_g1_real_20261111/cortes/" + n) for n in
     ("DEV_r01", "DEV_r02_AB", "DEV_r03", "DEV_r04_BA", "DEV_r05", "DEV_r06", "DEV_r07", "DEV_r08", "RUN09", "RUN10", "RUN11")]
    + [("17-nov", BASE + "/datos_g1_real_20261117/cortes/" + n) for n in
       ("G17_nom_01", "G17_nom_02", "G17_nom_03", "G17_nom_04")]
    + [("18-nov", AQUI + "/cortes_18nov/" + n) for n in
       ("G18_pru_01", "G18_pru_02", "G18_cal_01", "G18_cal_02", "G18_cal_03", "G18_cal_04")]
)
assert len(CORTES) == 21
VETO = ("bloqueB", "SIN_ABRIR", "G18_B_", "G18_A_04", "G18_cin_", "retirados", "sin_corte")
for _, r in CORTES:
    assert not any(v in r for v in VETO), r


def lee():
    out = []
    for dia, r in CORTES:
        reg = json.load(open(os.path.join(r, "registro_corte.json")))
        man = json.load(open(os.path.join(r, "MANIFIESTO_CORTE.json")))
        out.append(dict(nombre=os.path.basename(r), dia=dia, ruta=r, reg=reg, man=man))
    return out
