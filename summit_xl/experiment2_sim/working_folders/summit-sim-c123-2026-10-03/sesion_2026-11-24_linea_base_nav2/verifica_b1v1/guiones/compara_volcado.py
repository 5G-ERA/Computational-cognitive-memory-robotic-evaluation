#!/usr/bin/env python3
"""verifica-b1v1: compara clave a clave el fichero canónico (sha 2dd3…) con el volcado vivo de ros2 param dump."""
import glob, os, sys, yaml
canon = yaml.safe_load(open(sys.argv[1])); d = sys.argv[2]


def plano(x, pre=""):
    out = {}
    if isinstance(x, dict):
        for k, v in x.items():
            out.update(plano(v, pre + str(k) + "."))
    else:
        out[pre[:-1]] = x
    return out


def igual(a, b):
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool) and not isinstance(b, bool):
        return abs(float(a) - float(b)) < 1e-9
    return a == b


tot = dif = falta = 0
for f in sorted(glob.glob(d + "/_robot_*.yaml")):
    viv = yaml.safe_load(open(f)); nodo_viv = list(viv)[0]
    corto = nodo_viv.split("/")[-1]
    c = canon.get(corto, {}).get("ros__parameters")
    if c is None and corto in ("global_costmap", "local_costmap"):
        c = canon.get(corto, {}).get(corto, {}).get("ros__parameters")
    if c is None:
        print("sin bloque en el canónico:", nodo_viv); continue
    pc, pv = plano(c), plano(viv[nodo_viv]["ros__parameters"])
    n = d_ = m = 0
    for k, v in pc.items():
        n += 1
        if k not in pv:
            m += 1; print("  %s: %s no está vivo (canon=%r)" % (corto, k, v))
        elif not igual(v, pv[k]):
            if corto == "map_server" and k == "yaml_filename":
                continue
            d_ += 1; print("  %s: %s canon=%r vivo=%r" % (corto, k, v, pv[k]))
    tot += n; dif += d_; falta += m
    print("%s: %d claves del canónico · %d distintas · %d no vivas" % (nodo_viv, n, d_, m))
print("TOTAL: %d claves · %d distintas · %d no vivas" % (tot, dif, falta))
