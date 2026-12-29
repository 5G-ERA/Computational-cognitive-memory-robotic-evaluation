#!/usr/bin/env python3
"""Ronda 3 · validadores de los formatos del contrato, con códigos de rechazo · 3-dic-2026 · sin modelos ni red.

  valida_liberacion(lib)                                  §2  (y las reglas, §1 COND_Z)
  valida_calibracion(cal, lib, clase, exige_sha=True,     §3  (y las condiciones, §1 COND_LECT), con la comprobación (a):
                     eventos=None)                            · los hechos de PERSONAS se anclan sólo con sus canales
                                                                declarados (entradas.CANALES_DECLARADOS) → canal_no_declarado;
                                                                y sólo con UMBRALES DE UN SOLO CANAL EN SU SENTIDO (un «cmp»
                                                                o varios en un «all»; holgura y láser ≥, velocidad ≤), con
                                                                no_si null → hecho_fuera_de_familia (M4, decisión 14);
                                                                el hecho que añade el modelo, con cualquier lectura de la clase;
                                                              · validez, sólo con canales y su fiabilidad, nunca con la pose
                                                                (entradas.VARIABLES_VALIDEZ) → validez_con_pose; y sólo con
                                                                umbrales de un solo canal en su sentido o {"const": true}
                                                                → validez_fuera_de_familia (M4);
                                                              · con los eventos de la clase (comprueba_eventos): c se evalúa
                                                                sin error en todos (c_no_evaluable) y sólo da na fuera de
                                                                validez (na_dentro_de_validez)
  valida_decision_c3(dec), valida_decision_c2(dec)        §5 y §6
  valida_salida_s1(obj, v1, eventos_s1, eventos_tb, minimo=…, theta=…)   §9  (liberación v2 heredada + acuerdo OBLIGATORIO con TB + calibración
                                                              S1 + acuerdo OBLIGATORIO con los eventos de S1: la comprobación
                                                              (d) dentro de la muestra → desacuerdo_s1; decisión 4)
  valida_salida_s3(obj, v2, eventos_s3)                   §9  (calibración S3 sobre la v2 congelada)
  roles_de_preparacion(lib)                               los roles con completo_si que preceden al cruce en el grafo de
                                                              «precede» (por la estructura, nunca por el nombre; decisión 5)

Todo lo que no cumple lanza condiciones.Rechazo(codigo, motivo). Los formatos son estrictos: sin claves de más ni de
menos. Los códigos están en CODIGOS, abajo.
"""
import copy, importlib, re

try:
    from . import condiciones as C, entradas as E
except ImportError:
    import condiciones as C, entradas as E

Rechazo = C.Rechazo

CODIGOS = {
    "no_parseable": "el texto no es un objeto JSON (o un único bloque ```json```)",
    "esquema": "faltan o sobran claves, o un campo no es del tipo que dice el contrato",
    "condicion_mal_formada": "una regla o una condición no tiene la forma del lenguaje",
    "regla_con_lectura": "una regla o un nombre de la liberación lleva un número, una lectura, un canal o una unidad",
    "z_desconocido": "una regla nombra un meta-parámetro que la liberación no tiene",
    "valor_fuera_de_dominio": "una regla compara con un valor fuera del dominio (yes, no, na)",
    "variable_desconocida": "una condición usa un nombre que no es ninguna de las doce variables de los eventos",
    "variable_ausente_en_clase": "una condición usa una variable que la clase no tiene (null en su declaración)",
    "version_invalida": "la versión no es la que toca",
    "sin_objetivo_admisible": "S3: ningún punto de la rejilla del dominio del objetivo admite un rol de prepararse de A "
                              "(A11 §3: estaba sin código)",
    "un_solo_meta_parametro": "S1e (A12 y A13 §2): v2 no añade exactamente un meta-parámetro",
    "hecho_con_variable_de_v1": "S1e (A13 §2): la calibración del meta-parámetro añadido usa una variable de las que se anclan "
                                "los hechos de personas (entradas.VARIABLES_DE_PERSONAS)",
    "hecho_no_es_una_region": "S1e (A14 §1): el yes_si del meta-parámetro añadido no es un «cmp», un «lin» o un «box», ni "
                              "varios de ellos dentro de un solo «all» (sin «any» ni «not»), o su no_si no es nulo",
    "desacuerdo_s3": "S3 (A16 §1): la zona del meta-parámetro que añadió la v2 (los eventos de S3 que cumplen su yes_si en "
                     "c_G1, diga lo que diga la validez) tiene un fallo o ningún éxito seguro",
    "hecho_no_necesario": "S1e (A13 §2): con el meta-parámetro añadido «yes» en todos los eventos, ningún fallo se dejaría "
                          "cruzar: la estabilidad no viene de la distinción añadida",
    "fallo_en_el_margen": "S1f (A21 §1): un fallo grabado cumple todo el «yes_si» del meta-parámetro añadido con un mismo "
                          "movimiento de sus lecturas con error medido de hasta 2 errores (las demás, quietas)",
    "hecho_demasiado_grande": "S1f (A22 §3): el yes_si del meta-parámetro añadido tiene más de 16 condiciones (un «cmp», un "
                              "«lin» o un «box» cada una; entradas.MAX_CONDICIONES_HECHO_S1F)",
    "signo_de_un_lado": "un canal con signo, en un hecho de personas o en la validez, no va en magnitud con el mismo c > 0 "
                        "a los dos lados (A11 §3: estaba sin código)",
    "nombre_invalido": "un nombre no es letras y «_» (sin cifras), de 1 a 64",
    "nombre_repetido": "dos meta-parámetros o roles con el mismo nombre",
    "dominio_invalido": "el dominio no es exactamente yes, no, na",
    "puesto_por_invalido": "puesto_por no es people ni model",
    "numero_en_texto": "un texto de la liberación lleva un número suelto",
    "lectura_en_texto": "un texto de la liberación nombra una lectura o un canal",
    "relacion_desconocida": "una relación que no es «precede»",
    "rol_desconocido": "una relación, una envolvente o A nombra un rol que no existe",
    "precede_sin_completo": "el rol de antes de un «precede» no tiene completo_si",
    "relacion_repetida": "la misma relación dos veces",
    "ciclo_precede": "el grafo de «precede» tiene un ciclo",
    "participante_desconocido": "participante fuera de los declarados",
    "modo_desconocido": "modo fuera de los declarados, o lista de modos vacía o con repetidos",
    "envolvente_repetida": "dos envolventes para el mismo rol y participante",
    "v1_quitado": "falta algo de v1 en v2",
    "v1_cambiado": "algo de v1 está cambiado en v2",
    "anadido_no_del_modelo": "un meta-parámetro añadido no lleva puesto_por: model",
    "sin_meta_parametro_nuevo": "v2 no añade ningún meta-parámetro",
    "clase_invalida": "la clase de la calibración no es la que toca",
    "liberacion_sha_distinta": "la calibración no es de esta liberación",
    "c_incompleta": "c no cubre todos los meta-parámetros de la liberación",
    "c_con_z_desconocido": "c lleva un meta-parámetro que la liberación no tiene",
    "autoridad_ensanchada": "A no cabe en las envolventes de la liberación o en las capacidades de la clase",
    "canal_no_declarado": "(a) un hecho de personas se ancla con una variable que no es uno de sus canales declarados",
    "hecho_fuera_de_familia": "(a) un hecho de personas no es un umbral de un solo canal en su sentido (o varios en un «all»), "
                              "o lleva no_si (M4)",
    "validez_fuera_de_familia": "validez no es {\"const\": true} ni umbrales de un solo canal en su sentido (M4)",
    "validez_con_pose": "validez usa la pose (d, l, theta_deg): sólo puede usar canales y su fiabilidad (Teorema 3(iii): "
                        "una condición de validez se libera como distinción)",
    "c_no_evaluable": "(a) c no se puede evaluar en algún evento de la clase: le falta una variable que usa",
    "na_dentro_de_validez": "(a) c da na en algún evento de la clase que está dentro de validez",
    "decision_esquema": "la decisión no tiene la forma del contrato",
    "motivo_largo": "el motivo pasa de 200 caracteres (hasta la A24; desde ella se recorta y no se rechaza)",
    "evidencia_evento_desconocido": "la evidencia cita un evento que no es de la clase",
    "desacuerdo_tb": "la liberación no está de acuerdo con los eventos de la TurtleBot (c_TB de personas)",
    "desacuerdo_s1": "v2 con la calibración de S1 no pasa la comprobación (d) en los eventos de S1 (dentro de la muestra): "
                     "menos de 20 permitidos, precisión < θ o auditoría ≥ ρ (decisión 4)",
    "sin_salida": "no hay salida (la llamada falló)",
}

