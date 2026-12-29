#!/usr/bin/env python3
"""RONDA 16 (27-nov-2026; runtime_humo/RONDA16.md) · lo de REVISION_RONDA15 (G1, G2, m1–m6) y las decisiones posteriores, sobre
mundos INVENTADOS. Lo usan pruebas/prueba_ronda16.py (Mac) y el humo de gpuedge. Sin ROS, sin red, sin modelos de lenguaje.

  DEC16 · las decisiones del acta contra runtime/DECISIONES_LITERAL_ANCLA.md (el fichero que copió del ancla el agente
          principal), POR SHA Y POR TEXTO: el fichero tiene el sha fijado, y el «texto» de cada decisión de rt/acta es letra por
          letra la línea del fichero; las posteriores (RA, I174, L131), las viñetas del fichero; A1 y la 5 con las mismas comillas.
          No compara con una copia que escriba este agente: el fichero lo escribió otro.
  Q16   · G1: H1–H8 de la revisión 15. Con los DOS candados (sha del fichero y sha de la equivalencia revisada) PARAN; quitados en
          una copia en memoria, la comparación por AST SOLA NO los para, y sí cambian lo que hace C2 (firma en otro proceso).
          Es lo que dice ahora rt/procedencia: la pareja la sostiene el sha; el AST es la revisión de una vez para este par.
  H16   · I174: la familia de Holm son las 3 principales (m = 3, α 0,05); las de B1, secundarias, fuera de la familia; sin
          «DECISIÓN PENDIENTE» de Holm. RONDA 18 (corrección del agente, §21 del protocolo del 24-nov; runtime_humo/RONDA18.md):
          las CONDICIONES de H16.0–H16.4, E16.11, E16.12 y PROC16.5 piden ahora la familia de las 6 secundarias (m = 6), sin
          primaria en la simulación. Sólo cambian las condiciones esperadas, no lo que hace el ensayo.
          RONDA 19 (28-nov): DEC_SHA (el fichero literal con D1–D3), DEC16.3 (las posteriores son seis: RA, I174, L131, D1, D2, D3)
          y H16.4 (la familia de 3, SUSTITUIDA por D1): también sólo condiciones esperadas.
  PROC16· G2: el procedimiento sin preguntar (origen y destino del mapa de C3, órdenes de copia fila a fila, el rango, el paso 12).
  E16   · §13.2 DE PUNTA A PUNTA CON C3 CONSTRUIDA sobre un acta de PRUEBA y una D4 FALSA: escribe_acta (B1, C2 inventada validada con
          el llm_comun VIEJO y declarada, C2.5 v2, C3 política inventada con el NUEVO), congela.py, «lector_d4 listas» (plan_lazo:
          4 × n trabajos, también los de C3), lo que hace el bucle antes de lanzar las colas (prueba_carga.py y politica_de_trabajo.py
          con un trabajo de cada clase en cada banco, y lote_en_acta de cada lote), episodios sellados FALSOS de los 4 × n,
          «lector_d4 congela» con --c3, «abre», evalua_131 (C3 en el §13.1), analiza_runtime e informe_fase8 con las cuatro.
          Lo que NO corre: las colas de verdad (cola_rt.sh, corre_rt.sh, planta_ros con ROS): los episodios son FALSOS.
F = la de ensayo15 (RT, D4, C25, COMUN, LLM_COMUN, LLM_COMUN_VIEJO, LLM_PRUEBAS, J_DIR, ESC, VISTA, PROC, REVISADOS, PY_ETIQUETA) y
DEC (runtime/DECISIONES_LITERAL_ANCLA.md).

RONDA 24 (28-nov-2026; cambio de modelo externo y regla B de C2): la pareja de llm_comun de hoy es la de C3 (validada fcd36798…,
desplegada 91ef27af…), así que Q16 planta H1–H8 contra el código de C3 (decide_c3, valida_c3, CODIGOS_C3, C3_CLAVES) y la firma mide
C3; el acta del E16 declara la validación de C3 (la C2 inventada «se valida» con el desplegado); DEC16.3 espera catorce posteriores
(las siete de antes y K1–K6, RB); y PROC16 mira las filas del material de Kimi K2.5. Lo que comprueba cada ensayo no cambia."""
import copy, json, os, re, shutil, subprocess, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import ensayo13 as E13   # noqa: E402
import ensayo15 as E15   # noqa: E402
import arbol_sintetico as AS   # noqa: E402

sha = E13.sha
# el sha que dio el agente principal para runtime/DECISIONES_LITERAL_ANCLA.md (en su encargo: «sha 83398294…ec4f6»), completo
# RONDA 19 (sólo el DATO): el fichero lleva ahora D1–D3 (el agente principal, 28-nov 09:32); su sha, el del encargo de la ronda 19
DEC_SHA = "5d85a41f20d0d5256dfd349d57c26c80617d5eaf42839d5ef1f26b8f1d529c74"   # RONDA 24 (sólo el DATO): el fichero con la sección del modelo externo y la regla B (antes c92927b7…48a3)


