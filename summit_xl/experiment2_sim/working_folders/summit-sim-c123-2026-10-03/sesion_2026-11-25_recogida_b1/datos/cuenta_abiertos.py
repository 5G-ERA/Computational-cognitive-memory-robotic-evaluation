#!/usr/bin/env python3
"""Recuento de desenlaces de los ABIERTOS (D2-A, D2-B, D3) por partición, categoría y variable de posición pedida.
Se niega si algún registro es de D4 o si una ruta contiene reserva/sellad."""
import json, sys, collections
args = sys.argv[1:]
if any(v in a.lower() for a in args for v in ("reserva", "sellad", "d4")):
    sys.exit("no sobre D4")
R = []
for a in args:
    R += [json.loads(l) for l in open(a)]
assert all(r.get("particion") in ("D2-A", "D2-B", "D3") for r in R), "registro fuera de D2-A/D2-B/D3"
out = {}
for P in ("D2-A", "D2-B", "D3"):
    S = [r for r in R if r["particion"] == P]
    ex = [r for r in S if r.get("excluido")]; V = [r for r in S if not r.get("excluido")]
    o = dict(registros=len(S), excluidos=len(ex), excluidos_cat=dict(collections.Counter(str(r.get("failure_category")) for r in ex)),
             validos=len(V), exitos=sum(1 for r in V if r.get("success_label") is True),
             fracasos=sum(1 for r in V if r.get("success_label") is False),
             sin_etiqueta=sum(1 for r in V if r.get("success_label") not in (True, False)),
             categoria=dict(sorted(collections.Counter(str(r.get("failure_category")) for r in V if r.get("success_label") is False).items())),
             sin_holgura_exitos=sum(1 for r in V if r.get("success_label_sin_holgura") is True))
    for var, k in (("d", "d"), ("l", "l"), ("theta", "th")):
        c = collections.defaultdict(lambda: [0, 0])
        for r in V:
            v = (r.get("commanded_position_values") or {}).get(k)
            c[str(v)][0 if r.get("success_label") else 1] += 1
        o["por_" + var] = {x: dict(exito=a, fracaso=b) for x, (a, b) in sorted(c.items(), key=lambda z: float(z[0]) if z[0] != "None" else 9e9)}
    m = collections.defaultdict(lambda: [0, 0])
    for r in V:
        m[r.get("maquina")][0 if r.get("success_label") else 1] += 1
    o["por_maquina"] = {x: dict(exito=a, fracaso=b) for x, (a, b) in m.items()}
    out[P] = o
print(json.dumps(out, ensure_ascii=False, indent=1))
