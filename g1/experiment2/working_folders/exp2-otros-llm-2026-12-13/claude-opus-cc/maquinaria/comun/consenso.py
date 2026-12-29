#!/usr/bin/env python3
"""Ronda 3 · el consenso de las tandas de C3 (contrato §9) · 3-dic-2026 · sin modelos ni red.

Para S1 (constitución: liberación v2 + calibración de S1) y para S3 (calibración de S3 sobre la v2 congelada):

  1. Cada salida se valida (esquemas.valida_salida_s1 / _s3, con la comprobación (a) de la calibración sobre los
     eventos de la clase). Las que no valen, o no llegaron, cuentan como voto en contra: el consenso es k de n con n
     fijo (4 de 5 en E0; 8 de 10 en E1).
  2. ESTRUCTURA, por equivalencia salvo el nombre de lo añadido. Dos salidas son la misma estructura si hay una forma
     de emparejar sus meta-parámetros añadidos y sus roles añadidos (los de v1 van con su nombre) con la que coinciden:
       · la tabla de aplicable_si de cada rol sobre TODAS las combinaciones de valores de Z (yes, no, na), con tres
         salidas: applicable, inapplicable o sin resolver (si nombra un z con na), que es lo que usa la base;
       · la tabla de completo_si (o que no lo tiene);
       · el grafo de «precede»;
       · las envolventes;
       · y la autoridad A de la calibración (nuestro: si no, la autoridad congelada la decidiría una sola salida).
     Hace falta un grupo de al menos k salidas válidas con la misma estructura. Con más de 4 añadidos de un tipo la
     salida no se compara (estructura_no_comparable) y cuenta en contra.
  3. PARTICIÓN de los eventos de la clase, evento a evento: cada salida del grupo da a cada evento su vector de valores
     de Z (con los nombres llevados a los de la primera salida del grupo). Un evento tiene mayoría si al menos k
     salidas le dan el mismo vector. Hay consenso si al menos el 90 % de los eventos tienen mayoría
     (entradas.FRACCION_CON_MAYORIA). DECISIÓN NUESTRA (coordinación, 3-dic-2026): pedir mayoría en todos los eventos
     dejaba que un solo evento de frontera tumbara el consenso. La estructura sigue siendo k de n, estricto.
  4. Se congela la salida MEDOIDE: la del grupo cuyo vector coincide con la mayoría en más eventos, contando sólo los
     eventos con mayoría; en empate, la de índice menor.

escalera_s1 / escalera_s3 son el gancho de E1: si E0 no da acuerdo y llegan las 5 salidas de E1, se repite con las 10
(8 de 10). Si tampoco, no hay v2 (o no hay calibración). El informe sólo lleva recuentos e índices, nunca eventos.
"""
import itertools
from collections import Counter
from fractions import Fraction

try:
    from . import base as B, condiciones as C, entradas as E, esquemas as S
except ImportError:
    import base as B, condiciones as C, entradas as E, esquemas as S

Rechazo = C.Rechazo
TOPE_ANADIDOS = 4


# ------------------------------------------------------------------ estructura
def _partes(lib, lib_base):
    zb = [m["nombre"] for m in lib_base["meta_parametros"]]
    rb = [r["nombre"] for r in lib_base["roles"]]
    za = [m["nombre"] for m in lib["meta_parametros"] if m["nombre"] not in zb]
    ra = [r["nombre"] for r in lib["roles"] if r["nombre"] not in rb]
    return zb, za, rb, ra


def _tablas(lib, orden_z):
    """{rol: (tabla de aplicable_si, tabla de completo_si o None)} sobre todas las combinaciones, en el orden orden_z."""
    combos = list(itertools.product(E.VALORES_Z, repeat=len(orden_z)))
    out = {}
    for ro in lib["roles"]:
        ap, co = ro["aplicable_si"], ro["completo_si"]
        toca = C.toca_z(ap)
        ta, tc = [], []
        for combo in combos:
            g = dict(zip(orden_z, combo))
            ta.append("U" if any(g[z] == "na" for z in toca) else ("T" if C.evalua_z(ap, g) else "F"))
            if co is not None:
                tc.append("T" if C.cumple_z(co, g) else "F")
        out[ro["nombre"]] = ("".join(ta), "".join(tc) if co is not None else None)
    return out


