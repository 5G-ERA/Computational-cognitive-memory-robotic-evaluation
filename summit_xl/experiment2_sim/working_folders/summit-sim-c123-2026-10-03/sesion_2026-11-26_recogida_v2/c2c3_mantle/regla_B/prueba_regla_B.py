#!/usr/bin/env python3
"""Regla B (PROPUESTA) · prueba del validador: el llm_comun de staging_antes frente al de staging · 28-nov-2026.

  nice -n 15 /usr/bin/python3 -B prueba_regla_B.py [--antes DIR_LLM] [--despues DIR_LLM] [--fuzz N]
      → prueba_regla_B_RESULTADO.json (y prueba_regla_B_datos/: dos mapas SINTÉTICOS para C3)

Regla B: en relationships[*].variables de C2 se admiten los DOCE nombres del «Data dictionary» del prompt de C2 (los nueve
de estado + id, success, failure_category). En las condiciones (cross_when, abort_when, target_rules[*].when) no cambia
nada: sólo las nueve de VARS_C2. C3 no cambia en nada.

TODO es sintético: las salidas «del modelo», las vistas y los mapas salen de llm/pruebas/sintetico.py (semilla fija) y de
lo que se fabrica aquí. No se abre ninguna salida real de ningún modelo, no se llama a nada y no hay red. Del prompt real
de C2 (c2_preparado/prep_C2_v2) sólo se leen sistema.txt y las líneas 1 a 28 de usuario.txt (el diccionario y la
cabecera; los registros no), más su sha256 y el manifiesto.

Cada copia se carga por su ruta (llm_comun, corre_llm y pruebas/sintetico atados entre sí) y se apunta su ruta y su
sha256: lo que se compara es corre_llm.valida_uno de cada copia, que es lo que ejecuta `corre_llm.py valida`.
"""
import argparse, ast, copy, hashlib, importlib.util, itertools, json, random, re, subprocess, sys, time
from pathlib import Path

RB = Path(__file__).resolve().parent
V2 = RB.parents[1]                                           # sesion_2026-11-26_recogida_v2
PREP_C2 = V2 / "c2_preparado" / "prep_C2_v2"                 # el prompt REAL de C2 (sólo cabecera y diccionario)
MANTLE_COMUN = V2 / "c2c3_mantle" / "guiones" / "mantle_comun.py"
SHA_MENSAJES_C2 = "fdb7dd9ee77cd728faf657fd70211d4a0ff61ab613aa863906b6bf26f61dd8c1"   # mantle_comun.PREPS["C2"]
SHA_VIVO = "fcd367986ce196b5b501b5a9b253344f5e6c25d428163c7684e38eab2a90e9f8"          # llm_comun.py vivo (regla A)
NUEVE = ("est_d", "est_l", "est_theta", "cov_xx", "cov_xy", "cov_yy", "cov_yawyaw", "left_clearance", "right_clearance")
NUEVOS = ("id", "success", "failure_category")
DOCE = ("id",) + NUEVE + ("success", "failure_category")
RX_REL_NUEVO = re.compile(r"relationships\[(\d+)\]: «(id|success|failure_category)»")
RES = []


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def hora():
    return subprocess.run(["date", "+%Y-%m-%d %H:%M:%S %Z"], capture_output=True, text=True).stdout.strip()


def ok(grupo, nombre, cond, detalle=""):
    RES.append({"grupo": grupo, "prueba": nombre, "pasa": bool(cond), "detalle": str(detalle)[:400]})
    print(("PASA   " if cond else "NO PASA") + "  [%s] %s" % (grupo, nombre) + ("" if cond else "  · %s" % str(detalle)[:300]),
          flush=True)


# ------------------------------------------------------------------ carga de cada copia, por su ruta
def carga_copia(nombre, llm_dir):
    """(L, C, S) = llm_comun, corre_llm y pruebas/sintetico de UNA copia, atados entre sí: C.L y S.L son ESE llm_comun."""
    llm_dir = Path(llm_dir).resolve()
    quita = ("llm_comun", "corre_llm", "sintetico")
    viejo = {k: sys.modules.pop(k, None) for k in quita}
    ruta0 = list(sys.path)

    def mod(alias, fichero, registra=None):
        spec = importlib.util.spec_from_file_location(alias, str(fichero))
        m = importlib.util.module_from_spec(spec)
        if registra:
            sys.modules[registra] = m                  # corre_llm y sintetico hacen «import llm_comun as L»: reciben éste
        spec.loader.exec_module(m)
        return m
    try:
        L = mod("llm_comun_" + nombre, llm_dir / "llm_comun.py", registra="llm_comun")
        C = mod("corre_llm_" + nombre, llm_dir / "corre_llm.py")
        S = mod("sintetico_" + nombre, llm_dir / "pruebas" / "sintetico.py")
    finally:
        sys.path[:] = ruta0
        for k in quita:
            sys.modules.pop(k, None)
        for k, v in viejo.items():
            if v is not None:
                sys.modules[k] = v
    if C.L is not L or S.L is not L:
        sys.exit("la copia %s no quedó atada a su propio llm_comun" % nombre)
    return L, C, S


def valida(C, cond, salida, ctx):
    """Lo que hace `corre_llm.py valida` con una salida: {codigo, motivo, via, detalle}. Una excepción que no sea el
    Rechazo del validador se apunta como EXCEPCION (no debe darse nunca)."""
    texto = salida if isinstance(salida, str) else json.dumps(salida)
    try:
        v, _ = C.valida_uno(cond, texto, ctx)
        return {"codigo": v["codigo"], "motivo": v["motivo"], "via": v["via"], "detalle": v["detalle"]}
    except Exception as e:                                       # noqa: BLE001
        return {"codigo": "EXCEPCION", "motivo": "%s: %s" % (type(e).__name__, e), "via": None, "detalle": None}


