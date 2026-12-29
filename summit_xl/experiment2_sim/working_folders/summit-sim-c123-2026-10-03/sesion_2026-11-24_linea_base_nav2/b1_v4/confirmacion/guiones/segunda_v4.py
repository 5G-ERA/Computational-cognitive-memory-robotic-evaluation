#!/usr/bin/env python3
"""Confirmación B1 v4 (25-nov-2026) · la SEGUNDA ESTRECHEZ de 0,728 m (b1_v4/CRITERIOS_V4.md §4.3). Sólo informa.

Celdas de referencia (b1_v3/verifica/resultados/segunda_estrechez.txt): P1 = (1,0275, −5,1775), pared del pasillo, y
P2 = (1,7525, −5,4025), esquina del bloque del giro hacia B.

Por ensayo válido, sobre TODAS las poses del recorrido (verdad desde t0_pared − 0,05 s, interpoladas con
analiza_v3.interpola, sin tocar):
  holgura_seg  = mínimo de la distancia exacta de la huella sin padding (0,722 × 0,613) a los cuadrados de 2,5 cm de las
                 celdas ocupadas del mundo (las de huella_b1.Mundo, mismo mundo, mismo umbral) cuyo centro esté a
                 ≤ 0,10 m de P1 o de P2. La distancia es la misma fórmula de huella_b1.Mundo.holgura (vértices de las
                 celdas contra el rectángulo y esquinas del rectángulo contra los cuadrados), sólo que con ese subconjunto.
  llega_seg    = alguna pose en la que la huella corta el segmento P1–P2 (muestreado cada 1 mm, punto dentro del
                 rectángulo en coordenadas del robot).
  fin_en_seg   = la pose final de la verdad (fin_verdad del arnés) tiene el centro a ≤ 0,50 m del punto medio de P1–P2.
                 Sirve para marcar un cat. 2 «tipo r078» (parado en la segunda estrechez).
  pose_min     = pose donde está holgura_seg, con s = −(y − O_y).
  python3 segunda_v4.py ANALISIS.jsonl RAIZ > SEGUNDA.jsonl
"""
import json, math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analiza_v3 as A
from huella_b1 import O, HL, HW

P1 = (1.0275, -5.1775); P2 = (1.7525, -5.4025); RADIO_SEL = 0.10
MED = ((P1[0] + P2[0]) / 2, (P1[1] + P2[1]) / 2)
M = A.M
h = M.res / 2
sel = (np.hypot(M.c[:, 0] - P1[0], M.c[:, 1] - P1[1]) <= RADIO_SEL + 1e-9) | (np.hypot(M.c[:, 0] - P2[0], M.c[:, 1] - P2[1]) <= RADIO_SEL + 1e-9)
CS = M.c[sel]
VS = np.concatenate([CS + np.array([dx, dy]) for dx in (-h, h) for dy in (-h, h)])
SEG = np.array([(P1[0] + u * (P2[0] - P1[0]), P1[1] + u * (P2[1] - P1[1])) for u in np.linspace(0, 1, 760)])


def holgura_sub(x, y, yaw):
    cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    dx, dy = VS[:, 0] - x, VS[:, 1] - y
    lx, ly = dx * cy + dy * sy, -dx * sy + dy * cy
    d1 = np.hypot(np.maximum(np.abs(lx) - HL, 0), np.maximum(np.abs(ly) - HW, 0)).min()
    E = A.esquinas(x, y, yaw)
    d2 = min(np.hypot(np.maximum(np.abs(e[0] - CS[:, 0]) - h, 0), np.maximum(np.abs(e[1] - CS[:, 1]) - h, 0)).min() for e in E)
    return float(min(d1, d2))


def corta_seg(x, y, yaw):
    cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    dx, dy = SEG[:, 0] - x, SEG[:, 1] - y
    lx, ly = dx * cy + dy * sy, -dx * sy + dy * cy
    return bool(((np.abs(lx) <= HL) & (np.abs(ly) <= HW)).any())


def main():
    raiz = sys.argv[2]
    print(json.dumps(dict(cabecera=True, n_celdas_sel=int(len(CS)), celdas_sel=[[round(float(a), 4), round(float(b), 4)] for a, b in CS])), flush=True)
    for l in open(sys.argv[1]):
        r = json.loads(l)
        if r.get("excluido"):
            continue
        C = os.path.join(raiz, r["banco"], "corridas"); e = None
        for ll in open(os.path.join(C, r["trabajo"] + ".jsonl")):
            x = json.loads(ll)
            if x["trial_id"] == r["trial_id"]:
                e = x
        tr = json.load(open(os.path.join(C, r["trabajo"] + ".trazas", r["trial_id"] + ".json")))
        V = [v for v in tr["verdad"] if v[0] >= e["t0_pared"] - 0.05]
        P = A.interpola(V)
        # sólo hace falta mirar poses con el centro a < 1,2 m de alguna de las dos celdas (más lejos la holgura es > 0,4 m)
        cerca = [p for p in P if min(math.hypot(p[0] - P1[0], p[1] - P1[1]), math.hypot(p[0] - P2[0], p[1] - P2[1])) < 1.2]
        H = [holgura_sub(*p) for p in cerca]
        out = dict(trial_id=r["trial_id"], banco=r["banco"], trabajo=r["trabajo"], k=r["random_seed"] - 2026112500000,
                   exito=r["success_label"], cat=r["failure_category"], choque=r.get("choque"))
        if H:
            i = min(range(len(H)), key=lambda j: H[j]); p = cerca[i]
            out.update(holgura_seg=round(H[i], 4), pose_min=dict(x=round(p[0], 3), y=round(p[1], 3), yaw=round(p[2], 1),
                                                                   s=round(-(p[1] - O[1]), 3), l=round(p[0] - O[0], 3)),
                       llega_seg=any(corta_seg(*q) for q in cerca))
        else:
            out.update(holgura_seg=None, pose_min=None, llega_seg=False)
        fin = e.get("fin_verdad")
        out["fin"] = fin
        out["fin_en_seg"] = bool(fin) and math.hypot(fin[0] - MED[0], fin[1] - MED[1]) <= 0.50
        print(json.dumps(out, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
