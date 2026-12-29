#!/usr/bin/env python3
"""Las políticas detrás de UNA interfaz (§12): decide(estado, ctx) → Decision(Cross | Target | Abort) · 25-nov-2026,
rehecho tras I161/I162 (Renxi, 16:18–16:21).

estado = dict con la información del robot en el instante de decisión (campos de la vista de política, vista_politica.py)
  [C]. Las políticas leen VARS: est_d, est_l, est_theta, cov_xx, cov_xy, cov_yy, cov_yawyaw, left_clearance,
  right_clearance. Nada de verdad, nada posterior. O5 (revisión I161/I162): approach_velocity y angular_velocity ya no
  son entrada de C2 (C2.5 tampoco las usa); la planta las sigue dando y el supervisor las registra (REGISTRO), nada más.

Acciones (I161/I162: cómo llega el robot a una posición NO es parte del método ni de los datos):
  Cross  · B1 cruza desde la posición en la que está, tal cual.
  Target · no cruza desde aquí; la política da una POSICIÓN objetivo (d, l, θ estimados). El robot se pone en ella como en
           cualquier posición del experimento (teletransporte en simulación, a mano en el robot) y se vuelve a decidir.
           Sólo C2 y C3 (y C2.5 si Renxi pide la búsqueda de §12; hoy desactivada).
  Abort  · no cruza (§12 «Abort»: parar; sin retroceso).

C2 y C3 (O-2): NO hay semántica propia del runtime. PoliticaLLM ejecuta llm_comun.ConsensoC2 / ConsensoC3 (la regla de los
prompts, el consenso de §9.4 —E0 4 de 5 o, si E0 no dio política, E1 8 de 10—, la guarda de rango de C2 y la evaluación en celda de C3, en un solo sitio:
../../llm/llm_comun.py). Lo único que añade es lo que el prompt atribuye al runtime fijo: una posición objetivo que no es
una posición válida para el robot (la huella no deja la holgura mínima en el mapa de Nav2) → Abort.

RONDA 3 (3-dic-2026): C2 y C3 preguntan al modelo en cada frontera (rt/politicas_r3.py). PoliticaLLM y PoliticaC25 se quedan aquí
sin usar: en la ronda 3 no hay políticas congeladas ni C2.5 (no se copian llm/ ni c25/). «colocable» mide con la caja declarada
del mapa (la del G1).
"""
import math, os, sys
import numpy as np
from . import geometria as G

LLM_DIR = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "llm"))
if LLM_DIR not in sys.path:
    sys.path.insert(0, LLM_DIR)


def llm_comun():
    """llm/llm_comun.py (Python puro), sólo para C2 y C3: en el banco se copia junto a runtime/, como c25/."""
    import llm_comun as LC
    assert tuple(LC.VARS_C2) == VARS, "las 9 variables de entrada no casan entre llm_comun y el runtime"
    return LC

VARS = ("est_d", "est_l", "est_theta", "cov_xx", "cov_xy", "cov_yy", "cov_yawyaw", "left_clearance", "right_clearance")
UNIDADES = dict(est_d="m", est_l="m", est_theta="deg", cov_xx="m2", cov_xy="m2", cov_yy="m2", cov_yawyaw="rad2",
                left_clearance="m", right_clearance="m")
# Lo que el supervisor apunta de cada decisión: VARS + las velocidades de odometría (análisis: p. ej. si la decisión se
# tomó en marcha o parado). Ninguna política las lee.
REGISTRO = VARS + ("approach_velocity", "angular_velocity")
CROSS, TARGET, ABORT = "Cross", "Target", "Abort"


class Decision(dict):
    def __init__(self, accion, motivo, objetivo=None, **extra):
        super().__init__(accion=accion, motivo=motivo, objetivo=objetivo, **extra)


# ------------------------------------------------------------------------------------------------ rango probado
def dentro_rango(e, rango, tol_pos=0.0, tol_deg=0.0):
    return (rango["d"][0] - tol_pos <= e["est_d"] <= rango["d"][1] + tol_pos and
            rango["l"][0] - tol_pos <= e["est_l"] <= rango["l"][1] + tol_pos and
            rango["th"][0] - tol_deg <= e["est_theta"] <= rango["th"][1] + tol_deg)