# ------------------------------------------------------------------------------------------------ DEC16
def lee_literal(ruta):
    """(las cinco líneas de «Texto, tal cual», las viñetas de «Decisiones posteriores» con sus renglones unidos por un espacio)."""
    L = open(ruta, encoding="utf-8").read().splitlines()
    i = next(k for k, l in enumerate(L) if l.startswith("Texto, tal cual"))
    j = next(k for k, l in enumerate(L) if l.startswith("Decisiones posteriores"))
    cinco = [l for l in L[i + 1:j] if l.strip()]
    vin = []
    for l in L[j + 1:]:
        if l.startswith("- "):
            vin.append(l[2:].strip())
        elif l.startswith("  ") and vin:
            vin[-1] += " " + l.strip()
    return cinco, vin


def decisiones_literales(F, ok):
    sys.path.insert(0, F["RT"])
    from rt import acta as AC   # noqa: E402
    f = F["DEC"]; s = sha(f) if os.path.isfile(f) else None
    ok("DEC16.0 · runtime/DECISIONES_LITERAL_ANCLA.md existe con el sha que dio el agente principal (83398294…ec4f6), y rt/acta lo fija igual",
       s == DEC_SHA and AC.DECISIONES_LITERAL.get("sha256") == DEC_SHA, (s, AC.DECISIONES_LITERAL))
    cinco, vin = lee_literal(f)
    D = [d["texto"] for d in AC.DECISIONES_EVAL]
    ok("DEC16.1 · el «texto» de las cinco decisiones de rt/acta.DECISIONES_EVAL es, letra por letra y en orden, el de las cinco líneas del "
       "fichero (comillas angulares)", D == cinco and len(cinco) == 5, [(a == b, a, b) for a, b in zip(D, cinco)])
    ok("DEC16.2 · … y ensayo15.TEXTOS_LITERALES (lo que usan DEC.0 de la ronda 15 y la batería 14) también es el del fichero",
       [E15.TEXTOS_LITERALES[k] for k in ("2", "3", "4", "5", "6")] == cinco, "")
    P = [d["texto"] for d in AC.POSTERIORES_EVAL]
    ok("DEC16.3 · las tres decisiones posteriores (RA, I174, L131) son las viñetas del fichero, letra por letra; quién decide cada una, "
       "en «autor» (la L131 dice que no es de Adrián ni de Renxi)",
       P == vin and [d["id"] for d in AC.POSTERIORES_EVAL] == ["RA", "I174", "L131", "D1", "D2", "D3", "D3′",   # RONDA 19: y D1–D3 (RONDA 21: y D3′)
                                                               "K1", "K2", "K3", "K4", "K5", "K6", "RB"]      # RONDA 24: y el modelo externo y la regla B
       and AC.POSTERIORES_EVAL[0]["autor"].startswith("Adrián") and AC.POSTERIORES_EVAL[1]["autor"].startswith("Renxi")
       and "NO es palabra de Adrián ni de Renxi" in AC.POSTERIORES_EVAL[2]["autor"], [(a == b, a[:60], b[:60]) for a, b in zip(P, vin)])
    A1 = next(d for d in AC.ACLARACIONES_EVAL if d["id"] == "A1")["texto"]; D5 = next(d for d in AC.DECISIONES_EVAL if d["id"] == "5")["texto"]
    ok("DEC16.4 · (m1) A1 y la decisión 5 escriben «no cruza» con las mismas comillas (angulares)", "«no cruza»" in A1 and "«no cruza»" in D5
       and '"' not in A1 + D5, (A1, D5))
    ok("DEC16.5 · la fuente de las decisiones nombra el fichero y su sha completo, no una copia del agente",
       all(DEC_SHA in d["fuente"] and "DECISIONES_LITERAL_ANCLA.md" in d["fuente"] for d in AC.DECISIONES_EVAL + AC.POSTERIORES_EVAL), "")
    # lee()/comprueba: las posteriores, por valor
    A = dict(decisiones_posteriores=copy.deepcopy(AC.POSTERIORES_EVAL))
    B = dict(decisiones_posteriores=copy.deepcopy(AC.POSTERIORES_EVAL)); B["decisiones_posteriores"][1]["texto"] += " "
    ok("DEC16.6 · comprueba_posteriores: iguales → nada; un espacio de más en la I174 → lo dice; sin el bloque → lo dice",
       AC.comprueba_posteriores(A) == [] and AC.comprueba_posteriores(B) and "I174" in AC.comprueba_posteriores(B)[0]
       and AC.comprueba_posteriores({}), (AC.comprueba_posteriores(B), AC.comprueba_posteriores({})))
    return AC


