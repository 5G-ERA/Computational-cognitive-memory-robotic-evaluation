#!/usr/bin/env python3
"""RONDA 19 (28-nov-2026; runtime_humo/RONDA19.md) · las decisiones D1–D3 del agente principal POR DELEGACIÓN de Adrián (28-nov 09:31;
runtime/DECISIONES_LITERAL_ANCLA.md) y m1, m3 y m4 de REVISION_RONDA18, sobre código y mundos INVENTADOS. Lo usan
pruebas/prueba_ronda19.py (Mac) y el humo de gpuedge. Sin ROS, sin red, sin modelos de lenguaje.

  DEC19 · el fichero literal (b7b47361…35b2) = rt/acta.DECISIONES_LITERAL; las posteriores son RA, I174, L131, D1, D2 y D3, letra por
          letra las viñetas del fichero; D1–D3 con autor «agente principal por delegación de Adrián, 28-nov 09:31» (no Renxi); la
          «correccion» de la I174, SUSTITUIDA por D1 (ya no PENDIENTE); comprueba_posteriores mira D1–D3 por valor.
  H19   · D1 y m1: familia_holm, «fuente» acaba en la cita del §21; «decision» = D1 con su autor; «lectura_del_agente» dicha como tal;
          ningún «PENDIENTE» en Holm.
  S19   · D2 (S19.5–S19.6, el §13.2 por subconjunto en informe_fase8 con filas inventadas que caen en ellos): los tres subconjuntos reconstruyen sus ficheros publicados (sha), con 80, 11 y 10 celdas, disjuntos (y contra el fichero
          en disco si está a mano); una celda cambiada → lo dice; descriptivo_131 sobre filas inventadas: n de celdas y de ensayos
          por subconjunto y métricas sin ninguna p ni Holm; la anchura de puerta, declarada (0,742 m).
  P19   · D3: plan_lazo.planifica con 202 ensayos inventados (un tercio de gpuedge y dos de la A6000): 808 trabajos, 26 lotes, todos
          «RT_gpuedge_», cada ensayo entero en un lote, «maquina» de la recogida conservada y «maquina_fase8» gpuedge;
          bucle_rt.bancos_por_ensayo: las cuatro políticas de cada ensayo en el mismo banco, 8 trabajos por banco en un lote lleno;
          lo fijado manda; dos bancos para un ensayo o uno fuera de rango → ValueError (el bucle PARA 7).
  M19   · m3: rt/metricas.py en REVISADOS_CLAVES y en codigo_clave (cuatro); m4: codigo_distinto con los cuatro iguales → nada, con uno
          cambiado → lo dice; comprueba_evaluacion y escribe_acta lo convierten en PARA (por el código fuente: lo funcional, en el
          E19 de prueba_ronda19 con un acta de evaluación).
  E19   · sobre la salida del E16 (acta de PRUEBA con C3, D4 FALSA): el JSON y el texto del informe con D1 y la sección DESCRIPTIVO, §8;
          EVALUACION_131.json con «subconjuntos_8»; el conjunto, todo de gpuedge.
F = la de ensayo16 (con DEC)."""
import copy, hashlib, json, os, sys, tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import ensayo13 as E13   # noqa: E402

sha = E13.sha
DEC_SHA19 = "5d85a41f20d0d5256dfd349d57c26c80617d5eaf42839d5ef1f26b8f1d529c74"   # RONDA 24 (sólo el DATO): el fichero con la sección del modelo externo y la regla B (antes c92927b7…48a3)
AUTOR = "agente principal por delegación de Adrián, 28-nov 09:31"
CITA_21 = "«Declare C3-A versus C2.5-A as the primary comparison. Apply Holm correction to secondary pairwise comparisons.»"
FAM = ["C2 vs B1", "C2.5 vs B1", "C3 vs B1", "C2.5 vs C2", "C3 vs C2.5", "C3 vs C2"]
SESIONES = os.environ.get("SESIONES_SUMMIT", "")


