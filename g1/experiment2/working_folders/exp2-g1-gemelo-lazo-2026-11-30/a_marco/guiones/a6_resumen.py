#!/usr/bin/env python3
"""A6 · Recuentos Cross / Target / Abort por grupo, sentido, lectura y variante de incertidumbre; motivos; y dónde cae cada
posición objetivo · 30-nov-2026 (2ª pasada). Lee salidas/a6_parte_*.jsonl. Sin modelo.

De cada posición objetivo: (d, l, θ) pedida → punto del mapa con marco_g1.de_puerta y el marco que toque (el del caso y su
sentido) → distancia del CENTRO del robot a la caja más cercana de lab.world (sólo una distancia: aquí no hay huella).
Uso: /usr/bin/python3 -I a6_resumen.py
"""
import collections, hashlib, json, math, os, re, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun_a as K

D = K.lee_jsonl(K.SAL + "/a6_parte_B1_C2_C3.jsonl") + K.lee_jsonl(K.SAL + "/a6_parte_C25.jsonl")
MGJ = K.A + "/marco_gemelo.json"; SHA_MG = hashlib.sha256(open(MGJ, "rb").read()).hexdigest()
cas = json.load(open(K.A + "/rehecho/salidas/a2_casado.json"))["casado"]["variantes"]["mapa_junio_2.0"]
Fj = (cas["origen"][0], cas["origen"][1], cas["eje_deg"])
Fjb = (Fj[0] + 0.10 * math.cos(math.radians(Fj[2])), Fj[1] + 0.10 * math.sin(math.radians(Fj[2])), K.env(Fj[2] - 180.0))
MARCOS = {"aprobado": {s: K.MG.marco(s) for s in ("AB", "BA")}, "gemelo": {s: K.MG.marco(s, ruta=MGJ, sha=SHA_MG) for s in ("AB", "BA")},
          "junio": {"AB": K.MG.Marco(Fj[0], Fj[1], Fj[2], "junio AB"), "BA": K.MG.Marco(Fjb[0], Fjb[1], Fjb[2], "junio BA")}}
cajas, _, _ = K.lee_cajas()
POL = ("B1", "C2", "C2.5", "C3"); VAR = ("ausente", "baja", "media", "alta", "ceros"); GR = ("real_aprobado", "gemelo_propio", "gemelo_en_aprobado", "real_si_junio")


def motivo_corto(m):
    """Agrupa motivos quitando los números (p, holgura, sigmas) para poder contarlos."""
    m = re.sub(r"p=[0-9.]+", "p=…", m); m = re.sub(r"\([0-9.]+ m\)", "(… m)", m); m = re.sub(r"σpos [0-9.]+ m, σθ [0-9.]+°", "σ…", m)
    return m


out = dict(hecho=K.ahora(), guion="a6_resumen.py", decisiones=len(D), recuentos={}, motivos={}, objetivos=[], c25_p={})
T = ["A6 · qué deciden las políticas, sin modelo · " + out["hecho"], "Cross / Target / Abort. Variantes de incertidumbre: " + " · ".join(VAR), ""]
for g in GR:
    for s, lec in (("AB", "sitio"), ("BA", "espejo"), ("BA", "sitio")):
        F = [d for d in D if d["grupo"] == g and d["sentido"] == s and d["lectura"] == lec]
        n = len(set(d["nombre"] for d in F))
        if not n:
            continue
        T.append("== %s · %s%s · n = %d" % (g, s, "" if s == "AB" else " (holgura: %s)" % lec, n))
        for p in POL:
            fila = []
            for v in VAR:
                X = [d for d in F if d["politica"] == p and d["incertidumbre"] == v]
                c = collections.Counter(d["accion"] for d in X)
                out["recuentos"]["%s|%s|%s|%s|%s" % (g, s, lec, p, v)] = dict(Cross=c.get("Cross", 0), Target=c.get("Target", 0), Abort=c.get("Abort", 0))
                fila.append("%d/%d/%d" % (c.get("Cross", 0), c.get("Target", 0), c.get("Abort", 0)))
            T.append("   %-5s %s" % (p, "  ".join("%-8s" % x for x in fila)))
            M = collections.Counter((d["incertidumbre"] if d["incertidumbre"] == "ausente" else "con dato", d["accion"], motivo_corto(d["motivo"])) for d in F if d["politica"] == p)
            for (v, acc, m), k in sorted(M.items(), key=lambda t: (t[0][0], -t[1])):
                out["motivos"].setdefault("%s|%s|%s|%s" % (g, s, lec, p), []).append(dict(incertidumbre=v, accion=acc, motivo=m, veces=k))
        T.append("")

