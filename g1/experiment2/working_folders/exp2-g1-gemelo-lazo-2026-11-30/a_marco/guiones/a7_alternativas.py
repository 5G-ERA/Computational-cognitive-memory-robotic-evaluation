#!/usr/bin/env python3
"""A7 · Las lecturas posibles del marco del gemelo, con su consecuencia en las paradas y en las decisiones · 30-nov-2026 (2ª pasada).

No elige. Cada lectura es (origen, eje) en el mundo del gemelo. Para cada una: dónde quedan las tres paradas A→B del gemelo,
cuántas caen dentro del rango probado y qué deciden las políticas (éstas con a6_decide.py --casos).
Además: las paradas en coordenadas del mapa (sin marco), y dónde caerían las dos posiciones objetivo en cada marco.

  /usr/bin/python3 -I a7_alternativas.py casos      escribe salidas/a7_casos.jsonl y salidas/a7_lecturas.json
  /usr/bin/python3 -I a7_alternativas.py resumen    después de a6_decide.py --casos salidas/a7_casos.jsonl (dos partes)
"""
import collections, hashlib, json, math, os, statistics as st, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun_a as K
import geo_a as GA

MGJ = K.A + "/marco_gemelo.json"; SHA_MG = hashlib.sha256(open(MGJ, "rb").read()).hexdigest()
J = json.load(open(MGJ)); A2 = json.load(open(K.A + "/rehecho/salidas/a2_casado.json")); B3 = json.load(open(K.SAL + "/a3b_discrepancia.json"))
MA = K.marco_real("AB"); F0 = (MA.ox, MA.oy, MA.psi)
Mg = K.MG.marco("AB", ruta=MGJ, sha=SHA_MG); L1 = (Mg.ox, Mg.oy, Mg.psi)
v = A2["casado"]["variantes"]["mapa_junio_2.0"]; L2 = (v["origen"][0], v["origen"][1], v["eje_deg"])
c = B3["registro_propio"]["por_mapa"]["mundo"]["central"]; L1b = (c["origen"][0], c["origen"][1], c["eje_deg"])
corr = A2["al_pie_de_la_letra"]["corrimiento_a_lo_largo_que_pediria_cada_lectura_m"]["sobre_las_cajas"]
pt = A2["plano_por_las_puntas"]["mundo"]
lit = A2["al_pie_de_la_letra"]["por_mapa"]
# §4 «centre of the doorway threshold» leído como centro del GROSOR: en el mapa del Summit el marco va de +0,035 a −0,165
# (o −0,115 sin la fila a trozos); su centro queda 0,040–0,065 m más allá del origen que usa el código.
s_de = A2["summit_origen_respecto_a_su_puerta"]["cara_de_entrada_d"]; s_a = A2["summit_origen_respecto_a_su_puerta"]["cara_de_salida_d"]
medio_summit = [round((s_de + (-0.115)) / 2, 4), round((s_de + s_a) / 2, 4)]
e80 = lit["mundo"]["estrechamiento_otros_umbrales"]["0.80"]; e90 = lit["mundo"]["estrechamiento"]
medio_mundo = [round((e90["d_de"] + e90["d_a"]) / 2, 4), round((e80["d_de"] + e80["d_a"]) / 2, 4)]
LECT = collections.OrderedDict([
    ("L0", dict(F=F0, que="el marco APROBADO del robot real, sin cambios")),
    ("L1", dict(F=L1, que="PROPUESTA (marco_gemelo.json): las cajas de lab.world casadas con el mapa de Nav2 del Summit (casado heredado, rehecho)")),
    ("L1b", dict(F=L1b, que="lo mismo con mi registro (otro criterio)")),
    ("L2", dict(F=L2, que="el mapa de junio casado con el del Summit (el mapa del que sale lab.world)")),
    ("L3a", dict(F=GA.mueve(L1, corr["por_la_cara_derecha_mediana"], 0, 0), que="regla «cara de entrada» sobre las CAJAS: jamba derecha (mediana) en +0,035")),
    ("L3b", dict(F=GA.mueve(L1, corr["por_la_cara_izquierda_mediana"], 0, 0), que="la misma regla con la jamba izquierda")),
    ("L4", dict(F=(pt["punto_medio"][0], pt["punto_medio"][1], pt["eje_perpendicular_deg"]), que="plano por las puntas de las dos jambas de las cajas; origen en su punto medio")),
    ("L5a", dict(F=GA.mueve(L1, medio_mundo[0], 0, 0), que="§4 al pie de la letra: centro del GROSOR del estrechamiento de las cajas (ancho < 0,90 m)")),
    ("L5b", dict(F=GA.mueve(L1, medio_mundo[1], 0, 0), que="lo mismo con el estrechamiento de ancho < 0,80 m")),
])
R = K.RANGO


def dentro(d, l, th):
    return bool(R["d"][0] <= d <= R["d"][1] and R["l"][0] <= l <= R["l"][1] and R["th"][0] <= th <= R["th"][1])