def _vinetas(ruta):
    """Las viñetas de «Decisiones posteriores» en adelante (como ensayo16.lee_literal), con sus renglones unidos por un espacio."""
    L = open(ruta, encoding="utf-8").read().splitlines()
    j = next(k for k, l in enumerate(L) if l.startswith("Decisiones posteriores"))
    vin = []
    for l in L[j + 1:]:
        if l.startswith("- "):
            vin.append(l[2:].strip())
        elif l.startswith("  ") and vin:
            vin[-1] += " " + l.strip()
    return vin


# ------------------------------------------------------------------------------------------------ DEC19
def decisiones(F, ok):
    sys.path.insert(0, F["RT"])
    from rt import acta as AC   # noqa: E402
    f = F["DEC"]; s = sha(f) if os.path.isfile(f) else None
    ok("DEC19.0 · runtime/DECISIONES_LITERAL_ANCLA.md tiene el sha medido (RONDA 24: 5d85a41f…9c74, con la sección del modelo externo y la regla B) y rt/acta lo fija igual; las fuentes lo nombran",
       s == DEC_SHA19 and AC.DECISIONES_LITERAL.get("sha256") == DEC_SHA19
       and all(DEC_SHA19 in d["fuente"] for d in AC.DECISIONES_EVAL + AC.POSTERIORES_EVAL), (s, AC.DECISIONES_LITERAL))
    vin = _vinetas(f); P = {d["id"]: d for d in AC.POSTERIORES_EVAL}
    ok("DEC19.1 · las posteriores son RA, I174, L131, D1, D2, D3 (RONDA 21: y D3′) y su «texto» es, letra por letra, cada viñeta del fichero",
       [d["id"] for d in AC.POSTERIORES_EVAL] == ["RA", "I174", "L131", "D1", "D2", "D3", "D3′", "K1", "K2", "K3", "K4", "K5", "K6", "RB"]   # RONDA 24: y K1–K6, RB
       and [d["texto"] for d in AC.POSTERIORES_EVAL] == vin,
       [(a == b, a[:50]) for a, b in zip([d["texto"] for d in AC.POSTERIORES_EVAL], vin)])
    ok("DEC19.2 · D1–D3: autor «%s», no Renxi; fecha 28-nov 09:31; la fuente nombra la delegación" % AUTOR,
       all(P[i]["autor"] == AUTOR and "Renxi" not in P[i]["autor"] and P[i]["fecha"] == "2026-11-28 09:31"
           and "delegación de Adrián" in P[i]["fuente"] and "NO son palabra de Renxi" in P[i]["fuente"] for i in ("D1", "D2", "D3")),
       {i: P[i]["autor"] for i in ("D1", "D2", "D3")})
    c = P["I174"].get("correccion") or {}
    ok("DEC19.3 · la «correccion» de la I174 ya no está PENDIENTE: SUSTITUIDA por D1; su texto dice que el «v0.1 §16» no se encontró (m2)",
       c.get("estado", "").startswith("SUSTITUIDA por la decisión D1") and "PENDIENTE" not in json.dumps(P["I174"], ensure_ascii=False)
       and "ningún documento v0.1 con Holm en su §16 se ha encontrado" in c.get("texto", "") and P["I174"]["texto"].startswith("Renxi, 27-nov 12:54 (I174)"), c)
    A = dict(decisiones_posteriores=copy.deepcopy(AC.POSTERIORES_EVAL))
    B = copy.deepcopy(A); B["decisiones_posteriores"][4]["texto"] = B["decisiones_posteriores"][4]["texto"].replace("(80 celdas)", "(81 celdas)")
    Cc = copy.deepcopy(A); Cc["decisiones_posteriores"][3]["autor"] = "Renxi 2026-11-28 09:31"
    Dd = copy.deepcopy(A); Dd["decisiones_posteriores"].pop()
    ok("DEC19.4 · comprueba_posteriores: iguales → nada; D2 con 81 celdas → «D2»; D1 firmada «Renxi» → «D1»; sin D3 → lo dice",
       AC.comprueba_posteriores(A) == [] and "D2" in " ".join(AC.comprueba_posteriores(B)) and "D1" in " ".join(AC.comprueba_posteriores(Cc))
       and AC.comprueba_posteriores(Dd), (AC.comprueba_posteriores(B), AC.comprueba_posteriores(Cc), AC.comprueba_posteriores(Dd)))
    return AC