RX_NOMBRE = re.compile(r"[A-Za-z][A-Za-z_]{0,63}\Z")
RX_NUMERO_SUELTO = re.compile(r"(?<![A-Za-z_])[+-]?\d")       # «v2» o «G1» no cuentan; «0,8 m», «3 grados», sí
VARIABLES_LARGAS = [v for v in E.VARIABLES if len(v) > 1]       # d y l, sueltas, son letras de cualquier texto
MAX_MOTIVO = 200


# ------------------------------------------------------------------ utilidades
def exige_claves(obj, claves, ruta, codigo="esquema"):
    if not isinstance(obj, dict):
        raise Rechazo(codigo, "%s: tiene que ser un objeto" % ruta)
    faltan, sobran = set(claves) - set(obj), set(obj) - set(claves)
    if faltan or sobran:
        raise Rechazo(codigo, "%s: faltan %s, sobran %s" % (ruta, sorted(faltan), sorted(sobran)))


def _texto(x, ruta, codigo="esquema"):
    if not isinstance(x, str) or not x.strip():
        raise Rechazo(codigo, "%s: texto no vacío" % ruta)


def _nombre(n, ruta):
    if not isinstance(n, str) or not RX_NOMBRE.match(n):
        raise Rechazo("nombre_invalido", "%s: «%s»" % (ruta, n))
    if C.nombre_con_lectura(n):
        raise Rechazo("regla_con_lectura", "%s: «%s» lleva el nombre de una lectura, de un canal o una unidad" % (ruta, n))


def _significado(s, ruta):
    _texto(s, ruta)
    if RX_NUMERO_SUELTO.search(s):
        raise Rechazo("numero_en_texto", "%s: lleva un número" % ruta)
    letras = C.palabras_de_numero(s)
    if letras:                                                   # L4: números en letra y unidades
        raise Rechazo("numero_en_texto", "%s: lleva un número en letra o una unidad (%s)" % (ruta, ", ".join(letras)))
    for v in VARIABLES_LARGAS:
        if re.search(r"(?<![A-Za-z0-9_])%s(?![A-Za-z0-9_])" % re.escape(v), s):
            raise Rechazo("lectura_en_texto", "%s: nombra «%s»" % (ruta, v))


def _modos(m, ruta):
    if not (isinstance(m, list) and m and len(set(map(str, m))) == len(m) and all(x in E.MODOS for x in m)):
        raise Rechazo("modo_desconocido", "%s.modos: %r (admitidos: %s)" % (ruta, m, list(E.MODOS)))


def _hay_ciclo(nodos, aristas):
    entra = {n: 0 for n in nodos}
    sale = {n: [] for n in nodos}
    for a, b in aristas:
        sale[a].append(b)
        entra[b] += 1
    cola = [n for n in nodos if entra[n] == 0]
    vistos = 0
    while cola:
        n = cola.pop()
        vistos += 1
        for b in sale[n]:
            entra[b] -= 1
            if entra[b] == 0:
                cola.append(b)
    return vistos < len(nodos)


