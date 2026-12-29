#!/usr/bin/env python3
"""Valores por defecto de la interfaz común (§12) · 25-nov-2026 (rehecho tras I161/I162).

Cada valor lleva: de dónde sale ([C] leído en B1 / el banco / el protocolo; [H] propuesta nuestra) y si es «illustrative»
(lo deja abierto el protocolo → valor por defecto DECLARADO, para que lo confirme o cambie Renxi ANTES de evaluar).
Lo que el protocolo deja a los datos (rango probado, límite de incertidumbre «aprobado») se calcula con D2-A por el
procedimiento de rangos_desde_vista(); el valor de aquí es sólo el de antes de tener datos.
Cambiar un valor después de mirar D4 está prohibido (§8): el fichero se congela con su sha junto a las políticas.

I161/I162 (Renxi, 25-nov 16:18–16:21): cómo llega el robot a una posición NO es parte del método ni de los datos. No hay
controlador de alineación ni maniobras: el robot se pone en la posición (teletransporte en simulación, a mano en el robot),
la política decide si se cruza desde ahí, y B1 cruza tal cual. Si una política da una posición objetivo, el robot se pone en
ella del mismo modo y se vuelve a decidir. Los valores de la maniobra (D-RT1) se retiraron: runtime/retirado_D-RT1/.
"""
import json, math

B1_SHA = "49f9eac43769dde82addae1f85aae1651164ed53351d04120e9366020078c8a8"

# --- valores de B1 (A1.yaml) que el runtime usa o informa [C] ---------------------------------------------------------
B1 = dict(
    v_max=0.25,            # velocity_smoother.max_velocity[0] y DWB max_vel_x
    w_max=0.6,             # velocity_smoother.max_velocity[2]
    goal_xy_tol=0.25,      # general_goal_checker.xy_goal_tolerance (sólo informativo)
    goal_yaw_tol=0.25,     # general_goal_checker.yaw_goal_tolerance (rad, 14,3°; sólo informativo)
    holgura_cruce=0.010,   # analiza_v3.HOLG_MIN: regla de cruce congelada con B1 (CRITERIOS_V3 §2)
    t_cruce=30.0,          # analiza_v3.T_PASA (= §5.1 «illustrative 30 s»)
    t_llegada=45.0,        # analiza_v3.T_LLEGA y tope de ensayo.py
    d_clasificacion=0.80,  # §7.3 «illustrative» y ensayo.navega_b1: primera d estimada ≤ 0,80 m
)

