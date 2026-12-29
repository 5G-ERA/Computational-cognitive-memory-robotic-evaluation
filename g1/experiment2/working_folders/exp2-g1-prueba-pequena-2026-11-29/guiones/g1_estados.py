#!/usr/bin/env python3
"""Los 21 cortes abiertos del G1, pasados al marco de la puerta con el convenio del runtime del Summit (rt/geometria.py):
   d = distancia ANTES del plano de la puerta (positiva antes de cruzar), l = lado (positivo a la IZQUIERDA del eje, mirando
   a la puerta), θ = rumbo respecto al eje de cruce (0 mirando a la puerta, positivo girando a la izquierda).
El corte del G1 trae la pose en el marco del MAPA de la pila (x, y en m; yaw en grados). NO trae dónde está la puerta.
   · EJE de cruce [M]: yaw + he_mapa del evento door_frozen = 135,0° (A→B) y −45,0° (B→A) en los 6 cortes que lo llevan.
   · PUNTO de la puerta [H]: centro del círculo que pasa por los puntos del primer door_engage de los 21 cortes.
Escribe salidas/estados_g1.jsonl, salidas/marco_puerta.json y salidas/rellenos.json. No toca nada más."""
import json, math, statistics, sys
sys.dont_write_bytecode = True
import numpy as np
import g1_cortes as GC

RT = GC.BASE + "/sesion_2026-11-25_fases_4_a_13/runtime"
SAL = GC.AQUI + "/salidas"
RANGO = GC.BASE + "/sesion_2026-11-26_recogida_v2/runtime_humo/ronda16/rango_propuesto/rango_D2A_p99.json"
sys.path.insert(0, RT)
from rt import geometria as G          # noqa: E402
from rt import politicas as PO         # noqa: E402
from rt import config as CF            # noqa: E402

YAW = {"AB": 135.0, "BA": -45.0}
FALTAN = ["cov_xx", "cov_xy", "cov_yy", "cov_yawyaw", "left_clearance", "right_clearance"]
GEMELO_CRUZADO_BA = [(-3.24, 0.82), (-3.23, 0.78), (-3.38, 0.70)]     # [C] gemelo_parada/RESUMEN.txt, «DOOR-ENG CROSSED pos», B→A


def env(a):
    return (a + 180.0) % 360.0 - 180.0


def a_puerta_gen(x, y, yaw, O, yaw_cruce):
    """El convenio de rt/geometria.a_puerta para una puerta con origen O y sentido de cruce yaw_cruce."""
    c, s = math.cos(math.radians(yaw_cruce)), math.sin(math.radians(yaw_cruce))
    dx, dy = x - O[0], y - O[1]
    return -(dx * c + dy * s), -dx * s + dy * c, env(yaw - yaw_cruce)


def circulo(Q):
    A = np.c_[2 * Q, np.ones(len(Q))]; b = (Q ** 2).sum(1)
    sol, *_ = np.linalg.lstsq(A, b, rcond=None)
    c = sol[:2]
    return c, math.sqrt(sol[2] + c @ c)


def mmm(v):
    return [round(min(v), 4), round(statistics.median(v), 4), round(max(v), 4)]