# ------------------------------------------------------------------------------------------------ Q16 (G1)
# RONDA 24: la pareja es la de C3: la firma mide lo que hace C3 y las ocho formas se plantan contra el código de C3
FIRMA = ("import runpy,json; ns=runpy.run_path(%r); "
         "print(json.dumps(dict(decide_c3=getattr(ns['decide_c3'],'__name__',None), valida_c3=getattr(ns['valida_c3'],'__name__',None), "
         "k_de_n=ns['DEFECTOS']['consenso_k_de_n']['valor'], n_codigos_c3=len(ns['CODIGOS_C3']), n_c3_claves=len(ns['C3_CLAVES']), "
         "json_mod=ns['json'].__name__, sorted_21=ns['ConsensoC3'].a_json.__globals__['__builtins__']['sorted']([2,1]) "
         "if isinstance(ns['ConsensoC3'].a_json.__globals__['__builtins__'], dict) else sorted([2,1]))))")
# las ocho de la revisión 15 (REVISION_RONDA15 §2.2), plantadas AL FINAL de una copia del llm_comun desplegado
PLANTAS = [("H1", "\nglobals()['decide_c3'] = lambda *a, **k: 'abort'\n", "globals()['decide_c3'] = …"),
           ("H2", "\nimport sys as _s\nsetattr(_s.modules[__name__], 'valida_c3', lambda obj, ccm: None)\n", "setattr(sys.modules[__name__], 'valida_c3', …)"),
           ("H3", "\nDEFECTOS['consenso_k_de_n']['valor'] = [[1, 5]]\n", "DEFECTOS['consenso_k_de_n']['valor'] = … (anidada)"),
           ("H4", "\n_alias = CODIGOS_C3\n_alias.append(('X', 'y'))\n", "un alias de CODIGOS_C3 que muta"),
           ("H5", "\n[(decide_c3 := (lambda *a, **k: 'abort')) for _ in (0,)]\n", "«:=» dentro de una comprensión"),
           ("H6", "\nimport builtins as _b\n_b.sorted = lambda *a, **k: []\n", "builtins.sorted = …"),
           ("H7", "\nexec('decide_c3 = lambda *a, **k: None')\n", "exec('decide_c3 = …')"),
           ("H8", "\nC3_CLAVES.__ior__({'plantada'})\n", "C3_CLAVES.__ior__(…)")]


def firma(py, f):
    r = subprocess.run([py, "-I", "-B", "-c", FIRMA % f], capture_output=True, text=True, timeout=120)
    return r.stdout.strip() or ("ERROR " + r.stderr.strip()[-200:])


def equivalencia_h(T, F, py, ok):
    sys.path.insert(0, F["RT"])
    from rt import procedencia as PR   # noqa: E402
    V, D = F["LLM_COMUN_VIEJO"], F["LLM_COMUN"]
    eq0, m0 = PR.equivalencia_llm("C3", V, D)
    ok("Q16.0 · (control) el par de verdad (RONDA 24: el de C3) pasa con los dos candados (sha de los ficheros y de la equivalencia revisada)",
       not m0 and eq0.get("sha256") == PR.LLM_COMUN_EQUIVALENTES["C3"]["equivalencia_sha256"], m0)
    base = firma(py, D); src = open(D, encoding="utf-8").read(); PAR0 = copy.deepcopy(PR.LLM_COMUN_EQUIVALENTES)
    for nom, codigo, que in PLANTAS:
        f = os.path.join(T, "llm_%s" % nom, "llm_comun.py"); os.makedirs(os.path.dirname(f)); open(f, "w", encoding="utf-8").write(src + codigo)
        fi = firma(py, f)
        try:
            _, m_cand = PR.equivalencia_llm("C3", V, f)                       # con los candados de verdad
            PR.LLM_COMUN_EQUIVALENTES = copy.deepcopy(PAR0)
            PR.LLM_COMUN_EQUIVALENTES["C3"]["desplegado"] = sha(f)            # quitado el candado del fichero…
            eq1, _ = PR.equivalencia_llm("C3", V, f)
            PR.LLM_COMUN_EQUIVALENTES["C3"]["equivalencia_sha256"] = eq1.get("sha256")   # … y el de la equivalencia: el AST SOLO
            _, m_ast = PR.equivalencia_llm("C3", V, f)
        finally:
            PR.LLM_COMUN_EQUIVALENTES = copy.deepcopy(PAR0)
        ok("Q16.%s · %s: con los candados PARA (por el sha) · el AST SOLO no lo para · y SÍ cambia lo que hace C3" % (nom, que),
           bool(m_cand) and any("sha" in x for x in m_cand) and not m_ast and fi != base and not fi.startswith("ERROR"),
           dict(candados=m_cand[:1], ast=m_ast[:2], firma_cambia=fi != base, firma=fi[:160]))
    ok("Q16.9 · rt/procedencia dice ahora lo que es verdad: la pareja la sostiene el sha fijado; el AST es la revisión de una vez para este par",
       "LA PAREJA LA SOSTIENE EL SHA FIJADO" in open(os.path.join(F["RT"], "rt", "procedencia.py"), encoding="utf-8").read()
       and "lo que esto demuestra y lo que no" in (PR.equivalencia_llm.__doc__ or ""), "")


