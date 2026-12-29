#!/usr/bin/env python3
"""Recuento ciego e independiente de la prueba de 30 arranques (B1 / C2 / C3).

Escrito desde cero el 2026-12-15. Lee SOLO:
  - analisis/clasificacion_r3.jsonl : condicion, politica, clase, registro, registro_sha256
  - analisis/salidas_ronda3/travesias/registros/<registro> : events[].kind y result
  - analisis/salidas_ronda3/ensayos.jsonl : condicion.id, politica, intento,
        episodio.decisiones[].accion   (nada mas: el resto esta sellado)

No imprime ningun otro campo. Los codigos de accion se validan como codigos
cortos (^[A-Za-z_]{1,24}$); lo que no lo sea se sustituye por un marcador sin
su contenido.

Regla (declarada antes de la corrida):
  - fuera filas clase == "sistema"; debe quedar una fila por (arranque, politica)
  - "no cruza" -> sin intento; si no, intento; cruzo si hay evento
    kind == "door_crossed_geom" o result == "reached"
  - posible = B1 cruzo desde ese arranque
  - para C3 y C2: exito = cruzo; fallo = intento sin cruzar, o sin intento con
    arranque posible (o sin fila de B1); no cuenta = sin intento y no posible
  - cota inferior Clopper-Pearson unilateral 0.05 por biseccion propia sobre la
    cola binomial exacta; PASA si cota >= 0.85
"""
import hashlib
import json
import math
import os
import re
import sys
import unicodedata
from collections import Counter, defaultdict

BASE = ("/Users/adrianlendinezibanez/Documents/_agentes/"
        "exp2-g1sim-prueba30-2026-12-15/resultados_p30_20261215/analisis/")
CLAS = os.path.join(BASE, "clasificacion_r3.jsonl")
REGDIR = os.path.join(BASE, "salidas_ronda3", "travesias", "registros")
ENS = os.path.join(BASE, "salidas_ronda3", "ensayos.jsonl")
OUTDIR = ("/Users/adrianlendinezibanez/Documents/_agentes/"
          "exp2-g1sim-prueba30-2026-12-15/resultados_p30_20261215/recuento_ciego")
OUT = os.path.join(OUTDIR, "salida_recuento.json")

POLITICAS = ("B1", "C2", "C3")
CLASES = ("éxito seguro", "cruza y falla", "no cruza", "sistema")
ALPHA = 0.05
UMBRAL = 0.85
CODIGO = re.compile(r"^[A-Za-z_]{1,24}$")

S_CRUZO = "crossed"
S_INTENTO = "attempted, not crossed"
S_SIN = "no attempt"
S_FALTA = "no scoring row"

avisos = []  # anything the rule does not cover / inconsistencies


def nfc(x):
    return unicodedata.normalize("NFC", x) if isinstance(x, str) else x