# ------------------------------------------------------------------------------------------------ H19
def holm(F, ok):
    sys.path.insert(0, F["RT"])
    from rt import metricas as ME   # noqa: E402
    FH = ME.familia_holm({})
    ok("H19.0 · (m1) «fuente» ACABA en la cita literal del §21 (nada de lectura pegada a la cita)",
       FH["fuente"].endswith(CITA_21) and "no hay primaria" not in FH["fuente"], FH["fuente"][-160:])
    ok("H19.1 · (D1) «decision» = D1 letra por letra, con su autor y el sha del fichero literal; m 6, la familia, «primaria» None",
       ME.TEXTO_D1 in FH["decision"] and AUTOR in FH["decision"] and DEC_SHA19 in FH["decision"] and FH["m"] == 6
       and FH["familia"] == FAM and FH["primaria"] is None and FH["primaria_real"] == "C3-A vs C2.5-A", FH.get("decision"))
    ok("H19.2 · la lectura del agente va aparte y dice que lo es; la familia de 3, SUSTITUIDA por D1; ningún «PENDIENTE» en Holm",
       FH["lectura_del_agente"].startswith("lectura del agente") and "SUSTITUIDA por la decisión D1" in FH["correccion_del_agente"]
       and "PENDIENTE" not in json.dumps(FH, ensure_ascii=False), {k: FH[k][:120] for k in ("lectura_del_agente", "correccion_del_agente")})