def estado_en(pose, e_actual, mapa):
    """Estado que tendría el robot PARADO en `pose` (d, l, θ): covarianza la actual, holguras del mapa de Nav2 en esa
    pose (misma función que la vista), velocidades 0 (sólo para el registro). Sólo lo usa la búsqueda de C2.5
    (desactivada)."""
    lc, rc = mapa.lados_puerta(*pose)
    return dict(e_actual, est_d=float(pose[0]), est_l=float(pose[1]), est_theta=float(pose[2]), left_clearance=lc,
                right_clearance=rc, approach_velocity=0.0, angular_velocity=0.0)


def pose_de(e):
    return (e["est_d"], e["est_l"], e["est_theta"])


def colocable(mapa, pose, cfg):
    """¿Es `pose` una posición válida para el robot? La huella sin padding en esa pose deja ≥ holgura_min a los dos lados
    en el mapa de Nav2 (información del robot, la misma función que la vista). No dice nada de cómo se llega: en simulación
    se teletransporta, en el robot se coloca a mano (I161/I162).
    RONDA 3 (3-dic, revisión del plan, grave 4): la huella es la caja que DECLARA el mapa (rt/huella_g1.MapaHuella; en el bucle
    de la ronda 3, la del G1, la misma para C2 y C3). Un mapa sin caja declarada (un MapaNav a secas, con la del Summit) no vale."""
    if getattr(mapa, "huella", None) is None:
        raise ValueError("colocable: el mapa no declara su caja (mapa.huella); usa rt/huella_g1.MapaHuella")
    lc, rc = mapa.lados_puerta(*pose)
    h = [x for x in (lc, rc) if x is not None]
    return bool(h) and min(h) >= cfg["holgura_min"]


# ------------------------------------------------------------------------------------------------ políticas
class PoliticaB1:
    """B1 sin política (§2.1): cruza siempre."""
    nombre = "B1"

    def decide(self, e, ctx):
        return Decision(CROSS, "B1 sin política")


class PoliticaLLM:
    """C2 o C3 congelada: ejecuta la decisión de llm_comun.ConsensoC2 / ConsensoC3 tal cual (O-2, I161/I162)."""

    def __init__(self, consenso, nombre):
        self.C = consenso; self.nombre = nombre

    def decide(self, e, ctx):
        d = self.C.decide(e)
        extra = {k: d[k] for k in ("votos_acepta", "votos_abort", "votos_objetivo", "celda", "por_llamada") if k in d}
        if d["accion"] == "abort":
            return Decision(ABORT, "no cruza: política (%s)" % d.get("motivo", "consenso"), **extra)
        if d["accion"] == "cross":
            return Decision(CROSS, "estado aceptado (consenso)", **extra)
        if d["accion"] != "target":
            return Decision(ABORT, "sin política (%s)" % d["accion"], **extra)
        t = tuple(float(d["objetivo"][v]) for v in ("est_d", "est_l", "est_theta"))
        if not colocable(ctx.mapa, t, ctx.cfg):
            return Decision(ABORT, "no safe accepted state can be reached (la posición objetivo no es válida para el robot)",
                            objetivo=t, **extra)
        return Decision(TARGET, "posición objetivo de consenso", objetivo=t, **extra)


# --- C2.5 -------------------------------------------------------------------------------------------------------------
def rasgos_c25(estados):
    """F_C25_V1 de c25/c25_comun.py [C]: d, l, θ, s_pos, s_th(°), c_L, c_R. La igualdad con c25_comun.rasgos se prueba."""
    return np.array([[e["est_d"], e["est_l"], e["est_theta"],
                      math.sqrt(max(e["cov_xx"], 0.0) + max(e["cov_yy"], 0.0)),
                      math.degrees(math.sqrt(max(e["cov_yawyaw"], 0.0))),
                      e["left_clearance"] if e["left_clearance"] is not None else np.nan,
                      e["right_clearance"] if e["right_clearance"] is not None else np.nan] for e in estados], float)