def ctx_c2(L, C, d2a):
    """El contexto de corre_llm.contexto_c2, en memoria: la entrada (las claves que ve C2, por id), su caja probada y el
    relleno. Igual que prepara-c2 cuando el conjunto cabe entero (orden = id) + contexto_c2."""
    entrada = [json.loads(json.dumps({k: r[k] for k in C.CLAVES_ENTRADA_C2})) for r in sorted(d2a, key=lambda r: r["id"])]
    caja = json.loads(json.dumps(L.caja_probada(entrada)))
    return {"caja": caja, "relleno": L.Relleno(entrada, caja), "ids": [r["id"] for r in entrada], "entrada": entrada}


def cond_de(nombre, forma):
    if forma == "cmp":
        return {"cmp": {"var": nombre, "op": ">", "value": 0}}
    if forma == "lin":
        return {"lin": {"terms": {nombre: 1.0}, "abs": False, "op": ">", "value": 0}}
    return {"box": {nombre: [0, 1]}}


# ------------------------------------------------------------------ AST: qué cambia entre los dos ficheros
def modulo(src):
    """(T, top, textos): árbol, {nombre de primer nivel: [índices de sentencia]} y el texto exacto de cada sentencia."""
    T = ast.parse(src)
    top = {}
    for i, st in enumerate(T.body):
        nombres = set()
        if isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            nombres.add(st.name)
        elif isinstance(st, (ast.Import, ast.ImportFrom)):
            nombres |= {(a.asname or a.name).split(".")[0] for a in st.names}
        else:
            for n in ast.walk(st):
                if isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Store, ast.Del)):
                    nombres.add(n.id)
        for x in nombres:
            top.setdefault(x, []).append(i)
    return T, top, [ast.get_source_segment(src, st) for st in T.body]


def cierre(T, top, raices):
    C, cola = set(), list(raices)
    while cola:
        x = cola.pop()
        if x in C or x not in top:
            continue
        C.add(x)
        for i in top[x]:
            for n in ast.walk(T.body[i]):
                if isinstance(n, ast.Name) and n.id in top and n.id not in C:
                    cola.append(n.id)
    return C


def texto_cierre(T, top, textos, raices):
    C = cierre(T, top, raices)
    return C, {x: [textos[i] for i in top[x]] for x in sorted(C)}


RAICES_C3 = ("valida_c3", "decide_c3", "ConsensoC3", "REGLA_C3", "CODIGOS_C3", "CODIGOS_C3_RETIRADOS", "C3_CLAVES",
             "C3_PERMITIDAS", "celdas_c3", "recorta_c3", "mascaras_c3_sin_recorte", "carga_ccm", "parsea",
             "comprueba_escalon", "ESCALONES_CONSENSO", "VARS_C3", "SinConsenso", "VERSION_SEMANTICA", "consenso_estado",
             "Rejilla", "componentes", "rasteriza", "escanea_claves", "analiza_cond", "evalua", "mediana", "DEFECTOS")
# lo que el lazo cerrado EJECUTA de C2 (rt/carga.py y rt/politicas.py: cargar la política y decidir), sin valida_c2
RAICES_C2_EJECUCION = ("decide_c2", "ConsensoC2", "REGLA_C2", "parsea", "comprueba_escalon", "ESCALONES_CONSENSO",
                       "VARS_C2", "SinConsenso", "VERSION_SEMANTICA", "caja_probada", "objetivo_c2", "consenso_estado",
                       "en_caja", "evalua", "analiza_cond", "Relleno")
# las raíces con que rt/procedencia.LLM_COMUN_EQUIVALENTES["C2"] compara dos llm_comun (LLM_C2_RAICES, ronda 15)
RAICES_C2_PROCEDENCIA = ("valida_c2", "decide_c2", "ConsensoC2", "REGLA_C2", "CODIGOS_C2", "C2_CLAVES", "parsea",
                         "comprueba_escalon", "ESCALONES_CONSENSO", "VARS_C2", "SinConsenso", "VERSION_SEMANTICA",
                         "caja_probada", "objetivo_c2")


# ------------------------------------------------------------------ fuzz diferencial de C2
BOLSA_MALOS = ["door_width", "success_label", "approach_velocity", "angular_velocity", "true_d", "Success", "", "est_D",
               "label", "success ", "failure category"]
BOLSA_RAROS = [3, 3.5, True, None, ["est_d"], {"a": 1}, [], {}, ["success"], {"success": 1}, 0, False]


