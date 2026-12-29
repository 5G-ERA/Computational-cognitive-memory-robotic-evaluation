"""Ronda 3 · el MARGEN de la regla de estabilidad de S1f (enmienda A21 §1, 8-dic-2026). Exacto, con fracciones y sin
dependencias.

Un fallo grabado está EN EL MARGEN si existe UN mismo movimiento de sus lecturas con error medido (cada una hasta `k` veces su
error, en cualquier combinación) que le hace cumplir TODO el «yes_si» del meta-parámetro añadido; las demás lecturas no se
mueven. El «yes_si» tiene la forma de la A14 (un «cmp», un «lin» o un «box», o varios dentro de un solo «all»), así que es la
factibilidad de un sistema lineal en pocas variables. Desde la revisión en contra del código de S1f (8-dic, G1: el
Fourier–Motzkin de antes no tenía techo de tiempo ni de memoria), se resuelve con un SÍMPLEX EXACTO sobre fracciones con la
regla de Bland (sin ciclos): primero, la factibilidad del sistema cerrado (fase 1, con variables artificiales); si hay
desigualdades estrictas, se maximiza una holgura común 0 ≤ s ≤ 1 que se resta a todas ellas, y el sistema estricto es
factible si y sólo si su máximo es > 0. Antes, un PREFILTRO por hoja (cada hoja sola, con las cotas; si alguna no tiene
ninguna alternativa factible, no está en el margen): condición necesaria, así que exacto. Un «lin» con «abs» y «<»/«<=» son
dos desigualdades; con «>»/«>=», dos casos (t > v o −t > v): basta con que uno sea factible. En S1f esa forma no llega aquí:
no describe UNA región y se rechaza antes (esquemas.hecho_nuevo_s1e con convexa=True: hecho_no_es_una_region).

Con `libres=True`, las lecturas que el «yes_si» usa y no tienen error pueden moverse sin límite (A21 §3: «fallos que quedan
fuera del margen sólo por una lectura sin error»). Las cifras de los eventos y de la condición son floats de JSON: se toman
exactas (Fraction(float)); los errores, del fichero fijado (decimales exactos)."""
import hashlib
import itertools
import json
import os
from fractions import Fraction

try:
    from . import condiciones as C, entradas as E
except ImportError:
    import condiciones as C, entradas as E

OPS = ("<", "<=", ">", ">=")


def carga_error(ruta=None, sha=None):
    """El error medido de las lecturas (A21 §2), del fichero fijado en entradas.ERROR_MEDIDO_S1 por su huella. → {lectura:
    Fraction}. Lanza ValueError si el fichero no es el fijado."""
    rel, h = E.ERROR_MEDIDO_S1
    ruta = ruta or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), rel)
    b = open(ruta, "rb").read()
    if hashlib.sha256(b).hexdigest() != (sha or h):
        raise ValueError("el error medido %s no tiene la huella fijada (%s…)" % (ruta, (sha or h)[:12]))
    doc = json.loads(b.decode("utf-8"), parse_float=Fraction)
    err = {k: Fraction(v) for k, v in doc["error"].items()}
    if tuple(sorted(err)) != tuple(sorted(E.LECTURAS_CON_ERROR)) or any(v <= 0 for v in err.values()):
        raise ValueError("el error medido no trae las cinco lecturas de la A21 §2 con valores positivos")
    return err


def _fr(x):
    return x if isinstance(x, Fraction) else Fraction(x)


def _hojas(cond):
    """Las hojas de una región de la A14: una hoja o las de un solo «all». ValueError si no tiene esa forma."""
    def hoja(x):
        return isinstance(x, dict) and len(x) == 1 and next(iter(x)) in E.CONDICIONES_DE_REGION
    if hoja(cond):
        return [cond]
    if isinstance(cond, dict) and len(cond) == 1 and isinstance(cond.get("all"), list) and cond["all"] and all(
            hoja(x) for x in cond["all"]):
        return list(cond["all"])
    raise ValueError("el margen sólo se calcula sobre una región de la A14 (cmp, lin o box, o varios en un solo «all»)")


def _desigualdad(terms, constante, op, valor):
    """sum(terms[v]·δv) + constante  op  valor  →  lista de (coefs, rhs, estricta) con «coefs·δ (<|<=) rhs»."""
    t = {v: c for v, c in terms.items() if c != 0}
    if op in ("<", "<="):
        return [(t, valor - constante, op == "<")]
    return [({v: -c for v, c in t.items()}, constante - valor, op == ">")]


