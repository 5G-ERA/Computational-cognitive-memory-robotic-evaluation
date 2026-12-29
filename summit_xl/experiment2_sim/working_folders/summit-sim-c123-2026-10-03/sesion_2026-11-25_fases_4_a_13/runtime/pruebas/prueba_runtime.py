#!/usr/bin/env python3
"""Pruebas de la interfaz común con datos SINTÉTICOS (semilla fija) y la geometría real del mapa de Nav2 · 25-nov-2026.

Ningún dato de la recogida: el mapa de Nav2 y el del mundo son geometría (sha comprobado contra gpuedge); los estados, las
etiquetas y el clasificador son inventados. Corre en el Mac con nice:
  cd runtime && nice -n 15 /usr/bin/python3 pruebas/prueba_runtime.py
"""
import json, math, os, shutil, sys, tempfile, time, types
import numpy as np

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, R); sys.path.insert(0, os.path.join(R, "pruebas"))
from rt import geometria as G, politicas as PO, supervisor as S, metricas as ME, config as CF, cat10 as C10
from planta_sintetica import PlantaSintetica, exito_verdad

BASE = os.path.expanduser("~/Documents/_agentes/summit-sim-c123-2026-10-03")
MAPAS = BASE + "/sesion_2026-11-24_linea_base_nav2/detras_puerta/banco/mapas"
NAV = MAPAS + "/rbk_2026_09_17_16_23_20.yaml"
GUIONES = BASE + "/sesion_2026-11-25_recogida_b1/guiones_final"
SEMILLA = 20261125
RES = []


def ok(nombre, cond, detalle=""):
    RES.append(dict(prueba=nombre, pasa=bool(cond), detalle=detalle))
    print(("PASA   " if cond else "NO PASA") + "  " + nombre + ("  · " + str(detalle) if detalle else ""), flush=True)


class ModeloSint:
    """Clasificador INVENTADO con la interfaz de c25_modelo.C25Congelado (probabilidad(X), umbral)."""
    umbral = 0.5

    def probabilidad(self, X):
        X = np.asarray(X, float); d, l, t = X[:, 0], X[:, 1], X[:, 2]
        s = lambda z: 1 / (1 + np.exp(-z))
        return s(60 * (0.05 - np.abs(l + 0.004 * t))) * s(40 * (0.86 - d)) * s(40 * (d - 0.54)) * s(1.0 * (10 - np.abs(t)))


def estado(d, l, t, mapa, cov=(0.0004, 0.0, 0.0004, 0.0003), v=0.0):
    lc, rc = mapa.lados_puerta(d, l, t)
    return dict(est_d=d, est_l=l, est_theta=t, cov_xx=cov[0], cov_xy=cov[1], cov_yy=cov[2], cov_yawyaw=cov[3],
                left_clearance=lc, right_clearance=rc, approach_velocity=v, angular_velocity=0.0)


def ctx_de(e, mapa, cfg, rango):
    return S.contexto(e, mapa, cfg, rango)


