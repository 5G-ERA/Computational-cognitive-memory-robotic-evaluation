#!/usr/bin/env python3
"""Connected Concept Map (fase 6, §11.1–§11.3 del protocolo de Renxi) · 25-nov-2026.

Del C2.5 CONGELADO saca el mapa de conceptos conectados y su selección de componentes. Sólo biblioteca estándar
(el Mac no tiene numpy). No llama a ningún modelo de lenguaje. No lee D4, humo, ni nada vetado.

  §11.1  evalúa C2.5 sobre la rejilla densa (d 0,40–1,20/0,02 m · l −0,20–0,20/0,01 m · θ −20–20/1°) y define los
         estados de alto éxito  H_τ = { z : f_C2.5(z) ≥ τ }  con τ = t*, EL MISMO umbral de la decisión de C2.5
         (docx Step 10.3 «f_C2.5(z) ≥ τ ⇒ cross» y Step 11.1 «H_τ = {z : f_C2.5(z) ≥ τ}»; ecuaciones 32 y 35 de
         ../ecuaciones/ECUACIONES.md). Regla R1_TAU_C25, por defecto desde el 25-nov (arreglo O-1 a).
         Alternativa DECLARADA para Renxi, no por defecto: R1_TSTAR_MAS_ECE, τ_ae = t* + ECE_D3 (la regla anterior,
         escrita cuando creíamos perdida la ecuación); se pide con --r1-alternativa-tstar-mas-ece.
         R2 (m_min = ⌈ln α / ln t*⌉) y R8 (empate en p̂ si la diferencia < ECE_D3) usan t* y la ECE, no τ_ae: con la regla
         por defecto t* = τ y no cambian; la ECE sigue haciendo falta para R8.
  §11.2  componentes conectados de H (6-vecindad) con centro, extensión, covarianza y direcciones principales,
         acoplamiento posición-rumbo, densidad de muestras de D2-A, distancia a la frontera del clasificador,
         observaciones de éxito y fracaso más cercanas, holgura y alcance
  §11.3  elegibilidad (6 criterios, reglas R2–R7) y orden lexicográfico con empates derivados (regla R8)

Contrato del C2.5 congelado (lo que este código espera; ver CCM_LISTO.md §3):
  modulo.py con  carga(ruta_congelado) -> objeto con
     .caracteristicas : lista de campos de la vista de política que usa
     .prob(filas)     : probabilidad CALIBRADA de éxito para cada fila (dict con esos campos)
     .umbral          : umbral de decisión t* elegido en D3 (§10.3)
     .calibracion_d3  : dict con 'ece' y 'n' (opcional: si falta, se calcula con --vista-d3)
     .sha256          : sha256 del fichero congelado (opcional: si falta, se calcula de la ruta)

  python3 ccm.py --c25 MOD.py --c25-congelado RUTA --vista-d2a vista_D2-A.jsonl [--vista-d3 vista_D3.jsonl]
                 (--holguras TABLA.json | --geometria-analitica PARAMS.json) --contexto contexto_fijo.json
                 --salida ccm.json [--sensibilidad]
"""
import argparse, hashlib, importlib.util, json, math, os, subprocess, sys
from collections import deque

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "comun"))
import categorias as CAT  # noqa: E402  tabla única de categorías (O-4); sólo biblioteca estándar

R1_TAU_C25 = "R1_TAU_C25"              # por defecto: H = {p ≥ τ}, τ = t* del C2.5 (docx Step 11.1)
R1_TSTAR_MAS_ECE = "R1_TSTAR_MAS_ECE"  # alternativa declarada para Renxi: τ_ae = t* + ECE_D3
REGLAS_R1 = (R1_TAU_C25, R1_TSTAR_MAS_ECE)


def clase_categoria(c):
    """segura / insegura / sistema según comun/categorias.py; None si es éxito o la categoría no es de §5.2."""
    try:
        return CAT.clase(c)
    except ValueError:
        return None

VETO = ("reserva", "held", "h_val", "h_conf", "sellad", "conf-sim", "f18_casos", "f22_confirmacion", "bloqueb",
        "sin_abrir", "etiquetas", "historia", "referencia", "humo", "d4_", "vista_d4", "/d4/", "/vistas/", "/datos/")
INF = float("inf")
EJES = ("d", "l", "t")
# §11.1, illustrative grid. Enteros en unidades de su paso para no acumular error de coma flotante.
REJILLA_DEFECTO = {"d": [0.40, 1.20, 0.02], "l": [-0.20, 0.20, 0.01], "t": [-20.0, 20.0, 1.0]}
# §7.1, illustrative sampling design: el paso del diseño define el «volumen de una celda de diseño» (R5).
PASO_DISENO_DEFECTO = {"d": 0.15, "l": 0.04, "t": 4.0}
POSE_VISTA = {"d": "est_d", "l": "est_l", "t": "est_theta"}
HOLGURAS_VISTA = ("left_clearance", "right_clearance")


def veta(ruta):
    r = os.path.abspath(ruta).lower()
    for v in VETO:
        if v in r:
            sys.exit("ccm.py: ruta vetada (%r contiene %r): no se lee ni se escribe nada de D4, humo ni reservado" % (ruta, v))


def ahora():
    return subprocess.run(["date", "+%Y-%m-%dT%H:%M:%S%z"], capture_output=True, text=True).stdout.strip()