def _firma(lib, cal, tablas, nombre_rol):
    """Lo que tiene que coincidir, con los roles ya llevados a su nombre común."""
    roles = tuple(sorted((nombre_rol[r], t[0], t[1] or "") for r, t in tablas.items()))
    aristas = tuple(sorted((nombre_rol[x["antes"]], nombre_rol[x["despues"]]) for x in lib["relaciones"]))
    envs = tuple(sorted((nombre_rol[e["rol"]], e["participante"], tuple(sorted(e["modos"]))) for e in lib["envolventes"]))
    aut = tuple(sorted((nombre_rol[a["rol"]], a["participante"], tuple(sorted(a["modos"]))) for a in cal["A"]))
    return roles, aristas, envs, aut


def comparable(lib, lib_base):
    _, za, _, ra = _partes(lib, lib_base)
    return len(za) <= TOPE_ANADIDOS and len(ra) <= TOPE_ANADIDOS


def equivalencia(ref, otra, lib_base):
    """ref y otra: (liberación, calibración) ya validadas. Si son la misma estructura salvo el nombre de lo añadido,
    devuelve {nombre de z en otra: nombre de z en ref}; si no, None."""
    (lib_r, cal_r), (lib_o, cal_o) = ref, otra
    zb, za_r, rb, ra_r = _partes(lib_r, lib_base)
    _, za_o, _, ra_o = _partes(lib_o, lib_base)
    if len(za_r) != len(za_o) or len(ra_r) != len(ra_o):
        return None
    if not (comparable(lib_r, lib_base) and comparable(lib_o, lib_base)):
        return None
    nom_r = {r: r for r in rb}
    nom_r.update({r: "+%d" % i for i, r in enumerate(ra_r)})
    firma_r = _firma(lib_r, cal_r, _tablas(lib_r, zb + za_r), nom_r)
    for pz in itertools.permutations(range(len(za_o))):
        orden_o = zb + [za_o[i] for i in pz]               # el k-ésimo añadido de otra va con el k-ésimo de ref
        tab_o = _tablas(lib_o, orden_o)
        for pr in itertools.permutations(range(len(ra_o))):
            nom_o = {r: r for r in rb}
            nom_o.update({ra_o[i]: "+%d" % k for k, i in enumerate(pr)})
            if _firma(lib_o, cal_o, tab_o, nom_o) == firma_r:
                m = {z: z for z in zb}
                m.update({za_o[i]: za_r[k] for k, i in enumerate(pz)})
                return m
    return None


# ------------------------------------------------------------------ partición y medoide
def _vectores(lib, cal, eventos, a_ref, orden_ref):
    propio = {r: p for p, r in a_ref.items()}
    out = []
    for ev in eventos:
        g = B.valores_z(cal, B.estado_plano(ev.get("lecturas"), ev.get("canales")))
        out.append(tuple(g[propio[z]] for z in orden_ref))
    return out


def _a_objeto(s):
    if s is None:
        raise Rechazo("sin_salida", "la llamada no dio salida")
    if isinstance(s, str):
        return C.parsea_objeto(s)
    if isinstance(s, dict):
        return s
    raise Rechazo("no_parseable", "ni texto ni objeto")