def main():
    t_ini = time.time()
    cfg = CF.valores()
    rango = dict(d=[0.47, 0.80], l=[-0.19, 0.19], th=[-18.0, 18.0])        # INVENTADO (el de verdad sale de D2-A)
    mapa = G.MapaNav(NAV); MEMO = os.path.join(R, "pruebas", "memo_holguras_nav.json"); n_memo = mapa.carga_memo(MEMO)

    # 1 · holguras: copia literal frente a analiza_rc.Celdas.lados (con un yaml mínimo: el Mac no tiene PyYAML)
    sys.modules.setdefault("yaml", types.SimpleNamespace(safe_load=lambda f: G._yaml_manual(f.name)))
    os.environ["MUNDO_B1"] = MAPAS + "/mapa_25mm_vano.yaml"
    sys.path.insert(0, GUIONES)
    import analiza_rc
    ref = analiza_rc.Celdas(NAV); rng = np.random.default_rng(SEMILLA); dif = 0.0
    for _ in range(300):
        d, l, t = rng.uniform(0.40, 1.20), rng.uniform(-0.20, 0.20), rng.uniform(-20, 20)
        a = mapa.lados_puerta(d, l, t); b = ref.lados(*G.de_puerta(d, l, t))
        dif = max(dif, max(abs((x or 0) - (y or 0)) for x, y in zip(a, b)))
    ok("holgura izq/der = analiza_rc.Celdas.lados en 300 poses al azar", dif == 0.0, "dif máx %.6f m" % dif)
    # holgura de barrido de una pose = min(izq, der) cuando hay obstáculo cerca
    dif = 0.0
    for _ in range(200):
        d, l, t = rng.uniform(0.45, 0.85), rng.uniform(-0.18, 0.18), rng.uniform(-18, 18)
        a = min(x for x in mapa.lados_puerta(d, l, t) if x is not None); b = mapa.holgura_barrido([G.de_puerta(d, l, t)])
        if a < 0.2:
            dif = max(dif, abs(round(b, 4) - a))
    ok("holgura de barrido de 1 pose = min(izq, der) (holguras < 0,2 m)", dif <= 1e-4, "dif máx %.6f m" % dif)

    # 2 · rasgos de C2.5 = c25_comun.rasgos
    sys.path.insert(0, os.path.join(R, "..", "c25"))
    try:
        import c25_comun
        E = [estado(rng.uniform(0.5, 0.8), rng.uniform(-0.15, 0.15), rng.uniform(-15, 15), mapa,
                    cov=(rng.uniform(1e-4, 4e-3), 0.0, rng.uniform(1e-4, 4e-3), rng.uniform(1e-4, 4e-3))) for _ in range(50)]
        ok("rasgos_c25 = c25_comun.rasgos (F_C25_V1)", np.allclose(PO.rasgos_c25(E), c25_comun.rasgos(E)))
    except ImportError as ex:
        ok("rasgos_c25 = c25_comun.rasgos", False, "no se importa c25_comun: %s" % ex)

    # 3 · I161/I162: sin maniobras. Una posición objetivo sólo tiene que ser una posición válida para el robot (la huella deja
    #     ≥ holgura_min en el mapa de Nav2); cómo se llega no es parte del método (teletransporte / a mano)
    ok("sin controlador de alineación: rt/alineacion.py ya no existe y nada lo importa",
       not os.path.exists(os.path.join(R, "rt", "alineacion.py")) and
       not any("alineacion" in open(os.path.join(R, "rt", f)).read().replace("alineación", "") for f in os.listdir(os.path.join(R, "rt")) if f.endswith(".py")))
    ok("colocable: pose centrada (0,65, 0, 0°) → posición válida", PO.colocable(mapa, (0.65, 0.0, 0.0), cfg))
    ok("colocable: dentro del marco desplazada 0,25 m → no es una posición válida", not PO.colocable(mapa, (0.20, 0.25, 0.0), cfg))

    # 4 · posiciones válidas sobre la rejilla de diseño de §7.1, contra el mapa de Nav2 [M de geometría, no de desenlace]
    DV = [0.50, 0.65, 0.80]; LV = [round(-0.16 + 0.04 * j, 2) for j in range(9)]; TV = [-16.0 + 4 * k for k in range(9)]
    col = {(d, l, t): PO.colocable(mapa, (d, l, t), cfg) for d in DV for l in LV for t in TV}
    por_d = {d: "%d/%d" % (sum(col[k] for k in col if k[0] == d), sum(1 for k in col if k[0] == d)) for d in DV}
    ok("posiciones de la rejilla de diseño válidas para el robot (mapa de Nav2)", True, "válidas/total por d: %s" % por_d)
    json.dump({"%.2f_%+.2f_%+.0f" % k: v for k, v in col.items()}, open(os.path.join(R, "pruebas", "colocable_rejilla.json"), "w"))

    # 5 · guardas comunes
    e = estado(0.65, 0.0, 0.0, mapa)
    ok("guarda: estado limpio no aborta", S.guardas(e, cfg) is None, S.guardas(e, cfg))
    e2 = dict(e, cov_xx=0.01, cov_yy=0.01)
    ok("guarda: incertidumbre de posición > límite → Abort", "uncertainty" in (S.guardas(e2, cfg) or ""), S.guardas(e2, cfg))
    e3 = dict(e, cov_yawyaw=0.01)
    ok("guarda: incertidumbre de rumbo > límite → Abort", "uncertainty" in (S.guardas(e3, cfg) or ""))
    e4 = dict(e, left_clearance=0.005)
    ok("guarda: holgura < 1 cm → Abort", "clearance" in (S.guardas(e4, cfg) or ""), S.guardas(e4, cfg))
    e5 = dict(e, left_clearance=None, right_clearance=None)
    ok("guarda: sin holgura → Abort (conservador)", "unavailable" in (S.guardas(e5, cfg) or ""))

    # 6 · C2.5: sólo decide con la posición dada (I161/I162); la búsqueda de §12 está desactivada (pregunta para Renxi)
    C25 = PO.PoliticaC25(ModeloSint())
    e = estado(0.65, 0.0, 0.0, mapa); d = C25.decide(e, ctx_de(e, mapa, cfg, rango))
    ok("C2.5: estado aceptado → Cross", d["accion"] == PO.CROSS, d["motivo"])
    e = estado(0.65, 0.12, 0.0, mapa); d = C25.decide(e, ctx_de(e, mapa, cfg, rango))
    ok("C2.5 sin búsqueda (por defecto): no aceptado → Abort, sin posición objetivo", d["accion"] == PO.ABORT and d["objetivo"] is None, d["motivo"])
    cfg_b = dict(cfg, c25_busqueda=True)
    d = C25.decide(e, ctx_de(e, mapa, cfg_b, rango))
    C = C25.candidatos(e, ctx_de(e, mapa, cfg_b, rango)); P = C25.p([PO.estado_en(c, e, mapa) for c in C])
    val = [(P[i], C[i]) for i in range(len(C)) if P[i] >= 0.5 and PO.colocable(mapa, C[i], cfg)]
    mejor = max(val, key=lambda z: z[0]) if val else None
    ok("C2.5 con búsqueda (si Renxi la pide): Target al candidato válido de mayor p (fuerza bruta)",
       d["accion"] == PO.TARGET and mejor is not None and abs(d["p_objetivo"] - mejor[0]) < 1e-12,
       "%s → %s p=%.3f · %d candidatos" % (PO.pose_de(e), d.get("objetivo"), d.get("p_objetivo", float("nan")), len(C)))
    ok("C2.5 con búsqueda: candidatos dentro del radio (1, 2, 2 pasos) y del rango", all(abs(c[0] - 0.65) <= 0.15 + 1e-9 and abs(c[1] - 0.12) <= 0.08 + 1e-9 and abs(c[2]) <= 8 + 1e-9 for c in C) and len(C) <= 75, len(C))
    d = C25.decide(e, ctx_de(e, mapa, dict(cfg_b, holgura_min=1.0), rango))
    ok("C2.5 con búsqueda: ningún candidato es una posición válida → Abort «no safe accepted state»", d["accion"] == PO.ABORT and "reached" in d["motivo"], d["motivo"])
    e = estado(0.65, 0.0, 0.0, mapa); ef = dict(e, est_theta=19.5)      # aceptado por el modelo? θ fuera del rango
    d = C25.decide(ef, ctx_de(ef, mapa, cfg, rango))
    ok("C2.5: fuera del rango probado nunca Cross", d["accion"] != PO.CROSS, "%s · %s" % (d["accion"], d["motivo"]))

    # 7 · C2 y C3 en ejecución = llm_comun (O-2): el runtime carga politica_consenso_C*.json y no añade reglas
    import llm_comun as LC
    from rt import carga as CA
    sys.path.insert(0, os.path.join(PO.LLM_DIR, "pruebas"))
    import sintetico as SL                                   # las salidas sintéticas de la pieza llm/ (formato del prompt)
    rejc3 = LC.Rejilla()
    salidas_c3 = {str(k): SL.c3_buena(dl) for k, dl in enumerate((0.0, 0.004, -0.004, 0.008, 0.002), 1)}
    td7 = tempfile.mkdtemp(prefix="o2_", dir=os.path.join(R, "pruebas"))
    f3 = os.path.join(td7, "politica_consenso_C3.json"); json.dump(LC.ConsensoC3(salidas_c3, rejc3).a_json(), open(f3, "w"))
    P3, _, inf3 = CA.carga("C3", [f3], cfg, rango, estricto=False)
    ok("C3: carga el fichero de consenso con ida y vuelta (celdas = las que dan sus 5 salidas)", inf3[0]["ida_y_vuelta"], inf3[0]["semantica"])
    e = estado(0.70, 0.0, 0.0, mapa); d = P3.decide(e, ctx_de(e, mapa, cfg, rango))
    ok("C3: celda de cruce de consenso → Cross", d["accion"] == PO.CROSS, d["motivo"])
    e = estado(0.65, 0.12, 0.0, mapa); d = P3.decide(e, ctx_de(e, mapa, cfg, rango))
    ok("C3: fuera → Target a la posición objetivo de consenso (la de llm_comun, sin búsqueda propia)", d["accion"] == PO.TARGET
       and d["objetivo"] == tuple(P3.C.objetivo[v] for v in ("est_d", "est_l", "est_theta")), (d["objetivo"], d["motivo"]))
    d = P3.decide(e, ctx_de(e, mapa, dict(cfg, holgura_min=1.0), rango))
    ok("C3: posición objetivo que no es una posición válida para el robot → Abort «no safe accepted state»", d["accion"] == PO.ABORT and "reached" in d["motivo"], d["motivo"])
    e = estado(0.83, 0.0, 0.0, mapa)                        # d fuera del rango probado (0,47–0,80), dentro de la región
    d = P3.decide(e, ctx_de(e, mapa, cfg, rango))
    ok("C3: sin guarda de rango probado (el prompt de C3 no la tiene): celda de cruce fuera del rango → Cross",
       d["accion"] == PO.CROSS and not PO.dentro_rango(e, rango), d["motivo"])
    e = estado(0.70, 0.004, 0.4, mapa)                      # se evalúa en la celda (0,70, 0,00, 0°), no en el continuo
    ok("C3: decide en la celda más cercana (= llm_comun.ConsensoC3.decide)", P3.decide(e, ctx_de(e, mapa, cfg, rango))["celda"] == rejc3.indice(e))
    q = json.load(open(f3)); q["acepta"] = q["acepta"][1:]; f3m = os.path.join(td7, "politica_consenso_C3_tocada.json"); json.dump(q, open(f3m, "w"))
    try:
        CA.carga("C3", [f3m], cfg, rango, estricto=False); ok("C3: fichero tocado (una celda menos de cruce) → no se carga", False)
    except ValueError:
        ok("C3: fichero tocado (una celda menos de cruce) → no se carga", True)
    # C3 sin posición objetivo (I161/I162: la otra opción, mismo peso): fuera del cruce → no cruza, nunca Target
    salidas_c3n = {str(k): SL.c3_buena(dl, sin_objetivo=True) for k, dl in enumerate((0.0, 0.004, -0.004, 0.008, 0.002), 1)}
    f3n = os.path.join(td7, "politica_consenso_C3_sin.json"); json.dump(LC.ConsensoC3(salidas_c3n, rejc3).a_json(), open(f3n, "w"))
    P3n = CA.carga("C3", [f3n], cfg, rango, estricto=False)[0]
    acc = [P3n.decide(x, ctx_de(x, mapa, cfg, rango))["accion"] for x in (estado(0.70, 0.0, 0.0, mapa), estado(0.65, 0.12, 0.0, mapa), estado(1.5, 0.0, 0.0, mapa))]
    ok("C3 sin posición objetivo: cruce → Cross; fuera o sin celda → Abort, nunca Target", acc == [PO.CROSS, PO.ABORT, PO.ABORT], acc)
    # C2 con la caja de su entrada; consenso 4 de 5 por estado
    caja = dict(est_d=[0.46, 0.80], est_l=[-0.18, 0.18], est_theta=[-17.0, 17.0])
    def pol_c2(deltas, nombre, sin=()):
        f = os.path.join(td7, nombre); json.dump(LC.ConsensoC2({str(k): SL.c2_buena(x, sin_objetivo=(k in sin)) for k, x in enumerate(deltas, 1)}, caja).a_json(), open(f, "w"))
        return CA.carga("C2", [f], cfg, rango, estricto=False)[0]
    P2 = pol_c2((0.0, 0.004, -0.004, 0.008, 0.002), "politica_consenso_C2.json")
    e = estado(0.65, 0.01, 2.0, mapa); d = P2.decide(e, ctx_de(e, mapa, cfg, rango))
    ok("C2: estado que cruzan ≥ 4 → Cross", d["accion"] == PO.CROSS and d["votos_acepta"] >= 4, d["motivo"])
    e = estado(0.65, 0.12, 0.0, mapa); d = P2.decide(e, ctx_de(e, mapa, cfg, rango))
    ok("C2: si ≥ 4 dan posición objetivo → Target a su mediana (d se mantiene: valor null)", d["accion"] == PO.TARGET and d["objetivo"] == (0.65, 0.0, 0.0), d["objetivo"])
    d = pol_c2((0.0, 0.004, -0.004, 0.008, 0.002), "c2_4obj.json", sin=(5,)).decide(e, ctx_de(e, mapa, cfg, rango))
    ok("C2: 4 de 5 dan posición objetivo (una null) → Target a la mediana de esas 4", d["accion"] == PO.TARGET and d["votos_objetivo"] == 4 and d["objetivo"] == (0.65, 0.0, 0.0), (d["accion"], d.get("votos_objetivo")))
    d = pol_c2((0.0, 0.004, -0.004, 0.008, 0.002), "c2_3obj.json", sin=(4, 5)).decide(e, ctx_de(e, mapa, cfg, rango))
    ok("C2: sólo 3 de 5 dan posición objetivo y ninguna cruza → no cruza (Abort), sin posición", d["accion"] == PO.ABORT and d["objetivo"] is None, (d["accion"], d.get("votos_objetivo")))
    e = estado(0.65, -0.05, 17.5, mapa); d = P2.decide(e, ctx_de(e, mapa, cfg, rango))   # cross_when cierto (|l+0,003θ| = 0,0025)
    ok("C2: fuera de SU caja probada (θ 17,5 > 17) nunca Cross, aunque cross_when se cumpla", d["accion"] != PO.CROSS
       and all(LC.evalua(o["cross_when"], e) for o in P2.C.P.values()), d["motivo"])
    e = estado(0.65, 0.035, 0.0, mapa)                      # |l + 0,003θ| = 0,035: cruzan las de umbral ≥ 0,036
    ok("consenso: 3 de 5 cruzan → no Cross", pol_c2((0.0, 0.004, -0.004, -0.008, -0.006), "c3de5.json").decide(e, ctx_de(e, mapa, cfg, rango))["accion"] != PO.CROSS)
    ok("consenso: 4 de 5 cruzan → Cross", pol_c2((0.0, 0.004, 0.004, -0.008, 0.002), "c4de5.json").decide(e, ctx_de(e, mapa, cfg, rango))["accion"] == PO.CROSS)
    e = dict(estado(0.65, 0.0, 0.0, mapa), cov_xx=0.02)
    ok("C2: ≥ 4 abortan (abort_when) → Abort", P2.decide(e, ctx_de(e, mapa, cfg, rango))["accion"] == PO.ABORT)
    try:
        LC.ConsensoC2({str(k): SL.c2_buena(0.0) for k in (1, 2, 3)}, caja); ok("consenso: < 4 válidas no se congela", False)
    except LC.SinConsenso:
        ok("consenso: < 4 válidas no se congela", True)
    try:
        CA.carga("C2", [os.path.join(td7, "politica_consenso_C2.json")], dict(cfg, consenso_k_de_n=[[3, 5]]), rango, estricto=False); ok("carga: escalera del runtime ≠ la de llm_comun → se niega", False)
    except SystemExit:
        ok("carga: escalera del runtime ≠ la de llm_comun → se niega", True)
    shutil.rmtree(td7, ignore_errors=True)

    # 9 · supervisor sobre la planta sintética (I161/I162: colocar = teletransporte; sin maniobras)
    def corre(pol, inicio, cfg_=None, **kw):
        c = cfg_ or cfg
        pl = PlantaSintetica(mapa, c, inicio, rng=np.random.default_rng(SEMILLA), **kw)
        return S.episodio(pol, pl, mapa, c, rango, reloj=pl.reloj), pl
    acc = lambda r: [x["accion"] for x in r["decisiones"]]
    r, _ = corre(PO.PoliticaB1(), (0.95, 0.12, 0.0))
    ok("supervisor B1: Cross en la 1.ª decisión, sin recolocar", r["resultado"] == "Cross" and len(r["decisiones"]) == 1 and r["n_recolocaciones"] == 0)
    r, pl = corre(C25, (0.65, 0.12, 0.0))
    ok("supervisor C2.5 (sin búsqueda): no aceptado → Abort en la 1.ª decisión, sin recolocar", r["resultado"] == "Abort" and acc(r) == ["Abort"] and r["n_recolocaciones"] == 0, acc(r))
    r, pl = corre(P3, (0.65, 0.12, 0.0))
    ok("supervisor C3: Target → el robot se pone en la posición objetivo → Cross", r["resultado"] == "Cross" and r["n_recolocaciones"] == 1
       and acc(r) == ["Target", "Cross"] and ("coloca", tuple(round(P3.C.objetivo[v], 4) for v in ("est_d", "est_l", "est_theta"))) in pl.log, acc(r))
    ok("supervisor: el cruce sintético sale con éxito desde la posición objetivo", r["cruce"]["exito_sintetico"], r["cruce"]["desde"])
    r, _ = corre(C25, (0.65, 0.12, 0.0), cfg_=dict(cfg, c25_busqueda=True))
    ok("supervisor C2.5 con búsqueda (si Renxi la pide): Target → Cross", r["resultado"] == "Cross" and acc(r) == ["Target", "Cross"], acc(r))
    r, _ = corre(P3, (0.65, 0.12, 0.0), deriva=(0.0, 0.12, 0.0))
    ok("supervisor: la posición en la que queda el robot nunca es de cruce → no cruza al llegar al máximo de recolocaciones",
       r["resultado"] == "Abort" and "re-staging" in r["motivo_fin"] and r["n_recolocaciones"] == cfg["max_recolocaciones"], (r["motivo_fin"], r["n_recolocaciones"]))
    r, _ = corre(P3, (0.65, 0.12, 0.0), choque_al_colocar=True)
    ok("supervisor: choque al colocar en la posición objetivo → no cruza («no safe accepted state»), cuenta para la política",
       r["resultado"] == "Abort" and "reached" in r["motivo_fin"] and not r["sistema"], r["motivo_fin"])
    r, _ = corre(P3, (0.65, 0.12, 0.0), tele_falla=True)
    ok("supervisor: el teletransporte no llega → fallo del sistema (fuera del denominador)", r["resultado"] == "Abort" and r["sistema"], r["motivo_fin"])
    r, _ = corre(P3, (0.65, 0.01, 2.0), cov=(0.01, 0.0, 0.01, 0.0003))
    ok("supervisor: incertidumbre alta en la 1.ª decisión → Abort aunque la política aceptaría", r["resultado"] == "Abort" and "uncertainty" in r["motivo_fin"])
    r, pl = corre(P3, (0.95, 0.12, 0.0))
    ok("supervisor: salida a d > 0,80 → decide en la aproximación de B1, para y se pone en la posición objetivo",
       acc(r) == ["Target", "Cross"] and r["decisiones"][0]["estado"]["approach_velocity"] > 0 and [x[0] for x in pl.log][:3] == ["arranca_cruce", "para", "coloca"], [x[0] for x in pl.log])
    r1, _ = corre(P3, (0.95, 0.10, 4.0), error_colocacion=0.01); r2, _ = corre(P3, (0.95, 0.10, 4.0), error_colocacion=0.01)
    lim = lambda r: json.dumps([{k: v for k, v in x.items() if k != "t"} for x in r["decisiones"]], sort_keys=True, default=str)
    ok("supervisor: determinista con la misma semilla", lim(r1) == lim(r2))
    ok("§13.2: «alignment time» no aplica y no se informa; «re-staging count» = recolocaciones",
       "t_alineacion" not in ME.MEDIDAS_13_2 and "n_recolocaciones" in ME.MEDIDAS_13_2 and "alignment time" in ME.NO_APLICA_13_2)

    # 10 · tanda sintética completa + métricas de §13.1 y §13.2
    rs = np.random.default_rng(SEMILLA + 1); filas = []; tiempos = []; ys = {"B1": [], "C2.5": [], "C3": []}; yv = []; cel = []
    for i in range(60):
        ini = (float(rs.choice([0.50, 0.65, 0.80, 0.95, 1.10])), float(rs.choice(LV)), float(rs.choice(TV)))
        sesgo = (rs.uniform(-0.02, 0.02), rs.uniform(-0.02, 0.02), rs.uniform(-1.5, 1.5))
        if min(x for x in mapa.lados_puerta(*ini) if x is not None) <= 0:
            continue
        for nom, pol in (("B1", PO.PoliticaB1()), ("C2.5", C25), ("C3", P3)):
            t0 = time.time(); r, pl = corre(pol, ini, sesgo=sesgo, error_colocacion=0.005); tiempos.append(time.time() - t0)
            ec = None if r["resultado"] == "Abort" else dict(success_label=r["cruce"]["exito_sintetico"], choque=False, crossing_time=20.0,
                                                           minimum_clearance=0.05, replanning_count=0, recovery_count=0, oscillation_count=0, failure_category=None if r["cruce"]["exito_sintetico"] else 3)
            r.update(trial_id="S%03d" % i, celda=i // 2)
            filas.append(ME.fila_lazo(r, ec, cat10=C10.sin_senal())); ys[nom].append(int(r["decisiones"][0]["accion"] == PO.CROSS))   # RONDA 7: cat. 10
        dd = min(ini[0], 0.7999); yv.append(int(exito_verdad(dd + sesgo[0], ini[1] + sesgo[1], ini[2] + sesgo[2]))); cel.append(i // 2)
    L = ME.lazo(filas, n_boot=300, _prueba=True); PA = ME.pareadas(filas, _prueba=True)   # RONDA 8: sólo desde informe_fase8 o una batería
    ok("§13.2: resumen por política con IC por celdas", set(L) == {"B1", "C2.5", "C3"} and all("ic95_celdas" in L[k] for k in L),
       {k: round(L[k]["exito_seguro"]["media"], 3) for k in L})
    # RONDA 18 (§21 del protocolo del 24-nov): Holm sobre las 6 secundarias por parejas; todas en la familia, con p_holm
    ok("§13.2: comparaciones pareadas con Holm (RONDA 18: las de la familia, todas secundarias, con su p de Holm)",
       PA and all(v.get("familia") == "secundaria" and v.get("p_holm") is not None for v in PA.values()),
       {k: (None if v["p_holm"] is None else round(v["p_holm"], 3), v.get("familia")) for k, v in PA.items()})
    O = ME.offline(yv, ys, p_c25=None, cat=[None if y else 3 for y in yv], celda=cel, n_boot=200)
    ok("§13.1: métricas offline con las definiciones de c25_comun", all(k in O["C2.5"] for k in ("precision_equilibrada", "tasa_fp_inseguros")) and "acuerdo_C3_C2.5" in O)
    ok("tiempo de decisión por episodio sintético", True, "mediana %.2f s, máx %.2f s (%d episodios)" % (np.median(tiempos), max(tiempos), len(tiempos)))
    ok("McNemar exacto: 0/10 discordantes en un sentido → p = 2·0,5^10", abs(ME.mcnemar_exacto([1] * 10 + [0] * 5, [0] * 10 + [0] * 5)["p"] - 2 * 0.5 ** 10) < 1e-12)
    ok("Holm: p = (0,01, 0,04, 0,03) → (0,03, 0,06, 0,06)", ME.holm(dict(a=0.01, b=0.04, c=0.03)) == dict(a=0.03, c=0.06, b=0.06))

    # 10b · rango probado y límite de incertidumbre desde la vista (procedimiento de config.rangos_desde_vista)
    rv = np.random.default_rng(SEMILLA + 2)
    F = [dict(est_d=float(rv.uniform(0.47, 0.80)), est_l=float(rv.uniform(-0.2, 0.2)), est_theta=float(rv.uniform(-18, 18)),
              cov_xx=float(rv.uniform(1e-4, 2e-3)), cov_yy=float(rv.uniform(1e-4, 2e-3)), cov_yawyaw=float(rv.uniform(1e-4, 2e-3))) for _ in range(318)]
    F.append(dict(F[0], est_d=None))
    RV = CF.rangos_desde_vista(F)
    sp = [math.sqrt(f["cov_xx"] + f["cov_yy"]) for f in F[:-1]]
    ok("rangos_desde_vista: mín/máx por eje y p99 de la incertidumbre (filas sin dato fuera)",
       RV["n"] == 318 and RV["rango"]["d"] == [min(f["est_d"] for f in F[:-1]), max(f["est_d"] for f in F[:-1])]
       and abs(RV["sigma_pos_max"] - float(np.percentile(sp, 99))) < 1e-12, {k: RV[k] for k in ("n", "sigma_pos_max", "sigma_yaw_max")})

    # 11 · guarda de D4. Desde O-8 (25-nov, ~15:50) el manifiesto es el de evaluación final de d4/lector_d4.py (marca
    #      «EVALUACIÓN FINAL CONGELADA», las cuatro condiciones, runtime y código de evaluación) y el registro apunta
    #      también las negativas: por eso se cuentan los resultados de las líneas y no el número de líneas.
    with tempfile.TemporaryDirectory() as td:
        LD = ME._lector_d4()
        pols = []
        for c in ("b1", "c2", "c25", "c3", "rt"):
            p = os.path.join(td, c + ".json"); open(p, "w").write('{"%s": 1}' % c); pols.append(p)
        d4 = os.path.join(td, "falso.jsonl"); open(d4, "w").write('{"x": 1}\n')
        man = os.path.join(td, "man.json"); acc = os.path.join(td, "acc.jsonl")
        congela = lambda: LD.escribe_congelado(man, "PRUEBA sintética", td, "0" * 64,
                                               {"B1": [pols[0]], "C2": [pols[1]], "C2.5": [pols[2]], "C3": [pols[3]]},
                                               [pols[4]], [os.path.join(R, "rt", "metricas.py")])
        congela(); open(pols[1], "w").write('{"c2": 2}')          # una política cambia después de congelar
        try:
            ME.abre_d4(d4, man, acc); ok("D4: manifiesto que no casa → no se abre", False)
        except SystemExit:
            ok("D4: manifiesto que no casa → no se abre", True)
        congela()
        X = ME.abre_d4(d4, man, acc)
        ok("D4: manifiesto que casa → se abre y se apunta el acceso",
           X == [{"x": 1}] and [json.loads(l)["resultado"] for l in open(acc)] == ["denegada", "abierta"])

    mapa.guarda_memo(MEMO)
    n_ok = sum(r["pasa"] for r in RES)
    resumen = dict(hora=ME.hora(), pasan=n_ok, total=len(RES), segundos=round(time.time() - t_ini, 1), semilla=SEMILLA, pruebas=RES)
    json.dump(resumen, open(os.path.join(R, "pruebas", "resultado_pruebas.json"), "w"), indent=1, ensure_ascii=False, default=str)
    print("\n%d de %d pasan · %.1f s" % (n_ok, len(RES), time.time() - t_ini))
    sys.exit(0 if n_ok == len(RES) else 1)


if __name__ == "__main__":
    main()