def _alternativas(hoja, base, mueven):
    """Una hoja → lista de alternativas; cada alternativa, una lista de desigualdades en las δ de las lecturas que se
    mueven (`mueven`); lo demás, fijo en su valor de `base`."""
    (k, v), = hoja.items()
    if k == "box":
        out = []
        for x, (lo, hi) in v.items():
            terms = {x: Fraction(1)} if x in mueven else {}
            out += _desigualdad(terms, base[x], ">=", _fr(lo)) + _desigualdad(terms, base[x], "<=", _fr(hi))
        return [out]
    if k == "cmp":
        x = v["var"]
        terms = {x: Fraction(1)} if x in mueven else {}
        return [_desigualdad(terms, base[x], v["op"], _fr(v["value"]))]
    if k == "lin":
        terms, cte = {}, Fraction(0)
        for x, c in v["terms"].items():
            c = _fr(c)
            cte += c * base[x]
            if x in mueven:
                terms[x] = terms.get(x, Fraction(0)) + c
        val = _fr(v["value"])
        if not v["abs"]:
            return [_desigualdad(terms, cte, v["op"], val)]
        neg = {x: -c for x, c in terms.items()}
        if v["op"] in ("<", "<="):                         # |t| < v  ⇔  t < v y −t < v
            return [_desigualdad(terms, cte, v["op"], val) + _desigualdad(neg, -cte, v["op"], val)]
        return [_desigualdad(terms, cte, v["op"], val), _desigualdad(neg, -cte, v["op"], val)]   # |t| > v ⇔ t > v o −t > v
    raise ValueError("hoja %r fuera de la A14" % k)


def _pivota(T, base, r, c):
    piv = T[r][c]
    if piv != 1:
        T[r] = [x / piv for x in T[r]]
    for i, fila in enumerate(T):
        if i != r and fila[c] != 0:
            f = fila[c]
            T[i] = [a - f * b for a, b in zip(fila, T[r])]
    base[r] = c


def _maximiza(T, base, coste, prohibidas=()):
    """Símplex de tableau sobre fracciones, regla de Bland (entra la columna de menor índice con coste reducido > 0; sale la
    fila de menor cociente y, en empate, la de menor índice básico): no cicla. T: filas [coeficientes…, término], en forma
    canónica para `base`. → el valor óptimo, o None si no está acotado."""
    n = len(T[0]) - 1
    while True:
        entra = None
        for j in range(n):
            if j in prohibidas or j in base:
                continue
            rc = coste[j] - sum(coste[base[i]] * T[i][j] for i in range(len(T)))
            if rc > 0:
                entra = j
                break
        if entra is None:
            return sum(coste[base[i]] * T[i][-1] for i in range(len(T)))
        mejor = None
        for i in range(len(T)):
            if T[i][entra] > 0:
                q = T[i][-1] / T[i][entra]
                if mejor is None or q < mejor[0] or (q == mejor[0] and base[i] < base[mejor[1]]):
                    mejor = (q, i)
        if mejor is None:
            return None
        _pivota(T, base, mejor[1], entra)


