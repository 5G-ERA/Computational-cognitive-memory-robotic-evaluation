#!/usr/bin/env python3
"""Tabla de resultados de las celdas (corridas/*.jsonl). 23-nov-2026.  python3 resume.py [--json]"""
import glob, json, os, sys, collections
B = os.path.expanduser("~/summit_sesiones/prep_20261124/banco/corridas")
filas = collections.OrderedDict()
for f in sorted(glob.glob(B + "/*.jsonl"), key=os.path.getmtime):
    for l in open(f):
        d = json.loads(l); k = (d["celda"], d["inicio"]); filas.setdefault(k, []).append(d)
out = []
for (celda, ini), ds in filas.items():
    d0 = ds[0]; n = len(ds); est = collections.Counter(d["estado"] for d in ds)
    hm = [d["holg_min"] for d in ds if d.get("holg_min") is not None]; hv = [d["holg_min_vano"] for d in ds if d.get("holg_min_vano") is not None]
    out.append(dict(celda=celda, mapa=d0["mapa"], mundo=d0["mundo"], inflacion=d0["inflacion"], padding=d0["padding"], ruido=d0["ruido"],
                    pose=d0["modo"], controlador=d0.get("controlador", "teb"), inicio=ini, pedido=d0["pedido"], intentos=n,
                    plan_ok=sum(d["plan"] == "SUCCEEDED" for d in ds), cruza=sum(bool(d.get("cruza")) for d in ds),
                    llega_B=sum(d["estado"] == "SUCCEEDED" for d in ds), estados=dict(est),
                    sp_max=[d.get("sp_max") for d in ds], holg_min=min(hm) if hm else None, holg_min_vano=min(hv) if hv else None,
                    err_tf_vano=max([d.get("err_tf_vano", 0) or 0 for d in ds]), t=[d.get("t_s") for d in ds]))
if "--json" in sys.argv:
    print(json.dumps(out, ensure_ascii=False, indent=1)); sys.exit()
print("| celda | controlador | mapa de Nav2 | inflación | padding | láser | pose | sale desde (x, y, yaw) | intentos | plan OK | CRUZA | llega a B | cómo acaban | avance máx. (sp, m) | holgura mín. (m) | holgura mín. en el vano (m) |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for o in out:
    print("| %s | %s | %s | %.2f | %.3f | %s | %s | %s (%.3f, %.3f, %.1f°) | %d | %d | **%d** | %d | %s | %s | %s | %s |" % (
        o["celda"], o["controlador"], os.path.basename(o["mapa"]), o["inflacion"], o["padding"], o["ruido"], o["pose"], o["inicio"], o["pedido"][0], o["pedido"][1], o["pedido"][2],
        o["intentos"], o["plan_ok"], o["cruza"], o["llega_B"], ", ".join("%s %d" % kv for kv in o["estados"].items()),
        " / ".join("%+.2f" % v for v in o["sp_max"]), o["holg_min"], o["holg_min_vano"]))