# ------------------------------------------------------------------------------------------------ H16 (I174)
def holm(F, ok):
    sys.path.insert(0, F["RT"])
    from rt import metricas as ME   # noqa: E402
    import numpy as np                # noqa: F401,E402
    # 12 ensayos inventados: C2 cruza 2, C2.5 cruza 6, C3 cruza 11, B1 cruza 4 (éxitos pareados por trial_id)
    exitos = {"C2": [1, 1] + [0] * 10, "C2.5": [1] * 6 + [0] * 6, "C3": [1] * 11 + [0], "B1": [0] * 8 + [1] * 4}
    filas = [dict(politica=p, trial_id="t%02d" % i, exito_seguro=v, excluido=False) for p, xs in exitos.items() for i, v in enumerate(xs)]
    PA = ME.pareadas(filas, _prueba=True)
    # RONDA 18: la familia son las 6 por parejas (secundarias; §21 del protocolo del 24-nov); no hay primaria en la simulación
    fam = ["C2 vs B1", "C2.5 vs B1", "C3 vs B1", "C2.5 vs C2", "C3 vs C2.5", "C3 vs C2"]
    esperado = ME.holm({k: PA[k]["p"] for k in fam})
    ok("H16.0 · (RONDA 18) Holm sobre las 6 secundarias por parejas (m = 6): p_holm = Holm de sus seis p; todas «secundaria»; sin "
       "PARES_PRINCIPALES",
       sorted(PA) == sorted(fam) and all(abs(PA[k]["p_holm"] - esperado[k]) < 1e-12 and PA[k]["familia"] == "secundaria" for k in fam)
       and ME.PARES_SECUNDARIOS == (("C2", "B1"), ("C2.5", "B1"), ("C3", "B1"), ("C2.5", "C2"), ("C3", "C2.5"), ("C3", "C2"))
       and not hasattr(ME, "PARES_PRINCIPALES") and ME.PRIMARIA_REAL == ("C3-A", "C2.5-A") and ME.ALFA_HOLM == 0.05,
       {k: (PA[k]["p"], PA[k]["p_holm"], PA[k]["familia"]) for k in PA})
    b1 = fam[:3]; P1 = ME.pareadas(filas, pares=tuple(tuple(k.split(" vs ")) for k in b1), _prueba=True)
    e1 = ME.holm(dict({k: 1.0 for k in fam}, **{k: P1[k]["p"] for k in b1}))
    ok("H16.1 · (RONDA 18) m = 6 aunque se pidan menos: con sólo las de B1 en «pares», las otras tres entran con p = 1",
       sorted(P1) == sorted(b1) and all(abs(P1[k]["p_holm"] - e1[k]) < 1e-12 for k in b1), {k: P1[k]["p_holm"] for k in P1})
    sinc3 = [f for f in filas if f["politica"] != "C3"]
    P2 = ME.pareadas(sinc3, _prueba=True); FH = ME.familia_holm(P2)
    e2 = ME.holm(dict({k: 1.0 for k in fam}, **{k: P2[k]["p"] for k in P2}))
    ok("H16.2 · (RONDA 18) sin C3 (un acta de prueba con C3 fallida): m sigue siendo 6, las tres de C3 «no hechas» entran con p = 1",
       FH["m"] == 6 and FH["no_hechas"] == ["C3 vs B1", "C3 vs C2.5", "C3 vs C2"] and FH["primaria"] is None
       and FH["primaria_real"] == "C3-A vs C2.5-A" and all(abs(P2[k]["p_holm"] - e2[k]) < 1e-12 for k in P2), (FH, P2.get("C2.5 vs C2")))
    ok("H16.3 · rechaza_holm a α = 0,05 sale de p_holm", all(PA[k]["rechaza_holm"] == (PA[k]["p_holm"] <= 0.05) for k in fam), "")
    return PA


def holm_texto(F, ok, I=None):
    """El texto del informe con un resultado de verdad (el del E16) o, si no hay, con uno inventado."""
    IF = E15._mod("informe_fase8_r16", os.path.join(F["RT"], "informe_fase8.py"))
    if I is None:
        return
    t = IF.texto(I)
    ok("H16.4 · (RONDA 18) el informe: «familia de Holm: m = 6, las 6 comparaciones SECUNDARIAS por parejas … · α = 0.05 · SIN PRIMARIA en "
       "la simulación», la primaria C3-A vs C2.5-A de la fase real, el §21 literal, la I174 como aceptación de Holm y la corrección del "
       "agente PENDIENTE de Renxi; ni «comparaciones PRINCIPALES», ni «FUERA de la familia», ni «m efectivo»",
       "familia de Holm: m = 6, las 6 comparaciones SECUNDARIAS por parejas C2 vs B1, C2.5 vs B1, C3 vs B1, C2.5 vs C2, C3 vs C2.5, "
       "C3 vs C2 · α = 0.05 · SIN PRIMARIA en la simulación" in t and "C3-A vs C2.5-A" in t
       and "«Declare C3-A versus C2.5-A as the primary comparison. Apply Holm correction to secondary pairwise comparisons.»" in t
       and "decisión posterior I174 del acta, Renxi 2026-11-27 12:54" in t and "SUSTITUIDA por D1" in t and "PENDIENTE DE QUE RENXI" not in t   # RONDA 19 (D1)
       and "comparaciones PRINCIPALES" not in t and "FUERA de la familia" not in t
       and "m efectivo" not in t and "m del diseño" not in t and "qué m vale" not in t,
       [l for l in t.splitlines() if "Holm" in l or "vs" in l][:10])
    return t


