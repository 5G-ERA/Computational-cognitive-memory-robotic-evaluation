#!/usr/bin/env python3
"""Ronda 3 · ¿basta v1 en S1? La cota sin modelo (R0) en la familia de umbrales que la puerta admite para v1 · 3-dic-2026.

Sin modelos ni red. La búsqueda por árbol es de la biblioteca estándar; la segunda cota, con la validez, es un MILP de scipy
(comun/suficiencia_validez.py), así que suficiencia() corre con el venv c25. El documento de Renxi dispara la revisión v1 → v2 cuando el éxito queda
«systematically below θ₁ under {speed, clearance}». Esta prueba lo mide en S1, sin modelo: busca la MEJOR calibración de v1
que la puerta admitiría (umbrales sobre los canales que v1 declara, en su sentido) y dice la mayor precisión del permiso de
cruzar que alcanza. NO ES UN CLASIFICADOR: no aprende ni elige nada; recorre la familia entera, cuenta e informa el MÁXIMO.
Ningún umbral sale del informe: sólo recuentos y tasas.

LA FAMILIA, la que admite la puerta para v1 (comun/esquemas.umbrales_en_su_sentido, con M4 y el signo; coordinación,
3-dic-2026 por la tarde, que amplía la de antes —un umbral común a los dos lados en una rejilla—):
  · clearance_sufficient = yes  ⇔  holgura_izq_m ≥ t1  y  holgura_der_m ≥ t2  y  laser_min_m ≥ t3; cada umbral puede faltar.
    Con el umbral del láser, un evento con el láser desconocido (null, o con el aviso de la procedencia:
    conflicto.laser_poco_fiable) no se permite nunca; sin él, el láser no se mira;
  · speed_controlled = yes  ⇔  v_lineal ≤ u  y  |v_angular| ≤ c (en magnitud: un canal con signo sólo va así en un hecho de
    personas); cada uno puede faltar;
  · la validez: {"const": true} en la primera cota; en la segunda, también los umbrales de covarianza que la puerta admite en
    la validez (cov_xx, cov_yy, cov_yawyaw ≤ c y |cov_xy| ≤ c; M-D de la recomprobación), por MILP exacto
    (comun/suficiencia_validez.py);
  · el cruce se permite si los dos son yes: la regla de crossing en v1. Un umbral estricto (> o <) no da ningún conjunto de
    permitidos nuevo con eventos finitos, así que no hace falta recorrerlo aparte.
UMBRALES EXACTOS, en los valores de los eventos, no en una rejilla.

QUÉ INFORMA (fracciones exactas; con la misma precisión, la que permite más):
  · mejor_con_auditoria: la mayor precisión (éxitos seguros / permitidos) con al menos 20 permitidos y auditoría < ρ, con
    auditoría = éxitos seguros SIN permiso / eventos (la regla de admisión entera, la misma de D2-B). Da el veredicto;
  · mejor_sin_auditoria: la mayor precisión con al menos 20 permitidos, sin auditoría (absteniéndose, sube);
  · umbral_comun_con_auditoria: la primera, en la subfamilia con un umbral común a los dos lados (min(izq, der) ≥ t);
  · mejor_con_auditoria_con_validez: la primera con la validez de la puerta (las cuatro covarianzas): LA COTA DE LA FAMILIA
    QUE ADMITE LA PUERTA, la que da el veredicto (basta_con_auditoria).

POR QUÉ ES EXACTO, Y CÓMO:
  · CON AUDITORÍA. Todo conjunto que cumple tiene al menos s_min éxitos (el menor s con (éxitos − s) / eventos < ρ). Si
    s_min ≥ 20, apretar un umbral hasta el valor de un éxito permitido (el menor en los «≥», el mayor en los «≤») sólo quita
    fallos: no baja la precisión ni rompe la auditoría ni el mínimo. Basta, pues, con umbrales EN VALORES DE ÉXITOS, y en
    cada dimensión sólo los que por sí solos dejan fuera a lo sumo (éxitos − s_min) éxitos. Se recorren TODAS esas
    combinaciones con conjuntos de bits, podando en cuanto quedan menos de s_min éxitos;
  · SIN AUDITORÍA. Si existe un conjunto SIN FALLOS con al menos 20 permitidos, la mejor precisión es 1 (la cota) y, de las
    de 1, la que más permite es el mayor conjunto sin fallos. Se busca exacto: un conjunto sin fallos no pierde nada al
    apretarse, así que también basta con valores de éxitos; se poda lo que no puede pasar del mejor visto, y las dos últimas
    dimensiones se recorren a la vez (el umbral más flojo sin fallos de la última sólo baja al apretar la penúltima);
  · si no se dan esas condiciones (s_min < 20, o ningún conjunto sin fallos llega a 20), una búsqueda EXHAUSTIVA en todos los
    valores distintos, podando por permitidos < 20, éxitos < s_min y la cota éxitos/20. Sólo hace falta con pocos datos
    (las pruebas sintéticas): con los 318 de S1 no se usa.
  · prueba_comun.py compara las búsquedas rápidas con una exhaustiva hecha aparte, en conjuntos sintéticos al azar.

Línea de órdenes: python3 -I suficiencia_v1.py EVENTOS_S1.jsonl   → JSON con los recuentos.
"""
import json, os, sys
from fractions import Fraction

