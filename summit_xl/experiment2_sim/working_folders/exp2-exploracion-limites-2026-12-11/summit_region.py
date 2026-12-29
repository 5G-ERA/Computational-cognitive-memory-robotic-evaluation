#!/usr/bin/env python3
"""Exploration §1 · Summit simulation · region of the v1.1 file narrowed by k measured localisation errors.
Follows DEFINITION_exploration.md. Counts only: prints no condition, no reading name, no event. No model."""
import hashlib, itertools, json, os, sys
from fractions import Fraction
R3 = os.path.expanduser("~/Documents/_agentes/exp2-g1-ronda3-2026-12-03")
sys.path.insert(0, os.path.join(R3, "maquinaria", "comun"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import acuerdo as AC, atribucion as AT, base as B, condiciones as C, entradas as E, margen as M  # noqa: E402
import cotas as K  # noqa: E402
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def lee(p, esperado):
    assert sha(p).startswith(esperado), "hash"
    return open(p, encoding="utf-8").read()
v2 = json.loads(lee(os.path.join(R3, "maquinaria/tandas/congeladas/liberacion_v2.json"), "7f94d433"))
cal = json.loads(lee(os.path.join(R3, "maquinaria/tandas/congeladas/calibracion_S1.json"), "6a2aa788"))
fich, h = E.EVENTOS["S1"]
evs = [json.loads(l) for l in lee(os.path.join(R3, "eventos", fich), h[:8]).splitlines() if l.strip()]
error = M.carga_error()
anadidos = [m["nombre"] for m in v2["meta_parametros"] if m.get("puesto_por") == "model"]
assert len(anadidos) == 1
yes = cal["c"][anadidos[0]]["yes_si"]
usadas = sorted(C.analiza_cond(yes, E.VARIABLES))
acotadas = [x for x in usadas if x in error]
hojas = M._hojas(yes)

def sale(estado, k):
    """True if some joint movement (each reading with error by at most k errors) breaks some part of the condition."""
    base = {x: Fraction(estado[x]) for x in usadas}
    cotas = {x: Fraction(k) * Fraction(error[x]) for x in acotadas}
    for hj in hojas:
        alts = M._alternativas(hj, base, set(acotadas))
        for elec in itertools.product(*alts):
            neg = [({v: -c for v, c in co.items()}, -rhs, not est) for co, rhs, est in elec]
            if M.factible(neg, acotadas, cotas):
                return True
    return False

def sale_por_esquinas(estado, k):
    """Independent check: the condition evaluated by the frozen evaluator at every corner of the movement box."""
    for signos in itertools.product((-1, 0, 1), repeat=len(acotadas)):
        e2 = dict(estado)
        for x, s in zip(acotadas, signos):
            e2[x] = float(Fraction(estado[x]) + s * Fraction(k) * Fraction(error[x]))
        if C.evalua_lect(yes, e2) is not True:
            return True
    return False

datos = []
for ev in evs:
    if AT.evento_atribuible(ev):
        continue
    estado = B.estado_plano(ev.get("lecturas"), ev.get("canales"))
    b = B.base_de_evento(ev, v2, cal)
    datos.append({"estado": estado, "exito": ev["resultado"]["exito_seguro"] is True,
                  "zona": C.evalua_lect(yes, estado) is True, "permitido": bool(AC.permitido(b))})
out = {"events": len(evs), "attributable_left_out": len(evs) - len(datos),
       "used": len(datos), "safe": sum(d["exito"] for d in datos), "failed": sum(not d["exito"] for d in datos),
       "permitted_by_the_release": sum(d["permitido"] for d in datos),
       "safe_among_permitted": sum(d["permitido"] and d["exito"] for d in datos),
       "readings_used_by_the_condition": len(usadas), "of_them_with_measured_error": len(acotadas),
       "parts_of_the_condition": len(hojas), "regions": {}, "failures_within_k_errors_of_R0": {}, "check_corners": {}}
for k in (0, 1, 2, 3):
    dentro = [d for d in datos if d["zona"] and (k == 0 or not sale(d["estado"], k))]
    esq = [d for d in datos if d["zona"] and not sale_por_esquinas(d["estado"], k)]
    out["check_corners"][str(k)] = {"exact": len(dentro), "corners": len(esq), "same_events": [id(d) for d in dentro] == [id(d) for d in esq]}
    f = K.fila(sum(d["exito"] for d in dentro), len(dentro))
    f["permitted_by_the_release"] = sum(d["permitido"] for d in dentro)
    f["sale_k0_sanity"] = sum(sale(d["estado"], 0) for d in dentro) if k == 0 else None
    out["regions"]["R%d" % k] = f
for k in (1, 2, 3):
    n = sin_eval = 0
    for d in datos:
        if d["exito"] or d["zona"]:
            continue
        r = M.en_el_margen(yes, d["estado"], error, k)
        if r is None: sin_eval += 1
        elif r: n += 1
    out["failures_within_k_errors_of_R0"][str(k)] = {"failures": n, "not_evaluable": sin_eval}
out["check_k2_equals_3"] = out["failures_within_k_errors_of_R0"]["2"]["failures"] == 3
print(json.dumps(out, ensure_ascii=False, indent=1))
