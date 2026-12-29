#!/usr/bin/env python3
"""Junta las dos partes de decisiones en salidas/decisiones_g1.jsonl y cuenta. Escribe salidas/resumen.json. Sólo lee lo de esta carpeta."""
import json, re, statistics, sys
from collections import Counter, defaultdict
sys.dont_write_bytecode = True
import g1_cortes as GC

SAL = GC.AQUI + "/salidas"
POLS = ("B1", "C2", "C2.5", "C3")
# [C] RUNTIME_LISTO.md, líneas 56–57: posición que pide la C3 y ventana desde la que acepta cruzar (medidas en seco, ronda 24b)
C3_OBJ = (0.78, 0.10, -11.0)
C3_VENT = dict(d=(0.750, None), l=(0.075, 0.125), th=(-13.5, -8.5))
# [C] real/adaptacion/PROMPTS_ADAPTACION.md, líneas 61–62 (C3-A): límites de la transformación
LIM = dict(d=0.20, l=0.10, th=10.0, escala=(0.60, 1.20), giro=10.0)
ENV = dict(d=(0.45, 1.20), l=(-0.18, 0.18), th=(-18.0, 18.0))          # [C] real/adaptacion/adaptacion.py:45 (ilustrativo §6.4)


def mmm(v):
    return [round(min(v), 4), round(statistics.median(v), 4), round(max(v), 4)] if v else None


def sin_num(m):
    return re.sub(r"p=\d+\.\d+", "p=…", m or "")


def cuenta(F):
    c = Counter(x["accion"] for x in F)
    return dict(n=len(F), cross=c.get("Cross", 0), target=c.get("Target", 0), abort=c.get("Abort", 0),
                motivos=dict(Counter("%s · %s" % (x["accion"], sin_num(x["motivo"])) for x in F)),
                objetivos=dict(Counter(json.dumps(x["objetivo"]) for x in F if x["objetivo"] is not None)))