if __package__ in (None, ""):
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from . import condiciones as C, conflicto as CF, entradas as E
except ImportError:
    import condiciones as C, conflicto as CF, entradas as E

MINIMO = 20                                         # permitidos mínimos (el de D2-B y de la (d) dentro de S1)
FAMILIA = ("izq", "der", "laser", "v", "w")         # la de la puerta para v1
SUBFAMILIA_COMUN = ("comun", "laser", "v", "w")     # un umbral común a los dos lados
# dimensión → (qué valor del evento, «min»: se permite si valor ≥ umbral / «max»: si valor ≤ umbral). Un valor None (el láser
# desconocido) no pasa ningún umbral.
DIMENSIONES = {
    "izq": (lambda f: f[0], "min"), "der": (lambda f: f[1], "min"), "comun": (lambda f: min(f[0], f[1]), "min"),
    "laser": (lambda f: f[2], "min"), "v": (lambda f: f[3], "max"), "w": (lambda f: abs(f[4]), "max"),
    "w_un_lado": (lambda f: f[4], "max"),            # v_angular ≤ c con signo: lo que la puerta YA NO admite (sólo informativo)
    # la validez (M-D): covarianzas ≤ c y |cov_xy| ≤ c; un valor None no pasa un umbral (la validez no se podría evaluar)
    "cxx": (lambda f: f[6], "max"), "cyy": (lambda f: f[7], "max"), "cyaw": (lambda f: f[8], "max"),
    "cxy": (lambda f: f[9], "max"),
}
TEXTO_FAMILIA = {
    "clearance_sufficient": "holgura_izq_m >= t1 y holgura_der_m >= t2 y laser_min_m >= t3, cada umbral optativo",
    "speed_controlled": "v_lineal <= u y |v_angular| <= c (en magnitud), cada umbral optativo",
    "validez": "const true en la primera cota; en la segunda, también cov_xx, cov_yy, cov_yawyaw <= c y |cov_xy| <= c, cada "
               "umbral optativo (MILP exacto, comun/suficiencia_validez.py)",
    "laser_desconocido": "con el umbral del láser, un evento con el láser desconocido o con aviso no se permite nunca",
    "umbrales": "exactos, en los valores de los eventos (no en una rejilla)",
}

try:
    _pc = int.bit_count                              # Python ≥ 3.10
except AttributeError:                               # pragma: no cover  (el Python del sistema, 3.9)
    def _pc(x):
        return bin(x).count("1")


def filas_de(eventos, clase="S1"):
    """Por evento: (holgura_izq, holgura_der, láser o None si es desconocido, v_lineal, v_angular, éxito seguro, cov_xx, cov_yy,
    cov_yawyaw, |cov_xy|; una covarianza que falte, None). Y los recuentos de lo que no entra (sin canal) y de los láseres
    desconocidos."""
    filas, sin_canal, laser_desconocido = [], 0, 0
    for ev in eventos:
        if ev.get("clase") != clase:
            raise ValueError("un evento de la clase %r en la prueba de %s" % (ev.get("clase"), clase))
        x = dict(ev.get("lecturas") or {})
        x.update(ev.get("canales") or {})
        hi, hd, v, w = x.get("holgura_izq_m"), x.get("holgura_der_m"), x.get("v_lineal"), x.get("v_angular")
        if not all(C.es_num(y) for y in (hi, hd, v, w)):
            sin_canal += 1
            continue
        laser = x.get("laser_min_m")
        if not C.es_num(laser) or CF.laser_poco_fiable(ev):
            laser = None
            laser_desconocido += 1
        cov = [x.get(k) if C.es_num(x.get(k)) else None for k in ("cov_xx", "cov_yy", "cov_yawyaw", "cov_xy")]
        filas.append((hi, hd, laser, v, w, ev["resultado"]["exito_seguro"] is True, cov[0], cov[1], cov[2],
                      None if cov[3] is None else abs(cov[3])))
    return filas, sin_canal, laser_desconocido