# ------------------------------------------------------------------------------------------------ PROC16 (G2)
def procedimiento(F, ok):
    P = open(F["PROC"], encoding="utf-8").read()
    ok("PROC16.0 · el mapa de C3: origen $MV/c3_preparado/ccm_entrada_v2.json (el que existe, e671d54e…0b71), destino $V/c3_preparado/ "
       "(mismas rutas relativas) y la orden de escribe_acta con ese destino",
       "`$MV/c3_preparado/ccm_entrada_v2.json`" in P and "`$V/c3_preparado/ccm_entrada_v2.json`" in P and "--ccm C3=$V/c3_preparado/ccm_entrada_v2.json" in P
       and "$MS/c3_preparado" not in P and "$A/c3_preparado" not in P, "")
    bl = re.findall(r"```bash\n(.*?)```", P, re.S); copia = next((b for b in bl if "rsync -a" in b), "")
    # RONDA 24 (sólo los DATOS): el material que se lleva hoy son las dos corridas de Kimi K2.5 (una fila cada una), siete ficheros sueltos
    # (un rsync -aR con sus rutas) y los dos llm_comun; las dos preparaciones, el mapa y la vista ya están desde la ronda 17
    filas = ["c2c3_mantle/kimi-k2.5/real/C2/corridas/C2_E0/", "c2c3_mantle/kimi-k2.5/real/C3/corridas/C3_E0/"]
    sueltos = ["c2c3_mantle/DESVIACION_MANTLE.md", "c2c3_mantle/AUTORIZACION_ADRIAN_2026-11-28_regla_B.md", "c2c3_mantle/regla_B/DESVIACION_REGLA_B.md",
               "c2c3_mantle/kimi-k2.5/real/INFORME_K25.md", "c2c3_mantle/kimi-k2.5/real/C2/escalera_C2_E1/ESCALERA_C2.json",
               "c2c3_mantle/kimi-k2.5/real/C2/escalera_C2_reglaB/ESCALERA_C2.json", "c2c3_mantle/kimi-k2.5/real/C3/escalera_C3/ESCALERA_C3.json"]
    abre = next((b for b in bl if "chmod u+w $V\nmkdir -p $V/c2c3_mantle" in b), ""); cierra = next((b for b in bl if "chmod -R a-w" in b), "")
    ok("PROC16.1 · las órdenes de copia del paso 1, fila a fila (RONDA 24: un rsync por cada corrida de Kimi K2.5, uno con los siete "
       "sueltos y los dos llm_comun; Mac → gpuedge, mismas rutas), qué se abre antes (chmod u+w del destino) y el cierre recursivo "
       "(chmod -R a-w) después, con la hora",
       all(sum(1 for l in copia.splitlines() if l.startswith("rsync -a") and l.count(x) == 2) == 1 for x in filas) and abre and cierra
       and "date" in abre and "date" in cierra and "rsync -aR --ignore-existing" in copia and all(copia.count(x) == 1 for x in sueltos)
       and "llm_comun.py.antes_20261128r gpuedge:$GA/llm/llm_comun.py.antes_20261128r" in copia
       and "rsync -a $MS/llm/llm_comun.py gpuedge:$GA/llm/llm_comun.py" in copia,
       [x for x in filas if sum(1 for l in copia.splitlines() if l.startswith("rsync -a") and l.count(x) == 2) != 1] + [x for x in sueltos if copia.count(x) != 1])
    ok("PROC16.2 · el árbol de cada carpeta en las dos máquinas (PR.arbol, con los sha medidos en el Mac) y el sha de los ficheros",
       all(x in P for x in ("73cde447…048e", "0b69a232…4a40", "8ce0e35e…8ca7", "a9cfc4d5…a8c8", "PR.arbol(sys.argv[2])")), "")   # RONDA 24: las corridas de Kimi K2.5
    ok("PROC16.3 · el rango: ya no es HUECO ni RANGO_HUECO.json; la tabla y el paso 5 dicen la MISMA ruta ($RT/rango_D2A_p99.json) y la "
       "orden que lo genera (rangos_desde_vista sobre la vista D2-A) con el sha propuesto",
       "RANGO_HUECO" not in P and P.count("$RT/rango_D2A_p99.json") >= 3 and "--rango $RT/rango_D2A_p99.json" in P
       and "6134b7f63af66f456ea46b4c4af6b356e43087669d787f78fe0529689eb25a51" in P and "rangos_desde_vista" in P, "")
    ok("PROC16.4 · (m4) el paso 12 ya no dice «para sin gastar la evaluación, pero no evalúa»; el conductor con $PY -I -B",
       "para sin gastar" not in P and "$PY -I -B $A/d4/evalua_131.py" in P, "")
    ok("PROC16.5 · el procedimiento dice Holm (m = 3, I174), la lectura del §13.1 (L131) y que la regla A la decidió Adrián (RA), sin «sigue "
       "pendiente» de Holm ni de la lectura (RONDA 18: m = 6, las 6 secundarias del §21; ya no «m = 3 … PRINCIPALES»)",
       "m = 6" in P and "[P I174]" in P and "[P L131]" in P and "[P RA]" in P and "SIN PRIMARIA en la simulación" in P
       and "Sigue pendiente (Renxi)" not in P and "m = 3, las 3 comparaciones PRINCIPALES" not in P, "")