def main():
    D = []
    for parte in ("parte_B1_C2_C3.jsonl", "parte_C25.jsonl"):
        D += [json.loads(l) for l in open(SAL + "/" + parte) if l.strip()]
    orden = {p: i for i, p in enumerate(POLS)}
    D.sort(key=lambda x: (x["opcion"], x["relleno"], x.get("origen_eje_m", 0), x.get("origen_lado_m", 0), orden[x["politica"]], x["nombre"]))
    with open(SAL + "/decisiones_g1.jsonl", "w") as fo:
        for x in D:
            fo.write(json.dumps(x, ensure_ascii=False) + "\n")
    E = [json.loads(l) for l in open(SAL + "/estados_g1.jsonl") if l.strip()]
    G = defaultdict(list)
    for x in D:
        G[(x["opcion"], x["relleno"], x.get("origen_eje_m"), x.get("origen_lado_m"), x["politica"])].append(x)
    R = dict(n_decisiones=len(D), umbral_c25=next(x["umbral"] for x in D if x["politica"] == "C2.5"))

    print("=== (3) TAL CUAL (lo que el G1 no da, a None)")
    R["tal_cual"] = {}
    for p in POLS:
        R["tal_cual"][p] = c = cuenta(G[("tal_cual", "None", None, None, p)])
        print("  %-5s Cross %2d Target %2d Abort %2d | %s" % (p, c["cross"], c["target"], c["abort"], c["motivos"]))
    for op, rl in (("inf_sin_guardas_con_None", "None"), ("inf_falta_solo_la_holgura", "cov media"),
                   ("inf_campos_del_corte", "cov = 0 (pose_cov) + clearL_m/clearR_m")):
        print("=== informativa: %s [%s]" % (op, rl)); R[op] = {}
        for p in POLS:
            R[op][p] = c = cuenta(G[(op, rl, None, None, p)])
            print("  %-5s Cross %2d Target %2d Abort %2d | %s | %s" % (p, c["cross"], c["target"], c["abort"], c["motivos"], c["objetivos"]))
            if op == "inf_campos_del_corte" and c["cross"]:
                print("        Cross en:", [(x["nombre"], x["sentido"]) for x in G[(op, rl, None, None, p)] if x["accion"] == "Cross"])

    print("=== (4) SÓLO LA POSE, 3 × 3 rellenos")
    R["solo_pose"] = {}; R["depende_del_relleno"] = {}
    RL = ["cov %s + holgura %s" % (a, b) for a in ("baja", "media", "alta") for b in ("baja", "media", "alta")]
    for p in POLS:
        R["solo_pose"][p] = {}
        por_corte = defaultdict(set); pp = defaultdict(list)
        for rl in RL:
            F = G[("solo_pose", rl, None, None, p)]
            R["solo_pose"][p][rl] = c = cuenta(F)
            for s in ("AB", "BA"):
                c["por_sentido_" + s] = {k: v for k, v in cuenta([x for x in F if x["sentido"] == s]).items() if k in ("n", "cross", "target", "abort")}
            c["dentro_rango"] = sum(x["dentro_rango"] for x in F)
            if p == "C2.5":
                c["p"] = mmm([x["p"] for x in F if x["p"] is not None]); c["p_mayor_o_igual_umbral"] = sum(1 for x in F if x["p"] is not None and x["p"] >= x["umbral"])
            for x in F:
                por_corte[x["nombre"]].add((x["accion"], json.dumps(x["objetivo"])))
                if x["p"] is not None: pp[x["nombre"]].append(x["p"])
            print("  %-5s %-27s Cross %2d Target %2d Abort %2d | dentro %2d | %s | %s%s" % (
                p, rl, c["cross"], c["target"], c["abort"], c["dentro_rango"], c["motivos"], c["objetivos"],
                "" if p != "C2.5" else " | p %s, p≥umbral en %d" % (c["p"], c["p_mayor_o_igual_umbral"])))
        cambian = sorted(k for k, v in por_corte.items() if len(v) > 1)
        R["depende_del_relleno"][p] = dict(cortes_cuya_decision_cambia=cambian,
                                           p_rango_max_por_corte=(round(max(max(v) - min(v) for v in pp.values()), 6) if pp else None))
        print("  %-5s → cortes cuya decisión cambia con el relleno: %d %s%s" % (p, len(cambian), cambian,
              "" if not pp else " | mayor cambio de p en un corte: %.4f" % R["depende_del_relleno"][p]["p_rango_max_por_corte"]))
    rl0 = "cov media + holgura media"
    print("=== detalle por corte (relleno medio): acción de C2 | C2.5 (p) | C3")
    det = {}
    for x in E:
        f = {p: next(y for y in G[("solo_pose", rl0, None, None, p)] if y["nombre"] == x["nombre"]) for p in POLS}
        det[x["nombre"]] = {p: dict(accion=f[p]["accion"], objetivo=f[p]["objetivo"], p=f[p]["p"]) for p in POLS}
        print("  %-11s %s d %.3f l %+.3f th %+6.1f | C2 %-6s %s | C2.5 %-6s p=%.3f | C3 %-6s %s" % (
            x["nombre"], x["sentido"], x["est_d"], x["est_l"], x["est_theta"], f["C2"]["accion"], f["C2"]["objetivo"] or "",
            f["C2.5"]["accion"], f["C2.5"]["p"], f["C3"]["accion"], f["C3"]["objetivo"] or ""))
    R["detalle_relleno_medio"] = det

    print("=== sensibilidad al punto de la puerta (relleno medio): origen movido (eje, lado) m → Cross/Target/Abort por política")
    R["sens_origen"] = []
    claves = sorted({(k[2], k[3]) for k in G if k[0] == "sens_origen"})
    for (aa, bb) in claves:
        fila = dict(origen_eje_m=aa, origen_lado_m=bb)
        for p in POLS:
            F = G[("sens_origen", rl0, aa, bb, p)]; c = cuenta(F)
            fila[p] = "%d/%d/%d" % (c["cross"], c["target"], c["abort"]); fila[p + "_dentro"] = sum(x["dentro_rango"] for x in F)
            if c["cross"]:
                fila[p + "_cross_en"] = [x["nombre"] for x in F if x["accion"] == "Cross"]
        R["sens_origen"].append(fila)
        print("  (%+.3f, %+.3f)  C2 %s  C2.5 %s  C3 %s  | dentro del rango: %d | Cross C3: %s | Cross C2: %s" % (
            aa, bb, fila["C2"], fila["C2.5"], fila["C3"], fila["C3_dentro"], fila.get("C3_cross_en", []), fila.get("C2_cross_en", [])))

    print("=== (5) distancia del punto natural del G1 a la C3")
    R["distancia_c3"] = {}
    for s in ("AB", "BA"):
        F = [x for x in E if x["sentido"] == s]
        dd = [x["est_d"] - C3_OBJ[0] for x in F]; dl = [x["est_l"] - C3_OBJ[1] for x in F]; dt = [x["est_theta"] - C3_OBJ[2] for x in F]
        en_v = [x["nombre"] for x in F if x["est_d"] >= C3_VENT["d"][0] and C3_VENT["l"][0] <= x["est_l"] < C3_VENT["l"][1]
                and C3_VENT["th"][0] <= x["est_theta"] < C3_VENT["th"][1]]
        med = [statistics.median(v) for v in (dd, dl, dt)]
        falta = [max(0.0, abs(med[0]) - LIM["d"]), max(0.0, abs(med[1]) - LIM["l"]), max(0.0, abs(med[2]) - LIM["th"])]
        llega = [x["nombre"] for x in F if abs(x["est_d"] - C3_OBJ[0]) <= LIM["d"] and abs(x["est_l"] - C3_OBJ[1]) <= LIM["l"]
                 and abs(x["est_theta"] - C3_OBJ[2]) <= LIM["th"]]
        en_env = sum(1 for x in F if ENV["d"][0] <= x["est_d"] <= ENV["d"][1] and ENV["l"][0] <= x["est_l"] <= ENV["l"][1]
                     and ENV["th"][0] <= x["est_theta"] <= ENV["th"][1])
        # ¿cuántos cortes caben a la vez en UNA ventana del tamaño de la de la C3 (y escalada ×1,20), puesta donde mejor venga?
        def caben(wl, wt):
            mejor = 0
            for a in F:
                for b in F:
                    l0, t0 = a["est_l"], b["est_theta"]
                    mejor = max(mejor, sum(1 for x in F if l0 <= x["est_l"] < l0 + wl + 1e-9 and t0 <= x["est_theta"] < t0 + wt + 1e-9))
            return mejor
        # --- con la ventana MEDIDA con la sonda (salidas/sonda_c3.json): d [0,75; 0,81), l [0,075; 0,125), θ [−13,5; −8,5) ---
        V = dict(d=(0.75, 0.81), l=(0.075, 0.125), th=(-13.5, -8.5)); LL = dict(d=LIM["d"], l=LIM["l"], th=LIM["th"])
        K = dict(d="est_d", l="est_l", th="est_theta")
        fuera = lambda x, k, lo, hi: (lo - x[K[k]]) if x[K[k]] < lo else ((x[K[k]] - hi) if x[K[k]] >= hi else 0.0)
        alcance = [x["nombre"] for x in F if all(fuera(x, k, V[k][0] - LL[k], V[k][1] + LL[k]) == 0.0 for k in K)]
        def caben3(esc):
            w = {k: esc * (V[k][1] - V[k][0]) for k in K}; mejor, cuales = 0, []
            cand = {k: sorted(set([min(max(x[K[k]], V[k][0] - LL[k]), V[k][0] + LL[k]) for x in F] + [V[k][0] - LL[k], V[k][0] + LL[k]])) for k in K}
            for d0 in cand["d"]:
                for l0 in cand["l"]:
                    for t0 in cand["th"]:
                        q = [x["nombre"] for x in F if d0 <= x["est_d"] < d0 + w["d"] and l0 <= x["est_l"] < l0 + w["l"] and t0 <= x["est_theta"] < t0 + w["th"]]
                        if len(q) > mejor: mejor, cuales = len(q), q
            return dict(n=mejor, cortes=cuales)
        medv = {k: statistics.median([x[K[k]] for x in F]) for k in K}
        ventana = dict(ventana_medida=V, mediana_g1={k: round(v, 4) for k, v in medv.items()},
                       mediana_fuera_de_la_ventana={k: round(fuera({K[k]: medv[k]}, k, V[k][0], V[k][1]), 4) for k in K},
                       mediana_fuera_tras_la_traslacion_maxima={k: round(fuera({K[k]: medv[k]}, k, V[k][0] - LL[k], V[k][1] + LL[k]), 4) for k in K},
                       cortes_que_alguna_traslacion_permitida_alcanza=alcance,
                       cortes_que_UNA_sola_ventana_trasladada_cubre=caben3(1.0), idem_con_escala_1_20=caben3(1.2))
        print("     VENTANA MEDIDA: mediana G1 %s | fuera de la ventana %s | fuera tras la traslación máxima %s" % (
            ventana["mediana_g1"], ventana["mediana_fuera_de_la_ventana"], ventana["mediana_fuera_tras_la_traslacion_maxima"]))
        print("     alguna traslación permitida alcanza a %d de %d: %s | una sola ventana cubre %s | con escala 1,20 %s" % (
            len(alcance), len(F), alcance, ventana["cortes_que_UNA_sola_ventana_trasladada_cubre"], ventana["idem_con_escala_1_20"]))
        wl, wt = C3_VENT["l"][1] - C3_VENT["l"][0], C3_VENT["th"][1] - C3_VENT["th"][0]
        R["distancia_c3"][s] = r = dict(
            n=len(F), g1_menos_c3_d=mmm(dd), g1_menos_c3_l=mmm(dl), g1_menos_c3_theta=mmm(dt), cortes_en_la_ventana=en_v,
            mediana_fuera_del_limite_de_traslacion=dict(d=round(falta[0], 4), l=round(falta[1], 4), theta=round(falta[2], 2)),
            cortes_al_alcance_de_la_traslacion=len(llega), cortes_dentro_de_la_envolvente=en_env,
            dispersion=dict(l=mmm([x["est_l"] for x in F]), theta=mmm([x["est_theta"] for x in F]),
                            desv_l=round(statistics.pstdev([x["est_l"] for x in F]), 4), desv_theta=round(statistics.pstdev([x["est_theta"] for x in F]), 2)),
            caben_en_una_ventana=dict(tal_cual=caben(wl, wt), escala_1_20=caben(1.2 * wl, 1.2 * wt)), con_ventana_medida=ventana)
        print("  %s n=%d  G1−C3: d %s  l %s  θ %s" % (s, len(F), r["g1_menos_c3_d"], r["g1_menos_c3_l"], r["g1_menos_c3_theta"]))
        print("     en la ventana de la C3: %s | mediana fuera del límite de traslación (d, l, θ): %s | al alcance de la traslación: %d de %d | en la envolvente: %d" % (
            en_v, r["mediana_fuera_del_limite_de_traslacion"], len(llega), len(F), en_env))
        print("     dispersión: %s | caben en una ventana (0,05 m × 5°): %d; con escala 1,20: %d" % (r["dispersion"], r["caben_en_una_ventana"]["tal_cual"], r["caben_en_una_ventana"]["escala_1_20"]))
    R["constantes"] = dict(c3_objetivo=C3_OBJ, c3_ventana=C3_VENT, limites_adaptacion=LIM, envolvente=ENV)
    json.dump(R, open(SAL + "/resumen.json", "w"), indent=1, ensure_ascii=False)
    print("decisiones:", len(D))


if __name__ == "__main__":
    main()
