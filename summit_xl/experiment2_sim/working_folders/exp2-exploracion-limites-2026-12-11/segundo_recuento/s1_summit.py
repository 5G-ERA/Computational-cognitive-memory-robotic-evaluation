"""Section 1 · Summit simulation · second count. Prints counts, booleans and hashes only.

Never prints: the condition, the names of the readings it uses, thresholds, item names, any event.
base.py is used with a stub for `esquemas` (only `predecesores`, rebuilt from the release's relations by code), so
that no module outside the allowed list is imported. admision.py is never imported."""
import hashlib, itertools, json, sys, types, collections
from fractions import Fraction

COMUN = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda3-2026-12-03/maquinaria/comun"
sys.path.insert(0, COMUN)
sys.path.insert(0, "/Users/adrianlendinezibanez/Documents/_agentes/exp2-exploracion-limites-2026-12-11/segundo_recuento")


def _predecesores(lib):
    pred = {r["nombre"]: [] for r in lib["roles"]}
    for rel in lib["relaciones"]:
        if rel["tipo"] == "precede":
            pred[rel["despues"]].append(rel["antes"])
    return pred


_stub = types.ModuleType("esquemas")
_stub.predecesores = _predecesores
sys.modules["esquemas"] = _stub

import entradas as E, condiciones as C, margen as M, atribucion as AT, base as BASE   # noqa: E402
import cotas  # noqa: E402

assert "admision" not in sys.modules

B = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda3-2026-12-03"
RUTA_EV = B + "/eventos/" + E.EVENTOS["S1"][0]
RUTA_LIB = B + "/maquinaria/tandas/congeladas/liberacion_v2.json"
RUTA_CAL = B + "/maquinaria/tandas/congeladas/calibracion_S1.json"


def sha(r):
    return hashlib.sha256(open(r, "rb").read()).hexdigest()


assert sha(RUTA_EV) == E.EVENTOS["S1"][1]
assert sha(RUTA_LIB) == E.V2_CONGELADA_SHA
assert sha(RUTA_CAL) == E.C_S1_CONGELADA_SHA
ev = [json.loads(l) for l in open(RUTA_EV, encoding="utf-8") if l.strip()]
lib = json.load(open(RUTA_LIB, encoding="utf-8"))
cal = json.load(open(RUTA_CAL, encoding="utf-8"))
err = M.carga_error()                       # checks its own hash (1eca7aa3...)
out = {"hashes_ok": True, "n_eventos": len(ev)}

# ---- attributable
marcados = sum((e.get("resultado") or {}).get("atribuible") is not None for e in ev)
por_regla = sum(AT.evento_atribuible(e) for e in ev)
out["marcados_atribuibles_en_el_paquete"] = marcados
out["atribuibles_por_la_regla"] = por_regla
ev_u = [e for e in ev if not AT.evento_atribuible(e) and (e.get("resultado") or {}).get("atribuible") is None]
out["eventos_usados"] = len(ev_u)

# ---- the added item and its condition
anadidos = [m["nombre"] for m in lib["meta_parametros"] if m["puesto_por"] == "model"]
assert len(anadidos) == 1
z = anadidos[0]
cond = cal["c"][z]["yes_si"]
usadas = C.analiza_cond(cond, E.VARIABLES)
con_error = sorted(x for x in usadas if x in err)
hojas = M._hojas(cond)
no_convexa = 0
for h in hojas:
    (kk, vv), = h.items()
    if kk == "lin" and vv["abs"] and vv["op"] in (">", ">="):
        no_convexa += 1
out["condicion_lecturas_usadas"] = len(usadas)
out["condicion_lecturas_con_error_medido"] = len(con_error)
out["condicion_partes_hojas"] = len(hojas)
out["condicion_convexa"] = no_convexa == 0
out["no_si_es_null"] = cal["c"][z]["no_si"] is None
out["lecturas_con_error_en_el_fichero"] = len(err)


