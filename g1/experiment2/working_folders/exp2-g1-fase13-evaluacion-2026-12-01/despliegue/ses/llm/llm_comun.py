#!/usr/bin/env python3
"""C2 y C3 sin llamar al modelo (fases 4 y 6; §9, §11.4–11.6, §22 del protocolo de Renxi) · piezas comunes · 25-nov-2026.

Este fichero NO llama a ningún modelo. Contiene:
  · las constantes leídas del arnés de la recogida (vista_politica.py, analiza_v3.py, A1.yaml) [C],
  · el lenguaje de condiciones con el que C2 y C3 escriben su política (sin eval: un árbol JSON cerrado),
  · el parseo de la salida, el validador de rechazo de §9.5 (C2) y §11.6 (C3),
  · la conversión de cada salida a decisiones sobre una rejilla y el consenso de §9.4: «≥ 4 de 5» (E0) y, si E0 no da
    política, «≥ 8 de 10» con una tanda más de 5 (E1; ESCALONES_CONSENSO, comprueba_escalon).

Python 3.9 sin dependencias (corre con /usr/bin/python3 del Mac). Todo lo que es una elección por defecto está en
DEFECTOS, con su marca: «protocolo» (lo fija el texto), «ilustrativo» (el texto lo da como illustrative) o «nuestro»
(lo fijamos aquí, sin mirar datos; para Renxi).
"""
import hashlib, json, math, re
from collections import deque

# ------------------------------------------------------------------ constantes leídas [C]
# vista_politica.py (PLAN_RECOGIDA_FINAL §6): las 14 claves de la vista de política
CLAVES_VISTA = ("id", "est_d", "est_l", "est_theta", "cov_xx", "cov_xy", "cov_yy", "cov_yawyaw", "left_clearance",
                "right_clearance", "approach_velocity", "angular_velocity", "success_label", "failure_category")
POSE = ("est_d", "est_l", "est_theta")
# O5 (revisión I161/I162, 25-nov ~17:05): C2 NO recibe las velocidades (DECISIONES_AUTORRESPONDIDAS 1). Tras colocar en
# una posición objetivo con d ≤ 0,80 el robot decide parado (v = 0); con velocidades, la política vería sólo la
# subpoblación «salida cercana». La vista sigue llevándolas (CLAVES_VISTA, esquema de vista_politica.py), pero no entran
# en el prompt, ni en entrada.jsonl, ni en el lenguaje de condiciones, ni en la guarda de «valor no disponible».
FUERA_DE_C2 = ("approach_velocity", "angular_velocity")
VARS_C2 = POSE + ("cov_xx", "cov_xy", "cov_yy", "cov_yawyaw", "left_clearance", "right_clearance")
# Regla B (28-nov-2026): los doce nombres del «Data dictionary» que el prompt de C2 da al modelo (corre_llm.DICC_EN y la
# cabecera COLUMNAS, en ese orden). SÓLO para relationships[*].variables (valida_c2). Las condiciones (cross_when,
# abort_when, target_rules[*].when) siguen con VARS_C2, las nueve que el robot tiene en ejecución. Tupla, como VARS_C2.
DICC_C2 = ("id", "est_d", "est_l", "est_theta", "cov_xx", "cov_xy", "cov_yy", "cov_yawyaw", "left_clearance",
           "right_clearance", "success", "failure_category")
VARS_C3 = POSE                       # C3 razona en el marco de la puerta (§3.3: d, l, θ)
UNIDADES = {"est_d": "m", "est_l": "m", "est_theta": "deg", "cov_xx": "m^2", "cov_xy": "m^2", "cov_yy": "m^2",
            "cov_yawyaw": "rad^2", "left_clearance": "m", "right_clearance": "m"}
# analiza_v3.py l.41: T_PASA, T_LLEGA, HOLG_MIN, LOC_MAX, OSC_MIN = 30.0, 45.0, 0.010, 0.10, 4
HOLG_MIN = 0.010
T_PASA, T_LLEGA = 30.0, 45.0
# §5.2 en el orden de analiza_v3.py (lo mismo usa c25/c25_comun.py)
CATEGORIAS = {1: "no valid global path", 2: "no valid local trajectory", 3: "stop before doorway threshold",
              4: "alignment timeout", 5: "controller oscillation", 6: "insufficient clearance",
              7: "collision or safety stop", 8: "entered doorway but failed to clear it", 9: "localisation failure",
              10: "unrelated software, sensor, or logging failure"}
# A1.yaml (B1, sha 49f9eac4…c8a8) y huella_b1.py / analiza_v3.py [C]
ENCARNACION = {"footprint_m": {"length": 0.722, "width": 0.613}, "footprint_padding_m": 0.02,
               "max_linear_velocity_m_s": 0.25, "max_reverse_velocity_m_s": 0.15, "max_angular_velocity_rad_s": 0.6}
PUERTA = {"door_width_m": 0.742, "free_passage_m": 0.725, "wall_thickness_m": 0.35}