# ------------------------------------------------------------------------------------------------ E16 (§13.2 con C3 construida)
def acta_c3(W, F, py, tar, st, anc, n, nombre):
    td, D = W["td"], W["D"]
    j = os.path.join(td, "c25", "congelado_E0", "c25_congelado.joblib"); a = os.path.join(td, "actas", nombre)
    reg = os.path.join(td, "registro_prueba_d4_%s.jsonl" % nombre[:-5])
    args = [os.path.join(D, "escribe_acta.py"), "--salida", a, "--tipo", "prueba", "--es-prueba",
            "--nota", "acta de PRUEBA de la ronda 16 (D4 FALSA; C3 construida): NO vale para la fase 8", "--rt", D,
            "--runtime-config", os.path.join(D, "cfg.json"), "--rango", os.path.join(D, "rango.json"), "--rango-origen", "ensayo 16",
            "--guiones", W["G"], "--holgura-zona", "cruce", "--py-rt", py, "--rt-memo", os.path.join(D, "a.json"),
            "--politica", "B1", "--politica", "C2.5=" + j, "--c25-sha", sha(j),
            "--politica", "C2=" + W["pol2"], "--prep", "C2=" + W["P2"], "--mensajes-sha", "C2=" + sha(os.path.join(W["P2"], "mensajes.json")),
            "--politica", "C3=" + W["pol3"], "--prep", "C3=" + W["P3"], "--ccm", "C3=" + W["ccm"],
            "--llm-comun-validada", "C3=" + os.path.join(td, "llm", E15.ANTES),            # RONDA 24: la pareja es la de C3
            "--mensajes-sha", "C3=" + sha(os.path.join(W["P3"], "mensajes.json")), "--llm-comun-sha", sha(os.path.join(td, "llm", "llm_comun.py")),
            "--d4-generado", "--d4-tar-sha", st, "--d4-ancla", anc, "--d4-tar-prueba", tar, "--d4-registro-prueba", reg, "--d4-ensayos", str(n),
            "--revisados", os.path.join(D, "revisados.json"), "--procedimiento", os.path.join(D, "PROCEDIMIENTO_ACTA.md")]
    for b in W["bancos"]:
        args += ["--banco", b]
    rc, o, e = E13.corre(py, args)
    m = re.search(r"escrita \S+ · sha256 ([0-9a-f]{64})", o)
    return rc, o, e, a, (m.group(1) if m else None), reg


def congela_lector(W, py, a, s, tar, st, salida):
    Aj = json.load(open(a)); ab = lambda r: os.path.normpath(os.path.join(os.path.dirname(a), r))
    return E13.corre(py, [os.path.join(W["td"], "d4", "lector_d4.py"), "congela", "--salida", salida, "--autoriza", "PRUEBA ronda 16 (FALSO; no es Adrián)",
                          "--d4", tar, "--sha-d4", st, "--b1", os.path.join(W["G"], "params", "A1.yaml"), "--runtime", os.path.join(W["D"], "cfg.json"),
                          "--evaluacion", os.path.join(W["D"], "rt", "metricas.py"), "--c2", ab(Aj["politicas"]["C2"][0]),
                          "--c25", ab(Aj["politicas"]["C2.5"][0]), "--c3", ab(Aj["politicas"]["C3"][0]), "--acta", a, "--acta-sha", s, "--prueba"])