# ------------------------------------------------------------------------------------------------ S19
def subconjuntos(F, ok):
    sys.path.insert(0, F["RT"])
    from rt import metricas as ME   # noqa: E402
    S = {s["id"]: s for s in ME.SUBCONJUNTOS_8}
    ok("S19.0 · (D2) tres subconjuntos, 80 / 11 / 10 celdas, disjuntos, y cada tupla reconstruye su fichero publicado (sha)",
       ME.comprueba_subconjuntos_8() == [] and [len(S[i]["celdas"]) for i in ("posicion_no_vista", "sesgo_localizacion_no_visto", "rumbo_no_visto")]
       == [80, 11, 10], ME.comprueba_subconjuntos_8())
    en_disco = []
    for s in ME.SUBCONJUNTOS_8:
        r = os.path.join(SESIONES, s["fichero"]) if SESIONES else None
        en_disco.append(None if not r or not os.path.isfile(r) else (sha(r) == s["sha256"] and
                        [l for l in open(r).read().split("\n") if l] == [str(c) for c in s["celdas"]]))
    ok("S19.1 · contra los ficheros en disco, si están (SESIONES_SUMMIT): mismo sha y mismas celdas (None = no están en esta máquina)",
       all(x in (True, None) for x in en_disco), en_disco)
    viejo = ME.SUBCONJUNTOS_8
    try:
        ME.SUBCONJUNTOS_8 = (dict(viejo[0], celdas=viejo[0]["celdas"][:-1] + (999,)),) + tuple(viejo[1:])
        m1 = ME.comprueba_subconjuntos_8()
        ME.SUBCONJUNTOS_8 = (viejo[0], dict(viejo[1], celdas=viejo[1]["celdas"][:-1] + (viejo[0]["celdas"][0],)), viejo[2])
        m2 = ME.comprueba_subconjuntos_8()
        try:
            ME.subconjuntos_8(); p3 = False
        except ValueError:
            p3 = True
    finally:
        ME.SUBCONJUNTOS_8 = viejo
    ok("S19.2 · una celda cambiada → «no reconstruyen»; una celda en dos subconjuntos → lo dice; subconjuntos_8 entonces PARA (ValueError)",
       any("no reconstruyen" in x for x in m1) and any("otro subconjunto" in x for x in m2) and p3, (m1, m2))
    # filas inventadas: 3 celdas de posición no vista (2 ensayos cada una), 1 de rumbo y 2 de fuera
    cel = ["30", "30", "31", "31", "404", "404", "0", "0", "5", "6"]
    y = [1, 0, 1, 1, 0, 1, 1, 0, 1, 0]; a = {"B1": [1] * 10, "C2": [1, 0, 1, 0, 0, 1, 1, 1, 0, 0], "C2.5": [1, 0, 1, 1, 0, 0, 1, 0, 1, 1]}
    D = ME.descriptivo_131(y, a, p_c25=[.9, .1, .8, .7, .2, .4, .9, .3, .6, .6], cat=None, celda=cel)
    X = D["por_subconjunto"]
    txt = json.dumps(D, ensure_ascii=False)
    ok("S19.3 · descriptivo_131: posición no vista 3 celdas / 6 ensayos, sesgo 0 / 0 (sin métricas), rumbo 1 / 2; ninguna p, ningún Holm",
       (X["posicion_no_vista"]["n_celdas_presentes"], X["posicion_no_vista"]["n_ensayos"]) == (3, 6)
       and (X["sesgo_localizacion_no_visto"]["n_ensayos"], X["sesgo_localizacion_no_visto"]["offline"]) == (0, None)
       and (X["rumbo_no_visto"]["n_celdas_presentes"], X["rumbo_no_visto"]["n_ensayos"]) == (1, 2)
       and X["posicion_no_vista"]["offline"]["C2"]["n"] == 6 and '"p"' not in txt and "p_holm" not in txt and "rechaza" not in txt,
       {k: (v["n_celdas_presentes"], v["n_ensayos"]) for k, v in X.items()})
    ok("S19.4 · la anchura de puerta, declarada: no variada, 0,742 m, sin subconjunto; el rótulo dice «DESCRIPTIVO, §8» y «sin pruebas ni Holm»",
       D["anchura_puerta"]["subconjunto"] is None and "0,742 m" in D["anchura_puerta"]["declaracion"]
       and D["rotulo"].startswith("DESCRIPTIVO, §8") and "sin pruebas ni Holm" in D["rotulo"], D["anchura_puerta"])