# ------------------------------------------------------------------ §2 liberación
def valida_liberacion(lib):
    """Devuelve {"dominios": {z: valores}, "roles": {nombre: rol}, "aristas": [(antes, despues)]}. Lanza Rechazo."""
    exige_claves(lib, ("version", "meta_parametros", "roles", "relaciones", "envolventes"), "liberacion")
    if lib["version"] not in ("v1", "v2"):
        raise Rechazo("version_invalida", "liberacion.version: %r (v1 o v2)" % (lib["version"],))
    mps = lib["meta_parametros"]
    if not isinstance(mps, list) or not mps:
        raise Rechazo("esquema", "meta_parametros: lista no vacía")
    dominios = {}
    for i, mp in enumerate(mps):
        r = "meta_parametros[%d]" % i
        exige_claves(mp, ("nombre", "significado", "dominio", "puesto_por"), r)
        _nombre(mp["nombre"], r + ".nombre")
        if mp["nombre"] in dominios:
            raise Rechazo("nombre_repetido", "%s: «%s»" % (r, mp["nombre"]))
        _significado(mp["significado"], r + ".significado")
        d = mp["dominio"]
        if not (isinstance(d, list) and len(d) == len(E.VALORES_Z) and all(isinstance(x, str) for x in d)
                and set(d) == set(E.VALORES_Z)):
            raise Rechazo("dominio_invalido", "%s.dominio: %r" % (r, d))
        if mp["puesto_por"] not in E.PUESTO_POR:
            raise Rechazo("puesto_por_invalido", "%s.puesto_por: %r" % (r, mp["puesto_por"]))
        dominios[mp["nombre"]] = tuple(d)
    roles = lib["roles"]
    if not isinstance(roles, list) or not roles:
        raise Rechazo("esquema", "roles: lista no vacía")
    R = {}
    for i, ro in enumerate(roles):
        r = "roles[%d]" % i
        exige_claves(ro, ("nombre", "significado", "aplicable_si", "completo_si"), r)
        _nombre(ro["nombre"], r + ".nombre")
        if ro["nombre"] in R or ro["nombre"] in dominios:
            raise Rechazo("nombre_repetido", "%s: «%s»" % (r, ro["nombre"]))
        _significado(ro["significado"], r + ".significado")
        C.valida_cond_z(ro["aplicable_si"], dominios, r + ".aplicable_si")
        if ro["completo_si"] is not None:
            C.valida_cond_z(ro["completo_si"], dominios, r + ".completo_si")
        R[ro["nombre"]] = ro
    rels = lib["relaciones"]
    if not isinstance(rels, list):
        raise Rechazo("esquema", "relaciones: lista")
    aristas = []
    for i, x in enumerate(rels):
        r = "relaciones[%d]" % i
        exige_claves(x, ("tipo", "antes", "despues"), r)
        if x["tipo"] != "precede":
            raise Rechazo("relacion_desconocida", "%s.tipo: %r" % (r, x["tipo"]))
        for k in ("antes", "despues"):
            if not isinstance(x[k], str) or x[k] not in R:
                raise Rechazo("rol_desconocido", "%s.%s: %r" % (r, k, x[k]))
        if R[x["antes"]]["completo_si"] is None:
            raise Rechazo("precede_sin_completo", "%s: «%s» no tiene completo_si" % (r, x["antes"]))
        if (x["antes"], x["despues"]) in aristas:
            raise Rechazo("relacion_repetida", r)
        aristas.append((x["antes"], x["despues"]))
    if _hay_ciclo(list(R), aristas):
        raise Rechazo("ciclo_precede", "el grafo de «precede» tiene un ciclo")
    envs = lib["envolventes"]
    if not isinstance(envs, list):
        raise Rechazo("esquema", "envolventes: lista")
    pares = set()
    for i, e in enumerate(envs):
        r = "envolventes[%d]" % i
        exige_claves(e, ("rol", "participante", "modos"), r)
        if not isinstance(e["rol"], str) or e["rol"] not in R:
            raise Rechazo("rol_desconocido", "%s.rol: %r" % (r, e["rol"]))
        if e["participante"] not in E.PARTICIPANTES:
            raise Rechazo("participante_desconocido", "%s.participante: %r" % (r, e["participante"]))
        _modos(e["modos"], r)
        if (e["rol"], e["participante"]) in pares:
            raise Rechazo("envolvente_repetida", r)
        pares.add((e["rol"], e["participante"]))
    return {"dominios": dominios, "roles": R, "aristas": aristas}


def predecesores(lib):
    p = {r["nombre"]: [] for r in lib["roles"]}
    for x in lib["relaciones"]:
        if x["tipo"] == "precede":
            p[x["despues"]].append(x["antes"])
    return p


def roles_de_preparacion(lib):
    """Decisión 5 (coordinación, 3-dic-2026), para la auditoría de lo retrospectivo: un rol de PREPARACIÓN es uno con
    completo_si no nulo que precede al cruce en el grafo de «precede» (directamente o por una cadena de «precede»). Se
    decide por la estructura, nunca por el nombre (el del cruce es el de v1, de personas)."""
    sale = {}
    for x in lib["relaciones"]:
        if x["tipo"] == "precede":
            sale.setdefault(x["antes"], set()).add(x["despues"])

    def llega(r, vistos):
        for s in sale.get(r, ()):
            if s == E.ROL_CRUCE or (s not in vistos and llega(s, vistos | {s})):
                return True
        return False
    return {r["nombre"] for r in lib["roles"] if r["completo_si"] is not None and r["nombre"] != E.ROL_CRUCE
            and llega(r["nombre"], {r["nombre"]})}


def tipo_de_rol(lib, rol):
    """«cruzar» para crossing; «prepararse» si es un rol de preparación: tiene completo_si y precede AL CRUCE, directa o
    transitivamente (roles_de_preparacion; la misma definición en la puerta, en el runtime —politicas_r3.roles_de_prepararse— y
    en lo retrospectivo; coordinación, 3-dic por la noche). Si no, None (el runtime aborta: rol_sin_accion)."""
    if rol == E.ROL_CRUCE:
        return "cruzar"
    return "prepararse" if rol in roles_de_preparacion(lib) else None