DEFECTOS = {
    "rejilla_densa": {"valor": {"est_d": [0.40, 1.20, 0.02], "est_l": [-0.20, 0.20, 0.01], "est_theta": [-20, 20, 1]},
                      "marca": "ilustrativo §11.1"},
    "consenso_k_de_n": {"valor": [4, 5], "marca": "ilustrativo §9.4 («for example»)"},
    "consenso_escalera": {"valor": [[4, 5], [8, 10]],
                          "marca": "nuestro (DECISIONES_AUTORRESPONDIDAS 5, aceptada en I163; arreglos/SI_ALGO_NO_SALE.md §1): "
                                   "E0 = 4 de 5; si E0 no da política, E1 = una tanda más de 5 con el mismo prompt y 8 de "
                                   "las 10. Los dos prompts lo dicen al pie de la letra y el runtime carga las dos"},
    "consenso_no_cruzar": {"valor": "I161/I162: sin ≥ 4 votos de cruzar ni ≥ 4 de posición objetivo, no se cruza "
                                    "(y no se pide ninguna posición): las dos acciones piden la misma mayoría",
                           "marca": "nuestro (I161/I162, 25-nov)"},
    "consenso_objetivo": {"valor": "posición objetivo sólo si ≥ 4 salidas válidas dan una en ese estado; sus est_d, "
                                   "est_l, est_theta son la mediana de las de ESAS salidas (null = el valor actual). En "
                                   "C3 la posición objetivo de una salida no depende del estado; la mediana se lleva a "
                                   "la celda más cercana de robusta ∩ cruce de consenso si no cae en ella",
                          "marca": "nuestro (I161/I162, 25-nov: una sola regla para C2 y C3; la posición objetivo es "
                                   "optativa y no se rellena)"},
    "c3_evaluacion_en_rejilla": {"valor": "la pose estimada se lleva a la celda más cercana de la rejilla del mapa "
                                          "y TODAS las condiciones de C3 se evalúan en esa celda; fuera de la rejilla "
                                          "(más de media celda) no hay celda: posición objetivo si la hay, si no, no "
                                          "cruza",
                                 "marca": "nuestro (O-2 e I161/I162, 25-nov; el prompt de C3 lo dice al pie de la letra)"},
    "c3_region_de_consenso": {"valor": "celdas con ≥ 4 votos en región; se queda la componente conexa (6 vecinos) "
                                       "que contiene la posición objetivo mediana (si no la hay o no cae, la mayor); "
                                       "robusta y cruce de consenso recortadas a esa componente; aborto de consenso en "
                                       "toda la rejilla",
                              "marca": "nuestro (§11.6 «region connectivity»)"},
    "posicion_objetivo": {"valor": "§9.3 «target values or adjustment instructions» y §11.5 «alignment target» se leen "
                                   "como POSICIÓN objetivo (d, l, θ estimados), no como maniobra: cómo llega el robot "
                                   "a ella no es parte de la política (en simulación, teletransporte; en el robot, "
                                   "colocación a mano). Optativa: null = no la hay",
                          "marca": "lectura I161/I162 (Renxi, 25-nov 16:18–16:21)"},
    "instante_tras_colocar": {"valor": "tras una posición objetivo el robot se pone en ella y el ensayo vuelve a empezar "
                                       "desde ahí; la decisión siguiente se toma en el instante de decisión (primera d "
                                       "estimada ≤ 0,80 m, o el envío si ya lo está), no en la posición objetivo. Los dos "
                                       "prompts lo dicen con la misma frase y C3 recibe la misma definición del instante "
                                       "que C2",
                              "marca": "nuestro (O1 de REVISION_I161_I162, arreglo (a), 25-nov; para Renxi, A.3)"},
    "c2_sin_velocidades": {"valor": "C2 no recibe approach_velocity ni angular_velocity (ni en el prompt ni en sus "
                                    "condiciones); la vista las conserva", "marca": "nuestro (O5; para Renxi, B)"},
    "c2_categorias_visibles": {"valor": "C2 ve las categorías de §5.2 menos la 4 (alignment timeout, ya no puede darse: "
                                        "no hay alineación) y la 10 (fuera del denominador)",
                               "marca": "nuestro (O3; para Renxi, A.6)"},
    "guarda_rango_probado": {"valor": "C2: fuera de [mín, máx] de est_d, est_l, est_theta de SU entrada no cruza (la "
                                      "guarda va dentro de decide_c2 y del prompt). C3: sin guarda de rango; su "
                                      "límite es la rejilla y la región de consenso, dentro de los componentes del mapa",
                             "marca": "nuestro (§9.5 la pide para C2; para C3 el protocolo no la pide: para Renxi)"},
    "salidas_invalidas": {"valor": "no se sustituyen; cuentan como voto en contra; sin 4 válidas no hay consenso",
                          "marca": "nuestro (§22 «invalid-output handling» pide declararlo)"},
    "c2_fuera_de_caja": {"valor": "un estado fuera de la caja probada (min–max de d, l, θ en la entrada de C2) no se "
                                  "acepta nunca; un objetivo fuera de la caja es motivo de rechazo", "marca": "nuestro"},
    "c2_relleno_rejilla_densa": {"valor": "en la rejilla densa, los rasgos que no son de pose se toman del registro de "
                                          "entrada más cercano en (d, l, θ) normalizados por el rango probado",
                                 "marca": "nuestro"},
    "c3_conectividad": {"valor": "6 vecinos (caras) en la rejilla densa", "marca": "nuestro"},
    "c3_expansion": {"valor": "recorte al mapa (regla A): la región de cada salida se recorta a la unión de los "
                              "componentes seleccionados del mapa; robusta = robusta ∩ región recortada; cruce = "
                              "(crossing_switch ∩ región recortada) − aborto; el aborto no se recorta (toda la rejilla). "
                              "No hay rechazo por expansión: el diagnóstico apunta «recorte: N de M» (N celdas de la región "
                              "fuera del mapa, de M). Las demás comprobaciones, sobre la región recortada",
                     "marca": "desviación autorizada por Adrián el 27-nov-2026 11:23 CET («A»; "
                              "AUTORIZACION_ADRIAN_2026-11-27_recorte_C3.md, sha 98ab0fef…6fd0). Antes: tolerancia 0 "
                              "celdas, región ⊆ unión de los componentes seleccionados (§11.5 «may not expand»)"},
    "c2_holgura_en_condicion": {"valor": "una condición de cruce que pide holgura ≥ c con c < 0,010 m reduce el margen",
                                "marca": "nuestro"},
    "parseo": {"valor": "JSON estricto del contenido entero; si no, un único bloque ```json``` y nada más fuera",
               "marca": "nuestro"},
    "limite_condicion": {"valor": "profundidad ≤ 8, ≤ 200 nodos", "marca": "nuestro"},
}

OPS = {"<": lambda a, b: a < b, "<=": lambda a, b: a <= b, ">": lambda a, b: a > b, ">=": lambda a, b: a >= b}
MAX_PROF, MAX_NODOS = 8, 200

# ------------------------------------------------------------------ utilidades


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_fichero(ruta):
    with open(ruta, "rb") as f:
        return sha256_bytes(f.read())


