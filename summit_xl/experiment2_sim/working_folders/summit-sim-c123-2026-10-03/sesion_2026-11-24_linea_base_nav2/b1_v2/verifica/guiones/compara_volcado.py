#!/usr/bin/env python3
"""Revisor (24-nov-2026): compara el volcado en vivo (ros2 param dump de cada nodo de /robot) con el yaml del candidato.
  python3 compara_volcado.py A1.yaml DIR_VOLCADO [DIR_VOLCADO ...] > informe.json
Para cada hoja del yaml: valor vivo igual / distinto / ausente. Además lista los parámetros vivos que el yaml no fija
(valores por defecto de Nav2), por nodo.
"""
import json, sys, os, yaml


def plano(d, pre=""):
    out = {}
    for k, v in d.items():
        kk = pre + str(k)
        if isinstance(v, dict):
            out.update(plano(v, kk + "."))
        else:
            out[kk] = v
    return out


def nodos_yaml(Y):
    N = {}
    for k, v in Y.items():
        if "ros__parameters" in v:
            N[k] = plano(v["ros__parameters"])
        else:
            for k2, v2 in v.items():
                N["%s_%s" % (k, k2)] = plano(v2["ros__parameters"])
    return N


def igual(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(float(a) - float(b)) < 1e-9
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(igual(x, y) for x, y in zip(a, b))
    return a == b


def main():
    Y = nodos_yaml(yaml.safe_load(open(sys.argv[1]))); rep = {}
    for d in sys.argv[2:]:
        r = dict(distintos=[], ausentes=[], iguales=0, no_fijados={})
        for nodo, P in Y.items():
            f = os.path.join(d, nodo + ".yaml")
            if not os.path.exists(f):
                r["ausentes"].append("NODO " + nodo); continue
            L = yaml.safe_load(open(f)); L = plano(list(L.values())[0]["ros__parameters"])
            for k, v in P.items():
                if k not in L:
                    r["ausentes"].append("%s.%s" % (nodo, k))
                elif not igual(v, L[k]):
                    r["distintos"].append(dict(p="%s.%s" % (nodo, k), yaml=v, vivo=L[k]))
                else:
                    r["iguales"] += 1
            r["no_fijados"][nodo] = {k: v for k, v in L.items() if k not in P}
        rep[d] = r
    json.dump(rep, sys.stdout, indent=1, ensure_ascii=False, default=str)


if __name__ == "__main__":
    main()