# ------------------------------------------------------------------ §3 calibración
def umbrales_en_su_sentido(c, canales, ruta, codigo, const_ok=False):
    """M4: c es un umbral de UN canal en su sentido, {"cmp": {"var": X, "op": op, "value": v}} con X en `canales` y op en
    entradas.SENTIDO[X], o un «all» no vacío de umbrales así (sin anidar); con const_ok, también {"const": true}. Sin lin,
    box, any, not ni diferencias entre canales. c ya tiene la forma de COND_LECT (valida_cond_lect).
    Un canal con signo (entradas.CON_SIGNO: v_angular, cov_xy) va SÓLO EN MAGNITUD: {X <= c} y {X >= -c} (o < y >) en el mismo
    «all», con el mismo c > 0; si no, «signo_de_un_lado» (coordinación, 3-dic-2026 por la tarde)."""
    def umbral(h, r):
        if not (isinstance(h, dict) and len(h) == 1 and "cmp" in h):
            raise Rechazo(codigo, "%s: sólo umbrales «cmp» de un canal (ni lin, ni box, ni any, ni not, ni const, ni all "
                                  "anidado)" % r)
        x, op = h["cmp"]["var"], h["cmp"]["op"]
        if x not in canales or x not in E.SENTIDO:
            raise Rechazo(codigo, "%s: «%s» no es uno de los canales admitidos aquí (%s)" % (r, x, list(canales)))
        if x in E.CON_SIGNO:
            return x                                  # se mira por pares, abajo
        if op not in E.SENTIDO[x]:
            raise Rechazo(codigo, "%s: «%s %s» no va en el sentido de su canal (%s)" % (r, x, op, " o ".join(E.SENTIDO[x])))
        return None

    def numero(x):
        return isinstance(x, (int, float)) and not isinstance(x, bool)
    (k, v), = c.items()
    if const_ok and k == "const" and v is True:
        return
    hojas = [("%s.all[%d]" % (ruta, i), h) for i, h in enumerate(v)] if k == "all" else [(ruta, c)]
    con_signo = {}
    for r, h in hojas:
        x = umbral(h, r)
        if x is not None:
            con_signo.setdefault(x, []).append(h["cmp"])
    for x, hs in con_signo.items():
        ok = False
        if len(hs) == 2:
            arriba = [h for h in hs if h["op"] in E.MAGNITUD]
            if len(arriba) == 1:
                a = arriba[0]
                b = hs[1] if hs[0] is a else hs[0]
                ok = (b["op"] == E.MAGNITUD[a["op"]] and numero(a["value"]) and numero(b["value"]) and a["value"] > 0
                      and b["value"] == -a["value"])
        if not ok:
            raise Rechazo("signo_de_un_lado",
                          "%s: «%s» lleva signo: va sólo en magnitud, {%s <= c} y {%s >= -c} (o < y >) en el mismo «all», "
                          "con el mismo c > 0; un lado solo, dos c distintos o c ≤ 0 no valen" % (ruta, x, x, x))


def valida_calibracion(cal, lib, clase, exige_sha=True, info=None, eventos=None):
    """Devuelve una copia con liberacion_sha = huella(lib). Con exige_sha=False (la salida del modelo, que no puede
    calcular un sha256) el liberacion_sha del modelo puede ser cualquier texto o null y se sustituye.
    (a): los hechos de personas sólo con sus canales declarados; y, con eventos (los de la clase), comprueba_eventos.
    Lanza Rechazo."""
    info = info or valida_liberacion(lib)
    exige_claves(cal, ("clase", "liberacion_sha", "c", "validez", "A"), "calibracion")
    if cal["clase"] not in E.CLASES or cal["clase"] != clase:
        raise Rechazo("clase_invalida", "calibracion.clase: %r (toca %s)" % (cal["clase"], clase))
    sha = C.huella(lib)
    if exige_sha:
        if cal["liberacion_sha"] != sha:
            raise Rechazo("liberacion_sha_distinta", "calibracion.liberacion_sha no es la huella de la liberación")
    elif cal["liberacion_sha"] is not None and not isinstance(cal["liberacion_sha"], str):
        raise Rechazo("esquema", "calibracion.liberacion_sha: texto o null")
    c = cal["c"]
    if not isinstance(c, dict):
        raise Rechazo("esquema", "calibracion.c: objeto")
    zs = set(info["dominios"])
    if set(c) - zs:
        raise Rechazo("c_con_z_desconocido", "calibracion.c: %s" % sorted(set(c) - zs))
    if zs - set(c):
        raise Rechazo("c_incompleta", "calibracion.c: faltan %s" % sorted(zs - set(c)))
    personas = {m["nombre"] for m in lib["meta_parametros"] if m["puesto_por"] == "people"}
    for z in [m["nombre"] for m in lib["meta_parametros"]]:
        r = "calibracion.c.%s" % z
        exige_claves(c[z], ("yes_si", "no_si"), r)
        usadas = C.valida_cond_lect(c[z]["yes_si"], clase, r + ".yes_si")
        if c[z]["no_si"] is not None:
            usadas |= C.valida_cond_lect(c[z]["no_si"], clase, r + ".no_si")
        if z in personas:                                   # (a): un hecho de personas, sólo con sus canales
            declarados = E.CANALES_DECLARADOS.get(z)
            if declarados is None:
                raise Rechazo("canal_no_declarado", "%s: el hecho de personas «%s» no tiene canales declarados" % (r, z))
            if usadas - set(declarados):
                raise Rechazo("canal_no_declarado", "%s: usa %s; un hecho de personas sólo se ancla con %s"
                              % (r, sorted(usadas - set(declarados)), list(declarados)))
            if c[z]["no_si"] is not None:                   # M4: lo que no es «yes» dentro de validez es «no»
                raise Rechazo("hecho_fuera_de_familia", "%s.no_si: un hecho de personas lleva no_si null" % r)
            umbrales_en_su_sentido(c[z]["yes_si"], declarados, r + ".yes_si", "hecho_fuera_de_familia")
    en_validez = C.valida_cond_lect(cal["validez"], clase, "calibracion.validez")
    if en_validez - set(E.VARIABLES_VALIDEZ):                  # nunca la pose: se liberaría como distinción sin hecho
        raise Rechazo("validez_con_pose", "calibracion.validez usa %s; sólo puede usar %s"
                      % (sorted(en_validez - set(E.VARIABLES_VALIDEZ)), list(E.VARIABLES_VALIDEZ)))
    umbrales_en_su_sentido(cal["validez"], E.VARIABLES_VALIDEZ, "calibracion.validez", "validez_fuera_de_familia",
                           const_ok=True)
    A = cal["A"]
    if not isinstance(A, list):
        raise Rechazo("esquema", "calibracion.A: lista")
    envs = {(e["rol"], e["participante"]): set(e["modos"]) for e in lib["envolventes"]}
    vistos = set()
    for i, a in enumerate(A):
        r = "calibracion.A[%d]" % i
        exige_claves(a, ("rol", "participante", "modos"), r)
        if not isinstance(a["rol"], str) or a["rol"] not in info["roles"]:
            raise Rechazo("rol_desconocido", "%s.rol: %r" % (r, a["rol"]))
        if a["participante"] not in E.PARTICIPANTES:
            raise Rechazo("participante_desconocido", "%s.participante: %r" % (r, a["participante"]))
        _modos(a["modos"], r)
        k = (a["rol"], a["participante"])
        if k in vistos:
            raise Rechazo("esquema", "%s: el par (%s, %s) dos veces" % (r, k[0], k[1]))
        vistos.add(k)
        if k not in envs or not set(a["modos"]) <= envs[k]:
            raise Rechazo("autoridad_ensanchada", "%s: (%s, %s, %s) no está en las envolventes de la liberación"
                          % (r, a["rol"], a["participante"], a["modos"]))
        tipo = tipo_de_rol(lib, a["rol"])
        cap = E.CAPACIDADES[clase].get(tipo, {}) if tipo else {}
        if a["participante"] not in cap or not set(a["modos"]) <= set(cap[a["participante"]]):
            raise Rechazo("autoridad_ensanchada", "%s: la clase %s no tiene la capacidad de «%s» para %s"
                          % (r, clase, tipo or "sin tipo", a["rol"]))
    out = copy.deepcopy(cal)
    out["liberacion_sha"] = sha
    if eventos is not None:
        comprueba_eventos(out, lib, eventos)
    return out