def factible(desigualdades, variables, cotas=None):
    """¿Tiene solución real el sistema? Cada desigualdad es (coefs, rhs, estricta): coefs·x < rhs (estricta) o ≤ rhs.
    `cotas`: {variable: m} con −m ≤ x ≤ m (las de `variables` sin cota son libres). Exacto (símplex sobre fracciones, regla
    de Bland); polinómico en la práctica, sin el crecimiento del Fourier–Motzkin."""
    cotas = dict(cotas or {})
    restr = [(dict(c), _fr(r), bool(s_)) for c, r, s_ in desigualdades]
    for coefs, rhs, estricta in restr:                     # las que no tocan ninguna variable, aquí mismo
        if not any(w != 0 for w in coefs.values()) and ((estricta and not rhs > 0) or (not estricta and not rhs >= 0)):
            return False
    restr = [c for c in restr if any(w != 0 for w in c[0].values())]
    if not restr:
        return True
    hay_estricta = any(c[2] for c in restr)
    # x = y − m con 0 ≤ y ≤ 2m (acotadas) o x = u − v con u, v ≥ 0 (libres); y la holgura s (columna última) si hay estrictas
    cols, de = [], {}
    for v in variables:
        if v in cotas:
            de[v] = [(len(cols), Fraction(1))]
            cols.append(("y", v))
        else:
            de[v] = [(len(cols), Fraction(1)), (len(cols) + 1, Fraction(-1))]
            cols += [("u", v), ("v", v)]
    if hay_estricta:
        js = len(cols)
        cols.append(("s", None))
    filas = []                                             # (coeficientes sobre cols, rhs) con «≤»
    for coefs, rhs, estricta in restr:
        a = [Fraction(0)] * len(cols)
        b = rhs
        for v, w in coefs.items():
            if w == 0:
                continue
            if v not in de:
                raise ValueError("una variable que no está entre las del sistema: %r" % (v,))
            for j, sg in de[v]:
                a[j] += sg * w
            if v in cotas:
                b += w * _fr(cotas[v])
        if estricta:
            a[js] += 1
        filas.append((a, b))
    for v, m in cotas.items():                             # y ≤ 2m
        if v in de:
            a = [Fraction(0)] * len(cols)
            a[de[v][0][0]] = Fraction(1)
            filas.append((a, 2 * _fr(m)))
    if hay_estricta:                                       # s ≤ 1
        a = [Fraction(0)] * len(cols)
        a[js] = Fraction(1)
        filas.append((a, Fraction(1)))
    nc, nf = len(cols), len(filas)
    nart = sum(1 for _, b in filas if b < 0)
    ancho = nc + nf + nart
    T, base, art = [], [], []
    k = 0
    for i, (a, b) in enumerate(filas):
        fila = a + [Fraction(0)] * (nf + nart) + [b]
        fila[nc + i] = Fraction(1)                         # la holgura de la fila
        if b < 0:                                          # −(a·z + w) = −b > 0, con su artificial
            fila = [-x for x in fila]
            j_ = nc + nf + k
            fila[j_] = Fraction(1)
            art.append(j_)
            base.append(j_)
            k += 1
        else:
            base.append(nc + i)
        T.append(fila)
    if art:                                                # fase 1: maximizar −Σ artificiales
        coste = [Fraction(0)] * ancho
        for j_ in art:
            coste[j_] = Fraction(-1)
        if _maximiza(T, base, coste) < 0:
            return False
        for r in range(len(T)):                            # las artificiales básicas (a cero), fuera de la base
            if base[r] in art:
                c = next((j_ for j_ in range(nc + nf) if T[r][j_] != 0 and j_ not in base), None)
                if c is not None:
                    _pivota(T, base, r, c)
        quedan = [r for r in range(len(T)) if base[r] in art]
        T = [f for r, f in enumerate(T) if r not in quedan]                    # filas redundantes
        base = [b_ for r, b_ in enumerate(base) if r not in quedan]
    if not hay_estricta:
        return True
    coste = [Fraction(0)] * ancho
    coste[js] = Fraction(1)
    if not T:
        return True
    opt = _maximiza(T, base, coste, prohibidas=set(art))
    return opt is None or opt > 0


def en_el_margen(cond, estado, error, k=2, libres=False):
    """¿Hay UN movimiento de las lecturas con error (cada una hasta k·error, en cualquier combinación) que haga cumplir todo
    `cond` (el «yes_si» de la A14) al evento de `estado`? Con `libres`, las lecturas que usa y no tienen error se mueven sin
    límite. → True / False; None si al evento le falta alguna variable que usa (no se puede evaluar)."""
    usadas = C.analiza_cond(cond, E.VARIABLES)
    if any(not C.es_num(estado.get(x)) for x in usadas):
        return None
    base = {x: Fraction(estado[x]) for x in usadas}
    acotadas = sorted(x for x in usadas if x in error)
    sueltas = sorted(x for x in usadas if x not in error) if libres else []
    mueven = set(acotadas) | set(sueltas)
    cotas = {x: Fraction(k) * _fr(error[x]) for x in acotadas}
    variables = acotadas + sueltas
    alternativas = []
    for h in _hojas(cond):                                 # el prefiltro: cada hoja sola, con las cotas
        vivas = [alt for alt in _alternativas(h, base, mueven) if factible(alt, variables, cotas)]
        if not vivas:
            return False
        alternativas.append(vivas)
    for combinacion in itertools.product(*alternativas):
        if factible([d for alt in combinacion for d in alt], variables, cotas):
            return True
    return False