class _Datos:
    def __init__(self, filas):
        self.filas = filas
        self.n = len(filas)
        self.todos = (1 << self.n) - 1
        self.exitos = sum(1 << i for i, f in enumerate(filas) if f[5])
        self.fallos = self.todos & ~self.exitos
        self.s = _pc(self.exitos)

    def candidatos(self, dim, valores, presupuesto=None):
        """Máscaras anidadas, de la más floja a la más apretada: un umbral por valor distinto (de los éxitos, o de todos los
        eventos). El láser empieza por «sin umbral» (deja pasar también los desconocidos). Con presupuesto, se para en el
        primer umbral que, por sí solo, deja fuera más éxitos que el presupuesto."""
        val, sentido = DIMENSIONES[dim]
        vs = [val(f) for f in self.filas]
        de = [x for x, f in zip(vs, self.filas) if x is not None and (f[5] or valores == "todos")]
        orden = sorted(set(de), reverse=(sentido == "max"))
        out = [self.todos] if dim == "laser" else []
        for u in orden:
            m = 0
            for i, x in enumerate(vs):
                if x is not None and (x >= u if sentido == "min" else x <= u):
                    m |= 1 << i
            if presupuesto is not None and self.s - _pc(m & self.exitos) > presupuesto:
                break
            out.append(m)
        return out


def _mejora(mejor, s, p):
    r = Fraction(s, p)
    if mejor is None or r > mejor[0] or (r == mejor[0] and p > mejor[1]):
        return (r, p, s)
    return mejor


def _con_presupuesto(D, dims, s_min):
    """Con auditoría y s_min ≥ MINIMO: umbrales en valores de éxitos, con el presupuesto de éxitos fuera."""
    M = [D.candidatos(d, "exitos", presupuesto=D.s - s_min) for d in dims]
    mejor, nodos, ult = None, [0], len(M) - 1

    def rec(k, P):
        nonlocal mejor
        for m in M[k]:
            Q = P & m
            s = _pc(Q & D.exitos)
            if s < s_min:
                break
            nodos[0] += 1
            if k == ult:
                mejor = _mejora(mejor, s, _pc(Q))
            else:
                rec(k + 1, Q)
    rec(0, D.todos)
    return mejor, nodos[0]


def _mayor_sin_fallos(D, dims):
    """El mayor número de éxitos de un conjunto SIN FALLOS de la familia (umbrales en valores de éxitos)."""
    M = [D.candidatos(d, "exitos") for d in dims]
    mejor, nodos, ult = 0, [0], len(M) - 1

    def rec(k, P):
        nonlocal mejor
        if k == ult - 1:                              # las dos últimas a la vez
            A, B = M[k], M[ult]
            jb = len(B)                               # el primer j de B sin fallos (len: ninguno)
            for m in A:
                Q = P & m
                s = _pc(Q & D.exitos)
                if s <= mejor:
                    break
                nodos[0] += 1
                if not Q & D.fallos:
                    mejor = s                         # lo más flojo de B no quita ningún éxito
                    break
                while jb > 0 and not (Q & D.fallos & B[jb - 1]):
                    jb -= 1
                if jb < len(B):
                    s2 = _pc(Q & D.exitos & B[jb])
                    if s2 > mejor:
                        mejor = s2
            return
        for m in M[k]:
            Q = P & m
            s = _pc(Q & D.exitos)
            if s <= mejor:
                break
            nodos[0] += 1
            if not Q & D.fallos:
                mejor = s
                break
            rec(k + 1, Q)
    if len(M) == 1:
        for m in M[0]:
            if not m & D.fallos:
                mejor = _pc(m & D.exitos)
                break
    else:
        rec(0, D.todos)
    return mejor, nodos[0]


def _exhaustiva(D, dims, s_min, minimo=MINIMO):
    """Todos los valores distintos: la mayor precisión con permitidos ≥ minimo y éxitos ≥ s_min (s_min = 0: sin auditoría)."""
    M = [D.candidatos(d, "todos") for d in dims]
    mejor, nodos, ult = None, [0], len(M) - 1

    def rec(k, P):
        nonlocal mejor
        for m in M[k]:
            Q = P & m
            p, s = _pc(Q), _pc(Q & D.exitos)
            if p < minimo or s < s_min or (mejor is not None and Fraction(s, minimo) < mejor[0]):
                break
            nodos[0] += 1
            if k == ult:
                mejor = _mejora(mejor, s, p)
            else:
                rec(k + 1, Q)
    rec(0, D.todos)
    return mejor, nodos[0]