def subconjuntos_132(F, ok):
    """S19.5–S19.6: el §13.2 por subconjunto (informe_fase8.subconjuntos_132 y texto_8) con filas INVENTADAS cuyas celdas SÍ están en
    los subconjuntos (en el E16 la D4 FALSA no cae en ninguno y la sección sale con 0)."""
    sys.path.insert(0, F["RT"])
    from rt import metricas as ME   # noqa: E402
    import importlib.util
    sp = importlib.util.spec_from_file_location("informe_fase8_e19", os.path.join(F["RT"], "informe_fase8.py"))
    IN = importlib.util.module_from_spec(sp); sp.loader.exec_module(IN); IN.ME = ME
    cel = {"e1": 30, "e2": 30, "e3": 404, "e4": 0, "e5": 0, "e6": 5}      # posición no vista: 30 y 404 (3 ensayos); rumbo: 0 (2); 5, fuera
    exito = {"B1": [1, 0, 1, 1, 0, 1], "C2": [1, 1, 0, 0, 0, 1], "C2.5": [0, 0, 1, 1, 1, 1], "C3": [1, 1, 1, 0, 0, 0]}
    filas = []
    for p, xs in exito.items():
        for (t, c), x in zip(sorted(cel.items()), xs):
            filas.append(dict(trial_id=t, celda=c, politica=p, fallo_politica=0, exito_seguro=x, t_cruce=8.0 if x else None, holgura_min=0.03,
                              n_recolocaciones=0, n_replanificaciones=1, n_recuperaciones=0, n_oscilaciones=0, choque_o_parada=0,
                              choque_al_colocar=0, abortado=0 if x else 1, motivo_fin="Cross" if x else "Abort (política)", categoria=None,
                              excluido=False, motivo_exclusion=None))
    X = IN.subconjuntos_132(filas, filas, 50)["por_subconjunto"]
    P = X["posicion_no_vista"]; Rr = X["rumbo_no_visto"]; Sg = X["sesgo_localizacion_no_visto"]
    ok("S19.5 · subconjuntos_132: posición no vista 2 celdas / 3 ensayos / 3 comunes, con lazo de las cuatro (n 3, éxito de B1 = 2/3); rumbo "
       "1 / 2; sesgo 0 (sin lazo); ninguna p ni Holm",
       (P["n_celdas_presentes"], P["n_ensayos"], P["n_comunes"]) == (2, 3, 3) and all(P["lazo"][p]["n"] == 3 for p in exito)
       and abs(P["lazo"]["B1"]["exito_seguro"]["media"] - 2 / 3) < 1e-12 and (Rr["n_celdas_presentes"], Rr["n_ensayos"]) == (1, 2)
       and abs(Rr["lazo"]["C2.5"]["exito_seguro"]["media"] - 1.0) < 1e-12
       and Sg["n_ensayos"] == 0 and Sg["lazo"] is None and "p_holm" not in json.dumps(X) and '"p":' not in json.dumps(X),
       {k: (v["n_celdas_presentes"], v["n_ensayos"], v["n_comunes"]) for k, v in X.items()})
    out = []
    I = dict(resultado=dict(subconjuntos_8=IN.subconjuntos_132(filas, filas, 50)), politicas=["B1", "C2", "C2.5", "C3"], seccion_13_1=None)
    IN.texto_8(I, out.append, lambda i: None)
    t = "\n".join(out)
    ok("S19.6 · texto_8: la sección APARTE con los tres, sus n y la media de éxito (B1 2/3 en posición no vista); sin §13.1 lo dice",
       "===== DESCRIPTIVO, §8" in t and "2 celdas y 3 ensayos del diseño · 3 ensayos comunes" in t and "§13.2 B1    n 3 · éxito seguro 0.666" in t
       and "§13.1: no está en este informe" in t and "0,742 m" in t, t[:900])