def paradas():
    out = []
    for n in K.NOMBRES_CORTE:
        rc = json.load(open("%s/%s/registro_corte.json" % (K.CORTES, n))); p = rc["pose"]
        s = [e for e in rc["eventos_hasta_el_corte"] if e["kind"] == "door_engage"][0]["dir"]
        out.append((n, s, dict(x=p["x"], y=p["y"], yaw=p["yaw"])))
    return out


def casos():
    sys.path.insert(0, K.RT)
    from rt import geometria as G
    mapa = G.MapaNav(K.NAV); C = []; info = {}
    for k, L in LECT.items():
        F = L["F"]; M = K.MG.Marco(F[0], F[1], F[2], k); dif = GA.diferencia(F, L1); difa = GA.diferencia(F, F0)
        info[k] = dict(que=L["que"], origen=[round(F[0], 3), round(F[1], 3)], eje_deg=round(F[2], 2),
                       respecto_a_L1=dict(a_lo_largo_m=round(dif[0], 3), de_lado_m=round(dif[1], 3), giro_deg=round(dif[2], 2)),
                       respecto_al_aprobado=dict(a_lo_largo_m=round(difa[0], 3), de_lado_m=round(difa[1], 3), giro_deg=round(difa[2], 2)), paradas_AB=[])
        for n, s, p in paradas():
            if s != "AB":
                continue
            d, l, th = M.a_puerta(p["x"], p["y"], p["yaw"]); d, l, th = round(d, 4), round(l, 4), round(th, 2)
            lc, rc = mapa.lados_puerta(d, l, th)
            info[k]["paradas_AB"].append(dict(nombre=n, d=d, l=l, th=th, dentro=dentro(d, l, th), holgura=[lc, rc]))
            C.append(dict(grupo=k, marco=k, nombre=n, sentido=s, lectura="sitio", pose=p, est_d=d, est_l=l, est_theta=th, dentro_rango=dentro(d, l, th),
                          left_clearance=lc, right_clearance=rc, huella_summit_puesta_en=[d, l, th]))
    with open(K.SAL + "/a7_casos.jsonl", "w", encoding="utf-8") as fo:
        for c_ in C:
            fo.write(json.dumps(c_, ensure_ascii=False) + "\n")
    # paradas en coordenadas del mapa, sin marco
    E = K.lee_jsonl(K.ESTADOS); P = paradas(); crudo = {}
    pre = {"AB": (K.DOOR_C[0] - K.DOOR_ENG_D * math.cos(math.radians(K.DOOR_AXIS)), K.DOOR_C[1] - K.DOOR_ENG_D * math.sin(math.radians(K.DOOR_AXIS))),
           "BA": (K.DOOR_C[0] + K.DOOR_ENG_D * math.cos(math.radians(K.DOOR_AXIS)), K.DOOR_C[1] + K.DOOR_ENG_D * math.sin(math.radians(K.DOOR_AXIS)))}
    for s in ("AB", "BA"):
        rx = [f["pose_mapa"]["x"] for f in E if f["sentido"] == s]; ry = [f["pose_mapa"]["y"] for f in E if f["sentido"] == s]; ryaw = [f["pose_mapa"]["yaw"] for f in E if f["sentido"] == s]
        gx = [p["x"] for n, ss, p in P if ss == s]; gy = [p["y"] for n, ss, p in P if ss == s]; gyaw = [p["yaw"] for n, ss, p in P if ss == s]
        crudo[s] = dict(punto_previo_nominal=[round(pre[s][0], 3), round(pre[s][1], 3)],
                        real=dict(n=len(rx), mediana=[round(st.median(rx), 3), round(st.median(ry), 3), round(st.median(ryaw), 1)],
                                  al_punto_previo_m=[round(min(math.hypot(a - pre[s][0], b - pre[s][1]) for a, b in zip(rx, ry)), 3), round(st.median(math.hypot(a - pre[s][0], b - pre[s][1]) for a, b in zip(rx, ry)), 3),
                                                     round(max(math.hypot(a - pre[s][0], b - pre[s][1]) for a, b in zip(rx, ry)), 3)]),
                        gemelo=dict(n=len(gx), mediana=[round(st.median(gx), 3), round(st.median(gy), 3), round(st.median(gyaw), 1)],
                                    al_punto_previo_m=[round(min(math.hypot(a - pre[s][0], b - pre[s][1]) for a, b in zip(gx, gy)), 3), round(st.median(math.hypot(a - pre[s][0], b - pre[s][1]) for a, b in zip(gx, gy)), 3),
                                                       round(max(math.hypot(a - pre[s][0], b - pre[s][1]) for a, b in zip(gx, gy)), 3)]),
                        entre_medianas_m=round(math.hypot(st.median(rx) - st.median(gx), st.median(ry) - st.median(gy)), 3))
    # dónde caerían las dos posiciones objetivo, en cada marco y sentido
    cajas, _, _ = K.lee_cajas(); OBJ = []
    Mt = {s: K.MG.marco(s, ruta=MGJ, sha=SHA_MG) for s in ("AB", "BA")}; Mr = {s: K.MG.marco(s) for s in ("AB", "BA")}
    for pol, obj in (("C2", (0.75, 0.0, 0.0)), ("C3", (0.78, 0.10, -11.0))):
        for nm, MM in (("gemelo", Mt), ("aprobado", Mr)):
            for s in ("AB", "BA"):
                x, y, yaw = MM[s].de_puerta(*obj); dist, caja = K.caja_mas_cercana(x, y, cajas)
                espejo = mapa.lados_puerta(*obj)
                sitio = espejo if s == "AB" else mapa.lados_puerta(-obj[0] - 0.10, -obj[1], K.env(obj[2] + 180.0))
                OBJ.append(dict(politica=pol, objetivo=list(obj), marco=nm, sentido=s, en_el_mapa=[round(x, 3), round(y, 3), round(yaw, 1)],
                                centro_a_la_caja_mas_cercana_de_lab_world_m=round(dist, 3), caja=caja["nombre"],
                                holgura_summit_como_la_mira_colocable=list(espejo), holgura_summit_en_el_sitio_fisico=list(sitio)))
    json.dump(dict(hecho=K.ahora(), guion="a7_alternativas.py", centro_del_grosor=dict(summit_d=medio_summit, mundo_en_L1_d=medio_mundo), lecturas=info,
                   paradas_en_el_mapa=crudo, objetivos_en_cada_marco=OBJ), open(K.SAL + "/a7_lecturas.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("casos:", len(C), "· centro del grosor: Summit d", medio_summit, "· mundo (en L1) d", medio_mundo)
    for s in ("AB", "BA"):
        print("paradas en el mapa", s, json.dumps(crudo[s], ensure_ascii=False))
    for o in OBJ:
        print("objetivo %-2s %s marco %-8s %s → (%+.3f; %+.3f) %+.1f° · centro a %.3f m de %s · holgura Summit: colocable mira %s · sitio físico %s" % (
            o["politica"], o["objetivo"], o["marco"], o["sentido"], o["en_el_mapa"][0], o["en_el_mapa"][1], o["en_el_mapa"][2],
            o["centro_a_la_caja_mas_cercana_de_lab_world_m"], o["caja"], o["holgura_summit_como_la_mira_colocable"], o["holgura_summit_en_el_sitio_fisico"]))


def resumen():
    I = json.load(open(K.SAL + "/a7_lecturas.json")); D = K.lee_jsonl(K.SAL + "/a7_parte_B1_C2_C3.jsonl") + K.lee_jsonl(K.SAL + "/a7_parte_C25.jsonl")
    T = ["A7 · lecturas del marco del gemelo y su consecuencia (3 paradas A→B) · " + K.ahora(),
         "%-4s %-18s %-8s | resp. a L1: largo lado giro | d de las paradas      | l                    | θ                   | den | holgura mín | B1 C2 C2.5 C3 (incert. media: Cross/Target/Abort)" % ("", "origen", "eje")]
    for k, L in I["lecturas"].items():
        P = L["paradas_AB"]; r = L["respecto_a_L1"]
        dec = []
        for p in ("B1", "C2", "C2.5", "C3"):
            c = collections.Counter(d["accion"] for d in D if d["grupo"] == k and d["politica"] == p and d["incertidumbre"] == "media")
            dec.append("%d/%d/%d" % (c.get("Cross", 0), c.get("Target", 0), c.get("Abort", 0)))
        L["decisiones_incertidumbre_media"] = dict(zip(("B1", "C2", "C2.5", "C3"), dec))
        L["decisiones_iguales_en_baja_media_alta_ceros"] = all(
            len(set(d["accion"] for d in D if d["grupo"] == k and d["politica"] == p and d["nombre"] == n and d["incertidumbre"] != "ausente")) == 1
            for p in ("B1", "C2", "C2.5", "C3") for n in set(q["nombre"] for q in P))
        hm = [min(x for x in q["holgura"] if x is not None) for q in P]
        T.append("%-4s (%+.3f; %+.3f) %7.2f° | %+.3f %+.3f %+6.2f° | %.3f %.3f %.3f | %+.3f %+.3f %+.3f | %+5.1f %+5.1f %+5.1f | %d/3 | %.3f–%.3f | %s%s" % (
            k, L["origen"][0], L["origen"][1], L["eje_deg"], r["a_lo_largo_m"], r["de_lado_m"], r["giro_deg"], P[0]["d"], P[1]["d"], P[2]["d"], P[0]["l"], P[1]["l"], P[2]["l"],
            P[0]["th"], P[1]["th"], P[2]["th"], sum(1 for q in P if q["dentro"]), min(hm), max(hm), "  ".join(dec), "" if L["decisiones_iguales_en_baja_media_alta_ceros"] else "  (cambia con la incertidumbre)"))
    T += ["", "qué es cada una:"] + ["  %-4s %s" % (k, L["que"]) for k, L in I["lecturas"].items()]
    json.dump(I, open(K.SAL + "/a7_lecturas.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    open(K.SAL + "/a7_lecturas.txt", "w", encoding="utf-8").write("\n".join(T) + "\n")
    print("\n".join(T))


if __name__ == "__main__":
    {"casos": casos, "resumen": resumen}[sys.argv[1]]()
