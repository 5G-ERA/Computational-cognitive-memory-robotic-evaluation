#!/usr/bin/env python3
"""Totales del banco «alt» (24-nov-2026) por AJUSTE (varias celdas con el mismo ajuste se suman) y, para los dos
candidatos, por pose de salida y por desplazamiento lateral.   python3 totales_alt.py > corridas/TOTALES_alt.md"""
import collections, glob, json, os, statistics as st
C = os.path.join(os.path.dirname(os.path.abspath(__file__)), "corridas")
ARBOL = {"": "nominal (con recuperaciones)", "navigate_w_replanning_only_if_goal_is_updated.xml": "un plan, sin recuperaciones",
         "navigate_w_replanning_time.xml": "replanifica a 1 Hz, sin recuperaciones"}
NOMBRE = {("dwbfp", "robot", 1.5, ""): "N · sólo cambia el controlador", ("rpp", "robot", 1.5, ""): "R · RPP, lo demás nominal",
          ("dwbfp", "vano", 1.5, ""): "C1", ("dwbfp", "vano", 1.5, "navigate_w_replanning_time.xml"): "C2",
          ("dwbfp", "robot", 1.5, "navigate_w_replanning_time.xml"): "C3", ("dwbfp", "robot", 0.25, ""): "D1",
          ("dwbfp", "robot", 0.25, "navigate_w_replanning_time.xml"): "D3",
          ("dwbfp", "robot", 0.25, "navigate_w_replanning_only_if_goal_is_updated.xml"): "**E**",
          ("dwbfp", "vano", 1.5, "navigate_w_replanning_only_if_goal_is_updated.xml"): "**E′**",
          ("rpp", "robot", 0.25, "navigate_w_replanning_only_if_goal_is_updated.xml"): "R2 · RPP en el ajuste E"}
CTRL = {"dwbfp": "DWB + ObstacleFootprint", "rpp": "RPP con detección de colisión", "dwb": "DWB + BaseObstacle"}
MAPA = {"robot": "del robot (puerta 0,64 m)", "vano": "corregido (puerta a la cinta)"}
rs = []
for f in sorted(glob.glob(os.path.join(C, "*.jsonl")), key=os.path.getmtime):
    for l in open(f):
        if l.strip():
            r = json.loads(l); bt = r.get("ajustes", "").split("/")[-1] if "bt_xml" in r.get("ajustes", "") else ""
            r["arbol"] = bt; r["clave"] = (r["controlador"], r["mapa"], r["inflacion"], bt); rs.append(r)


def donde(r):
    s = r["sp_fin"]; return "antes" if s < -0.45 else ("en el hueco" if s <= 0.45 else "después")


def fila(v):
    n = len(v); cr = sum(bool(r["cruza"]) for r in v); ll = sum(r["estado"] == "SUCCEEDED" and r["dist_a_B"] <= 0.35 for r in v)
    ab_antes = sum(r["estado"] == "ABORTED" and not r["cruza"] for r in v); ab_desp = sum(r["estado"] == "ABORTED" and bool(r["cruza"]) for r in v)
    ch = collections.Counter(donde(r) for r in v if r["estado"] == "CHOQUE"); otros = sum(r["estado"] not in ("ABORTED", "SUCCEEDED", "CHOQUE") for r in v)
    return dict(n=n, plan=sum(r["plan"] == "SUCCEEDED" for r in v), cruza=cr, llego=ll, ab_antes=ab_antes, ab_desp=ab_desp,
                choques=sum(ch.values()), ch=", ".join("%d %s" % (k2, k1) for k1, k2 in ch.items()) or "—", otros=otros,
                recup="%d (%d–%d)" % (st.median(r["recuperaciones"] for r in v), min(r["recuperaciones"] for r in v), max(r["recuperaciones"] for r in v)),
                t="%.0f (%.0f–%.0f)" % (st.median(r["t_s"] for r in v), min(r["t_s"] for r in v), max(r["t_s"] for r in v)))