def main():
    # --- 0. mi función es el convenio del runtime: mismos números que rt/geometria.a_puerta en el Summit ---------------
    peor = 0.0
    for (x, y, yaw) in [(1.7375, -3.5, -90.0), (1.84, -3.495, -101.0), (1.6, -3.8, -75.5), (2.0, -3.3, 170.0)]:
        a = G.a_puerta(x, y, yaw); b = a_puerta_gen(x, y, yaw, G.O, -90.0)
        peor = max(peor, max(abs(a[i] - b[i]) for i in range(3)))
    assert peor < 1e-9, peor
    assert all(abs(u - v) < 1e-9 for u, v in zip(G.a_puerta(*G.de_puerta(0.78, 0.10, -11.0)), (0.78, 0.10, -11.0)))

    C = GC.lee()
    for c in C:
        E = [e for e in c["reg"]["eventos_hasta_el_corte"] if e["kind"] == "door_engage"]
        c["sentido"] = E[0]["dir"]; c["engage"] = E[0]
    # --- 1. eje [M] ---------------------------------------------------------------------------------------------------
    sumas = []
    for c in C:
        p = c["reg"].get("parada")
        if p:
            s = env(p["evento"]["yaw"] + p["evento"]["he_mapa"]); sumas.append((c["nombre"], c["sentido"], round(s, 2)))
            assert abs(env(s - YAW[c["sentido"]])) < 0.06, (c["nombre"], s)
    # --- 2. punto de la puerta [H] -------------------------------------------------------------------------------------
    Q = np.array([[c["engage"]["x"], c["engage"]["y"]] for c in C])
    O, R = circulo(Q); dist = np.linalg.norm(Q - O, axis=1)
    quita1 = np.array([circulo(np.delete(Q, i, 0))[0] for i in range(len(Q))])
    f = np.array([math.cos(math.radians(135.0)), math.sin(math.radians(135.0))]); n = np.array([-f[1], f[0]])
    PA = np.array([[c["reg"]["pose"]["x"], c["reg"]["pose"]["y"]] for c in C if c["sentido"] == "AB"])
    PB = np.array([[c["reg"]["pose"]["x"], c["reg"]["pose"]["y"]] for c in C if c["sentido"] == "BA"])
    Omed = (PA.mean(0) + PB.mean(0)) / 2
    rango = json.load(open(RANGO))["rango"]

    # --- 3. estados ----------------------------------------------------------------------------------------------------
    filas, lado_ok, lado_n, difL, difR = [], 0, 0, [], []
    for c in C:
        r = c["reg"]; p, v, t = r["pose"], r["validez_percepcion"], r["telemetria"]
        yc = YAW[c["sentido"]]
        d, l, th = a_puerta_gen(p["x"], p["y"], p["yaw"], O, yc)
        d_eng = a_puerta_gen(c["engage"]["x"], c["engage"]["y"], 0.0, O, yc)[0]
        dm, lm, _ = a_puerta_gen(p["x"], p["y"], p["yaw"], Omed, yc)
        # mano del marco: ¿mi «izquierda» es la «izquierda» de la pila? Celdas del láser a cada lado del robot frente a clearL/R
        cy, sy = math.cos(math.radians(p["yaw"])), math.sin(math.radians(p["yaw"]))
        izq = der = None
        for (x, y) in r["laser"]["pts"]:
            dx, dy = x - p["x"], y - p["y"]; al, la = dx * cy + dy * sy, -dx * sy + dy * cy
            if abs(al) <= 0.30:
                if la > 0.10: izq = la if izq is None else min(izq, la)
                if la < -0.10: der = -la if der is None else min(der, -la)
        if izq is not None and der is not None and v["clearL_m"] != v["clearR_m"]:
            lado_n += 1; lado_ok += ((izq < der) == (v["clearL_m"] < v["clearR_m"]))
            difL.append(izq - v["clearL_m"]); difR.append(der - v["clearR_m"])
        pc = t.get("pose_cov")
        e = dict(est_d=d, est_l=l, est_theta=th)
        fila = dict(nombre=c["nombre"], dia=c["dia"], sentido=c["sentido"], PairID_manifiesto=c["man"].get("PairID"),
                    con_parada=bool(r.get("parada")), pose_mapa=dict(x=p["x"], y=p["y"], yaw=p["yaw"]),
                    est_d=round(d, 4), est_l=round(l, 4), est_theta=round(th, 2),
                    entradas_que_faltan=FALTAN,
                    lo_que_trae_en_su_lugar=dict(pose_cov_n=None if pc is None else len(pc),
                                                 pose_cov_todo_ceros=None if pc is None else (not any(pc)),
                                                 loc_conf=v.get("loc_conf"), loc_match=v.get("loc_match"),
                                                 clearL_m=v.get("clearL_m"), clearR_m=v.get("clearR_m")),
                    dentro_rango_probado=bool(PO.dentro_rango(e, rango)),
                    comprobaciones=dict(d_en_door_engage=round(d_eng, 3), d_baja_al_acercarse=bool(d_eng > d),
                                        theta_igual_a_menos_he_mapa=(None if not r.get("parada") else
                                                                     bool(abs(env(th + r["parada"]["evento"]["he_mapa"])) < 0.06)),
                                        laser_izq_m=None if izq is None else round(izq, 2), laser_der_m=None if der is None else round(der, 2)),
                    con_origen_punto_medio=dict(est_d=round(dm, 4), est_l=round(lm, 4)))
        filas.append(fila)
    with open(SAL + "/estados_g1.jsonl", "w") as fo:
        for x in filas:
            fo.write(json.dumps(x, ensure_ascii=False) + "\n")

    est = {}
    for s in ("AB", "BA"):
        F = [x for x in filas if x["sentido"] == s]
        est[s] = dict(n=len(F), d=mmm([x["est_d"] for x in F]), l=mmm([x["est_l"] for x in F]), theta=mmm([x["est_theta"] for x in F]),
                      d_punto_medio=mmm([x["con_origen_punto_medio"]["est_d"] for x in F]),
                      l_punto_medio=mmm([x["con_origen_punto_medio"]["est_l"] for x in F]),
                      dentro_rango_probado=sum(x["dentro_rango_probado"] for x in F))
    cruz = [round(a_puerta_gen(x, y, 0.0, O, YAW["BA"])[0], 3) for (x, y) in GEMELO_CRUZADO_BA]
    marco = dict(
        convenio="d = -(p-O)·f ; l = (p-O)·n, n = f girado +90° (izquierda) ; θ = yaw - yaw_cruce (envuelto a ±180°)",
        igual_que_rt_geometria_a_puerta=dict(error_max=peor, probado_con="O del Summit y yaw_cruce = -90°, 4 poses, y de_puerta→a_puerta"),
        yaw_cruce=YAW, eje_medido_en=sumas,
        origen_circulo=dict(x=round(float(O[0]), 4), y=round(float(O[1]), 4), radio=round(R, 4), n=len(Q),
                            dist_min=round(float(dist.min()), 4), dist_max=round(float(dist.max()), 4), dist_desv=round(float(dist.std()), 4),
                            quitando_uno_mueve_el_centro_hasta_m=round(float(np.linalg.norm(quita1 - O, axis=1).max()), 4)),
        origen_punto_medio=dict(x=round(float(Omed[0]), 4), y=round(float(Omed[1]), 4),
                                menos_circulo_eje_m=round(float((Omed - O) @ f), 4), menos_circulo_lado_m=round(float((Omed - O) @ n), 4)),
        por_sentido=est,
        comprobaciones=dict(
            d_baja_al_acercarse="%d de %d" % (sum(x["comprobaciones"]["d_baja_al_acercarse"] for x in filas), len(filas)),
            d_en_door_engage=mmm([x["comprobaciones"]["d_en_door_engage"] for x in filas]),
            theta_igual_a_menos_he_mapa="%d de %d" % (sum(1 for x in filas if x["comprobaciones"]["theta_igual_a_menos_he_mapa"]),
                                                     sum(1 for x in filas if x["con_parada"])),
            gemelo_cruzado_BA_d=cruz,
            lado_laser_frente_a_clearLR="%d de %d cortes: el lado más cercano según las celdas del láser es el mismo que dice clearL_m/clearR_m" % (lado_ok, lado_n),
            laser_menos_clear_izq_m=mmm(difL) if difL else None, laser_menos_clear_der_m=mmm(difR) if difR else None),
        rango_probado=rango)
    json.dump(marco, open(SAL + "/marco_puerta.json", "w"), indent=1, ensure_ascii=False)

    # --- 4. rellenos declarados para la opción «sólo la pose» ----------------------------------------------------------
    cfg = CF.valores(json.load(open(RT + "/config_runtime_p99_D2A.json")))
    M = json.load(open(RT + "/memo_holguras_nav.json"))
    H = []
    for k, vv in M["memo"]:
        if (rango["d"][0] <= k[0] <= rango["d"][1] and rango["l"][0] <= k[1] <= rango["l"][1] and rango["th"][0] <= k[2] <= rango["th"][1]
                and vv[0] is not None and vv[1] is not None):
            H.append(min(vv))
    H.sort()
    pasan = [h for h in H if h >= cfg["holgura_min"]]
    rell = dict(
        origen="covarianza: fracción del límite aprobado del runtime (config_runtime_p99_D2A.json: sigma_pos_max, sigma_yaw_max); "
               "holgura: baja = el umbral de la guarda (holgura_min); media y alta = mediana y máximo de min(izq, der) de la huella del "
               "Summit en el mapa de Nav2 sobre la rejilla densa DENTRO del rango probado (memo_holguras_nav.json), entre las que pasan la guarda",
        limites=dict(sigma_pos_max=cfg["sigma_pos_max"], sigma_yaw_max=cfg["sigma_yaw_max"], holgura_min=cfg["holgura_min"]),
        memo=dict(entradas=len(M["memo"]), en_rango_probado=len(H), pasan_la_guarda=len(pasan),
                  min=H[0] if H else None, mediana=statistics.median(H) if H else None, max=H[-1] if H else None),
        cov={}, holgura={})
    for nom, fr in (("baja", 0.10), ("media", 0.50), ("alta", 0.99)):
        sp, sy = fr * cfg["sigma_pos_max"], fr * cfg["sigma_yaw_max"]
        rell["cov"][nom] = dict(fraccion_del_limite=fr, sigma_pos_m=sp, sigma_yaw_deg=sy, cov_xx=sp * sp / 2, cov_xy=0.0, cov_yy=sp * sp / 2,
                                cov_yawyaw=math.radians(sy) ** 2)
    rell["holgura"] = dict(baja=cfg["holgura_min"], media=round(statistics.median(pasan), 4), alta=round(pasan[-1], 4))
    json.dump(rell, open(SAL + "/rellenos.json", "w"), indent=1, ensure_ascii=False)

    # --- pantalla -------------------------------------------------------------------------------------------------------
    print("convenio = rt/geometria.a_puerta: error máx %.1e" % peor)
    print("eje:", sumas)
    print("origen círculo:", marco["origen_circulo"])
    print("origen punto medio:", marco["origen_punto_medio"])
    for s in ("AB", "BA"):
        print(s, json.dumps(est[s], ensure_ascii=False))
    print("comprobaciones:", json.dumps(marco["comprobaciones"], ensure_ascii=False))
    print("rango probado:", rango)
    print("rellenos:", json.dumps({k: rell[k] for k in ("limites", "memo", "holgura")}, ensure_ascii=False))
    print("cov:", json.dumps(rell["cov"], ensure_ascii=False))
    print("%-11s %s %7s %7s %7s | %s" % ("corte", "st", "d", "l", "theta", "dentro  d_eng  laser izq/der  clearL/R"))
    for x in filas:
        k = x["comprobaciones"]; t = x["lo_que_trae_en_su_lugar"]
        print("%-11s %s %7.3f %7.3f %7.1f | %-5s %6.2f  %s/%s  %s/%s" % (x["nombre"], x["sentido"], x["est_d"], x["est_l"], x["est_theta"],
              x["dentro_rango_probado"], k["d_en_door_engage"], k["laser_izq_m"], k["laser_der_m"], t["clearL_m"], t["clearR_m"]))


if __name__ == "__main__":
    main()