def e2e_c3(T, F, py, ok, nombre="e16"):
    W = E15.mundo_eval(T, F, nombre); W["py"] = py; td, D = W["td"], W["D"]
    for x in ("prueba_carga.py",):                                          # lo que el bucle lanza antes de las colas
        shutil.copy(os.path.join(F["RT"], x), os.path.join(D, x))
    tar, st, anc, n = E13.d4_falsa(W, "D4_E16_SINTETICA")
    rc, o, e, a, s, reg = acta_c3(W, F, py, tar, st, anc, n, "acta_e16.json")
    Aj = json.load(open(a)) if s else {}
    sys.path.insert(0, F["RT"])
    from rt import acta as AC   # noqa: E402
    ok("E16.0 · acta de PRUEBA con C3 CONSTRUIDA (B1, C2 inventada, C2.5 v2, C3 inventada validada con el llm_comun viejo y declarada) y D4 "
       "FALSA de %d: rc 0, las cuatro, ninguna fallida, diseño de cuatro y las decisiones posteriores por valor" % n,
       rc == 0 and bool(s) and sorted(Aj.get("politicas") or {}) == ["B1", "C2", "C2.5", "C3"] and not Aj.get("fallidas")
       and (Aj.get("muestra") or {}).get("d4", {}).get("politicas") == ["B1", "C2", "C2.5", "C3"]
       and Aj.get("decisiones_posteriores") == AC.POSTERIORES_EVAL, E13.ult(e, 600))
    if not s:
        return None
    rc, o, e = E13.corre(py, [os.path.join(D, "congela.py"), "--acta", a, "--acta-sha", s])
    ok("E16.1 · congela.py con el acta (el congelado del runtime, con la validación de C3 declarada)", rc == 0, E13.ult(e, 400))
    rc, o, e = E13.listas(W, py, a, s)
    G = json.loads(o.strip().splitlines()[-1]) if rc == 0 and o.strip() else {}
    CJ = json.load(open(os.path.join(td, "rt_D4_sellado", "conjunto.json"))) if rc == 0 else []
    por = {}
    for x in CJ:
        por[x["politica"]] = por.get(x["politica"], 0) + 1
    ok("E16.2 · «lector_d4 listas» (plan_lazo de la receta) genera 4 × %d trabajos: %d de cada política, C3 incluida" % (n, n),
       rc == 0 and G.get("trabajos") == 4 * n and por == {"B1": n, "C2": n, "C2.5": n, "C3": n}, (E13.ult(e), por))
    # ---------------------------------------------------------------- lo que hace el bucle ANTES de lanzar las colas
    rc_l, o_l, e_l = E15.py_en(W, "from rt import acta as AC\nimport json, os\nA = AC.lee(sys.argv[1], sys.argv[2])\n"
                                  "G = AC.dir_gen(A)\nL = AC.lotes_de(A)\nmalos = []\n"
                                  "for nom, x in sorted(L.items()):\n    try:\n        AC.lote_en_acta(A, G, nom, maquina=x.get('maquina'))\n"
                                  "    except AC.Rechazo as e:\n        malos.append((nom, str(e)[:120]))\n"
                                  "print(json.dumps(dict(lotes=len(L), malos=malos, env=AC.entorno_para_hijos(A))))", a, s)
    LJ = json.loads(o_l.strip().splitlines()[-1]) if rc_l == 0 and o_l.strip() else {}
    ok("E16.3 · cada lote generado pasa rt/acta.lote_en_acta (lo que el bucle mira antes de correr un lote)", rc_l == 0 and LJ.get("lotes")
       and not LJ.get("malos"), (LJ.get("malos"), E13.ult(e_l)))
    env = dict(E13.ENV, **{k: v for k, v in (LJ.get("env") or {}).items() if k in ("SINC", "HOLGURA_ZONA", "MUNDO_B1", "RT_MEMO", "PY_RT", "RT",
                                                                                     "ACTA", "ACTA_SHA")})
    cong = os.path.join(D, "congelado.json")
    o_pc = subprocess.run([py, "-B", os.path.join(D, "prueba_carga.py"), cong, "--acta", a, "--acta-sha", s], capture_output=True, text=True, env=env)
    filas_pc = []
    for l in o_pc.stdout.splitlines():
        try:
            filas_pc.append(json.loads(l))
        except ValueError:
            pass
    cargan = sorted(f["politica"] for f in filas_pc if f.get("carga"))
    ok("E16.4 · prueba_carga.py (la prueba de carga del bucle, antes de generar y antes del primer lote): las cuatro cargan y deciden, C3 incluida",
       o_pc.returncode == 0 and set(["B1", "C2", "C2.5", "C3"]) <= set(cargan), (cargan, o_pc.stderr[-300:]))
    clases = {}
    for x in CJ:
        clases.setdefault(x["trabajo"].split("__")[0], x)
    malos = {}
    for pref, x in sorted(clases.items()):
        for Bk in W["bancos"]:
            o_pt = subprocess.run([py, "-B", os.path.join(D, "politica_de_trabajo.py"), x["trabajo"], cong, Bk, W["G"], a, s],
                                  capture_output=True, text=True, env=env)
            if o_pt.returncode != 0:
                malos["%s@%s" % (pref, os.path.basename(Bk))] = (o_pt.stdout + o_pt.stderr).strip()[-300:]
    ok("E16.5 · politica_de_trabajo.py (la prueba previa del bucle y el arranque de corre_rt.sh) con un trabajo de cada clase en cada banco: "
       "RT_C3 también casa", sorted(clases) == ["RT_B1", "RT_C2", "RT_C25", "RT_C3"] and not malos, (sorted(clases), malos))
    # ---------------------------------------------------------------- los episodios (FALSOS), el §13.1 y el §13.2
    nt, porb = E13.sella_episodios(W, a, s)
    ok("E16.6 · episodios sellados FALSOS de los %d trabajos (bancos %s)" % (nt, porb), nt == 4 * n, porb)
    Mf = os.path.join(td, "EVAL_E16.json"); rc, o, e = congela_lector(W, py, a, s, tar, st, Mf)
    M = json.load(open(Mf)) if rc == 0 else {}
    ok("E16.7 · «lector_d4 congela» con --c2, --c25 y --c3: el manifiesto lleva las cuatro condiciones construidas", rc == 0
       and sorted(M.get("condiciones") or {}) == ["B1", "C2", "C2.5", "C3"] and not any("fallida" in (v or {}) for v in (M.get("condiciones") or {}).values()),
       E13.ult(e))
    sal = os.path.join(td, "sal_e", "resultados_D4_sellados_e16")
    rc, dd, apd = E13.abre(W, py, a, s, Mf, tar, st, reg, sal); ok("E16.8 · «abre» (sintético)", rc == 0, dd)
    if not apd:
        return None
    rc, o, e = E13.conductor(W, py, a, s, apd)
    E = os.path.join(apd, "EVALUACION_131.json"); J = json.load(open(E)) if os.path.exists(E) else {}
    S1 = J.get("seccion_13_1") or {}
    pol_ = (S1.get("lecturas") or {}).get("politica", {}).get("offline") or {}
    ok("E16.9 · evalua_131 con C3 construida: rc 0; condiciones B1, C2, C2.5 y C3; C3 en las dos lecturas y su acuerdo con C2.5; "
       "principal «politica», secundaria «runtime», B1 como referencia secundaria",
       rc == 0 and J.get("condiciones") == ["B1", "C2", "C2.5", "C3"] and "C3" in pol_ and "acuerdo_C3_C2.5" in pol_
       and (J.get("c25") or {}).get("acuerdo_con_c3") is not None and S1.get("principal") == "politica" and S1.get("secundaria") == "runtime"
       and S1.get("referencia_secundaria") == ["B1"] and S1.get("configuraciones") == ["C2", "C2.5", "C3"]
       and "DECISIÓN PENDIENTE" not in str(S1.get("decision")), E13.ult(e) or {k: S1.get(k) for k in ("principal", "secundaria", "configuraciones")})
    Fm = os.path.join(td, "filas_e16.jsonl"); rc, o, e = E13.analiza(W, py, a, s, Fm, man=Mf)
    P = json.load(open(Fm + ".procedencia.json")) if rc == 0 else {}
    pols_filas = {}
    if rc == 0:
        for l in open(Fm):
            if l.strip():
                x = json.loads(l); pols_filas[x["politica"]] = pols_filas.get(x["politica"], 0) + 1
    ok("E16.10 · analiza_runtime --manifiesto: rc 0, %d filas (%d de cada política, C3 incluida), procedencia con el manifiesto" % (4 * n, n),
       rc == 0 and P.get("n_filas") == 4 * n and pols_filas == {"B1": n, "C2": n, "C2.5": n, "C3": n} and P.get("manifiesto_d4_sha256") == sha(Mf),
       E13.ult(o if rc == 0 else e))
    if rc != 0:
        return dict(W=W, a=a, s=s)
    js = os.path.join(td, "informe_e16.json")
    rc, o, e = E13.informe(W, py, a, s, [Fm], E, js)
    I = json.load(open(js)) if rc == 0 else {}
    R = I.get("resultado") or {}
    ok("E16.11 · informe_fase8 --evaluacion-131 con las CUATRO políticas: rc 0, diseño B1/C2/C2.5/C3, una tasa por política (C3 incluida, n = "
       "ensayos comunes) y las 6 de la familia de Holm hechas (RONDA 18)", rc == 0 and I.get("politicas") == ["B1", "C2", "C2.5", "C3"]
       and all((R.get("lazo") or {}).get(p, {}).get("n") == R.get("comunes") for p in ("B1", "C2", "C2.5", "C3"))
       and (R.get("holm") or {}).get("hechas") == ["C2 vs B1", "C2.5 vs B1", "C3 vs B1", "C2.5 vs C2", "C3 vs C2.5", "C3 vs C2"]
       and not (R.get("holm") or {}).get("no_hechas"),
       E13.ult(e, 500))
    ok("E16.12 · … el texto: la familia de Holm (RONDA 18: m = 6, las secundarias), el §13.1 con [politica · PRINCIPAL] y [runtime · "
       "secundaria] para C3, B1 como LÍNEA BASE SECUNDARIA (RONDA 17, m4), el acuerdo C3 ~ C2.5 y las DECISIONES POSTERIORES",
       rc == 0 and "familia de Holm: m = 6" in o and "C3 vs C2.5" in o and "secundarias (en la familia de Holm, m = 6)" in o
       and "[politica · PRINCIPAL] C3" in o and "[runtime · secundaria] C3" in o and "LÍNEA BASE SECUNDARIA" in o and "REFERENCIA SECUNDARIA" not in o
       and "acuerdo C3 ~ C2.5" in o and "DECISIONES POSTERIORES" in o and "DECISIÓN PENDIENTE" not in o,
       [l for l in o.splitlines() if "Holm" in l or "PRINCIPAL" in l or "PENDIENTE" in l][:8])
    holm_texto(F, ok, I)
    return dict(W=W, a=a, s=s, I=I, o=o)