def s_minimo(s, n, rho=E.RHO):
    """El menor número de éxitos permitidos con (s − éxitos permitidos) / n < ρ."""
    return next(k for k in range(s + 1) if Fraction(s - k, n) < rho)


def cota(filas, dims=FAMILIA, auditoria=True, minimo=MINIMO, rho=E.RHO):
    """→ ((precisión, permitidos, éxitos[, auditoría]) o None, cómo se buscó, nodos)."""
    D = _Datos(filas)
    if not D.n:
        return None, "sin_eventos", 0
    if auditoria:
        sm = s_minimo(D.s, D.n, rho)
        if sm >= minimo:
            b, nodos = _con_presupuesto(D, dims, sm)
            como = "presupuesto"
        else:
            b, nodos = _exhaustiva(D, dims, sm, minimo)
            como = "exhaustiva"
        if b is not None:
            b = b + (Fraction(D.s - b[2], D.n),)
        return b, como, nodos
    s_puro, nodos = _mayor_sin_fallos(D, dims)
    if s_puro >= minimo:
        return (Fraction(1), s_puro, s_puro), "sin_fallos", nodos
    b, n2 = _exhaustiva(D, dims, 0, minimo)
    return b, "exhaustiva", nodos + n2


def _json(b):
    if b is None:
        return None
    out = {"precision": round(float(b[0]), 4), "permitidos": b[1], "exitos": b[2]}
    if len(b) > 3:
        out["auditoria"] = round(float(b[3]), 4)
    return out


def suficiencia(eventos, clase="S1", theta=E.THETA):
    filas, sin_canal, laser_desconocido = filas_de(eventos, clase)
    con, como_con, n_con = cota(filas, FAMILIA, auditoria=True)
    sin, como_sin, n_sin = cota(filas, FAMILIA, auditoria=False)
    comun, como_comun, n_comun = cota(filas, SUBFAMILIA_COMUN, auditoria=True)
    try:
        from . import suficiencia_validez as SVV
    except ImportError:
        import suficiencia_validez as SVV
    val, info_val = SVV.cota_milp(filas, SVV.FAMILIA_CON_VALIDEZ, auditoria=True)
    out = {"clase": clase, "bajo": "v1", "eventos": len(eventos), "sin_canal": sin_canal,
           "laser_desconocido": laser_desconocido, "exitos": sum(f[5] for f in filas), "familia": dict(TEXTO_FAMILIA),
           "minimo_permitidos": MINIMO, "theta": round(float(theta), 4), "rho": round(float(E.RHO), 4),
           "mejor_con_auditoria": _json(con), "mejor_sin_auditoria": _json(sin), "umbral_comun_con_auditoria": _json(comun),
           "mejor_con_auditoria_con_validez": _json(val),
           "busqueda": {"con_auditoria": {"como": como_con, "nodos": n_con},
                        "sin_auditoria": {"como": como_sin, "nodos": n_sin},
                        "umbral_comun": {"como": como_comun, "nodos": n_comun},
                        "con_validez": info_val}}
    cota_puerta = max((b for b in (con, val) if b is not None), key=lambda b: b[0], default=None)
    out["basta_con_auditoria"] = cota_puerta is not None and cota_puerta[0] >= theta
    out["veredicto_con_auditoria"] = (
        "con la auditoría, v1 BASTARÍA: alguna calibración de la familia llega a θ₁ dejando fuera éxitos a una tasa < ρ"
        if out["basta_con_auditoria"] else
        "con la auditoría, v1 NO BASTA: ninguna calibración de la familia llega a θ₁ dejando fuera éxitos a una tasa < ρ")
    out["basta_sin_auditoria"] = sin is not None and sin[0] >= theta
    out["veredicto_sin_auditoria"] = (
        "sin la auditoría, una calibración que se abstiene llega a θ₁ (por eso la regla de admisión lleva la auditoría)"
        if out["basta_sin_auditoria"] else
        "ni sin la auditoría llega ninguna calibración de la familia a θ₁")
    return out


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print("uso: python3 -I suficiencia_v1.py EVENTOS_S1.jsonl")
        return 2
    with open(argv[0], encoding="utf-8") as f:
        eventos = [json.loads(l) for l in f if l.strip()]
    print(json.dumps(suficiencia(eventos), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
