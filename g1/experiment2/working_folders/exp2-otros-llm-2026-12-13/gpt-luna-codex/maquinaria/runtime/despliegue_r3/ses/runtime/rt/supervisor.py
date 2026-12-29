#!/usr/bin/env python3
"""Supervisor común (§12): el mismo bucle de ejecución para B1, C2, C2.5 y C3 · 25-nov-2026, rehecho tras I161/I162.

I161/I162 (Renxi): el robot está en una posición junto a la puerta y B1 cruza desde ahí. Cómo llega el robot a esa posición
NO es parte del método ni de los datos: en simulación se teletransporta, en el robot lo coloca una persona. No hay
controlador de alineación ni maniobras nuestras (D-RT1 retirado).

Un episodio, sobre una Planta (planta_ros.PlantaROS en el banco; pruebas/planta_sintetica.py en el Mac):

  0. la planta ya puso el robot en la posición de la condición (§7.4 hasta «Run the fixed B1 crossing behaviour»:
     reinicio, molestias, teletransporte, AMCL, costmaps, retardo)
  1. B1 arranca como en la recogida (NavigateToPose a B) y el estado se toma en el instante de clasificación de §7.3
     (primera d ESTIMADA ≤ 0,80 m, o el envío si ya lo está). Así el primer estado de decisión se distribuye como los
     registros de D2/D3/D4 y la evaluación offline de §13.1 y la de lazo cerrado de §13.2 miran el MISMO estado.
  2. DECISIÓN: guardas comunes → política.decide
       Cross  : B1 sigue tal cual desde ahí (no se toca nada).
       Abort  : no cruza: se cancela el objetivo de B1 y se para. Fin.
       Target : no cruza desde aquí: se cancela y se para; el robot se pone en la posición objetivo igual que en una
                posición del experimento (teletransporte / a mano; cuenta 1 recolocación) y se vuelve a 1. Con el
                máximo de recolocaciones ya hecho → no cruza. La decisión siguiente se toma en el INSTANTE de 1, no en
                la posición objetivo: si ésta tiene d > 0,80, B1 lleva el robot hasta 0,80 y se decide allí. Es lo que
                dicen los dos prompts desde O1 (REVISION_I161_I162): «the robot is put at the target position and the
                trial starts again from there; the next decision is taken at the decision instant».
  3. las guardas NO se aplican durante el cruce: el cruce es el de B1, sin tocar (comparabilidad con B1) [H, D-RT6].

Condiciones comunes de «no cruzar» (§12 Abort), con sus valores en config.py:
  · incertidumbre de localización > límite aprobado      · holgura estimada < umbral (o no disponible)
  · recolocaciones ≥ máximo y la política vuelve a pedir otra posición
  · «no safe accepted state can be reached»: la posición objetivo no es una posición válida para el robot (la política)
§12 «alignment exceeds the timeout» ya no aplica: no hay alineación.

RONDA 3 (3-dic-2026, revisión del código y decisiones de la coordinación):
  · M6 (decisión 10): tras CADA decisión y antes de ejecutarla, en todas las políticas y también en B1, se RELEE la pose
    (planta.comprueba_pose). Se apunta la deriva respecto a la pose de la decisión en la decisión registrada
    («pose_antes_de_ejecutar»). Antes de un Cross, que se ejecuta DESDE esa pose, si se ha movido más que TOL_COLOCA se vuelve a
    poner en ella y se relee; si no se puede comprobar, no se cruza (Abort, «pose_sin_comprobar»). Un Target se ejecuta
    colocando el robot en el objetivo (planta.coloca comprueba la llegada con TOL_COLOCA) y un Abort no ejecuta nada: en esos
    dos la deriva sólo se apunta (REPONE_ANTES_DE);
  · la regla escrita de atribución (decisión 1; comun/atribucion.py): el episodio registra EN EL MOMENTO el motivo de una
    parada con un código cerrado («motivo_codigo»); quien decide si es atribuible es fase13c_g1sim.py con la regla. Aquí ya no
    se marca «sistema»: una colocación fallida tras una decisión (Target) es «colocacion_fallida», que no es independiente
    (antes era fallo del sistema si quien pone decía «sistema»);
  · si la planta lanza una excepción, sale como ErrorEpisodio con lo que el episodio llevaba (sus decisiones, la fase y si el
    cruce había empezado), para que la regla sepa si fue antes o después de la primera decisión.
"""
import time
from dataclasses import dataclass
import math
from . import politicas as PO


@dataclass
class Contexto:
    mapa: object
    cfg: dict
    rango: dict
    dentro: bool


def contexto(e, mapa, cfg, rango):
    return Contexto(mapa, cfg, rango, PO.dentro_rango(e, rango))


def sigma(e):
    return (math.sqrt(max(e["cov_xx"], 0.0) + max(e["cov_yy"], 0.0)), math.degrees(math.sqrt(max(e["cov_yawyaw"], 0.0))))


def guardas(e, cfg):
    """Guardas de estado (la de recolocaciones la mira el bucle). Devuelve el motivo de no cruzar o None."""
    if any(e.get(k) is None for k in ("cov_xx", "cov_yy", "cov_yawyaw")):
        return "localisation uncertainty unavailable"
    sp, sy = sigma(e)
    if sp > cfg["sigma_pos_max"] or sy > cfg["sigma_yaw_max"]:
        return "localisation uncertainty exceeds the approved limit (σpos %.3f m, σθ %.2f°)" % (sp, sy)
    lc, rc = e.get("left_clearance"), e.get("right_clearance")
    h = min(x for x in (lc, rc) if x is not None) if (lc is not None or rc is not None) else None
    if h is None:
        return "clearance unavailable"
    if h < cfg["holgura_min"]:
        return "clearance falls below the threshold (%.4f m)" % h
    return None