# ------------------------------------------------------------------------------------------------ P19
def plan(F, ok):
    import importlib.util
    def mod(n, r):
        s = importlib.util.spec_from_file_location(n, r); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
    PL = mod("plan_lazo_e19", os.path.join(F["RT"], "plan_lazo.py"))
    sys.path.insert(0, F["RT"]); BU = mod("bucle_rt_e19", os.path.join(F["RT"], "bucle_rt.py"))
    ent = [dict(trial_id="RC_x_%03d" % i, particion="D4", maquina="gpuedge" if i % 3 == 0 else "a6000", semilla=i) for i in range(202)]
    L, Lo = PL.planifica(ent)
    todos = [x for v in Lo.values() for x in v]
    lote_de = {}
    for lote, v in Lo.items():
        for x in v:
            lote_de.setdefault(PL.ensayo_de(x[0]), set()).add(lote)
    # RONDA 21: D3 está SUSTITUIDA por D3′ (dos máquinas); P19.0 y P19.1 comprueban ahora lo de D3′ que sigue de D3 (sólo las condiciones)
    ok("P19.0 · (D3′, sustituye a D3) 202 ensayos → 808 trabajos; lotes de gpuedge (≤ 32, ensayos enteros de 8) y de la A6000 (≤ 64, de 16)",
       len(todos) == 808 == len(L) and all(k.startswith("RT_gpuedge_L") or k.startswith("RT_a6000_L") for k in Lo)
       and all(len(v) <= (32 if "gpuedge" in k else 64) and len(v) % 4 == 0 for k, v in Lo.items()), (len(todos), len(Lo), sorted({len(v) for v in Lo.values()})))
    ok("P19.1 · cada ensayo ENTERO (sus cuatro políticas) en un solo lote; la lista conserva «maquina» de la recogida y «maquina_fase8» es la de su lote",
       all(len(v) == 1 for v in lote_de.values()) and len(lote_de) == 202
       and all(e["maquina_fase8"] in next(iter(lote_de[e["trial_id_d4"]])) and e["maquina"] == ("gpuedge" if int(e["trial_id_d4"][-3:]) % 3 == 0 else "a6000") for e in L.values()), "")
    L2, Lo2 = PL.planifica(list(reversed(ent)))
    ok("P19.2 · determinista (otro orden de entrada → mismas listas y mismos lotes) y el orden de las políticas, mezclado dentro del lote",
       L2 == L and Lo2 == Lo and len({tuple(PL.ensayo_de(x[0]) for x in v[:4]) for v in Lo.values()}) > 1
       and any([x[0].split("__")[0] for x in v[:4]] != ["RT_B1", "RT_C2", "RT_C25", "RT_C3"] for v in Lo.values()), "")
    mal = []
    for lote, v in Lo.items():
        nb = 4 if "gpuedge" in lote else 8                                 # RONDA 21 (D3′): 8 bancos en la A6000
        bd = BU.bancos_por_ensayo(v, nb)
        for e in {PL.ensayo_de(x[0]) for x in v}:
            if len({bd[x[0]] for x in v if PL.ensayo_de(x[0]) == e}) != 1:
                mal.append((lote, e))
        if len(v) == 8 * nb and sorted(list(bd.values()).count(k) for k in range(1, nb + 1)) != [8] * nb:
            mal.append((lote, "reparto"))
    ok("P19.3 · bucle_rt.bancos_por_ensayo: en todos los lotes, las cuatro políticas de cada ensayo en el MISMO banco; 8 trabajos por banco en un lote lleno",
       not mal, mal[:4])
    v = Lo["RT_gpuedge_L01"]; e0 = PL.ensayo_de(v[0][0]); otra = [x[0] for x in v if PL.ensayo_de(x[0]) == e0][1]
    bd = BU.bancos_por_ensayo(v, 4, {otra: 3}); bd2 = BU.bancos_por_ensayo(v, 2)
    try:
        BU.bancos_por_ensayo(v, 4, {v[0][0]: 1, otra: 2}); r1 = False
    except ValueError:
        r1 = True
    try:
        BU.bancos_por_ensayo(v, 2, {otra: 4}); r2 = False
    except ValueError:
        r2 = True
    ok("P19.4 · lo fijado (ya guardado o repetición) manda para todo su ensayo; con 2 bancos siguen juntas; dos bancos para un ensayo o uno "
       "fuera de los de ahora → ValueError",
       all(bd[x[0]] == 3 for x in v if PL.ensayo_de(x[0]) == e0) and r1 and r2
       and all(len({bd2[x[0]] for x in v if PL.ensayo_de(x[0]) == e}) == 1 for e in {PL.ensayo_de(x[0]) for x in v}), "")
    src = open(os.path.join(F["RT"], "bucle_rt.py"), encoding="utf-8").read()
    ok("P19.5 · el bucle reparte con bancos_por_ensayo (y PARA 7 si no se puede), pasa lo guardado y repite cada ensayo en el banco donde corrió",
       "bd = bancos_por_ensayo(trabajos, n, fijos)" in src and "colas = [[t for t in trabajos if bd[t[0]] == k]" in src
       and "self.fijos_d3 = {t[0]: asig[t[0]][0] for t in rep}" in src and "asig2 = self.corre(rep, n, et)" in src
       and "self.fijos_d3 = fijos" in src and 'getattr(self, "fijos_d3", None)' in src
       and "colas = [trabajos[i::n] for i in range(n)]" not in src, "")