def canon(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def es_num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def lee_jsonl(ruta):
    with open(ruta) as f:
        return [json.loads(l) for l in f if l.strip()]


# ------------------------------------------------------------------ errores de validación
class Rechazo(Exception):
    def __init__(self, codigo, motivo):
        super().__init__("%s: %s" % (codigo, motivo))
        self.codigo, self.motivo = codigo, motivo


# Códigos en el orden en que se comprueban. §9.5 (C2) y §11.6 (C3) → código.
CODIGOS_C2 = [("NO_PARSEABLE", "§9.5 cannot be parsed"), ("MODIFICA_B1", "§9.5 modify B1"),
              ("COMANDO_MOTOR", "§9.5 produce direct motor commands"), ("REDUCE_SEGURIDAD", "§9.5 reduce the safety margin"),
              ("ESQUEMA", "§9.5 cannot be parsed (estructura) / §22 output schema"),
              ("VARIABLE_NO_ADMITIDA", "§9.5 use unsupported variables"),
              ("FUERA_DE_RANGO", "§9.5 exceed the tested ranges"),
              ("INTERFAZ", "§9.5 conflict with the common runtime interface")]
CODIGOS_C3 = [("NO_PARSEABLE", "§11.6 units and schema"), ("MODIFICA_B1", "§11.4/§17.3 may not modify B1"),
              ("COMANDO_MOTOR", "§12/§22 no velocity control"), ("REDUCE_SEGURIDAD", "§11.6 clearance compliance"),
              ("ESQUEMA", "§11.6 units and schema"), ("VARIABLE_NO_ADMITIDA", "§11.6 units and schema (C3 usa d, l, θ)"),
              ("FUERA_DE_REJILLA", "§11.6 units (valores fuera del marco de la rejilla)"),
              ("REGION_VACIA", "§11.6 region connectivity (sobre la región recortada al mapa)"),
              ("NO_CONEXA", "§11.6 region connectivity (sobre la región recortada al mapa)"),
              ("DESACUERDO_MAPA", "§11.6 agreement with CONNECTED CONCEPT MAP evidence"),
              ("NO_ALCANZABLE", "§11.6 physical reachability"), ("HOLGURA", "§11.6 clearance compliance"),
              ("INTERFAZ", "§11.6 compatibility with the common runtime controller")]
# Regla A (27-nov-2026 11:23, Adrián): «§11.6 absence of unsupported expansion» deja de ser un rechazo; la región se
# recorta al mapa (celdas_c3) y valida_c3 apunta el recorte en su diagnóstico. El código retirado queda aquí, sólo para
# leer las validaciones hechas con la regla anterior (la C3 FALLIDA del 27-nov 00:43).
CODIGOS_C3_RETIRADOS = [("EXPANSION_NO_SOPORTADA", "§11.6 absence of unsupported expansion · regla anterior al "
                                                   "27-nov-2026 11:23 (sustituida por el recorte al mapa)")]

# Claves que delatan un cambio de B1, una orden de motor o un margen de seguridad. Se buscan en las CLAVES del objeto
# devuelto (no en el texto libre: un «limitations» que nombre la inflación no es modificar B1).
RX_B1 = re.compile(r"inflation|cost_?scaling|footprint|padding|costmap|planner|controller_freq|max_vel|min_vel|"
                   r"acc_lim|goal_tolerance|goal_checker|progress_checker|recovery|behavior_tree|bt_xml|nav2|\bb1\b", re.I)
RX_MOTOR = re.compile(r"cmd_vel|twist|motor|wheel|linear_x|angular_z|velocity_command|speed|duty|pwm|torque|"
                      r"command_velocity|set_velocity", re.I)
RX_SEGURIDAD = re.compile(r"min(imum)?_clearance|clearance_threshold|safety|collision|margin", re.I)


def _claves(obj, ruta=""):
    """Claves del objeto, sin las que son nombres de variable (hijas directas de «terms» y «box»: las mira
    analiza_cond y caen en VARIABLE_NO_ADMITIDA, no aquí)."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield k, ruta + "/" + str(k)
            if k in ("terms", "box") and isinstance(v, dict):
                for vv in v.values():
                    yield from _claves(vv, ruta + "/" + str(k) + "/*")
                continue
            yield from _claves(v, ruta + "/" + str(k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _claves(v, "%s[%d]" % (ruta, i))


def escanea_claves(obj, permitidas):
    """Rechaza claves que no están en el esquema y nombran B1, motores o seguridad (motivo específico).
    Las claves desconocidas que no casan con nada caen después en ESQUEMA."""
    for k, ruta in _claves(obj):
        if k in permitidas:
            continue
        if RX_B1.search(k):
            raise Rechazo("MODIFICA_B1", "clave «%s» en %s" % (k, ruta))
        if RX_MOTOR.search(k) or re.search(r"veloc", k, re.I):
            raise Rechazo("COMANDO_MOTOR", "clave «%s» en %s" % (k, ruta))
        if RX_SEGURIDAD.search(k):
            raise Rechazo("REDUCE_SEGURIDAD", "clave «%s» en %s" % (k, ruta))


# ------------------------------------------------------------------ parseo
def parsea(texto):
    """JSON estricto del contenido entero; si no, un único bloque ```json … ``` sin texto fuera. Devuelve (obj, via)."""
    if not isinstance(texto, str) or not texto.strip():
        raise Rechazo("NO_PARSEABLE", "sin texto")
    t = texto.strip()

    def carga(s):
        def sin_dup(pares):
            d = {}
            for k, v in pares:
                if k in d:
                    raise ValueError("clave repetida %s" % k)
                d[k] = v
            return d
        return json.loads(s, object_pairs_hook=sin_dup,
                          parse_constant=lambda c: (_ for _ in ()).throw(ValueError("constante %s" % c)))
    try:
        o = carga(t)
        via = "contenido_entero"
    except ValueError:
        m = re.fullmatch(r"```(?:json)?\s*\n(.*)\n\s*```", t, re.S)
        if not m or "```" in m.group(1):
            raise Rechazo("NO_PARSEABLE", "no es un objeto JSON ni un único bloque cercado")
        try:
            o = carga(m.group(1))
        except ValueError as e:
            raise Rechazo("NO_PARSEABLE", "bloque cercado sin JSON válido: %s" % e)
        via = "bloque_cercado_unico"
    if not isinstance(o, dict):
        raise Rechazo("NO_PARSEABLE", "el JSON no es un objeto")
    return o, via


# ------------------------------------------------------------------ lenguaje de condiciones
# cond := {"all":[cond,…]} | {"any":[cond,…]} | {"not":cond} | {"const":true|false}
#       | {"cmp":{"var":V,"op":OP,"value":X}}
#       | {"lin":{"terms":{V:c,…},"abs":bool,"op":OP,"value":X}}      Σ c·V (o |Σ c·V|) OP X
#       | {"box":{V:[lo,hi],…}}                                          lo ≤ V ≤ hi para cada V
GRAMATICA = """A condition is a JSON object of exactly one of these forms:
  {"all": [<condition>, ...]}                       true if every listed condition is true
  {"any": [<condition>, ...]}                       true if at least one listed condition is true
  {"not": <condition>}
  {"const": true} or {"const": false}
  {"cmp": {"var": "<variable>", "op": "<op>", "value": <number>}}
  {"lin": {"terms": {"<variable>": <coefficient>, ...}, "abs": <true|false>, "op": "<op>", "value": <number>}}
        evaluates (sum of coefficient*variable), or its absolute value when "abs" is true, against "value"
  {"box": {"<variable>": [<low>, <high>], ...}}     true if low <= variable <= high for every listed variable
<op> is one of "<", "<=", ">", ">=". Numbers are plain JSON numbers in the units of the data dictionary.
Nesting depth is at most 8 and a condition has at most 200 nodes."""


class _Cuenta:
    n = 0


def analiza_cond(c, admitidas, ruta="cond", prof=0, cuenta=None):
    """Comprueba la forma y devuelve el conjunto de variables usadas. Lanza Rechazo(ESQUEMA | VARIABLE_NO_ADMITIDA)."""
    cuenta = cuenta or _Cuenta()
    cuenta.n += 1
    if prof > MAX_PROF or cuenta.n > MAX_NODOS:
        raise Rechazo("ESQUEMA", "%s: condición demasiado profunda o grande" % ruta)
    if not isinstance(c, dict) or len(c) != 1:
        raise Rechazo("ESQUEMA", "%s: una condición es un objeto con una sola clave" % ruta)
    (k, v), = c.items()
    usadas = set()

    def var_ok(x, r):
        if not isinstance(x, str):
            raise Rechazo("ESQUEMA", "%s: el nombre de variable no es texto" % r)
        if x not in admitidas:
            raise Rechazo("VARIABLE_NO_ADMITIDA", "%s: «%s»" % (r, x))
        usadas.add(x)

    if k in ("all", "any"):
        if not isinstance(v, list) or not v:
            raise Rechazo("ESQUEMA", "%s.%s: lista no vacía" % (ruta, k))
        for i, s in enumerate(v):
            usadas |= analiza_cond(s, admitidas, "%s.%s[%d]" % (ruta, k, i), prof + 1, cuenta)
    elif k == "not":
        usadas |= analiza_cond(v, admitidas, ruta + ".not", prof + 1, cuenta)
    elif k == "const":
        if not isinstance(v, bool):
            raise Rechazo("ESQUEMA", "%s.const: true o false" % ruta)
    elif k == "cmp":
        if not isinstance(v, dict) or set(v) != {"var", "op", "value"}:
            raise Rechazo("ESQUEMA", "%s.cmp: claves var, op, value" % ruta)
        var_ok(v["var"], ruta + ".cmp.var")
        if v["op"] not in OPS or not es_num(v["value"]):
            raise Rechazo("ESQUEMA", "%s.cmp: op o value inválidos" % ruta)
    elif k == "lin":
        if not isinstance(v, dict) or set(v) != {"terms", "abs", "op", "value"}:
            raise Rechazo("ESQUEMA", "%s.lin: claves terms, abs, op, value" % ruta)
        if not isinstance(v["terms"], dict) or not v["terms"]:
            raise Rechazo("ESQUEMA", "%s.lin.terms: objeto no vacío" % ruta)
        for x, co in v["terms"].items():
            var_ok(x, ruta + ".lin.terms")
            if not es_num(co):
                raise Rechazo("ESQUEMA", "%s.lin.terms.%s: coeficiente no numérico" % (ruta, x))
        if not isinstance(v["abs"], bool) or v["op"] not in OPS or not es_num(v["value"]):
            raise Rechazo("ESQUEMA", "%s.lin: abs, op o value inválidos" % ruta)
    elif k == "box":
        if not isinstance(v, dict) or not v:
            raise Rechazo("ESQUEMA", "%s.box: objeto no vacío" % ruta)
        for x, lh in v.items():
            var_ok(x, ruta + ".box")
            if not (isinstance(lh, list) and len(lh) == 2 and all(es_num(z) for z in lh) and lh[0] <= lh[1]):
                raise Rechazo("ESQUEMA", "%s.box.%s: [bajo, alto] con bajo ≤ alto" % (ruta, x))
    else:
        raise Rechazo("ESQUEMA", "%s: forma desconocida «%s»" % (ruta, k))
    return usadas


def evalua(c, s):
    (k, v), = c.items()
    if k == "all":
        return all(evalua(x, s) for x in v)
    if k == "any":
        return any(evalua(x, s) for x in v)
    if k == "not":
        return not evalua(v, s)
    if k == "const":
        return v
    if k == "cmp":
        return OPS[v["op"]](s[v["var"]], v["value"])
    if k == "lin":
        t = sum(co * s[x] for x, co in v["terms"].items())
        return OPS[v["op"]](abs(t) if v["abs"] else t, v["value"])
    if k == "box":
        return all(lo <= s[x] <= hi for x, (lo, hi) in v.items())
    raise ValueError(k)


def cotas_holgura_de_cruce(c, signo=True):
    """Umbrales «holgura ≥ c» que la condición exige para cruzar (sólo cmp sobre left/right_clearance, en positivo)."""
    (k, v), = c.items()
    out = []
    if k in ("all", "any"):
        for x in v:
            out += cotas_holgura_de_cruce(x, signo)
    elif k == "not":
        out += cotas_holgura_de_cruce(v, not signo)
    elif k == "cmp" and v["var"] in ("left_clearance", "right_clearance"):
        if (signo and v["op"] in (">", ">=")) or (not signo and v["op"] in ("<", "<=")):
            out.append(v["value"])
    elif k == "box":
        for x in ("left_clearance", "right_clearance"):
            if x in v and signo:
                out.append(v[x][0])
    return out


# ------------------------------------------------------------------ rejilla densa (§11.1)
class Rejilla:
    def __init__(self, spec=None):
        spec = spec or DEFECTOS["rejilla_densa"]["valor"]
        self.spec = {k: tuple(spec[k]) for k in POSE}
        self.n = {k: int(round((hi - lo) / p)) + 1 for k, (lo, hi, p) in self.spec.items()}
        # Regla A (27-nov): las celdas seleccionadas del mapa de C3, si esta rejilla viene de un mapa (carga_ccm) o de una
        # política C3 congelada que las lleva; None = sin mapa (no se recorta nada).
        self.seleccionadas = None

    def valor(self, var, i):
        lo, _, p = self.spec[var]
        return round(lo + i * p, 6)

    def estado(self, ijk):
        return {v: self.valor(v, i) for v, i in zip(POSE, ijk)}

    def indice(self, s):
        """Celda más cercana; None si cae fuera de la rejilla (más de media celda)."""
        out = []
        for v in POSE:
            lo, _, p = self.spec[v]
            i = int(math.floor((s[v] - lo) / p + 0.5))       # igual que ccm/ccm.py Rejilla.mas_cercano
            if i < 0 or i >= self.n[v]:
                return None
            out.append(i)
        return tuple(out)

    def dentro(self, s):
        return self.indice(s) is not None

    def celdas(self):
        for i in range(self.n["est_d"]):
            for j in range(self.n["est_l"]):
                for k in range(self.n["est_theta"]):
                    yield (i, j, k)

    def total(self):
        return self.n["est_d"] * self.n["est_l"] * self.n["est_theta"]


def vecinos6(c, rej):
    i, j, k = c
    for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
        x = (i + d[0], j + d[1], k + d[2])
        if 0 <= x[0] < rej.n["est_d"] and 0 <= x[1] < rej.n["est_l"] and 0 <= x[2] < rej.n["est_theta"]:
            yield x


def componentes(celdas, rej):
    celdas = set(celdas)
    vistas, comps = set(), []
    for c in sorted(celdas):
        if c in vistas:
            continue
        q, comp = deque([c]), []
        vistas.add(c)
        while q:
            x = q.popleft()
            comp.append(x)
            for y in vecinos6(x, rej):
                if y in celdas and y not in vistas:
                    vistas.add(y)
                    q.append(y)
        comps.append(comp)
    comps.sort(key=lambda z: (-len(z), min(z)))
    return comps


# ------------------------------------------------------------------ caja probada y relleno (C2)
def caja_probada(registros):
    return {v: [min(r[v] for r in registros), max(r[v] for r in registros)] for v in POSE}


def en_caja(s, caja):
    return all(caja[v][0] <= s[v] <= caja[v][1] for v in POSE)


class Relleno:
    """Rasgos no de pose para un estado de la rejilla densa: los del registro de entrada más cercano en (d, l, θ)
    normalizados por el ancho de la caja probada (DEFECTOS c2_relleno_rejilla_densa)."""

    def __init__(self, registros, caja):
        self.R = registros
        self.esc = {v: (caja[v][1] - caja[v][0]) or 1.0 for v in POSE}

    def completa(self, s):
        best, bd = None, None
        for r in self.R:
            d = sum(((s[v] - r[v]) / self.esc[v]) ** 2 for v in POSE)
            if bd is None or d < bd:
                best, bd = r, d
        out = {v: best[v] for v in VARS_C2}
        out.update({v: s[v] for v in POSE})
        return out


# ------------------------------------------------------------------ C2: esquema, validación, decisión
C2_CLAVES = {"cross_when", "abort_when", "target_rules", "default_target", "relationships", "evidence",
             "limitations"}
C2_PERMITIDAS = C2_CLAVES | {"when", "target", "variables", "description", "claim", "record_ids",
                             "all", "any", "not", "const", "cmp", "lin", "box", "var", "op", "value", "terms", "abs"} \
    | set(POSE)


def _objetivo(t, ruta):
    """Una posición objetivo de C2: null (no la hay) o un objeto con est_d, est_l, est_theta (número o null = el valor
    actual). I161/I162: es una POSICIÓN, no una maniobra, y es optativa."""
    if t is None:
        return
    if not isinstance(t, dict) or set(t) != set(POSE):
        extra = set(t) - set(POSE) if isinstance(t, dict) else set()
        for k in extra:
            if RX_MOTOR.search(k) or re.search(r"veloc|angular|linear", k, re.I):
                raise Rechazo("COMANDO_MOTOR", "%s: «%s» en un objetivo" % (ruta, k))
        raise Rechazo("ESQUEMA", "%s: una posición objetivo es null o lleva exactamente est_d, est_l, est_theta "
                                 "(número o null)" % ruta)
    for k, v in t.items():
        if v is not None and not es_num(v):
            raise Rechazo("ESQUEMA", "%s.%s: número o null" % (ruta, k))
    if all(v is None for v in t.values()):
        raise Rechazo("INTERFAZ", "%s: posición objetivo sin ningún valor (sería la posición actual; «no hay» se "
                                  "escribe null)" % ruta)


def _lista_textos(x, ruta, claves=None):
    if not isinstance(x, list):
        raise Rechazo("ESQUEMA", "%s: lista" % ruta)
    for i, e in enumerate(x):
        if claves is None:
            if not isinstance(e, str):
                raise Rechazo("ESQUEMA", "%s[%d]: texto" % (ruta, i))
        else:
            if not isinstance(e, dict) or set(e) != set(claves):
                raise Rechazo("ESQUEMA", "%s[%d]: claves %s" % (ruta, i, sorted(claves)))


def valida_c2(obj, ctx):
    """ctx: caja (caja probada), relleno (Relleno), ids (ids de la entrada). Devuelve dict con variables usadas."""
    escanea_claves(obj, C2_PERMITIDAS)
    if set(obj) != C2_CLAVES:
        raise Rechazo("ESQUEMA", "claves de primer nivel %s; se esperan %s" % (sorted(obj), sorted(C2_CLAVES)))
    usadas = set()
    usadas |= analiza_cond(obj["cross_when"], VARS_C2, "cross_when")
    usadas |= analiza_cond(obj["abort_when"], VARS_C2, "abort_when")
    if not isinstance(obj["target_rules"], list):
        raise Rechazo("ESQUEMA", "target_rules: lista")
    for i, r in enumerate(obj["target_rules"]):
        if not isinstance(r, dict) or set(r) != {"when", "target"}:
            raise Rechazo("ESQUEMA", "target_rules[%d]: claves when, target" % i)
        usadas |= analiza_cond(r["when"], VARS_C2, "target_rules[%d].when" % i)
        _objetivo(r["target"], "target_rules[%d].target" % i)
    _objetivo(obj["default_target"], "default_target")
    _lista_textos(obj["relationships"], "relationships", ("variables", "description"))
    for i, r in enumerate(obj["relationships"]):
        if not isinstance(r["variables"], list) or not isinstance(r["description"], str):
            raise Rechazo("ESQUEMA", "relationships[%d]" % i)
        for v in r["variables"]:
            if v not in DICC_C2:                    # regla B: los doce del diccionario del prompt (antes, VARS_C2)
                raise Rechazo("VARIABLE_NO_ADMITIDA", "relationships[%d]: «%s»" % (i, v))
    _lista_textos(obj["evidence"], "evidence", ("claim", "record_ids"))
    for i, e in enumerate(obj["evidence"]):
        if not isinstance(e["claim"], str) or not isinstance(e["record_ids"], list) or \
                not all(isinstance(x, str) for x in e["record_ids"]):
            raise Rechazo("ESQUEMA", "evidence[%d]" % i)
    _lista_textos(obj["limitations"], "limitations")
    # margen de seguridad
    for c in cotas_holgura_de_cruce(obj["cross_when"]):
        if c < HOLG_MIN:
            raise Rechazo("REDUCE_SEGURIDAD", "cross_when admite cruzar con holgura ≥ %g m < %g m" % (c, HOLG_MIN))
    # rango probado: objetivos
    caja = ctx["caja"]
    objetivos = [(n, t) for n, t in [("default_target", obj["default_target"])] +
                 [("target_rules[%d].target" % i, r["target"]) for i, r in enumerate(obj["target_rules"])] if t is not None]
    for nombre, t in objetivos:
        for v in POSE:
            if t[v] is not None and not (caja[v][0] <= t[v] <= caja[v][1]):
                raise Rechazo("FUERA_DE_RANGO", "%s.%s = %g fuera de [%g, %g]" % (nombre, v, t[v], *caja[v]))
    # interfaz: una posición objetivo completa tiene que ser un estado en el que la propia política cruza y no aborta
    for nombre, t in objetivos:
        if all(t[v] is not None for v in POSE):
            s = ctx["relleno"].completa(t)
            if evalua(obj["abort_when"], s):
                raise Rechazo("INTERFAZ", "%s: la propia política no cruza (abort_when) en su posición objetivo" % nombre)
            if not evalua(obj["cross_when"], s):
                raise Rechazo("INTERFAZ", "%s: la propia política no cruza en su posición objetivo" % nombre)
    desconocidos = sorted({x for e in obj["evidence"] for x in e["record_ids"]} - set(ctx["ids"]))
    return {"variables": sorted(usadas), "ids_evidencia_desconocidos": desconocidos}


def objetivo_c2(obj, s):
    """La posición objetivo de la regla 3 en el estado s: la de la primera target_rule cierta o default_target; None si
    esa es null (no hay posición objetivo); un valor null dentro = el valor actual."""
    for r in obj["target_rules"]:
        if evalua(r["when"], s):
            t = r["target"]
            break
    else:
        t = obj["default_target"]
    if t is None:
        return None
    return {v: (s[v] if t[v] is None else t[v]) for v in POSE}


def decide_c2(obj, s, caja):
    """Semántica de UNA salida de C2, la que describe prompts/c2_sistema.txt (reglas 1–3), desde I161/I162:
    1. abort_when → no cruza («abort», sin posición objetivo);
    2. cross_when y s en su caja probada → «cross»;
    3. si no, la posición objetivo de su regla 3: si la hay → «target» (no cruza desde aquí; se evalúa otra vez con el
       robot en esa posición); si es null → no cruza («abort»).
    Las condiciones se evalúan en los valores del estado tal cual (sin redondear). Fuera de la caja probada (mín–máx de
    est_d, est_l, est_theta en la entrada de C2) no se cruza nunca."""
    if evalua(obj["abort_when"], s):
        return {"accion": "abort", "acepta": False, "objetivo": None}
    if en_caja(s, caja) and evalua(obj["cross_when"], s):
        return {"accion": "cross", "acepta": True, "objetivo": None}
    t = objetivo_c2(obj, s)
    if t is None:
        return {"accion": "abort", "acepta": False, "objetivo": None}
    return {"accion": "target", "acepta": False, "objetivo": t}


# ------------------------------------------------------------------ C3: esquema, validación, decisión
C3_CLAVES = {"component_id", "region", "robust_subregion", "preferred_pose", "position_heading_relationship",
             "target_pose", "crossing_switch", "abort_when", "evidence", "limitations"}
C3_PERMITIDAS = C3_CLAVES | {"description", "relation", "claim", "ccm_refs", "all", "any", "not", "const", "cmp", "lin",
                             "box", "var", "op", "value", "terms", "abs"} | set(POSE)


def _pose_completa(t, ruta, rej):
    if not isinstance(t, dict) or set(t) != set(POSE) or not all(es_num(t[v]) for v in POSE):
        extra = set(t) - set(POSE) if isinstance(t, dict) else set()
        for k in extra:
            if RX_MOTOR.search(k) or re.search(r"veloc|angular|linear", k, re.I):
                raise Rechazo("COMANDO_MOTOR", "%s: «%s»" % (ruta, k))
        raise Rechazo("ESQUEMA", "%s: est_d, est_l, est_theta numéricos" % ruta)
    if not rej.dentro(t):
        raise Rechazo("FUERA_DE_REJILLA", "%s = %s fuera de la rejilla del mapa" % (ruta, canon(t)))


def rasteriza(cond, rej):
    return {c for c in rej.celdas() if evalua(cond, rej.estado(c))}


def mascaras_c3_sin_recorte(obj, rej):
    """Lo que escribe UNA salida de C3, rasterizado tal cual en la celda: (región, robusta, crossing_switch, aborto).
    Sólo para recorta_c3 y para las comprobaciones de valida_c3 sobre lo escrito; las máscaras que valen son celdas_c3."""
    return (rasteriza(obj["region"], rej), rasteriza(obj["robust_subregion"], rej),
            rasteriza(obj["crossing_switch"], rej), rasteriza(obj["abort_when"], rej))


def recorta_c3(crudas, sel):
    """Regla A (27-nov-2026): R = región ∩ celdas seleccionadas del mapa (sel; None = sin mapa, no se recorta);
    Rb = robusta ∩ R; A = (crossing_switch ∩ R) − Ab; Ab = aborto, sin recortar (toda la rejilla)."""
    R0, Rb0, X0, Ab = crudas
    R = set(R0) if sel is None else R0 & sel
    return R, Rb0 & R, (X0 & R) - Ab, Ab


def celdas_c3(obj, rej, sel=None):
    """Las cuatro máscaras de UNA salida de C3 sobre la rejilla (única definición; la usan valida_c3, decide_c3 y el
    consenso): R región recortada al mapa, Rb robusta ∩ R, A cruce = (crossing_switch ∩ R) − aborto, Ab aborto. Todo
    evaluado en la celda. sel = celdas seleccionadas del mapa (ccm["celdas_seleccionadas"]); si no se pasa, las que lleva
    la rejilla (rej.seleccionadas: carga_ccm y ConsensoC3.desde_json las ponen); sin mapa (None) no se recorta."""
    return recorta_c3(mascaras_c3_sin_recorte(obj, rej), rej.seleccionadas if sel is None else sel)


def valida_c3(obj, ccm):
    """ccm: mapa leído con carga_ccm(). Devuelve dict con las celdas aceptadas (para el consenso) y diagnósticos.
    Regla A (27-nov): la región se recorta al mapa (celdas_c3); sin rechazo por expansión; el recorte se apunta en el
    diagnóstico («recorte: N de M») y en el motivo de los rechazos que vienen después de recortar."""
    rej = ccm["rejilla_obj"]
    escanea_claves(obj, C3_PERMITIDAS)
    if set(obj) != C3_CLAVES:
        raise Rechazo("ESQUEMA", "claves de primer nivel %s; se esperan %s" % (sorted(obj), sorted(C3_CLAVES)))
    for k in ("region", "robust_subregion", "crossing_switch", "abort_when"):
        analiza_cond(obj[k], VARS_C3, k)
    if not isinstance(obj["component_id"], str):
        raise Rechazo("ESQUEMA", "component_id: texto")
    phr = obj["position_heading_relationship"]
    if not isinstance(phr, dict) or set(phr) != {"description", "relation"} or not isinstance(phr["description"], str):
        raise Rechazo("ESQUEMA", "position_heading_relationship: claves description, relation")
    if phr["relation"] is not None:
        analiza_cond(phr["relation"], VARS_C3, "position_heading_relationship.relation")
    _lista_textos(obj["evidence"], "evidence", ("claim", "ccm_refs"))
    for i, e in enumerate(obj["evidence"]):
        if not isinstance(e["claim"], str) or not isinstance(e["ccm_refs"], list) or \
                not all(isinstance(x, str) for x in e["ccm_refs"]):
            raise Rechazo("ESQUEMA", "evidence[%d]" % i)
    _lista_textos(obj["limitations"], "limitations")
    _pose_completa(obj["preferred_pose"], "preferred_pose", rej)
    if obj["target_pose"] is not None:                       # I161/I162: optativa (null = no hay posición objetivo)
        _pose_completa(obj["target_pose"], "target_pose", rej)
    # región sobre la rejilla: lo escrito (crudas) y las cuatro máscaras con la definición única (recorta_c3 = celdas_c3)
    sel = ccm["celdas_seleccionadas"]
    crudas = mascaras_c3_sin_recorte(obj, rej)
    R0, Rb0 = crudas[0], crudas[1]
    R, Rb, A, Ab = recorta_c3(crudas, sel)
    fuera = R0 - sel
    recorte = "%d de %d" % (len(fuera), len(R0))

    def rechaza(codigo, motivo):
        raise Rechazo(codigo, "%s (recorte: %s)" % (motivo, recorte))
    if not R0:
        raise Rechazo("REGION_VACIA", "la región no contiene ninguna celda de la rejilla")
    if not R:
        rechaza("REGION_VACIA", "la región recortada al mapa no contiene ninguna celda: toda cae fuera de los componentes "
                                "seleccionados")
    comps = componentes(R, rej)
    if len(comps) != 1:
        rechaza("NO_CONEXA", "la región recortada al mapa tiene %d componentes (tamaños %s)" %
                (len(comps), [len(c) for c in comps[:5]]))
    if obj["component_id"] not in ccm["por_id"]:
        rechaza("DESACUERDO_MAPA", "component_id «%s» no es un componente seleccionado" % obj["component_id"])
    if not R <= ccm["por_id"][obj["component_id"]]:
        rechaza("DESACUERDO_MAPA", "la región recortada sale del componente que dice usar (%s)" % obj["component_id"])
    if ccm["alcanzable"] is not None and not R <= ccm["alcanzable"]:
        rechaza("NO_ALCANZABLE", "%d celdas de la región recortada no alcanzables según el mapa" %
                len(R - ccm["alcanzable"]))
    if ccm["holgura_ok"] is not None and not R <= ccm["holgura_ok"]:
        rechaza("HOLGURA", "%d celdas de la región recortada sin la holgura exigida según el mapa" %
                len(R - ccm["holgura_ok"]))
    if not Rb0:
        rechaza("INTERFAZ", "subregión robusta vacía")
    if not Rb0 <= R0:                                    # sobre lo escrito: la robusta tiene que estar en SU región
        rechaza("INTERFAZ", "la subregión robusta sale de la región (%d celdas)" % len(Rb0 - R0))
    if not Rb:
        rechaza("INTERFAZ", "subregión robusta vacía tras recortar la región al mapa")
    if not A:
        rechaza("INTERFAZ", "ningún estado de la región recortada permite cruzar")
    ip = rej.indice(obj["preferred_pose"])
    if ip not in R:
        rechaza("INTERFAZ", "preferred_pose fuera de la región recortada")
    if obj["target_pose"] is not None:
        it = rej.indice(obj["target_pose"])
        if it not in Rb:
            rechaza("INTERFAZ", "target_pose fuera de la subregión robusta recortada")
        if it not in A:
            rechaza("INTERFAZ", "en target_pose la propia política no cruza")
    refs = {x for e in obj["evidence"] for x in e["ccm_refs"]}
    return {"celdas_region": R, "celdas_robusta": Rb, "celdas_acepta": A, "celdas_abort": Ab,
            "n_region": len(R), "n_robusta": len(Rb), "n_acepta": len(A),
            "recorte": recorte, "n_recortadas": len(fuera), "n_region_sin_recorte": len(R0),
            "refs_desconocidas": sorted(refs - ccm["refs_validas"])}


def decide_c3(obj, s, rej, celdas=None, sel=None):
    """Semántica de UNA salida de C3, la que describe prompts/c3_sistema.txt (I161/I162): la pose estimada se lleva a la
    celda más cercana de la rejilla del mapa y TODO se evalúa en esa celda (nunca en la pose sin redondear). Sin celda
    (más de media celda fuera de la rejilla) → «target» a target_pose si lo hay, si no «abort» (no cruza). Abort si la
    celda está en abort_when; cross si está en la región recortada al mapa (regla A, 27-nov) y en crossing_switch; si no,
    «target» a target_pose si lo hay, si no «abort». `celdas` = celdas_c3(obj, rej, sel) precalculadas (mismo resultado,
    más rápido). sel como en celdas_c3 (si no se pasa, rej.seleccionadas; None = sin mapa)."""
    sel = rej.seleccionadas if sel is None else sel
    t = None if obj["target_pose"] is None else {v: obj["target_pose"][v] for v in POSE}
    resto = {"accion": "abort", "acepta": False, "objetivo": None} if t is None else \
        {"accion": "target", "acepta": False, "objetivo": t}
    c = rej.indice(s)
    if c is None:
        return dict(resto, celda=None)
    if celdas is None:
        g = rej.estado(c)
        ab = evalua(obj["abort_when"], g)
        ac = (not ab) and (sel is None or c in sel) and evalua(obj["region"], g) and evalua(obj["crossing_switch"], g)
    else:
        ab, ac = c in celdas[3], c in celdas[2]
    if ab:
        return {"accion": "abort", "acepta": False, "objetivo": None, "celda": c}
    if ac:
        return {"accion": "cross", "acepta": True, "objetivo": None, "celda": c}
    return dict(resto, celda=c)


# ------------------------------------------------------------------ mapa de conceptos conectado (entrada de C3)
def carga_ccm(ruta):
    """Lee el mapa con el formato de esquemas/ccm_entrada.md. Devuelve un dict con conjuntos de celdas."""
    with open(ruta) as f:
        m = json.load(f)
    rej = Rejilla({v: m["grid"][v] for v in POSE})
    por_id, sel = {}, set()
    for c in m["components"]:
        cs = {tuple(x) for x in c["cells"]}
        if c.get("selected"):
            por_id[c["id"]] = cs
            sel |= cs
    if not por_id:
        raise ValueError("el mapa no tiene ningún componente seleccionado (§11.3)")
    msk = m.get("masks") or {}
    alc = {tuple(x) for x in msk["reachable"]} if msk.get("reachable") is not None else None
    hol = {tuple(x) for x in msk["clearance_ok"]} if msk.get("clearance_ok") is not None else None
    refs = set(por_id) | {o["id"] for c in m["components"] for k in ("nearest_successes", "nearest_failures")
                          for o in c.get(k, [])}
    rej.seleccionadas = frozenset(sel)                  # regla A: la rejilla del mapa lleva sus celdas seleccionadas
    return {"raw": m, "rejilla_obj": rej, "por_id": por_id, "celdas_seleccionadas": sel, "alcanzable": alc,
            "holgura_ok": hol, "refs_validas": refs, "sha256": sha256_fichero(ruta)}


# ------------------------------------------------------------------ consenso (§9.4)
def mediana(xs):
    xs = sorted(xs)
    n = len(xs)
    return xs[n // 2] if n % 2 else 0.5 * (xs[n // 2 - 1] + xs[n // 2])


K_CONSENSO, N_CONSENSO = DEFECTOS["consenso_k_de_n"]["valor"]
# E0 y E1 de la escalera (k de n), en este orden. El runtime acepta una política congelada sólo si su (k, n) es uno de
# éstos y sus llamadas válidas están entre 1 y n (comprueba_escalon); escalera.py tiene que usar el segundo.
ESCALONES_CONSENSO = tuple(tuple(x) for x in DEFECTOS["consenso_escalera"]["valor"])
assert ESCALONES_CONSENSO[0] == (K_CONSENSO, N_CONSENSO)
VERSION_SEMANTICA = "politica_consenso/5 (I161/I162 + O1/O3/O5 + E1 8 de 10 en los prompts y R1, 25-nov-2026)"


def comprueba_escalon(d):
    """(k, n) de un fichero de política congelada: E0 (4 de 5) o E1 (8 de 10), y llamadas válidas ⊆ 1…n, ≥ k y sin
    repetir. Si no, ValueError: el runtime no lo carga."""
    k, n = d.get("k"), d.get("n")
    if (k, n) not in ESCALONES_CONSENSO:
        raise ValueError("k = %r de n = %r no es un escalón de consenso declarado %s" % (k, n, list(ESCALONES_CONSENSO)))
    ids = d.get("llamadas_validas")
    if ids is not None:
        try:
            ids = [int(i) for i in ids]                  # a_json las escribe como texto («1» … «10»)
        except (TypeError, ValueError):
            raise ValueError("llamadas_validas %r no son números de llamada" % (d.get("llamadas_validas"),))
        if len(set(ids)) != len(ids) or not all(1 <= i <= n for i in ids):
            raise ValueError("llamadas_validas %r fuera de 1…%d" % (d.get("llamadas_validas"), n))
        if d.get("politicas") and len(ids) < k:
            raise ValueError("%d llamadas válidas < k = %d" % (len(ids), k))
        if d.get("politicas") and sorted(int(i) for i in d["politicas"]) != sorted(ids):
            raise ValueError("las salidas del fichero no son sus llamadas_validas")
    return k, n


class SinConsenso(Exception):
    """Menos de k salidas válidas, o ninguna celda con ≥ k votos: la condición no tiene política (LLM_LISTO §3)."""


def consenso_estado(decisiones, k):
    """LA regla de consenso de §9.4, la misma para C2 y C3 (I161/I162). decisiones: decide_c2 / decide_c3 de las salidas
    VÁLIDAS en un estado. «cross» si ≥ k cruzan; «target» si ≥ k dan una posición objetivo (sus d, l, θ = la mediana de
    las de ESAS salidas); si no, «abort» = no cruza y no pide posición (con k > n/2 no pueden darse dos a la vez). Las dos
    acciones piden la misma mayoría."""
    nac = sum(d["acepta"] for d in decisiones)
    nab = sum(d["accion"] == "abort" for d in decisiones)
    nt = [d["objetivo"] for d in decisiones if d["accion"] == "target"]
    base = {"votos_acepta": nac, "votos_abort": nab, "votos_objetivo": len(nt)}
    if len(decisiones) < k:
        return dict(base, accion="sin_consenso", acepta=False, objetivo=None)
    if nac >= k:
        return dict(base, accion="cross", acepta=True, objetivo=None)
    if len(nt) >= k:
        return dict(base, accion="target", acepta=False, objetivo={v: mediana([o[v] for o in nt]) for v in POSE})
    return dict(base, accion="abort", acepta=False, objetivo=None)


# ------------------------------------------------------------------ políticas congeladas (las que ejecuta el runtime)
# Un único sitio para lo que hacen C2 y C3 en ejecución: corre_llm.py (decisiones sobre D3 y la rejilla densa, ficheros
# de política) y runtime/rt/carga.py (simulación y robot) llaman a estas clases. El runtime no añade ninguna regla de
# decisión: con «target», pone el robot en esa posición (teletransporte en simulación, a mano en el robot; I161/I162) y
# vuelve a preguntar; aplica las guardas comunes.
REGLA_C2 = ("C2 congelada = las salidas válidas + esta regla, en cualquier estado s (los 11 valores tal cual): cada "
            "salida decide con decide_c2 (abort si abort_when; cross si cross_when y s en su caja probada; si no, la "
            "posición objetivo de su primera target_rule cierta o default_target: target si la hay, abort si es null; un "
            "valor null dentro = el actual); consenso_estado con k = %d: cross si ≥ k cruzan, target si ≥ k dan posición "
            "objetivo (mediana de las suyas), si no abort (no cruza); un valor de entrada ausente → abort" % K_CONSENSO)
REGLA_C3 = ("C3 congelada = celdas de consenso sobre la rejilla del mapa: cada salida da sus máscaras con celdas_c3 "
            "(regla A, 27-nov: región recortada a las celdas seleccionadas del mapa, robusta ∩ región, cruce = "
            "(crossing_switch ∩ región) − aborto, aborto sin recortar; sin mapa no se recorta); "
            "posición objetivo de consenso = mediana de los target_pose no nulos si hay ≥ k, si no, ninguna; región = "
            "componente conexa (6 vecinos) de las celdas con ≥ k votos de región que contiene esa posición (si no la "
            "hay o no cae, la mayor); robusta y cruce = celdas con ≥ k votos, dentro de esa componente; aborto = celdas "
            "con ≥ k votos de aborto; la posición objetivo se lleva a la celda más cercana (en pasos de rejilla) de "
            "robusta ∩ cruce si no cae en ella. En ejecución, s → celda más cercana: en aborto → abort; en cruce → cross; "
            "si no (o sin celda), target a la posición objetivo si la hay, si no abort (k = %d)" % K_CONSENSO)


class ConsensoC2:
    def __init__(self, politicas, caja, k=K_CONSENSO, n=None):
        self.P = {str(i): o for i, o in politicas.items()}
        self.caja, self.k = {v: list(caja[v]) for v in POSE}, k
        self.n = N_CONSENSO if n is None else n           # escalera.py pone N_CONSENSO = 10 mientras construye E1
        if len(self.P) < k:
            raise SinConsenso("%d salidas válidas < %d" % (len(self.P), k))

    def decide(self, s):
        falta = [v for v in VARS_C2 if not es_num(s.get(v))]
        if falta:
            return {"accion": "abort", "acepta": False, "votos_acepta": 0, "votos_abort": 0, "votos_objetivo": 0,
                    "objetivo": None, "por_llamada": {}, "motivo": "valor no disponible: %s" % ", ".join(falta)}
        dec = {i: decide_c2(o, s, self.caja) for i, o in sorted(self.P.items())}
        cs = consenso_estado(list(dec.values()), self.k)
        cs["por_llamada"] = {i: d["accion"] for i, d in dec.items()}
        return cs

    def a_json(self):
        return {"esquema": VERSION_SEMANTICA, "cond": "C2", "k": self.k, "n": self.n, "regla": REGLA_C2,
                "caja_probada": self.caja, "llamadas_validas": sorted(self.P, key=int), "politicas": self.P}

    @classmethod
    def desde_json(cls, d):
        if d.get("esquema") != VERSION_SEMANTICA or d.get("cond") != "C2":
            raise ValueError("no es una política C2 %s (esquema %r)" % (VERSION_SEMANTICA, d.get("esquema")))
        comprueba_escalon(d)
        for i, o in d["politicas"].items():          # forma de las condiciones (la validación entera la hizo `valida`)
            for c in ("cross_when", "abort_when"):
                analiza_cond(o[c], VARS_C2, "%s.%s" % (i, c))
            for j, r in enumerate(o["target_rules"]):
                analiza_cond(r["when"], VARS_C2, "%s.target_rules[%d]" % (i, j))
        return cls(d["politicas"], d["caja_probada"], d["k"], d["n"])


class ConsensoC3:
    """Celdas de consenso de C3. Se construye desde las salidas válidas (ConsensoC3(politicas, rej)) o desde sus celdas
    (de_celdas: lo que lee el runtime); desde_json comprueba la ida y vuelta si el fichero lleva las salidas."""

    def __init__(self, politicas, rej, k=K_CONSENSO, n=None, sel=None):
        """sel = celdas seleccionadas del mapa (regla A); si no se pasa, las de la rejilla (rej.seleccionadas, que pone
        carga_ccm); sin mapa (None) no se recorta."""
        self.n = N_CONSENSO if n is None else n
        P = {str(i): o for i, o in politicas.items()}
        if len(P) < k:
            raise SinConsenso("%d salidas válidas < %d" % (len(P), k))
        self.seleccionadas = rej.seleccionadas if sel is None else frozenset(sel)
        self._consenso({i: celdas_c3(o, rej, self.seleccionadas) for i, o in P.items()},
                       {i: o["target_pose"] for i, o in P.items()}, rej, k)
        self.P = P

    @classmethod
    def de_mascaras(cls, mascaras, objetivos, rej, k=K_CONSENSO):
        """El MISMO consenso sobre máscaras ya calculadas (R, Rb, A, Ab) y una posición objetivo (o None) por voto: lo usa
        C3-A (§17.3), cuyas cinco transformaciones dan cinco juegos de celdas sobre la misma rejilla."""
        if len(mascaras) < k:
            raise SinConsenso("%d salidas válidas < %d" % (len(mascaras), k))
        self = cls.__new__(cls)
        self.n = N_CONSENSO
        self.seleccionadas = rej.seleccionadas             # las máscaras ya vienen hechas: aquí no se recorta nada
        self._consenso({str(i): m for i, m in mascaras.items()}, {str(i): t for i, t in objetivos.items()}, rej, k)
        self.P = {}
        return self

    def _consenso(self, mascaras, objetivos, rej, k):
        self.rej, self.k, self.mascaras = rej, k, mascaras

        def votos(j):
            cnt = {}
            for m in self.mascaras.values():
                for c in m[j]:
                    cnt[c] = cnt.get(c, 0) + 1
            return {c for c, n in cnt.items() if n >= k}
        R, Rb, A, Ab = votos(0), votos(1), votos(2), votos(3)
        if not R or not A:
            raise SinConsenso("ninguna celda con ≥ %d votos de región o de cruce" % k)
        con_t = [o for o in objetivos.values() if o is not None]          # I161/I162: la posición objetivo es optativa
        t = {v: mediana([o[v] for o in con_t]) for v in POSE} if len(con_t) >= k else None
        tc = None if t is None else rej.indice(t)
        comps = componentes(R, rej)
        comp = next((set(c) for c in comps if tc is not None and tc in c), set(comps[0]))
        nota = None if (t is None or tc in comp) else \
            "la posición objetivo mediana no cae en la región de consenso: se toma el componente mayor"
        Rbc, Ac = Rb & comp, A & comp
        objetivo = None
        if t is not None:
            ok = Rbc & Ac
            if not ok:
                raise SinConsenso("hay posición objetivo de consenso, pero la subregión robusta y la zona de cruce de "
                                  "consenso no se tocan")
            if tc not in ok:
                esc = {v: rej.spec[v][2] for v in POSE}
                tc = min(ok, key=lambda c: (sum(((rej.estado(c)[v] - t[v]) / esc[v]) ** 2 for v in POSE), c))
                nota = (nota or "") + " · posición objetivo mediana llevada a la celda más cercana de robusta ∩ cruce"
            objetivo = rej.estado(tc)
        self._fija(comp, Rbc, Ac, Ab, objetivo, t, (nota or "").strip(" ·") or None, len(comps))

    def _fija(self, R, Rb, A, Ab, objetivo, objetivo_mediano, nota, componentes_antes):
        self.region, self.robusta, self.acepta, self.aborta = set(R), set(Rb), set(A), set(Ab)
        self.objetivo = None if objetivo is None else dict(objetivo)
        self.objetivo_mediano, self.nota = objetivo_mediano, nota
        self.componentes_antes = componentes_antes

    @classmethod
    def de_celdas(cls, rej, region, robusta, acepta, aborta, objetivo, k=K_CONSENSO, objetivo_mediano=None, nota=None,
                  n=None):
        self = cls.__new__(cls)
        self.P, self.rej, self.k, self.mascaras = {}, rej, k, {}
        self.n = N_CONSENSO if n is None else n
        self.seleccionadas = rej.seleccionadas
        self._fija({tuple(c) for c in region}, {tuple(c) for c in robusta}, {tuple(c) for c in acepta},
                   {tuple(c) for c in aborta}, objetivo, objetivo_mediano, nota, None)
        return self

    def decide(self, s):
        resto = {"accion": "abort", "acepta": False, "objetivo": None} if self.objetivo is None else \
            {"accion": "target", "acepta": False, "objetivo": dict(self.objetivo)}
        c = self.rej.indice(s)
        if c is None:
            return dict(resto, celda=None)
        if c in self.aborta:
            return {"accion": "abort", "acepta": False, "objetivo": None, "celda": c}
        if c in self.acepta:
            return {"accion": "cross", "acepta": True, "objetivo": None, "celda": c}
        return dict(resto, celda=c)

    def a_json(self):
        d = {"esquema": VERSION_SEMANTICA, "cond": "C3", "k": self.k, "n": self.n, "regla": REGLA_C3,
             "rejilla": {v: list(self.rej.spec[v]) for v in POSE},
             "region": sorted(self.region), "robusta": sorted(self.robusta), "acepta": sorted(self.acepta),
             "aborta": sorted(self.aborta), "objetivo": self.objetivo, "objetivo_mediano": self.objetivo_mediano,
             "nota": self.nota, "llamadas_validas": sorted(self.P, key=int), "politicas": self.P}
        sel = getattr(self, "seleccionadas", None)
        if sel is not None:                                # regla A: el recorte viaja con la política (ida y vuelta)
            d["seleccionadas_mapa"] = sorted(sel)
            d["seleccionadas_mapa_sha256"] = sha256_bytes(canon(sorted(sel)).encode())
        return d

    def mismas_celdas(self, otro):
        if (self.objetivo is None) != (otro.objetivo is None):
            return False
        return (self.region == otro.region and self.robusta == otro.robusta and self.acepta == otro.acepta
                and self.aborta == otro.aborta and
                (self.objetivo is None or all(abs(self.objetivo[v] - otro.objetivo[v]) < 1e-9 for v in POSE)))

    @classmethod
    def desde_json(cls, d, verifica=True):
        if d.get("esquema") != VERSION_SEMANTICA or d.get("cond") != "C3":
            raise ValueError("no es una política C3 %s (esquema %r)" % (VERSION_SEMANTICA, d.get("esquema")))
        comprueba_escalon(d)
        rej = Rejilla(d["rejilla"])
        if d.get("seleccionadas_mapa") is not None:        # regla A: hecha con mapa → se recalcula con ese mismo recorte
            sm = [list(c) for c in d["seleccionadas_mapa"]]
            if sha256_bytes(canon(sorted(tuple(c) for c in sm)).encode()) != d.get("seleccionadas_mapa_sha256"):
                raise ValueError("seleccionadas_mapa no casa con su sha256")
            rej.seleccionadas = frozenset(tuple(c) for c in sm)
        elif "seleccionadas_mapa_sha256" in d:
            raise ValueError("la política dice seleccionadas_mapa_sha256 sin seleccionadas_mapa")
        P = cls.de_celdas(rej, d["region"], d["robusta"], d["acepta"], d["aborta"], d["objetivo"], d["k"],
                          d.get("objetivo_mediano"), d.get("nota"), d["n"])
        P.P = {str(i): o for i, o in (d.get("politicas") or {}).items()}
        if verifica and P.P:
            if not P.mismas_celdas(cls(P.P, rej, d["k"], d["n"])):
                raise ValueError("ida y vuelta: las celdas del fichero no son las que dan sus salidas con REGLA_C3")
        return P