def _consenso(validas, invalidas, eventos, k, n, lib_base, clase):
    """validas: [(índice, salida normalizada)] con «liberacion» y «calibracion»."""
    informe = {"clase": clase, "k": k, "n": n, "validas": len(validas), "invalidas": invalidas,
               "estructura": None, "particion": None, "medoide": None, "acuerdo": False, "congelada": None}
    grupos = []
    for i, s in validas:
        lib, cal = s["liberacion"], s["calibracion"]
        if not comparable(lib, lib_base):
            informe["invalidas"].append({"indice": i, "codigo": "estructura_no_comparable"})
            continue
        for gr in grupos:
            m = equivalencia((gr["ref"]["liberacion"], gr["ref"]["calibracion"]), (lib, cal), lib_base)
            if m is not None:
                gr["miembros"].append((i, s, m))
                break
        else:
            grupos.append({"ref": s, "miembros": [(i, s, {z["nombre"]: z["nombre"] for z in lib["meta_parametros"]})]})
    mayor = max(grupos, key=lambda gr: len(gr["miembros"])) if grupos else None   # en empate, el primero
    tam = len(mayor["miembros"]) if mayor else 0
    informe["estructura"] = {"grupos": [len(gr["miembros"]) for gr in grupos], "mayor": tam, "pasa": tam >= k}
    if tam < k:
        return informe
    orden_ref = [m["nombre"] for m in mayor["ref"]["liberacion"]["meta_parametros"]]
    vect = {i: _vectores(s["liberacion"], s["calibracion"], eventos, m, orden_ref) for i, s, m in mayor["miembros"]}
    mayoria, sin_mayoria = [], 0
    for j in range(len(eventos)):
        (v, c), = Counter(vect[i][j] for i in vect).most_common(1) or [((), 0)]
        if c >= k:
            mayoria.append(v)
        else:
            mayoria.append(None)
            sin_mayoria += 1
    con = len(eventos) - sin_mayoria
    fraccion = Fraction(con, len(eventos)) if eventos else None          # exacta: 9/10 es el 90 %, sin coma flotante
    pasa = fraccion is not None and fraccion >= E.FRACCION_CON_MAYORIA
    informe["particion"] = {"eventos": len(eventos), "con_mayoria": con, "sin_mayoria": sin_mayoria,
                            "porcentaje_con_mayoria": None if fraccion is None else round(100 * float(fraccion), 2),
                            "minimo_porcentaje": round(100 * float(E.FRACCION_CON_MAYORIA), 2), "pasa": pasa}
    if not pasa:
        return informe
    # el medoide se compara sólo en los eventos con mayoría
    coincide = {i: sum(1 for j in range(len(eventos)) if mayoria[j] is not None and vect[i][j] == mayoria[j])
                for i in vect}
    medoide = min(vect, key=lambda i: (-coincide[i], i))
    s = next(s for i, s, _ in mayor["miembros"] if i == medoide)
    informe.update(medoide=medoide, coincidencias_medoide=coincide[medoide], acuerdo=True)
    informe["congelada"] = {"liberacion": s["liberacion"], "calibracion": s["calibracion"]} if clase == "S1" \
        else {"calibracion": s["calibracion"]}
    return informe


def consenso_s1(salidas, v1, eventos_s1, eventos_tb, minimo, theta, k=E.CONSENSO_E0[0], n=E.CONSENSO_E0[1]):
    """salidas: lista de n salidas (texto del modelo, objeto o None si la llamada falló). `minimo` y `theta`: los de la
    comprobación dentro de S1 del intento (A5: 71 en S1c, 20 en S1 y S1b; θ = 0,85), sin valor por defecto. El voto de 4 de 5
    es de S1, S1b y S1c; S1d congela una respuesta (escalera_una_s1, enmienda A7)."""
    if len(salidas) != n:
        raise ValueError("hacen falta %d salidas (las que faltan, como None)" % n)
    validas, invalidas = [], []
    for i, s in enumerate(salidas):
        try:
            validas.append((i, S.valida_salida_s1(_a_objeto(s), v1, eventos_s1, eventos_tb, minimo=minimo, theta=theta)))
        except Rechazo as r:
            invalidas.append({"indice": i, "codigo": r.codigo})
    inf = _consenso(validas, invalidas, eventos_s1, k, n, v1, "S1")
    if inf["acuerdo"]:
        acuerdo = _importa_acuerdo()
        c = inf["congelada"]
        inf["acuerdo_s1_informado"] = acuerdo.recuento(eventos_s1, c["liberacion"], c["calibracion"])
        inf["acuerdo_tb"] = acuerdo.acuerdo_tb(eventos_tb, c["liberacion"])
    return inf