# ------------------------------------------------------------------------------------------------ M19
def revisados(F, ok):
    sys.path.insert(0, F["RT"])
    from rt import acta as AC   # noqa: E402
    ok("M19.0 · (m3) REVISADOS_CLAVES son cuatro, con rt/metricas.py", list(AC.REVISADOS_CLAVES) ==
       ["rt/acta.py", "informe_fase8.py", "d4/lector_d4.py", "rt/metricas.py"], AC.REVISADOS_CLAVES)
    with tempfile.TemporaryDirectory(prefix="r19m_") as T:
        rt = os.path.join(T, "rt_runtime"); os.makedirs(os.path.join(rt, "rt")); os.makedirs(os.path.join(T, "d4"))
        fs = {"rt/acta.py": os.path.join(rt, "rt", "acta.py"), "informe_fase8.py": os.path.join(rt, "informe_fase8.py"),
              "d4/lector_d4.py": os.path.join(T, "d4", "lector_d4.py"), "rt/metricas.py": os.path.join(rt, "rt", "metricas.py")}
        for k, r in fs.items():
            open(r, "w").write("# %s inventado\n" % k)
        def acta_con(rv):
            f = os.path.join(T, "revisados.json")
            json.dump(dict(esquema=AC.REVISADOS_ESQUEMA, ronda="19", fuente="prueba", revisados=rv), open(f, "w"), sort_keys=True)
            return dict(_dir=T, rt="rt_runtime", revisados=dict(fichero="revisados.json", sha256=sha(f)), ficheros={"revisados.json": sha(f)})
        bien = {k: sha(r) for k, r in fs.items()}
        A1 = acta_con(bien); c1 = AC.codigo_clave(A1); d1 = AC.codigo_distinto(A1); L1 = AC.lineas_codigo_clave(A1)
        A2 = acta_con(dict(bien, **{"rt/metricas.py": "0" * 64})); d2 = AC.codigo_distinto(A2)
        A3 = acta_con({k: v for k, v in bien.items() if k != "rt/metricas.py"}); i3, m3 = AC.revisados(A3)
    ok("M19.1 · (m3) codigo_clave da cuatro (rt/metricas.py incluido) y el resumen imprime cuatro «= el revisado»; un fichero con tres → no vale",
       [n for n, _, _, _ in c1] == list(AC.REVISADOS_CLAVES) and sum("= el revisado en la ronda 19" in l for l in L1) == 4 and m3,
       (L1, m3))
    ok("M19.2 · (m4) codigo_distinto: los cuatro iguales → nada; rt/metricas.py cambiado → lo dice", d1 == [] and len(d2) == 1
       and d2[0].startswith("rt/metricas.py"), (d1, d2))
    a = open(os.path.join(F["RT"], "rt", "acta.py"), encoding="utf-8").read(); e = open(os.path.join(F["RT"], "escribe_acta.py"), encoding="utf-8").read()
    ok("M19.3 · (m4) comprueba_evaluacion convierte codigo_distinto en PARA (todas las puertas de una evaluación) y escribe_acta para ANTES de escribir",
       "cc = codigo_distinto(A)" in a and "código clave ≠ el revisado (m4: en una evaluación PARA)" in a
       and "cc = AC.codigo_distinto(" in e and e.index("cc = AC.codigo_distinto(") < e.index("json.dump(A, open(a.salida"), "")


