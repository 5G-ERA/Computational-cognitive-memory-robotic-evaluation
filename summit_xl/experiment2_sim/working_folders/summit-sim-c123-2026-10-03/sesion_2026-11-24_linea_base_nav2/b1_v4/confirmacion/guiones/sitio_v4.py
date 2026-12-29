#!/usr/bin/env python3
"""Confirmación B1 v4 (25-nov-2026) · copia de b1_v3/confirmacion/guiones/sitio_choque.py (sha 0356d4e7…caaa) con un solo cambio: k = semilla − 2026112500000. Dónde: para cada ensayo con choque o con alguna holgura < 1 cm (cruce, antes o
detrás), la pose (verdad, interpolada como analiza_v3) donde salta el choque por primera vez y donde está la holgura
mínima, con su zona (antes / cruce / detrás de analiza_v3.zonas) y s = avance del centro pasado el umbral. Sólo informa.
  python3 sitio_choque.py ANALISIS.jsonl RAIZ > SITIOS.jsonl
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analiza_v3 as A
from huella_b1 import O


def main():
    raiz = sys.argv[2]
    for l in open(sys.argv[1]):
        r = json.loads(l)
        if r.get("excluido"):
            continue
        hs = [r.get("holgura_cruce"), r.get("holgura_antes"), r.get("holgura_detras")]
        if not (r.get("choque") or any(h is not None and h < 0.010 for h in hs)):
            continue
        C = os.path.join(raiz, r["banco"], "corridas"); e = None
        for ll in open(os.path.join(C, r["trabajo"] + ".jsonl")):
            x = json.loads(ll)
            if x["trial_id"] == r["trial_id"]:
                e = x
        tr = json.load(open(os.path.join(C, r["trabajo"] + ".trazas", r["trial_id"] + ".json")))
        V = [v for v in tr["verdad"] if v[0] >= e["t0_pared"] - 0.05]
        P = A.interpola(V); Z = A.zonas(P); H = [A.M.holgura(*p) for p in P]
        i = min(range(len(H)), key=lambda j: H[j])
        out = dict(trial_id=r["trial_id"], banco=r["banco"], cand=r["config"].split("_")[1], k=r["random_seed"] - 2026112500000,
                   exito=r["success_label"], cat=r["failure_category"], choque=r.get("choque"), estado=r.get("estado"),
                   holgura_cruce=r.get("holgura_cruce"), holgura_antes=r.get("holgura_antes"), holgura_detras=r.get("holgura_detras"),
                   min_holgura=dict(h=round(H[i], 4), zona=Z[i], x=round(P[i][0], 3), y=round(P[i][1], 3), yaw=round(P[i][2], 1),
                                    s=round(-(P[i][1] - O[1]), 3), l=round(P[i][0] - O[0], 3)))
        jc = next((j for j, v in enumerate(V) if v[4]), None)
        if jc is not None:
            v = V[jc]; zc = Z[min(4 * jc, len(Z) - 1)]
            out["choque_en"] = dict(t=round(v[0] - e["t0_pared"], 2), zona=zc, x=round(v[1], 3), y=round(v[2], 3), yaw=round(v[3], 1),
                                    s=round(-(v[2] - O[1]), 3), l=round(v[1] - O[0], 3))
        elif r.get("choque"):
            out["choque_en"] = "estado CHOQUE sin muestra marcada en la verdad"
        print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main()
