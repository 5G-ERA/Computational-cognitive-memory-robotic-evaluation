#!/usr/bin/env python3
"""Muestra de la tanda S de CRITERIOS_V5.md (26-nov-2026): 30 posiciones NUEVAS de la rejilla de la recogida.

No corre ningún ensayo ni lee ningún dato de la recogida. Sólo geometría: la factibilidad de cada celda se calcula
como en plan_rc.py (holgura exacta de huella_b1.Mundo > 0 en la pose pedida), contra el mundo de b1_v3/mundo/
(sha yaml 63d5fb26…3697, png 657bbd36…d564).

Estratificación (CRITERIOS_V5 §4.2):
  · 6 posiciones por distancia d (5 × 6 = 30);
  · las 9 combinaciones grupo lateral × grupo de rumbo (G_L, G_T de plan_rc.py) se barajan con la semilla; la
    distancia i toma las combinaciones (6·i + j) mod 9, j = 0…5, de ese orden → cada combinación sale 3 o 4 veces
    y nunca dos veces en la misma d;
  · dentro de (d, combinación) se sortea una celda factible al azar entre sus 9 (3 laterales × 3 rumbos); si no
    hubiera ninguna factible, se toma la siguiente combinación del orden barajado que esa d aún no tenga.
Máquina: la repetición 1 de cada posición en la A6000; la repetición 2 en gpuedge en 20 posiciones sorteadas y en la
A6000 en las otras 10 (→ 40 + 20 ensayos por candidato). La misma para los tres candidatos (pares).
Semilla de ensayo: 2026112621000 + 2·p + r (p = 0…29, r = 0…1).

  python3 muestra_s5.py SALIDA.jsonl
"""
import json, os, sys, types, hashlib

AQUI = os.path.dirname(os.path.abspath(__file__))
SES = os.path.abspath(os.path.join(AQUI, "..", ".."))
RC = os.path.join(SES, "sesion_2026-11-25_recogida_b1", "guiones_final")
MUNDO = os.path.join(SES, "sesion_2026-11-24_linea_base_nav2", "b1_v3", "mundo", "mapa_25mm_vano.yaml")


def safe_load(f):                      # el yaml del mapa es plano; no hace falta PyYAML
    d = {}; clave = None
    for l in f.read().splitlines():
        if l.startswith("- ") and clave:
            d[clave].append(float(l[2:])); continue
        k, _, v = l.partition(":"); k = k.strip(); v = v.strip()
        if not v:
            d[k] = []; clave = k; continue
        try:
            d[k] = float(v)
        except ValueError:
            d[k] = v
        clave = None
    return d


sys.modules["yaml"] = types.SimpleNamespace(safe_load=safe_load)
sys.path.insert(0, RC)
import numpy as np
from huella_b1 import Mundo, de_puerta

D_V = (0.50, 0.65, 0.80, 0.95, 1.10)
L_V = tuple(round(-0.16 + 0.04 * j, 2) for j in range(9))
TH_V = tuple(float(-16 + 4 * k) for k in range(9))
G_L = ((-0.16, -0.12, -0.08), (-0.04, 0.0, 0.04), (0.08, 0.12, 0.16))
G_T = ((-16.0, -12.0, -8.0), (-4.0, 0.0, 4.0), (8.0, 12.0, 16.0))
SEMILLA_MUESTRA = 2026112631
BASE_S = 2026112621000


def main():
    m = Mundo(MUNDO)
    fact = {}
    for d in D_V:
        for l in L_V:
            for th in TH_V:
                fact[(d, l, th)] = m.holgura(*de_puerta(d, l, th)) > 0.0
    rng = np.random.default_rng(SEMILLA_MUESTRA)
    combos = [(a, b) for a in range(3) for b in range(3)]
    orden = [combos[int(i)] for i in rng.permutation(9)]
    pos = []
    for i, d in enumerate(D_V):
        usadas = []
        for j in range(6):
            q = (6 * i + j) % 9
            while True:
                a, b = orden[q]
                cel = [(d, l, th) for l in G_L[a] for th in G_T[b] if fact[(d, l, th)]]
                if cel and (a, b) not in usadas:
                    break
                q = (q + 1) % 9
            usadas.append((a, b))
            c = cel[int(rng.integers(len(cel)))]
            pos.append(dict(d=c[0], l=c[1], th=c[2], grupo_lateral=a, grupo_rumbo=b))
    mixtas = set(int(x) for x in rng.permutation(len(pos))[:20])
    with open(sys.argv[1], "w") as f:
        for p, e in enumerate(pos):
            for r in range(2):
                maq = "gpuedge" if (r == 1 and p in mixtas) else "a6000"
                f.write(json.dumps(dict(p=p, rep=r + 1, semilla=BASE_S + 2 * p + r, maquina=maq, **e)) + "\n")
    txt = open(sys.argv[1], "rb").read()
    print(json.dumps(dict(factibles=sum(fact.values()), infactibles=sum(not v for v in fact.values()),
                          posiciones=len(pos), ensayos_por_candidato=2 * len(pos),
                          gpuedge=sum(1 for _ in mixtas), sha256=hashlib.sha256(txt).hexdigest())))


if __name__ == "__main__":
    main()
