#!/usr/bin/env python3
"""O-2 · puente prompt → salida → validador → consenso → runtime → decisión, con datos SINTÉTICOS · 25-nov-2026.

Cadena entera con las herramientas de verdad y sin modelo:
  llm/pruebas/sintetico.py (vista y mapa inventados, «respuestas del modelo» inventadas)
  → corre_llm.py prepara-c2 / prepara-c3 → llama --modo seco → valida → consenso   (los ficheros politica_consenso_C*.json)
  → runtime/rt/carga.py → PoliticaLLM.decide(estado, ctx)                          (lo que hará el robot)
y se compara con un INTÉRPRETE DE REFERENCIA escrito aquí a partir del TEXTO de los prompts (reglas 1–3 / 1–4 y el
párrafo del consenso), sin usar las clases de consenso de llm_comun: si el código hace otra cosa que lo que el prompt
promete, falla. Para que el intérprete no se quede atrás si alguien cambia el prompt, el sha256 del párrafo de
semántica de cada prompt está fijado aquí: si cambia, la prueba falla hasta que se revise el intérprete.

Nada de la recogida: ni datos, ni vistas, ni D4. Corre en el Mac:
  cd runtime && nice -n 15 /usr/bin/python3 -B pruebas/prueba_puente.py
RONDA 15: en el Mac no corre (ningún python con numpy y PIL); se corre en gpuedge con PUENTE_NAV = el mismo mapa (por su sha).
"""
import hashlib, json, math, os, random, shutil, subprocess, sys, time
from collections import deque

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, R)
from rt import geometria as G, politicas as PO, supervisor as S, carga as CA, config as CF  # noqa: E402

LLM = PO.LLM_DIR
BASE = os.path.expanduser("~/Documents/_agentes/summit-sim-c123-2026-10-03")
NAV = BASE + "/sesion_2026-11-24_linea_base_nav2/detras_puerta/banco/mapas/rbk_2026_09_17_16_23_20.yaml"
# RONDA 15 (27-nov-2026; runtime_humo/RONDA15.md): en el Mac ningún python tiene numpy y PIL a la vez (rt/geometria.MapaNav usa PIL), así
# que esta prueba se corre en gpuedge, donde esa ruta no existe. PUENTE_NAV da el MISMO mapa por otra ruta, y se exige su sha
# (el de rt/acta.MAPAS_D4_EVAL["MAPA_NAV"], 1d54473c…; el yaml del Mac de arriba tiene ése mismo).
NAV_SHA = "1d54473c97b1da3da73196a2ebfe7e2e35055090a6bacf00f4a4ccd070f38e00"
NAV = os.environ.get("PUENTE_NAV") or NAV
if hashlib.sha256(open(NAV, "rb").read()).hexdigest() != NAV_SHA:
    sys.exit("prueba_puente: el mapa %s no es el de siempre (sha %s…)" % (NAV, NAV_SHA[:16]))
PY = sys.executable
SEMILLA = 20261125
# sha256 del párrafo «Runtime semantics …» (hasta la línea en blanco) contra el que se escribió el intérprete de abajo
# (reescrito con los prompts de I161/I162, 25-nov ~16:40: sin alineación; posición objetivo optativa; y otra vez con O1
#  de REVISION_I161_I162, ~17:10: «the robot is put at the target position and the trial starts again from there; the
#  next decision is taken at the decision instant» → ref_episodio, abajo; y otra vez con E1, 17:31–17:50: «answered five more
#  times … the ten outputs … "at least eight" in place of "at least four"» → ref_c2(…, k) y RefC3(…, k), con k = 4 o 8)
SHA_SEMANTICA = {"c2_sistema.txt": "7ffeb4bcf5def0644fa23399e1fb3ac2ae41f4b08e2f9b2d7e820fd4e63501cc",
                 "c3_sistema.txt": "8f80931d8ef01923f8ccb3830c4ea4c2ebe38a356e7d9249561a54a54ec4c74b"}
FRASE_O1 = ("the robot is put at the target %s and the trial starts again from there; the next decision is taken at "
            "the decision instant")
RES = []


def ok(nombre, cond, detalle=""):
    RES.append(dict(prueba=nombre, pasa=bool(cond), detalle=detalle))
    print(("PASA   " if cond else "NO PASA") + "  " + nombre + ("  · " + str(detalle) if detalle else ""), flush=True)


def corre(*a):
    r = subprocess.run([PY, "-B", os.path.join(LLM, "corre_llm.py")] + [str(x) for x in a], capture_output=True, text=True)
    if r.returncode:
        print(r.stdout[-400:], r.stderr[-400:])
    return r.returncode


def parrafo_semantica(nombre):
    t = open(os.path.join(LLM, "prompts", nombre), encoding="utf-8").read()
    i = t.index("Runtime semantics of your policy")
    j = t.index("\n\n", i)
    return t[i:j]


# ------------------------------------------------------------------ intérprete de referencia (del TEXTO del prompt)
OPS = {"<": lambda a, b: a < b, "<=": lambda a, b: a <= b, ">": lambda a, b: a > b, ">=": lambda a, b: a >= b}


def ev(c, s):
    """GRAMATICA del prompt, leída otra vez: all / any / not / const / cmp / lin / box."""
    k, v = next(iter(c.items()))
    if k == "all": return all(ev(x, s) for x in v)
    if k == "any": return any(ev(x, s) for x in v)
    if k == "not": return not ev(v, s)
    if k == "const": return v
    if k == "cmp": return OPS[v["op"]](s[v["var"]], v["value"])
    if k == "lin":
        t = sum(co * s[x] for x, co in v["terms"].items())
        return OPS[v["op"]](abs(t) if v["abs"] else t, v["value"])
    if k == "box": return all(lo <= s[x] <= hi for x, (lo, hi) in v.items())
    raise ValueError(k)


P3 = ("est_d", "est_l", "est_theta")


