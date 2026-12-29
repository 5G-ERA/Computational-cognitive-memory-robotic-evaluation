#!/usr/bin/env python3
"""Tabla de TODAS las celdas (corridas/*.jsonl), pasada 1 (23-nov, q*) y pasada 2 (24-nov, r*), con ajustes y objetivo.
  python3 resume2.py [--json]"""
import glob, json, os, sys, collections
B = os.path.expanduser("~/summit_sesiones/prep_20261124/banco/corridas")
filas = collections.OrderedDict()
for f in sorted(glob.glob(B + "/*.jsonl"), key=os.path.getmtime):
    for l in open(f):
        d = json.loads(l); filas.setdefault((d["celda"], d["inicio"]), []).append(d)
out = []
for (celda, ini), ds in filas.items():
    d0 = ds[0]; est = collections.Counter(d["estado"] for d in ds)
    hm = [d["holg_min"] for d in ds if d.get("holg_min") is not None]
    out.append(dict(celda=celda, controlador=d0.get("controlador", "teb"), ajustes=d0.get("ajustes", ""), objetivo=d0.get("objetivo", "B"),
                    mapa=os.path.basename(d0["mapa"]).replace(".yaml", ""), mundo=os.path.basename(d0["mundo"]).replace(".yaml", ""),
                    inflacion=d0["inflacion"], padding=d0["padding"], ruido=d0["ruido"], pose=d0["modo"], inicio=ini, pedido=d0["pedido"],
                    intentos=len(ds), plan_ok=sum(d["plan"] == "SUCCEEDED" for d in ds), cruza=sum(bool(d.get("cruza")) for d in ds),
                    pasa_el_plano=sum(bool(d.get("cruzo_alguna_vez")) for d in ds), estados=dict(est),
                    sp_max=[d.get("sp_max") for d in ds], holg_min=min(hm) if hm else None))
if "--json" in sys.argv:
    print(json.dumps(out, ensure_ascii=False, indent=1)); sys.exit()
print("| celda | controlador | ajuste | objetivo | mapa Nav2 / mundo | infl. | padding | láser | pose | sale desde | n | plan OK | CRUZA | cómo acaban | avance máx. sp (m) | holgura mín. (m) |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for o in out:
    print("| %s | %s | %s | %s | %s / %s | %.2f | %.2f | %s | %s | %s (%.3f, %.3f, %.0f°) | %d | %d | **%d** | %s | %s | %s |" % (
        o["celda"], o["controlador"], o["ajustes"].split("FollowPath.")[-1] or "—", o["objetivo"], o["mapa"], o["mundo"], o["inflacion"], o["padding"],
        o["ruido"], o["pose"], o["inicio"], o["pedido"][0], o["pedido"][1], o["pedido"][2], o["intentos"], o["plan_ok"], o["cruza"],
        ", ".join("%s %d" % kv for kv in o["estados"].items()), " / ".join("%+.2f" % v for v in o["sp_max"]), o["holg_min"]))