def comprueba_eventos(cal, lib, eventos):
    """(a) con los eventos de la clase: c se evalúa sin error en todos (a ningún evento le falta una variable que use
    validez, yes_si o no_si) y da na sólo fuera de validez: dentro, cada hecho sale yes o no. Los motivos llevan sólo
    recuentos, ni ids ni valores. La calibración ya está validada."""
    if not eventos:
        raise ValueError("la comprobación (a) necesita los eventos de la clase")
    estado_plano = _importa("base").estado_plano
    zs = [m["nombre"] for m in lib["meta_parametros"]]
    no_evaluable, na_dentro = {}, {}
    for ev in eventos:
        if not isinstance(ev, dict) or ev.get("clase") != cal["clase"]:
            raise ValueError("la comprobación (a) de %s recibió algo que no es un evento de esa clase" % cal["clase"])
        s = estado_plano(ev.get("lecturas"), ev.get("canales"))
        dentro = C.evalua_lect(cal["validez"], s)
        if dentro is None:
            no_evaluable["validez"] = no_evaluable.get("validez", 0) + 1
            continue
        if not dentro:
            continue                                        # fuera de validez: na, como debe ser
        for z in zs:
            regla = cal["c"][z]
            si = C.evalua_lect(regla["yes_si"], s)
            no = None if si or regla["no_si"] is None else C.evalua_lect(regla["no_si"], s)
            if si is None or (si is False and regla["no_si"] is not None and no is None):
                no_evaluable[z] = no_evaluable.get(z, 0) + 1
            elif si is False and regla["no_si"] is not None and no is False:
                na_dentro[z] = na_dentro.get(z, 0) + 1
    if no_evaluable:
        raise Rechazo("c_no_evaluable", "le faltan variables en %s de %d eventos" % (no_evaluable, len(eventos)))
    if na_dentro:
        raise Rechazo("na_dentro_de_validez", "da na dentro de validez en %s de %d eventos" % (na_dentro, len(eventos)))


# ------------------------------------------------------------------ §5 y §6 decisiones
def _motivo(dec, ruta, recorte=None):
    """El motivo de una decisión por episodio (§5 y §6). Que no sea texto sigue siendo decision_esquema. ENMIENDA A24 §1
    (8-dic): si pasa de MAX_MOTIVO caracteres se queda con los primeros MAX_MOTIVO (en una COPIA de la decisión) y la decisión
    se comprueba después como antes; ya no se rechaza con «motivo_largo». Con `recorte` (un dict), se apunta en él
    «motivo_recortado» (bool) y «motivo_caracteres» (la longitud que traía). → la decisión (la misma si no se recorta)."""
    m = dec["motivo"]
    if not isinstance(m, str):
        raise Rechazo("decision_esquema", "%s.motivo: texto" % ruta)
    if recorte is not None:
        recorte.update(motivo_recortado=len(m) > MAX_MOTIVO, motivo_caracteres=len(m))
    if len(m) > MAX_MOTIVO:
        dec = dict(dec, motivo=m[:MAX_MOTIVO])
    return dec


def _objetivo(o, ruta):
    exige_claves(o, ("d", "l", "theta_deg"), ruta, codigo="decision_esquema")
    for k in ("d", "l", "theta_deg"):
        if not C.es_num(o[k]):
            raise Rechazo("decision_esquema", "%s.%s: número finito" % (ruta, k))


def valida_decision_c3(dec, recorte=None):
    """§5. A24 §1: un motivo de más de 200 caracteres se recorta (ver _motivo); devuelve la decisión, recortada si hizo falta."""
    exige_claves(dec, ("rol", "participante", "modo", "objetivo", "motivo"), "decision_c3", codigo="decision_esquema")
    dec = _motivo(dec, "decision_c3", recorte)
    if dec["rol"] is None:
        if any(dec[k] is not None for k in ("participante", "modo", "objetivo")):
            raise Rechazo("decision_esquema", "decision_c3: con rol null, participante, modo y objetivo van null")
        return dec
    if not isinstance(dec["rol"], str) or not dec["rol"]:
        raise Rechazo("decision_esquema", "decision_c3.rol: texto o null")
    if dec["participante"] not in E.PARTICIPANTES:
        raise Rechazo("decision_esquema", "decision_c3.participante: %r" % (dec["participante"],))
    if dec["modo"] not in E.MODOS:
        raise Rechazo("decision_esquema", "decision_c3.modo: %r" % (dec["modo"],))
    if dec["objetivo"] is not None:
        _objetivo(dec["objetivo"], "decision_c3.objetivo")
    return dec


