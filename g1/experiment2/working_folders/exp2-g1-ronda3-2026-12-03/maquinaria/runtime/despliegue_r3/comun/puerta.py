#!/usr/bin/env python3
"""Ronda 3 · la puerta de decision_c3 (contrato §5; Def. 10) · 3-dic-2026 · sin modelos ni red.

puerta(decision, base, lib, cal, canales_en, dominio=None) → {"veredicto": "admitida"|"rechazada", "codigo": None|"<código>"}

Lo que comprueba, por este orden (el primer fallo da el código):
  1. la forma de la decisión (esquemas.valida_decision_c3)                          → decision_esquema
     (A24 §1: un motivo de más de 200 caracteres se recorta, como en el relevo; ya no da motivo_largo)
  2. que la base es la que sale de sus lecturas y canales con esta liberación y esta
     calibración (se rehace aquí y se compara)                                       → base_inconsistente
  3. rol null: admitida (el runtime aborta)
  4. (rol, participante, modo) está entre los candidatos de la base                  → par_no_candidato
  5. crossing: objetivo null                                                         → objetivo_sobrante
     un rol que no es crossing ni de prepararse no tiene acción en el runtime        → rol_sin_accion
  6. rol de prepararse (tiene completo_si y precede a otro): objetivo obligatorio    → objetivo_ausente
     el objetivo está dentro del DOMINIO del objetivo, la región común a C2 y C3
     (comun/dominio_objetivo.json; G1 de la revisión, decisión 7), bordes incluidos → objetivo_fuera_de_dominio
     con las lecturas del objetivo (pose = objetivo; canales = canales_en(pose), que da el runtime):
       el objetivo está dentro de validez                                            → objetivo_fuera_de_validez
       el completo_si del rol se cumple en el objetivo                               → objetivo_no_completa
       y también con el MARGEN en d, l y θ, a la vez (los 26 vecinos del cubo 3×3×3,
       a ±margen o 0 en cada eje), cada uno dentro de validez                       → objetivo_sin_margen
     si canales_en falla o no devuelve un diccionario                               → objetivo_sin_canales

EL MARGEN (L3 de la revisión; decisión 15): entradas.MARGEN_PUERTA de la clase, el mayor entre el paso de la rejilla y la
tolerancia de colocación del runtime (TOL_COLOCA_G1: 0,02 m y 2°). En S3: d 0,02 m, l 0,02 m, θ 2°. Así el robot, colocado
en el objetivo con la tolerancia del runtime, queda dentro de la zona que la puerta comprobó.

canales_en(pose) recibe {"d", "l", "theta_deg"} y devuelve los canales del formato de eventos en esa pose
(v_lineal, v_angular, holgura_izq_m, holgura_der_m, cov_*), y si quiere laser_min_m. Lo demás que devuelva se ignora.
dominio: la región {"d": [bajo, alto], "l": […], "theta_deg": […]}; por defecto, la de comun/dominio_objetivo.json.
"""
try:
    from . import base as B, condiciones as C, dominio as DO, entradas as E, esquemas as S
except ImportError:
    import base as B, condiciones as C, dominio as DO, entradas as E, esquemas as S

Rechazo = C.Rechazo
ADMITIDA = {"veredicto": "admitida", "codigo": None}
_REGION = []


def region_por_defecto():
    """La región de comun/dominio_objetivo.json (se lee una vez por proceso)."""
    if not _REGION:
        _REGION.append(DO.carga()["region"])
    return _REGION[0]


def _no(codigo, detalle):
    return {"veredicto": "rechazada", "codigo": codigo}, detalle


def poses_con_margen(objetivo, margen):
    """El objetivo primero y luego sus 26 vecinos a ±margen o 0 en cada eje (redondeados a 6 decimales)."""
    out = [{"d": objetivo["d"], "l": objetivo["l"], "theta_deg": objetivo["theta_deg"]}]
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            for k in (-1, 0, 1):
                if (i, j, k) != (0, 0, 0):
                    out.append({"d": round(objetivo["d"] + i * margen["d"], 6),
                                "l": round(objetivo["l"] + j * margen["l"], 6),
                                "theta_deg": round(objetivo["theta_deg"] + k * margen["theta_deg"], 6)})
    return out


