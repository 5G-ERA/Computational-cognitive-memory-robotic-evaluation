#!/usr/bin/env python3
"""Ronda 3 · ¿deja la calibración de S3 algún objetivo admisible? (grave G-A de la recomprobación; coordinación, 3-dic-2026 por la
noche) · sin modelos ni red · biblioteca estándar.

Un OBJETIVO ADMISIBLE es un punto de la rejilla del dominio del objetivo (comun/dominio_objetivo.json) donde la puerta
(comun/puerta.py) admitiría un rol de prepararse: con los canales del G1 parado en esa pose, dentro de validez, y con el completo_si
del rol cumplido en el punto y en sus 26 vecinos a ±margen (entradas.MARGEN_PUERTA["S3"]), cada uno dentro de validez. Es la MISMA
comprobación de la puerta (puerta.poses_con_margen, puerta.estado_en, base.valores_z), con los canales que calcularía el runtime.

  · LOS CANALES en cada pose están en comun/rejilla_objetivo_g1.json (los escribe runtime/genera_rejilla_objetivo.py con la función
    del runtime, rt/politicas_r3.canales_en, el mapa y la caja del G1), fijado por su huella en entradas.REJILLA_OBJETIVO. Se
    comprueba que su región, su margen y su paso son los de ahora: si cambia el dominio, hay que rehacerla;
  · SU PROCEDENCIA (L1 de la recomprobación 3), contra el despliegue de al lado (el de comun/ si es la copia de despliegue_r3/,
    o maquinaria/runtime/despliegue_r3/ si es maquinaria/comun): las celdas del mapa, con las del acta (ACTA_R3.json,
    mapa_celdas: huella y caja del G1); la covarianza declarada, con fase13c_g1sim.COV; y la huella de canales_en (el texto de
    la función y de la lista COV de rt/politicas_r3.py), la de rt/huella_g1.py y la de rt/geometria.py. Si algo no casa, se
    niega (RuntimeError): hay que rehacer la rejilla (--rehaz) y fijar su huella. Sin acta o sin despliegue, también se niega;
  · LA REJILLA, por eje, con el paso de la rejilla de S3, anclada en el tope de la región (alto − k·paso, hasta el bajo): el tope de
    d (0,82) es un punto;
  · LOS ROLES que se miran: los de prepararse (esquemas.roles_de_preparacion: completo_si y preceden al cruce, directa o
    transitivamente) que la calibración pone en A. Si A no tiene ninguno, no hay objetivo que buscar.

  admisible(lib, cal, region=None)  → {"rol", "objetivo"} del primer objetivo admisible (d de mayor a menor), None si no hay
                                      ninguno, o "sin_roles" si A no tiene ningún rol de prepararse
"""
import ast
import hashlib
import json
import math
import os

try:
    from . import base as B, condiciones as C, dominio as DO, entradas as E
except ImportError:
    import base as B, condiciones as C, dominio as DO, entradas as E

RUTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), E.REJILLA_OBJETIVO[0])
_CACHE = {}
ACTA = "ACTA_R3.json"
BUCLE = "fase13c_g1sim.py"
RT = os.path.join("ses", "runtime", "rt")


def _sha(ruta):
    with open(ruta, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def despliegue_de_comun(comun=None):
    """El despliegue que va con este comun/: el padre si comun/ es la copia de despliegue_r3/; maquinaria/runtime/despliegue_r3
    si es maquinaria/comun. None si no hay ninguno."""
    comun = os.path.dirname(os.path.abspath(__file__)) if comun is None else os.path.abspath(comun)
    padre = os.path.dirname(comun)
    for d in (padre, os.path.join(padre, "runtime", "despliegue_r3")):
        if os.path.isfile(os.path.join(d, BUCLE)) and os.path.isfile(os.path.join(d, ACTA)):
            return d
    return None


def _asignacion(texto, nombre):
    """El nodo de la asignación de primer nivel «nombre = …» de un fichero de Python."""
    for n in ast.parse(texto).body:
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) and n.targets[0].id == nombre:
            return n
    raise RuntimeError("no encuentro %s" % nombre)


def cov_del_bucle(despliegue):
    """fase13c_g1sim.COV, evaluada sin importar el bucle (una expresión con dict y math, nada más)."""
    with open(os.path.join(despliegue, BUCLE), encoding="utf-8") as f:
        texto = f.read()
    n = _asignacion(texto, "COV")
    return eval(compile(ast.Expression(n.value), BUCLE, "eval"), {"__builtins__": {}}, {"dict": dict, "math": math})


def huella_canales_en(politicas_r3):
    """La huella del texto de rt/politicas_r3.canales_en y de la lista COV de ese fichero (lo único que decide sus canales)."""
    with open(politicas_r3, encoding="utf-8") as f:
        texto = f.read()
    fn = next((n for n in ast.parse(texto).body if isinstance(n, ast.FunctionDef) and n.name == "canales_en"), None)
    if fn is None:
        raise RuntimeError("rt/politicas_r3.py no tiene canales_en")
    trozos = [ast.get_source_segment(texto, _asignacion(texto, "COV")), ast.get_source_segment(texto, fn)]
    return hashlib.sha256("\n".join(trozos).encode("utf-8")).hexdigest()


