#!/usr/bin/env python3
"""Ronda 3 · el lenguaje de las condiciones · 3-dic-2026 · sin modelos ni red.

Un solo lenguaje, dos vocabularios (CONTRATO_INTERFACES.md §1):

  · COND_Z, para las reglas de la liberación: sólo all, any, not, const y la hoja {"eq": [nombre_z, valor]}, con el
    valor en el dominio del meta-parámetro (yes, no, na). Ningún número y ningún nombre de lectura ni de canal: si
    aparece uno, se rechaza con el código «regla_con_lectura».
  · COND_LECT, para la calibración: el árbol entero de hoy (all, any, not, const, cmp, lin, box) sobre las variables
    que la clase tiene (entradas.VARIABLES_CLASE). Una variable que la clase no tiene se rechaza.

Lo copiado sin tocar una letra va entre las marcas «# >>> copia llm_comun.py l.A-B» y «# <<< copia». Viene de
  /Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-25_fases_4_a_13/llm/llm_comun.py
  sha256 91ef27af9a0d31e7d08a51be22b377ed69fc3ac12dd53cb86363c6ff4b23dcb6
(el mismo fichero que fija el acta del runtime del G1). La prueba comprueba que cada bloque es igual, byte a byte, a
esas líneas del original. Lo copiado conserva sus códigos en mayúsculas (ESQUEMA, VARIABLE_NO_ADMITIDA, NO_PARSEABLE);
las funciones de abajo los traducen a los códigos de comun/, en minúsculas.
"""
import hashlib, json, math, re

try:                                    # dentro del paquete comun
    from . import entradas as E
except ImportError:                     # con maquinaria/comun en sys.path
    import entradas as E

ORIGEN_LLM_COMUN = {
    "ruta": "/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-25_fases_4_a_13/"
            "llm/llm_comun.py",
    "sha256": "91ef27af9a0d31e7d08a51be22b377ed69fc3ac12dd53cb86363c6ff4b23dcb6",
    "bloques": [(120, 121), (135, 136), (139, 140), (149, 152), (217, 247), (255, 265), (268, 346)],
}

# >>> copia llm_comun.py l.120-121
OPS = {"<": lambda a, b: a < b, "<=": lambda a, b: a <= b, ">": lambda a, b: a > b, ">=": lambda a, b: a >= b}
MAX_PROF, MAX_NODOS = 8, 200
# <<< copia