def estado_en(pose, canales):
    lecturas = {"d": pose["d"], "l": pose["l"], "theta_deg": pose["theta_deg"], "laser_min_m": canales.get("laser_min_m")}
    return B.estado_plano(lecturas, {x: canales.get(x) for x in E.CANALES})


def puerta_con_detalle(decision, base, lib, cal, canales_en, dominio=None):
    """Como puerta(), y además una frase con el porqué (para el registro)."""
    try:
        S.valida_decision_c3(decision)
    except Rechazo as r:
        return _no(r.codigo, r.motivo)
    if not isinstance(base, dict):
        return _no("base_inconsistente", "la base no es un objeto")
    for k in ("lecturas", "canales"):
        if base.get(k) is not None and not isinstance(base.get(k), dict):
            return _no("base_inconsistente", "base.%s no es un objeto" % k)
    try:
        rehecha = B.calcula_base(base.get("frontera"), base.get("lecturas"), base.get("canales"), lib, cal, valida=True)
    except Rechazo as r:
        return _no("base_inconsistente", "la liberación o la calibración no valen: %s" % r)
    distintas = [k for k in ("g", "estados", "candidatos", "liberacion_sha", "calibracion_sha") if rehecha[k] != base.get(k)]
    if distintas:
        return _no("base_inconsistente", "la base no coincide al rehacerla en: %s" % ", ".join(distintas))
    if decision["rol"] is None:
        return dict(ADMITIDA), "sin rol: el runtime aborta"
    par = {"rol": decision["rol"], "participante": decision["participante"], "modo": decision["modo"]}
    if par not in rehecha["candidatos"]:
        return _no("par_no_candidato", "(%s, %s, %s) no está entre los candidatos" % (par["rol"], par["participante"],
                                                                                     par["modo"]))
    tipo = S.tipo_de_rol(lib, decision["rol"])
    if tipo == "cruzar":
        if decision["objetivo"] is not None:
            return _no("objetivo_sobrante", "el cruce no lleva objetivo")
        return dict(ADMITIDA), "cruce permitido"
    if tipo != "prepararse":
        return _no("rol_sin_accion", "«%s» no es crossing ni un rol de prepararse" % decision["rol"])
    if decision["objetivo"] is None:
        return _no("objetivo_ausente", "un rol de prepararse lleva objetivo")
    region = dominio if dominio is not None else region_por_defecto()
    if not DO.dentro(decision["objetivo"], region):
        return _no("objetivo_fuera_de_dominio", "el objetivo %r está fuera de la región del objetivo (%s)"
                   % (decision["objetivo"], DO.texto_region(region)))
    margen = E.MARGEN_PUERTA.get(cal["clase"])
    if margen is None:
        return _no("objetivo_sin_margen", "la clase %s no tiene margen declarado" % cal["clase"])
    completo = next(r for r in lib["roles"] if r["nombre"] == decision["rol"])["completo_si"]
    for n, pose in enumerate(poses_con_margen(decision["objetivo"], margen)):
        try:
            canales = canales_en(dict(pose))
        except Exception as ex:                                     # noqa: BLE001 (lo que falle en el runtime)
            return _no("objetivo_sin_canales", "canales_en falló en %r: %s" % (pose, type(ex).__name__))
        if not isinstance(canales, dict):
            return _no("objetivo_sin_canales", "canales_en no devolvió un diccionario en %r" % (pose,))
        estado = estado_en(pose, canales)
        if C.evalua_lect(cal["validez"], estado) is not True:
            return _no("objetivo_fuera_de_validez" if n == 0 else "objetivo_sin_margen",
                       "fuera de validez en %r" % (pose,))
        if not C.cumple_z(completo, B.valores_z(cal, estado)):
            return _no("objetivo_no_completa" if n == 0 else "objetivo_sin_margen",
                       "completo_si de «%s» no se cumple en %r" % (decision["rol"], pose))
    return dict(ADMITIDA), "rol de prepararse con objetivo, dentro del dominio y con margen"


def puerta(decision, base, lib, cal, canales_en, dominio=None):
    return puerta_con_detalle(decision, base, lib, cal, canales_en, dominio)[0]
