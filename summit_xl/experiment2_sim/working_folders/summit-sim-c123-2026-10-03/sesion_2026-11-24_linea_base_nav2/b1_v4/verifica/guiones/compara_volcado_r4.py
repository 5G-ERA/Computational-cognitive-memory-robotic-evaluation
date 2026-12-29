#!/usr/bin/env python3
"""Revisor B1 v4 · compara cada parámetro del yaml del candidato con el volcado vivo de su nodo (ros2 param dump).
  python3 compara_volcado_r4.py A1.yaml DIR_VOLCADO"""
import sys, os, yaml
P = yaml.safe_load(open(sys.argv[1])); D = sys.argv[2]
def aplana(d, p=""):
    for k, v in d.items():
        if isinstance(v, dict): yield from aplana(v, p + k + ".")
        else: yield p + k, v
n = dif = falta = 0
for nodo, cont in P.items():
    if not isinstance(cont, dict) or "ros__parameters" not in cont: continue
    f = os.path.join(D, nodo.replace("/", "_") + ".yaml")
    if not os.path.exists(f):
        alt = [x for x in os.listdir(D) if x.endswith(nodo + ".yaml")]
        if not alt: print("sin volcado:", nodo); continue
        f = os.path.join(D, alt[0])
    V = yaml.safe_load(open(f)); V = list(V.values())[0]["ros__parameters"]
    viv = dict(aplana(V))
    for k, v in aplana(cont["ros__parameters"]):
        n += 1
        if k not in viv: falta += 1; print("FALTA vivo", nodo, k); continue
        w = viv[k]
        if k == "use_sim_time": continue
        eq = (float(v) == float(w)) if isinstance(v, (int, float)) and isinstance(w, (int, float)) and not isinstance(v, bool) else v == w
        if not eq: dif += 1; print("DISTINTO", nodo, k, "yaml", v, "vivo", w)
print("comparados %d · distintos %d · sin valor vivo %d (use_sim_time no se compara: corre_v2 lo fija por fuera)" % (n, dif, falta))