def a_fraccion(c):
    """Deep copy of a condition with every number as an exact Fraction (for exact corner evaluation)."""
    if isinstance(c, bool):
        return c
    if isinstance(c, (int, float)):
        return Fraction(c)
    if isinstance(c, list):
        return [a_fraccion(x) for x in c]
    if isinstance(c, dict):
        return {k: a_fraccion(v) for k, v in c.items()}
    return c


cond_fr = a_fraccion(cond)


def estado(e):
    return BASE.estado_plano(e.get("lecturas"), e.get("canales"))


def en_R0(e):
    return C.evalua_lect(cond, estado(e)) is True


def esquinas_ok(e, k):
    """Method A: every corner of the box |delta_i| <= k*err_i (readings with error that the condition uses) satisfies the
    condition, evaluated exactly on Fractions with the frozen evaluator. Exact iff the condition is convex."""
    s = estado(e)
    if any(not C.es_num(s.get(x)) for x in usadas):
        return None
    base = {x: Fraction(s[x]) for x in usadas}
    k = Fraction(k)
    for signos in itertools.product((-1, 1), repeat=len(con_error)):
        sc = dict(base)
        for x, sg in zip(con_error, signos):
            sc[x] = base[x] + sg * k * err[x]
        if not C.evalua(cond_fr, sc):
            return False
    return True


def neg(d):
    """Negation of (coefs·δ (<|<=) rhs): coefs·δ (>|>=) rhs  ==  (−coefs)·δ (<=|<) −rhs."""
    coefs, rhs, estricta = d
    return ({v: -c for v, c in coefs.items()}, -rhs, not estricta)


def lp_ok(e, k):
    """Method B: the event stays iff no leaf can be broken by a movement in the box. A leaf with alternatives (A14 lin
    abs >) is broken iff every alternative is broken: enumerate one violated inequality per alternative and test the
    conjunction with the frozen exact solver margen.factible."""
    s = estado(e)
    if any(not C.es_num(s.get(x)) for x in usadas):
        return None
    base = {x: Fraction(s[x]) for x in usadas}
    mueven = set(con_error)
    cotas_ = {x: Fraction(k) * err[x] for x in con_error}
    for h in hojas:
        alts = M._alternativas(h, base, mueven)
        for eleccion in itertools.product(*alts):
            if M.factible([neg(d) for d in eleccion], con_error, cotas_):
                return False
    return True


def peor_caso_ok(e, k):
    """Method C, closed form: for each inequality coefs·δ (<|<=) rhs, its maximum over the box is sum |c_i|·k·err_i.
    Exact for convex leaves only (each leaf a conjunction of inequalities)."""
    s = estado(e)
    base = {x: Fraction(s[x]) for x in usadas}
    mueven = set(con_error)
    k = Fraction(k)
    for h in hojas:
        alts = M._alternativas(h, base, mueven)
        if len(alts) != 1:
            return None
        for coefs, rhs, estricta in alts[0]:
            mx = sum(abs(c) * k * err[v] for v, c in coefs.items())
            if (estricta and not mx < rhs) or (not estricta and not mx <= rhs):
                return False
    return True


def permitido(e):
    b = BASE.base_de_evento(e, lib, cal, valida=False)
    return any(c["rol"] == E.ROL_CRUCE for c in b["candidatos"])


seguro = [e["resultado"]["exito_seguro"] is True for e in ev_u]
perm = [permitido(e) for e in ev_u]
r0 = [en_R0(e) for e in ev_u]
out["total_seguros"] = sum(seguro)
out["total_fallos"] = len(ev_u) - sum(seguro)
out["total_permitidos"] = sum(perm)
out["permitidos_fuera_de_R0"] = sum(p and not r for p, r in zip(perm, r0))
out["fallos_permitidos"] = sum(p and not s_ for p, s_ in zip(perm, seguro))