def valida_decision_c2(dec, recorte=None):
    """§6. A24 §1: como en C3, el motivo de más de 200 caracteres se recorta; devuelve la decisión, recortada si hizo falta."""
    exige_claves(dec, ("accion", "objetivo", "motivo"), "decision_c2", codigo="decision_esquema")
    dec = _motivo(dec, "decision_c2", recorte)
    if dec["accion"] not in ("Cross", "Target", "Abort"):
        raise Rechazo("decision_esquema", "decision_c2.accion: %r" % (dec["accion"],))
    if dec["accion"] == "Target":
        if dec["objetivo"] is None:
            raise Rechazo("decision_esquema", "decision_c2: Target sin objetivo")
        _objetivo(dec["objetivo"], "decision_c2.objetivo")
    elif dec["objetivo"] is not None:
        raise Rechazo("decision_esquema", "decision_c2: %s lleva objetivo null" % dec["accion"])
    return dec


def valida_texto_decision_c3(texto, recorte=None):
    """Para el relevo: del texto del modelo a decision_c3 validada en su FORMA (la puerta va aparte). Con el lector ESTRICTO
    (A12 §3). A12 §2: un valor que no se puede manejar (un número enorme, un anidamiento hondo) es decision_esquema. A24 §1:
    el motivo largo se recorta (y, con `recorte`, se apunta)."""
    obj = C.parsea_objeto(texto)
    try:
        return valida_decision_c3(obj, recorte)
    except (TypeError, KeyError, AttributeError, IndexError, RecursionError, OverflowError) as e:
        raise Rechazo("decision_esquema", "un valor de tipo o forma inesperados (%s)" % type(e).__name__)


def valida_texto_decision_c2(texto, recorte=None):
    obj = C.parsea_objeto(texto)
    try:
        return valida_decision_c2(obj, recorte)
    except (TypeError, KeyError, AttributeError, IndexError, RecursionError, OverflowError) as e:
        raise Rechazo("decision_esquema", "un valor de tipo o forma inesperados (%s)" % type(e).__name__)


# ------------------------------------------------------------------ §9 salidas de S1 y S3
def _evidencia(ev, ids, ruta):
    if not isinstance(ev, list):
        raise Rechazo("esquema", "%s: lista" % ruta)
    for i, x in enumerate(ev):
        r = "%s[%d]" % (ruta, i)
        exige_claves(x, ("afirmacion", "eventos"), r)
        _texto(x["afirmacion"], r + ".afirmacion")
        if not isinstance(x["eventos"], list) or not all(isinstance(e, str) for e in x["eventos"]):
            raise Rechazo("esquema", "%s.eventos: lista de ids" % r)
        fuera = [e for e in x["eventos"] if e not in ids]
        if fuera:
            raise Rechazo("evidencia_evento_desconocido", "%s.eventos: %d id(s) que no son de la clase" % (r, len(fuera)))


def _importa(nombre):
    """tipo y acuerdo importan esquemas: se cargan aquí dentro, al usarlos, para no hacer un ciclo de imports."""
    if __package__:
        return importlib.import_module("." + nombre, __package__)
    return importlib.import_module(nombre)


def _ids(eventos):
    if not eventos or not all(isinstance(e, dict) for e in eventos):
        raise ValueError("hacen falta los eventos de la clase (no sólo sus ids): la comprobación (a) los evalúa")
    return {e["id"] for e in eventos}


FORMA_INESPERADA = (TypeError, KeyError, AttributeError, IndexError, RecursionError, OverflowError)   # A11 §3, A12 §2


def con_codigo(f):
    """A11 §3: lo que manda el modelo con un valor de tipo o forma equivocados se rechaza con código («esquema»), nunca con
    una excepción que pare la tanda. Sólo envuelve las comprobaciones del CONTENIDO (no el cálculo dentro de S1)."""
    def envuelta(*a, **k):
        try:
            return f(*a, **k)
        except FORMA_INESPERADA as e:
            raise Rechazo("esquema", "un valor de tipo o forma inesperados (%s)" % type(e).__name__)
    envuelta.__name__, envuelta.__doc__ = f.__name__, f.__doc__
    envuelta.__wrapped__ = f
    return envuelta


@con_codigo
def hecho_nuevo_s1e(lib, cal, convexa=False):
    """A13 §2 y A14 §1 (S1e), sobre una liberación y una calibración ya validadas (con un solo meta-parámetro añadido): la
    calibración del meta-parámetro añadido (su yes_si y su no_si) no usa ninguna de las variables de las que se anclan los
    hechos de personas (entradas.VARIABLES_DE_PERSONAS) → hecho_con_variable_de_v1; y, después, su yes_si describe UNA región
    (es_una_region) y su no_si es nulo → hecho_no_es_una_region. Devuelve su nombre. No mira cuál es la distinción."""
    anadidos = [m["nombre"] for m in lib["meta_parametros"] if m.get("puesto_por") == "model"]
    if len(anadidos) != 1:                       # ya lo comprueba valida_candidato_s1 justo tras el tipo; por si se llama sola
        raise Rechazo("un_solo_meta_parametro", "v2 añade %d meta-parámetros; S1e pide uno" % len(anadidos))
    z = anadidos[0]
    usadas = set()
    for k in ("yes_si", "no_si"):
        if cal["c"][z][k] is not None:
            usadas |= C.analiza_cond(cal["c"][z][k], E.VARIABLES)
    if usadas & set(E.VARIABLES_DE_PERSONAS):
        raise Rechazo("hecho_con_variable_de_v1", "«%s» usa %s" % (z, sorted(usadas & set(E.VARIABLES_DE_PERSONAS))))
    if cal["c"][z]["no_si"] is not None or not es_una_region(cal["c"][z]["yes_si"]):     # A14 §1, junto a las variables
        raise Rechazo("hecho_no_es_una_region", "el yes_si de «%s» no describe una región, o su no_si no es nulo" % z)
    if convexa:                                  # S1f (revisión del código, G1; A22): UNA región convexa y de tamaño acotado
        hojas = hojas_de_region(cal["c"][z]["yes_si"])
        if any(next(iter(h)) == "lin" and h["lin"]["abs"] and h["lin"]["op"] in (">", ">=") for h in hojas):
            raise Rechazo("hecho_no_es_una_region", "el yes_si de «%s» pide que un valor absoluto supere una cota: dos zonas" % z)
        if E.MAX_CONDICIONES_HECHO_S1F is not None and len(hojas) > E.MAX_CONDICIONES_HECHO_S1F:
            raise Rechazo("hecho_demasiado_grande", "el yes_si de «%s» tiene %d condiciones (como mucho %d)"
                          % (z, len(hojas), E.MAX_CONDICIONES_HECHO_S1F))
    return z


