#!/usr/bin/env python3
"""Resumen del banco «alt» (24-nov-2026): una fila por celda y pose de salida, y el total de intentos.
  python3 resume_alt.py [--md] [--json F] [celda ...]     (sin celdas: todas las de corridas/, por orden de hora)
Por intento se clasifica:
  CRUZÓ      centro >= 0,40 m pasado el plano de la puerta al terminar y sin choque (verdad del simulador)
  choque     «antes» (centro a más de 0,45 m antes del plano), «hueco» (a menos de 0,45 m del plano) o «después»
  llegó a B  Nav2 SUCCEEDED y a menos de 0,35 m del objetivo
"""
import glob, json, os, sys, collections
C = os.path.join(os.path.dirname(os.path.abspath(__file__)), "corridas")
args = [a for a in sys.argv[1:] if not a.startswith("--")]
md = "--md" in sys.argv
fj = None
if "--json" in sys.argv:
    fj = sys.argv[sys.argv.index("--json") + 1]; args = [a for a in args if a != fj]
fs = [os.path.join(C, a + ".jsonl") for a in args] if args else sorted(glob.glob(os.path.join(C, "*.jsonl")), key=os.path.getmtime)


def donde(r):
    s = r.get("sp_fin", 0.0)
    return "antes" if s < -0.45 else ("hueco" if s <= 0.45 else "después")


filas = []; total = 0
for f in fs:
    rs = [json.loads(l) for l in open(f) if l.strip()]
    por = collections.OrderedDict()
    for r in rs:
        por.setdefault(r["inicio"], []).append(r)
    for ini, v in por.items():
        total += len(v)
        est = collections.Counter(r["estado"] for r in v)
        ch = collections.Counter(donde(r) for r in v if r["estado"] == "CHOQUE")
        fila = dict(celda=v[0]["celda"], controlador=v[0].get("controlador"), mapa=v[0].get("mapa"), inflacion=v[0].get("inflacion"),
                    factor=v[0].get("factor"), padding=v[0].get("padding"), ajustes=v[0].get("ajustes", ""), objetivo=v[0].get("objetivo", "B"),
                    modo=v[0].get("modo"), ruido=v[0].get("ruido"), inicio=ini, pedido=v[0]["pedido"], n=len(v),
                    plan_ok=sum(r["plan"] == "SUCCEEDED" for r in v), cruza=sum(bool(r.get("cruza")) for r in v),
                    llego=sum(r["estado"] == "SUCCEEDED" and r.get("dist_a_B", 9) <= 0.35 for r in v),
                    estados=dict(est), choques=dict(ch), sp_fin=[r.get("sp_fin") for r in v], sp_max=[r.get("sp_max") for r in v],
                    recup=[r.get("recuperaciones") for r in v], t_s=[r.get("t_s") for r in v],
                    holg_min=min([r["holg_min"] for r in v if r.get("holg_min") is not None] or [None], default=None))
        filas.append(fila)
if fj:
    json.dump(filas, open(fj, "w"), ensure_ascii=False, indent=1)
if md:
    print("| celda | controlador | ajustes | mapa Nav2 | infl. | factor | padding | sale desde | n | plan OK | CRUZA | llegó a B | cómo acaban | choques (dónde) | sp final (m) | recuperaciones | duración (s) |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for x in filas:
    est = ", ".join("%s %d" % kv for kv in x["estados"].items()); ch = ", ".join("%s %d" % kv for kv in x["choques"].items()) or "—"
    sal = "%s (%.3f, %.3f, %.0f°)" % (x["inicio"], *x["pedido"])
    if md:
        print("| %s | %s | %s | %s | %.2f | %.1f | %.2f | %s | %d | %d | **%d** | %d | %s | %s | %s | %s | %s |" % (
            x["celda"], x["controlador"], x["ajustes"] or "—", x["mapa"], x["inflacion"], x["factor"] or 4.0, x["padding"], sal, x["n"], x["plan_ok"],
            x["cruza"], x["llego"], est, ch, " / ".join("%+.2f" % s for s in x["sp_fin"]), " / ".join(str(s) for s in x["recup"]),
            " / ".join("%.0f" % s for s in x["t_s"])))
    else:
        print("%-26s %-6s %-5s i%.2f f%.1f p%.2f %-34s n%2d plan %2d CRUZA %2d llegó %2d · %s · choques: %s · sp_fin %s · recup %s · t %s%s" % (
            x["celda"], x["controlador"], x["mapa"], x["inflacion"], x["factor"] or 4.0, x["padding"], sal, x["n"], x["plan_ok"], x["cruza"], x["llego"], est, ch,
            "/".join("%+.2f" % s for s in x["sp_fin"]), "/".join(str(s) for s in x["recup"]), "/".join("%.0f" % s for s in x["t_s"]),
            (" · " + x["ajustes"]) if x["ajustes"] else ""))
print("\nTOTAL de intentos: %d" % total)