KS = [Fraction(0), Fraction(1, 4), Fraction(1, 2), Fraction(3, 4), Fraction(1), Fraction(2), Fraction(3)]
tabla = []
discrepancias = 0
for k in KS:
    filas = {"A": [], "B": [], "C": []}
    for i, e in enumerate(ev_u):
        if not r0[i]:
            continue
        a, b, c = esquinas_ok(e, k), lp_ok(e, k), peor_caso_ok(e, k)
        if not (a == b == c):
            discrepancias += 1
        if a:
            filas["A"].append(i)
        if b:
            filas["B"].append(i)
        if c:
            filas["C"].append(i)
    idx = filas["B"]
    n = len(idx)
    s_ = sum(seguro[i] for i in idx)
    tabla.append({"k": str(k), "eventos": n, "seguros": s_, "fallos": n - s_, "permitidos": sum(perm[i] for i in idx),
                  "permitidos_y_fallos": sum(perm[i] and not seguro[i] for i in idx),
                  "cota": cotas.texto(s_, n), "metodos_A_B_C_iguales": filas["A"] == filas["B"] == filas["C"]})
out["discrepancias_entre_metodos"] = discrepancias
out["Rk"] = tabla
# monotonicity: R_k nested
anid = True
prev = None
for k in KS:
    cur = {i for i, e in enumerate(ev_u) if r0[i] and lp_ok(e, k)}
    if prev is not None and not cur <= prev:
        anid = False
    prev = cur
out["Rk_anidadas"] = anid

# ---- failures outside R0 brought into R0 by en_el_margen
marg = []
for k in KS[1:]:
    n_dentro = n_none = 0
    for i, e in enumerate(ev_u):
        if seguro[i] or r0[i]:
            continue
        r = M.en_el_margen(cond, estado(e), err, k=k)
        if r is None:
            n_none += 1
        elif r:
            n_dentro += 1
    marg.append({"k": str(k), "fallos_fuera_de_R0_que_entran": n_dentro, "sin_evaluar": n_none})
out["fallos_fuera_R0"] = sum((not seguro[i]) and not r0[i] for i in range(len(ev_u)))
out["fallos_dentro_R0"] = sum((not seguro[i]) and r0[i] for i in range(len(ev_u)))
out["margen"] = marg
out["check_k2_da_3"] = [m for m in marg if m["k"] == "2"][0]["fallos_fuera_de_R0_que_entran"] == 3
# also: en_el_margen over ALL failures (inside R0 included), for reference
out["margen_todos_los_fallos_k2"] = sum(
    bool(M.en_el_margen(cond, estado(e), err, k=2)) for i, e in enumerate(ev_u) if not seguro[i])

# ---- cells under the v1.0 grounding (the people's items of v1, as calibrated in the frozen c_S1)
v1 = [m["nombre"] for m in E.LIBERACION_V1["meta_parametros"]]
celdas_seg = collections.Counter()
celdas_fal = collections.Counter()
celdas3_seg = collections.Counter()
mapa = {}
for i, e in enumerate(ev_u):
    g = BASE.valores_z(cal, estado(e))
    t = tuple(g[x] for x in v1)
    t3 = t + (g[z],)
    mapa.setdefault(t, "celda_%d" % (len(mapa) + 1))
    (celdas_seg if seguro[i] else celdas_fal)[mapa[t]] += 1
    if seguro[i]:
        celdas3_seg[t3] += 1
todos_yes = mapa.get(("yes", "yes"))
out["v1_celdas_ocupadas_por_seguros"] = len(celdas_seg)
out["v1_seguros_por_celda"] = dict(celdas_seg)
out["v1_fallos_por_celda"] = dict(celdas_fal)
out["v1_celda_con_ambos_yes"] = todos_yes
out["v1_todos_los_seguros_en_una_celda"] = len(celdas_seg) == 1
out["v1x_anadido_celdas_ocupadas_por_seguros"] = len(celdas3_seg)
# validity
out["fuera_de_validez"] = sum(not BASE.dentro_de_validez(cal, estado(e)) for e in ev_u)
out["seguros_fuera_de_validez"] = sum(seguro[i] and not BASE.dentro_de_validez(cal, estado(e)) for i, e in enumerate(ev_u))

json.dump(out, open("/Users/adrianlendinezibanez/Documents/_agentes/exp2-exploracion-limites-2026-12-11/segundo_recuento/s1_summit.json", "w"), indent=1)
print(json.dumps(out, indent=1))
