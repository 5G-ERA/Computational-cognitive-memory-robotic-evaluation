#!/usr/bin/env python3
"""[PROPUESTA] Calibración de mapa y coordenadas del G1 · paso 3: la transformación y los 21 estados · 29-nov-2026.
Sólo MAPA Y COORDENADAS (condición de Renxi): origen, eje y signos para expresar la pose del G1 como la del Summit
(rt/geometria.a_puerta). No fija nada que dependa del cuerpo. Sólo lectura fuera de mi carpeta.
Lee salidas/registro_mapas.json, salidas/medida_g1.json y los 21 cortes. Escribe calibracion_mapa_g1.json,
salidas/estados_g1_calibrados.jsonl y una carpeta por escenario (salidas/esc_*) para preguntar a las políticas.
Uso: cal_estados.py "<fecha de date>" """
import json, math, os, shutil, statistics, sys
sys.dont_write_bytecode = True
import numpy as np

AQUI = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-calibracion-mapa-2026-11-29"
PRU = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-prueba-pequena-2026-11-29"
sys.path.insert(0, PRU + "/guiones")
import g1_cortes as GC                      # noqa: E402
RT = GC.BASE + "/sesion_2026-11-25_fases_4_a_13/runtime"
sys.path.insert(0, RT)
from rt import geometria as G, politicas as PO   # noqa: E402
RANGO = GC.BASE + "/sesion_2026-11-26_recogida_v2/runtime_humo/ronda16/rango_propuesto/rango_D2A_p99.json"

REG = json.load(open(AQUI + "/salidas/registro_mapas.json")); MG = json.load(open(AQUI + "/salidas/medida_g1.json"))
MS = json.load(open(AQUI + "/salidas/medida_summit.json"))
DC = np.array(MG["DOOR_C"]); AX = MG["DOOR_AXIS"]
# --- lo que fijo (PROPUESTA) ---------------------------------------------------------------------------------------
TB = 0.10            # m: del origen A→B al origen B→A, a lo largo del eje. [M] mapa del Summit + [H] mismo convenio visto desde B
DUDA = dict(eje=0.10, lado=0.10, giro=4.0)   # ± m, ± m, ± grados. [M] banda de +10 % del coste del casado y variantes


def env(a):
    return (a + 180.0) % 360.0 - 180.0


def u(deg):
    return np.array([math.cos(math.radians(deg)), math.sin(math.radians(deg))])


def a_puerta_gen(x, y, yaw, O, psi):
    """El convenio de rt/geometria.a_puerta para una puerta con origen O y sentido de cruce psi (grados del mapa)."""
    c, s = math.cos(math.radians(psi)), math.sin(math.radians(psi)); dx, dy = x - O[0], y - O[1]
    return -(dx * c + dy * s), -dx * s + dy * c, env(yaw - psi)


def mmm(v, f="%.3f"):
    return (f + " · " + f + " · " + f) % (min(v), statistics.median(v), max(v))


def marco(OAB, psi):
    f = u(psi)
    return {"AB": (np.array(OAB), psi), "BA": (np.array(OAB) + TB * f, env(psi - 180.0))}


def estados(OAB, psi, dd=0.0, dl=0.0):
    M = marco(OAB, psi); out = {}
    for c in MG["cortes"]:
        O, ps = M[c["sentido"]]; d, l, th = a_puerta_gen(c["x"], c["y"], c["yaw"], O, ps)
        out[c["nombre"]] = (d + dd, l + dl, th)
    return out


