#!/usr/bin/env python3
"""Precalcula las holguras izquierda/derecha del mapa de Nav2 en todas las poses que el runtime puede consultar: la rejilla
densa de §11.1 (config.rejilla_objetivo: donde caen las posiciones objetivo de C3) y la rejilla de diseño de §7.1.
Es geometría pura del mapa (sha en el fichero); sin él, la primera decisión de C2/C3 en el banco tardaría decenas de s.
  nice -n 15 /usr/bin/python3 precalcula_memo.py MAPA_NAV.yaml SALIDA.json
"""
import os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rt import geometria as G, config as CF


def main():
    mapa = G.MapaNav(sys.argv[1]); out = sys.argv[2]; n0 = mapa.carga_memo(out); t0 = time.time()
    r = CF.valores()["rejilla_objetivo"]
    ejes = [np.round(np.arange(a, b + s / 2, s), 4) for a, b, s in (r["d"], r["l"], r["th"])]
    P = [(float(d), float(l), float(t)) for d in ejes[0] for l in ejes[1] for t in ejes[2]]
    c = CF.valores()
    DV = np.round(0.50 + c["busqueda_paso_d"] * np.arange(5), 4); LV = np.round(-0.16 + c["busqueda_paso_l"] * np.arange(9), 4)
    TV = -16.0 + c["busqueda_paso_th"] * np.arange(9)
    P += [(float(d), float(l), float(t)) for d in DV for l in LV for t in TV]
    for i, p in enumerate(P):
        mapa.lados_puerta(*p)
        if i % 10000 == 0:
            print("%d/%d · %.0f s" % (i, len(P), time.time() - t0), flush=True)
    mapa.guarda_memo(out)
    print("memo: %d poses (había %d) · %.0f s · sha del mapa %s" % (len(mapa._memo), n0, time.time() - t0, mapa.sha()[:16]))


if __name__ == "__main__":
    main()