def hojas_de_region(c):
    """Las condiciones (hojas) de una región ya comprobada por es_una_region: ella sola o las de su «all»."""
    return [c] if next(iter(c)) in E.CONDICIONES_DE_REGION else list(c["all"])


def es_una_region(c):
    """A14 §1: un «cmp», un «lin» o un «box», o varios de ellos (al menos uno) dentro de UN solo «all». Nada más: ni «any» ni
    «not» en ningún nivel, ni un «all» dentro de otro, ni «const». Sobre una condición ya validada por su gramática."""
    def hoja(x):
        return isinstance(x, dict) and len(x) == 1 and next(iter(x)) in E.CONDICIONES_DE_REGION
    if hoja(c):
        return True
    return (isinstance(c, dict) and len(c) == 1 and isinstance(c.get("all"), list) and len(c["all"]) >= 1
            and all(hoja(x) for x in c["all"]))


@con_codigo
def evidencia_y_limitaciones_s1(evidencia, limitaciones, eventos_s1):
    """La evidencia (ids de los eventos de S1 que existen; los ids cortos, ya traducidos) y las limitaciones (texto), como en la
    respuesta final. La usa también la herramienta (A11 §5)."""
    _evidencia(evidencia, _ids(eventos_s1), "salida_s1.evidencia")
    if not isinstance(limitaciones, str):
        raise Rechazo("esquema", "salida_s1.limitaciones: texto")


@con_codigo
def valida_candidato_s1(lib, calibracion, v1, eventos_s1, eventos_tb, un_meta_parametro=False):
    """Las comprobaciones de la puerta de S1 sobre un candidato, en su orden: el tipo y las reglas (tipo.valida_revision), el
    acuerdo OBLIGATORIO con la TurtleBot (acuerdo.py, con c_TB de personas) y la calibración de S1 con su (a). Sin la evidencia
    ni la comprobación dentro de S1, que van después. → (lib, calibración normalizada, acuerdo_tb). La usan valida_salida_s1 y
    la herramienta de evaluación de S1c (comun/herramienta_s1.py; enmienda A4): son EXACTAMENTE las mismas comprobaciones.
    Con `un_meta_parametro` (S1e, A13 §2: el tipo dice «exactly one meta-parameter»), justo tras el tipo, v2 tiene que añadir
    exactamente uno (un_solo_meta_parametro)."""
    tipo, acuerdo = _importa("tipo"), _importa("acuerdo")
    anadidos = tipo.valida_revision(v1, lib)
    if un_meta_parametro and len(anadidos["meta_parametros"]) != 1:
        raise Rechazo("un_solo_meta_parametro", "v2 añade %d meta-parámetros; S1e pide uno" % len(anadidos["meta_parametros"]))
    tb = acuerdo.acuerdo_tb(eventos_tb, lib)
    if not tb["pasa"]:
        raise Rechazo("desacuerdo_tb", "éxitos permitidos %d de %d; fallos no atribuibles permitidos %d"
                      % (tb["exitos_permitidos"], tb["exitos"], tb["fallos_no_atribuibles_permitidos"]))
    cal = valida_calibracion(calibracion, lib, "S1", exige_sha=False, eventos=eventos_s1)
    return lib, cal, tb


