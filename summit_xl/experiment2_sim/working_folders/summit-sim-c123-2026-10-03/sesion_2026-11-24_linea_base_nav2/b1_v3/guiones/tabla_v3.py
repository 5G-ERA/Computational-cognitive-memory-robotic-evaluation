#!/usr/bin/env python3
"""Tabla B1 v3 (24-nov-2026) por tanda × fase × candidato × máquina, sobre las salidas de analiza_v3.py.
Cuenta (válidos = no excluidos): éxitos, choques, y holguras < 1 cm SIN choque (con o sin éxito; 0,0 cuenta) por zona:
cruce, detrás, antes y todo el recorrido; solapes (holgura exacta 0,0) por zona; éxitos con < 2 cm en el cruce.
Y, en el cribado, el emparejado frente a v1 por semilla (McNemar exacto bilateral, como tabla_r1.py).
  python3 tabla_v3.py MODO SALIDA.json FICHERO.jsonl [...]      MODO = todo | cruce (sólo es la etiqueta de la salida)
"""
import json, math, sys
from collections import defaultdict, Counter


def maq(b):
    return "gpuedge" if b.startswith(("v2g", "rev_g")) else "a6000" if b.startswith(("v2a", "rev_a")) else b


def baja(h):
    return h is not None and h < 0.010


def binom_dos(g, p):
    n = g + p
    if n == 0:
        return 1.0
    k = min(g, p); s = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * s)


def main():
    modo, out = sys.argv[1], sys.argv[2]; R = []
    for f in sys.argv[3:]:
        R += [json.loads(l) for l in open(f)]
    G = defaultdict(list)
    for r in R:
        cand = r["config"].split("_")[1] if "_" in r["config"] else r["config"]
        G[(r.get("fase"), cand, maq(r["banco"]))].append(r)
    filas = []
    for (fase, c, m), F in sorted(G.items(), key=lambda kv: tuple(str(x) for x in kv[0])):
        V = [r for r in F if not r.get("excluido")]; ok = [r for r in V if r["success_label"]]
        sin = [r for r in V if not r.get("choque")]
        fila = dict(fase=fase, cand=c, maquina=m, n=len(V), excluidos=len(F) - len(V), exitos=len(ok),
                    choques=sum(1 for r in V if r.get("choque")),
                    h1_cruce=sum(1 for r in sin if baja(r.get("holgura_cruce"))),
                    h1_detras=sum(1 for r in sin if baja(r.get("holgura_detras"))),
                    h1_antes=sum(1 for r in sin if baja(r.get("holgura_antes"))),
                    h1_todo=sum(1 for r in sin if baja(r.get("minimum_clearance"))),
                    solape_cruce=sum(1 for r in V if r.get("holgura_cruce") == 0.0),
                    solape_fuera=sum(1 for r in V if r.get("holgura_detras") == 0.0 or r.get("holgura_antes") == 0.0),
                    exitos_h2_cruce=sum(1 for r in ok if (r.get("holgura_cruce") or 0) < 0.020),
                    cats=dict(sorted(Counter(str(r["failure_category"]) for r in V if not r["success_label"]).items())))
        filas.append(fila)
    # emparejado frente a v1 en la misma fase y máquina, por semilla
    idx = {(f["fase"], f["cand"], f["maquina"]): f for f in filas}
    for (fase, c, m), F in G.items():
        if c == "v1" or (fase, "v1", m) not in idx:
            continue
        base = {r["random_seed"]: r for r in G[(fase, "v1", m)] if not r.get("excluido")}
        g = p = n = 0
        for r in F:
            b = base.get(r["random_seed"])
            if r.get("excluido") or b is None:
                continue
            n += 1; g += r["success_label"] and not b["success_label"]; p += b["success_label"] and not r["success_label"]
        idx[(fase, c, m)]["vs_v1"] = dict(pares=n, gana=g, pierde=p, mcnemar_bilateral=round(binom_dos(g, p), 4))
    json.dump(dict(modo=modo, filas=filas), open(out, "w"), ensure_ascii=False, indent=1)
    print("modo %s" % modo)
    print("%-5s %-4s %-8s %4s %5s %4s | h<1: %5s %5s %5s %5s | solape c/f | éx<2cm(c) | cats | vs v1" % (
        "fase", "cand", "máquina", "n", "éxito", "choq", "cruce", "detrás", "antes", "todo"))
    for f in filas:
        v = f.get("vs_v1"); vs = "%d/%d p %.3f" % (v["gana"], v["pierde"], v["mcnemar_bilateral"]) if v else ""
        print("%-5s %-4s %-8s %4d %5d %4d | %10d %6d %5d %5d | %3d %3d | %3d | %s | %s" % (
            f["fase"], f["cand"], f["maquina"], f["n"], f["exitos"], f["choques"], f["h1_cruce"], f["h1_detras"], f["h1_antes"],
            f["h1_todo"], f["solape_cruce"], f["solape_fuera"], f["exitos_h2_cruce"],
            " ".join("%s:%d" % kv for kv in f["cats"].items()), vs))


if __name__ == "__main__":
    main()