def muta(rng, base):
    o = copy.deepcopy(base)
    rels = []
    for _ in range(rng.choice([0, 1, 1, 2, 3])):
        vs = []
        for _ in range(rng.choice([0, 1, 2, 3, 4])):
            x = rng.random()
            if x < 0.45:
                vs.append(rng.choice(NUEVE))
            elif x < 0.75:
                vs.append(rng.choice(NUEVOS))
            elif x < 0.90:
                vs.append(rng.choice(BOLSA_MALOS))
            else:
                vs.append(copy.deepcopy(rng.choice(BOLSA_RAROS)))
        rels.append({"variables": vs, "description": "synthetic"})
    o["relationships"] = rels
    y = rng.random()
    if y < 0.03 and rels:
        rels[0]["description"] = 5
    elif y < 0.06 and rels:
        rels[0]["variables"] = "est_d"
    elif y < 0.08:
        o["relationships"] = {"variables": ["success"]}
    elif y < 0.10 and rels:
        rels[-1]["extra"] = 1
    if rng.random() < 0.12:
        campo = rng.choice(["cross", "abort", "regla"])
        c = cond_de(rng.choice(list(NUEVOS) + BOLSA_MALOS[:4] + list(NUEVE[:2])), rng.choice(["cmp", "lin", "box"]))
        if campo == "cross":
            o["cross_when"] = {"all": [o["cross_when"], c]}
        elif campo == "abort":
            o["abort_when"] = {"any": [o["abort_when"], c]}
        else:
            o["target_rules"] = [{"when": c, "target": None}]
    w = rng.random()
    if w < 0.05:
        o["default_target"] = {"est_d": 0.70, "est_l": 0.5, "est_theta": 0.0}                       # FUERA_DE_RANGO
    elif w < 0.10:
        o["default_target"] = {"est_d": 0.70, "est_l": 0.0, "est_theta": 15.0}                      # INTERFAZ
    elif w < 0.15:
        o["cross_when"] = {"all": [o["cross_when"], {"cmp": {"var": "left_clearance", "op": ">=", "value": 0.005}}]}
    elif w < 0.18:
        o["inflation_radius"] = 0.1                                                                 # MODIFICA_B1
    elif w < 0.20:
        del o["limitations"]                                                                        # ESQUEMA
    elif w < 0.22:
        o["evidence"] = [{"claim": 1, "record_ids": []}]                                            # ESQUEMA (después)
    return o


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--antes", default=str(RB / "staging_antes" / "llm"))
    ap.add_argument("--despues", default=str(RB / "staging" / "llm"))
    ap.add_argument("--fuzz", type=int, default=4000)
    a = ap.parse_args()
    t0 = time.time()
    La, Ca, Sa = carga_copia("antes", a.antes)
    Ld, Cd, Sd = carga_copia("despues", a.despues)
    fa, fd = Path(La.__file__).resolve(), Path(Ld.__file__).resolve()
    mods = {"antes": {"llm_comun": str(fa), "sha256": sha(fa), "corre_llm": str(Path(Ca.__file__).resolve()),
                      "corre_llm_sha256": sha(Ca.__file__)},
            "despues": {"llm_comun": str(fd), "sha256": sha(fd), "corre_llm": str(Path(Cd.__file__).resolve()),
                        "corre_llm_sha256": sha(Cd.__file__)}}
    print(json.dumps(mods, indent=1), flush=True)

    # ------------------------------------------------------------ 0 · qué se ha cargado
    g = "0 módulos"
    ok(g, "«antes» es el llm_comun de staging_antes y tiene el sha del vivo (fcd36798…)",
       fa == (Path(a.antes).resolve() / "llm_comun.py") and mods["antes"]["sha256"] == SHA_VIVO, mods["antes"])
    ok(g, "«después» es el llm_comun de staging y NO tiene el sha del vivo",
       fd == (Path(a.despues).resolve() / "llm_comun.py") and mods["despues"]["sha256"] != SHA_VIVO and fa != fd,
       mods["despues"])
    ok(g, "corre_llm.py y pruebas/sintetico.py son idénticos en las dos copias (sólo cambia llm_comun.py)",
       mods["antes"]["corre_llm_sha256"] == mods["despues"]["corre_llm_sha256"] and sha(Sa.__file__) == sha(Sd.__file__))
    ok(g, "cada corre_llm valida con SU llm_comun (C.L es el módulo de su copia)", Ca.L is La and Cd.L is Ld and La is not Ld)

    # ------------------------------------------------------------ 1 · la constante y el prompt
    g = "1 diccionario"
    ok(g, "VARS_C2 no cambia: las nueve variables de estado, en su orden", tuple(La.VARS_C2) == NUEVE == tuple(Ld.VARS_C2))
    ok(g, "«antes» no tiene DICC_C2; «después» sí, y es una tupla de 12 nombres distintos",
       not hasattr(La, "DICC_C2") and isinstance(getattr(Ld, "DICC_C2", None), tuple) and len(Ld.DICC_C2) == 12
       and len(set(Ld.DICC_C2)) == 12)
    ok(g, "DICC_C2 = id + VARS_C2 + success + failure_category", tuple(Ld.DICC_C2) == DOCE == ("id",) + tuple(Ld.VARS_C2)
       + ("success", "failure_category"), getattr(Ld, "DICC_C2", None))
    ok(g, "DICC_C2 = las columnas y el diccionario que corre_llm escribe en el prompt (COLUMNAS, DICC_EN)",
       tuple(Ld.DICC_C2) == tuple(Cd.COLUMNAS) == tuple(Cd.DICC_EN) == tuple(Ca.COLUMNAS))
    with open(PREP_C2 / "usuario.txt", encoding="utf-8") as f:
        cab = [x.rstrip("\n") for x in itertools.islice(f, 28)]          # SÓLO las líneas 1 a 28: los registros no se leen
    dic = [re.match(r"- ([A-Za-z_]+): ", x).group(1) for x in cab[1:13]]
    ok(g, "prompt REAL de C2 (usuario.txt, líneas 2–13): el «Data dictionary» tiene esos doce nombres, en ese orden",
       cab[0].startswith("Data dictionary") and tuple(dic) == tuple(Ld.DICC_C2), dic)
    ok(g, "prompt REAL de C2 (usuario.txt, línea 28): la cabecera de los registros son esos doce nombres",
       tuple(cab[27].split(",")) == tuple(Ld.DICC_C2) and cab[26].startswith("Records: "), cab[27])
    sis = (PREP_C2 / "sistema.txt").read_text(encoding="utf-8").splitlines()
    ok(g, "prompt REAL de C2 (sistema.txt, l. 29): relationships lleva «variables»: [«<variable>», …] sin restringirlas",
       sis[28].strip().startswith('"relationships": [{"variables": ["<variable>", ...], "description":'), sis[28][:90])
    ok(g, "prompt REAL de C2 (sistema.txt, l. 21 y 33): se descarta lo que «uses a variable that is not in the data "
          "dictionary»; «Variables in conditions are the names of the data dictionary.»",
       "uses a variable that is not in the data dictionary" in sis[20]
       and sis[32].endswith("Variables in conditions are the names of the data dictionary."))
    man = json.loads((PREP_C2 / "manifiesto.json").read_text(encoding="utf-8"))
    ok(g, "ese prompt es el que se manda: sistema.txt, usuario.txt y mensajes.json casan con su manifiesto, y mensajes.json "
          "es el anclado en mantle_comun.PREPS (fdb7dd9e…)",
       all(sha(PREP_C2 / n) == man["ficheros"][n] for n in ("sistema.txt", "usuario.txt", "mensajes.json"))
       and man["ficheros"]["mensajes.json"] == SHA_MENSAJES_C2
       and SHA_MENSAJES_C2 in MANTLE_COMUN.read_text(encoding="utf-8"), man["ficheros"].get("mensajes.json"))

    # ------------------------------------------------------------ 2 · lo demás del módulo no cambia
    g = "2 módulo"
    iguales = ("POSE", "VARS_C2", "VARS_C3", "FUERA_DE_C2", "CLAVES_VISTA", "UNIDADES", "CATEGORIAS", "DEFECTOS", "CODIGOS_C2",
               "CODIGOS_C3", "CODIGOS_C3_RETIRADOS", "C2_CLAVES", "C2_PERMITIDAS", "C3_CLAVES", "C3_PERMITIDAS", "GRAMATICA",
               "VERSION_SEMANTICA", "REGLA_C2", "REGLA_C3", "ESCALONES_CONSENSO", "K_CONSENSO", "N_CONSENSO", "MAX_PROF",
               "MAX_NODOS", "HOLG_MIN", "ENCARNACION", "PUERTA")
    dist = [n for n in iguales if getattr(La, n) != getattr(Ld, n)]
    ok(g, "%d constantes del módulo, iguales en las dos copias (códigos, claves, gramática, reglas, defectos…)" % len(iguales),
       not dist, dist)
    pub = lambda L: sorted(n for n in vars(L) if not n.startswith("__"))          # noqa: E731
    ok(g, "los nombres del módulo son los mismos más uno: DICC_C2", sorted(set(pub(Ld)) - set(pub(La))) == ["DICC_C2"]
       and not set(pub(La)) - set(pub(Ld)), sorted(set(pub(Ld)) ^ set(pub(La))))
    sa, sd = fa.read_text(encoding="utf-8"), fd.read_text(encoding="utf-8")
    Ta, topa, txa = modulo(sa)
    Td, topd, txd = modulo(sd)
    solo_a = [t for t in txa if t not in txd]
    solo_d = [t for t in txd if t not in txa]
    ok(g, "AST: de las %d sentencias de primer nivel, sólo cambia UNA (def valida_c2) y se añade UNA (DICC_C2 = …)" % len(txa),
       len(txd) == len(txa) + 1 and len(solo_a) == 1 and solo_a[0].startswith("def valida_c2(")
       and len(solo_d) == 2 and sorted(x.split("(")[0].split(" =")[0] for x in solo_d) == ["DICC_C2", "def valida_c2"],
       [x[:40] for x in solo_a + solo_d])
    la, ld = solo_a[0].splitlines(), [x for x in solo_d if x.startswith("def valida_c2(")][0].splitlines()
    cambiadas = [(x, y) for x, y in zip(la, ld) if x != y]
    ok(g, "dentro de valida_c2 cambia UNA línea: «if v not in VARS_C2:» → «if v not in DICC_C2:» (más su comentario)",
       len(la) == len(ld) and len(cambiadas) == 1 and cambiadas[0][0].strip() == "if v not in VARS_C2:"
       and cambiadas[0][1].strip().startswith("if v not in DICC_C2:"), cambiadas)
    usan = sorted(x for x, idx in topd.items() if x not in ("valida_c2", "DICC_C2")
                  and any(isinstance(n, ast.Name) and n.id in ("valida_c2", "DICC_C2") for i in idx for n in ast.walk(Td.body[i])))
    ok(g, "ninguna otra sentencia del módulo nombra valida_c2 ni DICC_C2 (nada más depende de lo que cambia)", not usan, usan)
    for nombre, raices in (("C3 (validar, consensuar, cargar y decidir)", RAICES_C3),
                           ("lo que el lazo cerrado ejecuta de C2 (cargar y decidir, sin valida_c2)", RAICES_C2_EJECUCION)):
        Cva, ta_ = texto_cierre(Ta, topa, txa, raices)
        Cvd, td_ = texto_cierre(Td, topd, txd, raices)
        ok(g, "AST: el cierre de %s es el mismo conjunto de %d nombres y su texto es idéntico byte a byte" % (nombre, len(Cva)),
           Cva == Cvd and ta_ == td_ and not [r for r in raices if r not in topa] and "valida_c2" not in Cva
           and "DICC_C2" not in Cvd, sorted(Cva ^ Cvd))
    Cva, ta_ = texto_cierre(Ta, topa, txa, RAICES_C2_PROCEDENCIA)
    Cvd, td_ = texto_cierre(Td, topd, txd, RAICES_C2_PROCEDENCIA)
    dif = sorted(x for x in Cva & Cvd if ta_[x] != td_[x])
    ok(g, "AST: con las raíces de rt/procedencia (LLM_C2_RAICES, que incluyen valida_c2) el cierre SÍ cambia, y sólo en "
          "valida_c2 (texto) y DICC_C2 (nombre nuevo): es lo que el lazo cerrado tendrá que declarar",
       dif == ["valida_c2"] and sorted(Cvd - Cva) == ["DICC_C2"] and not (Cva - Cvd), (dif, sorted(Cva ^ Cvd)))

    # ------------------------------------------------------------ datos sintéticos (una vez, los mismos para las dos)
    rng = random.Random(Sa.SEMILLA)
    d2a = Sa.vista(rng, 320, "A")
    d3 = Sa.vista(rng, 160, "C")
    ccm_k = Sa.ccm(rng)
    ccm_u = Sa.ccm_u()
    D = RB / "prueba_regla_B_datos"
    D.mkdir(exist_ok=True)
    (D / "ccm_sintetico.json").write_text(json.dumps(ccm_k))
    (D / "ccm_u.json").write_text(json.dumps(ccm_u))
    cxa, cxd = ctx_c2(La, Ca, d2a), ctx_c2(Ld, Cd, d2a)
    B = Sa.c2_buena(0.0)
    r0a, r0d = valida(Ca, "C2", B, cxa), valida(Cd, "C2", B, cxd)
    ok("3 base", "la salida sintética de partida (sintetico.c2_buena) es válida en las dos y da lo mismo",
       r0a["codigo"] == "OK" and r0a == r0d, (r0a, r0d))

    def con_rel(*listas, base=B):
        o = copy.deepcopy(base)
        o["relationships"] = [{"variables": list(v), "description": "synthetic"} for v in listas]
        return o

    def dos(o):
        return valida(Ca, "C2", o, cxa), valida(Cd, "C2", o, cxd)

    # ------------------------------------------------------------ (i)–(iii) los tres nombres nuevos en relationships
    for letra, nombre in (("i", "success"), ("ii", "failure_category"), ("iii", "id")):
        g = "(%s) «%s» en relationships" % (letra, nombre)
        casos = [("solo, en relationships[0]", con_rel([nombre]), 0),
                 ("con variables de estado, en relationships[0]", con_rel(["est_l", nombre, "est_theta"]), 0),
                 ("en relationships[1]", con_rel(["est_l", "est_theta"], ["left_clearance", nombre]), 1),
                 ("en relationships[3]", con_rel(["est_d"], [], ["cov_xx", "cov_yy"], [nombre, "est_d"]), 3),
                 ("repetido", con_rel([nombre, nombre]), 0)]
        for que, o, n in casos:
            ra, rd = dos(o)
            ok(g, "%s → SIN la regla B: VARIABLE_NO_ADMITIDA «relationships[%d]: «%s»»" % (que, n, nombre),
               ra["codigo"] == "VARIABLE_NO_ADMITIDA" and ra["motivo"] == "relationships[%d]: «%s»" % (n, nombre), ra)
            ok(g, "%s → CON la regla B: válida (OK), con el mismo detalle que la salida de partida" % que,
               rd["codigo"] == "OK" and rd == r0d, rd)
    g = "(i–iii) los doce a la vez"
    ra, rd = dos(con_rel(list(DOCE)))
    ok(g, "los doce nombres del diccionario en una relación → CON la regla B válida; SIN ella, VARIABLE_NO_ADMITIDA por «id»",
       rd == r0d and ra["codigo"] == "VARIABLE_NO_ADMITIDA" and ra["motivo"] == "relationships[0]: «id»", (ra, rd))
    for n in NUEVE:
        ra, rd = dos(con_rel([n]))
        ok(g, "«%s» (de estado) en relationships → válida en las dos, igual que antes" % n, ra == rd == r0d, (ra, rd))

    # ------------------------------------------------------------ (iv) nombres que no están en el diccionario
    g = "(iv) nombre inventado"
    for malo in ("door_width",) + tuple(x for x in BOLSA_MALOS if x not in ("door_width", "")):
        ra, rd = dos(con_rel(["est_l", malo]))
        ok(g, "«%s» en relationships → VARIABLE_NO_ADMITIDA en las dos, con el mismo motivo" % malo,
           ra == rd and ra["codigo"] == "VARIABLE_NO_ADMITIDA" and ra["motivo"] == "relationships[0]: «%s»" % malo, (ra, rd))
    ra, rd = dos(con_rel(["success", "door_width"]))
    ok(g, "«success» y «door_width» juntos → rechazada en las dos (SIN B por «success»; CON B por «door_width»)",
       ra["codigo"] == rd["codigo"] == "VARIABLE_NO_ADMITIDA" and ra["motivo"] == "relationships[0]: «success»"
       and rd["motivo"] == "relationships[0]: «door_width»", (ra, rd))
    ra, rd = dos(con_rel(["success"], ["est_d", "door_width"]))
    ok(g, "«success» en relationships[0] y «door_width» en relationships[1] → CON B sigue rechazada, por relationships[1]",
       rd["codigo"] == "VARIABLE_NO_ADMITIDA" and rd["motivo"] == "relationships[1]: «door_width»"
       and ra["motivo"] == "relationships[0]: «success»", (ra, rd))

    # ------------------------------------------------------------ (v) en las CONDICIONES no cambia nada
    g = "(v) condiciones"
    esperado = {"cmp": ".cmp.var", "lin": ".lin.terms", "box": ".box"}
    for nombre in NUEVOS + ("door_width",):
        for forma in ("cmp", "lin", "box"):
            c = cond_de(nombre, forma)
            for campo, prefijo, hace in (
                    ("cross_when", "cross_when.all[1]", lambda o, c=c: o.update(cross_when={"all": [o["cross_when"], c]})),
                    ("abort_when", "abort_when", lambda o, c=c: o.update(abort_when=c)),
                    ("target_rules[0].when", "target_rules[0].when", lambda o, c=c: o.update(target_rules=[{"when": c, "target": None}])),
                    ("target_rules[1].when", "target_rules[1].when",
                     lambda o, c=c: o.update(target_rules=[{"when": {"const": False}, "target": None}, {"when": c, "target": None}]))):
                for rel in ((["est_l", "est_theta"],), (["success", "failure_category", "id"],)):
                    o = con_rel(*rel)
                    hace(o)
                    ra, rd = dos(o)
                    mot = "%s%s: «%s»" % (prefijo, esperado[forma], nombre)
                    ok(g, "«%s» en %s (%s)%s → VARIABLE_NO_ADMITIDA en las dos, motivo «%s»" % (
                        nombre, campo, forma, " con etiquetas en relationships" if "success" in rel[0] else "", mot),
                       ra == rd and ra["codigo"] == "VARIABLE_NO_ADMITIDA" and ra["motivo"] == mot
                       and ra["motivo"].startswith(campo.split("[")[0]), (ra, rd))
    for L_, nombre_copia in ((La, "antes"), (Ld, "después")):
        usadas = L_.analiza_cond({"all": [cond_de(v, "cmp") for v in NUEVE]}, L_.VARS_C2, "x")
        ok(g, "%s: analiza_cond admite en una condición exactamente las nueve de VARS_C2" % nombre_copia, usadas == set(NUEVE))

    # ------------------------------------------------------------ (vi) salidas válidas sin etiquetas
    g = "(vi) válidas sin etiquetas"
    for k, delta in enumerate((0.0, 0.004, -0.004, 0.008, 0.002), 1):
        for que, o in (("consenso", Sa.c2_buena(delta, objetivo_completo=(k == 2), sin_objetivo=(k == 5))),
                       ("sin objetivo", Sa.c2_buena(delta, sin_objetivo=True))):
            txt = json.dumps(o, indent=1)
            if k == 3:
                txt = "```json\n" + txt + "\n```"
            ra, rd = valida(Ca, "C2", txt, cxa), valida(Cd, "C2", txt, cxd)
            ok(g, "sintetico.c2_buena (%s, llamada %d) → mismo resultado en las dos (OK, vía y detalle)" % (que, k),
               ra == rd and ra["codigo"] == "OK", (ra, rd))
    ra, rd = dos(con_rel())
    ok(g, "relationships vacío ([]) → válida en las dos", ra == rd == r0d, (ra, rd))

    # ------------------------------------------------------------ (vii) valores raros en «variables»
    g = "(vii) valores raros"
    raros = [("un número", [3]), ("un decimal", [3.5]), ("true", [True]), ("null", [None]), ("una lista", [["est_d"]]),
             ("una lista con «success»", [["success"]]), ("un objeto", [{"a": 1}]), ("un objeto «success»", [{"success": 1}]),
             ("cadena vacía", [""]), ("lista vacía dentro", [[]]), ("objeto vacío dentro", [{}]),
             ("de estado y un número", ["est_d", 3]), ("repetida de estado", ["est_d", "est_d"]),
             ("cero", [0]), ("false", [False])]
    for que, vs in raros:
        ra, rd = dos(con_rel(vs))
        ok(g, "variables con %s → mismo resultado en las dos, sin excepción (%s)" % (que, ra["codigo"]),
           ra == rd and ra["codigo"] in ("OK", "VARIABLE_NO_ADMITIDA") and (ra["codigo"] == "OK") == (vs == ["est_d", "est_d"]),
           (ra, rd))
    for que, valor in (("un texto, no una lista", "est_d"), ("null", None), ("un número", 3), ("un objeto", {"est_d": 1}),
                       ("el texto «success»", "success")):
        o = con_rel(["est_d"])
        o["relationships"][0]["variables"] = valor
        ra, rd = dos(o)
        ok(g, "«variables» es %s → ESQUEMA en las dos" % que, ra == rd and ra["codigo"] == "ESQUEMA", (ra, rd))
    for que, hace in (("description no es texto", lambda o: o["relationships"][0].update(description=5)),
                      ("una clave de más en la relación", lambda o: o["relationships"][0].update(extra=1)),
                      ("falta «variables»", lambda o: o["relationships"][0].pop("variables")),
                      ("relationships es un objeto", lambda o: o.update(relationships={"variables": ["success"], "description": "x"})),
                      ("relationships es null", lambda o: o.update(relationships=None)),
                      ("una relación es un texto", lambda o: o.update(relationships=["success"]))):
        o = con_rel(["success"])
        hace(o)
        ra, rd = dos(o)
        ok(g, "%s (con «success» dentro) → ESQUEMA en las dos" % que, ra == rd and ra["codigo"] == "ESQUEMA", (ra, rd))
    o = con_rel(["est_d"])
    o["relationships"][0]["variables"] = [{"speed": 1}]
    ra, rd = dos(o)
    ok(g, "un objeto con clave de motor dentro de variables → COMANDO_MOTOR en las dos", ra == rd and ra["codigo"] == "COMANDO_MOTOR",
       (ra, rd))

    # ------------------------------------------------------------ (ix) la regla B no tapa lo que viene DESPUÉS
    g = "(ix) lo demás se sigue mirando"
    despues_de = [("un objetivo fuera del rango probado", "FUERA_DE_RANGO",
                   lambda o: o.update(default_target={"est_d": 0.70, "est_l": 0.5, "est_theta": 0.0})),
                  ("un objetivo completo en el que la propia política no cruza", "INTERFAZ",
                   lambda o: o.update(default_target={"est_d": 0.70, "est_l": 0.0, "est_theta": 15.0})),
                  ("una holgura exigida por debajo de 0,010 m", "REDUCE_SEGURIDAD",
                   lambda o: o.update(cross_when={"all": [o["cross_when"], {"cmp": {"var": "left_clearance", "op": ">=", "value": 0.005}}]})),
                  ("una evidencia mal formada", "ESQUEMA", lambda o: o.update(evidence=[{"claim": 1, "record_ids": []}])),
                  ("un objetivo con los tres valores null", "INTERFAZ",
                   lambda o: o.update(default_target={"est_d": None, "est_l": None, "est_theta": None}))]
    for que, cod, hace in despues_de:
        o1, o2 = con_rel(["est_l", "est_theta"]), con_rel(["est_l", "success"])
        hace(o1)
        hace(o2)
        ra1, rd1 = dos(o1)
        ra2, rd2 = dos(o2)
        antes_ok = ra2["codigo"] == ("INTERFAZ" if "tres valores null" in que else "VARIABLE_NO_ADMITIDA")
        ok(g, "«success» en relationships y además %s → CON B se rechaza por %s, con el mismo motivo que sin etiquetas" % (que, cod),
           ra1 == rd1 and rd1["codigo"] == cod and rd2 == rd1 and antes_ok, (ra2, rd2))
    for cod, o in sorted(Sa.malas_c2().items()):
        ra, rd = valida(Ca, "C2", o, cxa), valida(Cd, "C2", o, cxd)
        ok(g, "la salida mala de C2 que fabrican las pruebas para %s → %s en las dos, mismo motivo" % (cod, cod),
           ra == rd and ra["codigo"] == cod, (ra, rd))
        if not isinstance(o, str) and isinstance(o.get("relationships"), list):
            o2 = copy.deepcopy(o)
            o2["relationships"] = [{"variables": ["success", "failure_category"], "description": "synthetic"}]
            rb = valida(Cd, "C2", o2, cxd)
            ok(g, "…y con «success» en relationships, CON B sigue siendo %s (mismo motivo)" % cod, rb == rd, (rb, rd))
    ok(g, "cada código de rechazo de C2 tiene su salida mala", {c for c, _ in Ld.CODIGOS_C2} <= set(Sa.malas_c2()))

    # ------------------------------------------------------------ (x) relationships no entra en ninguna decisión
    g = "(x) decisiones"
    estados = [{v: r[v] for v in NUEVE} for r in d3]
    rej = La.Rejilla()
    celdas = random.Random(7).sample(list(rej.celdas()), 2500)
    estados += [cxa["relleno"].completa(rej.estado(c)) for c in celdas]
    cinco = {k: Sa.c2_buena(dl, objetivo_completo=(k == 2), sin_objetivo=(k == 5))
             for k, dl in enumerate((0.0, 0.004, -0.004, 0.008, 0.002), 1)}
    rels = (["success"], ["failure_category", "est_l"], ["id", "success", "est_theta"], list(DOCE), ["est_l", "est_theta"])
    cinco_b = {k: con_rel(rels[k - 1], base=o) for k, o in cinco.items()}
    ok(g, "las cinco salidas con etiquetas en relationships (4 con «success»/categoría/id, 1 sin) son válidas CON B; SIN B, sólo 1",
       [valida(Cd, "C2", o, cxd)["codigo"] for o in cinco_b.values()] == ["OK"] * 5
       and [valida(Ca, "C2", o, cxa)["codigo"] for o in cinco_b.values()] == ["VARIABLE_NO_ADMITIDA"] * 4 + ["OK"])
    Pd, Pd_b = Ld.ConsensoC2(cinco, cxd["caja"]), Ld.ConsensoC2(cinco_b, cxd["caja"])
    Pa = La.ConsensoC2(cinco, cxa["caja"])
    dec = [(Pa.decide(s), Pd.decide(s), Pd_b.decide(s)) for s in estados]
    ok(g, "consenso de C2 en %d estados (D3 sintética + rejilla densa): las mismas decisiones con y sin etiquetas en "
          "relationships, y en las dos copias" % len(estados), all(x == y == z for x, y, z in dec),
       {a_: sum(x["accion"] == a_ for x, _, _ in dec) for a_ in ("cross", "target", "abort")})
    ok(g, "…y hay de las tres acciones en la muestra (la comparación no es vacía)",
       all(any(x["accion"] == a_ for x, _, _ in dec) for a_ in ("cross", "abort")), None)
    pj = Pd_b.a_json()
    ok(g, "la política de consenso lleva las salidas enteras, relationships incluido (ConsensoC2.a_json → «politicas»)",
       pj["politicas"]["1"]["relationships"][0]["variables"] == ["success"] and pj["llamadas_validas"] == ["1", "2", "3", "4", "5"])
    for L_, nombre_copia in ((Ld, "después"), (La, "antes")):
        try:
            P2 = L_.ConsensoC2.desde_json(json.loads(json.dumps(pj)))
            mismo = all(P2.decide(s) == z for s, (_, _, z) in zip(estados, dec))
        except Exception as e:                                   # noqa: BLE001
            mismo = "%s: %s" % (type(e).__name__, e)
        ok(g, "ConsensoC2.desde_json del llm_comun de %s CARGA esa política (con «success» en relationships) y decide igual"
           % nombre_copia, mismo is True, mismo)

    # ------------------------------------------------------------ (viii) C3: todo idéntico
    g = "(viii) C3"
    ma = {"K": La.carga_ccm(D / "ccm_sintetico.json"), "U": La.carga_ccm(D / "ccm_u.json")}
    md = {"K": Ld.carga_ccm(D / "ccm_sintetico.json"), "U": Ld.carga_ccm(D / "ccm_u.json")}
    bateria = []
    for k, delta in enumerate((0.0, 0.004, -0.004, 0.008, 0.002), 1):
        txt = json.dumps(Sa.c3_buena(delta), indent=1)
        bateria.append(("buena, llamada %d" % k, "```json\n" + txt + "\n```" if k == 3 else txt, "K", "OK"))
        bateria.append(("sin objetivo, llamada %d" % k, json.dumps(Sa.c3_buena(delta, sin_objetivo=True)), "K", "OK"))
    for cod, o in sorted(Sa.malas_c3().items()):
        bateria.append(("mala %s" % cod, o, "K", cod))
    for nombre, (o, mapa, cod) in sorted(Sa.recortadas_c3().items()):
        bateria.append(("recortada %s" % nombre, o, mapa, cod))
    for k, (lh, t) in enumerate(((0.04, 8), (0.04, 7), (0.03, 8), (0.04, 9), (0.05, 8)), 1):
        bateria.append(("caja de recorte %d" % k, Sa.c3_caja(lh, t), "K", "OK"))
    vistos = set()
    for que, o, mapa, cod in bateria:
        ra, rd = valida(Ca, "C3", o, ma[mapa]), valida(Cd, "C3", o, md[mapa])
        vistos.add(ra["codigo"])
        ok(g, "%s (mapa %s) → %s en las dos: código, motivo, vía y detalle idénticos" % (que, mapa, cod),
           ra == rd and ra["codigo"] == cod, (ra, rd))
    ok(g, "la batería de C3 cubre OK y los %d códigos de rechazo de C3" % len(Ld.CODIGOS_C3),
       {c for c, _ in Ld.CODIGOS_C3} | {"OK"} == vistos, sorted(vistos ^ ({c for c, _ in Ld.CODIGOS_C3} | {"OK"})))
    o = Sa.c3_caja(0.04, 8)
    ok(g, "valida_c3 devuelve lo mismo entero (también las celdas de región, robusta, cruce y aborto)",
       La.valida_c3(copy.deepcopy(o), ma["K"]) == Ld.valida_c3(copy.deepcopy(o), md["K"]))
    cajas = {k: Sa.c3_caja(lh, t) for k, (lh, t) in enumerate(((0.04, 8), (0.04, 7), (0.03, 8), (0.04, 9), (0.05, 8)), 1)}
    ja = json.dumps(La.ConsensoC3(cajas, ma["K"]["rejilla_obj"]).a_json(), indent=1, ensure_ascii=False)
    jd = json.dumps(Ld.ConsensoC3(cajas, md["K"]["rejilla_obj"]).a_json(), indent=1, ensure_ascii=False)
    ok(g, "la política de consenso de C3 (ConsensoC3.a_json) sale con el MISMO texto y el mismo sha en las dos copias",
       ja == jd, (hashlib.sha256(ja.encode()).hexdigest()[:16], hashlib.sha256(jd.encode()).hexdigest()[:16]))
    P3a, P3d = La.ConsensoC3.desde_json(json.loads(ja)), Ld.ConsensoC3.desde_json(json.loads(jd))
    e3 = [{v: s[v] for v in ("est_d", "est_l", "est_theta")} for s in estados]
    ok(g, "C3 congelada: las mismas decisiones en %d estados con las dos copias (ida y vuelta incluida)" % len(e3),
       all(P3a.decide(s) == P3d.decide(s) for s in e3))

    # ------------------------------------------------------------ (xi) fuzz diferencial de C2
    g = "(xi) fuzz"
    rngf = random.Random(20261128)
    n_ig = n_dif = n_exc = 0
    malos, por_antes, por_despues = [], {}, {}
    for i in range(a.fuzz):
        o = muta(rngf, B)
        ra, rd = dos(o)
        if "EXCEPCION" in (ra["codigo"], rd["codigo"]):
            n_exc += 1
            malos.append(("excepción", o, ra, rd))
            continue
        es_rel_nuevo = ra["codigo"] == "VARIABLE_NO_ADMITIDA" and bool(RX_REL_NUEVO.fullmatch(ra["motivo"] or ""))
        if ra == rd:
            n_ig += 1
            if es_rel_nuevo:
                malos.append(("iguales pero era un rechazo por etiqueta en relationships", o, ra, rd))
        else:
            n_dif += 1
            por_despues[rd["codigo"]] = por_despues.get(rd["codigo"], 0) + 1
            if not es_rel_nuevo:
                malos.append(("distintas sin ser un rechazo por etiqueta en relationships", o, ra, rd))
        por_antes[ra["codigo"]] = por_antes.get(ra["codigo"], 0) + 1
    ok(g, "%d salidas de C2 mutadas al azar (semilla fija): ninguna excepción no controlada en ninguna copia" % a.fuzz, n_exc == 0,
       malos[:1])
    ok(g, "las dos copias dan resultados distintos SÓLO cuando «antes» rechazaba con VARIABLE_NO_ADMITIDA «relationships[n]: "
          "«id|success|failure_category»», y siempre que lo hacía (%d iguales, %d distintas)" % (n_ig, n_dif),
       not malos and n_dif > 0 and n_ig > 0, [(m[0], m[2], m[3]) for m in malos[:2]])
    ok(g, "en las distintas, «después» da OK o un rechazo por otra cosa (no las acepta a ciegas)",
       por_despues.get("OK", 0) > 0 and len(por_despues) > 1, por_despues)
    print("fuzz · códigos de «antes»: %s" % json.dumps(por_antes, sort_keys=True))
    print("fuzz · en las %d distintas, «después» da: %s" % (n_dif, json.dumps(por_despues, sort_keys=True)))

    n = sum(r["pasa"] for r in RES)
    grupos = {}
    for r in RES:
        x = grupos.setdefault(r["grupo"], [0, 0])
        x[0] += r["pasa"]
        x[1] += 1
    out = {"que": "regla B (PROPUESTA): validador de staging_antes frente al de staging, sobre salidas SINTÉTICAS",
           "hecho": hora(), "segundos": round(time.time() - t0), "python": sys.version.split()[0], "modulos": mods,
           "pasan": n, "total": len(RES), "por_grupo": {k: "%d de %d" % tuple(v) for k, v in grupos.items()},
           "fuzz": {"n": a.fuzz, "semilla": 20261128, "iguales": n_ig, "distintas": n_dif, "excepciones": n_exc,
                    "codigos_antes": por_antes, "codigos_despues_en_las_distintas": por_despues},
           "pruebas": RES}
    (RB / "prueba_regla_B_RESULTADO.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("%d de %d pasan · %s · %d s" % (n, len(RES), RB / "prueba_regla_B_RESULTADO.json", time.time() - t0))
    sys.exit(0 if n == len(RES) else 1)


if __name__ == "__main__":
    main()