# ------------------------------------------------------------------------------------------------ E19
def sobre_e16(out, ok):
    I = (out or {}).get("I") or {}; o = (out or {}).get("o") or ""; W = (out or {}).get("W") or {}
    H = (I.get("resultado") or {}).get("holm") or {}
    ok("E19.0 · el JSON del informe del E16: Holm con «decision» D1, la familia de 3 SUSTITUIDA, nada PENDIENTE; las 6 hechas",
       "D1 · En simulación no hay comparación primaria" in (H.get("decision") or "") and "SUSTITUIDA" in (H.get("correccion_del_agente") or "")
       and "PENDIENTE" not in json.dumps(H, ensure_ascii=False) and H.get("hechas") == FAM, {k: str(H.get(k))[:80] for k in ("decision", "hechas")})
    X = (I.get("resultado") or {}).get("subconjuntos_8") or {}
    ok("E19.1 · el JSON lleva el §13.2 de los tres subconjuntos del §8 (con n de celdas, de ensayos y de comunes) y la anchura declarada",
       sorted((X.get("por_subconjunto") or {})) == sorted(["posicion_no_vista", "sesgo_localizacion_no_visto", "rumbo_no_visto"])
       and all(isinstance(v.get("n_ensayos"), int) and isinstance(v.get("n_comunes"), int) for v in X["por_subconjunto"].values())
       and "0,742 m" in ((X.get("anchura_puerta") or {}).get("declaracion") or ""), {k: (v.get("n_ensayos"), v.get("n_comunes"))
                                                                                   for k, v in (X.get("por_subconjunto") or {}).items()})
    S1 = ((I.get("seccion_13_1") or {}).get("subconjuntos_8") or {})
    ok("E19.2 · y el §13.1 de los subconjuntos, de EVALUACION_131.json, con las dos lecturas",
       sorted(S1.get("por_subconjunto") or {}) == sorted(X.get("por_subconjunto") or {})
       and all(sorted(v.get("lecturas") or {}) == ["politica", "runtime"] or v.get("n_ensayos") == 0 for v in S1["por_subconjunto"].values()),
       {k: (v.get("n_ensayos"), sorted(v.get("lecturas") or {})) for k, v in (S1.get("por_subconjunto") or {}).items()})
    parte = o.split("===== DESCRIPTIVO, §8")[1] if "===== DESCRIPTIVO, §8" in o else ""
    ok("E19.3 · el texto: sección APARTE «DESCRIPTIVO, §8 … sin pruebas ni Holm», con los tres y la anchura; en ella, ninguna p ni Holm",
       parte and all(x in parte for x in ("posición no vista", "sesgo de localización no visto", "rumbo no visto", "anchura de puerta",
                                         "§13.2 B1", "§13.1 [politica]"))
       and "sin pruebas ni Holm" in o and "p Holm" not in parte and " p " not in parte.replace("prec.", ""), parte[:600])
    ok("E19.4 · el texto de Holm: «DECISIÓN D1 (decisión posterior D1 del acta, agente principal por delegación …)», la familia de 3 SUSTITUIDA, "
       "nada de «PENDIENTE DE QUE RENXI»",
       "DECISIÓN D1 (decisión posterior D1 del acta, %s)" % AUTOR in o and "SUSTITUIDA por D1" in o and "PENDIENTE DE QUE RENXI" not in o,
       [l for l in o.splitlines() if "D1" in l or "PENDIENTE" in l][:6])
    ok("E19.5 · (D3′, sustituye a D3) el conjunto del E16 es de las DOS máquinas (máquinas del informe = [a6000, gpuedge]) y las posteriores llevan D1–D3′",
       I.get("maquinas") == ["a6000", "gpuedge"] and [d["id"] for d in I.get("posteriores") or []] == ["RA", "I174", "L131", "D1", "D2", "D3", "D3′", "K1", "K2", "K3", "K4", "K5", "K6", "RB"],   # RONDA 24: y K1–K6, RB
       (I.get("maquinas"), [d["id"] for d in I.get("posteriores") or []]))