def sha_fichero(ruta):
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def mediana(xs):
    xs = sorted(xs); n = len(xs)
    if n == 0:
        return None
    return xs[n // 2] if n % 2 else 0.5 * (xs[n // 2 - 1] + xs[n // 2])


def cuantil(xs, q):
    xs = sorted(xs)
    if not xs:
        return None
    pos = q * (len(xs) - 1); lo = int(math.floor(pos)); hi = min(lo + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (pos - lo)


# ---------------------------------------------------------------------------------------------------------------- rejilla
class Rejilla:
    def __init__(self, spec):
        self.spec = {e: list(spec[e]) for e in EJES}
        self.n, self.lo, self.paso, self.vals = [], [], [], []
        for e in EJES:
            lo, hi, st = spec[e]
            n = int(round((hi - lo) / st)) + 1
            self.n.append(n); self.lo.append(lo); self.paso.append(st)
            self.vals.append([round(lo + i * st, 6) for i in range(n)])
        self.nd, self.nl, self.nt = self.n
        self.N = self.nd * self.nl * self.nt

    def idx(self, i, j, k):
        return (i * self.nl + j) * self.nt + k

    def ijk(self, f):
        i, r = divmod(f, self.nl * self.nt); j, k = divmod(r, self.nt)
        return i, j, k

    def pose(self, f):
        i, j, k = self.ijk(f)
        return self.vals[0][i], self.vals[1][j], self.vals[2][k]

    def mas_cercano(self, d, l, t):
        """Índice del punto de rejilla más cercano; None si cae a más de medio paso fuera del rango."""
        out = []
        for a, x in enumerate((d, l, t)):
            u = (x - self.lo[a]) / self.paso[a]; i = int(math.floor(u + 0.5))
            if i < 0 or i >= self.n[a]:
                return None
            out.append(i)
        return self.idx(*out)

    def vecinos6(self, f):
        i, j, k = self.ijk(f)
        if i > 0: yield f - self.nl * self.nt
        if i < self.nd - 1: yield f + self.nl * self.nt
        if j > 0: yield f - self.nt
        if j < self.nl - 1: yield f + self.nt
        if k > 0: yield f - 1
        if k < self.nt - 1: yield f + 1

    def vecinos26(self, f):
        i, j, k = self.ijk(f)
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                for dk in (-1, 0, 1):
                    if di == dj == dk == 0:
                        continue
                    a, b, c = i + di, j + dj, k + dk
                    if 0 <= a < self.nd and 0 <= b < self.nl and 0 <= c < self.nt:
                        yield self.idx(a, b, c)

    def lineas(self, eje):
        """Índices planos de cada línea paralela al eje (para las pasadas separables)."""
        n = self.n; st = (self.nl * self.nt, self.nt, 1)
        otros = [a for a in range(3) if a != eje]
        for u in range(n[otros[0]]):
            for v in range(n[otros[1]]):
                base = u * st[otros[0]] + v * st[otros[1]]
                yield [base + w * st[eje] for w in range(n[eje])]


# ------------------------------------------------------------------------------------------- transformada de distancia
def _dt1(f, w):
    """Felzenszwalb-Huttenlocher 1D: g[q] = min_p (w(q-p))² + f[p]. Con un punto característica virtual (f=0) a cada
    lado de la línea: lo que cae fuera de la rejilla cuenta como NO alto éxito (conservador: el CCM no afirma nada fuera
    de la rejilla evaluada)."""
    n = len(f); F = [0.0] + list(f) + [0.0]; m = n + 2
    pos = [(q - 1) * w for q in range(m)]
    cand = [q for q in range(m) if F[q] < INF]
    v = [cand[0]]; z = [-INF, INF]
    for q in cand[1:]:
        while True:
            p = v[-1]
            s = ((F[q] + pos[q] ** 2) - (F[p] + pos[p] ** 2)) / (2.0 * (pos[q] - pos[p]))
            if s <= z[-2]:
                v.pop(); z.pop()
                if not v:
                    v.append(q); z = [-INF, INF]; break
                continue
            v.append(q); z[-1] = s; z.append(INF); break
    g = [0.0] * n; k = 0
    for q in range(1, m - 1):
        x = pos[q]
        while z[k + 1] < x:
            k += 1
        g[q - 1] = (x - pos[v[k]]) ** 2 + F[v[k]]
    return g


def distancia_a(rej, caracteristica, escala):
    """Distancia euclídea (en las unidades de `escala` por eje: paso/σ) de cada punto al punto característica más
    cercano (o al exterior de la rejilla). caracteristica: lista de bool."""
    D = [0.0 if c else INF for c in caracteristica]
    for eje in range(3):
        w = rej.paso[eje] / escala[eje]
        for L in rej.lineas(eje):
            g = _dt1([D[x] for x in L], w)
            for x, val in zip(L, g):
                D[x] = val
    return [math.sqrt(x) for x in D]


def erosiona_caja(rej, mascara, semi):
    """Erosión por una caja de semilados `semi` (en pasos de rejilla por eje); fuera de la rejilla = falso."""
    M = list(mascara)
    for eje in range(3):
        h = semi[eje]
        if h <= 0:
            continue
        for L in rej.lineas(eje):
            linea = [M[x] for x in L]; n = len(linea)
            for a, x in enumerate(L):
                M[x] = all(linea[b] for b in range(a - h, a + h + 1)) if a - h >= 0 and a + h < n else False
    return M


# ------------------------------------------------------------------------------------------------ componentes y alcance
def componentes(rej, mascara, vecinos):
    etiqueta = [-1] * rej.N; comps = []
    for f in range(rej.N):
        if not mascara[f] or etiqueta[f] >= 0:
            continue
        c = len(comps); etiqueta[f] = c; cola = deque([f]); celdas = []
        while cola:
            x = cola.popleft(); celdas.append(x)
            for y in vecinos(x):
                if mascara[y] and etiqueta[y] < 0:
                    etiqueta[y] = c; cola.append(y)
        comps.append(sorted(celdas))
    return comps, etiqueta


def alcance(rej, libre):
    """Pasos (6-vecindad) desde la cara de aproximación (d máxima de la rejilla) por poses libres. None = inalcanzable."""
    pasos = [None] * rej.N; cola = deque()
    i = rej.nd - 1
    for j in range(rej.nl):
        for k in range(rej.nt):
            f = rej.idx(i, j, k)
            if libre[f]:
                pasos[f] = 0; cola.append(f)
    while cola:
        x = cola.popleft()
        for y in rej.vecinos6(x):
            if libre[y] and pasos[y] is None:
                pasos[y] = pasos[x] + 1; cola.append(y)
    return pasos


# --------------------------------------------------------------------------------------------------------- estadística
def jacobi3(A):
    """Autovalores y autovectores (columnas) de una matriz simétrica 3×3. Orden decreciente."""
    a = [row[:] for row in A]; V = [[1.0 if i == j else 0.0 for j in range(3)] for i in range(3)]
    for _ in range(100):
        p, q, mx = 0, 1, abs(a[0][1])
        for (i, j) in ((0, 2), (1, 2)):
            if abs(a[i][j]) > mx:
                p, q, mx = i, j, abs(a[i][j])
        if mx < 1e-15:
            break
        th = 0.5 * math.atan2(2 * a[p][q], a[q][q] - a[p][p]); c, s = math.cos(th), math.sin(th)
        for k in range(3):
            akp, akq = a[k][p], a[k][q]; a[k][p] = c * akp - s * akq; a[k][q] = s * akp + c * akq
        for k in range(3):
            apk, aqk = a[p][k], a[q][k]; a[p][k] = c * apk - s * aqk; a[q][k] = s * apk + c * aqk
        for k in range(3):
            vkp, vkq = V[k][p], V[k][q]; V[k][p] = c * vkp - s * vkq; V[k][q] = s * vkp + c * vkq
    ev = [(a[i][i], [V[0][i], V[1][i], V[2][i]]) for i in range(3)]
    ev.sort(key=lambda x: -x[0])
    out = []
    for val, vec in ev:  # signo canónico: la componente de mayor módulo positiva (determinista)
        m = max(range(3), key=lambda i: abs(vec[i]))
        if vec[m] < 0:
            vec = [-x for x in vec]
        out.append((max(val, 0.0), vec))
    return out


def covarianza(P):
    n = len(P); m = [sum(p[a] for p in P) / n for a in range(3)]
    C = [[sum((p[a] - m[a]) * (p[b] - m[b]) for p in P) / max(n - 1, 1) for b in range(3)] for a in range(3)]
    return m, C


def _cola_binomial_ge(x, n, p):
    if x <= 0:
        return 1.0
    if p <= 0:
        return 0.0
    if p >= 1:
        return 1.0
    lp, lq = math.log(p), math.log1p(-p); tot = 0.0
    for k in range(x, n + 1):
        tot += math.exp(math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1) + k * lp + (n - k) * lq)
    return min(tot, 1.0)


def clopper_pearson(x, n, alfa=0.05):
    """Intervalo exacto bilateral (1-alfa) de una proporción binomial, por bisección."""
    if n == 0:
        return None, None
    def biseca(fn):
        lo, hi = 0.0, 1.0
        for _ in range(80):
            mid = 0.5 * (lo + hi)
            if fn(mid):
                hi = mid
            else:
                lo = mid
        return 0.5 * (lo + hi)
    inf_ = 0.0 if x == 0 else biseca(lambda p: _cola_binomial_ge(x, n, p) >= alfa / 2)
    sup_ = 1.0 if x == n else biseca(lambda p: 1.0 - _cola_binomial_ge(x + 1, n, p) <= alfa / 2)
    return inf_, sup_


def ece_masa_igual(p, y):
    """ECE con ⌊√n⌋ intervalos de igual masa (regla declarada en CCM_LISTO.md R1)."""
    n = len(p)
    if n == 0:
        return None, 0
    B = max(1, int(math.isqrt(n))); orden = sorted(range(n), key=lambda i: (p[i], i)); tot = 0.0
    for b in range(B):
        sel = orden[b * n // B:(b + 1) * n // B]
        if sel:
            tot += len(sel) / n * abs(sum(p[i] for i in sel) / len(sel) - sum(y[i] for i in sel) / len(sel))
    return tot, B


# ------------------------------------------------------------------------------------------------------------- entrada
def lee_vista(ruta):
    veta(ruta)
    filas = [json.loads(l) for l in open(ruta) if l.strip()]
    for r in filas:
        for c in ("id", "est_d", "est_l", "est_theta", "success_label"):
            if c not in r:
                sys.exit("vista %s: falta el campo %r (¿no es una vista de política?)" % (ruta, c))
    return filas


def carga_c25(modulo, ruta_congelado):
    veta(modulo); veta(ruta_congelado)
    nombre, _, fn = modulo.partition(":")
    spec = importlib.util.spec_from_file_location("c25_congelado", nombre)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    clf = getattr(m, fn or "carga")(ruta_congelado)
    for a in ("caracteristicas", "prob", "umbral"):
        if not hasattr(clf, a):
            sys.exit("C2.5 congelado sin %r: el CCM no inventa umbrales ni características (contrato en CCM_LISTO.md §3)" % a)
    if not (0.0 < float(clf.umbral) < 1.0):
        sys.exit("umbral de C2.5 fuera de (0,1): %r" % clf.umbral)
    return clf


class GeometriaTabla:
    """Holguras izquierda/derecha precalculadas sobre la MISMA rejilla (geometria_mapa.py, con el mapa de Nav2)."""
    def __init__(self, ruta, rej):
        veta(ruta); T = json.load(open(ruta))
        if T.get("rejilla") != rej.spec:
            sys.exit("tabla de holguras hecha para otra rejilla: %r ≠ %r" % (T.get("rejilla"), rej.spec))
        self.izq, self.der = T["izq"], T["der"]; self.origen = T.get("origen", ruta); self.sha = sha_fichero(ruta)

    def tabla(self, rej):
        return self.izq, self.der


class GeometriaAnalitica:
    """Sólo para pruebas sintéticas: marco de puerta como dos rectángulos (ver geometria.py)."""
    def __init__(self, ruta):
        veta(ruta)
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import geometria
        self.P = json.load(open(ruta)); self.g = geometria.Marco(**self.P["marco"]); self.origen = "analitica:" + ruta
        self.sha = sha_fichero(ruta)

    def tabla(self, rej):
        izq, der = [], []
        for f in range(rej.N):
            a, b = self.g.lados(*rej.pose(f)); izq.append(a); der.append(b)
        return izq, der


# -------------------------------------------------------------------------------------------------------------- núcleo
def construye(clf, vista_d2a, vista_d3, geom, contexto, rejilla_spec=None, paso_diseno=None, sensibilidad=False,
              meta=None, regla_r1=R1_TAU_C25):
    if regla_r1 not in REGLAS_R1:
        sys.exit("regla R1 desconocida: %r (admitidas %s)" % (regla_r1, REGLAS_R1))
    rej = Rejilla(rejilla_spec or REJILLA_DEFECTO); paso_diseno = paso_diseno or PASO_DISENO_DEFECTO
    feats = list(clf.caracteristicas)
    conocidos = set(POSE_VISTA.values()) | set(HOLGURAS_VISTA) | {"cov_xx", "cov_xy", "cov_yy", "cov_yawyaw",
                                                                   "approach_velocity", "angular_velocity"}
    raros = [c for c in feats if c not in conocidos]
    if raros:
        sys.exit("C2.5 usa campos que no están en la vista de política: %r" % raros)

    # --- R1: H_τ con el MISMO τ de la decisión de C2.5 (por defecto); la ECE de D3 hace falta igual para R8
    t_star = float(clf.umbral); cal = dict(getattr(clf, "calibracion_d3", None) or {})
    if cal.get("ece") is None:
        if not vista_d3:
            sys.exit("C2.5 no trae calibracion_d3['ece'] y no se dio --vista-d3: la ECE de D3 (R8, y τ_ae en la "
                     "alternativa R1) no se puede derivar")
        p3 = clf.prob(vista_d3); y3 = [1.0 if r["success_label"] else 0.0 for r in vista_d3]
        e, B = ece_masa_igual(p3, y3)
        cal = {"ece": e, "n": len(vista_d3), "intervalos": B, "origen": "calculado aquí sobre la vista de D3"}
    else:
        cal.setdefault("origen", "declarado por el C2.5 congelado")
    ece = float(cal["ece"])
    tau = t_star if regla_r1 == R1_TAU_C25 else t_star + ece

    # --- condición de referencia para lo que no es pose (mediana de D2-A) y σ de localización (R4)
    ref = {}
    for c in feats:
        if c in POSE_VISTA.values() or c in HOLGURAS_VISTA:
            continue
        ref[c] = mediana([r[c] for r in vista_d2a if r.get(c) is not None])
    med = {c: mediana([r[c] for r in vista_d2a if r.get(c) is not None]) for c in ("cov_xx", "cov_yy", "cov_yawyaw")}
    if any(v is None for v in med.values()):
        sys.exit("la vista de D2-A no trae covarianza de AMCL: σ de localización (R4) no se puede derivar")
    sig_bruta = {"d": math.sqrt(max(med["cov_yy"], 0.0)), "l": math.sqrt(max(med["cov_xx"], 0.0)),
                 "t": math.degrees(math.sqrt(max(med["cov_yawyaw"], 0.0)))}
    sig = {e: max(sig_bruta[e], rej.paso[a]) for a, e in enumerate(EJES)}  # suelo: la resolución de la rejilla
    escala = [sig[e] for e in EJES]
    r_margen = math.sqrt(contexto["chi2_3gl_095"])  # R4: radio de la elipsoide del 95 % en 3 g.l.

    # --- §11.1: evaluar la rejilla
    izq, der = geom.tabla(rej)
    filas = []
    for f in range(rej.N):
        d, l, t = rej.pose(f)
        fila = {"est_d": d, "est_l": l, "est_theta": t, "left_clearance": izq[f], "right_clearance": der[f]}
        fila.update(ref); filas.append({c: fila[c] for c in feats})
    p = [float(x) for x in clf.prob(filas)]
    if len(p) != rej.N or any(not (0.0 <= x <= 1.0) or x != x for x in p):
        sys.exit("C2.5 devolvió probabilidades inválidas sobre la rejilla")
    H = [x >= tau for x in p]
    # None en analiza_rc.Celdas.lados = ninguna celda ocupada a ≤ radio de ese lado: para la restricción cuenta como
    # holgura = radio (al clasificador se le pasa tal cual, como lo vio en la vista).
    radio = float(contexto.get("radio_holgura_m", 1.2))
    hol = [min(radio if a is None else a, radio if b is None else b) for a, b in zip(izq, der)]
    c_min = float(contexto["holgura_minima_m"])
    libre = [h >= c_min for h in hol]

    # --- distancia a la frontera del clasificador (en σ de localización), alcance
    dist_no_H = distancia_a(rej, [not h for h in H], escala)
    medio_paso = 0.5 * max(rej.paso[a] / escala[a] for a in range(3))
    margen = [max(0.0, dist_no_H[f] - medio_paso) if H[f] else 0.0 for f in range(rej.N)]  # R4, conservador
    pasos = alcance(rej, libre)

    # --- observaciones de D2-A en la rejilla
    obs = []
    for r in vista_d2a:
        g = rej.mas_cercano(r["est_d"], r["est_l"], r["est_theta"])
        obs.append({"id": r["id"], "d": r["est_d"], "l": r["est_l"], "t": r["est_theta"], "exito": bool(r["success_label"]),
                    "categoria": r.get("failure_category"), "g": g})
    env = {e: [min(o[e] for o in obs), max(o[e] for o in obs)] for e in EJES}
    en_env = [all(env[e][0] <= x <= env[e][1] for e, x in zip(EJES, rej.pose(f))) for f in range(rej.N)]  # R2b
    m_min = int(math.ceil(math.log(contexto["alfa"]) / math.log(t_star)))  # R2
    vol_diseno = 1
    for a, e in enumerate(EJES):
        vol_diseno *= paso_diseno[e] / rej.paso[a]
    n_min_celdas = int(math.ceil(vol_diseno - 1e-9))  # R5
    tol = contexto["tolerancia_alineacion"]
    semi_caja = [int(math.ceil(tol[e] / rej.paso[a] - 1e-9)) for a, e in enumerate(EJES)]  # R7

    comps, etiqueta = componentes(rej, H, rej.vecinos6)
    comps26, _ = componentes(rej, H, rej.vecinos26)

    def dist_sigma(a, b):
        return math.sqrt(sum(((a[k] - b[k]) / sig[k]) ** 2 for k in EJES))

    salida_comps = []
    for c, celdas in enumerate(comps):
        cid = "K%02d" % c; S = set(celdas)
        P = [rej.pose(f) for f in celdas]
        cen, C = covarianza(P)
        Cn = [[C[a][b] / (escala[a] * escala[b]) for b in range(3)] for a in range(3)]
        eig = jacobi3(Cn)
        dirs = []
        for val, vec in eig:
            fis = [vec[a] * escala[a] for a in range(3)]; nf = math.sqrt(sum(x * x for x in fis)) or 1.0
            proy = [sum(((q[a] - cen[a]) / escala[a]) * vec[a] for a in range(3)) for q in P]
            dirs.append({"autovalor_sigma2": val, "vector_sigma": vec, "vector_fisico_unitario": [x / nf for x in fis],
                         "semieje_sigma": [min(proy), max(proy)]})
        def corr(a, b):
            return C[a][b] / math.sqrt(C[a][a] * C[b][b]) if C[a][a] > 0 and C[b][b] > 0 else None
        # acoplamiento: rumbo central por cada lateral y su recta (mínimos cuadrados, pesos = nº de celdas)
        por_l = {}
        for (d, l, t) in P:
            por_l.setdefault(l, []).append(t)
        rumbo_por_l = [{"l": l, "theta_medio": sum(v) / len(v), "theta_min": min(v), "theta_max": max(v), "n": len(v)}
                       for l, v in sorted(por_l.items())]
        pendiente = C[1][2] / C[1][1] if C[1][1] > 0 else None
        pend_d = C[0][2] / C[0][0] if C[0][0] > 0 else None
        # fronteras por rumbo
        por_t = {}
        for (d, l, t) in P:
            por_t.setdefault(t, []).append((d, l))
        fronteras = [{"theta": t, "n": len(v), "d": [min(x[0] for x in v), max(x[0] for x in v)],
                      "l": [min(x[1] for x in v), max(x[1] for x in v)]} for t, v in sorted(por_t.items())]
        # subregión robusta (R4 + R3 + alcance)
        R_marg = [f for f in celdas if margen[f] >= r_margen]
        R_hol = [f for f in R_marg if libre[f]]
        hol_marg = [hol[f] for f in R_marg if hol[f] is not None]
        R_alc = [f for f in R_hol if pasos[f] is not None]
        R = [f for f in R_alc if en_env[f]]  # R2b: la parte robusta no sale de la envoltura de D2-A
        Rs = set(R)
        mR = [f in Rs for f in range(rej.N)]
        R_alin = [f for f, ok in enumerate(erosiona_caja(rej, mR, semi_caja)) if ok] if R else []
        def centro_robusto(conj):
            if not conj:
                return None
            best = max(conj, key=lambda f: (round(margen[f], 9), -dist_sigma(dict(zip(EJES, rej.pose(f))), dict(zip(EJES, cen))), -f))
            return best
        fc = centro_robusto(R)
        # soporte (R2) y artefacto (R5)
        dentro = [o for o in obs if o["g"] is not None and o["g"] in S]
        nx = sum(o["exito"] for o in dentro); nn = len(dentro)
        cp = clopper_pearson(nx, nn, contexto["alfa"]) if nn else (None, None)
        cats = {}
        for o in dentro:
            if not o["exito"]:
                cats[str(o["categoria"])] = cats.get(str(o["categoria"]), 0) + 1
        # observaciones más cercanas al centro robusto (o al centroide si no hay subregión robusta)
        ref_pose = dict(zip(EJES, rej.pose(fc))) if fc is not None else dict(zip(EJES, cen))
        def cercanas(exito):
            L = sorted((o for o in obs if o["exito"] == exito), key=lambda o: (dist_sigma(o, ref_pose), o["id"]))
            return [{"id": o["id"], "d": o["d"], "l": o["l"], "theta": o["t"], "categoria": o["categoria"],
                     "dist_sigma": dist_sigma(o, ref_pose)} for o in L[:contexto["k_vecinos"]]]
        dist_comp = distancia_a(rej, [f in S for f in range(rej.N)], escala)
        fr_dist = [(dist_comp[o["g"]], o) for o in obs if not o["exito"] and o["g"] is not None]
        fr_dist.sort(key=lambda x: (x[0], x[1]["id"]))
        fallo_mas_cercano = ({"id": fr_dist[0][1]["id"], "dist_sigma": fr_dist[0][0], "categoria": fr_dist[0][1]["categoria"],
                              "d": fr_dist[0][1]["d"], "l": fr_dist[0][1]["l"], "theta": fr_dist[0][1]["t"]}
                             if fr_dist else None)
        hol_c = [hol[f] for f in celdas if hol[f] is not None]
        hol_R = [hol[f] for f in R if hol[f] is not None]
        alc_c = [pasos[f] for f in celdas if pasos[f] is not None]
        pc = [p[f] for f in celdas]; pR = [p[f] for f in R]
        mc = [margen[f] for f in celdas]
        crit = {
            "soporte_adecuado": {"regla": "R2", "valor": {"n_obs": nn, "m_min": m_min, "celdas_robustas_en_envoltura_D2A": len(R),
                                                          "fraccion_componente_fuera_envoltura": sum(1 for f in celdas if not en_env[f]) / len(celdas)},
                                 "pasa": nn >= m_min and len(R) > 0},
            "alcanzable": {"regla": "R6", "valor": {"celdas_con_margen_holgura_y_alcance": len(R_alc)}, "pasa": len(R_alc) > 0},
            "holgura": {"regla": "R3", "valor": {"celdas_con_margen_y_holgura": len(R_hol), "c_min_m": c_min,
                                                 "max_holgura_con_margen_m": max(hol_marg) if hol_marg else None},
                        "pasa": len(R_hol) > 0},
            "no_artefacto": {"regla": "R5", "valor": {"n_celdas": len(celdas), "n_min_celdas": n_min_celdas, "exitos_dentro": nx},
                             "pasa": len(celdas) >= n_min_celdas and nx >= 1},
            "margen_suficiente": {"regla": "R4", "valor": {"margen_max_sigma": max(mc), "r_sigma": r_margen,
                                                           "celdas_con_margen": len(R_marg)}, "pasa": len(R_marg) > 0},
            "apto_alineacion": {"regla": "R7", "valor": {"semicaja_pasos": dict(zip(EJES, semi_caja)), "celdas": len(R_alin)},
                                "pasa": len(R_alin) > 0},
        }
        sens = None
        if sensibilidad:
            sens = {("r=%.4f" % rr): sum(1 for f in celdas if margen[f] >= rr) for rr in contexto["sensibilidad_r"]}
        salida_comps.append({
            "id": cid, "n_celdas": len(celdas),
            "volumen": {"m_m_grado": len(celdas) * rej.paso[0] * rej.paso[1] * rej.paso[2], "celdas_de_diseno": len(celdas) / vol_diseno},
            "centroide": dict(zip(("d", "l", "theta"), cen)),
            "centro_robusto": (dict(zip(("d", "l", "theta"), rej.pose(fc))) | {"margen_sigma": margen[fc], "p": p[fc]}) if fc is not None else None,
            "extension": {"d": [min(x[0] for x in P), max(x[0] for x in P)], "l": [min(x[1] for x in P), max(x[1] for x in P)],
                          "theta": [min(x[2] for x in P), max(x[2] for x in P)]},
            "fronteras_por_rumbo": fronteras,
            "covarianza_fisica": {"orden": ["d_m", "l_m", "theta_grados"], "matriz": C},
            "direcciones_principales": dirs,
            "acoplamiento": {"corr_l_theta": corr(1, 2), "corr_d_theta": corr(0, 2), "corr_d_l": corr(0, 1),
                             "pendiente_theta_sobre_l_grados_por_m": pendiente, "pendiente_theta_sobre_d_grados_por_m": pend_d,
                             "rumbo_por_lateral": rumbo_por_l},
            "prediccion": {"p_media": sum(pc) / len(pc), "p_min": min(pc), "p_max": max(pc),
                           "p_media_robusta": (sum(pR) / len(pR)) if pR else None},
            "distancia_frontera_clasificador": {"unidad": "sigma_localizacion", "max": max(mc), "media": sum(mc) / len(mc),
                                                "mediana": mediana(mc)},
            "soporte": {"n_obs": nn, "exitos": nx, "fracasos": nn - nx, "categorias_fallo": cats,
                        "fracasos_por_clase": {k: sum(1 for o in dentro if not o["exito"] and clase_categoria(o["categoria"]) == k)
                                               for k in ("segura", "insegura", "sistema")},
                        "densidad_por_celda_de_diseno": nn / (len(celdas) / vol_diseno),
                        "tasa_exito_obs": (nx / nn) if nn else None, "ic95_clopper_pearson": list(cp),
                        "fallos_dentro": sorted(o["id"] for o in dentro if not o["exito"])},
            "observaciones_cercanas": {"referencia": "centro_robusto" if fc is not None else "centroide",
                                       "exitos": cercanas(True), "fracasos": cercanas(False),
                                       "fallo_mas_cercano_al_componente": fallo_mas_cercano},
            "holgura": {"min_m": min(hol_c) if hol_c else None, "mediana_m": mediana(hol_c), "min_robusta_m": min(hol_R) if hol_R else None,
                        "fraccion_celdas_con_c_min": sum(1 for h in hol_c if h >= c_min) / len(celdas)},
            "alcance": {"fraccion_alcanzable": len(alc_c) / len(celdas),
                        "pasos_al_centro_robusto": pasos[fc] if fc is not None else None},
            "subregion_robusta": {"n_celdas": len(R), "n_celdas_alineables": len(R_alin),
                                  "mascara_rle": rle(R, rej.N)},
            "mascara_rle": rle(celdas, rej.N),
            "sensibilidad_margen": sens,
            "criterios": crit, "elegible": all(v["pasa"] for v in crit.values()),
        })

    # --- §11.3 / R8: orden lexicográfico con empates derivados
    tol_margen = min(rej.paso[a] / escala[a] for a in range(3))
    clave = [("margen", lambda c: c["centro_robusto"]["margen_sigma"], tol_margen, True),
             ("prediccion", lambda c: c["prediccion"]["p_media_robusta"], ece, True),
             ("alcance", lambda c: -c["alcance"]["pasos_al_centro_robusto"], 0, True),
             ("tamano", lambda c: c["subregion_robusta"]["n_celdas"], 0, True),
             ("eficiencia", lambda c: -c["centro_robusto"]["d"], 0, True)]
    elegibles = [c for c in salida_comps if c["elegible"]]; orden = []; traza = []
    resto = list(elegibles)
    while resto:
        cand = list(resto)
        for nombre, fn, t, _ in clave:
            mejor = max(fn(c) for c in cand)
            cand2 = [c for c in cand if fn(c) >= mejor - t - 1e-12]
            if len(cand2) < len(cand):
                traza.append({"ronda": len(orden) + 1, "criterio": nombre, "quedan": [c["id"] for c in cand2]})
            cand = cand2
            if len(cand) == 1:
                break
        gana = min(cand, key=lambda c: c["id"])  # último desempate: id (determinista, declarado)
        orden.append(gana["id"]); resto.remove(gana)

    return {
        "esquema": "ccm/1",
        "fecha": ahora(),
        "procedencia": (meta or {}) | {"codigo_sha256": sha_fichero(os.path.abspath(__file__)),
                                       "c25_sha256": getattr(clf, "sha256", None),
                                       "avisos_c25": getattr(clf, "avisos", None),
                                       "geometria": {"origen": geom.origen, "sha256": geom.sha},
                                       "n_d2a": len(vista_d2a), "n_d3": len(vista_d3 or []),
                                       "categorias": CAT.declaracion()},
        "rejilla": {"spec": rej.spec, "n": rej.n, "orden_indices": "plano = (i_d*n_l + i_l)*n_theta + i_theta"},
        "marco": "puerta: origen en el centro del umbral; d longitudinal (+ antes de la puerta), l lateral, theta respecto a la normal (grados)",
        "reglas": {
            "R1_alto_exito": {"regla": regla_r1, "t_estrella": t_star, "ece_d3": ece, "calibracion_d3": cal,
                              "tau_alto_exito": tau, "mismo_tau_que_la_decision_de_C25": tau == t_star,
                              "definicion": ("H_tau = {z : f_C2.5(z) >= tau}, tau = umbral de decisión de C2.5 (docx Step 11.1)"
                                             if regla_r1 == R1_TAU_C25 else
                                             "ALTERNATIVA para Renxi: tau_ae = t* + ECE_D3 (no es la del docx)"),
                              "n_celdas_H": sum(H), "fraccion_H": sum(H) / rej.N},
            "R2_soporte": {"alfa": contexto["alfa"], "m_min": m_min, "envoltura_D2A": env},
            "R3_holgura": {"c_min_m": c_min},
            "R4_margen": {"sigma_bruta": sig_bruta, "sigma_usada": sig, "chi2_3gl_095": contexto["chi2_3gl_095"],
                          "r_sigma": r_margen, "medio_paso_restado_sigma": medio_paso},
            "R5_artefacto": {"paso_diseno": paso_diseno, "n_min_celdas": n_min_celdas},
            "R6_alcance": {"cara_aproximacion_d": rej.vals[0][-1], "vecindad": 6},
            "R7_alineacion": {"tolerancia": tol, "semicaja_pasos": dict(zip(EJES, semi_caja))},
            "R8_orden": {"tol_margen_sigma": tol_margen, "tol_prediccion": ece},
        },
        "condicion_referencia": ref,
        "componentes_6vecindad": len(comps), "componentes_26vecindad": len(comps26),
        "componentes": salida_comps,
        "seleccion": {"elegibles": [c["id"] for c in elegibles], "orden": orden, "elegido": orden[0] if orden else None,
                      "traza": traza,
                      "motivo": ("ningún componente cumple los seis criterios de §11.3: no hay región para C3 (no se relaja nada)"
                                 if not orden else "primero en el orden lexicográfico R8")},
        "contexto_fijo": contexto.get("para_c3", {}),
    }


def rle(celdas, N):
    """Tramos [inicio, largo] de índices planos consecutivos."""
    out = []
    for f in sorted(celdas):
        if out and out[-1][0] + out[-1][1] == f:
            out[-1][1] += 1
        else:
            out.append([f, 1])
    return out


def dentro_ccm(ccm, comp_id, d, l, t, robusta=False):
    """¿Cae la pose en el componente (o en su subregión robusta)? Para validar en §11.6 la «ausencia de expansión»."""
    rej = Rejilla(ccm["rejilla"]["spec"]); f = rej.mas_cercano(d, l, t)
    if f is None:
        return False
    c = next(c for c in ccm["componentes"] if c["id"] == comp_id)
    tramos = c["subregion_robusta"]["mascara_rle"] if robusta else c["mascara_rle"]
    return any(a <= f < a + n for a, n in tramos)


# ---------------------------------------------------------------------------------------------------- validar esquema
def valida(obj, esq, ruta="$"):
    """Validador mínimo de JSON Schema (type, required, properties, additionalProperties, items, enum, minimum,
    maximum, minItems, maxItems, anyOf). Devuelve la lista de errores."""
    err = []
    tipos = {"object": dict, "array": list, "string": str, "boolean": bool, "null": type(None)}
    if "anyOf" in esq:
        if all(valida(obj, s, ruta) for s in esq["anyOf"]):
            err.append("%s: no casa con ninguna alternativa" % ruta)
        return err
    t = esq.get("type")
    if t:
        ts = t if isinstance(t, list) else [t]
        ok = False
        for x in ts:
            if x == "number":
                ok |= isinstance(obj, (int, float)) and not isinstance(obj, bool)
            elif x == "integer":
                ok |= isinstance(obj, int) and not isinstance(obj, bool)
            else:
                ok |= isinstance(obj, tipos[x])
        if not ok:
            return ["%s: tipo %s, se esperaba %s" % (ruta, type(obj).__name__, t)]
    if "enum" in esq and obj not in esq["enum"]:
        err.append("%s: %r fuera de %r" % (ruta, obj, esq["enum"]))
    if isinstance(obj, (int, float)) and not isinstance(obj, bool):
        if "minimum" in esq and obj < esq["minimum"]:
            err.append("%s: %r < %r" % (ruta, obj, esq["minimum"]))
        if "maximum" in esq and obj > esq["maximum"]:
            err.append("%s: %r > %r" % (ruta, obj, esq["maximum"]))
    if isinstance(obj, dict):
        for r in esq.get("required", []):
            if r not in obj:
                err.append("%s: falta %r" % (ruta, r))
        props = esq.get("properties", {})
        for k, v in obj.items():
            if k in props:
                err += valida(v, props[k], ruta + "." + k)
            elif esq.get("additionalProperties") is False:
                err.append("%s: clave no declarada %r" % (ruta, k))
    if isinstance(obj, list):
        if "minItems" in esq and len(obj) < esq["minItems"]:
            err.append("%s: menos de %d elementos" % (ruta, esq["minItems"]))
        if "maxItems" in esq and len(obj) > esq["maxItems"]:
            err.append("%s: más de %d elementos" % (ruta, esq["maxItems"]))
        if "items" in esq:
            for i, x in enumerate(obj):
                err += valida(x, esq["items"], "%s[%d]" % (ruta, i))
    return err


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--c25", required=True, help="modulo.py[:funcion] del C2.5 congelado")
    ap.add_argument("--c25-congelado", required=True)
    ap.add_argument("--vista-d2a", required=True)
    ap.add_argument("--vista-d3")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--holguras", help="tabla de holguras sobre la rejilla (geometria_mapa.py)")
    g.add_argument("--geometria-analitica", help="SÓLO pruebas sintéticas")
    ap.add_argument("--contexto", required=True)
    ap.add_argument("--salida", required=True)
    ap.add_argument("--sensibilidad", action="store_true")
    ap.add_argument("--r1-alternativa-tstar-mas-ece", action="store_true",
                    help="SÓLO si Renxi lo pide: τ_ae = t* + ECE_D3 en vez del τ de C2.5 (docx Step 11.1)")
    a = ap.parse_args()
    for x in (a.c25, a.c25_congelado, a.vista_d2a, a.vista_d3 or "", a.salida, a.contexto):
        if x:
            veta(x)
    if "d2-a" not in os.path.basename(a.vista_d2a).lower() and "d2a" not in os.path.basename(a.vista_d2a).lower():
        sys.exit("--vista-d2a debe ser la vista de D2-A (el CCM se construye con D2-A, §23)")
    if a.vista_d3 and "d3" not in os.path.basename(a.vista_d3).lower():
        sys.exit("--vista-d3 debe ser la vista de D3")
    clf = carga_c25(a.c25, a.c25_congelado)
    if not getattr(clf, "sha256", None):
        clf.sha256 = sha_fichero(a.c25_congelado)
    d2a = lee_vista(a.vista_d2a); d3 = lee_vista(a.vista_d3) if a.vista_d3 else None
    ctx = json.load(open(a.contexto))
    rej = Rejilla(ctx.get("rejilla", REJILLA_DEFECTO))
    geom = GeometriaTabla(a.holguras, rej) if a.holguras else GeometriaAnalitica(a.geometria_analitica)
    meta = {"vista_d2a_sha256": sha_fichero(a.vista_d2a), "vista_d3_sha256": sha_fichero(a.vista_d3) if a.vista_d3 else None,
            "contexto_sha256": sha_fichero(a.contexto)}
    out = construye(clf, d2a, d3, geom, ctx, ctx.get("rejilla"), ctx.get("paso_diseno"), a.sensibilidad, meta,
                    regla_r1=R1_TSTAR_MAS_ECE if a.r1_alternativa_tstar_mas_ece else R1_TAU_C25)
    esq = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ccm_esquema.json")))
    errs = valida(out, esq)
    if errs:
        sys.exit("el CCM no cumple su esquema:\n  " + "\n  ".join(errs[:20]))
    with open(a.salida, "w") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(json.dumps({"salida": a.salida, "sha256": sha_fichero(a.salida), "componentes": out["componentes_6vecindad"],
                      "elegibles": out["seleccion"]["elegibles"], "elegido": out["seleccion"]["elegido"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