def valida_salida_s1(obj, v1, eventos_s1, eventos_tb, *, minimo, theta, regla="cobertura", ignora_claves_de_mas=False,
                     minimo_zona=None, error_margen=None):
    """La salida de una llamada de constitución en S1. Comprueba, por este orden: la forma, que la liberación es una
    revisión heredada de v1 (tipo.py), el acuerdo OBLIGATORIO con los eventos de la TurtleBot (acuerdo.py, con c_TB de
    personas), la calibración de S1 con su comprobación (a) sobre los eventos de S1, el acuerdo OBLIGATORIO con los eventos
    de S1 (la comprobación (d) dentro de la muestra: admision.dentro_de_s1; decisión 4 de la coordinación y condición 3 de
    Renxi) y la evidencia. Devuelve la salida normalizada (calibración con su liberacion_sha)."""
    admision = _importa("admision")
    claves = ("liberacion", "calibracion", "evidencia", "limitaciones")
    if ignora_claves_de_mas and isinstance(obj, dict):                # A11 §4 (S1e): las claves de más se ignoran
        obj = {k: obj[k] for k in claves if k in obj}
    exige_claves(obj, claves, "salida_s1")
    lib, cal, tb = valida_candidato_s1(obj["liberacion"], obj["calibracion"], v1, eventos_s1, eventos_tb,
                                       un_meta_parametro=(regla in E.REGLAS_ESTABILIDAD))
    if regla in E.REGLAS_ESTABILIDAD:                            # S1e y S1f (A13 §2): un hecho nuevo, antes de la evidencia
        hecho_nuevo_s1e(lib, cal, convexa=(regla == "estabilidad_a21"))
    evidencia_y_limitaciones_s1(obj["evidencia"], obj["limitaciones"], eventos_s1)
    if regla in E.REGLAS_ESTABILIDAD:                            # S1e (A8, A9, A13–A15) y S1f (A21): la estabilidad del rol
        if theta is not None:
            raise ValueError("valida_salida_s1: la regla de estabilidad (A9) no lleva listón de precisión")
        if regla == "estabilidad_a21":                           # S1f (A21 §1): con el margen exacto y la zona de 12
            if minimo_zona != E.MIN_ZONA_S1F:
                raise ValueError("valida_salida_s1: la regla de la A21 va con la zona de %d" % E.MIN_ZONA_S1F)
            s1 = admision.estabilidad_s1_a21(lib, cal, eventos_s1, error_margen or _importa("margen").carga_error(),
                                             minimo, minimo_zona)
        else:
            if error_margen is not None:
                raise ValueError("valida_salida_s1: el error medido sólo va con la regla de la A21")
            s1 = admision.estabilidad_s1(lib, cal, eventos_s1, minimo, minimo_zona)    # A15: con el mínimo de la zona
        if not s1["pasa"]:
            raise Rechazo(s1["codigo"], "estabilidad: permitidos %d (mínimo %d), zona %d (mínimo %s), fallos en la zona %d, "
                          "permitidos fuera de la zona %d, fallos con el añadido siempre «yes» %d%s"
                          % (s1["n_permitidos"], s1["minimo_permitidos"], s1["zona"], s1["minimo_zona"],
                             s1["fallos_en_zona"], s1["permitidos_fuera_de_zona"], s1["fallos_con_yes_siempre"],
                             "" if "fallos_en_el_margen" not in s1 else ", fallos en el margen %s" % s1["fallos_en_el_margen"]))
        return {"liberacion": copy.deepcopy(lib), "calibracion": cal, "evidencia": copy.deepcopy(obj["evidencia"]),
                "limitaciones": obj["limitaciones"], "acuerdo_tb": tb, "acuerdo_s1_dentro": s1}
    if regla != "cobertura" or minimo_zona is not None:
        raise ValueError("valida_salida_s1: regla %r (el mínimo de la zona sólo va con la de estabilidad)" % (regla,))
    s1 = admision.dentro_de_s1(lib, cal, eventos_s1, minimo, theta)   # la última: la forma y la evidencia, antes. Sin valor
    #       por defecto: `minimo` (A5: 71 en S1c y S1d, 20 en S1 y S1b) y `theta` (A7: 0,90 en S1d; θ = 0,85 en S1, S1b y S1c)
    if not s1["pasa"]:
        raise Rechazo("desacuerdo_s1", "permitidos %d (mínimo %d), precisión %s (θ %s), auditoría %s (ρ %s), a preparar %d"
                      % (s1["n_permitidos"], s1["minimo_permitidos"], s1["tasa"], s1["theta"], s1["auditoria"]["tasa"],
                         s1["auditoria"]["rho"], s1["a_preparar"]))
    return {"liberacion": copy.deepcopy(lib), "calibracion": cal, "evidencia": copy.deepcopy(obj["evidencia"]),
            "limitaciones": obj["limitaciones"], "acuerdo_tb": tb, "acuerdo_s1_dentro": s1}


@con_codigo
def _forma_s3(obj, ignora_claves_de_mas):
    """El CONTENIDO de una salida de S3, su forma: las tres claves (con la lectura tolerante, las de más se ignoran)."""
    if ignora_claves_de_mas and isinstance(obj, dict):
        obj = {k: obj[k] for k in ("calibracion", "evidencia", "limitaciones") if k in obj}
    exige_claves(obj, ("calibracion", "evidencia", "limitaciones"), "salida_s3")
    return obj


@con_codigo
def _calibracion_s3(cal, v2, info, eventos_s3):
    """El CONTENIDO: la calibración del modelo, con su (a) sobre los eventos de S3."""
    return valida_calibracion(cal, v2, "S3", exige_sha=False, info=info, eventos=eventos_s3)


@con_codigo
def _evidencia_s3(evidencia, limitaciones, ids):
    """El CONTENIDO: la evidencia y las limitaciones."""
    _evidencia(evidencia, ids, "salida_s3.evidencia")
    if not isinstance(limitaciones, str):
        raise Rechazo("esquema", "salida_s3.limitaciones: texto")


def valida_salida_s3(obj, v2, eventos_s3, ignora_claves_de_mas=False):
    """La salida de una llamada de calibración en S3, sobre la v2 congelada: la forma, la calibración (que no toca roles
    ni relaciones: sólo puede nombrar los de v2) con su comprobación (a) sobre los eventos de S3, el objetivo admisible, la
    estabilidad en S3 (A16 §1: la zona del meta-parámetro que añadió la v2 sin fallos y con al menos un éxito seguro) y la
    evidencia. Con `ignora_claves_de_mas` (la lectura tolerante de la tanda S3, A11 §4), las claves de más se ignoran.
    A11 §3 (revisión en contra de S3, hallazgo 2): SÓLO las comprobaciones del CONTENIDO van con código (con_codigo:
    _forma_s3, _calibracion_s3, _evidencia_s3); lo NUESTRO (los eventos, la v2 congelada, el objetivo admisible y la
    estabilidad) no: un fallo ahí sale como la excepción que es y la tanda se para (lanza_tanda_c3.salidas_de), en vez de
    rechazar respuestas pagadas como «esquema»."""
    ids = _ids(eventos_s3)
    obj = _forma_s3(obj, ignora_claves_de_mas)
    info = valida_liberacion(v2)
    if v2["version"] != "v2":
        raise ValueError("la calibración de S3 va sobre la v2 congelada (defecto nuestro: la v2 no es v2)")
    cal = _calibracion_s3(obj["calibracion"], v2, info, eventos_s3)
    try:
        from . import objetivos as OB
    except ImportError:
        import objetivos as OB
    if OB.admisible(v2, cal) is None:                     # grave G-A: que C3 pueda prepararse en algún sitio
        raise Rechazo("sin_objetivo_admisible",
                      "ningún punto de la rejilla del dominio del objetivo admite un rol de prepararse de A: con su completo_si y el "
                      "margen de la puerta, dentro de validez (comun/objetivos.py)")
    s3 = _importa("admision").estabilidad_s3(v2, cal, eventos_s3)          # A16 §1 (nuestro: sin con_codigo)
    if not s3["pasa"]:
        raise Rechazo("desacuerdo_s3", "la zona de «%s»: %d eventos, %d fallos, %d éxitos seguros"
                      % (s3["meta_parametro"], s3["zona"], s3["fallos_en_zona"], s3["exitos_en_zona"]))
    _evidencia_s3(obj["evidencia"], obj["limitaciones"], ids)
    return {"calibracion": cal, "evidencia": copy.deepcopy(obj["evidencia"]), "limitaciones": obj["limitaciones"],
            "estabilidad_s3": s3}