REPONE_ANTES_DE = (PO.CROSS,)          # M6: antes de estas acciones, una deriva > TOL_COLOCA se corrige volviendo a poner el robot


class ErrorEpisodio(Exception):
    """Una excepción de la planta durante el episodio, con lo que el episodio llevaba registrado («reg»)."""

    def __init__(self, ex, reg):
        super().__init__("%s: %s" % (type(ex).__name__, str(ex)[:200]))
        self.original, self.reg = ex, reg


def relee(planta, accion):
    """M6: la pose releída tras la decisión, o None si la planta no sabe hacerlo (una planta sin comprueba_pose)."""
    if not hasattr(planta, "comprueba_pose"):
        return None
    return planta.comprueba_pose(repone=accion in REPONE_ANTES_DE)


def episodio(politica, planta, mapa, cfg, rango, reloj=time.time, marca=None):
    """RONDA 3, A19 §1: con `marca` (la marca duradera del ensayo, fase13c_g1sim.Marca), se le avisa al llegar cada decisión
    (marca.decision) y al empezar el cruce (marca.cruce), antes de seguir."""
    reg = dict(politica=politica.nombre, decisiones=[], n_recolocaciones=0, colocaciones=[], resultado=None,
               motivo_fin=None, motivo_codigo=None, sistema=False, cruce_iniciado=False, fase="colocar")
    try:
        return _episodio(reg, politica, planta, mapa, cfg, rango, reloj, marca)
    except Exception as ex:                                                              # noqa: BLE001
        raise ErrorEpisodio(ex, reg)


def _episodio(reg, politica, planta, mapa, cfg, rango, reloj, marca=None):
    planta.arranca_cruce(); e = planta.espera_instante(); k = 0
    while True:
        reg["fase"] = "decidir"
        k += 1
        if k > cfg["max_recolocaciones"] + 2:                                             # red de seguridad del bucle
            planta.cancela_y_para(); reg.update(resultado="Abort", motivo_fin="bucle de decisión sin salida"); break
        g = guardas(e, cfg)
        ctx = contexto(e, mapa, cfg, rango)
        try:
            dec = PO.Decision(PO.ABORT, g) if g else politica.decide(e, ctx)
        except Exception as ex:                                                          # noqa: BLE001
            # RONDA 8 (REVISION_RONDA7 menor 4): una excepción de la POLÍTICA no tira planta_ros.py (antes: .jsonl vacío →
            # «sin salida» → repetición → excluidos_sistema.txt como fallo del sistema, y analiza bloqueado). Es un no
            # cruzar de ESA política, con su categoría propia («fallo_politica», metricas.fila_lazo), no un fallo del sistema.
            reg["fallo_politica"] = type(ex).__name__               # A20 · revisión 6: sólo el tipo, ningún texto
            dec = PO.Decision(PO.ABORT, "fallo de la política (excepción en decide): %s" % reg["fallo_politica"])
        reg["decisiones"].append(dict(k=k, t=round(reloj(), 3), dentro_rango=ctx.dentro,
                                      estado={x: e.get(x) for x in PO.REGISTRO}, guarda=g, **dec))
        if marca is not None:                                                            # A19 §1: ha llegado una decisión
            marca.decision(reg["decisiones"][-1])
        reg["fase"] = "comprobar_pose"
        rel = relee(planta, dec["accion"])                                               # M6
        if rel is not None:
            reg["decisiones"][-1]["pose_antes_de_ejecutar"] = rel
            if dec["accion"] in REPONE_ANTES_DE and not rel.get("ok"):
                planta.cancela_y_para()
                reg.update(resultado="Abort", motivo_codigo="pose_sin_comprobar",
                           motivo_fin="pose sin comprobar antes de ejecutar: no se cruza (%s)" % rel.get("detalle"))
                break
        if dec["accion"] == PO.CROSS:
            reg["fase"] = "cruzar"; reg["cruce_iniciado"] = True
            if marca is not None:                                                        # A19 §1: el cruce empieza
                marca.cruce()
            reg["cruce"] = planta.sigue_cruce(); reg.update(resultado="Cross", motivo_fin=dec["motivo"]); break
        reg["fase"] = "ejecutar"
        planta.cancela_y_para()
        if dec["accion"] == PO.ABORT:
            reg.update(resultado="Abort", motivo_fin=dec["motivo"]); break
        # Target: el robot se pone en la posición objetivo como en cualquier posición del experimento
        if reg["n_recolocaciones"] >= cfg["max_recolocaciones"]:
            reg.update(resultado="Abort", motivo_fin="maximum number of re-staging attempts reached"); break
        r = planta.coloca(dec["objetivo"])
        reg["n_recolocaciones"] += 1
        reg["colocaciones"].append(dict(r, objetivo=dec["objetivo"]))
        if not r.get("ok"):
            # RONDA 3: una colocación fallida TRAS una decisión no está en la lista cerrada de la regla de atribución (I1 es
            # sólo antes de la primera decisión): no es independiente y puntúa como Abort (se apunta quién dijo qué)
            sis = r.get("motivo") == "sistema"
            reg.update(resultado="Abort", motivo_codigo="colocacion_fallida",
                       motivo_fin=("posición objetivo no colocada (quien pone dice «sistema»)" if sis
                                   else "no safe accepted state can be reached (choque al colocar)"))
            break
        reg["fase"] = "colocar"
        planta.arranca_cruce(); e = planta.espera_instante()
    return reg