def comprueba_procedencia(t, despliegue=None):
    """L1: la rejilla se hizo con las celdas del acta, la COV del bucle y el canales_en, la huella_g1 y la geometria de hoy.
    Lanza RuntimeError si algo no casa (o si no hay despliegue ni acta con que comparar)."""
    D = despliegue or despliegue_de_comun()
    if D is None:
        raise RuntimeError("no encuentro el despliegue (fase13c_g1sim.py y ACTA_R3.json) con que comprobar la procedencia de "
                           "la rejilla de objetivos")
    pr = t.get("procedencia") or {}
    with open(os.path.join(D, ACTA), encoding="utf-8") as f:
        celdas = json.load(f)["mapa_celdas"]
    malos = []
    if pr.get("sha_celdas") != celdas.get("sha256") or list(pr.get("huella_g1_m") or []) != list(celdas.get("huella_g1_m") or []):
        malos.append("las celdas del mapa o la caja del G1 no son las del acta")
    cov = cov_del_bucle(D)
    if {k: (t.get("constantes") or {}).get(k) for k in cov} != cov:
        malos.append("la covarianza no es fase13c_g1sim.COV")
    if pr.get("canales_en_sha256") != huella_canales_en(os.path.join(D, RT, "politicas_r3.py")):
        malos.append("rt/politicas_r3.canales_en ha cambiado")
    for n in ("huella_g1.py", "geometria.py"):
        if (pr.get("ficheros") or {}).get("rt/" + n) != _sha(os.path.join(D, RT, n)):
            malos.append("rt/%s ha cambiado" % n)
    if malos:
        raise RuntimeError("la rejilla de objetivos no es la de este despliegue (%s): %s; hay que rehacerla "
                           "(runtime/genera_rejilla_objetivo.py --rehaz) y fijar su huella" % (D, "; ".join(malos)))
    return {"despliegue": D, "sha_celdas": celdas.get("sha256"), "cov": cov, "canales_en_sha256": pr.get("canales_en_sha256")}


def carga_rejilla(ruta=None, sha_esperada=None, region=None, despliegue=None):
    """La tabla, comprobada: su huella, que su región, margen y paso son los de ahora y su procedencia (L1, contra el
    despliegue). → (tabla entera, canales por pose, decimales)."""
    ruta = ruta or RUTA
    sha_esperada = sha_esperada if sha_esperada is not None else E.REJILLA_OBJETIVO[1]
    clave = (ruta, sha_esperada, despliegue)
    if clave not in _CACHE:
        with open(ruta, "rb") as f:
            b = f.read()
        if hashlib.sha256(b).hexdigest() != sha_esperada:
            raise RuntimeError("%s no tiene la huella de entradas.REJILLA_OBJETIVO: hay que rehacerla y fijarla" % ruta)
        t = json.loads(b.decode("utf-8"))
        region = region if region is not None else DO.carga()["region"]
        if t["region"] != region or t["margen"] != E.MARGEN_PUERTA["S3"] or t["pasos"] != E.PASOS_REJILLA["S3"]:
            raise RuntimeError("la rejilla de objetivos no es la del dominio, el margen o el paso de ahora: hay que rehacerla "
                               "(runtime/genera_rejilla_objetivo.py)")
        comprueba_procedencia(t, despliegue)
        ejes, dec = t["ejes"], t["decimales"]
        tabla, n = {}, 0
        for d in ejes["d"]:
            for l in ejes["l"]:
                for th in ejes["theta_deg"]:
                    tabla[(d, l, th)] = (t["holgura_izq_m"][n], t["holgura_der_m"][n])
                    n += 1
        _CACHE[clave] = (t, tabla, dec)
    return _CACHE[clave]


def canales_de_tabla(t, tabla, dec):
    """canales_en(pose) como el del runtime, leído de la tabla (KeyError si la pose no está en la rejilla extendida)."""
    const = t["constantes"]

    def f(pose):
        k = (round(float(pose["d"]), dec["d"]), round(float(pose["l"]), dec["l"]), round(float(pose["theta_deg"]), dec["theta_deg"]))
        izq, der = tabla[k]
        return dict(const, holgura_izq_m=izq, holgura_der_m=der)
    return f


def puntos(t):
    """Los puntos de la rejilla DENTRO del dominio (sin el margen de fuera), d de mayor a menor."""
    e, x = t["ejes"], t["extra_por_eje"]
    sel = {k: e[k][x[k]: len(e[k]) - x[k]] for k in e}
    for d in sel["d"]:
        for l in sel["l"]:
            for th in sel["theta_deg"]:
                yield {"d": d, "l": l, "theta_deg": th}


def admisible(lib, cal, region=None, ruta=None, sha_esperada=None, despliegue=None):
    try:
        from . import esquemas as S, puerta as P
    except ImportError:
        import esquemas as S, puerta as P
    prep = S.roles_de_preparacion(lib)
    roles = [a["rol"] for a in cal["A"] if a["rol"] in prep]
    roles = sorted(set(roles), key=roles.index)
    if not roles:
        return "sin_roles"
    region = region if region is not None else DO.carga()["region"]
    t, tabla, dec = carga_rejilla(ruta, sha_esperada, region, despliegue)
    canales_en = canales_de_tabla(t, tabla, dec)
    margen = E.MARGEN_PUERTA["S3"]
    for rol in roles:
        completo = next(r for r in lib["roles"] if r["nombre"] == rol)["completo_si"]
        memo = {}

        def bien(pose):
            k = (pose["d"], pose["l"], pose["theta_deg"])
            if k not in memo:
                estado = P.estado_en(pose, canales_en(dict(pose)))
                memo[k] = (C.evalua_lect(cal["validez"], estado) is True
                           and C.cumple_z(completo, B.valores_z(cal, estado)))
            return memo[k]
        for o in puntos(t):
            if not DO.dentro(o, region):
                continue
            if all(bien(p) for p in P.poses_con_margen(o, margen)):
                return {"rol": rol, "objetivo": o}
    return None