def sha256_de(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


# ---------------------------------------------------------------- binomial
def cola_superior(n, s, p):
    """P[Binomial(n, p) >= s], sumada exactamente termino a termino."""
    if s <= 0:
        return 1.0
    if s > n:
        return 0.0
    if p <= 0.0:
        return 0.0
    if p >= 1.0:
        return 1.0
    total = 0.0
    lp, lq = math.log(p), math.log1p(-p)
    for k in range(s, n + 1):
        total += math.exp(math.log(math.comb(n, k)) + k * lp + (n - k) * lq)
    return min(total, 1.0)


def cota_cp(s, n, alpha=ALPHA):
    """p tal que P[Bin(n,p) >= s] = alpha (biseccion; cola creciente en p)."""
    if n == 0:
        return None
    if s == 0:
        return 0.0
    lo, hi = 0.0, 1.0
    for _ in range(200):
        mid = (lo + hi) / 2.0
        if cola_superior(n, s, mid) < alpha:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


# ---------------------------------------------------------- clasificacion
filas = []
lineas_sin_politica = 0
lineas_ilegibles = 0
lineas_vacias = 0
with open(CLAS, encoding="utf-8") as f:
    for nlin, linea in enumerate(f, 1):
        t = linea.strip()
        if not t:
            lineas_vacias += 1
            continue
        try:
            o = json.loads(t)
        except ValueError:
            lineas_ilegibles += 1
            avisos.append("clasificacion: linea %d no es JSON" % nlin)
            continue
        if not isinstance(o, dict) or "politica" not in o:
            lineas_sin_politica += 1
            continue
        cond = o.get("condicion")
        if isinstance(cond, dict):
            cond = cond.get("id")
            avisos.append("clasificacion: linea %d trae condicion como objeto" % nlin)
        filas.append({
            "linea": nlin,
            "condicion": nfc(cond),
            "politica": nfc(o.get("politica")),
            "clase": nfc(o.get("clase")),
            "registro": o.get("registro"),
            "registro_sha256": o.get("registro_sha256"),
        })

for r in filas:
    if r["politica"] not in POLITICAS:
        avisos.append("clasificacion: linea %d politica fuera de B1/C2/C3: %r"
                      % (r["linea"], r["politica"]))
    if r["clase"] not in CLASES:
        avisos.append("clasificacion: linea %d clase no prevista por la regla: %r"
                      % (r["linea"], r["clase"]))
    if not isinstance(r["condicion"], str) or not re.match(r"^C\d+$", r["condicion"] or ""):
        avisos.append("clasificacion: linea %d condicion con forma inesperada: %r"
                      % (r["linea"], r["condicion"]))

# ------------------------------------------------------------- registros
regdir_real = os.path.realpath(REGDIR)
registros_info = {}
sha_mal = []
sin_registro = []
registro_ausente = []
registros_referidos = Counter()
for r in filas:
    reg = r["registro"]
    r["cruza_registro"] = None
    r["kinds"] = None
    r["result"] = None
    if not reg:
        sin_registro.append((r["condicion"], r["politica"], r["clase"], r["linea"]))
        continue
    registros_referidos[reg] += 1
    ruta = os.path.realpath(os.path.join(REGDIR, reg))
    if not ruta.startswith(regdir_real + os.sep):
        # try the bare file name inside the records folder
        ruta = os.path.realpath(os.path.join(REGDIR, os.path.basename(reg)))
        avisos.append("registro con ruta, no nombre: linea %d" % r["linea"])
    if not os.path.isfile(ruta):
        registro_ausente.append((r["condicion"], r["politica"], reg))
        continue
    sha = sha256_de(ruta)
    r["sha_ok"] = (sha == (r["registro_sha256"] or "").lower())
    if not r["sha_ok"]:
        sha_mal.append({"condicion": r["condicion"], "politica": r["politica"],
                        "registro": reg, "linea": r["linea"]})
    with open(ruta, encoding="utf-8") as f:
        d = json.load(f)
    ev = d.get("events") if isinstance(d, dict) else None
    if not isinstance(ev, list):
        avisos.append("registro %s: 'events' no es una lista" % reg)
        ev = []
    kinds = [e.get("kind") if isinstance(e, dict) else None for e in ev]
    res = d.get("result") if isinstance(d, dict) else None
    r["kinds"] = kinds
    r["result"] = res
    geo = "door_crossed_geom" in kinds
    r["geom"] = geo
    r["reached"] = (res == "reached")
    r["cruza_registro"] = bool(geo or res == "reached")

repetidos = {k: v for k, v in registros_referidos.items() if v > 1}
if repetidos:
    avisos.append("registros referidos por mas de una fila: %d" % len(repetidos))
ficheros_carpeta = sorted(os.listdir(REGDIR))
no_referidos = [x for x in ficheros_carpeta if x not in registros_referidos]

# ------------------------------------------------------------ filas que puntuan
excluidas_sistema = [(r["condicion"], r["politica"], r["linea"]) for r in filas
                     if r["clase"] == "sistema"]
por_par = defaultdict(list)
for r in filas:
    if r["clase"] != "sistema":
        por_par[(r["condicion"], r["politica"])].append(r)
arranques = sorted({r["condicion"] for r in filas},
                   key=lambda c: (int(c[1:]) if isinstance(c, str) and c[1:].isdigit() else 10**9, str(c)))
pares_mal = []
for c in arranques:
    for p in POLITICAS:
        n = len(por_par.get((c, p), []))
        if n != 1:
            pares_mal.append({"condicion": c, "politica": p, "filas_que_puntuan": n})

estado = {}  # (c, p) -> state
for c in arranques:
    for p in POLITICAS:
        lst = por_par.get((c, p), [])
        if len(lst) != 1:
            estado[(c, p)] = S_FALTA if not lst else "AMBIGUO(%d filas)" % len(lst)
            continue
        r = lst[0]
        if r["clase"] == "no cruza":
            estado[(c, p)] = S_SIN
        else:
            if r["cruza_registro"] is None:
                estado[(c, p)] = "SIN REGISTRO"
                avisos.append("fila que puntua sin registro legible: %s %s" % (c, p))
            else:
                estado[(c, p)] = S_CRUZO if r["cruza_registro"] else S_INTENTO

# ---------------------------------------------------------------- ensayos
ensayos = defaultdict(list)  # (c, p) -> [(intento, [acciones], nlin)]
ens_lineas = 0
ens_problemas = Counter()
acciones_raras = 0
with open(ENS, encoding="utf-8") as f:
    for nlin, linea in enumerate(f, 1):
        t = linea.strip()
        if not t:
            continue
        ens_lineas += 1
        try:
            o = json.loads(t)
        except ValueError:
            ens_problemas["linea no JSON"] += 1
            continue
        try:
            cid = o["condicion"]["id"]
        except (KeyError, TypeError):
            ens_problemas["sin condicion.id"] += 1
            continue
        pol = o.get("politica")
        intento = o.get("intento")
        acc = []
        try:
            dec = o["episodio"]["decisiones"]
            if not isinstance(dec, list):
                raise TypeError
            for d in dec:
                a = d.get("accion") if isinstance(d, dict) else None
                if isinstance(a, str) and CODIGO.match(a):
                    acc.append(a)
                else:
                    acciones_raras += 1
                    acc.append("<accion no codigo>" if a is not None else "<sin accion>")
        except (KeyError, TypeError):
            ens_problemas["sin episodio.decisiones"] += 1
            acc = None
        del o  # nothing else of the trial is kept
        ensayos[(nfc(cid), nfc(pol))].append((intento, acc, nlin))

if ens_problemas:
    avisos.append("ensayos: problemas de forma %s" % dict(ens_problemas))
if acciones_raras:
    avisos.append("ensayos: %d acciones que no son codigos cortos (no se muestran)" % acciones_raras)

ensayo_puntua = {}
ensayos_por_par = {}
for c in arranques:
    for p in POLITICAS:
        lst = ensayos.get((c, p), [])
        ensayos_por_par["%s|%s" % (c, p)] = len(lst)
        if not lst:
            ensayo_puntua[(c, p)] = None
            avisos.append("ensayos: ningun ensayo para %s %s" % (c, p))
            continue
        ints = [x[0] for x in lst]
        if not all(isinstance(i, int) for i in ints):
            avisos.append("ensayos: intento no entero en %s %s" % (c, p))
        maxi = max(ints, key=lambda i: (i if isinstance(i, (int, float)) else -1))
        top = [x for x in lst if x[0] == maxi]
        if len(top) > 1:
            avisos.append("ensayos: %d ensayos empatados en el intento mas alto (%r) para %s %s"
                          % (len(top), maxi, c, p))
        ensayo_puntua[(c, p)] = {"intento": maxi, "acciones": top[-1][1],
                                 "n_ensayos": len(lst)}
extra_pares = sorted({k for k in ensayos if k[0] not in arranques or k[1] not in POLITICAS},
                     key=str)
if extra_pares:
    avisos.append("ensayos: pares fuera de la clasificacion: %s" % extra_pares)


def secuencia(c, p):
    e = ensayo_puntua.get((c, p))
    if not e or e["acciones"] is None:
        return None
    return ">".join(e["acciones"]) if e["acciones"] else "(vacia)"


# ---------------------------------------------------- consistencia cruzada
# number of trials per pair vs number of classification rows per pair
filas_por_par_total = Counter((r["condicion"], r["politica"]) for r in filas)
desajuste_n = []
for c in arranques:
    for p in POLITICAS:
        nf = filas_por_par_total.get((c, p), 0)
        ne = len(ensayos.get((c, p), []))
        if nf != ne:
            desajuste_n.append({"condicion": c, "politica": p, "filas_clasificacion": nf,
                                "ensayos": ne})

# clase vs computed crossing, per policy (scoring rows only)
cruce_clase = {p: Counter() for p in POLITICAS}
cruce_cross = {p: Counter() for p in POLITICAS}
incoherencias = []
for c in arranques:
    for p in POLITICAS:
        lst = por_par.get((c, p), [])
        if len(lst) != 1:
            continue
        r = lst[0]
        geo = r.get("geom")
        rea = r.get("reached")
        clave = "%s | geom=%s reached=%s" % (r["clase"], geo, rea)
        cruce_clase[p][clave] += 1
        seq = secuencia(c, p) or ""
        tiene_cross = "Cross" in seq.split(">")
        cruce_cross[p]["%s | accion Cross=%s" % (estado[(c, p)], tiene_cross)] += 1
        if r["clase"] == "no cruza" and r["cruza_registro"]:
            incoherencias.append("%s %s: clase 'no cruza' pero el registro marca cruce" % (c, p))
        if r["clase"] == "éxito seguro" and r["cruza_registro"] is False:
            incoherencias.append("%s %s: clase 'éxito seguro' pero el registro no marca cruce" % (c, p))
        if r["clase"] == "cruza y falla" and r["cruza_registro"] is False:
            incoherencias.append("%s %s: clase 'cruza y falla' y el registro no marca cruce" % (c, p))
        if r["clase"] == "no cruza" and tiene_cross:
            incoherencias.append("%s %s: clase 'no cruza' pero la secuencia lleva Cross" % (c, p))
        if r["clase"] != "no cruza" and not tiene_cross:
            incoherencias.append("%s %s: intento segun la clase pero la secuencia no lleva Cross" % (c, p))
        if geo != rea and r["cruza_registro"] is not None:
            incoherencias.append("%s %s: geom=%s y reached=%s no coinciden" % (c, p, geo, rea))

resultados_distintos = Counter(str(r.get("result")) for r in filas if r.get("kinds") is not None)

# ------------------------------------------------------------- recuento
por_politica = {}
for p in POLITICAS:
    cnt = Counter(estado[(c, p)] for c in arranques)
    por_politica[p] = {
        "crossed": cnt.get(S_CRUZO, 0),
        "attempted": cnt.get(S_CRUZO, 0) + cnt.get(S_INTENTO, 0),
        "attempted_not_crossed": cnt.get(S_INTENTO, 0),
        "no_attempt": cnt.get(S_SIN, 0),
        "otros": {k: v for k, v in cnt.items() if k not in (S_CRUZO, S_INTENTO, S_SIN)},
    }

posible = {c: estado[(c, "B1")] == S_CRUZO for c in arranques}
b1_falta = {c: estado[(c, "B1")] not in (S_CRUZO, S_INTENTO, S_SIN) for c in arranques}

prueba = {}
for p in ("C3", "C2"):
    exitos, fallos, no_cuenta, otros = [], [], [], []
    for c in arranques:
        st = estado[(c, p)]
        if st == S_CRUZO:
            exitos.append(c)
        elif st == S_INTENTO:
            fallos.append(c)
        elif st == S_SIN:
            if b1_falta[c] or posible[c]:
                fallos.append(c)
            else:
                no_cuenta.append(c)
        else:
            otros.append(c)
    s, n = len(exitos), len(exitos) + len(fallos)
    cota = cota_cp(s, n)
    prueba[p] = {
        "successes": s,
        "failures": len(fallos),
        "counted": n,
        "not_counted": len(no_cuenta),
        "fuera_de_la_regla": otros,
        "bound": cota,
        "bound_4d": None if cota is None else round(cota, 4),
        "check_tail_at_bound": None if cota is None else cola_superior(n, s, cota),
        "check_closed_form_if_all_success": (ALPHA ** (1.0 / n)) if (n and s == n) else None,
        "PASS": (cota is not None and cota >= UMBRAL),
        "success_starts": exitos,
        "not_counted_starts": no_cuenta,
        "failures_detail": [{
            "start": c,
            "state": estado[(c, p)],
            "B1_state": estado[(c, "B1")],
            "scoring_trial_intento": (ensayo_puntua.get((c, p)) or {}).get("intento"),
            "actions": secuencia(c, p),
        } for c in fallos],
    }

# C3 vs C2 by start
tabla = {"both crossed": [], "only C3": [], "only C2": [], "neither": []}
for c in arranques:
    a = estado[(c, "C3")] == S_CRUZO
    b = estado[(c, "C2")] == S_CRUZO
    k = "both crossed" if (a and b) else "only C3" if a else "only C2" if b else "neither"
    tabla[k].append(c)

secuencias = {}
for p in POLITICAS:
    cnt = Counter(secuencia(c, p) for c in arranques)
    secuencias[p] = dict(sorted(cnt.items(), key=lambda kv: (-kv[1], str(kv[0]))))

por_arranque = []
for c in arranques:
    por_arranque.append({
        "start": c,
        "B1": estado[(c, "B1")], "C2": estado[(c, "C2")], "C3": estado[(c, "C3")],
        "seq_B1": secuencia(c, "B1"), "seq_C2": secuencia(c, "C2"), "seq_C3": secuencia(c, "C3"),
    })

salida = {
    "fecha": "2026-12-15",
    "metodo_cota": "biseccion propia (200 pasos) sobre la cola binomial exacta P[Bin(n,p)>=s]; sin scipy",
    "entrada": {
        "lineas_con_politica": len(filas),
        "lineas_sin_politica_saltadas": lineas_sin_politica,
        "lineas_ilegibles": lineas_ilegibles,
        "excluidas_sistema": [{"condicion": c, "politica": p, "linea": l} for c, p, l in excluidas_sistema],
        "arranques_distintos": len(arranques),
        "arranques": arranques,
        "pares_sin_exactamente_una_fila_que_puntua": pares_mal,
        "registros_sha256_distinto": sha_mal,
        "registros_comprobados": sum(1 for r in filas if "sha_ok" in r),
        "filas_sin_registro": [list(x) for x in sin_registro],
        "registros_ausentes": [list(x) for x in registro_ausente],
        "ficheros_en_carpeta_registros": len(ficheros_carpeta),
        "ficheros_no_referidos": len(no_referidos),
        "valores_result": dict(resultados_distintos),
        "ensayos_lineas": ens_lineas,
        "ensayos_por_par": ensayos_por_par,
        "desajuste_filas_vs_ensayos": desajuste_n,
    },
    "por_politica": por_politica,
    "prueba": prueba,
    "C3_vs_C2": {k: {"n": len(v), "starts": v} for k, v in tabla.items()},
    "secuencias_accion": secuencias,
    "clase_vs_registro": {p: dict(v) for p, v in cruce_clase.items()},
    "estado_vs_Cross": {p: dict(v) for p, v in cruce_cross.items()},
    "incoherencias": incoherencias,
    "avisos": avisos,
    "por_arranque": por_arranque,
}

os.makedirs(OUTDIR, exist_ok=True)
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(salida, f, ensure_ascii=False, indent=2)
json.dump(salida, sys.stdout, ensure_ascii=False, indent=1)
print()