# motivos por política (todos los grupos), para el informe
T.append("MOTIVOS (todas las variantes con dato; entre paréntesis, veces)")
for g in GR:
    for p in POL:
        M = collections.Counter((d["sentido"] + ("" if d["sentido"] == "AB" else "·" + d["lectura"]), d["accion"], motivo_corto(d["motivo"]))
                                for d in D if d["grupo"] == g and d["politica"] == p and d["incertidumbre"] != "ausente")
        for (s, acc, m), k in sorted(M.items()):
            T.append("   %-19s %-5s %-9s %-6s %s (%d)" % (g, p, s, acc, m, k))
M = collections.Counter((d["politica"], d["accion"], motivo_corto(d["motivo"])) for d in D if d["incertidumbre"] == "ausente")
T.append("   con la incertidumbre AUSENTE: " + "; ".join("%s %s «%s» (%d)" % (p, a, m, k) for (p, a, m), k in sorted(M.items())))
T.append("")

# posiciones objetivo
T.append("POSICIONES OBJETIVO (toda decisión que trae una: Target, o Abort porque la posición no es válida)")
vistos = collections.OrderedDict()
for d in D:
    if d.get("objetivo") is None:
        continue
    k = (d["politica"], tuple(d["objetivo"]), d["marco"], d["sentido"])
    vistos.setdefault(k, dict(n=0, acciones=collections.Counter(), d=d))
    vistos[k]["n"] += 1; vistos[k]["acciones"][d["accion"]] += 1
for (p, obj, marco, s), v in vistos.items():
    M = MARCOS[marco][s]; x, y, yaw = M.de_puerta(*obj); dist, caja = K.caja_mas_cercana(x, y, cajas)
    dd = v["d"]
    fila = dict(politica=p, objetivo=list(obj), marco=marco, sentido=s, en_el_mapa=[round(x, 3), round(y, 3), round(yaw, 1)],
                colocable=dd.get("objetivo_colocable"), holgura_summit_en_el_objetivo=dd.get("objetivo_holgura"), dentro_rango=dd.get("objetivo_dentro_rango"),
                a_la_caja_mas_cercana_de_lab_world_m=round(dist, 3), caja=caja["nombre"], veces=v["n"], acciones=dict(v["acciones"]))
    out["objetivos"].append(fila)
    T.append("   %-4s (%.2f; %+.2f; %+.1f°) marco %-8s %s → mapa (%+.3f; %+.3f) yaw %+.1f° · colocable %s · holgura Summit %s · centro a %.3f m de %s · %d veces %s" % (
        p, obj[0], obj[1], obj[2], marco, s, x, y, yaw, dd.get("objetivo_colocable"), dd.get("objetivo_holgura"), dist, caja["nombre"], v["n"], dict(v["acciones"])))
T.append("")

# C2.5: p por grupo
T.append("C2.5: p (umbral %s) por grupo y sentido, variantes con dato [mín · mediana · máx]" % next(d["umbral"] for d in D if d["politica"] == "C2.5"))
import statistics as st
for g in GR:
    for s, lec in (("AB", "sitio"), ("BA", "espejo"), ("BA", "sitio")):
        P = [d["p"] for d in D if d["grupo"] == g and d["sentido"] == s and d["lectura"] == lec and d["politica"] == "C2.5" and d["p"] is not None]
        if P:
            out["c25_p"]["%s|%s|%s" % (g, s, lec)] = [min(P), st.median(P), max(P)]
            T.append("   %-19s %s %-6s %.3f · %.3f · %.3f (n = %d)" % (g, s, lec, min(P), st.median(P), max(P), len(P)))
K.guarda("a6_resumen.json", out)
open(K.SAL + "/a6_resumen.txt", "w", encoding="utf-8").write("\n".join(T) + "\n")
print("\n".join(T))