# >>> copia llm_comun.py l.135-136
def canon(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
# <<< copia


# >>> copia llm_comun.py l.139-140
def es_num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
# <<< copia


# >>> copia llm_comun.py l.149-152
class Rechazo(Exception):
    def __init__(self, codigo, motivo):
        super().__init__("%s: %s" % (codigo, motivo))
        self.codigo, self.motivo = codigo, motivo
# <<< copia


# >>> copia llm_comun.py l.217-247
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
# <<< copia


# >>> copia llm_comun.py l.255-265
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
# <<< copia


# >>> copia llm_comun.py l.268-346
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
# <<< copia


# ================================================================== lo nuestro (3-dic-2026)

GRAMATICA_LECT = GRAMATICA            # la de hoy, para la calibración (COND_LECT)

GRAMATICA_Z = """A rule over meta-parameters is a JSON object of exactly one of these forms:
  {"all": [<rule>, ...]}                            true if every listed rule is true
  {"any": [<rule>, ...]}                            true if at least one listed rule is true
  {"not": <rule>}
  {"const": true} or {"const": false}
  {"eq": ["<meta-parameter>", "<value>"]}           true if that meta-parameter has that value
<value> is one of "yes", "no", "na". A rule names meta-parameters only: no numbers, no readings and no channels.
Nesting depth is at most 8 and a rule has at most 200 nodes."""

# Códigos de lo copiado → códigos de comun/
_TRADUCE = {"ESQUEMA": "condicion_mal_formada", "VARIABLE_NO_ADMITIDA": "variable_desconocida",
            "NO_PARSEABLE": "no_parseable"}

# Unidades de pose: un nombre de la liberación no puede llevarlas. L4 (revisión del código, 3-dic-2026): también los
# múltiplos y submúltiplos escritos con letras (centimetre, millimetre…) y las de giro.
UNIDADES_POSE = {"m", "cm", "mm", "km", "deg", "degree", "degrees", "rad", "radian", "radians", "metre", "metres", "meter",
                 "meters", "centimetre", "centimetres", "centimeter", "centimeters", "millimetre", "millimetres",
                 "millimeter", "millimeters", "kilometre", "kilometres", "kilometer", "kilometers", "percent", "percentage"}
# L4: los números escritos con letras («within_ten_centimetres», «less than half a metre»). «one» no está: en inglés es
# también pronombre («no one», «one of them») y rechazaría textos sin número; un «one metre» lo para igual la unidad.
NUMEROS_EN_LETRA = {"zero", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve",
                    "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen", "twenty", "thirty",
                    "forty", "fifty", "sixty", "seventy", "eighty", "ninety", "hundred", "hundreds", "thousand", "thousands",
                    "million", "dozen", "dozens", "half", "halves", "quarter", "quarters", "third", "thirds", "tenth",
                    "tenths", "hundredth", "hundredths", "thousandth", "thousandths", "twice", "double", "triple"}


def huella(obj):
    """sha256 del JSON canónico (claves ordenadas, UTF-8, sin espacios). Es la huella de todos los *_sha de los
    formatos: la de un fichero escrito con escribe_canonico coincide con la de su objeto."""
    return hashlib.sha256(canon(obj).encode("utf-8")).hexdigest()


def escribe_canonico(ruta, obj):
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(canon(obj))
    return huella(obj)


def _objetos_en_texto(texto):
    """Los objetos JSON de primer nivel que aparecen en el texto (dentro o fuera de un bloque de código), sin claves
    repetidas ni constantes NaN/Infinity, en orden; los que van dentro de otro no cuentan."""
    def sin_dup(pares):
        d = {}
        for k, v in pares:
            if k in d:
                raise ValueError("clave repetida %s" % k)
            d[k] = v
        return d
    dec = json.JSONDecoder(object_pairs_hook=sin_dup,
                           parse_constant=lambda c: (_ for _ in ()).throw(ValueError("constante %s" % c)))
    out, i = [], 0
    while True:
        i = texto.find("{", i)
        if i < 0:
            return out
        try:
            o, fin = dec.raw_decode(texto, i)
        except (ValueError, RecursionError):
            i += 1
            continue
        if isinstance(o, dict):
            out.append(o)
        i = fin


def parsea_objeto(texto, tolerante=False):
    """parsea() con el código de comun/. Devuelve el objeto.

    Por defecto, el lector ESTRICTO de la ronda (el de antes de la A11): las decisiones de C2 y C3, S3 y la repetición de
    S1–S1d. Enmienda A12 §3 (D31), que acota la A11 §4: con `tolerante=True`, que se pide de forma explícita y SÓLO en los
    turnos de un episodio de S1e y su respuesta final (allí la puerta comprueba el contenido del objeto que se tome), si el
    contenido no es un objeto JSON entero ni un único bloque cercado, se toma el ÚNICO objeto JSON que lleve (en un bloque de
    código o con texto alrededor); si no hay ninguno, o hay más de uno, no_parseable. A12 §2: un anidamiento demasiado hondo
    (RecursionError) es no_parseable, nunca una excepción."""
    try:
        return parsea(texto)[0]
    except RecursionError:
        raise Rechazo("no_parseable", "un anidamiento demasiado hondo para leerlo (A12 §2)")
    except Rechazo as r:
        if not tolerante or not isinstance(texto, str):
            raise Rechazo(_TRADUCE.get(r.codigo, r.codigo), r.motivo)
        try:
            objs = _objetos_en_texto(texto)
        except RecursionError:
            raise Rechazo("no_parseable", "un anidamiento demasiado hondo para leerlo (A12 §2)")
        if len(objs) != 1:
            raise Rechazo("no_parseable", "%s (A11: %d objetos JSON en el texto; tiene que haber uno)"
                          % (r.motivo, len(objs)))
        return objs[0]


def trozos(nombre):
    return [t for t in re.split(r"[_\-\s]+", nombre.lower()) if t]


def nombre_con_lectura(nombre):
    """True si un nombre de la liberación contiene, por trozos separados por «_», el nombre de una lectura o de un
    canal (d, l, theta_deg, v_lineal…), una unidad de pose (m, deg, rad, centimetres…) o un número escrito con letras
    (ten, half…; L4)."""
    t = trozos(nombre)
    for v in E.VARIABLES:
        tv = v.split("_")
        for i in range(len(t) - len(tv) + 1):
            if t[i:i + len(tv)] == tv:
                return True
    return any(x in UNIDADES_POSE or x in NUMEROS_EN_LETRA for x in t)


def palabras_de_numero(texto):
    """L4: las palabras de un texto que son un número escrito con letras o una unidad de pose (en minúsculas, por
    palabras enteras). Para los significados de la liberación."""
    return sorted({w for w in re.findall(r"[a-z]+", texto.lower()) if w in NUMEROS_EN_LETRA or
                   (w in UNIDADES_POSE and w != "m")})          # «m» suelta no: es una letra de cualquier texto


# ------------------------------------------------------------------ COND_Z (liberación)
def _sin_numeros_ni_lecturas(x, ruta, prof=0):
    """Ningún número y ningún nombre de lectura o de canal en toda la regla, ni en las claves ni en los valores."""
    if prof > 3 * MAX_PROF:
        raise Rechazo("condicion_mal_formada", "%s: regla demasiado profunda" % ruta)
    if isinstance(x, bool) or x is None:
        return
    if isinstance(x, (int, float)):
        raise Rechazo("regla_con_lectura", "%s: un número (%r) en una regla de la liberación" % (ruta, x))
    if isinstance(x, str):
        if x in E.VARIABLES:
            raise Rechazo("regla_con_lectura", "%s: «%s» es una lectura o un canal" % (ruta, x))
        return
    if isinstance(x, list):
        for i, y in enumerate(x):
            _sin_numeros_ni_lecturas(y, "%s[%d]" % (ruta, i), prof + 1)
        return
    if isinstance(x, dict):
        for k, y in x.items():
            _sin_numeros_ni_lecturas(k, ruta, prof + 1)
            _sin_numeros_ni_lecturas(y, "%s.%s" % (ruta, k), prof + 1)
        return
    raise Rechazo("condicion_mal_formada", "%s: tipo no admitido" % ruta)


def _forma_z(c, dominios, ruta, prof, cuenta):
    cuenta.n += 1
    if prof > MAX_PROF or cuenta.n > MAX_NODOS:
        raise Rechazo("condicion_mal_formada", "%s: regla demasiado profunda o grande" % ruta)
    if not isinstance(c, dict) or len(c) != 1:
        raise Rechazo("condicion_mal_formada", "%s: una regla es un objeto con una sola clave" % ruta)
    (k, v), = c.items()
    if k in ("all", "any"):
        if not isinstance(v, list) or not v:
            raise Rechazo("condicion_mal_formada", "%s.%s: lista no vacía" % (ruta, k))
        usadas = set()
        for i, s in enumerate(v):
            usadas |= _forma_z(s, dominios, "%s.%s[%d]" % (ruta, k, i), prof + 1, cuenta)
        return usadas
    if k == "not":
        return _forma_z(v, dominios, ruta + ".not", prof + 1, cuenta)
    if k == "const":
        if not isinstance(v, bool):
            raise Rechazo("condicion_mal_formada", "%s.const: true o false" % ruta)
        return set()
    if k == "eq":
        if not (isinstance(v, list) and len(v) == 2 and all(isinstance(x, str) for x in v)):
            raise Rechazo("condicion_mal_formada", "%s.eq: [nombre_z, valor], los dos texto" % ruta)
        z, val = v
        if z not in dominios:
            raise Rechazo("z_desconocido", "%s.eq: «%s» no es un meta-parámetro de la liberación" % (ruta, z))
        if val not in dominios[z]:
            raise Rechazo("valor_fuera_de_dominio", "%s.eq: «%s» no está en el dominio de %s" % (ruta, val, z))
        return {z}
    if k in ("cmp", "lin", "box"):
        raise Rechazo("regla_con_lectura", "%s: «%s» compara lecturas con números" % (ruta, k))
    raise Rechazo("condicion_mal_formada", "%s: forma desconocida «%s»" % (ruta, k))


def valida_cond_z(c, dominios, ruta="regla"):
    """dominios: {nombre_z: (valores)}. Devuelve el conjunto de meta-parámetros que nombra. Lanza Rechazo."""
    try:
        _sin_numeros_ni_lecturas(c, ruta)
        return _forma_z(c, dominios, ruta, 0, _Cuenta())
    except (TypeError, KeyError, AttributeError, IndexError, RecursionError, OverflowError) as e:    # A11 §3, A12 §2
        raise Rechazo("condicion_mal_formada", "%s: un valor de tipo o forma inesperados (%s)" % (ruta, type(e).__name__))


def toca_z(c):
    """Los meta-parámetros que nombra una regla (por su texto, no por si cambian el resultado)."""
    (k, v), = c.items()
    if k in ("all", "any"):
        out = set()
        for x in v:
            out |= toca_z(x)
        return out
    if k == "not":
        return toca_z(v)
    if k == "eq":
        return {v[0]}
    return set()


def evalua_z(c, g):
    """g: {nombre_z: "yes"|"no"|"na"}. La regla ya está validada."""
    (k, v), = c.items()
    if k == "all":
        return all(evalua_z(x, g) for x in v)
    if k == "any":
        return any(evalua_z(x, g) for x in v)
    if k == "not":
        return not evalua_z(v, g)
    if k == "const":
        return v
    if k == "eq":
        return g[v[0]] == v[1]
    raise ValueError(k)


def cumple_z(c, g):
    """Una regla «se cumple» si no nombra ningún meta-parámetro con «na» y sale verdadera."""
    return not any(g[z] == "na" for z in toca_z(c)) and evalua_z(c, g)


# ------------------------------------------------------------------ COND_LECT (calibración)
def valida_cond_lect(c, clase, ruta="condicion"):
    """Devuelve las variables que usa. Lanza Rechazo: condicion_mal_formada, variable_desconocida (no es ninguna de las
    doce del formato de eventos) o variable_ausente_en_clase (es una de las doce, pero la clase no la tiene)."""
    try:
        usadas = analiza_cond(c, E.VARIABLES, ruta)
    except Rechazo as r:
        raise Rechazo(_TRADUCE.get(r.codigo, r.codigo), r.motivo)
    except (TypeError, KeyError, AttributeError, IndexError, RecursionError, OverflowError) as e:    # A11 §3, A12 §2
        raise Rechazo("condicion_mal_formada", "%s: un valor de tipo o forma inesperados (%s)" % (ruta, type(e).__name__))
    faltan = usadas - set(E.VARIABLES_CLASE[clase])
    if faltan:
        raise Rechazo("variable_ausente_en_clase", "%s: la clase %s no tiene %s" % (ruta, clase, sorted(faltan)))
    return usadas


def evalua_lect(c, estado):
    """True o False; None si falta alguna de las variables que usa (null, ausente o no finita). Ya validada."""
    for x in analiza_cond(c, E.VARIABLES):
        if not es_num(estado.get(x)):
            return None
    return bool(evalua(c, estado))