class PoliticaC25:
    """C2.5 (§3.2, §12): clasificador congelado (objeto con .probabilidad(X) y .umbral, p. ej. c25_modelo.C25Congelado).
    Desde I161/I162 SÓLO decide con la posición dada: Cross si p ≥ umbral y dentro del rango probado; si no, Abort.
    La búsqueda de §12 («a fixed common search or adjustment procedure») está DESACTIVADA (cfg c25_busqueda = False) y es
    una pregunta para Renxi. Si la enciende: candidatos = puntos de la rejilla de diseño de §7.1 a ≤ (1, 2, 2) pasos en
    (d, l, θ) de la pose estimada, dentro del rango probado; p de cada uno con el robot parado allí (covarianza actual,
    holguras del mapa); gana el de mayor p ≥ umbral que sea una posición válida (empates: más cerca en pasos, luego d, l, θ)
    → Target a esa posición (el robot se pone allí como en cualquier otra); ninguno → Abort."""
    nombre = "C2.5"

    def __init__(self, modelo, rasgos=rasgos_c25):
        self.m = modelo; self.rasgos = rasgos

    def p(self, estados):
        X = self.rasgos(estados)
        out = np.full(len(X), 0.0)
        ok = np.isfinite(X).all(1)                         # sin holgura (None) no se clasifica: p = 0, lo conservador
        if ok.any():
            out[ok] = self.m.probabilidad(X[ok])
        return out

    def candidatos(self, e, ctx):
        c = ctx.cfg; pd, pl, pt = c["busqueda_paso_d"], c["busqueda_paso_l"], c["busqueda_paso_th"]
        rd, rl, rt = c["busqueda_radio_pasos"]
        DV = np.round(0.50 + pd * np.arange(5), 4); LV = np.round(-0.16 + pl * np.arange(9), 4); TV = -16.0 + pt * np.arange(9)
        sel = lambda V, x, paso, r: V[np.abs(V - x) <= r * paso + 1e-9]
        out = [(d, l, t) for d in sel(DV, e["est_d"], pd, rd) for l in sel(LV, e["est_l"], pl, rl) for t in sel(TV, e["est_theta"], pt, rt)]
        return [p for p in out if dentro_rango(dict(est_d=p[0], est_l=p[1], est_theta=p[2]), ctx.rango)]

    def decide(self, e, ctx):
        p0 = float(self.p([e])[0])
        if p0 >= self.m.umbral and (ctx.dentro or not ctx.cfg["fuera_de_rango_no_cruza"]):
            return Decision(CROSS, "p=%.3f ≥ umbral" % p0, p=p0)
        if not ctx.cfg.get("c25_busqueda", False):
            return Decision(ABORT, "no cruza: p=%.3f < umbral%s" % (p0, "" if ctx.dentro else " o fuera del rango probado"), p=p0)
        C = self.candidatos(e, ctx)
        if not C:
            return Decision(ABORT, "no safe accepted state can be reached (sin candidatos en el rango)", p=p0)
        E = [estado_en(c, e, ctx.mapa) for c in C]; P = self.p(E)
        c = ctx.cfg
        pasos = lambda q: (abs(q[0] - e["est_d"]) / c["busqueda_paso_d"] + abs(q[1] - e["est_l"]) / c["busqueda_paso_l"]
                           + abs(q[2] - e["est_theta"]) / c["busqueda_paso_th"])
        orden = sorted(range(len(C)), key=lambda i: (-P[i], pasos(C[i]), C[i][0], C[i][1], C[i][2]))
        for i in orden:
            if P[i] < self.m.umbral:
                break
            if colocable(ctx.mapa, C[i], ctx.cfg):
                return Decision(TARGET, "búsqueda fija: p=%.3f" % P[i], objetivo=tuple(float(x) for x in C[i]),
                                p=p0, p_objetivo=float(P[i]), n_candidatos=len(C))
        return Decision(ABORT, "no safe accepted state can be reached (ningún candidato aceptado es una posición válida)",
                        p=p0, n_candidatos=len(C), n_aceptados=int((P >= self.m.umbral).sum()))