def consenso_s3(salidas, v2, eventos_s3, k=E.CONSENSO_E0[0], n=E.CONSENSO_E0[1]):
    if len(salidas) != n:
        raise ValueError("hacen falta %d salidas (las que faltan, como None)" % n)
    validas, invalidas = [], []
    for i, s in enumerate(salidas):
        try:
            norm = S.valida_salida_s3(_a_objeto(s), v2, eventos_s3)
            validas.append((i, dict(norm, liberacion=v2)))
        except Rechazo as r:
            invalidas.append({"indice": i, "codigo": r.codigo})
    inf = _consenso(validas, invalidas, eventos_s3, k, n, v2, "S3")
    if inf["acuerdo"]:
        inf["acuerdo_s3_informado"] = _importa_acuerdo().recuento(eventos_s3, v2, inf["congelada"]["calibracion"])
    return inf


def _importa_acuerdo():
    try:
        from . import acuerdo
    except ImportError:
        import acuerdo
    return acuerdo


# ------------------------------------------------------------------ el gancho de E1
def _escalera(fn, salidas_e0, salidas_e1, *args):
    r0 = fn(salidas_e0, *args, k=E.CONSENSO_E0[0], n=E.CONSENSO_E0[1])
    if r0["acuerdo"]:
        return dict(r0, escalon="E0", siguiente=None)
    if salidas_e1 is None:
        return dict(r0, escalon="E0", siguiente="E1")
    r1 = fn(list(salidas_e0) + list(salidas_e1), *args, k=E.CONSENSO_E1[0], n=E.CONSENSO_E1[1])
    return dict(r1, escalon="E1", siguiente=None if r1["acuerdo"] else "sin_acuerdo")


def escalera_s1(salidas_e0, v1, eventos_s1, eventos_tb, salidas_e1=None, *, minimo, theta):
    """E0 con 5; si no hay acuerdo y se pasan las 5 de E1, 8 de las 10. «siguiente»: None, "E1" o "sin_acuerdo"
    (no hay v2). `minimo` y `theta`, los del intento (enmienda A5)."""
    return _escalera(consenso_s1, salidas_e0, salidas_e1, v1, eventos_s1, eventos_tb, minimo, theta)


