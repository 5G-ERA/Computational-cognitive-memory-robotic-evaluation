#!/usr/bin/env python3
"""Tabla de la búsqueda del ajuste «teb» (24-nov-2026): un renglón por celda y pose de salida, y los totales.
  python3 resume.py [--json] [prefijo ...]      lee corridas/*.jsonl de esta carpeta
«CRUZÓ» = verdad del simulador: centro >= 0,40 m pasado el plano de la puerta al terminar y sin choque (celda.py).
Dónde chocó, por la posición del centro respecto al plano (sp) en el momento del choque: antes (sp < -0,40),
en el hueco (-0,40 <= sp <= +0,40: alguna parte del robot está en el marco) o después (sp > +0,40)."""
import collections, glob, json, os, sys
C = os.path.join(os.path.dirname(os.path.abspath(__file__)), "corridas")
arg = [a for a in sys.argv[1:] if not a.startswith("--")]
fs = sorted(glob.glob(os.path.join(C, "*.jsonl")), key=os.path.getmtime)
filas = []; total = 0
def donde(d):
    s = d.get("sp_fin", 0)
    return "antes" if s < -0.40 else ("después" if s > 0.40 else "en el hueco")
for f in fs:
    nombre = os.path.basename(f)[:-6]
    if arg and not any(nombre.startswith(a) for a in arg):
        continue
    por = collections.OrderedDict()
    for l in open(f):
        d = json.loads(l); por.setdefault(d["inicio"], []).append(d)
    for ini, ds in por.items():
        total += len(ds); m = ds[0]
        est = collections.Counter(d["estado"] for d in ds)
        ch = collections.Counter(donde(d) for d in ds if d["estado"] == "CHOQUE")
        filas.append(dict(celda=nombre, mapa=m.get("mapa"), mundo=m.get("mundo"), infl=m.get("inflacion"), pad=m.get("padding"), ajustes=m.get("ajustes") or "—",
                          objetivo=m.get("objetivo"), inicio=ini, pedido=m.get("pedido"), n=len(ds), plan_ok=sum(d["plan"] == "SUCCEEDED" for d in ds),
                          cruza=sum(bool(d["cruza"]) for d in ds), llega=sum(d["estado"] == "SUCCEEDED" for d in ds),
                          estados=dict(est), choque_donde=dict(ch), sp_fin=[d.get("sp_fin") for d in ds], sp_max=[d.get("sp_max") for d in ds],
                          recup=[d.get("recuperaciones") for d in ds], t_s=[d.get("t_s") for d in ds]))
if "--json" in sys.argv:
    print(json.dumps(filas, ensure_ascii=False, indent=1)); sys.exit()
print("| celda | mapa Nav2 | infl. | pad | ajustes | sale desde | n | plan OK | CRUZA | llega a B | cómo acaban | choque dónde | sp fin (m) | recup. | t (s) |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for r in filas:
    print("| %s | %s | %s | %s | %s | %s (%s) | %d | %d | **%d** | %d | %s | %s | %s | %s | %s |" % (
        r["celda"], r["mapa"], r["infl"], r["pad"], r["ajustes"].replace("controller_server.ros__parameters.", "cs.").replace("local_costmap.local_costmap.ros__parameters.", "lc.").replace("global_costmap.global_costmap.ros__parameters.", "gc."),
        r["inicio"], ", ".join("%g" % v for v in r["pedido"]), r["n"], r["plan_ok"], r["cruza"], r["llega"],
        ", ".join("%s %d" % kv for kv in r["estados"].items()), ", ".join("%s %d" % kv for kv in r["choque_donde"].items()) or "—",
        " / ".join("%+.2f" % v for v in r["sp_fin"]), "/".join(str(v) for v in r["recup"]), "/".join("%.0f" % v for v in r["t_s"])))
print("\nTOTAL intentos: %d" % total)