print("Total de intentos (NavigateToPose): %d\n" % len(rs))
print("### Por ajuste\n")
print("| ajuste | controlador | mapa de Nav2 | inflación | padding | árbol de comportamiento | celdas | intentos | 1.er plan OK | CRUZA | llega a B | ABORTED sin cruzar (parado) | ABORTED ya cruzado | CHOQUE (dónde) | recuperaciones, mediana (mín–máx) | duración s, mediana (mín–máx) |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
grupos = collections.OrderedDict()
for r in rs:
    grupos.setdefault(r["clave"], []).append(r)
for k, v in grupos.items():
    x = fila(v); celdas = ", ".join(sorted({r["celda"].split("_")[0] for r in v}))
    print("| %s | %s | %s | %.2f | %.2f | %s | %s | %d | %d | **%d** (%.0f %%) | %d | %d | %d | %s | %s | %s |" % (
        NOMBRE.get(k, "?"), CTRL[k[0]], MAPA[k[1]], k[2], v[0]["padding"], ARBOL[k[3]], celdas, x["n"], x["plan"], x["cruza"], 100.0 * x["cruza"] / x["n"],
        x["llego"], x["ab_antes"], x["ab_desp"], ("%d: " % x["choques"] + x["ch"]) if x["choques"] else "0", x["recup"], x["t"]))
for clave, titulo in ((("dwbfp", "robot", 0.25, "navigate_w_replanning_only_if_goal_is_updated.xml"), "E"),
                      (("dwbfp", "vano", 1.5, "navigate_w_replanning_only_if_goal_is_updated.xml"), "E′")):
    v = grupos.get(clave, [])
    if not v:
        continue
    print("\n### Ajuste %s por pose de salida\n" % titulo)
    print("| sale desde | x, y, rumbo | lateral respecto al eje del hueco | intentos | CRUZA | llega a B | ABORTED sin cruzar | ABORTED ya cruzado | CHOQUE (dónde) | sp final de cada intento (m) |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    por = collections.OrderedDict()
    for r in v:
        por.setdefault(r["inicio"], []).append(r)
    for ini, w in por.items():
        x = fila(w); p = w[0]["pedido"]
        print("| %s | %.3f, %.3f, %.0f° | %+.0f cm | %d | **%d** | %d | %d | %d | %s | %s |" % (ini, p[0], p[1], p[2], 100 * (p[0] - 1.7375), x["n"], x["cruza"], x["llego"],
              x["ab_antes"], x["ab_desp"], ("%d: " % x["choques"] + x["ch"]) if x["choques"] else "0", " / ".join("%+.2f" % r["sp_fin"] for r in w)))
    print("\n| lateral de salida | intentos | CRUZA | pasa la puerta (cruza o choca después) | ABORTED sin cruzar | CHOQUE después |")
    print("|---|---|---|---|---|---|")
    lat = collections.OrderedDict()
    for r in sorted(v, key=lambda r: r["pedido"][0]):
        lat.setdefault(round(100 * (r["pedido"][0] - 1.7375)), []).append(r)
    for L, w in lat.items():
        x = fila(w); pasa = sum(r["sp_max"] >= 0.40 for r in w)
        print("| %+d cm%s | %d | **%d** | %d | %d | %d |" % (L, " (pose del guion)" if L == 9 else "", x["n"], x["cruza"], pasa, x["ab_antes"], sum(r["estado"] == "CHOQUE" and r["sp_fin"] > 0.45 for r in w)))
    g = [r for r in v if r["inicio"] == "guion"]; rej = [r for r in v if r["inicio"] != "guion"]
    print("\nPose del guion: cruza %d de %d · rejilla: cruza %d de %d · total: %d de %d (%.0f %%)" % (
        sum(bool(r["cruza"]) for r in g), len(g), sum(bool(r["cruza"]) for r in rej), len(rej), sum(bool(r["cruza"]) for r in v), len(v), 100.0 * sum(bool(r["cruza"]) for r in v) / len(v)))