# ------------------------------------------------------------------ S1d: una respuesta congelada (enmienda A7 §2, D19)
def _rand(a, b):
    """El acuerdo de dos particiones de los mismos eventos (dadas por la clase de cada evento): la fracción de PAREJAS de
    eventos en las que coinciden (las dos los juntan o las dos los separan). No pide la misma estructura."""
    n = len(a)
    if n < 2:
        return None
    par = Counter(zip(a, b))
    junta = sum(c * (c - 1) // 2 for c in par.values())
    ja, jb = (sum(c * (c - 1) // 2 for c in Counter(x).values()) for x in (a, b))
    tot = n * (n - 1) // 2
    return Fraction(tot - ja - jb + 2 * junta, tot)


def seleccion_s1(salidas, v1, eventos_s1, eventos_tb, minimo, theta, regla="cobertura", todas=False, primera=False,
                 minimo_zona=None):
    """Enmienda A7 §2 (D19), sólo en el paso S1 desde S1d: UNA respuesta congelada por una regla fijada antes, en vez del
    voto de 4 de 5. Entre las salidas que pasan TODAS las comprobaciones (valida_salida_s1, con el mínimo y el listón del
    intento):
      1. el mayor grupo de la misma estructura (la equivalencia de siempre: precede, tablas de verdad, envolventes y
         autoridad, salvo el nombre de lo añadido);
      2. si dos grupos empatan, el que contiene el número de salida menor;
      3. dentro del grupo, la salida cuya partición de los eventos de S1 coincide más con las demás del grupo (en eventos
         con el mismo vector de valores de Z, con los nombres llevados a los de la referencia del grupo); en empate, la de
         número menor;
      4. con una sola válida, ésa.
    Informa de cuántas valen, los tamaños de los grupos, el acuerdo por parejas de las particiones (en todas las parejas de
    válidas, el de parejas de eventos; en las de la misma estructura, también la fracción de eventos con el mismo vector) y
    las cifras dentro de la muestra de cada válida. Con ninguna válida, no hay acuerdo.

    S1e (enmienda A10, D27): con `primera`, la que se USA es la PRIMERA válida en el orden de las llamadas y las demás válidas
    se guardan en ese orden; los grupos, el medoide y el acuerdo por parejas sólo se informan (no deciden nada).
    S1e (enmiendas A8 y A9): `regla` "estabilidad" (dentro de S1, ningún fallo entre los permitidos y al menos `minimo`, 22;
    `theta` None) y `todas`: se guardan
    TODAS las que pasan, en orden (A8 §4): la primera, la de esta regla; las demás, la misma regla aplicada al resto
    («orden»: los números en orden; «congeladas_en_orden»: cada una con su liberación y su calibración)."""
    validas, invalidas = [], []
    for i, s in enumerate(salidas):
        try:
            validas.append((i, S.valida_salida_s1(_a_objeto(s), v1, eventos_s1, eventos_tb, minimo=minimo, theta=theta,
                                                  regla=regla, ignora_claves_de_mas=(regla in E.REGLAS_ESTABILIDAD),
                                                  minimo_zona=minimo_zona)))
        except Rechazo as r:
            invalidas.append({"indice": i, "codigo": r.codigo})
    cifras = {}
    for i, s in validas:
        d = s["acuerdo_s1_dentro"]
        if regla in E.REGLAS_ESTABILIDAD:
            cifras[str(i)] = {"permitidos": d["n_permitidos"], "exitos": d["exitos"], "fallos": d["fallos"],
                              "fuera": d["a_preparar"], "detenidos": d["detenidos"], "zona": d["zona"]}
            if "fallos_en_el_margen" in d:                        # S1f (A21 §3)
                cifras[str(i)].update(fallos_en_el_margen=d["fallos_en_el_margen"],
                                      fallos_fuera_solo_por_lectura_sin_error=d["fallos_fuera_solo_por_lectura_sin_error"])
        else:
            cifras[str(i)] = {"permitidos": d["n_permitidos"], "exitos": d["exitos"], "precision": d["tasa"],
                              "fuera": d["a_preparar"], "auditoria": d["auditoria"]["tasa"]}
    informe = {"clase": "S1", "regla": ("la primera que pasa, en el orden de las llamadas; las demás, guardadas en ese orden "
                                        "(enmienda A10)" if primera else
                                        "todas las que pasan, en orden (enmienda A8 §4); la primera, por la regla de la A7 §2"
                                        if todas else "una respuesta congelada (enmienda A7 §2, D19)"),
               "comprobacion_dentro_de_s1": regla, "n": len(salidas),
               "k": len(validas), "validas": len(validas), "invalidas": invalidas, "minimo_permitidos": minimo,
               "minimo_zona": minimo_zona,
               "liston_precision": None if theta is None else float(theta), "cifras_dentro_de_s1": cifras, "grupos": [], "estructura": None,
               "acuerdo_por_parejas": [], "medoide": None, "acuerdo": False, "congelada": None}
    if not validas:
        return informe
    grupos = []                                                    # en orden de su primer número
    for i, s in validas:
        lib, cal = s["liberacion"], s["calibracion"]
        for gr in grupos:
            m = equivalencia((gr["ref"]["liberacion"], gr["ref"]["calibracion"]), (lib, cal), v1)
            if m is not None:
                gr["miembros"].append((i, s, m))
                break
        else:
            grupos.append({"ref": s, "miembros": [(i, s, {z["nombre"]: z["nombre"] for z in lib["meta_parametros"]})]})
    for gr in grupos:
        orden = [m["nombre"] for m in gr["ref"]["liberacion"]["meta_parametros"]]
        gr["vect"] = {i: _vectores(s["liberacion"], s["calibracion"], eventos_s1, m, orden) for i, s, m in gr["miembros"]}
    propio = {}                                                    # la partición de cada válida, con sus propios nombres
    for i, s in validas:
        orden = [m["nombre"] for m in s["liberacion"]["meta_parametros"]]
        propio[i] = _vectores(s["liberacion"], s["calibracion"], eventos_s1, {z: z for z in orden}, orden)
    grupo_de = {i: g for g, gr in enumerate(grupos) for i, _, _ in gr["miembros"]}
    for (i, _), (j, _) in itertools.combinations(validas, 2):
        fila = {"i": i, "j": j, "misma_estructura": grupo_de[i] == grupo_de[j],
                "parejas_de_eventos": round(float(_rand(propio[i], propio[j])), 4) if len(eventos_s1) > 1 else None}
        if fila["misma_estructura"]:
            v = grupos[grupo_de[i]]["vect"]
            fila["eventos_con_el_mismo_vector"] = round(sum(1 for a, b in zip(v[i], v[j]) if a == b) / len(eventos_s1), 4)
        informe["acuerdo_por_parejas"].append(fila)
    informe["grupos"] = [len(gr["miembros"]) for gr in grupos]
    def elige(resto):
        """La regla de la A7 §2 sobre las válidas de `resto`: (la elegida, el grupo, su puntuación)."""
        cand = [(g, [i for i, _, _ in gr["miembros"] if i in resto]) for g, gr in enumerate(grupos)]
        g, mem = min([c for c in cand if c[1]], key=lambda c: (-len(c[1]), min(c[1])))
        v = grupos[g]["vect"]
        punt = {i: sum(sum(1 for a, b in zip(v[i], v[j]) if a == b) for j in mem if j != i) for i in mem}
        return min(mem, key=lambda i: (-punt[i], i)), mem, punt
    por_i = dict(validas)
    if primera:                                                    # A10: la primera válida, sin comparar nada; se llama
        usada = min(por_i)                                         # «usada», no «medoide» (L3 de la revisión)
        s = por_i[usada]
        informe["estructura"] = {"grupos": informe["grupos"], "nota": "sólo descripción: no decide nada (A10)"}
        informe.pop("medoide")
        informe.update(usada=usada, acuerdo=True, congelada={"liberacion": s["liberacion"], "calibracion": s["calibracion"]})
    else:
        medoide, mem, punt = elige({i for i, _ in validas})
        s = por_i[medoide]
        informe["estructura"] = {"grupos": informe["grupos"], "mayor": len(mem), "elegido": mem}
        informe.update(medoide=medoide, coincidencias_medoide=punt.get(medoide), acuerdo=True,
                       congelada={"liberacion": s["liberacion"], "calibracion": s["calibracion"]})
    if todas:                                                      # A8 §4: todas, en orden (para volver atrás)
        orden, resto = [], {i for i, _ in validas}
        while resto:
            i = min(resto) if primera else elige(resto)[0]         # A10: el orden de las llamadas
            orden.append(i)
            resto.discard(i)
        informe["orden"] = orden
        informe["congeladas_en_orden"] = [{"indice": i, "liberacion": por_i[i]["liberacion"],
                                           "calibracion": por_i[i]["calibracion"]} for i in orden]
    return informe


def indice_congelado(inf):
    """El número de la salida congelada: «usada» (S1e, A10: la primera que pasa) o «medoide» (S1–S1d y S3)."""
    return inf["usada"] if inf.get("usada") is not None else inf.get("medoide")


def escalera_una_s1(salidas_e0, v1, eventos_s1, eventos_tb, salidas_e1=None, *, minimo, theta, regla="cobertura",
                    todas=False, primera=False, minimo_zona=None):
    """S1d (A7 §2) y S1e (A8 §4): E0 con 5; si NINGUNA vale y se pasan las 5 de E1, la misma regla sobre las 10. «siguiente»:
    None, "E1" o "sin_acuerdo" (no hay v2)."""
    r0 = seleccion_s1(salidas_e0, v1, eventos_s1, eventos_tb, minimo, theta, regla, todas, primera, minimo_zona)
    if r0["acuerdo"]:
        return dict(r0, escalon="E0", siguiente=None)
    if salidas_e1 is None:
        return dict(r0, escalon="E0", siguiente="E1")
    r1 = seleccion_s1(list(salidas_e0) + list(salidas_e1), v1, eventos_s1, eventos_tb, minimo, theta, regla, todas, primera,
                      minimo_zona)
    return dict(r1, escalon="E1", siguiente=None if r1["acuerdo"] else "sin_acuerdo")


def seleccion_s3(salidas, v2, eventos_s3):
    """A16 §1 (la tanda S3): la que se USA es la PRIMERA salida que pasa todas las comprobaciones (valida_salida_s3, con la
    lectura tolerante: las claves de más se ignoran), en el orden de las llamadas, y las demás que pasan se guardan en ese
    orden (como la A10). Sustituye al consenso sobre los eventos de S3. Con ninguna válida, no hay acuerdo."""
    validas, invalidas = [], []
    for i, s in enumerate(salidas):
        try:
            validas.append((i, S.valida_salida_s3(_a_objeto(s), v2, eventos_s3, ignora_claves_de_mas=True)))
        except Rechazo as r:
            invalidas.append({"indice": i, "codigo": r.codigo})
    informe = {"clase": "S3", "regla": "la primera que pasa, en el orden de las llamadas; las demás, guardadas en ese orden "
                                       "(enmienda A16 §1)", "n": len(salidas), "k": len(validas), "validas": len(validas),
               "invalidas": invalidas, "acuerdo": bool(validas), "usada": None, "orden": [i for i, _ in validas],
               "cifras_en_s3": {str(i): {k: s["estabilidad_s3"][k] for k in ("zona", "fallos_en_zona", "exitos_en_zona")}
                                for i, s in validas},
               "congelada": None, "congeladas_en_orden": []}
    if validas:
        informe["usada"] = validas[0][0]
        informe["congelada"] = {"calibracion": validas[0][1]["calibracion"]}
        informe["congeladas_en_orden"] = [{"indice": i, "calibracion": s["calibracion"]} for i, s in validas]
    return informe


def escalera_una_s3(salidas_e0, v2, eventos_s3, salidas_e1=None):
    """A16 §1: E0 con 5; si NINGUNA vale y se pasan las 5 de E1, la misma regla sobre las 10. «siguiente»: None, "E1" o
    "sin_acuerdo" (no hay calibración de esta clase)."""
    r0 = seleccion_s3(salidas_e0, v2, eventos_s3)
    if r0["acuerdo"]:
        return dict(r0, escalon="E0", siguiente=None)
    if salidas_e1 is None:
        return dict(r0, escalon="E0", siguiente="E1")
    r1 = seleccion_s3(list(salidas_e0) + list(salidas_e1), v2, eventos_s3)
    return dict(r1, escalon="E1", siguiente=None if r1["acuerdo"] else "sin_acuerdo")


def escalera_s3(salidas_e0, v2, eventos_s3, salidas_e1=None):
    """Igual para la calibración de S3; «sin_acuerdo» = no hay calibración."""
    return _escalera(consenso_s3, salidas_e0, salidas_e1, v2, eventos_s3)


def informe_sin_congelada(inf):
    """El informe para escribir en pantalla: sin la salida congelada (que se guarda aparte, por huella)."""
    out = {k: v for k, v in inf.items() if k not in ("congelada", "congeladas_en_orden")}
    if inf.get("congelada"):
        out["congelada_sha"] = {k: C.huella(v) for k, v in inf["congelada"].items()}
    if inf.get("congeladas_en_orden"):                             # A8 §4 y A16 §1: la lista ordenada, con sus huellas
        out["orden_sha"] = [dict({"indice": x["indice"], "calibracion": C.huella(x["calibracion"])},
                                 **({"liberacion": C.huella(x["liberacion"])} if "liberacion" in x else {}))
                            for x in inf["congeladas_en_orden"]]
    return out