DEFECTO = dict(
    # ---------------------------------------------------------------- condiciones comunes de «no cruzar» (§12 Abort)
    max_recolocaciones=dict(v=2, u="posiciones objetivo por ensayo", ilustrativo=True, origen="[H] §12 «re-staging limit», leído desde I161/I162 como el nº máximo de veces que, en un ensayo, la política pide otra posición y el robot se pone en ella (teletransporte / a mano); si al llegar al máximo vuelve a pedir otra → no cruza"),
    holgura_min=dict(v=B1["holgura_cruce"], u="m", ilustrativo=True, origen="[C] = HOLG_MIN de B1 (1 cm), sobre la holgura ESTIMADA (mapa de Nav2 en la pose estimada); §5.1 «validated threshold». También decide si una posición objetivo es una posición válida para el robot (holgura de la huella en el mapa de Nav2 ≥ este valor)"),
    sigma_pos_max=dict(v=math.sqrt(0.0025 + 0.0025), u="m", ilustrativo=True, origen="[C] sqrt(σx²+σy²) de la pose inicial que el arnés da a AMCL (0,0025 m² cada una); se sustituye por el p99 de D2-A (rangos_desde_vista) cuando exista"),
    sigma_yaw_max=dict(v=math.degrees(math.sqrt(0.003)), u="deg", ilustrativo=True, origen="[C] sqrt(0,003 rad²) = 3,14°, la del arnés; ídem p99 de D2-A"),
    fuera_de_rango_no_cruza=dict(v=True, u="bool", ilustrativo=False, origen="[C] §9.5 «exceed the tested ranges»: guarda del runtime para C2.5 (fuera del rango probado de D2-A no dice Cross). NO se aplica a C2 ni a C3: C2 lleva su propia guarda (caja de su entrada) dentro de llm_comun.decide_c2 y de su prompt; C3 no tiene guarda de rango (su límite es la rejilla del mapa)"),
    no_cruzar=dict(v="parar", u="", ilustrativo=False, origen="[C] §12 «stop or retreat»: si el robot va en marcha (salidas a d > 0,80, decididas en la aproximación de B1), se cancela el objetivo de B1 y se para. Sin retroceso: retroceder sería una maniobra nuestra (I161/I162)"),
    # ---------------------------------------------------------------- C2.5 (§12): sólo decide con la posición dada
    c25_busqueda=dict(v=False, u="bool", ilustrativo=False, origen="I161/I162: DESACTIVADA. C2.5 sólo dice cruzar / no cruzar en la posición dada. La «fixed common search or adjustment procedure» de §12 queda como pregunta para Renxi (¿C2.5 propone una posición objetivo o sólo clasifica?). Si dice que sí, se enciende aquí ANTES de evaluar, y el robot se pone en la posición que elija la búsqueda como en cualquier otra"),
    busqueda_paso_d=dict(v=0.15, u="m", ilustrativo=True, origen="[C] paso longitudinal de la rejilla de §7.1 (sólo con c25_busqueda)"),
    busqueda_paso_l=dict(v=0.04, u="m", ilustrativo=True, origen="[C] paso lateral de §7.1 (sólo con c25_busqueda)"),
    busqueda_paso_th=dict(v=4.0, u="deg", ilustrativo=True, origen="[C] paso de rumbo de §7.1 (sólo con c25_busqueda)"),
    busqueda_radio_pasos=dict(v=[1, 2, 2], u="pasos (d, l, θ)", ilustrativo=True, origen="[H] «bounded set of candidate local adjustments»: ±1 paso en d, ±2 en l y en θ (75 candidatos como mucho); sólo con c25_busqueda"),
    # ---------------------------------------------------------------- consenso (§9.4) para C2 y C3 en ejecución
    consenso_k_de_n=dict(v=[[4, 5], [8, 10]], u="k de n llamadas (E0, E1)", ilustrativo=True, origen="[C] §9.4 «at least four of five valid outputs» (E0) y DECISIONES_AUTORRESPONDIDAS 5 / SI_ALGO_NO_SALE §1 (E1: si E0 no da política, una tanda más de 5 con el mismo prompt y 8 de 10). Tiene que ser la misma escalera que llm_comun.ESCALONES_CONSENSO, y el (k, n) de la política congelada uno de éstos: carga.py se niega si no. Los dos prompts describen E0 y E1"),
    # ---------------------------------------------------------------- geometría
    rejilla_objetivo=dict(v=dict(d=[0.40, 1.20, 0.02], l=[-0.20, 0.20, 0.01], th=[-20.0, 20.0, 1.0]), u="m, m, deg", ilustrativo=True,
                          origen="rejilla densa de §11.1, donde caen las posiciones objetivo de C3; sólo la usa precalcula_memo.py para tener las holguras del mapa de Nav2 calculadas de antemano"),
)


def valores(sobrescribe=None):
    v = {k: x["v"] for k, x in DEFECTO.items()}
    v.update(sobrescribe or {})
    return v


def rangos_desde_vista(filas, pct=99.0):
    """Procedimiento ESCRITO ANTES de los datos (I159: nada a mano). Con las filas de la vista D2-A:
    · rango probado por eje = [mín, máx] de est_d, est_l, est_theta (todos los ensayos no excluidos);
    · límites de incertidumbre «aprobados» = percentil `pct` de sqrt(cov_xx+cov_yy) y de sqrt(cov_yawyaw) en grados.
    Lo que devuelve sustituye a los valores de antes de datos y se congela con su sha."""
    import numpy as np
    F = [r for r in filas if all(r.get(k) is not None for k in ("est_d", "est_l", "est_theta", "cov_xx", "cov_yy", "cov_yawyaw"))]
    D = np.array([[r["est_d"], r["est_l"], r["est_theta"]] for r in F], float)
    sp = np.array([math.sqrt(max(r["cov_xx"], 0) + max(r["cov_yy"], 0)) for r in F])
    sy = np.array([math.degrees(math.sqrt(max(r["cov_yawyaw"], 0))) for r in F])
    return dict(rango=dict(d=[float(D[:, 0].min()), float(D[:, 0].max())], l=[float(D[:, 1].min()), float(D[:, 1].max())],
                           th=[float(D[:, 2].min()), float(D[:, 2].max())]),
                sigma_pos_max=float(np.percentile(sp, pct)), sigma_yaw_max=float(np.percentile(sy, pct)),
                n=len(F), procedimiento="rangos_desde_vista(pct=%g) sobre D2-A" % pct)


if __name__ == "__main__":
    print(json.dumps(dict(B1=B1, DEFECTO=DEFECTO), indent=1, ensure_ascii=False))