def med(xs):
    xs = sorted(xs); n = len(xs)
    return xs[n // 2] if n % 2 else 0.5 * (xs[n // 2 - 1] + xs[n // 2])


def ref_c2(salidas, registros, s, k=4):
    """c2_sistema.txt (I161/I162): reglas 1–3 por salida (1 abort; 2 cross dentro de la caja de los registros; 3 la
    posición objetivo de la primera target_rule cierta o default_target: null → abort, si no → target, null dentro =
    valor actual); consenso: ≥ 4 cross → cross; ≥ 4 target → target a la mediana de LAS posiciones de esas; si no, no
    cruza (abort); un valor ausente de una variable del diccionario (= las columnas de los registros que recibe C2; O5:
    sin velocidades) → no cruza (runtime). E1 (párrafo nuevo, 17:31–17:50): las diez salidas se combinan igual con «at least
    eight» en lugar de «at least four» → k = 8."""
    if any(s.get(v) is None for v in registros[0] if v not in ("id", "success_label", "failure_category", "grupo")):
        return ("abort", None)
    lo = {v: min(r[v] for r in registros) for v in P3}; hi = {v: max(r[v] for r in registros) for v in P3}
    dic, objs = [], []
    for o in salidas:
        if ev(o["abort_when"], s):
            dic.append("abort"); continue
        if ev(o["cross_when"], s) and all(lo[v] <= s[v] <= hi[v] for v in P3):
            dic.append("cross"); continue
        regla = next((r for r in o["target_rules"] if ev(r["when"], s)), None)
        t = (regla or {"target": o["default_target"]})["target"]
        if t is None:
            dic.append("abort"); continue
        dic.append("target"); objs.append({v: s[v] if t[v] is None else t[v] for v in P3})
    if dic.count("cross") >= k: return ("cross", None)
    if dic.count("target") >= k: return ("target", tuple(med([t[v] for t in objs]) for v in P3))
    return ("abort", None)


class RefC3:
    """c3_sistema.txt (I161/I162): pose → pose de rejilla (redondeo, mitades hacia arriba; fuera = sin pose de rejilla);
    reglas 1–4 en la pose de rejilla; consenso por pose de rejilla (≥ 4); posición objetivo acordada sólo si ≥ 4 dan una
    no nula (medianas de ésas); región = conjunto conexo (caras) que la contiene (o el mayor), robusta y cruce fuera de él
    se quitan, posición objetivo a la robusta∩cruce más cercana en pasos de rejilla; abort en abort acordado, cross en
    cruce acordado, si no target a la posición acordada o, si no la hay, abort."""

    def __init__(self, salidas, grid, k=4):          # E1: «at least eight» en lugar de «at least four» → k = 8
        self.g = {v: tuple(grid[v]) for v in P3}
        self.n = {v: int(round((hi - lo) / p)) + 1 for v, (lo, hi, p) in self.g.items()}
        cnt = [dict(), dict(), dict(), dict()]                      # región, robusta, cruce, aborto
        for o in salidas:
            for c in self.celdas():
                x = self.pose(c)
                reg = ev(o["region"], x); ab = ev(o["abort_when"], x)
                for j, b in enumerate((reg, ev(o["robust_subregion"], x), (not ab) and reg and ev(o["crossing_switch"], x), ab)):
                    if b: cnt[j][c] = cnt[j].get(c, 0) + 1
        reg, rob, cru, self.ab = ({c for c, m in d.items() if m >= k} for d in cnt)
        self.sin_politica = not reg                    # «with no agreed region pose … give no policy»
        if not reg:
            self.cru, self.t = set(), None
            return
        con = [o["target_pose"] for o in salidas if o["target_pose"] is not None]
        t = {v: med([o[v] for o in con]) for v in P3} if len(con) >= k else None
        tc = None if t is None else self.celda(t)
        comps = self.componentes(reg)
        comp = next((c for c in comps if tc is not None and tc in c), max(comps, key=len))
        rob, self.cru = rob & comp, cru & comp
        buenas = rob & self.cru
        if t is not None and not buenas:               # «an agreed target pose but no agreed robust crossing pose»
            self.sin_politica, self.t = True, None
            return
        if t is not None and tc not in buenas:
            tc = min(buenas, key=lambda c: (sum((self.pose(c)[v] - t[v]) ** 2 / self.g[v][2] ** 2 for v in P3), c))
        self.t = None if t is None else tuple(self.pose(tc)[v] for v in P3)
        self.sin_politica = not self.cru               # «no agreed crossing pose left in the agreed region»

    def celdas(self):
        for i in range(self.n["est_d"]):
            for j in range(self.n["est_l"]):
                for k in range(self.n["est_theta"]):
                    yield (i, j, k)

    def pose(self, c):
        return {v: round(self.g[v][0] + i * self.g[v][2], 6) for v, i in zip(P3, c)}

    def celda(self, s):
        out = []
        for v in P3:
            lo, hi, p = self.g[v]
            if s[v] < lo - p / 2 or s[v] >= hi + p / 2:
                return None
            out.append(int(math.floor((s[v] - lo) / p + 0.5)))
        return tuple(out)

    def componentes(self, A):
        A, vis, out = set(A), set(), []
        for c in A:
            if c in vis: continue
            q, comp = deque([c]), {c}; vis.add(c)
            while q:
                x = q.popleft()
                for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
                    y = (x[0] + d[0], x[1] + d[1], x[2] + d[2])
                    if y in A and y not in vis:
                        vis.add(y); comp.add(y); q.append(y)
            out.append(comp)
        return out

    def decide(self, s):
        resto = ("abort", None) if self.t is None else ("target", self.t)
        c = self.celda(s)
        if c is None: return resto
        if c in self.ab: return ("abort", None)
        if c in self.cru: return ("cross", None)
        return resto


INSTANTE_D, MUESTRA_S, V_MAX = 0.80, 0.05, 0.25    # corre_llm.INSTANTE_EN (0,80 m, cada 0,05 s) y A1 (0,25 m/s)


def ref_episodio(ref, planta, mapa, cfg):
    """Un ensayo entero leído del TEXTO de los prompts (O1): el ensayo empieza y se decide en el instante de decisión;
    «cross» → cruza; «abort» → no cruza; «target» → el robot se pone en la posición objetivo y el ensayo vuelve a empezar
    desde ahí, y la decisión siguiente se toma en el instante de decisión. Reglas del runtime fijo que el prompt
    enumera: no cruza con incertidumbre o holgura fuera de límites (S.guardas), ni si la posición objetivo no es una
    posición válida, ni si ya se llegó al máximo de posiciones objetivo. Devuelve [(estado, acción, objetivo)]."""
    out, n = [], 0
    planta.arranca_cruce(); e = planta.espera_instante()
    while True:
        a, t = ("abort", None) if S.guardas(e, cfg) else ref(e)
        if a == "target" and (n >= cfg["max_recolocaciones"] or not PO.colocable(mapa, t, cfg)):
            a = "abort"
        out.append((e, a, t))
        if a != "target":
            return out
        planta.cancela_y_para(); planta.coloca(t); n += 1
        planta.arranca_cruce(); e = planta.espera_instante()


def es_instante(e, desde):
    """INSTANTE_EN: primera muestra con est_d ≤ 0,80; si el tramo empieza a ≤ 0,80, la primera tras el envío (el
    robot está parado en la posición puesta). Con muestras cada 0,05 s a ≤ 0,25 m/s, la primera ≤ 0,80 cae en
    (0,80 − 0,0125, 0,80]."""
    if desde[0] <= INSTANTE_D:
        return all(abs(e[v] - x) < 1e-9 for v, x in zip(P3, desde))
    return INSTANTE_D - V_MAX * MUESTRA_S < e["est_d"] <= INSTANTE_D


def compara_episodio(pol, ref, inicio, mapa, cfg, rango, nombre, objetivo_lejano=None):
    """Supervisor (rt/supervisor.episodio) frente a ref_episodio, con la misma planta sintética: mismas decisiones, en
    los mismos estados, con las mismas posiciones objetivo; y cada decisión tomada en el instante de decisión."""
    import numpy as np
    sys.path.insert(0, os.path.join(R, "pruebas"))
    from planta_sintetica import PlantaSintetica
    p1 = PlantaSintetica(mapa, cfg, inicio, rng=np.random.default_rng(1))
    r = S.episodio(pol, p1, mapa, cfg, rango, reloj=p1.reloj)
    p2 = PlantaSintetica(mapa, cfg, inicio, rng=np.random.default_rng(1))
    rf = ref_episodio(ref, p2, mapa, cfg)
    acc = {PO.CROSS: "cross", PO.ABORT: "abort", PO.TARGET: "target"}
    sup = [(x["estado"], acc[x["accion"]], x.get("objetivo")) for x in r["decisiones"]]
    igual = len(sup) == len(rf) and all(
        a == b and all(abs(es[v] - er[v]) < 1e-9 for v in P3) and
        ((ts is None) == (tr is None) or a != "target") and (a != "target" or all(abs(x - y) < 1e-9 for x, y in zip(ts, tr)))
        for (es, a, ts), (er, b, tr) in zip(sup, rf))
    desde = [tuple(inicio)] + [tuple(x["objetivo"]) for x in r["colocaciones"]]
    inst = all(es_instante(x["estado"], dd) for x, dd in zip(r["decisiones"], desde))
    det = [(round(x["estado"]["est_d"], 4), round(x["estado"]["est_l"], 3), round(x["estado"]["est_theta"], 1),
            x["estado"].get("approach_velocity"), x["accion"]) for x in r["decisiones"]]
    ok("O1 · %s: supervisor = ensayo leído del prompt, cada decisión en el instante de decisión" % nombre,
       igual and inst and len(r["decisiones"]) >= 2, "decisiones %s · objetivos %s" % (det, [x["objetivo"] for x in r["colocaciones"]]))
    if objetivo_lejano is not None:
        x2 = r["decisiones"][1]["estado"] if len(r["decisiones"]) > 1 else {}
        ok("O1 · %s: objetivo con d = %.2f > 0,80 → la 2.ª decisión NO es en el objetivo sino en el instante (d ≤ 0,80)"
           % (nombre, objetivo_lejano),
           bool(x2) and abs(x2["est_d"] - objetivo_lejano) > 0.05 and x2["est_d"] <= INSTANTE_D
           and r["colocaciones"][0]["objetivo"][0] > INSTANTE_D, x2 and (x2["est_d"], r["colocaciones"][0]["objetivo"]))
    return r


def compara(pol, ref, estados, mapa, cfg, rango, nombre):
    """Runtime frente a la referencia: misma acción; en target, misma posición objetivo, y si el runtime no cruza es
    porque esa posición no es válida para el robot (lo que el prompt atribuye al runtime)."""
    n = dif = n_inv = 0; ej = None; cuenta = {}
    for s in estados:
        d = pol.decide(s, S.contexto(s, mapa, cfg, rango)); a, t = ref(s); n += 1
        cuenta[a] = cuenta.get(a, 0) + 1
        bien = {"cross": d["accion"] == PO.CROSS, "abort": d["accion"] == PO.ABORT}.get(a)
        if a == "target":
            if d["accion"] == PO.TARGET:
                bien = all(abs(x - y) < 1e-9 for x, y in zip(d["objetivo"], t))
            else:
                n_inv += 1
                bien = (d["accion"] == PO.ABORT and "reached" in d["motivo"] and d["objetivo"] is not None
                        and all(abs(x - y) < 1e-9 for x, y in zip(d["objetivo"], t)) and not PO.colocable(mapa, t, cfg))
        if not bien:
            dif += 1; ej = ej or (s.get("id"), [s[v] for v in P3], a, t, d["accion"], d.get("objetivo"), d["motivo"])
    ok("%s: runtime = intérprete del prompt en %d estados" % (nombre, n), dif == 0,
       "referencia %s; target → abort por posición no válida: %d%s" % (cuenta, n_inv, "" if not ej else "; 1.er desacuerdo %s" % (ej,)))


def main():
    t0 = time.time()
    sello = time.strftime("%Y%m%d_%H%M%S")
    W = os.path.join(R, "pruebas", "puente_" + sello); Sd = os.path.join(W, "sint")
    subprocess.run([PY, "-B", os.path.join(LLM, "pruebas", "sintetico.py"), Sd], check=True, capture_output=True)
    os.environ["C2_VISTAS_SINTETICAS"] = Sd   # SÓLO PRUEBAS (26-nov por la tarde, c2_preparado/ARREGLOS_MENORES.md): la
    #                                           entrada de C2 ya sólo se admite por su ruta exacta; esto añade las de Sd
    sys.path.insert(0, os.path.join(LLM, "pruebas"))
    import sintetico as SL
    import llm_comun as LC

    # 0 · el texto de los prompts es el que lee el intérprete
    for f in SHA_SEMANTICA:
        h = hashlib.sha256(parrafo_semantica(f).encode()).hexdigest()
        ok("prompt %s: párrafo de semántica = el que lee el intérprete de referencia" % f, h == SHA_SEMANTICA[f], h[:16])

    # 1 · C2: la cadena entera con las herramientas de verdad
    W2 = os.path.join(W, "C2")
    rc = corre("prepara-c2", "--vista", Sd + "/vista_D2-A.jsonl", "--validacion", Sd + "/vista_D3.jsonl", "--salida", W2 + "/prep")
    rc |= corre("llama", "--cond", "C2", "--prep", W2 + "/prep", "--salida", W2 + "/corrida", "--modo", "seco",
                "--respuestas", Sd + "/respuestas_C2/consenso")
    rc |= corre("valida", "--cond", "C2", "--prep", W2 + "/prep", "--corrida", W2 + "/corrida")
    rc |= corre("consenso", "--cond", "C2", "--prep", W2 + "/prep", "--corrida", W2 + "/corrida")
    ok("C2: prepara → llama (seco) → valida → consenso", rc == 0)
    cfg = CF.valores(); rango = dict(d=[0.47, 0.80], l=[-0.19, 0.19], th=[-18.0, 18.0])
    mapa = G.MapaNav(NAV); mapa.carga_memo(os.path.join(R, "pruebas", "memo_holguras_nav.json"))
    pol2, usados, inf = CA.carga("C2", [W2 + "/corrida/politica_consenso_C2.json"], cfg, rango, estricto=False)
    ok("C2: el runtime carga el fichero que escribió `consenso`", isinstance(pol2, PO.PoliticaLLM), inf[0]["semantica"])
    val = json.load(open(W2 + "/corrida/validacion.json"))
    salidas = [LC.parsea(open(W2 + "/corrida/llamada_%d.txt" % k).read())[0] for k in val["validas"]]
    registros = LC.lee_jsonl(W2 + "/prep/entrada.jsonl")
    d3 = LC.lee_jsonl(Sd + "/vista_D3.jsonl")
    est_d3 = [dict({v: r[v] for v in LC.VARS_C2}, id=r["id"]) for r in d3]
    compara(pol2, lambda s: ref_c2(salidas, registros, s), est_d3, mapa, cfg, rango, "C2 sobre D3")
    rng = random.Random(SEMILLA); est = []
    for _ in range(1500):                                  # poses alrededor y fuera de la caja; resto de una fila de D3
        r = rng.choice(d3)
        s = {v: r[v] for v in LC.VARS_C2}
        s.update(est_d=rng.uniform(0.40, 1.00), est_l=rng.uniform(-0.22, 0.22), est_theta=rng.uniform(-22, 22))
        if rng.random() < 0.15:
            s["cov_xx"] = rng.uniform(0.008, 0.02)          # zona de aborto de las salidas sintéticas
        est.append(s)
    compara(pol2, lambda s: ref_c2(salidas, registros, s), est, mapa, cfg, rango, "C2 sobre 1500 estados al azar")
    dec_llm = {x["id"]: x for x in LC.lee_jsonl(W2 + "/corrida/decisiones_D3.jsonl")}
    ctx0 = lambda s: S.contexto(s, mapa, cfg, rango)
    igual = 0
    for s in est_d3:
        a_llm, d = dec_llm[s["id"]], pol2.decide(s, ctx0(s))
        if a_llm["accion"] == "target":          # misma posición; el runtime no cruza si no es una posición válida
            igual += d["objetivo"] is not None and all(abs(d["objetivo"][i] - a_llm["objetivo"][v]) < 1e-9 for i, v in enumerate(P3))
        else:
            igual += d["accion"] == {"cross": PO.CROSS, "abort": PO.ABORT}[a_llm["accion"]]
    ok("C2: decisiones_D3.jsonl de `consenso` = lo que decide el runtime (misma clase)", igual == len(est_d3), "%d/%d" % (igual, len(est_d3)))
    s = dict(est_d3[0]); s["cov_xx"] = None
    ok("C2: un valor ausente → Abort (lo que dice el prompt)", pol2.decide(s, ctx0(s))["accion"] == PO.ABORT)
    # O5: las velocidades ya no son variables del diccionario de C2: ni la entrada ni el CSV las llevan, una salida que
    # las usa se rechaza, y su valor (o su ausencia) no cambia la decisión
    usuario2 = open(W2 + "/prep/usuario.txt").read()
    ok("O5 · C2: ni entrada.jsonl ni el prompt llevan approach_velocity / angular_velocity",
       all(not (set(r) & set(LC.FUERA_DE_C2)) for r in registros) and not any(v in usuario2 for v in LC.FUERA_DE_C2)
       and "odometry" not in usuario2 and set(registros[0]) == {"id", "success_label", "failure_category", *LC.VARS_C2},
       sorted(registros[0]))
    import corre_llm as CL
    from pathlib import Path as _P
    ctx_v = CL.contexto_c2(_P(W2 + "/prep"))
    mala = SL.c2_buena(0.0); mala["cross_when"]["all"].append({"cmp": {"var": "approach_velocity", "op": ">", "value": 0.1}})
    v5, _ = CL.valida_uno("C2", json.dumps(mala), ctx_v)
    ok("O5 · C2: una salida que usa approach_velocity se rechaza (VARIABLE_NO_ADMITIDA)", v5["codigo"] == "VARIABLE_NO_ADMITIDA", v5["motivo"])
    dif_v = 0
    for s0 in est_d3 + est[:300]:
        base = pol2.decide(s0, ctx0(s0))
        for vv in (None, 0.0, 0.25):
            s1 = dict(s0, approach_velocity=vv, angular_velocity=vv)
            d1 = pol2.decide(s1, ctx0(s1))
            dif_v += (d1["accion"], d1.get("objetivo")) != (base["accion"], base.get("objetivo"))
    ok("O5 · C2: la velocidad (0, 0,25 o ausente) no cambia ninguna decisión del runtime", dif_v == 0, "%d estados × 3" % (len(est_d3) + 300))
    # O1 · C2 no puede dar una posición objetivo con d por encima de sus registros (≤ 0,80 por la definición del instante)
    lej = SL.c2_buena(0.0, objetivo_completo=True); lej["default_target"]["est_d"] = 0.90
    v1, _ = CL.valida_uno("C2", json.dumps(lej), ctx_v)
    ok("O1 · C2: una posición objetivo con d = 0,90 > máx. de sus registros (%.3f) se rechaza (FUERA_DE_RANGO)" % ctx_v["caja"]["est_d"][1],
       v1["codigo"] == "FUERA_DE_RANGO" and ctx_v["caja"]["est_d"][1] <= INSTANTE_D, v1["motivo"])
    # 1b · C2 con target_rules y posiciones distintas por salida: la primera regla cierta, null dentro = valor actual,
    #      una regla con target null (no hay posición), y la mediana de las posiciones de las que dicen «target»
    resp2 = os.path.join(Sd, "respuestas_C2", "puente"); os.makedirs(resp2)
    for k, dl in enumerate((0.0, 0.004, -0.004, 0.008, 0.002), 1):
        o = SL.c2_buena(dl)
        o["target_rules"] = [{"when": {"cmp": {"var": "est_l", "op": ">", "value": 0.03 + dl}},
                              "target": {"est_d": None, "est_l": round(0.01 * (k - 3), 3), "est_theta": None}},
                             {"when": {"cmp": {"var": "est_l", "op": "<", "value": -0.03}},
                              "target": {"est_d": round(0.60 + 0.02 * k, 3), "est_l": 0.0, "est_theta": 0.0}},
                             {"when": {"cmp": {"var": "est_theta", "op": ">", "value": 12.0 + k}}, "target": None}]
        o["default_target"] = None if k == 5 else {"est_d": None, "est_l": 0.0, "est_theta": round(1.0 * (k - 3), 1)}
        open(os.path.join(resp2, "llamada_%d.txt" % k), "w").write(json.dumps(o))
    rc = corre("llama", "--cond", "C2", "--prep", W2 + "/prep", "--salida", W2 + "/corrida_reglas", "--modo", "seco", "--respuestas", resp2)
    rc |= corre("valida", "--cond", "C2", "--prep", W2 + "/prep", "--corrida", W2 + "/corrida_reglas")
    rc |= corre("consenso", "--cond", "C2", "--prep", W2 + "/prep", "--corrida", W2 + "/corrida_reglas")
    valr = json.load(open(W2 + "/corrida_reglas/validacion.json"))
    ok("C2 con target_rules (y una null): 5 de 5 válidas y consenso", rc == 0 and valr["validas"] == [1, 2, 3, 4, 5],
       [r["codigo"] for r in valr["resultados"]])
    polr, _, _ = CA.carga("C2", [W2 + "/corrida_reglas/politica_consenso_C2.json"], cfg, rango, estricto=False)
    salr = [LC.parsea(open(W2 + "/corrida_reglas/llamada_%d.txt" % k).read())[0] for k in valr["validas"]]
    compara(polr, lambda s: ref_c2(salr, registros, s), est_d3 + est, mapa, cfg, rango, "C2 con target_rules")
    compara_episodio(polr, lambda s: ref_c2(salr, registros, s), (0.65, 0.12, 0.0), mapa, cfg, rango,
                     "C2 con target_rules, desde (0,65, 0,12, 0°)")

    # 2 · C3: salidas con aborto y posiciones objetivo distintas, para ejercitar todas las ramas del párrafo de consenso
    W3 = os.path.join(W, "C3"); resp = os.path.join(Sd, "respuestas_C3", "puente"); os.makedirs(resp)
    objetivos = [(0.70, 0.0, 0.0), (0.72, 0.01, 1.0), (0.66, -0.01, -1.0), (0.74, 0.0, 2.0), (0.68, 0.0, 0.0)]
    for k, (dl, t) in enumerate(zip((0.0, 0.004, -0.004, 0.008, 0.002), objetivos), 1):
        o = SL.c3_buena(dl)
        o["target_pose"] = dict(zip(P3, t)); o["preferred_pose"] = dict(zip(P3, t))
        o["abort_when"] = {"box": {"est_d": [0.40, 0.52 + 0.01 * k]}}       # aborto cerca del umbral, distinto en cada una
        open(os.path.join(resp, "llamada_%d.txt" % k), "w").write(json.dumps(o))
    rc = corre("prepara-c3", "--ccm", Sd + "/ccm_sintetico.json", "--salida", W3 + "/prep")
    rc |= corre("llama", "--cond", "C3", "--prep", W3 + "/prep", "--salida", W3 + "/corrida", "--modo", "seco", "--respuestas", resp)
    rc |= corre("valida", "--cond", "C3", "--prep", W3 + "/prep", "--corrida", W3 + "/corrida")
    rc |= corre("consenso", "--cond", "C3", "--prep", W3 + "/prep", "--corrida", W3 + "/corrida")
    val3 = json.load(open(W3 + "/corrida/validacion.json"))
    ok("C3: prepara → llama (seco) → valida (5 de 5) → consenso", rc == 0 and val3["validas"] == [1, 2, 3, 4, 5],
       [r["codigo"] for r in val3["resultados"]])
    pol3, _, inf3 = CA.carga("C3", [W3 + "/corrida/politica_consenso_C3.json"], cfg, rango, estricto=False)
    ok("C3: el runtime carga el fichero de `consenso` y rehace sus celdas (ida y vuelta)", inf3[0]["ida_y_vuelta"])
    salidas3 = [LC.parsea(open(W3 + "/corrida/llamada_%d.txt" % k).read())[0] for k in val3["validas"]]
    ref3 = RefC3(salidas3, json.load(open(Sd + "/ccm_sintetico.json"))["grid"])
    ok("C3: el consenso ejercita aborto y posición objetivo mediana", len(ref3.ab) > 0 and len(ref3.cru) > 0, "aborto %d celdas, cruce %d, objetivo %s" % (len(ref3.ab), len(ref3.cru), ref3.t))
    rng = random.Random(SEMILLA + 3); est3 = []
    for _ in range(3000):
        e = {v: 0.0 for v in LC.VARS_C2}
        e.update(cov_xx=4e-4, cov_yy=4e-4, cov_yawyaw=3e-4, left_clearance=0.05, right_clearance=0.05,
                 est_d=rng.uniform(0.37, 1.23), est_l=rng.uniform(-0.215, 0.215), est_theta=rng.uniform(-21, 21))
        est3.append(e)
    for c in [(15, 20, 20), (0, 0, 0), (40, 40, 40)]:      # centros de celda exactos y bordes
        e = dict(est3[0]); e.update(ref3.pose(c)); est3.append(e)
    compara(pol3, ref3.decide, est3, mapa, cfg, rango, "C3 sobre 3003 estados (dentro y fuera de la rejilla)")
    e = dict(est3[0]); e.update(est_d=0.83, est_l=0.0, est_theta=0.0)
    ok("C3: sin guarda de rango probado (como dice su prompt): d = 0,83 > 0,80 en cruce acordado → Cross",
       ref3.decide(e)[0] == "cross" and pol3.decide(e, ctx0(e))["accion"] == PO.CROSS)

    # 2a · O1: los dos prompts dicen lo mismo, C3 recibe la definición del instante, y el ensayo entero (supervisor) hace
    #      lo que dicen: tras colocar, B1 arranca otra vez y se decide en el instante; con d > 0,80 no en el objetivo
    import corre_llm as CL
    t2s, t3s = (open(os.path.join(LLM, "prompts", f), encoding="utf-8").read() for f in ("c2_sistema.txt", "c3_sistema.txt"))
    u3 = open(W3 + "/prep/usuario.txt", encoding="utf-8").read(); u2 = open(W2 + "/prep/usuario.txt", encoding="utf-8").read()
    ok("O1 · prompts: C2 y C3 dicen «%s» y ya no «taken with the robot at the target»" % (FRASE_O1 % "position"),
       (FRASE_O1 % "position") in t2s and (FRASE_O1 % "pose") in t3s and "taken with the robot at the target" not in t2s + t3s)
    ok("O1 · C3 recibe el MISMO texto del instante de decisión que C2", CL.INSTANTE_EN in u3 and CL.INSTANTE_EN in u2)
    compara_episodio(pol3, ref3.decide, (0.65, 0.12, 0.0), mapa, cfg, rango, "C3, objetivo acordado %s" % (ref3.t,))
    W3l = os.path.join(W, "C3_lejano"); respl = os.path.join(Sd, "respuestas_C3", "puente_lejano"); os.makedirs(respl)
    for k, dl in enumerate((0.0, 0.004, -0.004, 0.008, 0.002), 1):
        o = SL.c3_buena(dl)
        o["region"]["all"][0]["box"]["est_d"] = [0.56, 0.90]
        o["robust_subregion"]["all"][0]["box"]["est_d"] = [0.62, 0.90]
        o["target_pose"] = {"est_d": 0.88, "est_l": 0.0, "est_theta": 0.0}; o["preferred_pose"] = dict(o["target_pose"])
        open(os.path.join(respl, "llamada_%d.txt" % k), "w").write(json.dumps(o))
    rc = corre("llama", "--cond", "C3", "--prep", W3 + "/prep", "--salida", W3l, "--modo", "seco", "--respuestas", respl)
    rc |= corre("valida", "--cond", "C3", "--prep", W3 + "/prep", "--corrida", W3l)
    rc |= corre("consenso", "--cond", "C3", "--prep", W3 + "/prep", "--corrida", W3l)
    val3l = json.load(open(W3l + "/validacion.json"))
    ok("O1 · C3 con posición objetivo d = 0,88: 5 de 5 válidas y consenso", rc == 0 and val3l["validas"] == [1, 2, 3, 4, 5],
       [r["codigo"] for r in val3l["resultados"]])
    pol3l, _, _ = CA.carga("C3", [W3l + "/politica_consenso_C3.json"], cfg, rango, estricto=False)
    ref3l = RefC3([LC.parsea(open(W3l + "/llamada_%d.txt" % k).read())[0] for k in val3l["validas"]],
                  json.load(open(Sd + "/ccm_sintetico.json"))["grid"])
    compara(pol3l, ref3l.decide, est3, mapa, cfg, rango, "C3 con objetivo lejano sobre 3003 estados")
    compara_episodio(pol3l, ref3l.decide, (0.65, 0.12, 0.0), mapa, cfg, rango, "C3, objetivo acordado %s" % (ref3l.t,),
                     objetivo_lejano=ref3l.t[0] if ref3l.t else None)

    # 2b · I161/I162: la posición objetivo es optativa. C3 con 2 de 5 sin target_pose → no hay posición acordada (hacen
    #      falta 4): fuera del cruce no cruza; y C2 sin ninguna posición objetivo → sólo cross / abort
    W3b = os.path.join(W, "C3b"); respb = os.path.join(Sd, "respuestas_C3", "puente_sin"); os.makedirs(respb)
    for k, (dl, t) in enumerate(zip((0.0, 0.004, -0.004, 0.008, 0.002), objetivos), 1):
        o = SL.c3_buena(dl, sin_objetivo=(k >= 4))
        if o["target_pose"] is not None:
            o["target_pose"] = dict(zip(P3, t))
        o["preferred_pose"] = dict(zip(P3, t))
        open(os.path.join(respb, "llamada_%d.txt" % k), "w").write(json.dumps(o))
    rc = corre("llama", "--cond", "C3", "--prep", W3 + "/prep", "--salida", W3b, "--modo", "seco", "--respuestas", respb)
    rc |= corre("valida", "--cond", "C3", "--prep", W3 + "/prep", "--corrida", W3b)
    rc |= corre("consenso", "--cond", "C3", "--prep", W3 + "/prep", "--corrida", W3b)
    val3b = json.load(open(W3b + "/validacion.json"))
    pol3b, _, _ = CA.carga("C3", [W3b + "/politica_consenso_C3.json"], cfg, rango, estricto=False)
    sal3b = [LC.parsea(open(W3b + "/llamada_%d.txt" % k).read())[0] for k in val3b["validas"]]
    ref3b = RefC3(sal3b, json.load(open(Sd + "/ccm_sintetico.json"))["grid"])
    ok("C3 con 3 de 5 posiciones objetivo: 5 válidas, sin posición acordada", rc == 0 and val3b["validas"] == [1, 2, 3, 4, 5]
       and ref3b.t is None and pol3b.C.objetivo is None, ref3b.t)
    compara(pol3b, ref3b.decide, est3, mapa, cfg, rango, "C3 sin posición acordada sobre 3003 estados")
    W2b = os.path.join(W, "C2b")
    rc = corre("llama", "--cond", "C2", "--prep", W2 + "/prep", "--salida", W2b, "--modo", "seco",
               "--respuestas", os.path.join(Sd, "respuestas_C2", "sin_objetivo"))
    rc |= corre("valida", "--cond", "C2", "--prep", W2 + "/prep", "--corrida", W2b)
    rc |= corre("consenso", "--cond", "C2", "--prep", W2 + "/prep", "--corrida", W2b)
    pol2b, _, _ = CA.carga("C2", [W2b + "/politica_consenso_C2.json"], cfg, rango, estricto=False)
    sal2b = [LC.parsea(open(W2b + "/llamada_%d.txt" % k).read())[0] for k in json.load(open(W2b + "/validacion.json"))["validas"]]
    compara(pol2b, lambda s: ref_c2(sal2b, registros, s), est_d3 + est, mapa, cfg, rango, "C2 sin posiciones objetivo")

    # 3 · E1 (escalera, 8 de 10; DECISIONES_AUTORRESPONDIDAS 5): el párrafo de consenso de los dos prompts describe E0 y
    #     E1; escalera.py construye la política E1 con las dos tandas; el runtime la carga con su configuración por
    #     defecto; y decide lo que dice el texto con «at least eight» en lugar de «at least four» (ref_c2 / RefC3, k = 8)
    sys.path.insert(0, os.path.join(os.path.dirname(R), "escalera"))
    import escalera as E
    E0E1 = ("answered five times, independently", "at least four of these policies", "answered five more times, independently",
            "the ten outputs, the first five included and none replaced, are combined in the same way with \"at least "
            "eight\" in place of \"at least four\"", "fewer than eight valid outputs", "no policy is used")
    ok("E1 · prompts: C2 y C3 describen E0 (5 llamadas, ≥ 4) y E1 (5 más, las 10 juntas, ≥ 8) y cuándo no hay política",
       all(f in t2s and f in t3s for f in E0E1) and "With fewer than four valid outputs, no policy is used" not in t2s + t3s,
       [f[:30] for f in E0E1 if not (f in t2s and f in t3s)])
    rd = LC.DEFECTOS["rejilla_densa"]["valor"]
    rejilla_txt = ("est_d from %.2f to %.2f m in steps of %.2f m, est_l from %.2f to %.2f m in steps of %.2f m and est_theta "
                   "from %g to %g degrees in steps of %g degree" % tuple(rd["est_d"] + rd["est_l"] + rd["est_theta"]))
    ok("E1 · prompt C2: la regla «ninguna celda de la densa con ≥ k de cruzar» (SI_ALGO_NO_SALE §1) va con la rejilla de "
       "DEFECTOS", rejilla_txt in t2s and "says \"cross\" at no point of" in t2s, rejilla_txt)
    ok("E1 · una sola escalera: llm_comun, runtime y escalera.py",
       list(LC.ESCALONES_CONSENSO) == [(4, 5), (8, 10)] and sorted(tuple(x) for x in cfg["consenso_k_de_n"]) == [(4, 5), (8, 10)]
       and (E.K_E1, E.N_E1) == (8, 10))
    WE = os.path.join(W, "E1")

    def tanda_e1(cond, prep, nombre, salidas, esc=None):
        rdir = os.path.join(WE, "resp_" + nombre); os.makedirs(rdir)
        for k, o in enumerate(salidas, 1):
            open(os.path.join(rdir, "llamada_%d.txt" % k), "w").write(o if isinstance(o, str) else json.dumps(o))
        corr = os.path.join(WE, nombre)
        if esc is None:
            rc = corre("llama", "--cond", cond, "--prep", prep, "--salida", corr, "--modo", "seco", "--respuestas", rdir)
        else:
            r = subprocess.run([PY, "-B", os.path.join(os.path.dirname(R), "escalera", "escalera.py"), "llm-tanda2",
                                "--cond", cond, "--prep", prep, "--escalera", esc, "--salida", corr, "--modo", "seco",
                                "--respuestas", rdir], capture_output=True, text=True)
            rc = r.returncode
            if rc:
                print(r.stderr[-400:])
        rc |= corre("valida", "--cond", cond, "--prep", prep, "--corrida", corr)
        if esc is None:
            rc |= corre("consenso", "--cond", cond, "--prep", prep, "--corrida", corr)
        return rc, corr

    def salidas_de(*corrs):
        out = {}
        for off, c in zip((0, 5), corrs):
            for k in json.load(open(os.path.join(c, "validacion.json")))["validas"]:
                out[k + off] = LC.parsea(open(os.path.join(c, "llamada_%d.txt" % k)).read())[0]
        return out

    # 3a · C2: tanda 1 con 4 válidas que no cruzan juntas en ningún punto de la densa (la 4.ª cruza sólo con est_l ≥ 0,12)
    #      y una no parseable → E0 sin política; tanda 2 con 5 válidas → 9 válidas de 10, k = 8 (ni 4 ni unanimidad)
    t1 = []
    for k, dl in enumerate((0.0, 0.004, -0.004), 1):
        o = SL.c2_buena(dl); o["default_target"] = {"est_d": None, "est_l": 0.0, "est_theta": float(k - 2)}; t1.append(o)
    o = SL.c2_buena(0.0)
    o["cross_when"] = {"all": [{"cmp": {"var": "est_l", "op": ">=", "value": 0.12}}, {"cmp": {"var": "est_d", "op": "<=", "value": 0.80}}]}
    t1 += [o, "Here is the policy: {"]
    rc, c1 = tanda_e1("C2", W2 + "/prep", "C2_t1", t1)
    r = E.escalera_llm("C2", W2 + "/prep", [c1], None, os.path.join(WE, "esc_C2"))
    con1 = json.load(open(os.path.join(c1, "consenso.json")))
    ok("E1 · C2: 4 válidas sin ningún punto de la densa con ≥ 4 «cross» → la escalera pide E1 (lo que dice el prompt)",
       rc == 0 and r["veredicto"] == "PENDIENTE_E1" and con1["estado"] == "OK" and con1["rejillas"]["densa"]["aceptados_consenso"] == 0,
       (r["veredicto"], con1.get("validas")))
    t2 = []
    for k, dl in enumerate((0.008, 0.002, -0.006, 0.006, 0.0), 1):
        o = SL.c2_buena(dl)
        o["target_rules"] = [{"when": {"cmp": {"var": "est_l", "op": "<", "value": -0.03}},
                              "target": {"est_d": round(0.60 + 0.02 * k, 3), "est_l": 0.0, "est_theta": 0.0}}]
        o["default_target"] = None if k == 5 else {"est_d": None, "est_l": 0.0, "est_theta": round(0.5 * (k - 3), 1)}
        t2.append(o)
    rc, c2 = tanda_e1("C2", W2 + "/prep", "C2_t2", t2, os.path.join(WE, "esc_C2", "ESCALERA_C2.json"))
    r = E.escalera_llm("C2", W2 + "/prep", [c1], [c2], os.path.join(WE, "esc_C2"))
    fe = os.path.join(WE, "esc_C2", "conjunto_E1", "politica_consenso_C2.json")
    ok("E1 · C2: tanda 2 (semillas base+6…10) → consenso de las 10 con k = 8 → OK en E1", rc == 0 and r["veredicto"] == "OK"
       and r["vigente"]["escalon"] == "E1" and os.path.exists(fe), (r["veredicto"], r["motivo"]))
    pe2, _, infe = CA.carga("C2", [fe], cfg, rango, estricto=False)
    sal = salidas_de(c1, c2)
    ok("E1 · C2: el runtime carga la política E1 con su configuración por defecto (k = 8, n = 10, 9 válidas)",
       infe[0]["k"] == 8 and infe[0]["n"] == 10 and [int(x) for x in infe[0]["llamadas_validas"]] == sorted(sal) and len(sal) == 9,
       (infe[0]["k"], infe[0]["n"], infe[0]["llamadas_validas"]))
    lsal = [sal[k] for k in sorted(sal)]
    compara(pe2, lambda s: ref_c2(lsal, registros, s, k=8), est_d3 + est, mapa, cfg, rango, "E1 · C2 (8 de 10)")
    d8 = sum(ref_c2(lsal, registros, s, k=8) != ref_c2(lsal, registros, s, k=4) for s in est_d3 + est)
    d9 = sum(ref_c2(lsal, registros, s, k=8) != ref_c2(lsal, registros, s, k=9) for s in est_d3 + est)
    ok("E1 · C2: en estos estados «8 de 10» no es ni «4» ni la unanimidad de las 9 válidas", d8 > 0 and d9 > 0, "difiere de k=4 en %d, de k=9 en %d" % (d8, d9))
    compara_episodio(pe2, lambda s: ref_c2(lsal, registros, s, k=8), (0.65, -0.06, 0.0), mapa, cfg, rango,
                     "E1 · C2 (8 de 10), desde (0,65, −0,06, 0°)")
    # el runtime no carga lo que no es un escalón: (8, 5), (7, 10), (4, 10), llamadas fuera de 1…n, o menos de k
    base = json.load(open(fe))
    for nombre, cambia in (("k = 8 de n = 5", dict(n=5)), ("k = 7 de n = 10", dict(k=7)), ("k = 4 de n = 10", dict(k=4)),
                           ("una llamada 11 en E1", dict(llamadas_validas=base["llamadas_validas"][:-1] + [11])),
                           ("7 válidas en E1", dict(llamadas_validas=base["llamadas_validas"][:7],
                                                    politicas={i: base["politicas"][i] for i in list(base["politicas"])[:7]}))):
        fm = os.path.join(WE, "mala.json"); json.dump(dict(base, **cambia), open(fm, "w"))
        try:
            CA.carga("C2", [fm], cfg, rango, estricto=False); ok("E1 · carga: %s → se niega" % nombre, False)
        except SystemExit as e:
            ok("E1 · carga: %s → se niega" % nombre, True, str(e)[-90:])

    # 3b · C3: tanda 1 con 4 válidas (la 4.ª con su región en d 0,50–0,54, sin tocar las otras) y una no parseable →
    #      ninguna pose con ≥ 4 votos de región → E0 sin política; tanda 2 con 5 válidas → 9 de 10, k = 8
    t1 = []
    for k, (dl, t) in enumerate(zip((0.0, 0.004, -0.004), objetivos), 1):
        o = SL.c3_buena(dl); o["target_pose"] = dict(zip(P3, t)); o["preferred_pose"] = dict(zip(P3, t)); t1.append(o)
    o = SL.c3_buena(0.0, sin_objetivo=True)
    o["region"]["all"][0]["box"]["est_d"] = [0.50, 0.54]; o["robust_subregion"]["all"][0]["box"]["est_d"] = [0.50, 0.54]
    o["preferred_pose"] = {"est_d": 0.52, "est_l": 0.0, "est_theta": 0.0}
    t1 += [o, json.dumps(SL.c3_buena(0.0))[:-5]]
    rc, c1 = tanda_e1("C3", W3 + "/prep", "C3_t1", t1)
    r = E.escalera_llm("C3", W3 + "/prep", [c1], None, os.path.join(WE, "esc_C3"))
    v1 = json.load(open(os.path.join(c1, "validacion.json")))["validas"]
    ref_t1 = RefC3([LC.parsea(open(os.path.join(c1, "llamada_%d.txt" % k)).read())[0] for k in v1],
                   json.load(open(Sd + "/ccm_sintetico.json"))["grid"], k=4)
    ok("E1 · C3: 4 válidas sin ninguna pose con ≥ 4 votos de región → sin política por el texto y la escalera pide E1",
       rc == 0 and v1 == [1, 2, 3, 4] and ref_t1.sin_politica and r["veredicto"] == "PENDIENTE_E1", (v1, r["veredicto"], r["motivo"]))
    t2 = []
    for k, (dl, t) in enumerate(zip((0.008, 0.002, -0.006, 0.006, 0.0), objetivos), 1):
        o = SL.c3_buena(dl); o["target_pose"] = dict(zip(P3, t)); o["preferred_pose"] = dict(zip(P3, t))
        o["abort_when"] = {"box": {"est_d": [0.40, 0.52 + 0.01 * k]}}
        t2.append(o)
    rc, c2 = tanda_e1("C3", W3 + "/prep", "C3_t2", t2, os.path.join(WE, "esc_C3", "ESCALERA_C3.json"))
    r = E.escalera_llm("C3", W3 + "/prep", [c1], [c2], os.path.join(WE, "esc_C3"))
    fe3 = os.path.join(WE, "esc_C3", "conjunto_E1", "politica_consenso_C3.json")
    ok("E1 · C3: tanda 2 → consenso de las 10 con k = 8 → OK en E1", rc == 0 and r["veredicto"] == "OK" and os.path.exists(fe3),
       (r["veredicto"], r["motivo"]))
    pe3, _, infe3 = CA.carga("C3", [fe3], cfg, rango, estricto=False)
    sal3 = salidas_de(c1, c2)
    ok("E1 · C3: el runtime carga la política E1 (k = 8, n = 10) y rehace sus celdas (ida y vuelta)",
       infe3[0]["k"] == 8 and infe3[0]["n"] == 10 and infe3[0]["ida_y_vuelta"] and len(sal3) == 9, infe3[0]["llamadas_validas"])
    ref8 = RefC3([sal3[k] for k in sorted(sal3)], json.load(open(Sd + "/ccm_sintetico.json"))["grid"], k=8)
    compara(pe3, ref8.decide, est3, mapa, cfg, rango, "E1 · C3 (8 de 10) sobre 3003 estados")
    ref9 = RefC3([sal3[k] for k in sorted(sal3)], json.load(open(Sd + "/ccm_sintetico.json"))["grid"], k=9)
    ok("E1 · C3: «8 de 10» no es la unanimidad de las 9 válidas (la de k = 9 no tiene política)", ref9.sin_politica and not ref8.sin_politica,
       "cruce k=8: %d celdas" % len(ref8.cru))
    compara_episodio(pe3, ref8.decide, (0.65, 0.12, 0.0), mapa, cfg, rango, "E1 · C3 (8 de 10), objetivo acordado %s" % (ref8.t,))

    # 4 · R1 (REVISION_I161_I162): los dos prompts y el mapa, neutros entre dar una posición objetivo y no darla
    sim = ("equally valid answers, and either one must be supported by the records",
           "equally valid answers, and either one must be supported by the map")
    ok("R1 · prompts: la coletilla es simétrica en C2 y en C3 (ya no «only where … support them» / «only if the map supports it»)",
       sim[0] in t2s and sim[1] in t3s and "only where the records support them" not in t2s and "only if the map supports it" not in t3s)
    # (los nombres del mapa los prueba llm/pruebas/prueba_adaptador.py sobre ccm/1 → adapta_ccm, que es de donde salen)

    n_ok = sum(r["pasa"] for r in RES)
    out = dict(hora=subprocess.run(["date", "+%Y-%m-%d %H:%M:%S %Z"], capture_output=True, text=True).stdout.strip(),
               pasan=n_ok, total=len(RES), segundos=round(time.time() - t0, 1), pruebas=RES,
               nota="sintético; los ficheros intermedios se borran al acabar (puente_<sello>/)")
    json.dump(out, open(os.path.join(R, "pruebas", "resultado_puente.json"), "w"), indent=1, ensure_ascii=False, default=str)
    shutil.rmtree(W, ignore_errors=True)
    print("\n%d de %d pasan · %.1f s" % (n_ok, len(RES), time.time() - t0))
    sys.exit(0 if n_ok == len(RES) else 1)


if __name__ == "__main__":
    main()