def main():
    fecha = sys.argv[1] if len(sys.argv) > 1 else "sin fecha"
    rango = json.load(open(RANGO))["rango"]
    def dentro(e): return bool(PO.dentro_rango(dict(est_d=e[0], est_l=e[1], est_theta=e[2]), rango))
    # 0. mi función es el convenio del runtime
    peor = 0.0
    for (x, y, yaw) in [(1.7375, -3.5, -90.0), (1.84, -3.495, -101.0), (1.6, -3.8, -75.5), (2.0, -3.3, 170.0)]:
        a = G.a_puerta(x, y, yaw); b = a_puerta_gen(x, y, yaw, G.O, -90.0); peor = max(peor, max(abs(a[i] - b[i]) for i in range(3)))
    assert peor < 1e-9
    print("== 0. convenio = rt/geometria.a_puerta (origen del Summit, cruce a −90°): error máximo %.1e" % peor)
    b = REG["base"]; assert b["familia"] == "AB"
    psi = b["alfa"]; OAB = np.array([b["OGx"], b["OGy"]]); f = u(psi); nf = np.array([-f[1], f[0]]); M = marco(OAB, psi)
    U = u(AX); N = np.array([-U[1], U[0]])
    dc = a_puerta_gen(DC[0], DC[1], 0.0, OAB, psi)
    print("== 1. calibración (PROPUESTA)")
    print("   A→B: origen (%.3f, %.3f), eje %.1f° | B→A: origen (%.3f, %.3f), eje %.1f° | de un origen al otro %.2f m" % (
        OAB[0], OAB[1], psi, M["BA"][0][0], M["BA"][0][1], M["BA"][1], TB))
    print("   respecto a la pila: origen A→B = DOOR_C %+.3f m por SU eje y %+.3f m a su izquierda; eje girado %+.1f° (a la izquierda)" % (b["a"], b["b"], env(psi - AX)))
    print("   DOOR_C en el marco calibrado A→B: d = %+.3f m (negativo = pasada la cara de entrada), l = %+.3f m" % (dc[0], dc[1]))
    # paso del Summit: de la cara de entrada al final del paso, y su centro
    per = [p for p in MS["perfil"] if p[1] is not None and 0.9 <= p[1] - p[2] <= 1.2]
    print("   paso tras la puerta en el mapa del Summit (ancho 0,9–1,2 m): d de %+.3f a %+.3f, centro de lado %+.3f | centro del conjunto marco+paso: d = %+.3f" % (
        max(p[0] for p in per), min(p[0] for p in per), statistics.mean((p[1] + p[2]) / 2 for p in per), (0.035 + min(p[0] for p in per) - 0.025) / 2))
    # 2. variantes del casado → dispersión de los estados
    print("== 2. los estados según cada variante del casado (mediana por sentido: d, l, θ)")
    C0 = estados(OAB, psi); nom = {c["nombre"]: c for c in MG["cortes"]}
    def med(E, st): return [statistics.median(E[n][k] for n in E if nom[n]["sentido"] == st) for k in range(3)]
    var = {}
    for k, v in REG.items():
        if isinstance(v, dict) and "AB" in v and "alfa" in v["AB"]:
            E = estados([v["AB"]["OGx"], v["AB"]["OGy"]], v["AB"]["alfa"]); var[k] = dict(AB=med(E, "AB"), BA=med(E, "BA"), alfa=v["AB"]["alfa"])
            print("   %-27s eje %.1f° | A→B %.3f %+.3f %+6.1f | B→A %.3f %+.3f %+6.1f" % (k, v["AB"]["alfa"], *var[k]["AB"], *var[k]["BA"]))
    for st in ("AB", "BA"):
        print("   %s: recorrido entre variantes: d %.3f–%.3f, l %+.3f–%+.3f, θ %+.1f–%+.1f" % (st, min(v[st][0] for v in var.values()), max(v[st][0] for v in var.values()),
              min(v[st][1] for v in var.values()), max(v[st][1] for v in var.values()), min(v[st][2] for v in var.values()), max(v[st][2] for v in var.values())))
    # 3. escenarios
    ge = b["giro_extremos"]
    Gm = estados([ge["-4"]["OGx"], ge["-4"]["OGy"]], ge["-4"]["alfa"]); Gp = estados([ge["+4"]["OGx"], ge["+4"]["OGy"]], ge["+4"]["alfa"])
    ESC = {"central": C0, "cerca": estados(OAB, psi, dd=-DUDA["eje"]), "lejos": estados(OAB, psi, dd=+DUDA["eje"]),
           "lado_menos": estados(OAB, psi, dl=-DUDA["lado"]), "lado_mas": estados(OAB, psi, dl=+DUDA["lado"]), "giro_menos": Gm, "giro_mas": Gp}
    print("== 3. los 21 estados (central) y cuántos caen en el rango probado %s" % rango)
    print("   corte        st |  d      l      θ    | dentro (d l θ) | con la pila tal cual: d  l  θ")
    for c in MG["cortes"]:
        e = C0[c["nombre"]]
        ok = (rango["d"][0] <= e[0] <= rango["d"][1], rango["l"][0] <= e[1] <= rango["l"][1], rango["th"][0] <= e[2] <= rango["th"][1])
        print("   %-11s %s | %.3f %+.3f %+6.1f | %-5s %s%s%s | %.3f %+.3f %+6.1f" % (c["nombre"], c["sentido"], e[0], e[1], e[2], dentro(e),
              "d" if ok[0] else "-", "l" if ok[1] else "-", "θ" if ok[2] else "-", c["d_pila"], c["l_pila"], c["theta"]))
    tabla = {}
    for st in ("AB", "BA"):
        ns = [c["nombre"] for c in MG["cortes"] if c["sentido"] == st]
        for k, E in ESC.items():
            tabla[(st, k)] = dict(d=[min(E[n][0] for n in ns), statistics.median(E[n][0] for n in ns), max(E[n][0] for n in ns)],
                                  l=[min(E[n][1] for n in ns), statistics.median(E[n][1] for n in ns), max(E[n][1] for n in ns)],
                                  th=[min(E[n][2] for n in ns), statistics.median(E[n][2] for n in ns), max(E[n][2] for n in ns)],
                                  dentro=sum(dentro(E[n]) for n in ns), n=len(ns), cuales=[n for n in ns if dentro(E[n])])
            t = tabla[(st, k)]
            print("   %s %-10s n=%d: d %.3f · %.3f · %.3f | l %+.3f · %+.3f · %+.3f | θ %+.1f · %+.1f · %+.1f | dentro %d %s" % (st, k, t["n"], *t["d"], *t["l"], *t["th"], t["dentro"], t["cuales"]))
        # las 27 combinaciones de la duda (eje × lado × giro)
        cu = []
        for gk, Eg in (("giro−", Gm), ("0", C0), ("giro+", Gp)):
            for dd in (-DUDA["eje"], 0.0, DUDA["eje"]):
                for dl in (-DUDA["lado"], 0.0, DUDA["lado"]):
                    cu.append((sum(dentro((Eg[n][0] + dd, Eg[n][1] + dl, Eg[n][2])) for n in ns), gk, dd, dl))
        print("   %s: dentro del rango en las 27 combinaciones de la duda: de %d a %d (mínimo en %s; máximo en %s)" % (st, min(cu)[0], max(cu)[0], min(cu)[1:], max(cu)[1:]))
        tabla[(st, "27")] = [min(cu)[0], max(cu)[0]]
    # 4. otras cosas físicas de los cortes (no usan el mapa del Summit)
    print("== 4. comprobaciones con cosas físicas de los propios cortes")
    Cc = GC.lee()
    for c in Cc:
        p = (c["reg"].get("parada") or {}).get("evento")
        if p:
            print("   parada %-11s ref=%s cámara gobierna=%s yaw=%s he=%s he_mapa=%s | cintas: giro=%s lateral=%s lecturas=%s sin_ver=%s" % (
                c["nombre"], p.get("ref"), p.get("camara_gobierna"), p.get("yaw"), p.get("he"), p.get("he_mapa"),
                p.get("cintas_giro"), p.get("cintas_lateral"), p.get("cintas_lecturas"), p.get("cintas_sin_ver")))
    # cámara: cruce de las visuales del primer door_vis, por lado
    for st in ("AB", "BA"):
        P, B = [], []
        for c in Cc:
            if nom[c["nombre"]]["sentido"] != st:
                continue
            V = [e for e in c["reg"]["eventos_hasta_el_corte"] if e["kind"] == "door_vis"]
            if V:
                e = V[0]; head = AX if st == "AB" else env(AX - 180.0); yaw = head - e["he_mapa"]
                P.append(np.array([e["x"], e["y"]])); B.append(yaw + e["bearing"])
        A = np.zeros((2, 2)); bb = np.zeros(2)
        for p, be in zip(P, B):
            m = np.array([-math.sin(math.radians(be)), math.cos(math.radians(be))]); A += np.outer(m, m); bb += m * (m @ p)
        X = np.linalg.solve(A, bb); res = [float(np.array([-math.sin(math.radians(be)), math.cos(math.radians(be))]) @ (X - p)) for p, be in zip(P, B)]
        q = a_puerta_gen(X[0], X[1], 0.0, OAB, psi)
        print("   cámara, %s (n=%d primeros door_vis): las visuales se cruzan en (%.2f, %.2f) = marco A→B d %+.2f, l %+.2f; residuo típico %.3f m; nº de condición %.0f; abanico de visuales %.0f°" % (
            st, len(P), X[0], X[1], q[0], q[1], statistics.pstdev(res), np.linalg.cond(A), max(B) - min(B)))
    for c in Cc:
        for e in c["reg"]["eventos_hasta_el_corte"]:
            if e["kind"] in ("collision", "laser_lied"):
                q = a_puerta_gen(e["x"], e["y"], 0.0, OAB, psi)
                print("   %s en %-11s (%s): robot en d %+.2f, l %+.2f del marco A→B | %s" % (e["kind"], c["nombre"], nom[c["nombre"]]["sentido"], q[0], q[1],
                      {k: v for k, v in e.items() if k not in ("kind", "x", "y")}))
    # c0 visto desde cada lado: en qué celda cae y dónde está esa celda en el marco calibrado
    for st in ("AB", "BA"):
        L = []
        for c in MG["cortes"]:
            if c["sentido"] == st and c["c0_celda_sw"] and c["c0_mio"] < 1.5:
                s, w = c["c0_celda_sw"]; g = DC + s * U + w * N; q = a_puerta_gen(g[0], g[1], 0.0, OAB, psi); L.append((c["c0_mio"], round(float(q[0]), 2), round(float(q[1]), 2)))
        print("   c0 %s (c0, d y l de su celda en el marco A→B): %s" % (st, sorted(L)))
    # 5. ficheros
    filas = []
    for c in MG["cortes"]:
        n = c["nombre"]; e = C0[n]; O, ps = M[c["sentido"]]
        filas.append(dict(nombre=n, dia=c["dia"], sentido=c["sentido"], pose_mapa=dict(x=c["x"], y=c["y"], yaw=c["yaw"]),
                          est_d=round(e[0], 4), est_l=round(e[1], 4), est_theta=round(e[2], 2), dentro_rango_probado=dentro(e),
                          origen_usado=[round(float(O[0]), 4), round(float(O[1]), 4)], eje_usado_deg=ps,
                          extremos={k: dict(est_d=round(E[n][0], 4), est_l=round(E[n][1], 4), est_theta=round(E[n][2], 2), dentro=dentro(E[n])) for k, E in ESC.items() if k != "central"},
                          con_la_pila_tal_cual=dict(est_d=round(c["d_pila"], 4), est_l=round(c["l_pila"], 4), est_theta=round(c["theta"], 2)),
                          lo_que_trae_en_su_lugar=dict(clearL_m=c["clearL"], clearR_m=c["clearR"]), estado="PROPUESTA"))
    with open(AQUI + "/salidas/estados_g1_calibrados.jsonl", "w") as fo:
        for x in filas:
            fo.write(json.dumps(x, ensure_ascii=False) + "\n")
    for k, E in ESC.items():
        d = AQUI + "/salidas/esc_" + k; os.makedirs(d, exist_ok=True)
        with open(d + "/estados_g1.jsonl", "w") as fo:
            for c in MG["cortes"]:
                e = E[c["nombre"]]
                fo.write(json.dumps(dict(nombre=c["nombre"], sentido=c["sentido"], est_d=round(e[0], 4), est_l=round(e[1], 4), est_theta=round(e[2], 2),
                                         lo_que_trae_en_su_lugar=dict(clearL_m=c["clearL"], clearR_m=c["clearR"])), ensure_ascii=False) + "\n")
        shutil.copyfile(PRU + "/salidas/rellenos.json", d + "/rellenos.json")
        json.dump(dict(nota="sólo para que el guion copiado arranque: el desplazamiento extra del «punto medio» es cero",
                       origen_punto_medio=dict(menos_circulo_eje_m=0.0, menos_circulo_lado_m=0.0)), open(d + "/marco_puerta.json", "w"), ensure_ascii=False)
    cal = dict(
        estado="PROPUESTA. La calibración la aprueba Adrián.", fecha=fecha,
        alcance="Sólo mapa y coordenadas (condición de Renxi, 29-nov). No fija dónde debe pararse el G1, ni umbrales, ni ventanas, ni tolerancias.",
        marco_de_destino="el del Summit, rt/geometria.a_puerta: d = distancia antes de la puerta (m); l = lado, positivo a la izquierda mirando a la puerta (m); theta = rumbo, 0 mirando a la puerta, positivo girando a la izquierda (grados)",
        formula="d = -[(x-Ox)·cos(psi) + (y-Oy)·sin(psi)] ; l = -(x-Ox)·sin(psi) + (y-Oy)·cos(psi) ; theta = yaw - psi, envuelto a ±180°. (x, y, yaw) = pose del G1 en el mapa de su pila",
        sentidos=dict(
            AB=dict(origen_mapa_g1=[round(float(OAB[0]), 3), round(float(OAB[1]), 3)], eje_psi_deg=psi, signos="d + antes de la puerta; l + a la izquierda; theta + girando a la izquierda",
                    es="el mismo punto físico y el mismo eje que el marco del Summit (cara de entrada del marco, normal a la pared de la puerta)",
                    fuente="[M] casado de las celdas del láser de los 21 cortes con el mapa de Nav2 del Summit (guiones/cal_registro.py)"),
            BA=dict(origen_mapa_g1=[round(float(M["BA"][0][0]), 3), round(float(M["BA"][0][1]), 3)], eje_psi_deg=M["BA"][1], signos="los mismos, mirando a la puerta desde B",
                    es="la cara del marco que se encuentra viniendo de B: el origen A→B corrido %.2f m a lo largo del eje, y el eje dado la vuelta" % TB,
                    fuente="[M] grosor del marco en el mapa del Summit + [H] mismo convenio visto desde B. El Summit no cruzó en este sentido en simulación")),
        respecto_a_la_pila=dict(DOOR_C=list(map(float, DC)), DOOR_AXIS_deg=AX, fuente_pila="[C] g1_goto.py:234-235 y :337, ramas ccm/pila-comun y ccm/pila-comun-parada (iguales en esto)",
                                origen_AB_menos_DOOR_C_por_el_eje_de_la_pila_m=round(b["a"], 3), origen_AB_menos_DOOR_C_a_la_izquierda_m=round(b["b"], 3),
                                giro_del_eje_deg=round(env(psi - AX), 1), DOOR_C_en_el_marco_AB=dict(d=round(dc[0], 3), l=round(dc[1], 3)),
                                lectura="[H] DOOR_C es el centro del conjunto marco + paso de detrás (hoja abierta y murete), no el centro del marco"),
        grosor_usado_m=dict(valor=TB, horquilla=[0.08, 0.13],
                            fuente="[M] mapa de Nav2 del Summit: las jambas ocupan 3 filas de 0,05 m (cuarta fila a trozos), bordes de d = +0,035 a -0,115 (-0,165); el origen del Summit queda 0,035 m dentro del borde de entrada"),
        duda=dict(a_lo_largo_del_eje_m=DUDA["eje"], de_lado_m=DUDA["lado"], rumbo_deg=DUDA["giro"],
                  fuente="[M] cuánto se puede mover cada componente sin que el coste del casado suba más de un 10 %% (%s) y recorrido entre 8 variantes de celdas" % json.dumps(b["sensibilidad_10pct"], ensure_ascii=False),
                  repetibilidad_corte_a_corte="[M] eje ±0,03 m, lado ±0,09 m (la rejilla de 0,2 m no deja ver menos)"),
        casado=dict(coste_AB=b["coste"], coste_BA=REG["todos, vista en ≥3 cortes"]["BA"]["coste"], celdas=b["n"], a_menos_de_015_m=b["a_015"],
                    variantes={k: dict(eje_deg=v["alfa"], mediana_AB=[round(x, 3) for x in v["AB"]], mediana_BA=[round(x, 3) for x in v["BA"]]) for k, v in var.items()}),
        summit=dict(origen=list(G.O), fuente="[C] rt/geometria.py:16 y :26-27", cruza="hacia -y de su mapa (yaw -90°), un solo sentido", mapa_sha256=MS["sha256"],
                    medido="[M] el origen cae dentro de la primera fila ocupada de las jambas viniendo del lado de entrada: 0,035 m por detrás de su borde. De lado queda a 0,03-0,08 m del centro del hueco del mapa"),
        rango_probado=rango,
        estados_por_sentido={"%s_%s" % k: v for k, v in tabla.items()})
    json.dump(cal, open(AQUI + "/calibracion_mapa_g1.json", "w"), indent=1, ensure_ascii=False)
    print("== escrito: calibracion_mapa_g1.json, salidas/estados_g1_calibrados.jsonl y %d carpetas de escenario" % len(ESC))


if __name__ == "__main__":
    main()
